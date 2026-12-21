"""Copper of the analog block: J501, J502, both amplifier channels, the ADC inputs, supplies and ground of U501, U105, U106 and U108.

  uv run --no-project --with numpy --with shapely python tools/pcb/route_analog/route_analog.py [-o file.psv]

Writes tools/pcb/copper/analog.psv (format in the README there). Everything is drawn by hand-made rules in this file, there is no router.
Channel 1 is the original. The amplifier part of channel 2 is a copy shifted by 24 mm. From the amplifier outputs to the ADC channel 2 is
the mirror image about x = 60 with the P and N nets exchanged, which is how the pins of U501 and the placement lie.
Every point that belongs to a pad is read from the board, so a pad that is not where this file expects it stops the script."""
import argparse
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "checks"))
import boardlib as B

COPPER = HERE.parent / "copper"
S = 24.0                       # channel 2 minus channel 1, amplifier part
AX = 60.0                      # mirror axis of the ADC part, centre of U501
W = 0.15                       # quiet signal
W50 = 0.16                     # 50 ohm on L1, layout_plan.md section 2
BIG, SMALL = (0.60, 0.30), (0.45, 0.20)

rows, moves = [], {}


# ---------------------------------------------------------------- placement
MOVE = {
    # ref: (x, y, rotation) channel 1 and shared parts. Turned parts had their pads crossed by the mirrored amplifiers.
    "R505": (49.000, 86.950, 180), "C505": (45.100, 81.250, 0), "C507": (50.900, 83.400, 180), "R514": (50.900, 81.250, 0),
    "C501": (48.000, 79.450, 0),
    "C151": (44.900, 71.600, 90), "C152": (51.750, 71.650, 90),
    # ADC inputs of channel 1, about 0.6 mm away from the clock and 0.2 mm up. That gives the clock its 1 mm and C542 room for vias
    "C502": (51.600, 76.250, 270), "C503": (51.600, 74.250, 90), "R508": (52.780, 75.250, 90),
    "R509": (54.350, 75.800, 0), "R510": (54.350, 74.700, 0), "R511": (57.050, 75.200, 270), "R512": (55.950, 75.200, 90),
    "C504": (56.500, 76.800, 0),
    "C542": (61.620, 74.900, 270), "C547": (61.420, 76.750, 270), "R546": (65.400, 77.750, 180),
    "C545": (65.160, 63.480, 0), "C546": (55.140, 63.480, 0),
}
SHIFTED = {"R505": "R525", "C505": "C525", "C507": "C527", "R514": "R534", "C501": "C521"}
MIRROR = {"C502": "C523", "C503": "C522", "R508": "R528", "R509": "R530", "R510": "R529", "R511": "R532", "R512": "R531", "C504": "C524"}
MIRROR_ROT = {"C523": 270, "C522": 90, "R528": 270, "R530": 180, "R529": 180, "R532": 90, "R531": 270, "C524": 0}
for a, b in SHIFTED.items():
    MOVE[b] = (MOVE[a][0] + S, *MOVE[a][1:])
for a, b in MIRROR.items():
    MOVE[b] = (2 * AX - MOVE[a][0], MOVE[a][1], MIRROR_ROT[b])


def load():
    """pads as they are after the move rows of all blocks. ref.pin -> list of (net, x, y, half width, half height)"""
    bd = B.Board(B.DUMP)
    mv = {}
    for f in COPPER.glob("*.psv"):
        if f.stem != "analog":
            for l in f.read_text(encoding="utf-8").splitlines():
                t = l.split("|")
                if t[0] == "move":
                    mv[t[3]] = (float(t[5]), float(t[6]), float(t[11] or 0))
    clash = set(mv) & set(MOVE)
    if clash:
        sys.exit(f"another block moves my parts: {clash}")
    mv.update(MOVE)
    pads = {}
    for p in bd.pads:
        x, y, g = p.x, p.y, p.geom.bounds
        w, h = (g[2] - g[0]) / 2, (g[3] - g[1]) / 2
        if p.ref in mv:
            cx, cy, r0 = bd.comps[p.ref][:3]
            nx, ny, r1 = mv[p.ref]
            d = (r1 - r0) % 360
            c, s = round(math.cos(math.radians(d)), 9), round(math.sin(math.radians(d)), 9)
            x, y = nx + c * (x - cx) - s * (y - cy), ny + s * (x - cx) + c * (y - cy)
            if d in (90, 270):
                w, h = h, w
        pads.setdefault(f"{p.ref}.{p.name}", []).append((p.net, x, y, w, h, p.layers))
    return pads


