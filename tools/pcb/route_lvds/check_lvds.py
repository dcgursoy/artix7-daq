"""Checks lvds_plan.txt against the project files. Shares no code with the planner and takes nothing from it but the plan text.

  python check_lvds.py [plan.txt] [parts.csv] [ground_vias.txt] [-v]

Proves clearance, connection, layers, vias, pair gap and width, coupling, delay, courtyards of the moved parts, a place for a ground
via at each layer change, and that the DDR3L balls beside SYSCLK can still get a via. Exit code 1 when a rule fails.
"""
import csv, heapq, math, sys
from collections import defaultdict
from pathlib import Path
import numpy as np

here = Path(__file__).resolve().parent
root = here.parent.parent.parent
argv = [a for a in sys.argv[1:] if not a.startswith("-")]
verbose = "-v" in sys.argv
f_plan = Path(argv[0]) if argv else here / "lvds_plan.txt"
f_parts = Path(argv[1]) if len(argv) > 1 else here / "lvds_parts.csv"
f_gnd = Path(argv[2]) if len(argv) > 2 else here / "lvds_ground_vias.txt"

CLR = 0.100            # JLCPCB minimum and the board rule
HOLE = 0.25            # hole edge to hole edge, tools/pcb/rules
ROOMS = {"U301": (44.3, 36.3, 63.7, 55.7), "U501": (53.3, 62.3, 66.7, 75.7)}     # tools/pcb/rules/rooms.txt, breakout allowed inside
T_PAIR, T_SINGLE, T_VIA = 5.76, 6.01, 1.4796 * 7.0
NEAR = 0.25            # edge gap up to which a leg counts as coupled
ANTIPAD = 0.85         # 0.45 mm pad with 0.20 mm of plane clearance on both sides
errors = []


def bad(kind, text):
    errors.append((kind, text))


# ------------------------------------------------------------------ project files
def read_pads():
    lib, name = defaultdict(list), None
    yard = defaultdict(list)
    for row in (root / "tools/pcb/footprints_spec.txt").read_text(encoding="utf-8").splitlines():
        c = row.split("|")
        if c[0] == "FOOTPRINT":
            name = c[1]
        elif c[0] == "PAD":
            lib[name].append((c[1], float(c[2]) * .0254, float(c[3]) * .0254, float(c[11]) * .0254, float(c[12]) * .0254, c[5], c[13] == "1" and c[11] == c[12]))
        elif c[0] == "TRACK" and c[-1].strip() == "Mechanical Layer 15":
            yard[name] += [(float(c[1]) * .0254, float(c[2]) * .0254), (float(c[3]) * .0254, float(c[4]) * .0254)]
    foot = {}
    for row in (root / "docs/layout/components.txt").read_text(encoding="utf-8").splitlines()[1:]:
        c = row.split(" | ")
        if len(c) > 6:
            foot[c[0].strip()] = c[6].strip()
    nets, members = {}, defaultdict(list)
    for row in (root / "docs/layout/netlist.txt").read_text(encoding="utf-8").splitlines():
        if ": " in row:
            n, rest = row.split(": ", 1)
            for p in rest.split():
                nets[p] = n
                members[n].append(p)
    place = {}
    for row in (root / "docs/layout/floorplan_placed.csv").read_text(encoding="utf-8").splitlines():
        c = row.split(",")
        if row.startswith("#") or c[0] == "ref" or c[0].startswith("MH"):
            continue
        place[c[0]] = [float(c[1]), float(c[2]), float(c[3]), c[4]]
    moved = {}
    for row in f_parts.read_text(encoding="utf-8").splitlines()[1:]:
        c = row.split(",")
        moved[c[0]] = (place[c[0]][:3], [float(c[1]), float(c[2]), float(c[3])])
        place[c[0]] = [float(c[1]), float(c[2]), float(c[3]), c[4]]
    pads, yards = [], {}
    for ref, (x, y, r, side) in place.items():
        th = math.radians(r)
        def put(px, py):
            if side == "bottom":
                py = -py
            return x + px * math.cos(th) - py * math.sin(th), y + px * math.sin(th) + py * math.cos(th)
        for pin, px, py, w, h, layer, circle in lib[foot[ref]]:
            X, Y = put(px, py)
            if round(r) % 180 == 90:
                w, h = h, w
            on = ("L1", "L6") if layer == "Multi Layer" else (("L1",) if side == "top" else ("L6",))
            pads.append(dict(ref=ref, pin=pin, x=X, y=Y, w=w, h=h, ball=circle, on=on, net=nets.get(f"{ref}.{pin}", f"{ref}.{pin}?")))
        if yard[foot[ref]]:
            q = [put(*p) for p in yard[foot[ref]]]
            yards[ref] = (min(p[0] for p in q), min(p[1] for p in q), max(p[0] for p in q), max(p[1] for p in q), side)
    return pads, members, place, moved, yards


