"""Planner for the ADC LVDS pairs, the two clock pairs and the ADC serial lines of Artix7_DAQ.

  python plan_lvds.py            writes lvds_plan.txt, lvds_parts.csv and lvds_ground_vias.txt beside this file
  python plan_lvds.py --copper   also writes tools/pcb/copper/lvds.psv, the same result for apply_copper.pas
  python plan_lvds.py --adcx 61  trial with U501 and its small parts 1 mm further right, writes trial_61_*.txt

The topology is laid down by hand below, one block per pair. The code offsets the two legs from a centre line, solves the
free dimension of each pair for its delay target, and adds short bumps on the shorter leg until both legs arrive together.
All numbers are mm and ps. Origin at the lower left board corner, y up, seen from the top.
"""
import argparse, csv, math, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
MIL = 0.0254

# ---------------------------------------------------------------- constants
W, GAP = 0.125, 0.20            # 100 ohm pair on L1 and L6, layout_plan.md section 2
WB, GB = 0.10, 0.12             # breakout, only at the ball field and the pin row
H, HB = (W + GAP) / 2, (WB + GB) / 2
VP, VH = 0.45, 0.20             # signal via, pad and hole
PS_PAIR, PS_SINGLE = 5.76, 6.01 # ps per mm on L1 and L6, JLCPCB calculator for 3313F, coupled and single
PS_VIA = 1.4796 * 7.0           # L1 to L6 barrel of 3313F times 7 ps per mm, the study's convention for vias
COUPLED = 0.25                  # a leg counts as coupled where the edge gap to its partner is at most this
R2 = math.sqrt(2)

ap = argparse.ArgumentParser()
ap.add_argument("--adcx", type=float, default=60.0)
ap.add_argument("--clk", type=float, default=237.9, help="arrival target of ADC_CLKOUT in ps")
ap.add_argument("--copper", action="store_true", help="also write tools/pcb/copper/lvds.psv")
args = ap.parse_args()
UX, UY = args.adcx, 69.0
SH = UX - 60.0                  # shift of everything that belongs to U501
ADC_PARTS = ("U501 R601 C603 C604 Y601 C541 C542 C543 C544 C545 C546 C547 R545 R547 R546 C601 C602 R509 R510 R511 R512 R529 R530 "
             "R531 R532 C504 C524 R508 R528 TP108 C157 U108 C156 C502 C503 C522 C523").split()

# parts this plan moves: ref -> x, y, rotation
MOVED = {
    "R601": (59.40 + SH, 76.40, 0),
    "R602": (48.30, 55.25, 180), "C607": (47.725, 56.70, 270), "C608": (48.875, 56.70, 270),
    "R603": (46.60, 55.70, 90), "R605": (46.60, 57.70, 270), "R604": (49.985, 55.70, 90), "R606": (49.985, 57.70, 270),
    "C336": (51.26, 58.10, 270),
    "R607": (47.80, 60.90, 270),
    "R541": (68.15, 48.20, 180), "R542": (68.15, 49.30, 180), "R544": (68.15, 50.40, 180), "R543": (68.15, 51.50, 180),
    "R547": (67.85 + SH, 71.20, 180), "C322": (69.02, 55.45, 90),
}


# ---------------------------------------------------------------- board data
PLACED = {}


def load():
    fps, cur = {}, None
    for line in open(ROOT / "tools/pcb/footprints_spec.txt", encoding="utf-8"):
        t = line.rstrip("\n").split("|")
        if t[0] == "FOOTPRINT":
            cur = fps.setdefault(t[1], [])
        elif t[0] == "PAD":
            cur.append((t[1], float(t[2]) * MIL, float(t[3]) * MIL, float(t[11]) * MIL, float(t[12]) * MIL, t[7]))
    comp = {}
    for line in open(ROOT / "docs/layout/components.txt", encoding="utf-8"):
        t = [x.strip() for x in line.split("|")]
        if len(t) >= 7:
            comp[t[0]] = t[6]
    net = {}
    for line in open(ROOT / "docs/layout/netlist.txt", encoding="utf-8"):
        if ": " in line:
            n, p = line.rstrip("\n").split(": ", 1)
            for q in p.split():
                net[q] = n
    pads = {}
    for r in csv.reader(l for l in open(ROOT / "docs/layout/floorplan_placed.csv", encoding="utf-8") if not l.startswith("#")):
        if r[0] == "ref" or r[0].startswith("MH"):
            continue
        ref, x, y, a, side = r[0], float(r[1]), float(r[2]), float(r[3]), r[4]
        if ref in ADC_PARTS:
            x += SH
            PLACED[ref] = (x, y, a)
        if ref in MOVED:
            x, y, a = MOVED[ref]
        ca, sa = round(math.cos(math.radians(a))), round(math.sin(math.radians(a)))
        for i, (pin, px, py, w, h, shape) in enumerate(fps[comp[ref]]):
            if side == "bottom":
                py = -py
            X, Y = x + px * ca - py * sa, y + px * sa + py * ca
            if a % 180 == 90:
                w, h = h, w
            pads.setdefault((ref, pin), []).append(dict(x=X, y=Y, w=w, h=h, round=ref in ("U301", "U401"),
                                                       net=net.get(f"{ref}.{pin}", ""), side=side))
    pk = {}
    for r in csv.DictReader(open(ROOT / "docs/layout/package_delays.csv", encoding="utf-8")):
        if r["max_ps"]:
            pk[r["ball"]] = (float(r["min_ps"]) + float(r["max_ps"])) / 2
    return pads, net, pk


PADS, NET, PKG = load()


def at(ref, pin):
    p = PADS[(ref, str(pin))][0]
    return p["x"], p["y"]


def pin_of(net, ref):
    return next(k.split(".")[1] for k, n in NET.items() if n == net and k.startswith(ref + "."))


# ---------------------------------------------------------------- geometry
def unit(a, b):
    l = math.dist(a, b)
    return ((b[0] - a[0]) / l, (b[1] - a[1]) / l)


def chamfer(pts, c):
    """Cut every corner of a rectilinear centre line at 45 degrees. c is one number or one per inner vertex."""
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        ci = c[i - 1] if isinstance(c, (list, tuple)) else c
        a, b = unit(pts[i], pts[i - 1]), unit(pts[i], pts[i + 1])
        if abs(a[0] * b[1] - a[1] * b[0]) < 1e-9 or ci == 0:
            out.append(pts[i])
            continue
        out += [(pts[i][0] + a[0] * ci, pts[i][1] + a[1] * ci), (pts[i][0] + b[0] * ci, pts[i][1] + b[1] * ci)]
    out.append(pts[-1])
    return out