PADS = load()


def at(pin, net=None):
    n, x, y = PADS[pin][0][:3]
    if net and n != net:
        sys.exit(f"{pin} is on {n}, {net} expected")
    return round(x, 4), round(y, 4)


# ---------------------------------------------------------------- objects
def f(v):
    return f"{v:.4f}".rstrip("0").rstrip(".") if "." in f"{v:.4f}" else f"{v:.4f}"


class T:
    """shift or mirror of a point and the net and part names that go with it"""
    def __init__(s, ch):
        s.ch = ch

    def amp(s, x, y):
        return (x + (S if s.ch == 2 else 0), y)

    def adc(s, x, y):
        return (x, y) if s.ch == 1 else (2 * AX - x, y)

    def net(s, n):
        return n if s.ch == 1 else n.replace("CH1", "CH2")

    def mnet(s, n):
        """mirror: P becomes N of the other channel"""
        if s.ch == 1:
            return n
        t = {"CH1_OUTP": "CH2_OUTN", "CH1_OUTN": "CH2_OUTP", "CH1_F1P": "CH2_F1N", "CH1_F1N": "CH2_F1P", "CH1_F2P": "CH2_F2N", "CH1_F2N": "CH2_F2P",
             "ADC_INP_A": "ADC_INM_B", "ADC_INM_A": "ADC_INP_B", "CH1_RC1": "CH2_RC2", "CH1_RC2": "CH2_RC1"}
        return t.get(n, n)


def track(net, w, *pts, layer="L1", tf=None):
    pts = [tf(*p) if tf else p for p in pts]
    for a, b in zip(pts, pts[1:]):
        if math.dist(a, b) > 1e-4:
            rows.append(f"track|{layer}|{net}||analog|{f(a[0])}|{f(a[1])}|{f(b[0])}|{f(b[1])}|{f(w)}|||||")


def via(net, x, y, size=BIG, tf=None):
    if tf:
        x, y = tf(x, y)
    rows.append(f"via|L1-L6|{net}||analog|{f(x)}|{f(y)}|||{f(size[0])}|||{f(size[1])}||")
    return x, y


def poly(layer, net, name, prio, pts, tf=None):
    pts = [tf(*p) if tf else p for p in pts]
    rows.append(f"poly|{layer}|{net}||{name}|||||{prio}||||0|" + ";".join(f"{f(x)},{f(y)}" for x, y in pts) + ";")


def cutout(layer, name, pts, tf=None):
    pts = [tf(*p) if tf else p for p in pts]
    rows.append(f"cutout|{layer}|||{name}|||||||||0|" + ";".join(f"{f(x)},{f(y)}" for x, y in pts) + ";")


def note(s):
    rows.append("# " + s)


def drop(net, pin, *vias, w=0.3, idx=0, layer="L1", tf=None, size=BIG):
    """vias beside a pad, each with its own short track to the pad"""
    n, x, y = PADS[pin][idx][:3]
    if n != net:
        sys.exit(f"{pin} is on {n}, {net} expected")
    for v in vias:
        v = via(net, *v, size=size, tf=tf)
        track(net, w, (x, y), v, layer=layer)


