"""Picture of a window of the board with the copper files on it.
  uv run --no-project --with numpy --with shapely --with matplotlib python draw.py x0 y0 x1 y1 out.png [L1,L3,L6] [psv ...]"""
import sys, math, json
from pathlib import Path
import matplotlib
matplotlib.use("agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MP, Circle
from shapely.geometry import LineString
import geo

COL = {"L1": "#c0392b", "L3": "#1f8a4c", "L6": "#2050c0", "L4": "#c08a00", "L2": "#888888", "L5": "#888888"}


def draw(win, out, layers=("L1", "L3", "L6"), files=(), moves=None, scale=None, labels=True, l4=False):
    b = geo.load(moves)
    x0, y0, x1, y1 = win
    s = scale or min(40.0, 2000 / max(x1 - x0, y1 - y0))
    fig = plt.figure(figsize=((x1 - x0) * s / 100, (y1 - y0) * s / 100), dpi=100)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect("equal")
    for v in range(math.ceil(x0), int(x1) + 1):
        ax.axvline(v, color="#eee" if v % 5 else "#ccc", lw=0.5, zorder=0); ax.text(v, y0 + 0.02, str(v), fontsize=6, color="#999")
    for v in range(math.ceil(y0), int(y1) + 1):
        ax.axhline(v, color="#eee" if v % 5 else "#ccc", lw=0.5, zorder=0); ax.text(x0 + 0.02, v, str(v), fontsize=6, color="#999")
    if l4:
        for net, rings in geo.l4_shapes():
            for r in rings:
                ax.add_patch(MP(r, closed=True, fc="none", ec="#c08a00", lw=1.2, ls="--", zorder=1)); ax.text(*r[0], net, fontsize=6, color="#c08a00")
    for ref, c in b["courtyards"].items():
        g = c["geom"]
        ax.add_patch(MP(list(g.exterior.coords), closed=True, fc="none", ec="#8888ff" if c["layer"] == "L1" else "#88cccc", lw=0.6, ls="-" if c["layer"] == "L1" else ":", zorder=1))
        q = g.centroid
        if x0 < q.x < x1 and y0 < q.y < y1:
            ax.text(q.x, g.bounds[3], ref, fontsize=6, color="#4444cc", ha="center", va="top", zorder=9)
    for p in b["pads"]:
        if not (x0 - 2 < p.x < x1 + 2 and y0 - 2 < p.y < y1 + 2):
            continue
        fc = "#dcb46e" if p.layer == "L1" else "#b0c4b0" if p.layer == "L6" else "#d0a0d0"
        if p.net == "GND": fc = "#aaaaaa"
        ax.add_patch(MP(list(p.geom.exterior.coords), closed=True, fc=fc, ec="#555", lw=0.4, zorder=2, alpha=0.55))
        if labels:
            small = min(p.w, p.h) < 0.3
            ax.text(p.x, p.y, f"{p.name}\n{p.net}" if p.ref in geo.BIG else p.net, fontsize=4 if s < 60 else 6, ha="center", va="center", zorder=8, rotation=90 if small and p.h > p.w else 0)
    for f in files:
        for r in geo.read_psv(f):
            k, lay = r[0], r[1]
            if k in ("track",) and lay in layers:
                l = LineString([(float(r[5]), float(r[6])), (float(r[7]), float(r[8]))]).buffer(float(r[9]) / 2)
                ax.add_patch(MP(list(l.exterior.coords), closed=True, fc=COL[lay], ec="none", alpha=0.6, zorder=4))
            elif k == "arc" and lay in layers:
                pts = geo.arc_pts(float(r[5]), float(r[6]), float(r[10]), float(r[7]), float(r[8]))
                l = LineString(pts).buffer(float(r[9]) / 2)
                ax.add_patch(MP(list(l.exterior.coords), closed=True, fc=COL[lay], ec="none", alpha=0.6, zorder=4))
            elif k == "via":
                ax.add_patch(Circle((float(r[5]), float(r[6])), float(r[9]) / 2, fc="#333" if r[2] == "GND" else "#e08030" if "GND" not in r[2] else "k", ec="k", lw=0.3, zorder=5, alpha=0.8))
                ax.add_patch(Circle((float(r[5]), float(r[6])), float(r[12]) / 2, fc="w", ec="none", zorder=6))
            elif k == "poly" and lay in layers:
                pts = [tuple(map(float, q.split(","))) for q in r[14].strip(";").split(";")]
                ax.add_patch(MP(pts, closed=True, fc=COL[lay], ec=COL[lay], lw=0.8, alpha=0.18, zorder=3))
            elif k == "cutout":
                pts = [tuple(map(float, q.split(","))) for q in r[14].strip(";").split(";")]
                ax.add_patch(MP(pts, closed=True, fc="none", ec="k", lw=0.8, ls=":", zorder=3))
    fig.savefig(out); plt.close(fig)


if __name__ == "__main__":
    a = sys.argv[1:]
    win = tuple(map(float, a[:4]))
    lay = a[5].split(",") if len(a) > 5 else ["L1", "L3", "L6"]
    files = a[6:]
    mv = geo.moves_of(files)
    draw(win, a[4], lay, files, mv, l4="L4" in lay)