def offset(pts, hs, side):
    """Polyline at distance hs[i] beside segment i. side +1 is to the left of the direction of travel, -1 to the right."""
    n = len(pts) - 1
    d = [unit(pts[i], pts[i + 1]) for i in range(n)]
    nn = [(-v[1] * side, v[0] * side) for v in d]
    out = [((pts[0][0] + nn[0][0] * hs[0], pts[0][1] + nn[0][1] * hs[0]))]
    which = []
    for i in range(1, n):
        a, b, v = d[i - 1], d[i], pts[i]
        cr = a[0] * b[1] - a[1] * b[0]
        if abs(cr) < 1e-9:
            j = abs(hs[i] - hs[i - 1]) / 2
            if j < 1e-9:
                out.append((v[0] + nn[i][0] * hs[i], v[1] + nn[i][1] * hs[i])); which.append(i - 1)
                continue
            out.append((v[0] - a[0] * j + nn[i - 1][0] * hs[i - 1], v[1] - a[1] * j + nn[i - 1][1] * hs[i - 1])); which.append(i - 1)
            out.append((v[0] + a[0] * j + nn[i][0] * hs[i], v[1] + a[1] * j + nn[i][1] * hs[i])); which.append(i)
        else:
            p = (v[0] + nn[i - 1][0] * hs[i - 1], v[1] + nn[i - 1][1] * hs[i - 1])
            q = (v[0] + nn[i][0] * hs[i], v[1] + nn[i][1] * hs[i])
            t = ((q[0] - p[0]) * b[1] - (q[1] - p[1]) * b[0]) / cr
            out.append((p[0] + a[0] * t, p[1] + a[1] * t)); which.append(i - 1)
    out.append((pts[-1][0] + nn[-1][0] * hs[-1], pts[-1][1] + nn[-1][1] * hs[-1])); which.append(n - 1)
    return out, which


class Leg:
    """One net: runs of track per layer, joined by vias."""
    def __init__(s, net):
        s.net, s.segs, s.vias, s.ball = net, [], [], None

    def path(s, layer, pts, w):
        for i in range(len(pts) - 1):
            if math.dist(pts[i], pts[i + 1]) > 1e-6:
                s.segs.append([layer, pts[i], pts[i + 1], w[i] if isinstance(w, list) else w])
        return s

    def via(s, p):
        s.vias.append(p)
        return s

    def end(s):
        return s.segs[-1][2]


def couple(right, left, layer, pts, hs, ws):
    """Run both legs along a centre line. The first one lies to the right of the direction of travel."""
    for leg, sd in ((right, -1), (left, 1)):
        o, k = offset(pts, hs, sd)
        if leg.segs and leg.segs[-1][0] == layer and math.dist(leg.end(), o[0]) > 1e-6:
            leg.path(layer, [leg.end(), o[0]], ws[0])
        leg.path(layer, o, [ws[i] for i in k])


def pt_seg(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy)))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def delay(leg, other, pkg=True):
    """Arrival time of one leg, pin to ball, with the pair value where the partner runs beside it."""
    t = PS_VIA * len(leg.vias)
    for layer, a, b, w in leg.segs:
        l = math.dist(a, b)
        n = max(1, int(l / 0.05))
        c = 0
        for i in range(n):
            f = (i + 0.5) / n
            p = (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)
            if other and any(s[0] == layer and pt_seg(p, s[1], s[2]) - w / 2 - s[3] / 2 <= COUPLED + 1e-6 for s in other.segs
                             if min(s[1][0], s[2][0]) - 0.6 < p[0] < max(s[1][0], s[2][0]) + 0.6 and min(s[1][1], s[2][1]) - 0.6 < p[1] < max(s[1][1], s[2][1]) + 0.6):
                c += 1
        t += l * (PS_PAIR * c + PS_SINGLE * (n - c)) / n
    return t + (PKG[leg.ball] if pkg and leg.ball else 0)


def bumps(leg, other, spots, extra):
    """Make one leg longer by extra mm with bumps that point away from its partner.
    spots: list of (point near the segment, how many bumps, highest bump allowed). A bump is a small U with cut corners, or a flat
    45 degree step when little is needed."""
    n = sum(q[1] for q in spots)
    e, wd, c = extra / n, 0.45, 0.12
    low = e < 2 * 2 * c - 4 * (2 - R2) * c
    dlt = e / (2 * (R2 - 1)) if low else (e + 4 * (2 - R2) * c) / 2
    lim = min(q[2] for q in spots)
    msg = [] if dlt <= lim + 1e-6 else [f"   {leg.net}: bumps of {dlt:.2f} mm, {lim:.2f} mm allowed"]
    for p, k, _ in spots:
        i = min(range(len(leg.segs)), key=lambda m: pt_seg(p, leg.segs[m][1], leg.segs[m][2]))
        layer, a, b, w = leg.segs[i]
        u, L = unit(a, b), math.dist(a, b)
        nv = (-u[1], u[0])
        m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        q = min((s for s in other.segs if s[0] == layer), key=lambda s: pt_seg(m, s[1], s[2]))
        qm = ((q[1][0] + q[2][0]) / 2 - m[0], (q[1][1] + q[2][1]) / 2 - m[1])
        if qm[0] * nv[0] + qm[1] * nv[1] > 0:
            nv = (-nv[0], -nv[1])
        if low:
            shape = [(0, 0), (dlt, dlt), (dlt + 0.25, dlt), (2 * dlt + 0.25, 0)]
        else:
            shape = [(0, 0), (c, c), (c, dlt - c), (2 * c, dlt), (wd, dlt), (wd + c, dlt - c), (wd + c, c), (wd + 2 * c, 0)]
        ln = shape[-1][0]
        step = ln + 0.45 if k > 1 else ln
        if k * step > L:
            step = (L - ln) / max(k - 1, 1)
            if step < ln + 0.2:
                msg.append(f"   {leg.net}: {k} bumps are too tight on {L:.2f} mm")
        t = (p[0] - a[0]) * u[0] + (p[1] - a[1]) * u[1]      # centred on the given point where the segment allows it
        s0 = max(0.02, min(L - (k - 1) * step - ln - 0.02, t - ((k - 1) * step + ln) / 2))
        pts = [a]
        for z in range(k):
            pts += [(a[0] + u[0] * (s0 + z * step + x) + nv[0] * y, a[1] + u[1] * (s0 + z * step + x) + nv[1] * y) for x, y in shape]
        pts.append(b)
        leg.segs[i:i + 1] = [[layer, pts[z], pts[z + 1], w] for z in range(len(pts) - 1) if math.dist(pts[z], pts[z + 1]) > 1e-6]
    return msg


