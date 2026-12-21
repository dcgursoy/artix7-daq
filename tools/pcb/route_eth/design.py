"""Collects the copper of the Ethernet block and writes it as a copper file."""
import math, sys
from pathlib import Path
import geo, maze

HERE = Path(__file__).resolve().parent
COPPER = HERE.parent / "copper"
OUT = COPPER / "ethernet.psv"
PS = {"L1": 6.01, "L3": 6.99, "L6": 6.01}                 # ps per mm of a single line, layout_plan.md section 2
Z = {"L1": 0.0175, "L3": 0.3072, "L6": 1.3773}            # depth of the copper centres, only for estimates. delays.py has the last word


def f(v):
    return f"{v:.4f}".rstrip("0").rstrip(".") if abs(v) > 5e-5 else "0"


class Design:
    def __init__(s, others):
        s.mv, s.tr, s.vi, s.po, s.cu, s.others = {}, [], [], [], [], others
        s.foreign_moves = geo.moves_of(others)
        s.bd = None

    # ---- parts
    def move(s, ref, x, y, rot=None):
        s.mv[ref] = (x, y, rot)

    def place(s):
        base = geo.load()
        s.base = base
        for r, (x, y, rot) in list(s.mv.items()):
            s.mv[r] = (x, y, base["comps"][r][2] if rot is None else rot)
        s.bd = geo.load({**s.foreign_moves, **s.mv})
        s.pad = {(p.ref, p.name): p for p in s.bd["pads"]}
        s.net_pads = {}
        for p in s.bd["pads"]:
            s.net_pads.setdefault(p.net, []).append(p)
        bad = []
        for r, (x, y, _) in s.mv.items():
            d = math.dist((x, y), base["comps"][r][:2])
            c = s.bd["courtyards"][r]
            for q, e in s.bd["courtyards"].items():
                if q != r and e["layer"] == c["layer"] and e["geom"].intersection(c["geom"]).area > 1e-4:
                    bad.append(f"{r} overlaps {q}")
            if d > 2.15:
                bad.append(f"{r} moves {d:.2f} mm")
        for b in bad:
            print("PLACEMENT", b)

    def p(s, name):
        r, n = name.split(".")
        q = s.pad[(r, n)]
        return (q.x, q.y)

    # ---- copper
    def line(s, net, lay, w, *pts):
        q = []
        for a in pts:
            a = s.p(a) if isinstance(a, str) else a
            if not q or math.dist(a, q[-1]) > 1e-4:
                q.append((round(a[0], 4), round(a[1], 4)))
        for a, b in zip(q, q[1:]):
            s.tr.append([net, lay, *a, *b, w])
        return q

    def via(s, net, x, y, power=False):
        d, h = (0.6, 0.3) if power else (0.45, 0.2)
        s.vi.append([net, round(x, 4), round(y, 4), d, h])

    def poly(s, lay, net, name, prio, pts):
        s.po.append((lay, net, name, prio, pts))

    def cutout(s, lay, name, pts):
        s.cu.append((lay, name, pts))

    # ---- world for the maze router
    def world(s, pours=True):
        w = maze.World(s.bd)
        for fl in s.others:
            for r in geo.read_psv(fl):
                if r[0] == "track":
                    w.track(r[2], r[1], *map(float, r[5:10])) if r[1] in maze.BITS else None
                elif r[0] == "arc" and r[1] in maze.BITS:
                    q = geo.arc_pts(float(r[5]), float(r[6]), float(r[10]), float(r[7]), float(r[8]), 20)
                    for a, b in zip(q, q[1:]):
                        w.track(r[2], r[1], *a, *b, float(r[9]))
                elif r[0] == "via":
                    w.via(r[2], float(r[5]), float(r[6]), float(r[9]), float(r[12]))
        for n, l, x1, y1, x2, y2, wd in s.tr:
            w.track(n, l, x1, y1, x2, y2, wd)
        for n, x, y, d, h in s.vi:
            w.via(n, x, y, d, h)
        return w

    def write(s, path=OUT, head=()):
        o = ["# written by tools/pcb/route_eth/build.py, do not edit by hand"] + [f"# {h}" for h in head]
        for r, (x, y, rot) in sorted(s.mv.items()):
            o.append(f"move|top||{r}||{f(x)}|{f(y)}|||||{f(rot)}|||")
        for n, l, x1, y1, x2, y2, w in s.tr:
            o.append(f"track|{l}|{n}||ethernet|{f(x1)}|{f(y1)}|{f(x2)}|{f(y2)}|{f(w)}|||||")
        for n, x, y, d, h in s.vi:
            o.append(f"via|L1-L6|{n}||ethernet|{f(x)}|{f(y)}|||{f(d)}|||{f(h)}||")
        for l, n, name, prio, pts in s.po:
            o.append(f"poly|{l}|{n}||{name}|||||{prio}||||0|" + ";".join(f"{f(x)},{f(y)}" for x, y in pts))
        for l, name, pts in s.cu:
            o.append(f"cutout|{l}||{name}" + "|" * 11 + ";".join(f"{f(x)},{f(y)}" for x, y in pts))
        for r in o:
            assert r.startswith("#") or r.count("|") == 14, (r.count("|"), r)
        Path(path).write_text("\n".join(o) + "\n", encoding="utf-8", newline="\n")


# ---------------------------------------------------------------- length tuning
def length(pts):
    return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))


def meander(pts, i, start, extra, n, w=0.4, gap=0.4, side=1, c=0.1):
    """n square bumps with chamfered corners on the straight piece i of a polyline, from start mm along it, that add extra mm in all.
    w = width of a bump, gap = distance between bumps, both centre to centre. side 1 is to the left of the direction of travel"""
    if extra < 0.02 or not n:
        return list(pts)
    h = (extra / n + 4 * c * (2 - math.sqrt(2))) / 2
    if h < 2 * c:                      # small extras: 45 degree ramps, each bump adds 2(sqrt2 - 1)h
        h = extra / n / (2 * (math.sqrt(2) - 1))
        prof = lambda x: [(x, 0), (x + h, h), (x + h + max(w - h, 0.1), h), (x + 2 * h + max(w - h, 0.1), 0)]
        step = 2 * h + max(w - h, 0.1) + gap
    else:
        prof = lambda x: [(x - c, 0), (x, c), (x, h - c), (x + c, h), (x + w - c, h), (x + w, h - c), (x + w, c), (x + w + c, 0)]
        step = w + gap
    a, b = pts[i], pts[i + 1]
    L = math.dist(a, b)
    ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    q = []
    for k in range(n):
        q += prof(start + k * step)
    if q[-1][0] > L + 1e-6 or q[0][0] < -1e-6:
        raise ValueError(f"meander does not fit: needs {q[0][0]:.2f} to {q[-1][0]:.2f} of {L:.2f}")
    new = [(round(a[0] + ux * x - uy * y * side, 4), round(a[1] + uy * x + ux * y * side, 4)) for x, y in q]
    out = list(pts[:i + 1]) + new + list(pts[i + 1:])
    r = [out[0]]
    for z in out[1:]:
        if math.dist(z, r[-1]) > 1e-3:
            r.append(z)
    return r
