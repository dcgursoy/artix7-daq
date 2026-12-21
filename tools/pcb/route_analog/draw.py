"""Pictures of the analog block from the copper files. draw.py x0 y0 x1 y1 out.png [layers] [--merged file.psv]

Pads grey with their name, my copper strong, other blocks pale. L1 red, L3 green, L4 brown, L6 blue, L2 openings black dashed."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "checks"))
import boardlib as B
import merge as M
import matplotlib
matplotlib.use("agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as PP, Circle

COL = {"L1": "#d62728", "L2": "#777777", "L3": "#2ca02c", "L4": "#b8860b", "L5": "#777777", "L6": "#1f4fd6"}


def patch(ax, g, **k):
    for p in getattr(g, "geoms", [g]):
        if p.geom_type == "Polygon" and not p.is_empty:
            from matplotlib.path import Path as MP
            from matplotlib.patches import PathPatch
            v, c = [], []
            for r in [p.exterior, *p.interiors]:
                q = list(r.coords)
                v += q
                c += [MP.MOVETO] + [MP.LINETO] * (len(q) - 2) + [MP.CLOSEPOLY]
            ax.add_patch(PathPatch(MP(v, c), **k))


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    x0, y0, x1, y1 = map(float, a[:4])
    out, layers = a[4], (a[5].split(",") if len(a) > 5 else ["L4", "L6", "L3", "L1"])
    bd = B.Board(a[6] if len(a) > 6 else str(Path(B.DUMP).with_name("merged_analog.psv")))
    w = 16
    fig, ax = plt.subplots(figsize=(w, w * (y1 - y0) / (x1 - x0)), dpi=100)
    fs = min(9, 160 / (x1 - x0))
    for l in layers:
        for ar in bd.areas:
            if ar.layer == l and ar.kind == "pour" and (ar.net != "GND" or "--gnd" in sys.argv):
                patch(ax, ar.geom, fc=COL[l], ec=COL[l], alpha=.18 if ar.net != "GND" else .08, lw=.8, zorder=1)
                if ar.net != "GND" and l == "L4":
                    c = ar.geom.intersection(B.box(x0, y0, x1, y1)).representative_point()
                    if not c.is_empty:
                        ax.text(c.x, c.y, ar.net + " L4", color=COL[l], fontsize=fs + 1, zorder=2, clip_on=True)
        for t in bd.tracks:
            if t.layer == l and not t.pour:
                patch(ax, t.line.buffer(t.w / 2), fc=COL[l], ec="none", alpha=.75, zorder=4 + (l == "L1"))
    for lay, g in bd.cutouts:
        if lay in ("L2", "L1", "L3"):
            patch(ax, g, fc="none", ec={"L2": "k", "L1": "m", "L3": "g"}[lay], ls="--", lw=1.2, zorder=9)
    for p in bd.pads:
        if "L1" in p.layers and p.geom.intersects(B.box(x0, y0, x1, y1)):
            patch(ax, p.geom, fc="#c9c9c9", ec="#444", alpha=.55, lw=.5, zorder=6)
            ax.text(p.x, p.y, f"{p.ref}.{p.name}\n{p.net}", fontsize=fs * .62, ha="center", va="center", zorder=10, clip_on=True)
    for v in bd.vias:
        if x0 < v.x < x1 and y0 < v.y < y1:
            c = "#111" if v.net == "GND" else "#c000c0"
            ax.add_patch(Circle((v.x, v.y), v.d / 2, fc=c, alpha=.45, ec="none", zorder=7))
            ax.add_patch(Circle((v.x, v.y), v.hole / 2, fc="w", ec="none", zorder=8))
            if v.net != "GND":
                ax.text(v.x, v.y, v.net, fontsize=fs * .5, color="#600060", ha="center", va="center", zorder=11, clip_on=True)
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.set_aspect("equal")
    ax.grid(alpha=.25)
    ax.set_xticks(range(int(x0), int(x1) + 1))
    ax.set_yticks(range(int(y0), int(y1) + 1))
    fig.tight_layout()
    fig.savefig(out)


main()