def solve(f, target, lo, hi):
    a, b = f(lo) - target, f(hi) - target
    if a * b > 0:
        return lo if abs(a) < abs(b) else hi
    for _ in range(26):
        m = (lo + hi) / 2
        c = f(m) - target
        if a * c <= 0:
            hi = m
        else:
            lo, a = m, c
    return (lo + hi) / 2


# ---------------------------------------------------------------- the 15 LVDS pairs
def A(x, y):
    """Point given for U501 at (60, 69)."""
    return (x + SH, y)


def new(pair):
    p, n = Leg(f"ADC_{pair}_P"), Leg(f"ADC_{pair}_N")
    p.ball, n.ball = pin_of(p.net, "U301"), pin_of(n.net, "U301")
    return p, n


def late(q):
    return max(delay(q[0], q[1]), delay(q[1], q[0]))


def ends(leg):
    return at("U501", pin_of(leg.net, "U501")), at("U301", leg.ball)


def left_pins(pair, xn, xp):
    """Pins on the left side of U501. L1 straight out, N goes down at xn and P further out at xp, so on L6 P is the left leg."""
    p, n = new(pair)
    (px, py), _ = ends(p)
    (nx, ny), _ = ends(n)
    xn, xp = xn + SH, xp + SH
    n.path(1, [(nx, ny), (xn, ny)], W).via((xn, ny))
    p.path(1, [(px, py), (xp, py)], W).via((xp, py))
    return p, n


def bottom_pins_l6(pair):
    """Pins at the bottom of U501 whose pair goes to L6. The two vias stand one below the other and N passes on the right of the P via."""
    p, n = new(pair)
    (px, py), _ = ends(p)
    (nx, ny), _ = ends(n)
    n.path(1, [(nx, ny), (nx, 63.88)], W).via((nx, 63.88))
    vx, vy = nx - 0.15, 62.95
    p.path(1, [(px, py), (px, vy + 0.36), (px - 0.36, vy), (vx, vy)], W).via((vx, vy))
    return p, n, vx


out, report = [], []


REST = 1.5                      # ps of leg difference that is left as it is


def finish(p, n, spots_n=None, spots_p=None):
    """Bumps on the earlier leg until it arrives within REST of the later one."""
    d = delay(p, n) - delay(n, p)
    leg, oth, spots = (n, p, spots_n) if d > 0 else (p, n, spots_p)
    if abs(d) > REST + 0.5 and spots:
        base = [list(s) for s in leg.segs]
        def g(e):
            leg.segs = [list(s) for s in base]
            bumps(leg, oth, spots, e)
            return delay(leg, oth) - delay(oth, leg)
        e = solve(g, -REST, 0.02, abs(d) / 5.0)
        leg.segs = base
        for m in bumps(leg, oth, spots, e):
            print(m)
    out.append((p, n))


def ball_x(name):
    return at("U301", name)


def da6():
    p, n = left_pins("DA6", 54.90, 54.12)
    vn, vp = n.vias[0], p.vias[0]
    cx, xe = 54.40 + SH, 56.50
    p.path(6, [vp, (vp[0], 65.35), (cx - H, 65.35 - (cx - H - vp[0]))], W)
    n.path(6, [vn, (vn[0], 66.10), (cx + H, 66.10 - (vn[0] - cx - H))], W)
    c2 = cx + 0.45                                 # leaves room for the bumps of DA4
    couple(p, n, 6, [(cx, 64.9), (cx, 64.5), (c2, 64.05), (c2, 56.9 + (xe - c2)), (xe, 56.9), (xe, 53.62)], [H] * 5, [W] * 5)
    p.path(6, [p.end(), (56.0, 53.62 - (p.end()[0] - 56.0)), (56.0, 53.0)], WB).via((56.0, 53.0))
    n.path(6, [n.end(), (57.0, 53.62 - (57.0 - n.end()[0])), (57.0, 53.0)], WB).via((57.0, 53.0))
    p.path(1, [(56.0, 53.0), ball_x("B10")], WB); n.path(1, [(57.0, 53.0), ball_x("B11")], WB)
    finish(p, n, [((c2 + 0.3, 61), 1, 0.4)], [((c2 - 0.3, 61), 1, 0.4)])


def da4():
    p, n = left_pins("DA4", 54.68, 53.96)
    vn, vp = n.vias[0], p.vias[0]
    cx, xe = 53.50 + SH, 55.25
    k = vp[0] - vp[1] + 0.10                       # x - y of the diagonal of P, N runs one pitch beside it
    kn = k + 2 * H * R2
    p.path(6, [vp, (vp[0], vp[0] - k), (cx - H, cx - H - k)], W); n.path(6, [vn, (vn[0], vn[0] - kn), (cx + H, cx + H - kn)], W)
    yb = 56.9
    couple(p, n, 6, [(cx, 65.3), (cx, yb + (xe - cx)), (xe, yb), (xe, 54.62)], [H, H, H], [W, W, W])
    p.path(6, [p.end(), (55.0, 54.62 - (p.end()[0] - 55.0)), (55.0, 53.0)], WB).via((55.0, 53.0))
    n.path(6, [n.end(), (n.end()[0], 54.50), (55.5, 54.50 - (55.5 - n.end()[0])), (55.5, 54.25)], WB).via((55.5, 54.25))
    p.path(1, [(55.0, 53.0), ball_x("B9")], WB); n.path(1, [(55.5, 54.25), ball_x("A10")], WB)
    finish(p, n, [((cx + 0.3, 62), 2, 0.5)], None)


def outer_left(pair, xn, xp, cx, down):
    """From the vias of a left side pair diagonally down to the vertical centre line cx. P stays clear of its own via."""
    p, n = left_pins(pair, xn, xp)
    vn, vp = n.vias[0], p.vias[0]
    k = vp[0] - vp[1] + 0.13
    kn = k + 2 * H * R2
    p.path(6, [vp, (vp[0], vp[0] - k)], W); n.path(6, [vn, (vn[0], vn[0] - kn)], W)
    c0 = (vp[0] - 0.15 + H / R2, vp[0] - 0.15 - k - H / R2)
    pts = [c0, (cx, c0[1] - (c0[0] - cx))] + down
    couple(p, n, 6, pts, [H] * (len(pts) - 1), [W] * (len(pts) - 1))
    return p, n


