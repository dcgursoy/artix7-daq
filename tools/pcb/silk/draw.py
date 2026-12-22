"""Picture of the silkscreen as printed, over the pads and part bodies.  draw.py out.png [x0,y0,x1,y1] [--bottom]
Texts come from silk.psv, drawn in a font that is stretched to their measured width."""
import sys
from pathlib import Path
import matplotlib
matplotlib.use("agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Arc, PathPatch, Polygon
from matplotlib.textpath import TextPath
from matplotlib.transforms import Affine2D
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "checks"))
import boardlib as B
W = Path(r"C:\Users\Public\altium_mcp\artix7")
bot = "--bottom" in sys.argv
v = [float(a) for a in sys.argv[2].split(",")] if len(sys.argv) > 2 and "," in sys.argv[2] else [0, -1, 100, 100]
f = lambda s: float(s or 0)
size = {}
for l in open(W / "silk_sizes.psv", encoding="utf-8"):
    t = l.rstrip("\n").split("|")
    size[(t[1], t[6])] = (f(t[2]) - f(t[7]), f(t[0]))
fig = plt.figure(figsize=(14, 14 * (v[3] - v[1]) / (v[2] - v[0])), dpi=110)
ax = fig.add_axes([0, 0, 1, 1]); ax.set_facecolor("#0d3b22")
k = 14 * 72 / (v[2] - v[0])
lay, over = ("L6", "Bottom Overlay") if bot else ("L1", "Top Overlay")
for l in open(B.DUMP, encoding="utf-8"):
    t = l.rstrip("\n").split("|")
    if t[0] == "pad" and t[1] in (lay, "ALL"):
        ax.add_patch(Polygon(list(B.pad_shape(f(t[5]), f(t[6]), f(t[9]), f(t[10]), f(t[11]), int(t[13] or 2)).exterior.coords), fc="#c9a24a", zorder=2))
    elif t[0] == "track" and t[1] == "Mechanical Layer 13":
        ax.plot([f(t[5]), f(t[7])], [f(t[6]), f(t[8])], color="#5fa37c", lw=.5, zorder=1)
    elif t[0] == "track" and t[1] == over:
        ax.plot([f(t[5]), f(t[7])], [f(t[6]), f(t[8])], color="w", lw=f(t[9]) * k, zorder=3, solid_capstyle="round")
    elif t[0] == "arc" and t[1] == over:
        ax.add_patch(Arc((f(t[5]), f(t[6])), 2 * f(t[10]), 2 * f(t[10]), theta1=f(t[7]), theta2=f(t[8]), color="w", lw=f(t[9]) * k, zorder=3))
fp = FontProperties(family="DejaVu Sans")
for l in open(HERE / "silk.psv", encoding="utf-8").read().splitlines()[1:]:
    t = l.split("|")
    if t[9] == "1" and t[3] == lay:
        w, h = size[(t[1], t[7])]
        p = TextPath((0, 0), t[1], size=1, prop=fp); b = p.get_extents()
        m = Affine2D().translate(-(b.x0 + b.x1) / 2, -(b.y0 + b.y1) / 2).scale(w / b.width * (-1 if bot else 1), h / b.height).rotate_deg(f(t[6])).translate(f(t[4]), f(t[5]))
        ax.add_patch(PathPatch(m.transform_path(p), fc="#ffe680" if t[0] == "text" else "w", lw=0, zorder=4))
ax.set_xlim(v[2], v[0]) if bot else ax.set_xlim(v[0], v[2])
ax.set_ylim(v[1], v[3]); ax.set_xticks([]); ax.set_yticks([])
fig.savefig(sys.argv[1])
