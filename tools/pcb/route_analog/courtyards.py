"""Overlapping courtyards of the parts that a copper file moves. courtyards.py [file ...], default all copper files."""
import math
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "checks"))
import boardlib as B
from shapely.affinity import rotate, translate
from shapely.geometry import Polygon

MIL = 0.0254
fp, cur = {}, None
for l in open(B.ROOT / "tools/pcb/footprints_spec.txt", encoding="utf-8"):
    t = l.rstrip("\n").split("|")
    if t[0] == "FOOTPRINT":
        cur = fp.setdefault(t[1], [])
    elif t[0] == "TRACK" and t[-1] == "Mechanical Layer 15":
        cur.append((float(t[1]) * MIL, float(t[2]) * MIL))
bd = B.Board(B.DUMP)
files = sys.argv[1:] or sorted((HERE.parent / "copper").glob("*.psv"))
pos, moved = {r: (x, y, a, f) for r, (x, y, a, lay, f) in bd.comps.items() if lay == "L1"}, set()
for f in files:
    for l in Path(f).read_text(encoding="utf-8").splitlines():
        t = l.split("|")
        if t[0] == "move" and t[3] in pos:
            pos[t[3]] = (float(t[5]), float(t[6]), float(t[11] or 0), pos[t[3]][3])
            moved.add((t[3]))
            d = math.dist(pos[t[3]][:2], bd.comps[t[3]][:2])
            turn = (pos[t[3]][2] - bd.comps[t[3]][2]) % 360
            print(f"{Path(f).stem:8} {t[3]:5} moved {d:.2f} mm" + (f", turned {turn:.0f}" if turn else ""))
g = {r: translate(rotate(Polygon(fp[f]), a, origin=(0, 0)), x, y) for r, (x, y, a, f) in pos.items() if len(fp.get(f, [])) > 2}
bad = 0
for r in sorted(moved):
    for q in g:
        if q != r and not (q in moved and q < r):
            i = g[r].intersection(g[q]).area
            if i > 1e-3:
                bad += 1
                print(f"OVERLAP {r} {q} {i:.3f} mm2")
print(bad, "overlaps")
