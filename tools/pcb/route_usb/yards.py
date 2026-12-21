"""Courtyards of the parts near the USB block after the move rows of usb.psv: overlaps, distance to the board edge, distance moved.
    uv run --no-project --with numpy --with shapely python tools/pcb/route_usb/yards.py"""
import math, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "tools/pcb/checks"), str(ROOT / "tools/pcb/floorplan")]
import boardlib as B
MM = 0.0254


def spec():
    out, cur = {}, None
    for l in open(ROOT / "tools/pcb/footprints_spec.txt", encoding="utf-8", errors="replace"):
        t = l.rstrip("\n").split("|")
        if t[0] == "FOOTPRINT":
            cur = t[1]
        elif t[0] == "TRACK" and t[6] == "Mechanical Layer 15":
            h = float(t[5]) * MM / 2
            xs, ys = [float(t[1]) * MM, float(t[3]) * MM], [float(t[2]) * MM, float(t[4]) * MM]
            b = out.get(cur, (9e9, 9e9, -9e9, -9e9))
            out[cur] = (min(b[0], *[x - h for x in xs]), min(b[1], *[y - h for y in ys]), max(b[2], *[x + h for x in xs]), max(b[3], *[y + h for y in ys]))
    return out


def turned(b, x, y, rot):
    a = math.radians(rot)
    p = [(x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a)) for u in (b[0], b[2]) for v in (b[1], b[3])]
    return min(q[0] for q in p), min(q[1] for q in p), max(q[0] for q in p), max(q[1] for q in p)


def yards(files):
    bd, sp = B.Board(B.DUMP), spec()
    pos, moved = {r: (c[0], c[1], c[2], c[3], c[4]) for r, c in bd.comps.items()}, {}
    for f in files:
        for l in Path(f).read_text(encoding="utf-8").splitlines():
            t = l.split("|")
            if t[0] == "move":
                o = pos[t[3]]
                pos[t[3]] = (float(t[5]), float(t[6]), float(t[11] or 0), o[3], o[4])
                moved[t[3]] = (math.dist(o[:2], pos[t[3]][:2]), Path(f).stem, o[:3], pos[t[3]][:3])
    return {r: turned(sp[c[4]], *c[:3]) + (c[3],) for r, c in pos.items() if c[4] in sp}, moved


def main():
    files = sys.argv[1:] or sorted((ROOT / "tools/pcb/copper").glob("*.psv"))
    Y, moved = yards(files)
    bad = 0
    for r, (d, src, a, b) in sorted(moved.items()):
        if src != "usb":
            continue
        y = Y[r]
        near = []
        for q, z in Y.items():
            if q == r or z[4] != y[4]:
                continue
            gx, gy = max(z[0] - y[2], y[0] - z[2]), max(z[1] - y[3], y[1] - z[3])
            g = max(gx, gy)
            if g < 0.3:
                near.append((g, q))
        near.sort()
        hit = [f"{q} {g:.2f}" for g, q in near if g < -1e-6]
        bad += len(hit)
        edge = min(y[0], y[1], 100 - y[2], 100 - y[3])
        print(f"{r:5} moved {d:.2f} mm from {a[0]:.2f},{a[1]:.2f},{a[2]:g} to {b[0]:.2f},{b[1]:.2f},{b[2]:g}  edge {edge:.1f}  " + ("OVERLAP " + " ".join(hit) if hit else "nearest " + " ".join(f"{q} {g:.2f}" for g, q in near[:3])))
    print("courtyard overlaps", bad)
    return 1 if bad else 0


if __name__ == "__main__":
    if "--show" in sys.argv:
        Y, _ = yards([])
        x0, y0, x1, y1 = map(float, sys.argv[sys.argv.index("--show") + 1].split(","))
        for r, y in sorted(Y.items()):
            if y[2] > x0 and y[0] < x1 and y[3] > y0 and y[1] < y1:
                print(r, [round(v, 2) for v in y[:4]])
    else:
        sys.exit(main())
