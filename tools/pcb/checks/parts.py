"""Overlapping courtyards on both sides of the board, read from the dump. parts.py [board.psv]
route_analog/courtyards.py looks at planned moves on the top side. This one takes the lines that are really on the board."""
import sys
import boardlib as B
from shapely.geometry import MultiPoint

ACCEPTED = {("C303", "C344")}      # 0.325 mm between the pads. DDR_DQ10 and VREF_DDR leave no other place (design log, Dec 22)
rows = [l.rstrip("\n").split("|") for l in open(sys.argv[1] if len(sys.argv) > 1 else B.DUMP, encoding="utf-8")]
side = {r[3]: r[1] for r in rows if r[0] == "comp"}
pts = {}
for r in rows:
    if r[0] == "track" and r[1] == "Mechanical Layer 15" and r[3]:
        pts.setdefault(r[3], []).extend([(float(r[5]), float(r[6])), (float(r[7]), float(r[8]))])
hull, bad = {k: MultiPoint(v).convex_hull for k, v in pts.items()}, 0
names = sorted(hull)
for i, a in enumerate(names):
    for b in names[i + 1:]:
        o = hull[a].intersection(hull[b])
        if side[a] == side[b] and o.area > 1e-3:
            ok = (a, b) in ACCEPTED
            bad += not ok
            print("accepted" if ok else "FAIL", a, b, side[a], f"{o.area:.2f} mm2")
print(f"{len(names)} parts, {len(side) - len(names)} without a courtyard, {bad} failures")
sys.exit(bool(bad))
