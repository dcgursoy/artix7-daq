"""Assembly drawing ADQ-ASY-A with every designator, also the 159 that have no room on the silkscreen.

  uv run --no-project --with matplotlib python tools/release/assembly_drawing.py [preview folder]

Reads the board dump (board.psv, bodies on Mechanical 13, silkscreen marks, pads) and tools/release/parts.psv.
Writes Outputs/Docs/Artix7_DAQ_RevA_Assembly.pdf, A2, one sheet per side. The bottom is drawn as seen from below."""
import collections, csv, math, re, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.collections import LineCollection, PatchCollection
from matplotlib.patches import Circle, Polygon, Rectangle

ROOT = Path(__file__).resolve().parents[2]
DUMP = r"C:\Users\Public\altium_mcp\artix7\board.psv"
OUT = ROOT / "Project Outputs for Artix7_DAQ" / "Outputs" / "Docs" / "Artix7_DAQ_RevA_Assembly.pdf"
PAPER, SCALE, VIEW = (594 / 25.4, 420 / 25.4), 3.5, (-4.0, -7.0, 110.0, 111.0)      # inch, paper mm per board mm, board window in mm
INK, GREY, PAD = "#1a1a1a", "#777777", "#cfcfcf"


def load():
    comps, body, mark, dots, pads, holes, edge = {}, collections.defaultdict(list), collections.defaultdict(list), collections.defaultdict(list), collections.defaultdict(list), [], []
    for l in open(DUMP, encoding="utf-8"):
        f = l.rstrip("\n").split("|")
        v = lambda i: float(f[i] or 0)
        if f[0] == "comp":
            comps[f[3]] = dict(x=v(5), y=v(6), top=f[1] == "L1")
        elif f[0] == "track" and f[3] and f[1] == "Mechanical Layer 13":
            body[f[3]].append(((v(5), v(6)), (v(7), v(8))))
        elif f[0] == "track" and f[3] and "Overlay" in f[1]:
            mark[f[3]].append(((v(5), v(6)), (v(7), v(8))))
        elif f[0] == "arc" and "Overlay" in f[1]:            # a dot without an owner marks ball A1 of a BGA
            dots[f[3] or f[1]].append((v(5), v(6), v(10) + v(9) / 2))
        elif f[0] == "pad":
            (pads[f[3]] if f[3] else holes).append((f[1], v(5), v(6), v(9), v(10), v(11), v(12), f[13]))
        elif f[0] == "outline":
            q = [list(map(float, p.split(","))) for p in f[14].strip(";").split(";") if p]
            for i, p in enumerate(q):
                n = q[(i + 1) % len(q)]
                if p[2] == 1:
                    a = [math.radians(p[6] + (p[7] - p[6]) * k / 16) for k in range(17)]
                    c = [(p[3] + p[5] * math.cos(t), p[4] + p[5] * math.sin(t)) for t in a]
                    edge.append(c)
                else:
                    edge.append([(p[0], p[1]), (n[0], n[1])])
    return comps, body, mark, dots, pads, holes, edge


def side(ax, top, data, dry):
    comps, body, mark, dots, pads, holes, edge = data
    m = (lambda x: x) if top else (lambda x: 100 - x)
    flip = lambda s: [(m(x), y) for x, y in s]
    ax.add_collection(LineCollection([flip(e) for e in edge], colors=INK, linewidths=1.0))
    layer, squares, rounds, bodies, marks, n = "L1" if top else "L6", [], [], [], [], 0
    for des, ps in list(pads.items()) + [("", holes)]:
        for lay, x, y, w, h, rot, hole, shape in ps:
            if lay != "ALL" and lay != layer:
                continue
            if shape == "1" and abs(w - h) < 1e-3:
                rounds.append(Circle((m(x), y), w / 2))
            else:
                a = math.radians(rot)
                squares.append(Polygon([(m(x + u * w / 2 * math.cos(a) - k * h / 2 * math.sin(a)), y + u * w / 2 * math.sin(a) + k * h / 2 * math.cos(a)) for u, k in ((-1, -1), (1, -1), (1, 1), (-1, 1))]))
    ax.add_collection(PatchCollection(squares + rounds, facecolor=PAD, edgecolor="none"))
    ax.add_collection(PatchCollection([Circle((m(x), y), hole / 2) for ps in list(pads.values()) + [holes] for _, x, y, _, _, _, hole, _ in ps if hole], facecolor="white", edgecolor=GREY, linewidth=0.3))
    for des, c in comps.items():
        if c["top"] != top:
            continue
        n += 1
        b = [flip(s) for s in body[des]]
        bodies += b
        marks += [flip(s) for s in mark[des]]
        for x, y, r in dots[des]:
            ax.add_patch(Circle((m(x), y), max(r, 0.12), facecolor="#c03020", edgecolor="none"))
        xs, ys = [p[0] for s in b for p in s], [p[1] for s in b for p in s]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        if des in dry:
            ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, facecolor="none", edgecolor=GREY, hatch="//////", linewidth=0))
        bw, bh = x1 - x0, y1 - y0
        up = bh > bw * 1.15
        size = max(0.26, min(0.75 * min(bw, bh), 0.92 * max(bw, bh) / (0.62 * len(des) + 0.2), 1.8))
        ax.text((x0 + x1) / 2, (y0 + y1) / 2, des, ha="center", va="center", rotation=90 if up else 0, fontsize=size * SCALE * 72 / 25.4, color=INK, fontweight="bold" if size > 0.6 else "normal", zorder=5)
    for x, y, r in dots["Top Overlay" if top else "Bottom Overlay"]:
        ax.add_patch(Circle((m(x), y), r, facecolor="#c03020", edgecolor="none"))
    ax.add_collection(LineCollection(marks, colors=GREY, linewidths=0.4))
    ax.add_collection(LineCollection(bodies, colors=INK, linewidths=0.4))
    ax.set_xlim(VIEW[0], VIEW[2])
    ax.set_ylim(VIEW[1], VIEW[3])
    ax.axis("off")
    return n