def da0():
    cx, xe = 51.90 + SH, 53.425
    p, n = outer_left("DA0", 53.38, 52.66, cx, [(cx, 56.5 + (xe - cx)), (xe, 56.5), (xe, 54.70)])
    for l, x, xb in ((p, 52.95, 53.5), (n, 53.90, 54.5)):
        l.path(6, [l.end(), (x, 54.70 - abs(x - l.end()[0])), (x, 54.25)], WB).via((x, 54.25))
        l.path(1, [(x, 54.25), (xb, 54.25 - (xb - x)), (xb, 53.5)], WB)
    finish(p, n, [((cx + 0.3, 62), 1, 0.4)], [((cx - 0.3, 62), 1, 0.4)])


def da2():
    cx, xe = 52.70 + SH, 54.50
    p, n = outer_left("DA2", 54.03, 53.31, cx, [(cx, 56.5 + (xe - cx)), (xe, 56.5), (xe, 54.80)])
    for l, d, x, b in ((p, -HB, 54.0, "C8"), (n, HB, 55.0, "C9")):
        e = l.end()
        xs = xe - 0.05 + d                             # breakout pair between the vias of B8 and DA4
        l.path(6, [e, (xs, 54.80 - abs(xs - e[0])), (xs, 52.60), (x, 52.60 - abs(x - xs)), (x, 52.0)], WB).via((x, 52.0))
        l.path(1, [(x, 52.0), ball_x(b)], WB)
    finish(p, n, [((cx + 0.3, 62), 1, 0.4)], [((cx - 0.3, 62), 1, 0.4)])


def da8():
    p, n, vx = bottom_pins_l6("DA8")
    cx = vx + 0.20
    nx = n.vias[0][0]
    n.path(6, [n.vias[0], (vx + 0.40, 63.88 - (vx + 0.40 - nx)), (vx + 0.40, 62.55), (cx + H, 62.55 - (vx + 0.40 - cx - H))], W)
    p.path(6, [p.vias[0], (vx, 62.55), (cx - H, 62.55 - (cx - H - vx))], W)
    xe = 57.50
    couple(p, n, 6, [(cx, 62.4), (cx, 61.3 + (xe - cx)), (xe, 61.3), (xe, 55.2), (xe, 51.45)], [H, H, H, HB], [W, W, W, WB])
    for l, x, b in ((p, 57.0, "C11"), (n, 58.0, "C12")):
        l.path(6, [l.end(), (x, 51.45 - abs(x - l.end()[0])), (x, 51.0)], WB).via((x, 51.0))
        l.path(1, [(x, 51.0), ball_x(b)], WB)
    finish(p, n, [((xe + 0.3, 59.3), 1, 0.6)], [((xe - 0.3, 59.3), 1, 0.6)])


def da12(target):
    def build(ext):
        p, n, vx = bottom_pins_l6("DA12")
        cx = vx + 0.20
        nx = n.vias[0][0]
        n.path(6, [n.vias[0], (vx + 0.40, 63.88 - (vx + 0.40 - nx)), (vx + 0.40, 62.55), (cx + H, 62.55 - (vx + 0.40 - cx - H))], W)
        p.path(6, [p.vias[0], (vx, 62.55), (cx - H, 62.55 - (cx - H - vx))], W)
        xe = 59.0
        pts = [(cx, 62.4)]
        if ext > 0.62:
            pts += chamfer([(cx, 62.0), (cx, 60.9), (cx + ext, 60.9), (cx + ext, 59.7), (cx, 59.7), (cx, 58.6)], 0.3)
        pts += [(cx, 55.7 + (xe - cx)), (xe, 55.7), (xe, 54.62)]
        couple(p, n, 6, pts, [H] * (len(pts) - 1), [W] * (len(pts) - 1))
        p.path(6, [p.end(), (58.5, 54.62 - (p.end()[0] - 58.5)), (58.5, 54.25)], WB).via((58.5, 54.25))
        n.path(6, [n.end(), (59.5, 54.62 - (59.5 - n.end()[0])), (59.5, 54.25)], WB).via((59.5, 54.25))
        p.path(1, [(58.5, 54.25), ball_x("A13")], WB); n.path(1, [(59.5, 54.25), ball_x("A14")], WB)
        return p, n
    e = solve(lambda e: late(build(e)), target, 0.63, 4.0)
    p, n = build(e)
    cx = 58.8 + SH
    finish(p, n, [((cx + 0.2, 57.5), 1, 0.4)], [((cx - 0.2, 57.5), 1, 0.4)])


def pins_down(p, n):
    """Both legs from the bottom pins straight down to y 64.15, at the pin pitch."""
    c = (ends(p)[0][0] + ends(n)[0][0]) / 2
    n.path(1, [ends(n)[0], (ends(n)[0][0], 64.2)], W)
    p.path(1, [ends(p)[0], (ends(p)[0][0], 64.2)], W)
    return c


def loop(pair, xl, dx, top, bottom, xe, ye, he):
    """One of the four hairpins that lie inside each other: from the pins down to top, left to xl, down, back right to xe, down to ye."""
    p, n = new(pair)
    c = pins_down(p, n)
    c2 = c + dx
    pts = [(c, 64.2), (c, 64.0)] + ([(c2, 64.0 - abs(dx))] if dx else [])
    k = len(pts) - 1
    pts += chamfer([(c2, 63.8), (c2, top), (xl, top), (xl, bottom), (xe, bottom), (xe, 55.2 if ye < 55.2 and he != H else ye)], 0.35)
    hs = [0.25] + [H] * (len(pts) - 2)
    ws = [W] * len(hs)
    if ye < 55.2 and he != H:
        pts.append((xe, ye)); hs.append(he); ws.append(WB)
    couple(n, p, 1, pts, hs, ws)
    return p, n


TOP = {"DA10": 62.35, "CLKOUT": 61.50, "DB0": 60.65, "DB2": 59.80}
BOT = {"DA10": 55.50, "CLKOUT": 56.45, "DB0": 57.40, "DB2": 58.40}