pads, members, place, moved, yards = read_pads()
package = {}
for row in csv.DictReader((root / "docs/layout/package_delays.csv").open(encoding="utf-8")):
    if row["min_ps"]:
        package[row["ball"]] = 0.5 * (float(row["min_ps"]) + float(row["max_ps"]))

tracks, vias = [], []
def read_plan(path, tag=""):
    for row in path.read_text(encoding="utf-8").splitlines():
        c = row.split()
        if not c or c[0].startswith("#"):
            continue
        if c[0] == "T":
            tracks.append(dict(net=c[1], layer=c[2], a=np.array([float(c[3]), float(c[4])]), b=np.array([float(c[5]), float(c[6])]), w=float(c[7]), tag=tag))
        elif c[0] == "V":
            vias.append(dict(net=c[1], p=np.array([float(c[2]), float(c[3])]), d=float(c[4]), h=float(c[5]), tag=tag))
        else:
            bad("format", row)
read_plan(f_plan)
own = sorted({t["net"] for t in tracks})
if f_gnd.exists():
    read_plan(f_gnd, "proposal")


# ------------------------------------------------------------------ geometry on arrays
def points_to_segments(P, A, B):
    """distance of every point of P to every segment A-B, shape (len P, len A)"""
    P = np.atleast_2d(P)[:, None, :]
    d = B - A
    L = np.maximum((d * d).sum(1), 1e-18)
    t = np.clip(((P - A) * d).sum(2) / L, 0, 1)
    return np.sqrt(((P - (A + t[..., None] * d)) ** 2).sum(2))


def crossing(a, b, A, B):
    def side(p, q, r):
        return (q[..., 0] - p[..., 0]) * (r[..., 1] - p[..., 1]) - (q[..., 1] - p[..., 1]) * (r[..., 0] - p[..., 0])
    return (side(a, b, A) * side(a, b, B) < 0) & (side(A, B, np.broadcast_to(a, A.shape)) * side(A, B, np.broadcast_to(b, A.shape)) < 0)


def segment_to_segments(a, b, A, B):
    d = np.minimum(points_to_segments(np.stack([a, b]), A, B).min(0), points_to_segments(np.vstack([A, B]), a[None], b[None])[:, 0].reshape(2, -1).min(0))
    d[crossing(a, b, A, B)] = 0
    return d


def pad_to_segment(p, a, b):
    """distance from pad copper to the centre line a-b"""
    c = np.array([p["x"], p["y"]])
    if p["ball"]:
        return max(0.0, points_to_segments(c, a[None], b[None])[0, 0] - p["w"] / 2)
    lo, hi = c - [p["w"] / 2, p["h"] / 2], c + [p["w"] / 2, p["h"] / 2]
    n = max(2, int(np.hypot(*(b - a)) / 0.01) + 2)
    q = a + (b - a) * np.linspace(0, 1, n)[:, None]
    g = np.maximum(np.maximum(lo - q, q - hi), 0)
    return float(np.hypot(g[:, 0], g[:, 1]).min())


def in_room(p, names=("U301", "U501"), grow=0.0):
    return any(ROOMS[n][0] - grow <= p[0] <= ROOMS[n][2] + grow and ROOMS[n][1] - grow <= p[1] <= ROOMS[n][3] + grow for n in names)


# ------------------------------------------------------------------ 1 clearance
closest = {}
def note(kind, gap, x, y, where, limit=CLR):
    if gap < closest.get(kind, (9,))[0]:
        closest[kind] = (gap, x, y, tuple(round(float(v), 2) for v in where))
    if gap < limit - 1e-4:
        bad("clearance", f"{kind} {gap:.3f} mm  {x} / {y} at {where[0]:.2f}, {where[1]:.2f}")