# ---------------------------------------------------------------- one amplifier with its input, supply and charge pump
def amplifier(ch):
    t = T(ch)
    A, N = t.amp, t.net
    r = lambda ref: ref if ch == 1 else ref[0] + str(int(ref[1:]) + (1 if ref[0] in "UJD" else 20))
    p = lambda pin, net=None: at(f"{r(pin.split('.')[0])}.{pin.split('.')[1]}", net)
    note(f"channel {ch}, input")
    # 50 ohm line. Pads of the SMA and of Rt lie in it
    inp, sjp, sjn, fbn, fbp = N("CH1_IN"), N("CH1_SJP"), N("CH1_SJN"), N("CH1_FBN"), N("CH1_FBP")
    track(inp, W50, p("J501.1", inp), p("R501.2", inp))
    x, y = p("R502.1", inp)
    track(inp, W50, p("R501.2"), A(48.0, 91.0), (x, y + 0.3), (x, y))
    for k, (leg, inner, outer) in enumerate((((45.1756, 97.9), 46.40, 43.95), ((50.8244, 97.9), 49.60, 52.05))):
        for yy in (96.35, 97.70, 99.05):
            for xx in (inner, outer):
                v = via("GND", xx, yy, tf=A)
                for l in ("L1", "L6"):
                    track("GND", 0.4, (v[0], v[1]), (A(leg[0], 0)[0], v[1]), layer=l)
    for yy in (92.75, 93.50, 94.25):
        drop("GND", r("R501") + ".1", A(43.95, yy), w=0.4)
    drop("GND", r("R501") + ".1", A(44.8, 91.95), A(46.0, 92.90), A(46.0, 94.10), w=0.4)
    # ground beside the 50 ohm line. These vias join the ground pour of L1
    for x, y in ((49.05, 91.30), (49.05, 92.90), (49.05, 94.10), (49.05, 95.25), (46.90, 95.25), (46.60, 91.60)):
        via("GND", x, y, tf=A)
    note(f"channel {ch}, summing junctions and feedback")
    # SJP: pin 3, Rf1, Rg1, clamp. SJN: pin 2, Rf2, Rg2
    a, b, c, d = p("U502.3", sjp), p("R504.1", sjp), p("R502.2", sjp), p("D501.3", sjp)
    track(sjp, W, a, (a[0], 86.0), (b[0], 86.0 + a[0] - b[0]), b, (b[0], c[1] - 0.6), (c[0], c[1] - 0.4), c)
    track(sjp, W, c, (c[0] - 0.4, c[1] + 0.15), (d[0] + 0.15, d[1] - 0.10), d)
    a, b, c = p("U502.2", sjn), p("R505.2", sjn), p("R503.2", sjn)
    track(sjn, W, a, (a[0], 86.0), (b[0], 86.0 + b[0] - a[0]), b, (b[0], c[1] - 0.3), (c[0], c[1] - 0.25), c)
    for net, pin, res in ((fbn, "U502.4", "R504.2"), (fbp, "U502.1", "R505.1")):
        a, b = p(pin, net), p(res, net)
        track(net, W, a, (a[0], 85.9), (b[0], 85.9 + abs(b[0] - a[0])), b)
    drop("GND", r("R503") + ".1", A(48.55, 89.62), A(49.22, 89.0), w=0.25)
    drop("GND", r("D501") + ".1", A(44.0, 90.86), A(43.32, 90.2), w=0.4)
    note(f"channel {ch}, VOCM and PD")
    vocm, pd = N("CH1_VOCM"), N("CH1_PD")
    a, b, c = p("U502.9", vocm), p("C505.2", vocm), p("R513.1", vocm)
    track(vocm, W, a, (a[0], 82.35), (a[0] - (82.35 - b[1]), b[1]), b)
    track(vocm, W, b, (b[0], c[1]), c)
    drop("GND", r("C505") + ".1", A(44.02, 81.25), w=0.25)
    a, b = p("U502.12", pd), p("R514.1", pd)
    track(pd, W, a, (a[0], 82.2), (a[0] + 82.2 - b[1], b[1]), b)
    note(f"channel {ch}, supplies of the amplifier")
    v3, vn = "+3V3_ANA", N("-0V23_CH1")
    for k in (5, 6, 7, 8):
        q = p(f"U502.{k}", v3)
        track(v3, 0.24, q, A(45.75, q[1] - A(0, 0)[1]))
    track(v3, 0.5, A(45.72, 83.32), A(45.72, 84.68))
    track(v3, 0.4, p("C506.2", v3), A(45.72, 83.6))
    for yy in (84.30, 85.05):
        v = via(v3, 45.20, yy, tf=A)
        track(v3, 0.4, v, A(45.72, min(yy, 84.6)))
    drop("GND", r("C506") + ".1", A(44.10, 83.40), A(44.68, 82.80), w=0.3)
    for k in (13, 14, 15, 16):
        q = p(f"U502.{k}", vn)
        track(vn, 0.24, q, A(50.2, q[1]))
    track(vn, 0.5, A(50.2, 83.35), A(50.2, 84.65))
    track(vn, 0.4, p("C507.2", vn), A(50.2, 83.4))
    track(vn, 0.4, p("C508.1", vn), A(50.2, 84.6))
    drop("GND", r("C507") + ".1", A(51.87, 83.40), w=0.3)
    drop(v3, r("C508") + ".2", A(51.95, 84.75), w=0.3)
    # -0.23 V: from the output capacitor of the charge pump to the amplifier, above and below C507
    track(vn, 0.3, A(50.2, 84.05), A(52.3, 84.05), A(52.6, 83.75))
    track(vn, 0.4, A(50.0, 83.35), A(50.0, 82.75), A(50.15, 82.60), A(52.05, 82.60), A(52.55, 83.10), p("C511.2", vn))
    a = p("C512.2", vn)
    track(vn, 0.3, A(52.02, 82.60), A(52.02, 81.0), (a[0], a[1]))
    poly("L1", vn, f"A_VNEG{ch}", 2, [(49.1, 83.1), (49.75, 82.4), (52.35, 82.4), (52.35, 83.2), (53.65, 83.2), (53.65, 83.95), (52.35, 84.25), (50.75, 84.25),
                                      (50.75, 84.9), (49.1, 84.9)], tf=A)
    note(f"channel {ch}, charge pump U{503 + ch}")
    cfp, cfn, cres = N("CH1_CFP"), N("CH1_CFN"), N("CH1_CRES")
    a, b = p("U504.6", vn), p("C511.2", vn)
    track(vn, 0.4, a, (a[0], 84.35), (b[0] + 0.4, b[1] + 0.05), b)
    a, b = p("U504.7", cres), p("C510.2", cres)
    track(cres, 0.4, a, (a[0], 84.30), (b[0] - 0.15, b[1] + 0.2), b)
    a, b = p("U504.1", cfp), p("C509.2", cfp)
    track(cfp, 0.4, a, (a[0], 89.1), (a[0] + 0.6, b[1]), b)
    a, b = p("U504.8", cfn), p("C509.1", cfn)
    track(cfn, 0.4, a, (a[0], 86.1), (a[0] + 0.6, b[1]), b)
    a, b, c = p("U504.4", v3), p("C514.2", v3), p("C513.2", v3)
    track(v3, 0.3, a, (a[0], 90.9), (b[0], 91.2), b, (b[0], 92.6), (c[0], 92.9), c)
    drop(v3, r("C514") + ".2", A(54.10, 91.75), w=0.3)
    drop(v3, r("C513") + ".2", A(54.45, 93.10), w=0.4)
    drop("GND", r("C514") + ".1", A(51.95, 91.75), w=0.3)
    drop("GND", r("C513") + ".1", A(51.55, 93.10), A(52.30, 93.85), w=0.4)
    # ground pins of the pump: under its body, which leaves the outside free for the capacitors
    for pin, vx, vy in (("U504.5", 53.12, 86.80), ("U504.3", 53.60, 88.40), ("U504.2", 54.42, 88.40)):
        drop("GND", f"{r('U504')}.{pin[-1]}", A(vx, vy), w=0.3)
    drop("GND", r("C510") + ".1", A(54.60, 81.10), A(55.30, 81.10), w=0.4)
    drop("GND", r("C511") + ".1", A(53.98, 81.75), w=0.4)
    drop("GND", r("C512") + ".1", A(53.37, 79.95), A(54.00, 80.55), w=0.3)
    note(f"channel {ch}, thermal pad and openings")
    for dx in (-0.4, 0.4):
        for dy in (-0.4, 0.4):
            via("GND", 48.0 + dx, 84.0 + dy, tf=A)
    # openings: pins 1 to 4 with the feedback and the summing sides of Rg1, Rg2 and the clamp, and pins 10, 11 with their resistor pads.
    # L3 is opened as well, because a ground pour there would lie 0.17 mm below the opening of L2. L1 keeps the ground pour out.
    top = [(46.15, 85.00), (49.85, 85.00), (49.85, 87.35), (49.00, 87.35), (49.00, 88.65), (47.15, 88.65), (46.45, 89.65), (45.55, 89.65), (45.55, 88.85), (46.15, 88.35)]
    low = [(47.50, 82.97), (48.50, 82.97), (48.50, 82.25), (48.87, 81.92), (48.87, 81.20), (47.13, 81.20), (47.13, 81.92), (47.50, 82.25)]
    for l in ("L2", "L3"):
        cutout(l, f"AMP{ch}_IN_{l}", top, tf=A)
        cutout(l, f"AMP{ch}_OUT_{l}", low, tf=A)
    cutout("L1", f"AMP{ch}_IN_L1", top, tf=A)


