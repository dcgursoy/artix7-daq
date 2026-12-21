"""Draws lvds_plan.txt, one picture per layer.   python draw_lvds.py [plan.txt] [out prefix] [x0,y0,x1,y1] [pixels per mm]

Pads and parts come from the loader of plan_lvds.py, so a picture is no proof. check_lvds.py is.
"""
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection, PatchCollection
from matplotlib.patches import Circle, Rectangle

args, sys.argv = sys.argv[1:], sys.argv[:1]
import plan_lvds as P

here = Path(__file__).resolve().parent
plan = Path(args[0]) if args else here / "lvds_plan.txt"
prefix = args[1] if len(args) > 1 else str(here / "lvds")
box = [float(v) for v in args[2].split(",")] if len(args) > 2 else [44.0, 43.0, 72.5, 81.0]
ppm = float(args[3]) if len(args) > 3 else 48
gnd = here / "lvds_ground_vias.txt"

HUES = ["#1f77b4", "#d62728", "#2ca02c", "#9467bd", "#ff7f0e", "#17becf", "#8c564b", "#e377c2"]
T, V = [], []
for f in (plan, gnd):
    if f.exists():
        for l in f.read_text(encoding="utf-8").splitlines():
            c = l.split()
            if c and c[0] == "T":
                T.append((c[1], c[2], *map(float, c[3:])))
            elif c and c[0] == "V":
                V.append((c[1], *map(float, c[2:])))
sig = []
for t in T:
    b = t[0].replace("_OSC", "")
    b = b[:-2] if b[-2:] in ("_P", "_N") else b
    if b not in sig:
        sig.append(b)


def colour(net):
    if net == "GND":
        return "#555555"
    if net.startswith("+") or net.startswith("GNDADC"):
        return "#b58900"
    b = net.replace("_OSC", "")
    b = b[:-2] if b[-2:] in ("_P", "_N") else b
    return HUES[sig.index(b) % len(HUES)] if b in sig else "#999999"


for layer, name in (("L1", "L1_top"), ("L6", "L6_bottom")):
    f = plt.figure(figsize=((box[2] - box[0]) * ppm / 100, (box[3] - box[1]) * ppm / 100), dpi=100)
    a = f.add_axes([0, 0, 1, 1])
    a.set_xlim(box[0], box[2]); a.set_ylim(box[1], box[3]); a.set_aspect("equal")
    a.set_xticks(range(int(box[0]) + 1, int(box[2]) + 1)); a.set_yticks(range(int(box[1]) + 1, int(box[3]) + 1))
    a.grid(color="#eeeeee", lw=.6); a.set_axisbelow(True); a.tick_params(direction="in", pad=-14, labelsize=7, colors="#888888")
    named = {t[0] for t in T}
    for (ref, pin), pl in P.PADS.items():
        for p in pl:
            if not (box[0] - 2 < p["x"] < box[2] + 2 and box[1] - 2 < p["y"] < box[3] + 2):
                continue
            here_ = (p["side"] == "top") == (layer == "L1")
            col = colour(p["net"]) if p["net"] in named or p["net"] == "GND" or p["net"].startswith("+") else "#c8b98a"
            if here_ or p["round"]:
                k = dict(fc=col, alpha=.45 if here_ else .10, lw=0)
                a.add_patch(Circle((p["x"], p["y"]), p["w"] / 2, **k) if p["round"] else Rectangle((p["x"] - p["w"] / 2, p["y"] - p["h"] / 2), p["w"], p["h"], **k))
            if here_ and layer == "L1" and p["round"]:
                a.text(p["x"], p["y"], pin, fontsize=4.5, ha="center", va="center", color="#333333")
        if (P.PADS[(ref, pin)][0]["side"] == "top") == (layer == "L1") and pin == "1":
            q = [r for (x, _), pp in P.PADS.items() if x == ref for r in pp]
            x, y = sum(r["x"] for r in q) / len(q), sum(r["y"] for r in q) / len(q)
            if box[0] < x < box[2] and box[1] < y < box[3]:
                a.text(x, y, ref, fontsize=6, ha="center", va="center", color="#000000")
    unit = ppm / 100 * 72
    for t in T:
        if t[1] == layer:
            a.plot([t[2], t[4]], [t[3], t[5]], color=colour(t[0]), lw=t[6] * unit, solid_capstyle="round", zorder=3)
    for v in V:
        a.add_patch(Circle(v[1:3], v[3] / 2, fc=colour(v[0]), alpha=.75, lw=0, zorder=4)); a.add_patch(Circle(v[1:3], v[4] / 2, fc="white", lw=0, zorder=5))
    a.text(box[0] + .4, box[3] - .9, f"Artix7_DAQ  {layer}  {plan.name}   seen from the top, mm", fontsize=9)
    f.savefig(f"{prefix}_{name}.png"); plt.close(f)
    print(f"{prefix}_{name}.png")
