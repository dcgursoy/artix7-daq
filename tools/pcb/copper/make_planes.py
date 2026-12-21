"""planes.psv: solid ground on L2 and L5, the rail shapes of docs/layout/l4_regions.json and ground round them on L4.

    python tools/pcb/copper/make_planes.py [--outer]       --outer adds the ground pours on L1, L3 and L6, once all routing is in
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EDGE, R = 0.30, 3.0            # copper to edge, corner radius of the board


def board(inset=EDGE):
    r, pts = R - inset, []
    for cx, cy, a0 in ((97, 97, 0), (3, 97, 90), (3, 3, 180), (97, 3, 270)):
        pts += [(cx + r * math.cos(math.radians(a0 + 15 * k)), cy + r * math.sin(math.radians(a0 + 15 * k))) for k in range(7)]
    return pts


def poly(layer, net, name, prio, pts):
    return f"poly|{layer}|{net}||{name}|||||{prio}||||0|" + ";".join(f"{x:.4f},{y:.4f}" for x, y in pts) + ";"


rows = ["# written by make_planes.py", poly("L2", "GND", "L2_GND", 9, board()), poly("L5", "GND", "L5_GND", 9, board())]
for net, shape in json.loads((HERE.parents[2] / "docs/layout/l4_regions.json").read_text())["regions"].items():
    for i, p in enumerate(shape if isinstance(shape[0][0], list) else [shape]):
        rows.append(poly("L4", net, f"L4_{net.strip('+')}" + (f"_{i}" if i else ""), 1, p))
rows.append(poly("L4", "GND", "L4_GND", 9, board()))
if "--outer" in sys.argv:
    rows += [poly(l, "GND", f"{l}_GND", 9, board()) for l in ("L1", "L3", "L6")]
(HERE / "planes.psv").write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
print(len(rows) - 1, "pours")
