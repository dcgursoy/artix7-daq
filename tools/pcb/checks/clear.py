"""Shorts, clearances and open nets on a board or on a set of copper files, without Altium.

  uv run --with numpy --with shapely python tools/pcb/checks/clear.py [board.psv]                    default artix7\\merged.psv
  uv run --with numpy --with shapely python tools/pcb/checks/clear.py --copper [file.psv ...]        merges first (default all files)
     --only ethernet         only findings with at least one side from that copper file, and only the nets it touches (comma list)
     --nets A,B   --area x1,y1,x2,y2   --json out.json   --summary   -v   --final (an open net is a failure)

Limits are read from tools/pcb/rules (gaps.py): clearance with rooms, power, VREF, ADC clock, analog, quiet and REG_OUT, track width,
via size, annular ring, routing layers, hole to hole and board edge. One rule comes from the copper README, no via in an SMD pad except a
thermal pad. Two pads of one part are not compared, because the land pattern sets them. Connectivity takes any touching copper of a net
as joined, a pour counts as solid. Exit code 1 when a rule fails. Open nets are listed and fail only with --final."""
import json, sys, time
from pathlib import Path
import boardlib as B, gaps, merge
from boardlib import collections, math, np, shapely, Point
from vias import THERMAL

TOL = 0.0008                      # mm. Altium rounds to 0.1 um, the rules already leave 0.001 for exact fits
MASK = 0.05                       # solder mask opening beyond a pad. A hole nearer than this lets solder in
PLANES = {"L2", "L5"}


def pairs_near(objs, idx, reach):
    """index pairs i < j on a common layer whose boxes come closer than the larger reach of the two"""
    core, r = np.array([objs[i].core for i in idx]), np.array([objs[i].r for i in idx])
    b = shapely.bounds(core)
    box = shapely.box(b[:, 0] - r, b[:, 1] - r, b[:, 2] + r, b[:, 3] + r)
    g = reach[idx]
    ask = shapely.box(b[:, 0] - r - g, b[:, 1] - r - g, b[:, 2] + r + g, b[:, 3] + r + g)
    i, j = shapely.STRtree(box).query(ask)
    bits = np.array([objs[k].bits for k in idx])
    ok = (i != j) & ((bits[i] & bits[j]) != 0)
    i, j = np.minimum(i[ok], j[ok]), np.maximum(i[ok], j[ok])
    u = np.unique(i.astype(np.int64) * len(idx) + j)
    i, j = u // len(idx), u % len(idx)
    return idx[i], idx[j]