ext = np.array([t[k] for t in tracks for k in "ab"])
around = [p for p in pads if ext[:, 0].min() - 2 < p["x"] < ext[:, 0].max() + 2 and ext[:, 1].min() - 2 < p["y"] < ext[:, 1].max() + 2]
for layer in ("L1", "L6"):
    tl = [t for t in tracks if t["layer"] == layer]
    A, B = np.array([t["a"] for t in tl]), np.array([t["b"] for t in tl])
    W, N = np.array([t["w"] for t in tl]), np.array([t["net"] for t in tl])
    for i, t in enumerate(tl):
        o = np.arange(i + 1, len(tl))
        o = o[N[o] != t["net"]]
        if len(o):
            g = segment_to_segments(t["a"], t["b"], A[o], B[o]) - W[o] / 2 - t["w"] / 2
            for k in np.where((g < 0.3) & (g <= max(g.min(), CLR)))[0]:
                pair = t["net"][:-2] == N[o[k]][:-2] and t["net"][-2:] in ("_P", "_N")
                note(f"{layer} track to {'its partner' if pair else 'track'}", g[k], t["net"], N[o[k]], (t["a"] + t["b"]) / 2)
        for p in around:
            if layer in p["on"] and p["net"] != t["net"] and abs(p["x"] - (t["a"][0] + t["b"][0]) / 2) < abs(t["a"][0] - t["b"][0]) / 2 + p["w"] / 2 + .5 \
                    and abs(p["y"] - (t["a"][1] + t["b"][1]) / 2) < abs(t["a"][1] - t["b"][1]) / 2 + p["h"] / 2 + .5:
                note(f"{layer} track to pad", pad_to_segment(p, t["a"], t["b"]) - t["w"] / 2, t["net"], f"{p['ref']}.{p['pin']} {p['net']}", (p["x"], p["y"]))
    for v in vias:
        o = N != v["net"]
        if o.any():
            g = points_to_segments(v["p"], A[o], B[o])[0] - W[o] / 2 - v["d"] / 2
            k = int(g.argmin())
            for k in np.where((g <= max(g.min(), CLR)) & (g < 0.4))[0]:
                note(f"{layer} via to track", g[k], v["net"] + (" *" if v["tag"] else ""), N[o][k], v["p"])
        for p in pads:
            if layer in p["on"] and abs(p["x"] - v["p"][0]) < p["w"] / 2 + 1 and abs(p["y"] - v["p"][1]) < p["h"] / 2 + 1:
                g = pad_to_segment(p, v["p"], v["p"] + 1e-6) - v["d"] / 2
                if p["net"] != v["net"]:
                    note(f"{layer} via to pad", g, v["net"] + (" *" if v["tag"] else ""), f"{p['ref']}.{p['pin']} {p['net']}", v["p"])
                elif layer == "L1" and g + v["d"] / 2 - v["h"] / 2 < 0.05:
                    bad("via in pad", f"{v['net']} at {v['p']} touches {p['ref']}.{p['pin']}")
pairs_apart = (9,)
for layer in ("L1", "L6"):
    tl = [t for t in tracks if t["layer"] == layer and t["net"][-2:] in ("_P", "_N") and not in_room((t["a"] + t["b"]) / 2)]
    for i, t in enumerate(tl):
        o = [u for u in tl[i + 1:] if u["net"][:-2] != t["net"][:-2]]
        if o:
            g = segment_to_segments(t["a"], t["b"], np.array([u["a"] for u in o]), np.array([u["b"] for u in o])) - np.array([u["w"] for u in o]) / 2 - t["w"] / 2
            k = int(g.argmin())
            if g[k] < pairs_apart[0]:
                pairs_apart = (g[k], t["net"], o[k]["net"], layer, tuple(round(float(x), 2) for x in (t["a"] + t["b"]) / 2))
spread = 9
for i, v in enumerate(vias):
    for u in vias[i + 1:]:
        d = float(np.hypot(*(v["p"] - u["p"])))
        if d < 2:
            if v["net"] != u["net"]:
                note("via to via", d - v["d"] / 2 - u["d"] / 2, v["net"], u["net"], v["p"])
            note("hole to hole", d - v["h"] / 2 - u["h"] / 2, v["net"], u["net"], v["p"], HOLE)
        if d < spread and "GND" not in (v["net"], u["net"]):
            spread, sp = d, (v["net"], u["net"], [round(float(x), 2) for x in v["p"]])