def bottom_l1(target):
    """DA10, CLKOUT, DB0 and DB2, from the outside to the inside."""
    def a10(x):
        p, n = loop("DA10", x, -0.09, TOP["DA10"], BOT["DA10"], 57.80, 54.9, H)
        n.path(1, [n.end(), (57.5, 54.9 - (n.end()[0] - 57.5)), ball_x("A12")], WB)
        p.path(1, [p.end(), (57.95, 54.9 - abs(57.95 - p.end()[0])), (57.95, 52.95), ball_x("B12")], WB)
        return p, n
    def clk(x):
        p, n = loop("CLKOUT", x, 0.12, TOP["CLKOUT"], BOT["CLKOUT"], 59.0, 52.6, HB)
        n.path(1, [n.end(), (58.89, 51.89), ball_x("C13")], WB)
        p.path(1, [p.end(), (59.11, 51.11), ball_x("D13")], WB)
        return p, n
    def b0(x):
        p, n = loop("DB0", x, 0.0, TOP["DB0"], BOT["DB0"], 60.0, 53.0, HB)
        n.path(1, [n.end(), (59.89, 52.89), ball_x("B14")], WB)
        p.path(1, [p.end(), (60.11, 52.11), ball_x("C14")], WB)
        return p, n
    def b2(x):
        p, n = loop("DB2", x, -0.09, TOP["DB2"], BOT["DB2"], 60.80, 54.9, H)
        n.path(1, [n.end(), (60.5, 54.9 - (n.end()[0] - 60.5)), ball_x("A15")], WB)
        p.path(1, [p.end(), (61.0, 54.9 - (61.0 - p.end()[0])), (61.0, 53.0), ball_x("B15")], WB)
        return p, n
    found = {}
    limit = 53.0
    for name, f, spots in (("DA10", a10, lambda x: [((x - 0.2, 59.0), 2, 0.6)]), ("CLKOUT", clk, lambda x: [((x - 0.2, 59.0), 2, 0.45)]),
                           ("DB0", b0, None), ("DB2", b2, lambda x: [((x + 1.7, BOT["DB2"] - 0.2), 3, 0.36)])):
        x = solve(lambda v: late(f(v)), target[name], 51.8, 57.9)
        p, n = f(x)
        found[name] = round(x, 2)
        finish(p, n, spots and spots(x), None)
    return found


def right_pairs():
    """DB4 to DB12 leave U501 to the right and wrap its corner, DB4 inside. N is the inner leg."""
    c0 = 4.05
    PX, PD = 0.87, 0.95
    xb = [62.0, 62.77, 63.535, 64.30, 65.07]           # between the ball field and the capacitors right of it
    for k, name in enumerate(("DB4", "DB6", "DB8", "DB10", "DB12")):
        p, n = new(name)
        y = (ends(p)[0][1] + ends(n)[0][1]) / 2
        x0 = ends(p)[0][0]
        X = 66.62 + k * PX + SH
        a = 65.15 + 0.25 * k + SH
        c = c0 + k * PD * R2                           # x - y of the inward diagonal
        x = xb[k]
        pts = [(x0, y), (x0 + 0.47, y), (a, y), (X, y - (X - a)), (X, X - c), (x, x - c)]
        hs, ws = [0.25, H, H, H, H], [W] * 5
        if k == 0:                                     # a step in the diagonal makes the shortest pair longer
            xs, yh = 64.90 + SH, 62.10
            pts[4:5] = [(X, yh + 0.35), (X - 0.35, yh), (xs + 0.35, yh), (xs, yh - 0.35), (xs, xs - c)]
            hs, ws = [0.25] + [H] * 8, [W] * 9
        n.path(1, [ends(n)[0], (x0 + 0.001, ends(n)[0][1])], W); p.path(1, [ends(p)[0], (x0 + 0.001, ends(p)[0][1])], W)
        if k == 0:                                     # B16, C16
            pts += [(x, 55.2), (x, 53.1)]; hs += [H, HB]; ws += [W, WB]
            couple(n, p, 1, pts, hs, ws)
            n.path(1, [n.end(), (61.89, 52.89), ball_x("B16")], WB)
            p.path(1, [p.end(), (62.11, 52.11), ball_x("C16")], WB)
        elif k == 1:                                   # D15, D14 through the channel between rows C and D
            pts += [(x, 52.0), (x, 51.5), (x - 0.5, 51.0), (61.45, 51.0)]; hs += [H, HB, HB, HB]; ws += [W, WB, WB, WB]
            couple(n, p, 1, pts, hs, ws)
            n.path(1, [n.end(), (60.25, 51.11), (60.0, 50.86), (60.0, 50.72), (60.22, 50.5), ball_x("D15")], WB)
            p.path(1, [p.end(), (61.25, 50.89), (61.0, 50.64), (61.0, 50.25), (60.75, 50.0), (59.9, 50.0), (59.5, 50.4), ball_x("D14")], WB)
        elif k == 2:                                   # D16, E16
            pts += [(x, 51.4), (x - 1.0, 50.4)]; hs += [H, H]; ws += [W, W]
            couple(n, p, 1, pts, hs, ws)
            e = n.end(); n.path(1, [e, (e[0] - (e[1] - 50.5), 50.5), ball_x("D16")], WB)
            e = p.end(); p.path(1, [e, (e[0] - (e[1] - 50.22), 50.22), (61.5 + 0.72, 50.22), ball_x("E16")], WB)
        elif k == 3:                                   # E15, F15 through the channel between rows E and F
            pts += [(x, 49.7), (x - 0.7, 49.0), (63.2, 49.0), (61.0, 49.0)]; hs += [H, H, H, HB]; ws += [W, W, W, WB]
            couple(n, p, 1, pts, hs, ws)
            n.path(1, [n.end(), (60.89, 49.11), ball_x("E15")], WB)
            p.path(1, [p.end(), (60.89, 48.89), ball_x("F15")], WB)
        else:                                          # G16, H16
            pts += [(x, 49.55), (x - 2.1, 47.45)]; hs += [H, H]; ws += [W, W]
            couple(n, p, 1, pts, hs, ws)
            e = n.end(); n.path(1, [e, (e[0] - (e[1] - 47.5), 47.5), ball_x("G16")], WB)
            e = p.end(); p.path(1, [e, (e[0] - (e[1] - 47.22), 47.22), (61.5 + 0.72, 47.22), ball_x("H16")], WB)
        dx = (X + x) / 2 if k else 62.95 + SH
        finish(p, n, [((dx - 0.12, dx - c + 0.12), 1 if k == 0 else 3, 0.36)], None)


# ---------------------------------------------------------------- clocks and slow lines
def single(net, *runs):
    l = Leg(net)
    for r in runs:
        if r[0] == "via":
            l.via(r[1])
        else:
            l.path(r[0], r[1], r[2])
    return l