class Check:
    def __init__(s, bd, a):
        s.bd, s.a, s.R = bd, a, gaps.Rules()
        s.objs = gaps.objects(bd, s.R)
        s.found, s.nets, s.done = [], {}, collections.Counter()
        s.only = {Path(x).stem for x in a.only.split(",")} if a.only else None
        s.filter = set(a.nets.split(",")) if a.nets else None
        s.area = [float(v) for v in a.area.split(",")] if a.area else None
        s.layers = lambda bits: [l for l in B.CU if gaps.BIT[l] & bits]

    def wanted(s, x, y, *os):
        if s.only is not None and not any(o.src in s.only for o in os):
            return False
        if s.filter is not None and not any(o.net in s.filter for o in os):
            return False
        return s.area is None or (min(s.area[0], s.area[2]) <= x <= max(s.area[0], s.area[2]) and min(s.area[1], s.area[3]) <= y <= max(s.area[1], s.area[3]))

    def hit(s, rule, value, need, x, y, a, b=None, layer="", text="", status="FAIL"):
        if s.wanted(x, y, *([a] if b is None else [a, b])):
            d = dict(rule=rule, status=status, value=round(float(value), 4), need=need, x=round(float(x), 3), y=round(float(y), 3), layer=layer,
                     a=a.name(), net_a=a.net, file_a=a.src, text=text)
            if b is not None:
                d.update(b=b.name(), net_b=b.net, file_b=b.src)
            s.found.append(d)

    # ---- different nets
    def clearances(s):
        o = s.objs
        big = np.array([x.kind in ("pour", "region", "fill", "keepout") for x in o], bool)
        reach = np.array([s.R.reach(x) for x in o])
        small, areas = np.flatnonzero(~big), np.flatnonzero(big)
        bits = np.array([x.bits for x in o])
        r = np.array([x.r for x in o])
        if len(small):
            i, j = pairs_near(o, small, reach)
            core = np.array([x.core for x in o])
            keep = np.fromiter((o[p].net != o[q].net or not o[p].net for p, q in zip(i, j)), bool, len(i))
            keep &= np.fromiter((not (o[p].kind == o[q].kind == "pad" and o[p].ref == o[q].ref and o[p].ref) for p, q in zip(i, j)), bool, len(i))
            i, j = i[keep], j[keep]
            d = shapely.distance(core[i], core[j]) - r[i] - r[j]
            near = d < np.maximum(reach[i], reach[j]) - TOL
            for p, q, e in zip(i[near], j[near], d[near]):
                s.judge(o[p], o[q], e, bits[p] & bits[q])
        # a pour against everything, with the pour prepared once
        for n, p in enumerate(areas):
            P = o[p]
            far = [q for q in np.concatenate([small, areas[n + 1:]]) if bits[q] & bits[p] and (o[q].net != P.net or not P.net)
                   and not (P.kind == "region" and o[q].kind == "pad" and P.ref and P.ref == o[q].ref)]
            if not far:
                continue
            need = np.array([s.R.gap(P, o[q])[1] for q in far])
            far = np.array(far)
            c = np.array([o[q].core for q in far])
            shapely.prepare(P.core)
            bad = shapely.dwithin(P.core, c, np.maximum(need - TOL, 0) + r[far])
            for q, e in zip(far[bad], shapely.distance(P.core, c[bad]) - r[far[bad]]):
                s.judge(P, o[q], e, bits[p] & bits[q])

    def judge(s, a, b, d, bits):
        name, need = s.R.gap(a, b)
        if d >= need - TOL and d > 1e-6 or a.kind == b.kind == "keepout" or (need == 0 and "keepout" in (a.kind, b.kind)):
            return
        l = shapely.shortest_line(a.core, b.core)
        x, y = l.interpolate(0.5, normalized=True).coords[0] if not l.is_empty and l.length else l.coords[0]
        short = d <= 1e-6 and "keepout" not in (a.kind, b.kind)
        s.hit("short" if short else "clearance", max(d, 0), need, x, y, a, b, "/".join(s.layers(int(bits))), name)

    # ---- one object alone
    def single(s):
        R, frame = s.R, s.bd.outline
        thermal = {tuple(k.split(".")) for k in THERMAL}
        cores = np.array([o.core for o in s.objs])
        shapely.prepare(frame)
        if frame is not None and not frame.is_empty:
            edge = shapely.distance(cores, frame.exterior)
            inside = shapely.covers(frame, cores)
            for o, d, i in zip(s.objs, edge, inside):
                if o.kind == "keepout":
                    continue
                name, v = R.value(o, "outline")
                e = (d if i else -d) - o.r
                s.done["copper to board edge"] += 1
                if v and e < v[0] - TOL:
                    s.hit("copper to board edge", e, v[0], o.x, o.y, o, layer=o.layer, text=name)
        for o in s.objs:
            cls = R.of.get(o.net, set())
            if o.kind in ("track", "arc"):
                k = B.CU.index(o.layer)
                name, v = R.value(o, "width")
                lo, _, hi = v[3 * k:3 * k + 3]
                s.done["track width"] += 1
                if not lo - 0.0005 <= o.w <= hi + 0.0005:
                    s.hit("track width", o.w, lo if o.w < lo else hi, o.x, o.y, o, layer=o.layer, text=f"{lo:g} to {hi:g}, {name}")
                name, v = R.value(o, "layers")
                s.done["layer of a track"] += 1
                if not v[k] and not (cls & {"GND"} or (o.layer == "L4" and cls & {"PWR_HIGH", "PWR_LOW"})):
                    s.hit("layer of a track", k + 1, 0, o.x, o.y, o, layer=o.layer, text=name)
            if o.kind == "pour" and o.layer in PLANES and o.net != "GND":
                s.hit("layer of a track", 0, 0, o.x, o.y, o, layer=o.layer, text="L2 and L5 are ground only")
            if o.kind == "via":
                name, v = R.value(o, "via")
                s.done["via size"] += 1
                if not (v[0] - 5e-4 <= o.hole <= v[2] + 5e-4 and v[3] - 5e-4 <= o.w <= v[5] + 5e-4):
                    s.hit("via size", o.w, v[3], o.x, o.y, o, text=f"{o.w:g}/{o.hole:g}, allowed {v[3]:g} to {v[5]:g} / {v[0]:g} to {v[2]:g}, {name}")
        for p, o in zip(s.bd.pads + s.bd.vias, [o for o in s.objs if o.kind in ("pad", "via")]):
            if not o.hole or (o.kind == "pad" and not p.plated):
                continue
            name, v = R.value(o, "annular")
            ring = (o.w - o.hole) / 2 if o.slot.geom_type == "Point" else p.geom.exterior.distance(o.slot) * (1 if p.geom.covers(o.slot) else -1) - o.hole / 2
            s.done["annular ring"] += 1
            if v and ring < v[0] - 5e-4:
                s.hit("annular ring", ring, v[0], o.x, o.y, o, text=name)
        # holes
        h = [o for o in s.objs if o.hole]
        if len(h) > 1:
            c, r = np.array([o.slot for o in h]), np.array([o.hole / 2 for o in h])
            need = R.kinds["h2h"][-1][3][0]
            i, j = shapely.STRtree(c).query(c, predicate="dwithin", distance=need + 2 * r.max())
            i, j = i[i < j], j[i < j]
            d = shapely.distance(c[i], c[j]) - r[i] - r[j]
            s.done["hole to hole"] += len(h)
            for p, q, e in zip(i, j, d):
                if e < need - TOL and not (h[p].kind == h[q].kind == "pad" and h[p].ref == h[q].ref and h[p].ref):
                    s.hit("hole to hole", e, need, (h[p].x + h[q].x) / 2, (h[p].y + h[q].y) / 2, h[p], h[q])
        v, smd = [o for o in s.objs if o.kind == "via"], [o for o in s.objs if o.kind == "pad" and not o.hole]
        s.done["via in an SMD pad"] += len(v)
        if v and smd:
            c, r = np.array([o.core for o in smd]), np.array([o.r for o in smd])
            i, j = shapely.STRtree(c).query(np.array([o.core for o in v]), predicate="dwithin", distance=0.3 + MASK + r.max())
            for p, q in zip(i, j):
                e = v[p].core.distance(smd[q].core) - smd[q].r - v[p].hole / 2
                if e < MASK - TOL and (smd[q].ref, smd[q].pin) not in thermal:
                    s.hit("via in an SMD pad", e, MASK, v[p].x, v[p].y, v[p], smd[q], text="hole in the pad" if e < 0 else "hole in the mask opening")

    # ---- open nets
    def connect(s):
        by = collections.defaultdict(list)
        for k, o in enumerate(s.objs):
            if o.net and o.kind != "keepout":
                by[o.net].append(k)
        up = list(range(len(s.objs)))

        def find(i):
            while up[i] != i:
                up[i] = up[up[i]]
                i = up[i]
            return i
        idx = np.array([k for v in by.values() if len(v) > 1 for k in v])
        core, r = np.array([o.core for o in s.objs]), np.array([o.r for o in s.objs])
        if len(idx):
            net = {n: i for i, n in enumerate(by)}
            nid = np.array([net.get(o.net, -1) for o in s.objs])
            thin = np.array([k for k in idx if s.objs[k].kind not in ("pour", "region", "fill")])
            if len(thin) > 1:
                i, j = pairs_near(s.objs, thin, np.full(len(s.objs), 1e-3))
                ok = nid[i] == nid[j]
                i, j = i[ok], j[ok]
                ok = shapely.distance(core[i], core[j]) <= r[i] + r[j] + 1e-4
                for a, b in zip(i[ok], j[ok]):
                    up[find(int(a))] = find(int(b))
            bits = np.array([o.bits for o in s.objs])
            for p in (k for k in idx if s.objs[k].kind in ("pour", "region", "fill")):
                q = np.array([k for k in by[s.objs[p].net] if k != p and bits[k] & bits[p]], int)
                if len(q):
                    shapely.prepare(core[p])
                    for k in q[shapely.dwithin(core[p], core[q], r[q] + 1e-4)]:
                        up[find(int(k))] = find(int(p))
        files = collections.defaultdict(set)
        for o in s.objs:
            files[o.net].add(o.src)
        for n, ks in by.items():
            g = collections.defaultdict(list)
            for k in ks:
                g[find(k)].append(s.objs[k])
            pads = [sorted({o.name() for o in v if o.kind == "pad"}) for v in g.values()]
            loose = [v for v, p in zip(g.values(), pads) if not p]
            pads = sorted((p for p in pads if p), key=len, reverse=True)
            s.nets[n] = dict(islands=len(pads), loose_copper=len(loose), not_joined=[x for p in pads[1:] for x in p], pieces=pads)
            if (s.filter is not None and n not in s.filter) or (s.only is not None and not files[n] & s.only):
                continue
            if s.area is not None and not any(s.wanted(o.x, o.y, o) for o in s.objs if o.net == n and o.kind == "pad"):
                continue
            s.done["net in one piece"] += 1
            if len(pads) > 1:
                x = s.nets[n]["not_joined"]
                s.found.append(dict(rule="net in one piece", status="OPEN", value=len(pads), need=1, a=n, net_a=n, x=0, y=0, layer="",
                                    text=f"{len(pads)} islands, not joined to {pads[0][0]}: {' '.join(x[:8])}" + (f" and {len(x) - 8} more" if len(x) > 8 else "")))
            for v in loose:
                s.hit("copper joined to no pad", len(v), 0, v[0].x, v[0].y, v[0], layer=v[0].layer, text=f"{len(v)} objects", status="NOTE")


