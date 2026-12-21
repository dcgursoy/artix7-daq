"""Does the Ethernet block leave the balls of U301 around it their way out? Matches every open ball to a free via place on a ball diagonal,
then lets the maze router lead each signal among them out of the ball field on L3 or L6, one after the other.
  uv run --no-project --with numpy --with shapely --with numba python neighbours.py ethernet.psv"""
import sys, math
import numpy as np
import maze, geo, auto
from design import Design, COPPER
from shapely.geometry import Point

files = [p for p in sorted(COPPER.glob("*.psv")) if p.stem not in ("ethernet", "planes", "fanout", "slow")] + [sys.argv[1]]
d = Design(files)
d.place()
w = d.world()
have = {}
for o, sh, h in w.items:
    if o.kind == "via":
        have.setdefault(o.net, []).append((o.x, o.y))
tracks = [(o, sh) for o, sh, h in w.items if o.kind == "track"]
def done(p):
    return any(o.net == p.net and o.bits & 1 and Point(p.x, p.y).distance(o.core) < 0.2 for o, sh in tracks)
balls = [p for p in d.bd["pads"] if p.ref == "U301" and p.net and 53.2 < p.x and p.y < 48.2 and not done(p)]
opt = {}
for p in balls:
    lay = {l: 0.1 for l in maze.LAY}
    blk, vb = w.masks(p.net, lay, 0.45, 0.2, wish=0.1)
    o = []
    for a in (0.5, -0.5):
        for b in (0.5, -0.5):
            x, y = p.x + a, p.y + b
            if vb[maze.cell(x, y)]:
                continue
            if any(blk[0][maze.cell(p.x + a * t, p.y + b * t)] for t in (0.5, 0.75, 1.0)):
                continue
            if p.net in auto.L4 and not auto.L4[p.net].contains(Point(x, y)):
                continue
            o.append((round(x, 2), round(y, 2)))
    opt[p.name] = o
match = {}
def give(n, seen):
    for s in opt[n]:
        if s not in seen:
            seen.add(s)
            if s not in match or give(match[s], seen):
                match[s] = n
                return True
    return False
bad = [n for n in sorted(opt, key=lambda n: len(opt[n])) if not give(n, set())]
net = {p.name: p for p in balls}
print(len(balls), "open balls,", len(match), "have a via place. Without one:", ", ".join(f"{n} {net[n].net} {opt[n]}" for n in bad) or "none")
sig = [(n, s) for s, n in match.items() if net[n].net != "GND" and net[n].net[0] != "+" and not net[n].net.startswith("Net")]
r = auto.Auto(d)
for s, n in match.items():                       # everybody gets the via, then the signals leave
    d.via(net[n].net, *s); d.line(net[n].net, "L1", 0.1, (net[n].x, net[n].y), s)
for n, s in sorted(sig, key=lambda t: t[1][1]):
    t = auto.mask()
    for li in (1, 2):
        t[li][maze.cell(54, 33)[0], maze.cell(54, 33)[1]:maze.cell(63, 33)[1]] = 1          # below the ball field
        t[li][maze.cell(63, 52)[0], maze.cell(58, 52)[1]:maze.cell(63, 52)[1]] = 1
    print(n, net[n].net, s, end="")
    r.route(net[n].net, f"U301.{n}", None, 0.1, "L3 L6", target=t, wish=0.1, margin=3)