# ------------------------------------------------------------------ 2 connection
def touches(net):
    tl = [t for t in tracks if t["net"] == net and not t["tag"]]
    vl = [v for v in vias if v["net"] == net and not v["tag"]]
    pl = [p for p in pads if p["net"] == net]
    return tl, vl, pl


def graph(net):
    """nodes are track ends, vias and pads. An edge along a track carries its number."""
    tl, vl, pl = touches(net)
    nodes, edges = [], defaultdict(list)
    def node(p, layer):
        for i, (q, l) in enumerate(nodes):
            if np.hypot(*(q - p)) < 2e-3 and (l == layer or "*" in (l, layer)):
                return i
        nodes.append((p, layer))
        return len(nodes) - 1
    anchors = [(v["p"], "*") for v in vl] + [(np.array([p["x"], p["y"]]), p["on"][0]) for p in pl]
    ids = [node(*a) for a in anchors]
    for k, t in enumerate(tl):
        i, j = node(t["a"], t["layer"]), node(t["b"], t["layer"])
        l = float(np.hypot(*(t["b"] - t["a"])))
        edges[i].append((j, l, k))
        edges[j].append((i, l, k))
    # a track end inside pad copper, or on another track, joins it over the distance to its centre
    for i, (q, l) in enumerate(list(nodes)):
        for m, p in enumerate(pl):
            c = ids[len(vl) + m]
            if i != c and l in p["on"] and pad_to_segment(p, q, q + 1e-6) <= 0:
                d = float(np.hypot(*(q - nodes[c][0])))
                edges[i].append((c, d, -1)); edges[c].append((i, d, -1))
        for k, t in enumerate(tl):
            if t["layer"] == l and min(np.hypot(*(q - t["a"])), np.hypot(*(q - t["b"]))) > 2e-3 and points_to_segments(q, t["a"][None], t["b"][None])[0, 0] < 1e-3:
                for e in (t["a"], t["b"]):
                    j = node(e, l)
                    d = float(np.hypot(*(e - q)))
                    edges[i].append((j, d, k)); edges[j].append((i, d, k))
    return tl, vl, pl, nodes, edges, ids


def walk(edges, start):
    best, prev, heap = {start: 0.0}, {}, [(0.0, start)]
    while heap:
        d, i = heapq.heappop(heap)
        if d > best[i]:
            continue
        for j, l, k in edges[i]:
            if d + l < best.get(j, 1e9):
                best[j], prev[j] = d + l, (i, k, l)
                heapq.heappush(heap, (d + l, j))
    return best, prev


paths = {}
for net in own:
    tl, vl, pl, nodes, edges, ids = graph(net)
    if len(pl) != len(members[net]):
        bad("connection", f"{net} has {len(members[net])} pins, {len(pl)} pads found")
    start = ids[len(vl)]
    seen, _ = walk(edges, start)
    lost = [f"{pl[m]['ref']}.{pl[m]['pin']}" for m in range(len(pl)) if ids[len(vl) + m] not in seen]
    if lost:
        bad("connection", f"{net} does not reach {' '.join(lost)}")
    loose = [k for k, t in enumerate(tl) if not any(np.hypot(*(nodes[i][0] - t["a"])) < 2e-3 for i in seen)]
    if loose:
        bad("connection", f"{net} has {len(loose)} loose tracks")
    # a track end that meets nothing else is a stub
    for k, t in enumerate(tl):
        for e in (t["a"], t["b"]):
            on = any(np.hypot(*(v["p"] - e)) < 2e-3 for v in vl) or any(t["layer"] in p["on"] and pad_to_segment(p, e, e + 1e-6) <= 0 for p in pl)
            if not on and not any(m != k and u["layer"] == t["layer"] and points_to_segments(e, u["a"][None], u["b"][None])[0, 0] < 2e-3 for m, u in enumerate(tl)):
                bad("connection", f"{net} ends in the open at {e.round(2)}")
    paths[net] = (tl, vl, pl, nodes, edges, ids)