def line(d):
    if d["rule"] == "net in one piece":
        return d["a"], d["text"]
    side = lambda k: f"{d['net_' + k] or 'no net'} {d[k]}" + (f" [{d['file_' + k]}]" if d["file_" + k] else "")
    where = f"at {d['x']:.3f},{d['y']:.3f}" + (f" on {d['layer']}" if d["layer"] else "")
    if "b" in d:
        return f"{side('a')} to {side('b')}", f"{d['value']:.3f}, needs {d['need']:g}, {where}" + (f" ({d['text']})" if d["text"] else "")
    return side("a"), f"{d['value']:.3f} {where}" + (f" ({d['text']})" if d["text"] else "")


ORDER = ["short", "clearance", "copper to board edge", "hole to hole", "annular ring", "via in an SMD pad", "via size", "track width", "layer of a track", "net in one piece",
         "copper joined to no pad"]


def run(bd, a, problems=()):
    t0 = time.time()
    c = Check(bd, a)
    c.clearances()
    c.single()
    c.connect()
    rep = B.Report("clear.py", a)
    for p in problems:
        rep.add("copper files are readable", p.split(":")[0], "FAIL", p)
    by = collections.defaultdict(list)
    for d in c.found:
        by[d["rule"]].append(d)
    for r in ORDER:
        for d in by[r]:
            item, value = line(d)
            key = d["value"] if r in ("net in one piece", "copper joined to no pad", "track width") else -d["value"]
            rep.add(r, item, d["status"], value, key)
        if not by[r] and r != "copper joined to no pad":
            rep.add(r, "", "PASS", f"{c.done[r]} checked" if c.done[r] else "")
    c.seconds = time.time() - t0
    return rep, c


def main(argv=None):
    t0 = time.time()
    a = B.args(__doc__, argv, [("--copper", dict(nargs="*", help="merge these copper files with the board first, default all in tools/pcb/copper")),
                               ("--only", dict(help="copper file or comma list")), ("--nets", dict(help="comma list")), ("--area", dict(help="x1,y1,x2,y2")),
                               ("--json", dict(help="write every finding and the islands of every net")), ("--summary", dict(action="store_true", help="the table only"))])
    problems = []
    if a.copper is not None:
        rows, problems = merge.merge(B.DUMP if a.board == B.DUMP else a.board, a.copper or merge.default_files())
        bd = B.Board(rows)
    else:
        if a.board == B.DUMP and "board.psv" not in " ".join(argv or sys.argv[1:]):
            a.board = merge.OUT
        bd = B.Board(a.board)
    rep, c = run(bd, a, problems)
    if a.json:
        Path(a.json).write_text(json.dumps(dict(findings=c.found, nets=c.nets, problems=problems), indent=1), encoding="utf-8")
    code = rep.show()
    print(f"  {len(c.objs)} objects, {time.time() - t0:.1f} s")
    return code


if __name__ == "__main__":
    sys.exit(main())
