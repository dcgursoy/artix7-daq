"""Picture of one layer of a merged board (merge.py), pads, tracks, vias and pours in the colour of their net.

    uv run --no-project --with numpy --with shapely --with matplotlib python tools/pcb/route_power/draw_power.py merged.psv out.png L1 x0 y0 x1 y1 [scale]"""
import sys
from pathlib import Path
import matplotlib
matplotlib.use("agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path as MP
from matplotlib.patches import PathPatch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))
import boardlib as B
from shapely.geometry import Point, box

COL = {"GND": "#9aa7a0", "+5V0": "#e05a7a", "VBUS": "#b0338f", "+1V0": "#e8743b", "+1V8": "#8a63d2", "+1V35": "#3b83d6", "+3V3": "#d9a320", "+2V5": "#35a06a"}


def col(net):
    if net in COL:
        return COL[net]
    if net.startswith("SW_"):
        return "#d11f1f"
    if net.startswith(("FB_", "SS_")):
        return "#0b8f8f"
    return "#2d6b2f" if net else "#cccccc"


def show(ax, g, **kw):
    for p in getattr(g, "geoms", [g]):
        if p.geom_type != "Polygon" or p.is_empty:
            continue
        v, c = [], []
        for r in [p.exterior, *p.interiors]:
            q = list(r.coords)
            v += q
            c += [MP.MOVETO] + [MP.LINETO] * (len(q) - 2) + [MP.CLOSEPOLY]
        ax.add_patch(PathPatch(MP(v, c), **kw))


def main():
    path, out, layer = sys.argv[1:4]
    x0, y0, x1, y1 = map(float, sys.argv[4:8])
    k = float(sys.argv[8]) if len(sys.argv) > 8 else 0.9
    bd, fr = B.Board(path), box(x0, y0, x1, y1)
    fig = plt.figure(figsize=((x1 - x0) * k, (y1 - y0) * k), dpi=100)
    ax = fig.add_axes([0.03, 0.03, 0.96, 0.94])
    for a in bd.areas:
        if a.layer == layer and a.geom.intersects(fr):
            show(ax, a.geom.intersection(fr), fc=col(a.net), ec=col(a.net), alpha=0.42, lw=0.6)
    for t in bd.tracks:
        if t.layer == layer and t.line.intersects(fr):
            show(ax, t.line.buffer(t.w / 2), fc=col(t.net), ec="none", alpha=0.9)
    for p in bd.pads:
        if layer in p.layers and p.geom.intersects(fr):
            show(ax, p.geom, fc=col(p.net), ec="k", lw=0.5, alpha=0.95)
            if k > 0.6:
                ax.text(p.x, p.y, f"{p.ref}.{p.name}\n{p.net}", fontsize=4.2 * k, ha="center", va="center", clip_on=True)
        elif layer == "L6" and p.geom.intersects(fr):
            show(ax, p.geom, fc="none", ec="#bbbbbb", lw=0.4)
    for v in bd.vias:
        if fr.contains(Point(v.x, v.y)):
            show(ax, Point(v.x, v.y).buffer(v.d / 2), fc=col(v.net), ec="k", lw=0.7)
            show(ax, Point(v.x, v.y).buffer(v.hole / 2), fc="white", ec="k", lw=0.3)
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect("equal"); ax.grid(alpha=0.25)
    ax.set_xticks(range(int(x0), int(x1) + 1)); ax.set_yticks(range(int(y0), int(y1) + 1)); ax.tick_params(labelsize=6)
    ax.set_title(f"{layer}", fontsize=8)
    fig.savefig(out)


main()