def main():
    data, parts = load(), {r["designator"]: r for r in csv.DictReader(open(ROOT / "tools" / "release" / "parts.psv", encoding="utf-8"), delimiter="|")}
    dry = sorted(d for d, p in parts.items() if p["value"] == "DNP")
    notes = ["1. Parts and values stand in ADQ-BOM-A, Artix7_DAQ_RevA_BOM_full.csv.",
             "2. Places stand in Artix7_DAQ_RevA_CPL_JLCPCB.csv.",
             "    Zero is the lower left corner of the board, seen from the top.",
             f"3. {' and '.join(dry)} are hatched and stay empty.",
             "4. TP101 to TP111, TP401 and TP402 are bare pads without a part.",
             "5. A red dot marks pin 1, or ball A1. On D102, D201 and D301 to D304",
             "    pin 1 is the cathode. KENTO numbers the cathode of D201",
             "    and D301 to D304 as pin 2, so go by the cathode mark.",
             "6. D101 stays empty if the TVS2200DRVR is out of stock.",
             "7. J202, J301 and J701 have pins through the board.",
             "    J501 and J502 sit on the board edge. Their two legs on the",
             "    bottom are soldered by hand.",
             "8. The board is 100 x 100 mm, 1.6 mm thick, 6 layers.",
             "    ADQ-FAB-A holds the fabrication notes."]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    seen = 0
    with PdfPages(OUT) as pdf:
        for k, top in enumerate((True, False), 1):
            fig = plt.figure(figsize=PAPER)
            w, h = (VIEW[2] - VIEW[0]) * SCALE / 25.4, (VIEW[3] - VIEW[1]) * SCALE / 25.4
            ax = fig.add_axes([6 / 594, (1 - h / PAPER[1]) / 2, w / PAPER[0], h / PAPER[1]])
            n = side(ax, top, data, set(dry))
            seen += n
            x = (6 / 25.4 + w) / PAPER[0] + 0.01
            fig.text(x, 0.94, "Artix-7 DAQ, Rev A", fontsize=24, weight="bold")
            fig.text(x, 0.915, f"Assembly drawing, {'top' if top else 'bottom'} side, {n} parts" + ("" if top else ", seen from below"), fontsize=14)
            fig.text(x, 0.88, "\n".join(["NOTES"] + notes), fontsize=11, va="top", linespacing=1.6)
            for i, (a, b) in enumerate((("Drawing", "ADQ-ASY-A"), ("Revision", "A"), ("Scale", f"{SCALE:g} to 1 on A2"), ("Schematic", "ADQ-SCH-A"), ("Parts list", "ADQ-BOM-A"), ("Date", "2026-12-22"), ("Drawn by", "D. Gursoy"), ("Sheet", f"{k} of 2"))):
                fig.text(x, 0.17 - i * 0.017, a, fontsize=11, color="#555555")
                fig.text(x + 0.06, 0.17 - i * 0.017, b, fontsize=11, weight="bold")
            pdf.savefig(fig)
            if len(sys.argv) > 1:
                fig.savefig(Path(sys.argv[1]) / f"asy{k}.png", dpi=85)
            plt.close(fig)
    print(f"{seen} of {len(parts)} parts drawn, {OUT.stat().st_size // 1024} kB")
    return 0 if seen == len(parts) else 1


if __name__ == "__main__":
    sys.exit(main())
