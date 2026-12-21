"""Picture of copper files over the pads, one panel per signal layer.
  uv run --no-project --with shapely --with numpy --with matplotlib python tools/pcb/route_slow/draw.py out.png [file.psv ...] [--area x1,y1,x2,y2] [--one] [--hi pattern]
--one puts all layers in one panel, --hi draws the files that match in strong colours and the rest pale. Default files: all of tools/pcb/copper"""
import sys, re, argparse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))
import boardlib as B, merge
import matplotlib; matplotlib.use("agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as P, Circle
from matplotlib.collections import PatchCollection, LineCollection
ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("files", nargs="*"); ap.add_argument("--area", default="0,0,100,100"); ap.add_argument("--one", action="store_true")
ap.add_argument("--hi", default="slow|fanout"); ap.add_argument("--names", action="store_true"); ap.add_argument("--size", type=float, default=16); ap.add_argument("--layers", default="L1,L3,L6")
a = ap.parse_args()
x0, y0, x1, y1 = map(float, a.area.split(","))
files = a.files or merge.default_files()
rows, bad = merge.merge(B.DUMP, files)
bd = B.Board(rows)
print(*bad, sep="\n")
COL = {"L1": "#d62728", "L3": "#1f77b4", "L6": "#2ca02c"}
layers = a.layers.split(",")
groups = [layers] if a.one else [[l] for l in layers]
f, ax = plt.subplots(1, len(groups), figsize=(a.size * len(groups), a.size * (y1 - y0) / (x1 - x0) + .4), squeeze=False)
for g, x in zip(groups, ax[0]):
    s = a.size * 72 / (x1 - x0) * .97
    for name, net, lay, poured, pg in bd.polys:
        if lay in g and net != "GND": x.add_patch(P(list(pg.exterior.coords), fc=COL[lay], alpha=.13, ec=COL[lay], lw=.5))
        if lay == "L4" and net != "GND" and "L3" in g: x.add_patch(P(list(pg.exterior.coords), fill=False, ec="orange", lw=1.2))
    x.add_collection(PatchCollection([P(list(p.geom.exterior.coords)) for p in bd.pads if p.layers & set(g)], fc="#c9b37a", ec="#8a7a4a", lw=.3))
    for hi in (False, True):
        for l in g:
            t = [t for t in bd.tracks if t.layer == l and bool(re.search(a.hi, t.src)) == hi]
            x.add_collection(LineCollection([list(q.line.coords) for q in t], linewidths=[q.w * s for q in t], colors=COL[l] if hi else "#888888", alpha=.8, capstyle="round"))
        v = [v for v in bd.vias if bool(re.search(a.hi, v.src)) == hi]
        x.add_collection(PatchCollection([Circle((q.x, q.y), q.d / 2) for q in v], fc="#7b3fa0" if hi else "#aaaaaa", lw=0))
        x.add_collection(PatchCollection([Circle((q.x, q.y), q.hole / 2) for q in v], fc="white", lw=0))
    if a.names:
        for p in bd.pads:
            if x0 < p.x < x1 and y0 < p.y < y1 and p.layers & set(g): x.text(p.x, p.y, f"{p.name}\n{p.net}" if p.ref in ("U301", "U401") else p.net, fontsize=4, ha="center", va="center", clip_on=True)
    else:
        for r, c in bd.comps.items():
            if x0 < c[0] < x1 and y0 < c[1] < y1: x.text(c[0], c[1], r, fontsize=5, ha="center", va="center", color="#333333")
    x.set_xlim(x0, x1); x.set_ylim(y0, y1); x.set_aspect("equal"); x.set_title(" ".join(g)); x.grid(alpha=.25)
f.tight_layout(); f.savefig(a.out, dpi=100)
