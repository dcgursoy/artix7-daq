"""Numbers of the analog list of docs/layout_plan.md section 7, measured on the merged board.

  uv run --no-project --with numpy --with shapely python tools/pcb/route_analog/measure.py [merged.psv]"""
import math
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "checks"))
import boardlib as B
from boardlib import Point, unary_union

PS = 6.01                      # ps per mm of a single line on L1, layout_plan.md section 2
bd = B.Board(sys.argv[1] if len(sys.argv) > 1 else str(Path(B.DUMP).with_name("merged_analog.psv")))
graphs = {}
sec = lambda net, a, b: B.Section(bd, net, B.pinset([a]), B.pinset([b]), graphs)
pin = lambda s: bd.pin[s][0]

print("signal path from the amplifier pin to the ADC pin, mm on L1 between pad centres")
HALF = {
    "CH1 P": [("CH1_OUTP", "U502.11", "R506.1"), ("CH1_F1P", "R506.2", "L501.1"), ("CH1_F2P", "L501.2", "R509.1"), ("ADC_INP_A", "R509.2", "U501.29")],
    "CH1 N": [("CH1_OUTN", "U502.10", "R507.1"), ("CH1_F1N", "R507.2", "L502.1"), ("CH1_F2N", "L502.2", "R510.1"), ("ADC_INM_A", "R510.2", "U501.30")],
    "CH2 P": [("CH2_OUTP", "U503.11", "R526.1"), ("CH2_F1P", "R526.2", "L503.1"), ("CH2_F2P", "L503.2", "R529.1"), ("ADC_INP_B", "R529.2", "U501.19")],
    "CH2 N": [("CH2_OUTN", "U503.10", "R527.1"), ("CH2_F1N", "R527.2", "L504.1"), ("CH2_F2N", "L504.2", "R530.1"), ("ADC_INM_B", "R530.2", "U501.20")]}
tot = {}
for h, legs in HALF.items():
    v = [sum(sec(*l).mm.values()) for l in legs]
    tot[h] = sum(v)
    print(f"  {h}  out {v[0]:.2f}  F1 {v[1]:.2f}  F2 {v[2]:.2f}  ADC {v[3]:.2f}  sum {tot[h]:.2f}   open {[l[0] for l in legs if sec(*l).open]}")
for c in "12":
    d = tot[f"CH{c} P"] - tot[f"CH{c} N"]
    print(f"  channel {c}: P - N = {d:+.2f} mm = {d * PS:+.1f} ps")

print("summing junctions, all track of the net (centre lines) and the part of it outside pads")
for c, u in (("1", "U502"), ("2", "U503")):
    for n in ("SJP", "SJN", "FBP", "FBN"):
        tr, pads, *_ = bd.bynet[f"CH{c}_{n}"]
        g = unary_union([t.line for t in tr])
        print(f"  CH{c}_{n}  {g.length:.2f} mm, outside pads {g.difference(unary_union([p.geom for p in pads])).length:.2f} mm")

print("capacitor to pin, pad centre to pad centre and copper to copper")
for c, u, k in (("1", "U502", 0), ("2", "U503", 20)):
    C = lambda n: f"C{n + k}"
    for what, cap, pins in ((f"Vs+ {C(506)}", C(506) + ".2", (5, 6, 7, 8)), (f"Vs- {C(507)}", C(507) + ".2", (13, 14, 15, 16)),
                            (f"Vs- of {C(508)}", C(508) + ".1", (13, 14, 15, 16)), (f"Vs+ of {C(508)}", C(508) + ".2", (5, 6, 7, 8)), (f"VOCM {C(505)}", C(505) + ".2", (9,))):
        p = pin(cap)
        q = min((pin(f"{u}.{i}") for i in pins), key=lambda q: math.dist((p.x, p.y), (q.x, q.y)))
        print(f"  {u} {what:14} {math.dist((p.x, p.y), (q.x, q.y)):.2f}  {p.geom.distance(q.geom):.2f}")
for cap, q in (("C541.2", 16), ("C542.2", 22), ("C543.2", 34), ("C544.2", 33), ("C545.2", 1), ("C546.2", 48), ("C547.2", 23)):
    p, q = pin(cap), pin(f"U501.{q}")
    print(f"  U501.{q.name} {cap:14} {math.dist((p.x, p.y), (q.x, q.y)):.2f}  {p.geom.distance(q.geom):.2f}")

