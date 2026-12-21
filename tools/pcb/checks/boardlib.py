"""Shared part of the board checks: reads board.psv (format in dump_board.pas), finds the copper path between two pins, tells where a
pair runs coupled, and prints the PASS or FAIL table. The numbers of docs/layout_plan.md that more than one tool needs stand here."""
import argparse, collections, contextlib, csv, heapq, math, re, sys
from pathlib import Path
import numpy as np
import shapely
from shapely.geometry import LineString, MultiPoint, Point, Polygon, box
from shapely.affinity import rotate
from shapely.ops import nearest_points, substring, unary_union
from shapely.strtree import STRtree

ROOT = Path(__file__).resolve().parents[3]
TABLES = ROOT / "docs" / "layout"
DUMP = r"C:\Users\Public\altium_mcp\artix7\board.psv"
EPS = 0.002                       # mm, copper this close counts as touching (the dump is exact to 0.00001 mm)
CU = ["L1", "L2", "L3", "L4", "L5", "L6"]

# JLC06161H-3313F, layout_plan.md section 2: copper of each layer and the dielectric below it, mm
STACK = [("L1", 0.035, 0.0994), ("L2", 0.0152, 0.15), ("L3", 0.0152, 0.92), ("L4", 0.0152, 0.15), ("L5", 0.0152, 0.0994), ("L6", 0.035, 0.0)]
Z, _z = {}, 0.0                   # depth of the middle of each copper layer
for _n, _t, _d in STACK:
    Z[_n] = _z + _t / 2
    _z += _t + _d

ZONE_REFS, ZONE_MM = ("U301", "U401", "U501"), 2.0      # a breakout is the pad field of these parts plus 2 mm
COUPLED_GAP = 0.30                # mm, own choice: 1.5 times the 0.20 mm gap of section 2. A wider pair counts as two single lines
SUPPLY = {"GND", "PWR_HIGH", "PWR_LOW"}

# src is the copper file an object comes from. Only merge.py fills it, in fields a dump leaves empty
Pad = collections.namedtuple("Pad", "ref name net layers x y hole plated geom w h rot shape slot slot_rot src")
Via = collections.namedtuple("Via", "net x y d hole lo hi src")
Track = collections.namedtuple("Track", "net layer line w pour src")
Area = collections.namedtuple("Area", "net layer geom kind name owner src")    # kind: region, fill, pour


# ---------------------------------------------------------------- reading
def _pts(s):
    return [tuple(map(float, p.split(",")[:2])) for p in s.strip(";").split(";") if p]


def arc_pts(cx, cy, r, a0, a1, step=2.0):
    if a1 <= a0:
        a1 += 360
    n = max(2, math.ceil((a1 - a0) / step))
    # chords of 2 degrees are 0.005 percent shorter than the arc, which does not matter here
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def outline_poly(s):
    """vx,vy,kind,cx,cy,r,a1,a2; per corner, an arc runs from its corner to the next one"""
    q = [list(map(float, p.split(","))) for p in s.strip(";").split(";") if p]
    out = []
    for i, p in enumerate(q):
        out.append((p[0], p[1]))
        if len(p) >= 8 and p[2] == 1 and p[5] > 0:
            a = arc_pts(p[3], p[4], p[5], p[6], p[7])
            nx = q[(i + 1) % len(q)]
            if math.dist(a[0], p[:2]) > math.dist(a[-1], p[:2]):
                a.reverse()
            out += a[1:-1]
    return Polygon(out).buffer(0) if len(out) > 2 else Polygon()


def pad_shape(x, y, w, h, rot, shape):
    if shape == 1:                 # round, or an oval when the sides differ
        r = min(w, h) / 2
        if abs(w - h) < 1e-6:
            return Point(x, y).buffer(r, 16)
        l = max(w, h) / 2 - r
        g = LineString([(x - l, y), (x + l, y)] if w > h else [(x, y - l), (x, y + l)]).buffer(r, 16)
    else:
        g = box(x - w / 2, y - h / 2, x + w / 2, y + h / 2)
    return rotate(g, rot, origin=(x, y)) if rot else g


