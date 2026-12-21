"""Narrowest copper of REG_OUT and DVDD33 between U701 and its parts, on the poured board: widest disc that still gets through.
  uv run --no-project --with numpy --with shapely python widths.py merged.psv"""
import sys
import geo, boardlib as B
from shapely.geometry import Point, box
from shapely.ops import unary_union
bd = B.Board(sys.argv[1])
def copper(net, l, zone):
    g = [a.geom for a in bd.areas if a.net == net and a.layer == l and a.kind == "pour"] + [t.line.buffer(t.w / 2) for t in bd.tracks if t.net == net and t.layer == l]
    g += [p.geom for p in bd.pads if p.net == net and l in p.layers]
    return unary_union(g).intersection(zone)
def neck(g, a, b):
    lo, hi = 0.0, 4.0
    for _ in range(30):
        m = (lo + hi) / 2
        q = g.buffer(-m / 2, 16)
        parts = getattr(q, "geoms", [q])
        ok = any(not p.is_empty and p.distance(a) < m / 2 + 0.02 and p.distance(b) < m / 2 + 0.02 for p in parts)
        lo, hi = (m, hi) if ok else (lo, m)
    return lo
P = {f"{p.ref}.{p.name}": p.geom for p in bd.pads}
z = box(64, 21, 70.2, 31.4)
for name, net, a, b in (("REG_OUT, L701.1 to the copper at pin 30", "PHY_REG_OUT", P["L701.1"], box(68.5, 29.0, 69.4, 29.6)), ("REG_OUT to pin 30 itself", "PHY_REG_OUT", P["L701.1"], P["U701.30"]),
                        ("DVDD33, C701 to 0.9 mm before the pins", "+3V3", P["C701.2"], box(68.1, 30.3, 68.3, 30.9)), ("DVDD33, C702 to 0.9 mm before the pins", "+3V3", P["C702.2"], box(68.1, 30.3, 68.3, 30.9)),
                        ("DVDD33 to pin 29", "+3V3", P["C701.2"], P["U701.29"]), ("DVDD_RG to pin 28", "+3V3", P["C715.2"], P["U701.28"]), ("+1V0_PHY, L701.2 to C706.2", "+1V0_PHY", P["L701.2"], P["C706.2"])):
    g = copper(net, "L1", z)
    print(f"{name:45} {neck(g, a, b):.2f} mm, vias of the net in it: {sum(v.net == net and g.covers(Point(v.x, v.y)) for v in bd.vias)}")
print("pin 30 to L701.1, pad to pad", round(P["U701.30"].distance(P["L701.1"]), 2), " centre", round(P["U701.30"].centroid.distance(P["L701.1"].centroid), 2))
for r, q in (("C701.2", "U701.29"), ("C702.2", "U701.29"), ("C715.2", "U701.28"), ("C706.2", "L701.2"), ("C707.2", "L701.2")):
    print(r, "to", q, round(P[r].distance(P[q]), 2), "mm")
print("REG_OUT area", round(sum(a.geom.area for a in bd.areas if a.net == "PHY_REG_OUT" and a.kind == "pour"), 1), "mm2")
