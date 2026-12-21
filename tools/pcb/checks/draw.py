"""Draws a merged board (merge.py) or a dump as one picture per layer.

    uv run --no-project --with numpy --with shapely --with matplotlib python tools/pcb/checks/draw.py board.psv out.png L1 [x0,y0,x1,y1] [--names]
"""
import sys
import matplotlib
matplotlib.use("agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection, PatchCollection
from matplotlib.patches import Circle, PathPatch, Polygon
from matplotlib.path import Path as MP
import math, colorsys, zlib

src, out, lay = sys.argv[1:4]
box = [float(v) for v in sys.argv[4].split(",")] if len(sys.argv) > 4 and "," in sys.argv[4] else [0, 0, 100, 100]
SUPPLY = {"GND": "#9a9a9a", "+1V0": "#d9534f", "+1V8": "#5b9bd5", "+2V5": "#9b59b6", "+1V35": "#2eaa6f", "+5V0": "#e67e22", "+3V3": "#d4ac0d", "VBUS": "#c0392b"}


def col(net):
    if net in SUPPLY:
        return SUPPLY[net]
    h = zlib.crc32(net.encode()) % 997 / 997
    return colorsys.hls_to_rgb(h, 0.42, 0.75) if net else "#dddddd"


rows = [l.rstrip("\n").split("|") for l in open(src, encoding="utf-8")]
W = 15 * (box[2] - box[0]) / max(box[2] - box[0], box[3] - box[1])
H = 15 * (box[3] - box[1]) / max(box[2] - box[0], box[3] - box[1])
fig, ax = plt.subplots(figsize=(max(W, 4), max(H, 4)), dpi=100)
k = 72 * ax.get_position().width * max(W, 4) / (box[2] - box[0])
ax.set_facecolor("white")
group = {}
for t in rows:
    if t[0] == "contour" and t[1] == lay:
        group.setdefault(t[4], [t[2], []])[1].append([tuple(map(float, p.split(","))) for p in t[14].split(";") if p])
for net, cs in group.values():
    v, c = [], []
    for q in cs:
        v += q + [q[0]]; c += [MP.MOVETO] + [MP.LINETO] * (len(q) - 1) + [MP.CLOSEPOLY]
    ax.add_patch(PathPatch(MP(v, c), fc=col(net), ec=col(net), lw=.3, alpha=.33, zorder=1))
for t in rows:
    if t[0] == "pad" and (t[1] == lay or t[1] == "ALL"):
        x, y, w, h, r = float(t[5]), float(t[6]), float(t[9]), float(t[10]), math.radians(float(t[11] or 0))
        if t[13] == "1" and abs(w - h) < 1e-6:
            ax.add_patch(Circle((x, y), w / 2, fc=col(t[2]), alpha=.75, zorder=2))
        else:
            ax.add_patch(Polygon([(x + a * w / 2 * math.cos(r) - b * h / 2 * math.sin(r), y + a * w / 2 * math.sin(r) + b * h / 2 * math.cos(r)) for a, b in ((1, 1), (-1, 1), (-1, -1), (1, -1))], fc=col(t[2]), alpha=.75, zorder=2))
for t in rows:
    if t[0] == "track" and t[1] == lay:
        ax.plot([float(t[5]), float(t[7])], [float(t[6]), float(t[8])], color=col(t[2]), lw=float(t[9]) * k, solid_capstyle="round", zorder=3)
    if t[0] == "via":
        x, y = float(t[5]), float(t[6])
        ax.add_patch(Circle((x, y), float(t[9]) / 2, fc=col(t[2]), ec="k", lw=.3, zorder=4)); ax.add_patch(Circle((x, y), float(t[12]) / 2, fc="white", zorder=5))
if "--names" in sys.argv:
    c = {}
    for t in rows:
        if t[0] == "pad" and t[3] and (t[1] == lay or t[1] == "ALL"):
            c.setdefault(t[3], []).append((float(t[5]), float(t[6])))
    for n, p in c.items():
        x, y = sum(a for a, _ in p) / len(p), sum(b for _, b in p) / len(p)
        if box[0] < x < box[2] and box[1] < y < box[3]:
            ax.text(x, y, n, fontsize=6.5, ha="center", va="center", zorder=9, weight="bold")
ax.set_xlim(box[0], box[2]); ax.set_ylim(box[1], box[3]); ax.set_aspect("equal"); ax.grid(alpha=.15)
ax.set_title(f"{lay}, seen from the top, mm", fontsize=9)
fig.savefig(out, bbox_inches="tight"); print(out)