OLD = {"Top Layer": "L1", "Mid Layer 1": "L2", "Mid Layer 2": "L3", "Mid Layer 3": "L4", "Mid Layer 4": "L5", "Bottom Layer": "L6", "Multi Layer": "ALL"}


class Board:
    def __init__(s, path):
        s.pads, s.vias, s.tracks, s.areas, s.polys, s.cutouts, s.comps, s.nets, s.stack = [], [], [], [], [], [], {}, set(), []
        s.outline, s.format, s.path = None, 1, str(path)
        contour, head, done, n = collections.defaultdict(lambda: ([], [])), {}, None, 0
        s.keepouts = []
        with contextlib.nullcontext(path) if isinstance(path, list) else open(path, encoding="utf-8", errors="replace") as f:      # a list holds the rows
            for line in f:
                r = line.rstrip("\r\n").split("|")
                if r[0] == "end":
                    done = int(r[4])
                    break
                n += 1
                if s.format == 1 and r[0] not in ("kind", "info"):       # the GaN project's older dumps, which have no pours
                    r = r[:-1] + [""] * (15 - len(r)) + r[-1:]
                if len(r) != 15:
                    sys.exit(f"{path} line {n}: {len(r)} fields, 15 expected")
                k, lay, net, own, name = r[:5]
                lay = OLD.get(lay, lay)
                v = lambda i: float(r[i] or 0)
                if k == "info" and name == "format":
                    s.format = int(r[14])
                elif k == "net":
                    s.nets.add(net)
                elif k == "stack":
                    s.stack.append((lay, name, v(9), v(10), float(r[14] or 0)))
                elif k == "outline":
                    s.outline = outline_poly(r[14])
                elif k == "comp":
                    s.comps[own] = (v(5), v(6), v(11), lay, name)
                elif k == "pad" and (lay in CU or lay == "ALL"):
                    e = r[14].split(";")
                    w, h = v(9), v(10)
                    if w > 0 and h > 0:
                        plated = v(12) > 0 and not (len(e) > 4 and e[4] == "0")
                        slot = (float(e[6]), float(e[7])) if len(e) > 7 and e[5] == "2" else (0.0, 0.0)
                        s.pads.append(Pad(own, name, net, set(CU) if lay == "ALL" else {lay}, v(5), v(6), v(12), plated,
                                          pad_shape(v(5), v(6), w, h, v(11), int(v(13))), w, h, v(11), int(v(13)), *slot, r[7]))
                elif k == "via":
                    lo, _, hi = lay.partition("-")
                    lo, hi = OLD.get(lo, lo), OLD.get(hi, hi)
                    s.vias.append(Via(net, v(5), v(6), v(9), v(12), *sorted((lo, hi)), name))
                elif k == "track" and lay in CU:
                    if math.dist((v(5), v(6)), (v(7), v(8))) > 1e-4:
                        s.tracks.append(Track(net, lay, LineString([(v(5), v(6)), (v(7), v(8))]), v(9), name == "pour", name))
                elif k == "arc" and lay in CU:
                    s.tracks.append(Track(net, lay, LineString(arc_pts(v(5), v(6), v(10), v(7), v(8))), v(9), name == "pour", name))
                elif k == "fill" and lay in CU:
                    x0, x1, y0, y1 = *sorted((v(5), v(7))), *sorted((v(6), v(8)))
                    s.areas.append(Area(net, lay, rotate(box(x0, y0, x1, y1), v(11), origin="center"), "fill", "", own, ""))
                elif k == "poly":
                    s.polys.append((name, net, lay, r[13] == "1", outline_poly(r[14]) if s.format == 2 else Polygon(_pts(r[14])).buffer(0)))
                elif k in ("region", "pour"):
                    if s.format == 2:
                        head[name] = (k, lay, net, own, r[12] == "1", int(v(13)), r[14])
                    elif name != "1" and lay in CU and net:
                        s.areas.append(Area(net, lay, Polygon(_pts(r[14])).buffer(0), "region", "", own, ""))
                elif k == "contour":
                    p = _pts(r[14])
                    if len(p) > 2:
                        contour[name][r[13] == "h"].append(Polygon(p))
        if s.format == 2 and done != n and not isinstance(path, list):
            sys.exit(f"{path} is not complete ({n} rows, end row says {done}). Run dump_board.pas again")
        for i, (k, lay, net, own, keep, kind, src) in head.items():
            solid, holes = contour[i]
            g = unary_union([p.buffer(0) for p in solid])
            if holes:
                g = g.difference(unary_union([p.buffer(0) for p in holes]))
            if keep and not g.is_empty:
                s.keepouts.append((lay, g))
            if keep or g.is_empty:
                continue
            if k == "region" and kind == 1:
                s.cutouts.append((lay, g))
            elif lay in CU and (k == "pour" or kind == 0):
                s.areas.append(Area(net, lay, g, k, i, own, src))
        s.nets |= {x.net for x in s.pads if x.net}
        s.bynet = collections.defaultdict(lambda: ([], [], [], []))           # net -> tracks, pads, vias, areas
        for i, col in enumerate((s.tracks, s.pads, s.vias, s.areas)):
            for o in col:
                if o.net:
                    s.bynet[o.net][i].append(o)
        s.pin = collections.defaultdict(list)
        for p in s.pads:
            s.pin[f"{p.ref}.{p.name}"].append(p)

    def zones(s, refs=ZONE_REFS, grow=ZONE_MM):
        z = [box(*MultiPoint([c for p in s.pads if p.ref == r for c in p.geom.exterior.coords]).bounds).buffer(grow, join_style=2)
             for r in refs if any(p.ref == r for p in s.pads)]
        return unary_union(z) if z else Polygon()


