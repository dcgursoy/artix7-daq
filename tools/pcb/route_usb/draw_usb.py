"""Picture of an area of a merged board.   draw_usb.py x0,y0,x1,y1 out.png [layers, default L1] [merged.psv] [--pours]"""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/pcb/checks"))
import boardlib as B
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as Pg, Circle
from matplotlib.path import Path as MP
from matplotlib.patches import PathPatch
import numpy as np
a = [x for x in sys.argv[1:] if not x.startswith("--")]
x0, y0, x1, y1 = map(float, a[0].split(","))
lay = a[2].split(",") if len(a) > 2 else ["L1"]
bd = B.Board(a[3] if len(a) > 3 else str(Path(B.DUMP).with_name("merged_usb.psv")))
COL = {"L1": "#c0392b", "L3": "#1e8449", "L6": "#2457c5", "L4": "#b7950b", "L2": "#777777", "L5": "#777777"}
SP = {"GND": "#8a8a8a", "+3V3": "#d98e04", "+5V0": "#b03a9e", "VBUS": "#8e44ad", "FT_VCORE": "#0e8f8f", "FT_VPHY": "#3c9d3c", "FT_VPLL": "#3c9d3c", "+1V0": "#d35400", "+1V35": "#5b8fd6"}
s = 1500 / max(x1 - x0, y1 - y0) / 100
fig, ax = plt.subplots(figsize=((x1 - x0) * s, (y1 - y0) * s), dpi=100)
pp = 72 * s


def area(g, **k):
    for p in getattr(g, "geoms", [g]):
        if p.geom_type == "Polygon" and not p.is_empty:
            v, c = [], []
            for r in [p.exterior, *p.interiors]:
                q = np.asarray(r.coords)
                v.append(q); c += [MP.MOVETO] + [MP.LINETO] * (len(q) - 2) + [MP.CLOSEPOLY]
            ax.add_patch(PathPatch(MP(np.concatenate(v), c), **k))


view = B.box(x0, y0, x1, y1)
if "--pours" in sys.argv:
    for r in bd.areas:
        if r.layer in lay and r.geom.intersects(view):
            area(r.geom, fc=SP.get(r.net, COL[r.layer]), ec=SP.get(r.net, "k"), alpha=.28, lw=.6)
for p in bd.pads:
    if p.geom.intersects(view) and (p.hole or "L1" in p.layers and "L1" in lay or "L6" in p.layers and "L6" in lay or lay == ["L6"]):
        on = p.hole or lay[0] in p.layers or len(lay) > 1
        area(p.geom, fc=SP.get(p.net, "#e8b4ac" if p.net else "#dddddd"), ec="#555555", lw=.5, alpha=.75 if on else .15, zorder=2)
        if on and pp * min(p.geom.bounds[2] - p.geom.bounds[0], p.geom.bounds[3] - p.geom.bounds[1]) > 11:
            ax.text(p.x, p.y, p.name + "\n" + p.net[-9:], fontsize=min(6.5, pp * .16), ha="center", va="center", zorder=9)
        if p.hole:
            ax.add_patch(Circle((p.x, p.y), p.hole / 2, fc="w", ec="k", lw=.4, zorder=5))
for l in reversed(lay):
    for t in bd.tracks:
        if t.layer == l and t.line.intersects(view):
            area(t.line.buffer(t.w / 2, 6), fc=SP.get(t.net, COL[l]) if l == "L1" else COL[l], ec="k", lw=.25, alpha=.85 if l == lay[0] else .55, zorder=4 if l == lay[0] else 3)
for v in bd.vias:
    if x0 < v.x < x1 and y0 < v.y < y1:
        ax.add_patch(Circle((v.x, v.y), v.d / 2, fc=SP.get(v.net, "#f4d03f"), ec="k", lw=.5, zorder=6))
        ax.add_patch(Circle((v.x, v.y), v.hole / 2, fc="w", ec="k", lw=.3, zorder=7))
for r, c in bd.comps.items():
    if x0 < c[0] < x1 and y0 < c[1] < y1:
        ax.text(c[0], c[1], r, fontsize=8, color="navy", weight="bold", ha="center", va="center", zorder=10, alpha=.8)
ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect("equal")
step = 1 if x1 - x0 < 25 else 2
ax.set_xticks(np.arange(np.ceil(x0), x1, step)); ax.set_yticks(np.arange(np.ceil(y0), y1, step)); ax.grid(alpha=.25, lw=.4); ax.tick_params(labelsize=7)
fig.subplots_adjust(.03, .03, .995, .995)
fig.savefig(a[1])