# ---------------------------------------------------------------- from the amplifier outputs to the ADC pins
def filter_and_adc(ch):
    t = T(ch)
    M, N = t.adc, t.mnet
    ref = {"R506": "R527", "R507": "R526", "L501": "L504", "L502": "L503", "C501": "C521", **MIRROR}

    def p(pin, net):
        """pad of channel 1 by name, in channel 1 coordinates, after checking that channel 2 has the mirrored net there"""
        q = at(pin, net)
        if ch == 2:
            m = M(*q)
            r0 = pin.split(".")[0]
            r0 = {"U502": "U503", "U501": "U501"}.get(r0) or ref[r0]
            hit = [n for k, v in PADS.items() if k.split(".")[0] == r0 for n, x, y, w, h, _ in v if abs(x - m[0]) < 0.03 and abs(y - m[1]) < 0.03]
            if hit != [N(net)]:
                sys.exit(f"{r0} has {hit} at {m}, {N(net)} expected (mirror of {pin})")
        return q
    note(f"channel {ch}, filter")
    tr = lambda net, *pts, w=W: track(N(net), w, *pts, tf=M)
    for net, pin, res, s in (("CH1_OUTP", "U502.11", "R506.1", 1), ("CH1_OUTN", "U502.10", "R507.1", -1)):
        a, b = p(pin, net), p(res, net)
        tr(net, a, (a[0], 82.15), (b[0], 82.15 - abs(b[0] - a[0])), b)
    for net, res, cap, ind in (("CH1_F1P", "R506.2", "C501.2", "L501.1"), ("CH1_F1N", "R507.2", "C501.1", "L502.1")):
        a, b, c = p(res, net), p(cap, net), p(ind, net)
        tr(net, a, (a[0], 80.05), (b[0], 80.05 - abs(b[0] - a[0])), b, (b[0], 78.95), (c[0], 78.95 - abs(c[0] - b[0])), c)
    a, b, c, d = p("L501.2", "CH1_F2P"), p("C502.2", "CH1_F2P"), p("R508.2", "CH1_F2P"), p("R509.1", "CH1_F2P")
    yp = d[1]
    tr("CH1_F2P", a, (a[0], yp + CP), (a[0] + CP, yp), d)
    a, b, c, d = p("L502.2", "CH1_F2N"), p("C503.2", "CH1_F2N"), p("R508.1", "CH1_F2N"), p("R510.1", "CH1_F2N")
    yn, ym = d[1], yp - 0.55
    tr("CH1_F2N", a, (a[0], ym + CN), (a[0] + CN, ym), (51.35 - (ym - yn), ym), (51.35, yn), d)
    note(f"channel {ch}, ADC inputs")
    # R511, C504, R512 bridge the two inputs, so one input has to pass below R512, between its pads
    a, b, u = p("R509.2", "ADC_INP_A"), p("R511.2", "ADC_INP_A"), p("U501.29", "ADC_INP_A")
    ymid = p("R512.1", "ADC_INM_A")[1] + 0.5
    tr("ADC_INP_A", a, (a[0] + 0.05, a[1]), (a[0] + 0.05 + a[1] - ymid, ymid), (b[0] - 0.75, ymid), (b[0] - 0.25, ymid - 0.5), b)
    # the last piece bends round the pad of the clock capacitor C604 at 1.0 mm and ends at the left edge of pin 29
    tr("ADC_INP_A", b, (b[0] + 0.20, 74.50), (u[0] - 0.37, 74.33), (u[0] - 0.37, 74.14), (u[0] - 0.175, 73.70), (u[0] - 0.09, 73.55), w=0.12)
    a, b, u = p("R510.2", "ADC_INM_A"), p("R512.1", "ADC_INM_A"), p("U501.30", "ADC_INM_A")
    k = 130.935
    tr("ADC_INM_A", a, b, (k - b[1], b[1]), (u[0], k - u[0]), u)
    for net, x0, y0, x1, y1 in (("CH1_RC1", *p("R511.1", "CH1_RC1"), *p("C504.2", "CH1_RC1")), ("CH1_RC2", *p("R512.2", "CH1_RC2"), *p("C504.1", "CH1_RC2"))):
        tr(net, (x0, y0), (x0, y0 + 0.35), (x1, y1 - 0.25), (x1, y1))
    for pin, vy in (("C502.1", 76.70), ("C503.1", 73.80)):
        c = p(pin, "GND")
        for vx in (c[0] - 0.70, c[0] + 0.70):
            track("GND", 0.3, c, (vx, vy), tf=M)
            via("GND", vx, vy, tf=M)