print("ADC clock tracks between Y601 and U501, distance to everything that is not the clock, its own parts or ground")
CLK = {"ADC_CLK_P", "ADC_CLK_N", "ADC_CLK_OSC_P", "ADC_CLK_OSC_N"}
clk = unary_union([t.line.buffer(t.w / 2) for t in bd.tracks if t.net in CLK])
pads = unary_union([p.geom for p in bd.pads if p.net in CLK and p.ref != "U501"])
near = []
for p in bd.pads:
    if p.net not in CLK and "L1" in p.layers and p.ref not in ("Y601", "R601", "C603", "C604", "U501"):
        near.append((p.geom.distance(clk), p.geom.distance(pads), f"{p.ref}.{p.name} {p.net}"))
for t in bd.tracks:
    if t.net not in CLK and t.layer == "L1":
        g = t.line.buffer(t.w / 2)
        near.append((g.distance(clk), g.distance(pads), f"track {t.net}"))
for v in bd.vias:
    g = Point(v.x, v.y).buffer(v.d / 2)
    near.append((g.distance(clk), g.distance(pads), f"via {v.net}"))
best = {}
for a, b, n in near:
    if n not in best or min(a, b) < min(best[n]):
        best[n] = (min(a, best.get(n, (9, 9))[0]), min(b, best.get(n, (9, 9))[1]))
for n, (a, b) in sorted(best.items(), key=lambda q: min(q[1]))[:16]:
    print(f"  {n:28} to the clock tracks {a:.2f}, to the clock pads {b:.2f}")

print("angle of the ADC inputs to the clock at U501")
def direction(net, y0=73.75, y1=74.4):
    g = [t.line for t in bd.tracks if t.net == net and t.layer == "L1"]
    out = []
    for l in g:
        (x0, a), (x1, b) = l.coords[0], l.coords[-1]
        if l.length > 0.3 and abs(x0 - 60) < 9 and abs(x1 - 60) < 9:
            out.append(f"{math.degrees(math.atan2(b - a, x1 - x0)) % 180:.0f} deg {l.length:.2f} mm")
    return ", ".join(out)
for n in ("ADC_INP_A", "ADC_INM_A", "ADC_INP_B", "ADC_INM_B"):
    print(f"  {n}: {direction(n)}")

print("vias in the thermal pads")
for q in ("U501.65", "U502.17", "U503.17"):
    p = pin(q)
    v = [x for x in bd.vias if x.net == "GND" and p.geom.covers(Point(x.x, x.y))]
    print(f"  {q}: {len(v)} of {v[0].hole:.1f} mm, worth {sum(x.hole for x in v) / 0.2:.0f} of 0.2 mm")

print("openings in L2 over the pads that have to be clear")
cut = {l: unary_union([g for a, g in bd.cutouts if a == l]) for l in ("L1", "L2", "L3")}
gnd = {l: unary_union([a.geom for a in bd.areas if a.layer == l and a.kind == "pour"]) for l in B.CU}
for u, rs in (("U502", ("R502.2", "R503.2", "R504.1", "R504.2", "R505.1", "R505.2", "D501.3", "R506.1", "R507.1")),
              ("U503", ("R522.2", "R523.2", "R524.1", "R524.2", "R525.1", "R525.2", "D502.3", "R526.1", "R527.1"))):
    for q in [f"{u}.{i}" for i in (1, 2, 3, 4, 10, 11)] + list(rs):
        g = pin(q).geom
        c = {l: g.intersection(gnd[l]).area / g.area for l in ("L2", "L3", "L4", "L5", "L6")}
        if c["L2"] > 0.02 or c["L3"] > 0.02 or c["L5"] < 0.98:
            print(f"  {q}: share over copper " + " ".join(f"{l} {v:.2f}" for l, v in c.items()))
    print(f"  {u}: checked, copper under the named pads is listed above when there is any on L2 or L3 or a hole in L5")

print("analog nets to noisy nets on the same layer")
import re
cls = {}
for l in (B.ROOT / "tools/pcb/rules/classes.txt").read_text(encoding="utf-8").splitlines():
    t = l.split("|")
    if t[0] == "N":
        cls[t[1]] = set(t[2].split())
def shapes(names):
    o = []
    for t in bd.tracks:
        if t.net in names:
            o.append((t.net, {t.layer}, t.line.buffer(t.w / 2)))
    for v in bd.vias:
        if v.net in names:
            o.append((v.net, set(B.CU), Point(v.x, v.y).buffer(v.d / 2)))
    for p in bd.pads:
        if p.net in names:
            o.append((p.net, p.layers, p.geom))
    return o
a, n = shapes(cls["ANALOG"]), shapes(cls["NOISY"])
d = sorted((x[2].distance(y[2]), x[0], y[0]) for x in a for y in n if x[1] & y[1] and x[2].distance(y[2]) < 4)
seen = set()
for v, x, y in d:
    if (x, y) not in seen and len(seen) < 6:
        seen.add((x, y))
        print(f"  {x} to {y}: {v:.2f} mm")