# ------------------------------------------------------------------ 3 delay and coupling
def leg(net, frm, to, partner_nets):
    """delay of the way from pad to pad, with length, coupled length and the gap samples"""
    tl, vl, pl, nodes, edges, ids = paths[net]
    idx = {f"{p['ref']}.{p['pin']}": ids[len(vl) + m] for m, p in enumerate(pl)}
    best, prev = walk(edges, idx[frm])
    if idx[to] not in best:
        return None
    r = dict(ps=0.0, mm=0.0, coupled=0.0, single=0.0, vias=0, gaps=[], layers=set(), wrong=0.0, narrow=0.0)
    i = idx[to]
    used = {i}
    pt = [t for t in tracks if t["net"] in partner_nets]
    while i != idx[frm]:
        j, k, l = prev[i]
        a, b = nodes[i][0], nodes[j][0]
        used.add(j)
        if k < 0:
            r["ps"] += l * T_SINGLE; r["mm"] += l; r["single"] += l
        else:
            t = tl[k]
            r["layers"].add(t["layer"])
            n = max(1, int(math.ceil(l / 0.02)))
            q = a + (b - a) * ((np.arange(n) + .5) / n)[:, None]
            near = [u for u in pt if u["layer"] == t["layer"]]
            if near:
                D = points_to_segments(q, np.array([u["a"] for u in near]), np.array([u["b"] for u in near])) - np.array([u["w"] for u in near]) / 2 - t["w"] / 2
                g, wo = D.min(1), np.array([u["w"] for u in near])[D.argmin(1)]
            else:
                g, wo = np.full(n, 9.0), np.zeros(n)
            c = g <= NEAR + 1e-6
            r["ps"] += l / n * (c.sum() * T_PAIR + (~c).sum() * T_SINGLE)
            r["mm"] += l; r["coupled"] += l * c.mean(); r["single"] += l * (1 - c.mean())
            for m in np.where(c)[0]:
                room = in_room(q[m])
                r["gaps"].append((g[m], room))
                if not room and (abs(g[m] - 0.20) > 0.02 or abs(t["w"] - 0.125) > 0.006):
                    r["wrong"] += l / n
                    r.setdefault("where", tuple(np.round(q[m], 2)))
                if not room and t["w"] < 0.12:
                    r["narrow"] += l / n
            if t["w"] < 0.12:
                far = [m for m in range(n) if not in_room(q[m])]
                if far:
                    bad("breakout width", f"{net} is {t['w']} mm wide outside the pin fields at {q[far[0]].round(2)}")
        i = j
    r["vias"] = sum(1 for m in range(len(vl)) if ids[m] in used)
    r["ps"] += T_VIA * r["vias"]
    r["mingap"] = min((g for g, _ in r["gaps"]), default=9)
    return r


rows = {}
def pin(net, ref):
    return next(p for p in members[net] if p.split(".")[0] == ref)


lvds = sorted({n[4:-2] for n in own if n.startswith(("ADC_DA", "ADC_DB", "ADC_CLKOUT"))}, key=lambda s: (s[:2], int(s[2:]) if s[2:].isdigit() else 0))
print(f"{f_plan.name}: {sum(1 for t in tracks if not t['tag'])} tracks, {sum(1 for v in vias if not v['tag'])} vias, {len(own)} nets, {len(moved)} parts placed here")
if len(lvds) != 15:
    bad("pairs", f"{len(lvds)} LVDS pairs instead of 15")
for q in lvds:
    p, n = f"ADC_{q}_P", f"ADC_{q}_N"
    a, b = leg(p, pin(p, "U501"), pin(p, "U301"), {n}), leg(n, pin(n, "U501"), pin(n, "U301"), {p})
    if a is None or b is None:
        continue
    a["at"] = a["ps"] + package[pin(p, "U301").split(".")[1]]
    b["at"] = b["ps"] + package[pin(n, "U301").split(".")[1]]
    rows[q] = (a, b)
