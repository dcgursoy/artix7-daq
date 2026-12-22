"""Draws both sides of the board from the finished Gerber and drill files, for a look by eye.

  uv run --no-project --with numpy --with shapely --with matplotlib python tools/release/draw_fab.py

Writes docs/layout/gerber_top.png and gerber_bottom.png. The bottom is seen from below."""
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path as Outline
from matplotlib.patches import PathPatch, Circle
import numpy as np
import shapely
from shapely.geometry import box
sys.path.insert(0, str(Path(__file__).parent))
import check_fab as C

ROOT = Path(__file__).resolve().parents[2]


def shape(ext):
    return C.Gerber(C.FAB / f"Artix7_DAQ.{ext}").image()


def put(ax, geom, colour, z):
    pts, codes = [], []
    for poly in shapely.get_parts(geom):
        if poly.geom_type != "Polygon":
            continue
        for ring in (poly.exterior, *poly.interiors):
            c = np.asarray(ring.coords)
            pts.append(c)
            codes += [Outline.MOVETO] + [Outline.LINETO] * (len(c) - 2) + [Outline.CLOSEPOLY]
    if pts:
        ax.add_patch(PathPatch(Outline(np.vstack(pts), codes), facecolor=colour, edgecolor="none", zorder=z))


def main():
    edge = box(0, 0, 100, 100).buffer(-3).buffer(3, quad_segs=32)
    drill = []
    for l in open(r"C:\Users\Public\altium_mcp\artix7\board.psv", encoding="utf-8"):
        f = l.split("|")
        if f[0] == "pad" and float(f[12] or 0) > 0:
            drill.append((float(f[5]), float(f[6]), float(f[12])))
    for side, exts in (("top", ("GTL", "GTS", "GTO")), ("bottom", ("GBL", "GBS", "GBO"))):
        copper, mask, silk = (shape(e).intersection(edge) for e in exts)
        fig, ax = plt.subplots(figsize=(14, 14))
        put(ax, edge, "#0b4a2b", 1)
        put(ax, copper.difference(mask), "#17713f", 2)
        put(ax, copper.intersection(mask), "#d9b45a", 3)
        put(ax, silk.difference(mask), "#f4f4f0", 4)
        for x, y, d in drill:
            ax.add_patch(Circle((x, y), d / 2, facecolor="white", edgecolor="none", zorder=5))
        ax.set_xlim((-1, 101) if side == "top" else (101, -1))
        ax.set_ylim(-1, 101)
        ax.set_aspect("equal")
        ax.axis("off")
        fig.savefig(ROOT / "docs" / "layout" / f"gerber_{side}.png", dpi=130, bbox_inches="tight", pad_inches=0.05)
        plt.close(fig)
    print("two pictures written")


if __name__ == "__main__":
    main()