def adc_clock():
    n1, p1, n2, p2 = Leg("ADC_CLK_OSC_N"), Leg("ADC_CLK_OSC_P"), Leg("ADC_CLK_N"), Leg("ADC_CLK_P")
    yn, yp = at("Y601", 4), at("Y601", 5)
    rn, rp = at("R601", 1), at("R601", 2)
    # The tracks use the inner side of every pad. That keeps 1 mm to R511, C542, C547 and the supply pad of Y601.
    cx, y0, xn, xp = 59.40 + SH, 78.60, 58.985 + SH, 59.76 + SH
    n1.path(1, [(cx - 0.28, y0), (cx - H, y0 - (0.28 - H))], W); p1.path(1, [(cx + 0.28, y0), (cx + H, y0 - (0.28 - H))], W)
    couple(n1, p1, 1, [(cx, 78.40), (cx, 77.05)], [H], [W])
    n1.path(1, [n1.end(), (xn, 77.05 - (n1.end()[0] - xn)), (xn, rn[1]), (xn, at("C604", 1)[1])], W)
    p1.path(1, [p1.end(), (xp, 77.05 - (xp - p1.end()[0])), (xp, rp[1]), (xp, at("C603", 1)[1])], W)
    cn, cp, un, up = at("C604", 2), at("C603", 2), at("U501", 26), at("U501", 25)
    n2.path(1, [(xn, cn[1]), (xn, 74.15), (un[0], 74.15 - (un[0] - xn)), un], W)
    p2.path(1, [(xp, cp[1]), (xp, 73.75), (up[0], 73.74), up], W)
    return [n1, p1, n2, p2]


def sysclk():
    cx = 48.30
    yn, yp, rn, rp = at("Y602", 5), at("Y602", 4), at("R607", 1), at("R607", 2)
    cn, cp, c2n, c2p, tn, tp = at("C608", 1), at("C607", 1), at("C608", 2), at("C607", 2), at("R602", 1), at("R602", 2)
    def build(xl):
        on, op, n, p = Leg("SYSCLK_OSC_N"), Leg("SYSCLK_OSC_P"), Leg("SYSCLK_N"), Leg("SYSCLK_P")
        n.ball, p.ball = "D3", "E3"
        on.path(1, [(yn[0], rn[1]), rn, (rn[0] + 0.2, rn[1]), (cx + H, rn[1] - (cx + H - rn[0] - 0.2)), (cx + H, 58.6)], W)
        # P is the inner leg and takes a detour to the left between R607 and the pair
        q = [rp, (rp[0], 59.75), (xl, 59.75), (xl, 58.95), (cx - H, 58.95), (cx - H, 58.6)]
        op.path(1, [(yp[0], rp[1])] + chamfer(q, [0.12, 0.12, 0.12, 0.12]), W)
        couple(op, on, 1, [(cx, 58.6), (cx, 57.9)], [H], [W])
        on.path(1, [on.end(), (cn[0], 57.9 - (cn[0] - on.end()[0])), cn], W)
        op.path(1, [op.end(), (cp[0], 57.9 - (op.end()[0] - cp[0])), cp], W)
        # receiver side: capacitor, termination, balls. P stays on the left and reaches E3 below D3.
        n.path(1, [c2n, (tn[0], c2n[1] - abs(c2n[0] - tn[0])), tn, (tn[0], 54.90), (48.11, 54.90 - (tn[0] - 48.11)), (48.11, 50.89), ball_x("D3")], [W, W, W, WB, WB, WB])
        p.path(1, [c2p, (tp[0], c2p[1] - abs(tp[0] - c2p[0])), tp, (tp[0], 54.65), (47.89, 54.65 - (47.89 - tp[0])), (47.89, 50.11), ball_x("E3")], [W, W, W, WB, WB, WB])
        return on, op, n, p
    def skew(xl):
        on, op, n, p = build(xl)
        return delay(op, on) + delay(p, n) - delay(on, op) - delay(n, p)
    xl = solve(skew, 0.0, 47.75, 46.9)
    print(f"SYSCLK detour of P to x = {xl:.2f}, skew {skew(xl):+.1f} ps")
    main = list(build(xl))
    b3, b5, b4, b6 = at("R603", 1), at("R605", 2), at("R604", 1), at("R606", 2)
    x5, x6 = b5[0] + 0.55, b6[0] - 0.55
    extra = [Leg("SYSCLK_P").path(1, [b3, (tp[0], b3[1])], W),
             Leg("SYSCLK_P").path(1, [b5, (x5, b5[1] - 0.55), (x5, c2p[1] + 0.125), (x5 + 0.125, c2p[1]), c2p], W),
             Leg("SYSCLK_N").path(1, [b4, (tn[0], b4[1])], W),
             Leg("SYSCLK_N").path(1, [b6, (x6, b6[1] - 0.55), (x6, c2n[1] + 0.125), (x6 - 0.125, c2n[1]), c2n], W)]
    return main, extra


def slow():
    r, S = [], 0.15
    # SDOUT: U501 pin 64, R545, then L6 between the via rows of the ball field to F12
    a, b = at("R545", 1), at("R545", 2)
    r.append(single("SDOUT_ADC", (1, [at("U501", 64), a], S)))
    v, f = (b[0], 61.70), (58.0, 48.0)
    xl = 62.90
    r.append(single("ADC_SDOUT", (1, [b, v], S), ("via", v), (6, [v, (v[0], 61.4), (xl, 61.4 - (v[0] - xl)), (xl, 49.1), (62.3, 48.5), (58.4, 48.5), (58.0, 48.1), f], S),
                    ("via", f), (1, [f, ball_x("F12")], WB)))
    # the four lines the FPGA drives. Ball, L1, via, L6 up to the resistor, then L6 again to the pins of U501.
    first = {"SDATA": ([ball_x("H13"), (58.89, 46.11), (62.05, 46.11), (62.39, 46.45), (62.75, 46.45)], 63.55),
             "SEN": ([ball_x("H12"), (58.11, 45.89), (63.42, 45.89)], 64.00),
             "SCLK": ([ball_x("J15"), (60.95, 45.05), (63.95, 45.05)], 64.45),
             "RESET": ([ball_x("J16"), (64.78, 45.50)], 64.90)}
    res = {"RESET": "R541", "SCLK": "R542", "SEN": "R544", "SDATA": "R543"}
    pin = {"RESET": 12, "SCLK": 13, "SDATA": 14, "SEN": 15}
    col = {"SDATA": 65.35 + SH, "SEN": 66.05 + SH, "SCLK": 66.75 + SH, "RESET": 67.45 + SH}
    lane = {"SDATA": 69.25, "SEN": 69.70, "SCLK": 70.15, "RESET": 70.60}
    for i, k in enumerate(("SDATA", "SEN", "SCLK", "RESET")):
        q2, q1 = at(res[k], 2), at(res[k], 1)
        w1, xl = first[k]
        a, b = w1[-1], (q2[0] - 0.52, q2[1])
        y1 = {"SDATA": 47.20, "SEN": 46.05, "SCLK": 46.05}.get(k, a[1] + 0.05)
        l6 = [a, (a[0], y1), (xl, y1 + abs(xl - a[0]))]
        l6 += [(xl, b[1] - 0.6), (xl + 0.6, b[1]), b]
        r.append(single(f"ADC_{k}", (1, w1[:-1] + [(min(63.6, a[0]), a[1])], WB), (1, [(min(63.6, a[0]), a[1]), a], S), ("via", a), (6, l6, S), ("via", b), (1, [b, q2], S)))
        c, t = (69.25, q1[1]), (col[k], at("U501", pin[k])[1])
        kx = lane[k]
        s0 = 126.6 + i * 0.64                          # x + y of the diagonal towards U501
        path = [c] + ([(kx, c[1] + kx - c[0])] if kx > c[0] else []) + [(kx, s0 - kx), (t[0], s0 - t[0]), t]
        tail = [t, at("U501", pin[k])]
        if k == "RESET":                               # the via sits below R547, the track runs on into its pad
            t = (t[0], t[1] - 0.20); path[-1] = t
            q = at("R547", 2)
            f = (q[0] - 0.10, t[1] + 0.20)
            tail = [t, f, at("U501", pin[k])]
        l = single(f"{k}_ADC", (1, [q1, c], S), ("via", c), (6, path, S), ("via", t), (1, tail, S))
        if k == "RESET":
            l.path(1, [f, (q[0], f[1] + 0.10), q], S)
        r.append(l)
    return r