print("\nLVDS pairs, U501 pin to U301 ball. ps with package midpoints and vias")
print("pair     arrival P      N   skew  to CLKOUT   length P      N  coupled  uncoupled P    N  least gap  vias  layers")
ck = np.mean([r["at"] for r in rows["CLKOUT"]]) if "CLKOUT" in rows else 0
worst_skew = worst_off = 0
for q, (a, b) in rows.items():
    off = max((a["at"] - ck, b["at"] - ck), key=abs)
    print(f"{q:7} {a['at']:9.1f} {b['at']:6.1f} {a['at'] - b['at']:+6.1f} {off:+10.1f} {a['mm']:10.2f} {b['mm']:6.2f} {100 * (a['coupled'] + b['coupled']) / (a['mm'] + b['mm']):6.0f} % {a['single']:10.2f} {b['single']:5.2f} {min(a['mingap'], b['mingap']):8.3f} {a['vias']:4} {b['vias']} {'/'.join(sorted(a['layers'] | b['layers'])):>8}")
    if abs(a["at"] - b["at"]) > 10:
        bad("skew", f"{q} legs differ by {a['at'] - b['at']:.1f} ps")
    if abs(off) > 100:
        bad("group", f"{q} is {off:.0f} ps from CLKOUT")
    if a["vias"] != b["vias"]:
        bad("vias", f"{q} legs have {a['vias']} and {b['vias']} vias")
    if a["layers"] != b["layers"] or not (a["layers"] | b["layers"]) <= {"L1", "L6"}:
        bad("layers", f"{q} {a['layers']} {b['layers']}")
    for r, l in ((a, "P"), (b, "N")):
        if r["wrong"] > 1.0:
            bad("pair gap", f"{q}_{l} runs {r['wrong']:.2f} mm with a gap other than 0.20 mm outside the pin fields, first at {r['where']}")
        if r["single"] > 5.0:
            bad("coupling", f"{q}_{l} runs {r['single']:.2f} mm alone")
    if min(a["mingap"], b["mingap"]) < 0.10 - 1e-4:
        bad("pair gap", f"{q} gap {min(a['mingap'], b['mingap']):.3f}")
    worst_skew = max(worst_skew, abs(a["at"] - b["at"]))
    if q != "CLKOUT":
        worst_off = max(worst_off, abs(off))
if rows:
    ends = {q: max(a["at"], b["at"]) for q, (a, b) in rows.items()}
    print(f"worst skew inside a pair {worst_skew:.1f} ps, worst leg to CLKOUT {worst_off:.1f} ps, longest is {max(ends, key=ends.get)}, "
          f"wrong gap outside the pin fields at most {max(r['wrong'] for v in rows.values() for r in v):.2f} mm per leg")
    if max(ends, key=ends.get) == "CLKOUT":
        bad("group", "CLKOUT is the longest pair")

print("\nclock pairs, oscillator pad to receiver pad through the capacitor")
for name, u, rx, osc, dst, caps in (("ADC clock", "Y601", "U501", "ADC_CLK_OSC_", "ADC_CLK_", {"P": "C603", "N": "C604"}), ("SYSCLK", "Y602", "U301", "SYSCLK_OSC_", "SYSCLK_", {"P": "C607", "N": "C608"})):
    t = {}
    for s in "PN":
        o = "N" if s == "P" else "P"
        x = leg(osc + s, pin(osc + s, u), pin(osc + s, caps[s]), {osc + o, dst + o})
        y = leg(dst + s, pin(dst + s, caps[s]), pin(dst + s, rx), {osc + o, dst + o})
        if x is None or y is None:
            break
        pk = package.get(pin(dst + s, rx).split(".")[1], 0) if rx == "U301" else 0
        t[s] = dict(ps=x["ps"] + y["ps"] + pk, mm=x["mm"] + y["mm"], v=x["vias"] + y["vias"], c=x["coupled"] + y["coupled"], l=x["layers"] | y["layers"], g=min(x["mingap"], y["mingap"]))
    if len(t) < 2:
        continue
    print(f"{name:9} P {t['P']['mm']:.2f} mm {t['P']['ps']:.1f} ps, N {t['N']['mm']:.2f} mm {t['N']['ps']:.1f} ps, skew {t['P']['ps'] - t['N']['ps']:+.1f} ps, coupled {t['P']['c']:.1f} mm, "
          f"least gap {min(t['P']['g'], t['N']['g']):.3f}, vias {t['P']['v']} {t['N']['v']}, layers {'/'.join(sorted(t['P']['l'] | t['N']['l']))}")
    if abs(t["P"]["ps"] - t["N"]["ps"]) > 5:
        bad("skew", f"{name} legs differ by {t['P']['ps'] - t['N']['ps']:.1f} ps")
    if t["P"]["v"] or t["N"]["v"] or (t["P"]["l"] | t["N"]["l"]) != {"L1"}:
        bad("layers", f"{name} leaves L1")