CP, CN = 0.10, 1.55            # corner cuts of F2P and F2N, set so that both halves of a channel have the same length (measure.py)


# ---------------------------------------------------------------- U501, its supplies, VCM, ground
def adc():
    av, dv, vcm = "+1V8_AVDD", "+1V8_DRVDD", "ADC_VCM"
    note("U501, ground pins to the thermal pad and 36 vias of 0.3 mm in it")
    for i in range(6):
        for j in range(6):
            via("GND", 57.0 + 1.2 * i, 66.0 + 1.2 * j)
    for k in (17, 18, 21, 24, 27, 28, 31, 32):
        x, y = at(f"U501.{k}", "GND")
        track("GND", 0.2, (x, y), (x if x > 56.6 else 56.62, 72.45 if x > 56.6 else 72.4) if x < 63.6 else (63.4, 72.4))
    for k in (35, 36, 37):
        x, y = at(f"U501.{k}", "GND")
        track("GND", 0.2, (x, y), (56.6, y))
    x, y = at("U501.49", "GND")
    track("GND", 0.2, (x, y), (x, 65.0), (56.6, 65.6))
    note("U501, AVDD")
    a, b = at("U501.33", av), at("C544.2", av)
    track(av, 0.2, a, (54.85, a[1]), b)
    a2, b2 = at("U501.34", av), at("C543.2", av)
    track(av, 0.2, a2, (54.85, a2[1]), b2)
    for y in (72.80, 71.98):
        via(av, 54.82, y)
    track(av, 0.4, (54.82, 72.80), (54.82, 71.98))
    track(av, 0.3, b, (54.82, 72.80))
    track(av, 0.3, b2, (54.82, 71.98))
    drop("GND", "C544.1", (53.28, 73.55), w=0.3)
    drop("GND", "C543.1", (53.28, 71.05), w=0.3)
    via("GND", 53.28, 72.30)
    track("GND", 0.3, at("C544.1"), at("C543.1"))
    a, b = at("U501.22", av), at("C542.2", av)
    track(av, 0.2, a, (a[0], 73.90), (b[0], 74.27), b)
    drop(av, "C542.2", (62.10, b[1]), w=0.3)
    drop("GND", "C542.1", (62.10, at("C542.1", "GND")[1]), (61.10, 75.08), w=0.3)
    a, b = at("U501.16", av), at("C541.2", av)
    track(av, 0.2, a, (64.75, 73.10), (64.95, 73.30), (65.58, 73.30), b)
    drop(av, "C541.2", (65.88, 73.72), w=0.3)
    drop("GND", "C541.1", (66.72, 73.72), (67.38, 73.00), w=0.3)
    note("U501, VCM. Pin 23 has the clock capacitor on one side and the AVDD capacitor on the other, so it goes down at once")
    a = at("U501.23", vcm)
    A = via(vcm, 60.75, 73.88, SMALL)
    track(vcm, 0.2, a, A)
    c, r, r1, r2 = at("C547.2", vcm), at("R546.2", vcm), at("R513.2", vcm), at("R533.2", vcm)
    Bv = via(vcm, 62.05, c[1], SMALL)
    track(vcm, 0.2, Bv, c)
    D = via(vcm, 64.38, r[1], SMALL)
    track(vcm, W, D, r)
    E = via(vcm, r2[0] - 0.55, r2[1], SMALL)
    track(vcm, W, E, r2)
    G = via(vcm, r1[0] - 0.55, r1[1], SMALL)
    track(vcm, W, G, r1)
    v6 = lambda *p: track(vcm, 0.2, *p, layer="L6")
    v6(A, (60.50, 74.13), (60.50, Bv[1] - 0.13), (60.63, Bv[1]), Bv)
    v6(Bv, (D[0] - (D[1] - Bv[1]), Bv[1]), D)
    v6(D, (D[0], 78.1), (D[0] + E[1] - 78.1, E[1]), E)
    v6((60.50, Bv[1] - 0.13), (60.50, 77.20), (60.00, 77.70), (G[0] + G[1] - 77.7, 77.7), G)
    drop("GND", "C547.1", (62.05, at("C547.1", "GND")[1] + 0.05), w=0.3)
    drop("GND", "R546.1", (65.90, 77.05), w=0.25)
    track("GND", 0.25, via("GND", 64.60, 76.95), (65.90, 77.05))
    note("U501, DRVDD")
    a, b = at("U501.1", dv), at("C545.2", dv)
    v = via(dv, 64.62, 64.36)
    track(dv, 0.2, a, (a[0], 64.60), v)
    track(dv, 0.3, v, (65.20, 64.13), (b[0], 63.75), b)
    drop("GND", "C545.1", (at("C545.1", "GND")[0], 62.85), w=0.3)
    a, b = at("U501.48", dv), at("C546.2", dv)
    v = via(dv, 55.60, 64.38)
    track(dv, 0.2, a, v)
    track(dv, 0.3, v, b)
    drop("GND", "C546.1", (54.18, 63.48), w=0.3)
    note("AVDD to the PD resistors. Channel 1 on L1 beside the filter, channel 2 on L6 round the filter")
    b = at("R514.2", av)
    v = via(av, 50.05, 76.70)
    track(av, W, v, (50.05, 79.55), (b[0], 79.55 + b[0] - 50.05), b)
    b = at("R534.2", av)
    v = via(av, b[0], 80.60)
    track(av, 0.2, v, b)
    track(av, 0.2, v, (b[0], 79.2), (b[0] - 0.6, 78.6), (67.3, 78.6), (66.7, 78.0), (66.7, 74.54), (65.88, 73.72), layer="L6")