# ---------------------------------------------------------------- proposals for ground and supply vias
def seg_seg(a, b, c, d):
    o = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    if o(a, b, c) * o(a, b, d) < 0 and o(c, d, a) * o(c, d, b) < 0:
        return 0.0
    return min(pt_seg(a, c, d), pt_seg(b, c, d), pt_seg(c, a, b), pt_seg(d, a, b))


def proposals(legs):
    """One via for each ground and supply ball between the routes, and a ground via at each pair of layer changes.
    They are no part of the routing. They show that stage 7.5 still has room, and check_lvds.py tests them as copper."""
    tr = [(l.net, *s) for l in legs for s in l.segs]
    vi = [(l.net, v, VP, VH) for l in legs for v in l.vias]
    near = [p for q in PADS.values() for p in q if 45 < p["x"] < 73 and 43 < p["y"] < 76]
    def pad_gap(p, q):
        if p["round"]:
            return math.dist((p["x"], p["y"]), q) - p["w"] / 2
        return math.hypot(max(abs(q[0] - p["x"]) - p["w"] / 2, 0), max(abs(q[1] - p["y"]) - p["h"] / 2, 0))
    def ok(net, q, d, h, ball=None, c=0.105, wb=0.15):
        for n, layer, a, b, w in tr:
            if n != net and pt_seg(q, a, b) - w / 2 - d / 2 < c:
                return False
            if ball and layer == 1 and n != net and seg_seg(ball, q, a, b) - w / 2 - wb / 2 < c:
                return False
        for n, v, vd, vh in vi:
            g = math.dist(q, v)
            if g - (h + vh) / 2 < 0.26 or (n != net and g - (d + vd) / 2 < c) or ("GND" not in (n, net) and g < 0.86):
                return False
        for p in near:
            g = pad_gap(p, q)
            if p["net"] == net:
                if g - h / 2 < 0.06:
                    return False
            else:
                if g - d / 2 < c:
                    return False
                if ball and p["side"] == "top" and min(pad_gap(p, (ball[0] + (q[0] - ball[0]) * t / 12, ball[1] + (q[1] - ball[1]) * t / 12)) for t in range(13)) - wb / 2 < c:
                    return False
        return True
    todo = {}
    for (ref, pin), q in PADS.items():
        if ref == "U301" and pin[0] in "ABCDEFGHJ" and int(pin[1:]) >= 8 and (q[0]["net"] == "GND" or q[0]["net"].startswith("+")):
            b = (q[0]["x"], q[0]["y"])
            cand = [(b[0] + x, b[1] + y) for x, y in ((.5, .5), (-.5, .5), (.5, -.5), (-.5, -.5))]
            cand += [(b[0] + r * math.cos(t * math.pi / 12), b[1] + r * math.sin(t * math.pi / 12)) for r in (.60, .66, .72, .8, .9) for t in range(24)]
            todo[pin] = (q[0]["net"], b, [c for c in cand if ok(q[0]["net"], c, VP, VH, b)])
    got, lost = [], []
    while todo:
        pin = min(todo, key=lambda k: len(todo[k][2]))
        net, b, cand = todo.pop(pin)
        cand = [c for c in cand if ok(net, c, VP, VH, b)]
        if not cand:
            lost.append(pin)
            continue
        vi.append((net, cand[0], VP, VH)); tr.append((net, 1, b, cand[0], 0.15)); got.append((net, b, cand[0], VP, VH))
    # a ground via for the layer changes of the pairs, as large as the place allows
    ends = {}
    for l in legs:
        pair = l.net[:-2] in {q[0].net[:-2] for q in out}
        for i, v in enumerate(l.vias):
            ends.setdefault((l.net[:-2] if pair else l.net, i), []).append(v)
    miss = []
    for key, vs in ends.items():
        if all(any(n == "GND" and math.dist(v, g) <= 1.265 for n, g, *_ in vi) for v in vs):
            continue
        m = (sum(v[0] for v in vs) / len(vs), sum(v[1] for v in vs) / len(vs))
        grid = sorted(((m[0] + i * 0.03, m[1] + j * 0.03) for i in range(-50, 51) for j in range(-50, 51)), key=lambda q: max(math.dist(q, v) for v in vs))
        for group in (vs, vs[:1], vs[1:]) if len(vs) > 1 else (vs,):
            if group is not vs and any(n == "GND" and math.dist(group[0], g) <= 1.265 for n, g, *_ in vi):
                continue
            inside = 44.3 < m[0] < 63.7 and 36.3 < m[1] < 55.7
            for d, h in ((VP, VH),) if inside else ((0.60, 0.30), (VP, VH)) if key[0].startswith("ADC_D") else ((0.60, 0.30),):
                q = next((q for q in grid if all(math.dist(q, v) <= 1.265 for v in group) and ok("GND", q, d, h)), None)
                if q:
                    break
            if q:
                vi.append(("GND", q, d, h)); got.append(("GND", None, q, d, h))
                if group is vs:
                    break
            elif group is not vs or len(vs) == 1:
                miss.append((key[0], tuple(round(c, 2) for c in group[0])))
    # a single ground via inside the +1V8 shape of L4 narrows that strip. It goes when other ground vias already serve its layer changes.
    import json
    shape = json.loads((ROOT / "docs/layout/l4_regions.json").read_text(encoding="utf-8"))["regions"]["+1V8"]
    def inside(q):
        c = False
        for (x1, y1), (x2, y2) in zip(shape, shape[1:] + shape[:1]):
            if (y1 > q[1]) != (y2 > q[1]) and q[0] < x1 + (q[1] - y1) * (x2 - x1) / (y2 - y1):
                c = not c
        return c
    sig = [v for l in legs for v in l.vias]
    for g in [g for g in got if not g[1] and inside(g[2])]:
        rest = [h[2] for h in got if h is not g and h[0] == "GND"]
        if all(any(math.dist(v, r) <= 1.265 for r in rest) for v in sig if math.dist(v, g[2]) <= 1.265):
            got.remove(g)
            print(f"   ground via at {g[2][0]:.2f}, {g[2][1]:.2f} left out, it lies in the +1V8 shape and its layer changes have other ground vias")
    small = sum(1 for g in got if not g[1] and g[3] < 0.5 and not (44.3 < g[2][0] < 63.7 and 36.3 < g[2][1] < 55.7))
    print(f"proposals: {len(got)} vias, {small} single ones outside the ball field only 0.45/0.20, balls without a place {lost}, layer changes without one {miss}")
    return got