# ------------------------------------------------------------------ 4 the ADC clock keeps 1 mm
clk = [t for t in tracks if t["net"].startswith("ADC_CLK_")]
near = []
top = [p for p in pads if "L1" in p["on"] and not p["net"].startswith("ADC_CLK_") and 50 < p["x"] < 72 and 68 < p["y"] < 85]
for t in clk:
    for p in top:
        if abs(p["x"] - t["a"][0]) < 4 and abs(p["y"] - t["a"][1]) < 6:
            near.append((pad_to_segment(p, t["a"], t["b"]) - t["w"] / 2, f"{p['ref']}.{p['pin']}", p["net"]))
    for o in tracks:
        if not o["net"].startswith("ADC_CLK_") and o["layer"] == "L1":
            near.append((float(segment_to_segments(t["a"], t["b"], o["a"][None], o["b"][None])[0]) - t["w"] / 2 - o["w"] / 2, "track", o["net"]))
least = {}
for g, r, n in near:
    if g < least.get((r, n), 9):
        least[(r, n)] = g
print("\nADC clock tracks to other copper below 1 mm:", ", ".join(f"{r} {n} {g:.2f}" for (r, n), g in sorted(least.items(), key=lambda x: x[1]) if g < 1.0) or "nothing")

# ------------------------------------------------------------------ 5 courtyards of the parts placed here
for ref in moved:
    a = yards[ref]
    for o, b in yards.items():
        if o != ref and a[4] == b[4] and (o not in moved or o > ref):
            dx, dy = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
            if dx > 0.06 and dy > 0.06:
                bad("courtyard", f"{ref} and {o} overlap by {min(dx, dy):.2f} mm")

# ------------------------------------------------------------------ 6 room for ground vias and for the DDR3L balls
def free_spot(c, reach, d, h, net, stub=False, step=0.05):
    """every place for a via of this net within reach of c. With stub the straight way from c on L1 must be free too"""
    g = np.arange(-reach, reach + 1e-9, step)
    X, Y = np.meshgrid(c[0] + g, c[1] + g)
    P = np.stack([X.ravel(), Y.ravel()], 1)
    P = P[np.hypot(*(P - c).T) <= reach]
    box = reach + 1.0
    m = np.full(len(P), 9.0)
    near = [t for t in tracks if t["net"] != net and min(t["a"][0], t["b"][0]) < c[0] + box and max(t["a"][0], t["b"][0]) > c[0] - box
            and min(t["a"][1], t["b"][1]) < c[1] + box and max(t["a"][1], t["b"][1]) > c[1] - box]
    for t in near:
        m = np.minimum(m, points_to_segments(P, t["a"][None], t["b"][None])[:, 0] - t["w"] / 2 - d / 2)
    close = [p for p in pads if abs(p["x"] - c[0]) < box + p["w"] / 2 and abs(p["y"] - c[1]) < box + p["h"] / 2]
    def to_pad(p, Q):
        if p["ball"]:
            return np.hypot(Q[..., 0] - p["x"], Q[..., 1] - p["y"]) - p["w"] / 2
        return np.hypot(np.maximum(abs(Q[..., 0] - p["x"]) - p["w"] / 2, 0), np.maximum(abs(Q[..., 1] - p["y"]) - p["h"] / 2, 0))
    for p in close:
        q = to_pad(p, P)
        m = np.where(q - h / 2 < 0.05, -1, m) if p["net"] == net else np.minimum(m, q - d / 2)
    for v in vias:
        q = np.hypot(*(P - v["p"]).T)
        m = np.minimum(m, q - h / 2 - v["h"] / 2 - HOLE + CLR)
        if net != "GND" and v["net"] != "GND":
            m = np.minimum(m, q - ANTIPAD + CLR)          # antipads of two signal or supply vias stay separate
        if v["net"] != net:
            m = np.minimum(m, q - d / 2 - v["d"] / 2)
    if stub and len(P):
        Q = c + (P - c)[:, None, :] * np.linspace(0, 1, 24)[None, :, None]
        for t in near:
            if t["layer"] == "L1":
                m = np.minimum(m, points_to_segments(Q.reshape(-1, 2), t["a"][None], t["b"][None])[:, 0].reshape(len(P), -1).min(1) - t["w"] / 2 - 0.05)
        for p in close:
            if p["net"] != net and "L1" in p["on"]:
                m = np.minimum(m, to_pad(p, Q).min(1) - 0.05)
    k = m >= CLR - 1e-6
    return P[k], m[k]