def layers_of(v):
    a, b = CU.index(v.lo), CU.index(v.hi)
    return CU[a:b + 1]


def table(name):
    with open(TABLES / f"{name}.csv", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


# ---------------------------------------------------------------- path between two pins of a net
class NetGraph:
    """Centre lines of a net as a graph. A track is cut where another track, a pad or a via meets it, so overlapping ends count once.
    A pad or via is entered at the point of the track nearest its centre and the rest of the way to the centre counts as length."""

    def __init__(s, bd, net):
        s.net = net
        s.tr, s.pads, s.vias, s.areas = bd.bynet[net]
        s.cuts = [{0.0, round(t.line.length, 5)} for t in s.tr]
        s.adj, s.flat = collections.defaultdict(list), []
        nT, nP = len(s.tr), len(s.pads)
        up = list(range(nT + nP + len(s.vias)))

        def find(i):
            while up[i] != i:
                up[i] = up[up[i]]
                i = up[i]
            return i

        def join(a, na, b, nb, d, layer, kind="join"):
            up[find(a)] = find(b)
            s.flat.append((na, nb, d, layer, kind))

        def cut(i, at):
            q = round(min(max(at, 0.0), s.tr[i].line.length), 5)
            s.cuts[i].add(q)
            return ("t", i, q)

        lines = [t.line for t in s.tr]
        tree = STRtree(lines) if lines else None
        # centre lines that meet
        for i, a in enumerate(s.tr):
            for j in tree.query(a.line, predicate="dwithin", distance=EPS):
                j = int(j)
                b = s.tr[j]
                if j <= i or a.layer != b.layer:
                    continue
                hit = False
                for (u, x), (v, y) in (((i, a), (j, b)), ((j, b), (i, a))):
                    for at, p in ((0.0, Point(x.line.coords[0])), (x.line.length, Point(x.line.coords[-1]))):
                        d = y.line.distance(p)
                        if d <= EPS:
                            join(u, cut(u, at), v, cut(v, y.line.project(p)), d, a.layer)
                            hit = True
                if not hit:
                    for g in getattr(a.line.intersection(b.line), "geoms", [a.line.intersection(b.line)]):
                        if g.geom_type == "Point":
                            join(i, cut(i, a.line.project(g)), j, cut(j, b.line.project(g)), 0.0, a.layer)
        # tracks that enter a pad or a via, and vias inside pads
        for k, p in enumerate(s.pads):
            c, zone = Point(p.x, p.y), p.geom.buffer(EPS)
            for i in (tree.query(zone, predicate="intersects") if tree else ()):
                i = int(i)
                if s.tr[i].layer in p.layers:
                    q = nearest_points(s.tr[i].line.intersection(zone), c)[0]
                    join(i, cut(i, lines[i].project(q)), nT + k, ("p", k), q.distance(c), s.tr[i].layer)
            for m, v in enumerate(s.vias):
                if zone.contains(Point(v.x, v.y)):
                    for l in p.layers & set(layers_of(v)):
                        join(nT + k, ("p", k), nT + nP + m, ("v", m, l), math.dist((p.x, p.y), (v.x, v.y)), l)
        for m, v in enumerate(s.vias):
            c = Point(v.x, v.y)
            zone = c.buffer(v.d / 2 + EPS, 16)
            for i in (tree.query(zone, predicate="intersects") if tree else ()):
                i = int(i)
                if s.tr[i].layer in layers_of(v):
                    q = nearest_points(s.tr[i].line.intersection(zone), c)[0]
                    join(i, cut(i, lines[i].project(q)), nT + nP + m, ("v", m, s.tr[i].layer), q.distance(c), s.tr[i].layer)
        # copper that only touches at its edges, between parts that are not joined yet, shortest first
        el = [(t.line, t.line.buffer(t.w / 2, 8), {t.layer}) for t in s.tr] + [(Point(p.x, p.y), p.geom, p.layers) for p in s.pads] \
            + [(Point(v.x, v.y), Point(v.x, v.y).buffer(v.d / 2, 16), set(layers_of(v))) for v in s.vias]
        node = lambda i, q, l: cut(i, lines[i].project(q)) if i < nT else ("p", i - nT) if i < nT + nP else ("v", i - nT - nP, l)
        if el and len({find(i) for i in range(len(el))}) > 1:
            tr2, cand = STRtree([e[1] for e in el]), []
            for i, e in enumerate(el):
                for j in map(int, tr2.query(e[1], predicate="dwithin", distance=EPS)):
                    if j > i and find(i) != find(j) and e[2] & el[j][2]:
                        cand.append((e[0].distance(el[j][0]), i, j, min(e[2] & el[j][2]), "touch"))
            for a in s.areas:
                on = [i for i, e in enumerate(el) if a.layer in e[2] and e[1].distance(a.geom) <= EPS]
                cand += [(el[i][0].distance(el[j][0]), i, j, a.layer, "area") for n, i in enumerate(on) for j in on[n + 1:]]
            for d, i, j, l, kind in sorted(cand):
                if find(i) != find(j):
                    p, q = nearest_points(el[i][0], el[j][0])
                    join(i, node(i, p, l), j, node(j, q, l), d, l, kind)
        for a, b, d, l, kind in s.flat:
            s._edge(a, b, d, l, kind, None)
        for i, t in enumerate(s.tr):
            c = sorted(s.cuts[i])
            for a, b in zip(c, c[1:]):
                s._edge(("t", i, a), ("t", i, b), b - a, t.layer, "track", (i, a, b))
        for m, v in enumerate(s.vias):
            L = layers_of(v)
            for a, b in zip(L, L[1:]):
                s._edge(("v", m, a), ("v", m, b), Z[b] - Z[a], None, "via", m)

    def _edge(s, a, b, d, layer, kind, ref):
        s.adj[a].append((b, d, layer, kind, ref))
        s.adj[b].append((a, d, layer, kind, ref))

    def _dijkstra(s, start):
        dist, prev, q = {n: 0.0 for n in start}, {}, [(0.0, n) for n in start]
        while q:
            d, n = heapq.heappop(q)
            if d > dist[n]:
                continue
            for e in s.adj[n]:
                if d + e[1] < dist.get(e[0], 1e18) - 1e-12:
                    dist[e[0]] = d + e[1]
                    prev[e[0]] = (n, e)
                    heapq.heappush(q, (d + e[1], e[0]))
        return dist, prev

    def path(s, pin_a, pin_b):
        """edges of the shortest copper path between two pins (ref, name), and the longest branch that leaves it. None when it is open"""
        A = [("p", k) for k, p in enumerate(s.pads) if (p.ref, p.name) in pin_a]
        B = [("p", k) for k, p in enumerate(s.pads) if (p.ref, p.name) in pin_b]
        if not A or not B:
            return None
        dist, prev = s._dijkstra(A)
        B = [b for b in B if b in dist]
        if not B:
            return None
        n, out, on = min(B, key=dist.get), [], []
        while n in prev:
            on.append(n)
            n, e = prev[n]
            out.append(e)
        on.append(n)
        # branches are measured from the path, along tracks only, so the barrel of a path via is not a branch
        far, _ = s._dijkstra(on)
        inner = {e[4] for e in out if e[3] == "via"}
        stub = max([d for k, d in far.items() if not (k[0] == "v" and k[1] in inner)] or [0.0])
        return out[::-1], stub


class Section:
    """The path of one net between two pins"""
    def __init__(s, bd, net, a, b, graphs):
        if net not in graphs:
            graphs[net] = NetGraph(bd, net)
        g = graphs[net]
        s.net, s.a, s.b, s.open = net, a, b, True
        r = g.path(a, b)
        s.pieces, s.mm, s.via_mm, s.vias, s.runs, s.stub, s.pour = [], collections.Counter(), 0.0, 0, [], 0.0, False
        if r is None:
            return
        s.open = False
        edges, s.stub = r
        used = {}
        for to, d, layer, kind, ref in edges:
            if kind == "via":
                used[ref] = used.get(ref, 0) + d
                s.via_mm += d
                continue
            s.pour |= kind == "area"
            if d > 0:
                s.mm[layer] += d
                if s.runs and s.runs[-1][0] == layer:
                    s.runs[-1][1] += d
                else:
                    s.runs.append([layer, d])
            if kind == "track":
                i, u, v = ref
                s.pieces.append((layer, substring(g.tr[i].line, u, v), g.tr[i].w))
        s.vias = len(used)


def pinset(names):
    return {tuple(n.split(".", 1)) for n in names}


# ---------------------------------------------------------------- coupling of a pair
def coupling(mine, other, step=0.05):
    """samples along the pieces of one leg: layer, length, gap to the other leg on the same layer (inf without one), both widths, x, y"""
    out = []
    by = collections.defaultdict(list)
    for l, g, w in other:
        by[l].append((g, w))
    trees = {l: STRtree([g for g, _ in v]) for l, v in by.items()}
    for l, g, w in mine:
        n = max(1, math.ceil(g.length / step))
        p = shapely.line_interpolate_point(g, (np.arange(n) + 0.5) * g.length / n)
        gap, wo = np.full(n, np.inf), np.zeros(n)
        if l in trees:
            (src, idx), d = trees[l].query_nearest(p, return_distance=True, all_matches=False)
            wo[src] = [by[l][i][1] for i in idx]
            gap[src] = d - (w + wo[src]) / 2
        out += [(l, g.length / n, float(gap[i]), w, float(wo[i]), p[i].x, p[i].y) for i in range(n)]
    return out


# ---------------------------------------------------------------- groups of copper that touch on one layer
def clusters(bd, net, layer, areas=True, only=None):
    """list of (geometry list, pads, vias) that hang together on this layer. only = 'copper' leaves pads and vias out of the joining"""
    tr, pads, vias, ar = bd.bynet[net]
    el = [("t", t, t.line.buffer(t.w / 2, 8)) for t in tr if t.layer == layer]
    el += [("a", a, a.geom) for a in ar if a.layer == layer] if areas else []
    if only != "copper":
        el += [("p", p, p.geom) for p in pads if layer in p.layers]
        el += [("v", v, Point(v.x, v.y).buffer(v.d / 2, 16)) for v in vias if layer in layers_of(v)]
    if not el:
        return []
    tree, up = STRtree([e[2] for e in el]), list(range(len(el)))

    def find(i):
        while up[i] != i:
            up[i] = up[up[i]]
            i = up[i]
        return i
    a, b = tree.query([e[2] for e in el], predicate="dwithin", distance=EPS)
    for i, j in zip(a, b):
        if i < j:
            up[find(int(i))] = find(int(j))
    out = collections.defaultdict(lambda: ([], [], []))
    for i, (k, o, g) in enumerate(el):
        c = out[find(i)]
        if k in "ta":
            c[0].append(g)
        else:
            c[1 if k == "p" else 2].append(o)
    return list(out.values())


# ---------------------------------------------------------------- rails, layout_plan.md section 4
# neck and number of 0.3 mm vias are the table of section 4. loads = the parts the neck is measured to, own choice: the largest loads.
RAILS = {
    "+1V0": dict(neck=3.1, vias=8, loads=["U301"]),
    "+1V35": dict(neck=7.0, vias=6, loads=["U301", "U401", "U402"]),
    "+3V3": dict(neck=5.0, vias=6, loads=["U301", "U701", "J301"]),
    "+2V5": dict(neck=1.0, vias=2, loads=["U301"]),
    "+1V8": dict(neck=1.0, vias=2, loads=["U301"], feed=("L6", 1.5)),
    "+1V8_AVDD": dict(neck=1.0, vias=2, loads=["U501"]),
    "+1V8_DRVDD": dict(neck=1.0, vias=2, loads=["U501"]),
    "+3V3_ANA": dict(neck=1.0, vias=2, loads=["U502", "U503"]),
    "+5V0": dict(neck=3.0, vias=12, loads=["U101", "U102", "U103", "U104"], also="L1",
                 per={"U102": 1.5, "U104": 1.5}),   # 3 mm for 3 A is plan section 5. U102 draws only 0.13 A. The neck is one channel
                 # through the via field at U101, beside it U104 has two more channels on L4 and 1.4 mm on L1
    "VBUS": dict(neck=8.0, vias=12, loads=["U100"], also="L1"),
}


def rail_pins():
    """rail -> (source pins, load pins) from power_nets.csv. 'through L101.2' means the inductor pin is the source"""
    out = {}
    for r in table("power_nets"):
        s = r["regulator_output_pin"]
        s = s.split("through")[1] if "through" in s else s
        out[r["rail"]] = (re.findall(r"\b[A-Z]+\d+\.\w+", s), r["load_pins"].split())
    return out


def near_vias(bd, net, pins, rival=(), reach=None):
    """the vias and plated holes that take these pins off their own layer: same copper on the pin's layer, and closer to these pins than to a rival"""
    mine = [p for q in pins for p in bd.pin.get(q, []) if p.net == net]
    other = [p for q in rival for p in bd.pin.get(q, []) if p.net == net]
    out, cache = {}, {}
    for p in mine:
        if p.plated:
            out[(p.x, p.y)] = (p.x, p.y, p.hole / 2, p.hole)
        for l in p.layers if not p.plated else ():
            if l not in cache:
                cache[l] = clusters(bd, net, l)
            for _, pads, vias in cache[l]:
                if not any(q is p for q in pads):
                    continue
                for v in vias:
                    d = min(q.geom.distance(Point(v.x, v.y)) for q in mine)
                    if reach is not None and d > reach:
                        continue
                    if any(any(q is o for q in pads) and o.geom.distance(Point(v.x, v.y)) < d for o in other):
                        continue
                    out[(v.x, v.y)] = (v.x, v.y, v.d / 2, v.hole)
    return list(out.values())


# ---------------------------------------------------------------- report
RANK = {"FAIL": 3, "OPEN": 2, "NEAR": 1, "PASS": 0, "NOTE": -1}


class Report:
    """One line per rule with its worst item, then every failure. NEAR is inside the accepted limit and outside the target.
    OPEN is not routed or not poured yet, which only fails with --final."""
    def __init__(s, title, a):
        s.title, s.a, s.rules = title, a, {}

    def add(s, rule, item, status, value="", key=0.0, limit=""):
        s.rules.setdefault(rule, (limit, []))[1].append((status, key, item, value))
        if limit and not s.rules[rule][0]:
            s.rules[rule] = (limit, s.rules[rule][1])

    def status(s, rule):
        """the word that is printed for the rule"""
        it = s.rules[rule][1]
        st = max((i[0] for i in it), key=RANK.get)
        return {"NEAR": "PASS"}.get(st, st)

    def fails(s):
        return [(r, i[2], i[3]) for r, (_, it) in s.rules.items() for i in it if i[0] == "FAIL"]

    def show(s):
        print(f"\n{s.title}")
        rows = [("rule", "limit", "items", "worst", "result")]
        for r, (lim, it) in s.rules.items():
            w = max(it, key=lambda i: (RANK[i[0]], i[1]))
            c = collections.Counter(i[0] for i in it)
            more = [f"{c[k]} {t}" for k, t in (("NEAR", "past target"), ("OPEN", "open")) if c[k]]
            rows.append((r, lim, str(len(it)), f"{w[2]} {w[3]}".strip()[:62], s.status(r) + (f" ({', '.join(more)})" if more else "")))
        wd = [max(len(x[i]) for x in rows) for i in range(4)]
        for i, x in enumerate(rows):
            print("  " + "  ".join(x[j].ljust(wd[j]) for j in range(4)) + "  " + x[4])
            if i == 0:
                print("  " + "-" * (sum(wd) + 16))
        shown = 0
        for r, (_, it) in s.rules.items() if not getattr(s.a, "summary", False) else ():
            for st, key, item, value in sorted(it, key=lambda i: (-RANK[i[0]], -i[1])):
                if st == "FAIL" and (shown < 40 or s.a.verbose):
                    print(f"  FAIL  {r}: {item} {value}")
                    shown += 1
                elif s.a.verbose and st != "FAIL":
                    print(f"  {st:4}  {r}: {item} {value}")
        n = len(s.fails())
        if n > shown and not getattr(s.a, "summary", False):
            print(f"  ... {n - shown} more failures, -v lists them")
        return s.code()

    def code(s):
        n, o = len(s.fails()), sum(i[0] == "OPEN" for _, it in s.rules.values() for i in it)
        bad = n + (o if s.a.final else 0)
        if not s.a.quiet:
            print(f"  {'FAIL' if bad else 'OPEN' if o else 'PASS'}  {n} failures, {o} open")
        return 1 if bad else 0


def args(doc, argv=None, more=()):
    ap = argparse.ArgumentParser(description=doc, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("board", nargs="?", default=DUMP, help="board.psv, default " + DUMP)
    ap.add_argument("-v", "--verbose", action="store_true", help="list every item, not only the failures")
    ap.add_argument("--final", action="store_true", help="what is open counts as a failure")
    for f, kw in more:
        ap.add_argument(f, **kw)
    a = ap.parse_args(argv)
    a.quiet = False
    return a


def stack_rule(bd, rep):
    """a different stack in the PcbDoc would make every delay and return path wrong"""
    if not bd.stack:
        return
    want = [(c, d) for _, c, d in STACK]
    got = [(x[2], x[3]) for x in bd.stack]
    ok = len(got) == 6 and all(abs(g[0] - w[0]) < 0.002 and (i == 5 or abs(g[1] - w[1]) < 0.005) for i, (g, w) in enumerate(zip(got, want)))
    rep.add("stack is 3313F", "", "PASS" if ok else "FAIL", "" if ok else str(got), limit="section 2")