# ---------------------------------------------------------------- run
def tidy(segs, joints=()):
    """Round to 0.1 um, drop what has no length then, and join pieces that follow each other in one line. A joint inside a pad stays."""
    r = lambda p: (round(p[0], 4), round(p[1], 4))
    o = []
    for layer, a, b, w in segs:
        a, b = r(a), r(b)
        if a == b:
            continue
        if o and o[-1][0] == layer and o[-1][2] == a and not any(abs(a[0] - x) <= w2 / 2 and abs(a[1] - y) <= h2 / 2 for x, y, w2, h2 in joints) and o[-1][1] != b and o[-1][3] == w and pt_seg(a, o[-1][1], b) < 5e-5 and math.dist(o[-1][1], b) > math.dist(o[-1][1], a):
            o[-1][2] = b
        else:
            o.append([layer, a, b, w])
    return o


def main():
    T = args.clk
    da0(); da2(); da4(); da6(); da8()
    da12(T - 14)
    e = bottom_l1({"DA10": T, "CLKOUT": T, "DB0": T - 12, "DB2": T - 12})
    right_pairs()
    ck = next(q for q in out if "CLKOUT" in q[0].net)
    tc = (delay(ck[0], ck[1]) + delay(ck[1], ck[0])) / 2
    for p, n in out:
        a, b = delay(p, n), delay(n, p)
        print(f"{p.net[4:-2]:7} P {a:6.1f} N {b:6.1f}  skew {a - b:+5.1f}  to CLKOUT {(a + b) / 2 - tc:+6.1f}  vias {len(p.vias)}")
    print("free dimensions", e)
    clk = adc_clock()
    sy, ex = sysclk()
    sl = slow()
    legs = [l for q in out for l in q] + clk + sy + ex + sl
    for l in legs:
        l.segs = tidy(l.segs, [(p["x"], p["y"], p["w"], p["h"]) for q in PADS.values() for p in q if p["net"] == l.net])
    pre = "" if args.adcx == 60 else f"trial_{args.adcx:g}_"
    with open(HERE / f"{pre}lvds_plan.txt", "w", encoding="utf-8", newline="\n") as f:
        f.write(HEADER)
        for l in legs:
            for layer, a, b, w in l.segs:
                f.write(f"T {l.net} L{layer} {a[0]:.4f} {a[1]:.4f} {b[0]:.4f} {b[1]:.4f} {w:.3f}\n")
        for l in legs:
            for v in l.vias:
                f.write(f"V {l.net} {v[0]:.4f} {v[1]:.4f} {VP:.2f} {VH:.2f}\n")
    prop = proposals(legs)
    with open(HERE / f"{pre}lvds_ground_vias.txt", "w", encoding="utf-8", newline="\n") as f:
        f.write(HEADER2)
        for net, b, q, d, h in prop:
            if b:
                f.write(f"T {net} L1 {b[0]:.4f} {b[1]:.4f} {q[0]:.4f} {q[1]:.4f} 0.150\n")
            f.write(f"V {net} {q[0]:.4f} {q[1]:.4f} {d:.2f} {h:.2f}\n")
    with open(HERE / f"{pre}lvds_parts.csv", "w", encoding="utf-8", newline="\n") as f:
        f.write("ref,x_mm,y_mm,rotation_deg,side\n")
        for k, (x, y, a) in sorted(MOVED.items()):
            f.write(f"{k},{x:.3f},{y:.3f},{a},top\n")
        for k in sorted(set(ADC_PARTS) - set(MOVED)) if SH else ():
            x, y, a = PLACED[k]
            f.write(f"{k},{x:.3f},{y:.3f},{a:g},top\n")
    if args.copper:
        write_copper(legs, prop)


def write_copper(legs, prop):
    """The same result as rows for tools/pcb/copper/README.md. Only the single ground vias of the proposals go in, the ball vias belong to fanout."""
    n = lambda v: f"{v:.4f}".rstrip("0").rstrip(".")
    rows = [f"move|top||{k}||{n(x)}|{n(y)}|||||{a}|||" for k, (x, y, a) in sorted(MOVED.items())]
    for l in legs:
        rows += [f"track|L{y}|{l.net}||lvds|{n(a[0])}|{n(a[1])}|{n(b[0])}|{n(b[1])}|{n(w)}|||||" for y, a, b, w in l.segs]
        rows += [f"via|L1-L6|{l.net}||lvds|{n(v[0])}|{n(v[1])}|||{VP}|||{VH}||" for v in l.vias]
    rows += [f"via|L1-L6|{net}||lvds|{n(q[0])}|{n(q[1])}|||{n(d)}|||{n(h)}||" for net, b, q, d, h in prop if not b]
    (ROOT / "tools/pcb/copper/lvds.psv").write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
    print(f"tools/pcb/copper/lvds.psv: {len(rows)} rows")


HEADER = """# Tracks and vias of the ADC LVDS pairs, both clock pairs and the ADC serial lines. Written by plan_lvds.py, checked by check_lvds.py.
# mm, origin at the lower left board corner, y up, seen from the top. Fields are separated by one blank.
# T net layer x1 y1 x2 y2 width      a straight track on L1 (Top Layer) or L6 (Bottom Layer)
# V net x y pad hole                 a through via from L1 to L6
"""

HEADER2 = """# Proposal for stage 7.5, not needed for the routes themselves. Same format as lvds_plan.txt.
# One via with its short track for each ground and supply ball of U301 between the LVDS routes (rows A to J, columns 8 to 16),
# then single ground vias within 1.27 mm of the layer changes of the pairs.
"""

if __name__ == "__main__":
    main()