def regulators():
    v3, v5, va, av, dv, pg = "+3V3", "+5V0", "+3V3_ANA", "+1V8_AVDD", "+1V8_DRVDD", "PG_3V3"
    note("U105, +1V8_AVDD")
    a, b = at("U105.1", v3), at("C151.2", v3)
    track(v3, 0.5, a, (b[0], a[1]))
    for y in (72.15, 72.90):
        via(v3, 46.04, y)
    track(v3, 0.5, (46.04, 72.15), (46.04, 72.90))
    drop("GND", "C151.1", (43.94, 70.70), (44.90, 70.05), w=0.4)
    drop("GND", "U105.2", (48.05, 71.60), (48.80, 71.60), w=0.4)
    a, b = at("U105.5", av), at("C152.2", av)
    track(av, 0.5, a, (b[0], a[1]))
    for y in (72.18, 72.93):
        via(av, 50.69, y)
    track(av, 0.5, (50.69, 72.18), (50.69, 72.93))
    track(av, 0.4, a, at("TP107.1", av))
    drop("GND", "C152.1", (51.35, 70.08), (52.70, 70.75), w=0.4)
    e = at("U105.3", pg)
    v1 = via(pg, 46.12, e[1], SMALL)
    track(pg, W, e, v1)
    via("GND", 46.12, 69.75)
    note("U106, +3V3_ANA")
    a, b = at("U106.1", v5), at("C153.2", v5)
    track(v5, 0.6, a, (b[0], a[1]))
    for y in (81.10, 81.90):
        via(v5, 36.17, y)
    track(v5, 0.6, (36.17, 81.10), (36.17, 81.90))
    drop("GND", "C153.1", (32.86, 81.50), (33.50, 82.47), w=0.4)
    drop("GND", "U106.2", (38.22, 80.60), (38.97, 80.60), w=0.4)
    a, b = at("U106.5", va), at("C154.2", va)
    track(va, 0.5, a, (b[0], a[1]))
    for y in (81.55, 82.30):
        via(va, 40.80, y)
    track(va, 0.5, (40.80, 81.55), (40.80, 82.30))
    track(va, 0.5, (40.80, 82.30), (b[0], 82.30))
    track(va, 0.5, a, at("TP109.1", va))
    drop("GND", "C154.1", (43.25, 81.05), (43.25, 82.95), w=0.4)
    drop(va, "C548.2", (43.30, 85.36), w=0.4)
    drop("GND", "C548.1", (41.90, 85.36), (41.14, 84.60), w=0.4)
    drop(va, "D501.2", (44.00, 87.64), w=0.4)
    drop(va, "D502.2", (68.00, 87.64), w=0.4)
    e = at("U106.3", pg)
    v2 = via(pg, 36.40, e[1], SMALL)
    track(pg, W, e, v2)
    via("GND", 35.60, 79.30)
    track(pg, W, v1, (46.12, 71.0), (45.72, 71.4), (43.5, 71.4), (36.40, 78.5), v2, layer="L6")
    note("U108, +1V8_DRVDD")
    a, b = at("U108.1", v3), at("C156.2", v3)
    track(v3, 0.5, a, (b[0], a[1]))
    for y in (70.28, 71.03):
        via(v3, 73.36, y)
    track(v3, 0.5, (73.36, 70.28), (73.36, 71.03))
    drop("GND", "C156.1", (74.50, 73.26), (75.46, 72.50), w=0.4)
    drop("GND", "U108.2", (71.36, 71.60), (70.61, 71.60), w=0.4)
    a, b, c = at("U108.5", dv), at("C157.2", dv), at("TP108.1", dv)
    track(dv, 0.5, a, (a[0], 69.88), (b[0], 69.6), b)
    for x in (69.35, 70.10):
        v = via(dv, x, 69.88)
    track(dv, 0.5, (69.35, 69.88), (70.10, 69.88))
    track(dv, 0.4, (69.35, 69.88), c)
    drop("GND", "C157.1", (71.20, 69.76), (71.20, 67.84), w=0.4)
    e = at("U108.3", pg)
    v = via(pg, 73.24, e[1], SMALL)
    track(pg, W, e, v)
    track("GND", 0.4, via("GND", 73.55, 73.35), (74.50, 73.26))
    note("Y601, supply and ground")
    a, b, c, d = at("Y601.1", va), at("Y601.6", va), at("C602.2", va), at("C601.2", va)
    for x in (62.52, 63.22):
        v = via(va, x, 81.72)
        track(va, 0.4, v, (62.85, 81.0))
    track(va, 0.4, (c[0], a[1]), a)
    track(va, 0.3, c, (d[0], d[1]))
    track(va, 0.3, d, (b[0], d[1]))
    drop("GND", "C601.1", (63.75, 79.62), w=0.3)
    drop("GND", "C602.1", (65.32, 80.60), (64.65, 81.58), w=0.4)
    drop("GND", "Y601.3", (57.98, 80.75), (57.98, 80.00), w=0.4)


