"""Stage 7.3 check: pads read back from the board against footprints_spec.txt, floorplan_placed.csv and the netlist.
Shares no code with the import. Usage: check_import.py pads.txt   (ref|pad|x|y|layer|rot|xsize|ysize|hole|net in mm)
Bottom parts: Altium mirrors y to minus y and then turns counterclockwise, seen from the top (GaN board, 13 bottom parts)."""
import collections, csv, math, sys
from pathlib import Path
R = Path(__file__).resolve().parents[3]
fp, n = {}, None
for l in (R / "tools/pcb/footprints_spec.txt").read_text(encoding="utf-8").splitlines():
    t = l.split("|")
    if t[0] == "FOOTPRINT": n = t[1]; fp[n] = []
    elif t[0] == "PAD": fp[n].append((t[1], float(t[2]) * .0254, float(t[3]) * .0254, float(t[11]) * .0254, float(t[12]) * .0254, float(t[7]) * .0254, t[5]))
part = {l.split(" | ")[0]: l.split(" | ")[6] for l in (R / "docs/layout/components.txt").read_text(encoding="utf-8").splitlines()[1:]}
pos = {r["ref"]: r for r in csv.DictReader(l for l in (R / "docs/layout/floorplan_placed.csv").open(encoding="utf-8") if not l.startswith("#"))}
net = {}
for l in (R / "docs/layout/netlist.txt").read_text(encoding="utf-8").splitlines():
    k, p = l.split(": ", 1)
    if len(p.split()) > 1: net.update({q: k for q in p.split()})
have = collections.defaultdict(list)
for l in Path(sys.argv[1]).read_text(encoding="utf-8", errors="replace").splitlines():
    t = l.split("|"); have[t[0]].append((t[1], float(t[2]), float(t[3]), t[4], float(t[6]), float(t[7]), float(t[8]), t[9]))
bad, worst, k = [], 0, 0
for ref, f in part.items():
    p = pos[ref]; a = math.radians(float(p["rotation_deg"])); side = p["side"]; m = -1 if side == "bottom" else 1; want = []
    for name, x, y, sx, sy, hole, layer in fp[f]:
        y *= m; want.append((name, float(p["x_mm"]) + x * math.cos(a) - y * math.sin(a), float(p["y_mm"]) + x * math.sin(a) + y * math.cos(a), sx, sy, hole, layer))
    got = list(have.get(ref, []))
    if len(got) != len(want): bad.append(f"{ref}: {len(got)} pads, {len(want)} wanted")
    for w in want:
        c = min((g for g in got if g[0] == w[0]), key=lambda g: math.hypot(g[1] - w[1], g[2] - w[2]), default=None)
        if c is None: bad.append(f"{ref}.{w[0]} missing"); continue
        got.remove(c); k += 1; d = math.hypot(c[1] - w[1], c[2] - w[2]); worst = max(worst, d)
        if d > .002: bad.append(f"{ref}.{w[0]} off by {d:.3f} mm")
        if abs(c[4] - w[3]) > .001 or abs(c[5] - w[4]) > .001 or abs(c[6] - w[5]) > .001: bad.append(f"{ref}.{w[0]} size {c[4:7]} wanted {w[3:6]}")
        if c[7] != net.get(f"{ref}.{w[0]}", ""): bad.append(f"{ref}.{w[0]} net {c[7]!r} wanted {net.get(f'{ref}.{w[0]}', '')!r}")
        lay = "multi" if w[5] > 0 else ("bottom" if ("Bottom" in w[6]) != (side == "bottom") else "top")
        if not c[3].lower().replace("l1_", "").replace("l6_bot", "bottom").startswith(lay): bad.append(f"{ref}.{w[0]} on {c[3]} wanted {lay}")
print(f"{k} pads of {len(part)} parts compared, worst position error {worst*1000:.2f} um, {len(bad)} problems"); print("\n".join(bad[:25]))
sys.exit(bool(bad))