changes = [v for v in vias if not v["tag"]]
none, dist, small = [], [], []
have = [v for v in vias if v["net"] == "GND"]
for v in changes:
    near = min((float(np.hypot(*(v["p"] - g["p"]))) for g in have), default=9)
    if near <= 1.27:
        dist.append(near)
        continue
    room = in_room(v["p"], ("U301",))
    if not room and len(free_spot(v["p"], 1.27, 0.6, 0.3, "GND")[0]):
        continue
    if len(free_spot(v["p"], 1.27, 0.45, 0.2, "GND")[0]):
        if not room:
            small.append(f"{v['net']}")
        continue
    none.append(f"{v['net']} at {v['p'][0]:.2f}, {v['p'][1]:.2f}")
    if v["net"][4:-2] in rows:
        bad("ground via", none[-1])
print(f"\nlayer changes {len(changes)}. Within 1.27 mm {len(dist)} have a proposed ground via (farthest {max(dist, default=0):.2f} mm), {len(changes) - len(dist) - len(none)} more have room for one, "
      f"{len(none)} have not {none}")
if small:
    print("outside the ball field only a 0.45/0.20 via fits beside", ", ".join(small))
print(f"closest two vias {spread:.2f} mm {sp}, so antipads of {ANTIPAD} mm {'stay separate' if spread > ANTIPAD else 'MERGE'}")
if spread <= ANTIPAD:
    bad("antipads", f"{sp} are {spread:.2f} mm apart")

# DDR3L, ground and +1V35 balls beside the SYSCLK pair: one via each, all at the same time
want = [p for p in pads if p["ref"] == "U301" and p["pin"][0] in "ABCDEF" and int(p["pin"][1:]) <= 6 and (p["net"].startswith("DDR_") or p["net"] in ("GND", "+1V35", "VREF_DDR"))]
options = {}
for p in want:
    s, _ = free_spot(np.array([p["x"], p["y"]]), 1.0, 0.45, 0.2, p["net"], stub=True, step=0.1)
    options[p["pin"]] = [tuple(np.round(q, 2)) for q in s]
order, got, fail = sorted(options, key=lambda k: len(options[k])), {}, []
count = [0]
def settle(i):
    count[0] += 1
    if i == len(order) or count[0] > 40000:
        return i == len(order)
    k = order[i]
    for q in sorted(options[k], key=lambda q: abs((q[0] % 1) - 0) + abs((q[1] % 1) - 0)):
        if all(math.dist(q, g) >= 0.86 for g in got.values()):
            got[k] = q
            if settle(i + 1):
                return True
            del got[k]
    return False
ok = all(options.values()) and settle(0)
print(f"DDR3L side: {len(want)} DDR3L, VREF, +1V35 and ground balls of rows A to F, columns 1 to 6, {'all get a via of their own beside SYSCLK' if ok else 'NO complete set of via places found'}")
if not ok:
    bad("DDR3L vias", str([k for k in options if not options[k]] or "search ended"))
near = [(points_to_segments(np.array([p["x"], p["y"]]), t["a"][None], t["b"][None])[0, 0] - p["w"] / 2 - t["w"] / 2, p["pin"], p["net"]) for t in tracks if t["net"].startswith("SYSCLK_") for p in pads
        if p["ref"] == "U301" and p["net"].startswith("DDR_")]
print("SYSCLK to the nearest DDR3L ball %.3f mm (%s %s)" % min(near))

# ------------------------------------------------------------------ result
print("\nclosest copper")
for k, (g, x, y, w) in sorted(closest.items()):
    print(f"  {k:24} {g:.3f} mm  {x} / {y}  at {w}")
print("  two different pairs outside the pin fields %.3f mm  %s / %s on %s at %s" % pairs_apart)
kinds = defaultdict(list)
for k, t in errors:
    kinds[k].append(t)
print(f"\nerrors {len(errors)}")
for k, l in kinds.items():
    print(f"  {k}: {len(l)}")
    for t in l[: 60 if verbose else 12]:
        print("     ", t)
sys.exit(1 if errors else 0)