def islands():
    note("supply islands on L4")
    # +3V3_ANA enters at U106, runs along the top behind both amplifiers and reaches down on both sides of each. Below the openings L4 stays ground.
    poly("L4", "+3V3_ANA", "A_3V3ANA", 2, [
        (38.90, 81.00), (45.70, 81.00), (45.70, 85.60), (44.90, 86.40), (44.90, 90.40), (50.50, 90.40), (50.50, 84.00), (51.30, 81.30), (68.00, 81.30), (69.70, 81.60),
        (69.70, 85.60), (68.90, 86.40), (68.90, 90.40), (74.50, 90.40), (74.50, 84.00), (76.40, 84.00), (76.40, 90.40), (79.20, 90.40), (79.20, 93.80), (38.90, 93.80)])
    poly("L4", "+1V8_AVDD", "A_AVDD", 2, [(48.20, 71.50), (55.30, 71.50), (55.30, 73.10), (66.60, 73.10), (66.60, 77.10), (48.20, 77.10)])
    poly("L4", "+1V8_DRVDD", "A_DRVDD", 2, [(54.90, 62.10), (70.70, 62.10), (70.70, 70.60), (67.80, 70.60), (67.80, 65.45), (54.90, 65.45)])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-o", default=str(COPPER / "analog.psv"))
    a = ap.parse_args()
    note("written by tools/pcb/route_analog/route_analog.py, change that file and not this one")
    for ref, (x, y, r) in sorted(MOVE.items()):
        rows.append(f"move|top||{ref}||{f(x)}|{f(y)}|||||{f(r)}|||")
    for ch in (1, 2):
        amplifier(ch)
        filter_and_adc(ch)
    adc()
    regulators()
    islands()
    seen, out = set(), []
    for r in rows:
        if r.startswith(("track", "via")) and r in seen:
            continue
        seen.add(r)
        out.append(r)
    Path(a.o).write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
    print(len(out), "rows ->", a.o)


if __name__ == "__main__":
    main()
