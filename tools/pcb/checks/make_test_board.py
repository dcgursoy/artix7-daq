"""Writes a made up board.psv on which every rule of the four tools is met, with the real net and pin names, or the same board with one
planted fault. It is not a layout. Every net runs in a lane of its own, with a meander that brings it to its delay.

  uv run --with numpy --with shapely python tools/pcb/checks/make_test_board.py OUT.psv [FAULT]        (no fault name: the good board)

The lengths are worked out here on paper and not with boardlib, so the delays that build() returns are a check on the tools.
DDR_DQ0 to DQ7 carry the awkward geometry: arcs, overlapping ends, ends that only touch, a stub, a doubled track, a track that stops
short of the pad centre and tracks that cross without a common end. CH2_FILTER is left unrouted on purpose."""
import csv, math, sys
from pathlib import Path
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union

T = Path(__file__).resolve().parents[3] / "docs" / "layout"
V = {("L1", 1): 6.01, ("L6", 1): 6.01, ("L3", 1): 6.99, ("L1", 2): 5.76, ("L6", 2): 5.76, ("L3", 2): 7.00}    # ps per mm: 1 single, 2 pair
VZ = {"L1": 0.0, "L3": 0.0175 + 0.0994 + 0.0152 + 0.15 + 0.0076,
      "L6": 0.0175 + 0.0994 + 0.0152 + 0.15 + 0.0152 + 0.92 + 0.0152 + 0.15 + 0.0152 + 0.0994 + 0.0175}       # barrel from the middle of L1
W1 = {"L1": 0.16, "L6": 0.16, "L3": 0.20}
W2 = {"L1": 0.125, "L6": 0.125, "L3": 0.135}
U3, U4, R5 = 100.0, 60.0, 140.0           # x of U301, of U401 and of the parts on the right

FAULTS = """dq_late dq_wrong_layer dq_three_vias dq_open ck_early ca_late clkout_longest txc_long dqs_halves adc_halves usb_halves cclk_long
flash_long adc_clk_via narrow_track pair_two_layers gap_l4 gap_l2_slot l6_over_slot edge_near rail_split rail_neck feed_neck rail_l1_help
island_l2 island_l4 plane_split gnd_via_far rail_vias thermal_few cap_shared cap_shared_sides pair_gap pair_wide pair_apart pair_close
leg_via wrong_stack cut_short""".split()


def rd(n):
    with open(T / f"{n}.csv", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def beside(c, d):
    """a line of right angles moved to its left by d, corners kept sharp"""
    turn = [((b[1] - a[1]) / math.dist(a, b), (b[0] - a[0]) / math.dist(a, b)) for a, b in zip(c, c[1:])]
    out = []
    for i, (x, y) in enumerate(c):
        n = {turn[max(i - 1, 0)], turn[min(i, len(turn) - 1)]}
        out.append((x - d * sum(u for u, _ in n), y + d * sum(v for _, v in n)))
    return out


class Gen:
    def __init__(s, fault=None):
        s.f, s.rows, s.vias, s.exp, s.pours = fault, [], [], {}, []
        s.pkg = {r["ball"]: (float(r["min_ps"]) + float(r["max_ps"])) / 2 for r in rd("package_delays") if r["min_ps"]}
        s.con = rd("net_constraints")
        s.pins = {r["net"]: r["pins"].split() for r in s.con}

    # ---- objects
    def row(s, *f):
        s.rows.append("|".join(str(x) for x in (list(f) + [""] * 15)[:15]))

    def pad(s, pin, net, x, y, w=0.4, h=None, shape=1, layer="L1", hole=0):
        ref, _, nm = pin.partition(".")
        s.row("pad", layer, net, ref, nm, f"{x:.5f}", f"{y:.5f}", "", "", w, h or w, 0, hole, shape, f"{w};{h or w};{w};{h or w};" + ("1;0;0;0" if hole else ""))
        if hole:
            s.vias.append((net, x, y, w))

    def via(s, net, x, y, d=0.45, hole=0.2):
        s.row("via", "L1-L6", net, "", "", f"{x:.5f}", f"{y:.5f}", "", "", d, "", "", hole)
        s.vias.append((net, x, y, d))

    def trk(s, net, layer, pts, w):
        for (a, b), (c, d) in zip(pts, pts[1:]):
            if math.dist((a, b), (c, d)) > 1e-9:
                s.row("track", layer, net, "", "", f"{a:.5f}", f"{b:.5f}", f"{c:.5f}", f"{d:.5f}", w)

    def arc(s, net, layer, cx, cy, r, a0, w):
        """a quarter circle that starts at angle a0"""
        s.row("arc", layer, net, "", "", f"{cx:.5f}", f"{cy:.5f}", a0, a0 + 90, w, r)

    def pour(s, net, layer, g, name):
        s.pours.append([net, layer, g, name])

    def ball(s, net, ref):
        p = next(p for p in s.pins[net] if p.startswith(ref + "."))
        return p, s.pkg.get(p[5:], 0.0) if ref == "U301" else 0.0

    # ---- one single line in a lane, from U301 at x0 to x1
    def single(s, net, y, x1, layer, ps=None, b="U401", mm=None, n=12, tail=None, variant=None):
        (pa, pk), (pb, _) = s.ball(net, "U301"), s.ball(net, b)
        w, sg, x0 = W1[layer], 1 if x1 > U3 else -1, U3
        s.pad(pa, net, x0, y)
        s.pad(pb, net, x1, y)
        inner = layer != "L1"
        xa, xb = (x0 + 0.7 * sg, x1 - 0.7 * sg) if inner else (x0, x1)
        t0, fixed = pk, 0.0
        if inner:
            fixed = 1.4 + 2 * VZ[layer]
            t0 += 1.4 * V["L1", 1] + 2 * VZ[layer] * 7.0
            for x, xp in ((xa, x0), (xb, x1)):
                far = s.f == "gnd_via_far" and net == "DDR_DQ9" and x == xa
                s.via(net, x, y)
                s.via("GND", x, y + (1.35 if far else 1.0))
                stop = 0.1 * sg if variant == "short" and xp == x1 else 0.0
                s.trk(net, "L1", [(xp - stop, y), (x, y)], 0.16)
        straight = abs(xb - xa)
        L = (ps - t0) / V[layer, 1] if ps is not None else mm - fixed if mm is not None else straight
        extra = L - straight                                    # length the meander has to add
        r, over = 0.25, {"cross": 1.0}.get(variant, 0.0)        # the crossing tracks step up and down by 0.5 mm
        extra += 4 * (2 * r - math.pi * r / 2) if variant == "arc" else -over
        assert extra > -1e-6, (net, extra)
        n = 4 if variant == "arc" else n
        h, step = max(extra, 0) / (2 * n), (straight - 7) / n
        assert variant != "arc" or h > 2 * r, (net, h)
        pts = [(xa, y)]
        for i in range(n if extra > 1e-6 else 0):
            q = xa + sg * (2.5 + i * step)
            pts += [(q, y), (q, y + h), (q + sg * step / 2, y + h), (q + sg * step / 2, y)]
        (p, _), m = pts[-1], (pts[-1][0] + xb) / 2
        at = lambda d: m + sg * d
        if variant == "arc":                                    # the last bump gets four round corners
            q, q2 = pts[-4][0], pts[-1][0]
            f = lambda right, left: right if sg > 0 else left
            s.trk(net, layer, pts[:-4] + [(q - sg * r, y)], w)
            s.arc(net, layer, q - sg * r, y + r, r, f(270, 180), w)
            s.trk(net, layer, [(q, y + r), (q, y + h - r)], w)
            s.arc(net, layer, q + sg * r, y + h - r, r, f(90, 0), w)
            s.trk(net, layer, [(q + sg * r, y + h), (q2 - sg * r, y + h)], w)
            s.arc(net, layer, q2 - sg * r, y + h - r, r, f(0, 90), w)
            s.trk(net, layer, [(q2, y + h - r), (q2, y + r)], w)
            s.arc(net, layer, q2 + sg * r, y + r, r, f(180, 270), w)
            s.trk(net, layer, [(q2 + sg * r, y), (xb, y)], w)
        elif variant == "overlap":                              # two tracks that share 0.4 mm
            s.trk(net, layer, pts + [(at(0.2), y)], w)
            s.trk(net, layer, [(at(-0.2), y), (xb, y)], w)
        elif variant == "touch":                                # ends 0.15 mm apart, joined by their round ends only
            s.trk(net, layer, pts + [(at(-0.075), y)], w)
            s.trk(net, layer, [(at(0.075), y), (xb, y)], w)
        elif variant == "cross":                                # up at -0.5, back at +0.5, every track 0.3 mm longer than needed
            s.trk(net, layer, pts + [(at(-0.2), y)], w)
            s.trk(net, layer, [(at(-0.5), y - 0.3), (at(-0.5), y + 0.8)], w)
            s.trk(net, layer, [(at(-0.8), y + 0.5), (at(0.8), y + 0.5)], w)
            s.trk(net, layer, [(at(0.5), y + 0.8), (at(0.5), y - 0.3)], w)
            s.trk(net, layer, [(at(0.2), y), (xb, y)], w)
        else:
            s.trk(net, layer, pts + [(xb, y)], w)
            if variant == "stub":
                s.trk(net, layer, [(m, y), (m, y - 0.8)], w)
            if variant == "double":
                s.trk(net, layer, [(p, y), (xb, y)], w)
        if tail:                                                # past the memory to the termination resistor
            r_ = next(p for p in s.pins[net] if p.startswith("R4"))
            s.trk(net, "L1", [(x1, y), (x1 + sg * tail, y)], 0.16)
            s.pad(r_, net, x1 + sg * tail, y, 0.5, 0.5, 2)
            s.pad(r_.split(".")[0] + ".2", "VTT_DDR", x1 + sg * (tail + 1), y, 0.5, 0.5, 2)
        s.exp[net] = (t0 + L * V[layer, 1], L + fixed)
        return s.exp[net][0]

    # ---- a pair in a lane. dy0, dy1 = half the pad pitch at both ends
    def pair(s, p, n, y, x0, x1, layer, ps=None, b="U401", dy0=0.4, dy1=0.4, w=None, gap=0.20, bumps=6, pins=None, pk=None, hole1=0, tail=0,
             late=0.0, apart=None):
        """late: ps by which the P half is made longer than the N half"""
        sg, w, inner, o = 1 if x1 > x0 else -1, w or W2[layer], layer != "L1", None
        o = (w + gap) / 2
        ends = pins or {k: (s.ball(k, "U301")[0], s.ball(k, b)[0]) for k in (p, n)}
        pk = pk or {k: s.ball(k, "U301")[1] for k in (p, n)}
        xa, xb = (x0 + 0.7 * sg, x1 - 0.7 * sg) if inner else (x0, x1)
        da, db = abs(dy0 - o), abs(dy1 - o)                     # the halves close in at 45 degrees
        fixed = 1.4 + 2 * VZ[layer] if inner else 0.0
        base = (1.4 * V["L1", 1] + 2 * VZ[layer] * 7.0 if inner else 0) + math.sqrt(2) * (da + db) * V[layer, 1]
        k = V[layer, 2]
        ca, cb = xa + sg * da, xb - sg * db                     # they run coupled between these
        straight = abs(cb - ca)
        extra = 0.0 if ps is None else (ps - (pk[p] + pk[n]) / 2 - base) / k - straight
        assert extra > -1e-6, (p, extra)
        d = pk[p] - pk[n] - late                                # ps by which the track of N has to be longer
        short, side = (n, -1) if d > 0 else (p, 1)
        hs = abs(d) / 2 / V[layer, 1] if abs(d) > 0.02 else 0.0
        h, step = extra / (2 * bumps), (straight - 11) / bumps
        c = [(ca, y)]
        for i in range(bumps if h > 1e-6 else 0):
            q = ca + sg * (5 + i * step)
            c += [(q, y), (q, y + h), (q + sg * step / 2, y + h), (q + sg * step / 2, y)]
        c.append((cb, y))
        for net, sd in ((p, 1), (n, -1)):
            line = beside(c, o * sd * sg)
            un = 0.0
            if hs and net == short:                             # one bump away from the other half evens out the package
                yy, q = line[0][1], ca + sg * 1.5
                line = [line[0], (q, yy), (q, yy + side * hs), (q + sg * 0.8, yy + side * hs), (q + sg * 0.8, yy)] + line[1:]
                un = 2 * hs + 0.8
            if apart and net == p:                              # planted: this half leaves the other for a while
                yy, q, (g, l) = line[-1][1], cb - sg * 0.5, apart
                line = line[:-1] + [(q - sg * (2 * g + l), yy), (q - sg * (g + l), yy + g), (q - sg * g, yy + g), (q, yy)] + line[-1:]
            s.trk(net, layer, [(xa, y + sd * dy0)] + line + [(xb, y + sd * dy1)], w)
            for x, xp, dy, pin in ((xa, x0, dy0, ends[net][0]), (xb, x1, dy1, ends[net][1])):
                big = hole1 and xp == x1
                s.pad(pin, net, xp, y + sd * dy, 0.9 if big else 0.4 if dy >= 0.4 else 0.24, layer="ALL" if big else "L1", hole=hole1 if big else 0)
                if inner:
                    s.via(net, x, y + sd * dy)
                    s.trk(net, "L1", [(xp, y + sd * dy), (x, y + sd * dy)], 0.16)
            if tail:
                s.trk(net, "L1", [(x1, y + sd * dy1), (x1 + sg * tail, y + sd * dy1)], 0.16)
                s.pad(next(q for q in s.pins[net] if q.startswith("R4")), net, x1 + sg * tail, y + sd * dy1, 0.4, 0.4, 2)
            mm = LineString(line).length
            s.exp[net] = (pk[net] + base + (mm - un) * k + un * V[layer, 1], mm + math.sqrt(2) * (da + db) + fixed)
        if inner:
            for x in (xa, xb):
                s.via("GND", x, y + 1.2)
                s.via("GND", x, y - 1.2)
        return (s.exp[p][0] + s.exp[n][0]) / 2


def build(fault=None):
    """rows of the file and net -> (ps, mm)"""
    s = Gen(fault)
    F = lambda *n: fault in n
    y, t0 = 3.0, {}
    odd = dict(DDR_DQ0="arc", DDR_DQ1="overlap", DDR_DQ2="touch", DDR_DQ3="stub", DDR_DQ5="double", DDR_DQ6="short", DDR_DQ7="cross")
    for byte, layer, mem, tb in ((0, "L3", range(0, 8), 405.0), (1, "L6", range(8, 16), 380.0)):
        t0[byte] = dqs = s.pair(f"DDR_DQS{byte}_P", f"DDR_DQS{byte}_N", y, U3, U4, layer, ps=tb, late=8.0 if F("dqs_halves") and byte == 0 else 0)
        y += 3.5
        for net in [f"DDR_DQ{i}" for i in mem] + [f"DDR_DM{byte}"]:
            ps = dqs + {"DDR_DQ4": 13 if F("dq_late") else 3, "DDR_DM0": 7.5}.get(net, 0)      # 7.5 ps is outside the target and accepted
            if F("dq_open") and net == "DDR_DQ7":
                s.pad(s.ball(net, "U301")[0], net, U3, y)
                s.pad(s.ball(net, "U401")[0], net, U4, y)
                s.trk(net, "L1", [(U3, y), (U3 - 5, y)], 0.16)
            else:
                s.single(net, y, U4, "L6" if F("dq_wrong_layer") and net == "DDR_DQ6" else layer, ps, variant=odd.get(net))
            y += 2.5
    ck = s.pair("DDR_CK_P", "DDR_CK_N", y, U3, U4, "L3", ps=t0[0] + (30 if F("ck_early") else 170), tail=4)
    y += 4.5
    for i, net in enumerate(r["net"] for r in s.con if r["class"] == "DDR_CA" and r["length_group"] == "DDR_CA"):
        ps = ck + (20 if i % 2 else -20)
        if net == "DDR_A7" and not F("ck_early"):
            ps = ck + (60 if F("ca_late") else -90)             # 90 ps early is accepted, 60 ps late is not
        s.single(net, y, U4, "L6" if i < 4 else "L3", ps, tail=4.0, n=16)
        if net == "DDR_A9":                                     # its wide antipad in L2 and L4 reaches under this line, which is no gap
            s.via("VREF_DDR", 80, y - 0.6)
        y += 2.5
    left, y = y, 3.0
    # ---- right side: ADC pairs, RGMII, flash, clocks
    adc, data = [p["pair"] for p in rd("diff_pairs") if p["pair"].startswith("ADC_D")], []
    for i, nm in enumerate(adc):
        kw = dict(late=14.0) if F("adc_halves") and nm == "ADC_DB6" else {}
        if nm == "ADC_DA12":
            kw = {"pair_gap": dict(gap=0.26), "pair_wide": dict(w=0.20), "pair_apart": dict(apart=(0.9, 2.4)), "pair_close": dict(gap=0.08)}.get(fault, {})
        data.append(s.pair(nm + "_P", nm + "_N", y, U3, R5, "L6" if nm.startswith("ADC_DB") and nm != "ADC_DB12" else "L1",
                           ps=None if F("pair_two_layers", "leg_via") and nm == "ADC_DA6" else 396 + (i % 3) * 8, b="U501", dy1=0.25, **kw))
        y += 3.5
    if F("pair_two_layers", "leg_via"):                         # one half dives to L6, for 20 mm or for 2 mm
        s.rows = [r for r in s.rows if not r.startswith("track|L1|ADC_DA6_P|")]
        c, x1 = 3.0 + 3.5 * adc.index("ADC_DA6"), 130.0 if F("pair_two_layers") else 112.0
        q = c + 0.1625
        s.trk("ADC_DA6_P", "L1", [(U3, c + 0.4), (U3 + 0.2375, q), (110, q)], 0.125)
        s.trk("ADC_DA6_P", "L6", [(110, q), (x1, q)], 0.125)
        s.trk("ADC_DA6_P", "L1", [(x1, q), (R5 - 0.0875, q), (R5, c + 0.25)], 0.125)
        for x in (110, x1):
            s.via("ADC_DA6_P", x, q)
            s.via("GND", x, q + 1.0)
        s.exp.pop("ADC_DA6_P")
    s.pair("ADC_CLKOUT_P", "ADC_CLKOUT_N", y, U3, R5, "L1", ps=max(data) + (6 if F("clkout_longest") else -9), b="U501", dy1=0.25)
    y += 3.5
    rgmii = [("TXC", "R723", 383 if F("txc_long") else 372), ("TXD0", "R725", 375), ("TXD1", "R726", 390), ("TXD2", "R727", 376), ("TXD3", "R728", 375), ("TX_CTL", "R724", 377)]
    rgmii += [(n, f"R{716 + i}", 362 + i + 3 * V["L1", 1]) for i, n in enumerate(("RXC", "RX_CTL", "RXD0", "RXD1", "RXD2", "RXD3"))]
    for sig, r, ps in rgmii:                                    # U701 to a resistor 3 mm away, then to U301. ps for both together
        net, far = "PHY_" + sig, "RGMII_" + sig
        s.pad(s.ball(net, "U701")[0], net, R5, y, 0.24)
        s.trk(net, "L1", [(R5, y), (R5 - 3, y)], 0.16)
        s.pad(r + ".2", net, R5 - 3, y, 0.5, 0.5, 2)
        s.single(far, y, R5 - 4, "L1", ps - 3 * V["L1", 1], b=r, n=8 if sig[0] == "T" else 12)
        t, mm = s.exp.pop(far)
        s.exp[far if sig[0] == "T" else net] = (t + 3 * V["L1", 1], mm + 3)      # a path goes by the net at its driver
        y += 2.5
    clk = 43 if F("cclk_long") else 32
    for i, (net, more) in enumerate({"CCLK": 0, "QSPI_DQ0": 1, "QSPI_DQ1": 2, "QSPI_DQ2": 9.5 if F("flash_long") else 7.5, "QSPI_DQ3": 3, "QSPI_CS_N": 4}.items()):
        s.single(net, y, 130, "L6" if net == "QSPI_DQ1" else "L1", mm=clk + more, b="U203", n=14)
        y += 2.5
    clocks = (("SYSCLK_OSC", "SYSCLK", "U301", 130, 103, U3, "C607", "C608", "Y602.4", "Y602.5", 0.4),
              ("ADC_CLK_OSC", "ADC_CLK", "U501", 180, 143, R5, "C603", "C604", "Y601.5", "Y601.4", 0.25))
    for osc, ck_, u, xo, xc, xu, cp, cn, op, on, dy in clocks:  # oscillator, capacitors, receiver
        P, N = osc + "_P", osc + "_N"
        pk = {h: s.ball(ck_ + h, u)[1] for h in ("_P", "_N")}
        s.pair(P, N, y, xc + 0.5, xo, "L1", dy0=0.35, dy1=0.6, pins={P: (cp + ".1", op), N: (cn + ".1", on)}, pk={P: 0, N: 0}, late=pk["_N"] - pk["_P"])
        for h, part, sd in (("_P", cp, 1), ("_N", cn, -1)):
            path = [(xu, y + sd * dy), (xu + 1.5, y + sd * 0.35), (xc - 0.5, y + sd * 0.35)]
            s.trk(ck_ + h, "L1", path, 0.125)
            s.pad(s.ball(ck_ + h, u)[0], ck_ + h, xu, y + sd * dy, 0.24 if dy < 0.4 else 0.4)
            s.pad(part + ".2", ck_ + h, xc - 0.5, y + sd * 0.35, 0.5, 0.5, 2)
            t, mm = s.exp[osc + h]
            L = LineString(path).length
            s.exp[osc + h] = (t + pk[h] + L * V["L1", 1], mm + L)
        if F("adc_clk_via") and u == "U501":                    # both halves take a short dive to L6
            for net, sd in ((P, 1), (N, -1)):
                s.rows = [r for r in s.rows if not r.startswith(f"track|L1|{net}|")]
                q = y + sd * 0.1625
                s.trk(net, "L1", [(xc + 0.5, y + sd * 0.35), (xc + 0.6875, q), (160, q)], 0.125)
                s.trk(net, "L6", [(160, q), (165, q)], 0.125)
                s.trk(net, "L1", [(165, q), (xo - 0.4375, q), (xo, y + sd * 0.6)], 0.125)
                for x in (160, 165):
                    s.via(net, x, q)
                    s.via("GND", x, y + 0.9)
        y += 3.5
    right, y = y, 60.0
    # ---- far right: Ethernet, USB, one filter
    for i in range(4):
        P, N = f"ETH_MDI{i}_P", f"ETH_MDI{i}_N"
        pins = {n: (s.ball(n, "U701")[0], s.ball(n, "J701")[0]) for n in (P, N)}
        if i != 2:
            s.pair(P, N, y, R5, 180, "L1", dy0=0.2, dy1=0.6, pins=pins, pk={P: 0, N: 0}, hole1=0.9)
        else:                                                   # to L6 before the jack
            for n, sd in ((P, 1), (N, -1)):
                s.pad(pins[n][0], n, R5, y + sd * 0.2, 0.24)
                s.trk(n, "L1", [(R5, y + sd * 0.2), (R5 + 0.0375, y + sd * 0.1625), (165, y + sd * 0.1625), (165.2375, y + sd * 0.4)], 0.125)
                s.via(n, 165.2375, y + sd * 0.4)
                s.trk(n, "L6", [(165.2375, y + sd * 0.4), (165.475, y + sd * 0.1625), (179.5625, y + sd * 0.1625), (180, y + sd * 0.6)], 0.125)
                s.pad(pins[n][1], n, 180, y + sd * 0.6, 0.9, layer="ALL", hole=0.9)
                s.via("GND", 165.2375, y + sd * 1.2)
        y += 3.5
    for net, sd, u, j1, j2 in (("USB_DP", 1, "U201.8", "J101.A6", "J101.B6"), ("USB_DN", -1, "U201.7", "J101.A7", "J101.B7")):
        pts = [(R5, y + sd * 0.25), (R5 + 0.105, y + sd * 0.145)]
        if F("usb_halves") and sd > 0:
            pts += [(150, y + 0.145), (150, y + 1.045), (150.7, y + 1.045), (150.7, y + 0.145)]
        s.trk(net, "L1", pts + [(160, y + sd * 0.145), (160.105, y + sd * 0.25), (161.7, y + sd * 0.25)], 0.14)
        for q, x in ((u, R5), (j1, 160.105), (j2, 161.7)):
            s.pad(q, net, x, y + sd * 0.25, 0.24)
    y += 4
    xs = [156, 154, 152.5, 150.5, 149, 145, 143.5, R5]
    for sd, nets, pin in ((1, ("CH1_OUTP", "CH1_F1P", "CH1_F2P", "ADC_INP_A"), ("U502.11", "R506.1", "R506.2", "L501.1", "L501.2", "R509.1", "R509.2", "U501.29")),
                          (-1, ("CH1_OUTN", "CH1_F1N", "CH1_F2N", "ADC_INM_A"), ("U502.10", "R507.1", "R507.2", "L502.1", "L502.2", "R510.1", "R510.2", "U501.30"))):
        for i, net in enumerate(nets):
            s.trk(net, "L1", [(xs[2 * i], y + sd * 0.8), (xs[2 * i + 1], y + sd * 0.8)], 0.2)
            for q in (0, 1):
                s.pad(pin[2 * i + q], net, xs[2 * i + q], y + sd * 0.8, 0.5, 0.5, 2)
    if F("dq_three_vias"):                                      # DM1 hops to L1 on its last straight piece
        r = [r for r in s.rows if r.startswith("track|L6|DDR_DM1|")][-1]
        f = r.split("|")
        x0, x1, yy = float(f[5]), float(f[7]), float(f[6])
        m = (x0 + x1) / 2
        s.rows.remove(r)
        s.trk("DDR_DM1", "L6", [(x0, yy), (m + 0.3, yy)], 0.16)
        s.trk("DDR_DM1", "L1", [(m + 0.3, yy), (m - 0.3, yy)], 0.16)
        s.trk("DDR_DM1", "L6", [(m - 0.3, yy), (x1, yy)], 0.16)
        for d in (0.3, -0.3):
            s.via("DDR_DM1", m + d, yy)
        s.via("GND", m, yy + 0.9)
    if F("narrow_track"):
        s.rows = [r.replace("|0.2|", "|0.1|") if r.startswith("track|L3|DDR_A9|") else r for r in s.rows]
    power(s, fault, left)
    planes(s, fault, max(left, right) + 8)
    return finish(s, fault)


def power(s, fault, top):
    F = lambda *n: fault in n
    load = {r["rail"]: r["load_pins"].split() for r in rd("power_nets")}

    def tap(pin, net, x, y, dx=0.8, d=0.6):
        s.pad(pin, net, x, y, 0.4)
        s.trk(net, "L1", [(x, y), (x + dx, y)], 0.3)
        s.via(net, x + dx, y, d, 0.3)

    def source(net, pins, y, n):
        """the source pads in an L1 pour with n vias"""
        for i, p in enumerate(pins):
            s.pad(p, net, 18, y - 2 + 1.2 * i, 1.0, 1.0, 2)
        s.pour(net, "L1", box(17, y - 4.4, 26, y + 4.4), net + "_L1")
        for i in range(n):
            s.via(net, 21 + 1.2 * (i % 4), y - 2.4 + 1.6 * (i // 4), 0.6, 0.3)

    # +1V35 covers the memory lanes and reaches them through a neck of 7.4 mm
    big = unary_union([box(14, 5, 30, 25), box(29, 11.3, 41, 18.7), box(40, -3, 101.9, top + 8)])
    source("+1V35", ["L103.2"], 15, 6)
    for i in range(4):
        tap(("U401.A1", "U401.A8", "U401.B2", "U401.C1")[i], "+1V35", U4, top + 1.5 * i)
        tap(("U301.A6", "U301.B3", "U301.D7", "U301.E4")[i], "+1V35", U3, top + 1.5 * i, -0.8)
    tap("U402.2", "+1V35", 45, top + 2)
    if F("gap_l4"):                                             # a cut across the first memory lanes. The rail stays in one piece
        big = big.difference(box(79.8, -4, 80.1, 60))
    s.pour("+1V35", "L4", big, "+1V35_L4")
    s.pour("VTT_DDR", "L1", box(54.4, 60, 55.4, top + 1), "VTT_L1")
    s.pad("U402.3", "VTT_DDR", 54.9, top, 0.4)
    bands = [("+1V0", 3.1, 8, ["L101.2"], U3), ("+3V3", 5, 6, ["L104.2"], U3), ("+2V5", 1, 2, ["U107.5"], U3), ("+1V8", 1, 2, ["L102.2"], U3),
             ("+1V8_AVDD", 1, 2, ["U105.5"], R5), ("+1V8_DRVDD", 1, 2, ["U108.5"], R5), ("+3V3_ANA", 1, 2, ["U106.5"], 150),
             ("+5V0", 8, 12, ["U100.6"], 150), ("VBUS", 8, 12, ["J101.A4", "J101.A9", "J101.B4", "J101.B9"], 150)]
    others = {"+3V3": ["U301", "U701", "J301"], "+1V8_AVDD": ["U501"], "+1V8_DRVDD": ["U501"], "+3V3_ANA": ["U502", "U503"],
              "+5V0": ["U101", "U102", "U103", "U104"], "VBUS": ["U100"]}
    for k, (net, neck, nv, src, xl) in enumerate(bands):
        y, w = -16.0 - 13 * k, neck + 0.3
        if F("rail_neck") and net == "+1V0":
            w = 2.6
        if F("rail_l1_help") and net == "VBUS":                 # 5 mm on L4 and 3.5 mm on L1 make 8.5 mm together
            w = 5.0
            s.pour(net, "L1", box(25, y - 4.4, 151, y - 0.9), "VBUS_L1B")
        source(net, src, y, nv - (F("rail_vias") and net == "+3V3"))
        x0 = 15
        if net == "+1V8":                                       # fed on L6, then the strip on L4
            s.trk(net, "L6", [(21, y - 2.4), (62, y - 2.4)], 1.2 if F("feed_neck") else 1.6)
            for x in (60, 61.5):
                s.via(net, x, y - 2.4, 0.6, 0.3)
            x0 = 58
        g = unary_union([box(x0, y - 5, 68, y + 5), box(67, y - w / 2, 81, y + w / 2), box(80, y - 5, xl + 12, y + 5)])
        if F("rail_split") and net == "+2V5":
            g = g.difference(box(72, y - 5, 72.3, y + 5))
        s.pour(net, "L4", g, net + "_L4")
        i = 0
        for r in others.get(net, ["U301"]):
            for p in [q for q in load[net] if q.startswith(r + ".")][:4]:
                if r == "J301":
                    s.pad(p, net, 105 + 2.54 * (i % 2), y, 1.0, layer="ALL", hole=0.8)
                elif r == "U701":
                    tap(p, net, 108, y - 4 + 0.9 * i)
                else:
                    tap(p, net, xl, y - 4 + 0.7 * i)
                i += 1
    y = -16.0
    for i, c in enumerate(("C301", "C302", "C303", "C304")):    # capacitors at U301, every pad with its own via
        yy = y - 4 + 2.2 * i
        if F("cap_shared") and c == "C302":                     # both +1V0 pads on the via of C301
            s.pad("C302.2", "+1V0", 91.6, y - 4, 0.5, 0.5, 2)
            s.trk("+1V0", "L1", [(91.6, y - 4), (90.8, y - 4)], 0.3)
        else:
            tap(c + ".2", "+1V0", 90, yy)
        tap(c + ".1", "GND", 90, yy + 1.0)
    x5, y5 = (91.6, y + 2.6) if F("cap_shared_sides") else (94.0, y)
    s.pad("C305.2", "+1V0", x5, y5, 0.5, 0.5, 2, layer="L6")    # on the bottom. The fault puts it on the via of C304 on the top
    s.trk("+1V0", "L6", [(x5, y5), (90.8 if F("cap_shared_sides") else 94.8, y5)], 0.3)
    if not F("cap_shared_sides"):
        s.via("+1V0", 94.8, y5, 0.6, 0.3)
    need = {"U101.17": (1.68, 5), "U102.17": (1.68, 5), "U103.17": (1.68, 5), "U104.17": (1.68, 5), "U402.11": (1.65, 4), "U502.17": (1.45, 4), "U503.17": (1.45, 4),
            "D101.7": (1.6, 2), "U501.65": (7.4, 45), "U701.41": (3.6, 9)}
    for i, (p, (w, n)) in enumerate(need.items()):              # exposed pads. U501 and U701 stay in their columns
        x, yy = {"U501.65": (144.0, 100.0), "U701.41": (144.0, 110.0)}.get(p, (185.0, -20.0 - 12 * i))
        s.pad(p, "GND", x, yy, w, w, 2)
        m = math.ceil(math.sqrt(n))
        for j in range(n - (F("thermal_few") and p == "U503.17")):
            s.via("GND", x + (j % m - (m - 1) / 2) * w / (m + 0.5), yy + (j // m - (m - 1) / 2) * w / (m + 0.5), 0.4, 0.2)


def planes(s, fault, top):
    F = lambda *n: fault in n
    s.frame = box(0, -140, 200, top)
    l2 = l5 = s.frame.buffer(-0.5, join_style=2)
    if F("gap_l2_slot"):                                        # a slot in L2 under the ADC lanes
        l2 = l2.difference(box(120, 2, 120.4, 30))
    if F("l6_over_slot"):                                       # a slot in L5 under byte 1
        l5 = l5.difference(box(80, 38, 80.4, 62))
    if F("edge_near"):                                          # an opening in L2 whose edge is 0.5 mm from the centre of DDR_DQ0
        y0 = float(next(r for r in s.rows if r.startswith("pad") and "|DDR_DQ0|" in r).split("|")[6])
        l2 = l2.difference(box(78, y0 - 1.0, 82, y0 - 0.5))
    if F("plane_split"):
        l5 = l5.difference(box(0, -8.2, 200, -7.9))
    if F("island_l2"):                                          # a ring cut into L2 that leaves a lonely piece
        l2 = l2.difference(box(10, 60, 14, 64).difference(box(10.3, 60.3, 13.7, 63.7)))
    if F("island_l4"):
        s.pour("+3V3", "L4", box(165, -40, 168, -37), "LOST")
    s.pour("GND", "L2", l2, "GND_L2")
    s.pour("GND", "L5", l5, "GND_L5")
    s.pour("GND", "L4", box(103, -3, 199, top - 1), "GND_L4")


def finish(s, fault):
    """pours with their antipads, written as Altium would pour them"""
    out = ["kind|layer|net|owner|name|x1|y1|x2|y2|w|h|rot|hole|shape|extra", "info||||format||||||||||2"]
    st = [("L1_TOP", 0.035, 0.0994, 4.1), ("L2_GND", 0.0152, 0.15, 4.36), ("L3_SIG", 0.0152, 0.9208, 4.44), ("L4_PWR", 0.0152, 0.15, 4.36), ("L5_GND", 0.0152, 0.0994, 4.1), ("L6_BOT", 0.035, 0, 0)]
    if fault == "wrong_stack":                                  # JLCPCB's default 3313
        st[1], st[2] = ("L2_GND", 0.0152, 0.55, 4.36), ("L3_SIG", 0.0152, 0.1088, 4.1)
    out += [f"stack|L{i + 1}|||{n}|||||{c}|{d}||||{k}" for i, (n, c, d, k) in enumerate(st)]
    corners = lambda g: "".join(f"{x:.5f},{y:.5f},0,0,0,0,0,0;" for x, y in list((g if g.geom_type == "Polygon" else g.convex_hull).exterior.coords)[:-1])
    pts = lambda c: "".join(f"{x:.5f},{y:.5f};" for x, y in list(c.coords)[:-1])
    out.append("outline||||||||||||||" + corners(s.frame))
    out += [f"net||{n}" + "|" * 12 for n in sorted({r.split("|")[2] for r in s.rows} | {p[0] for p in s.pours})] + s.rows
    discs, k = [(n, Point(x, y).buffer(d / 2 + (0.5 if n == "VREF_DDR" else 0.2), 8)) for n, x, y, d in s.vias], 0
    for net, layer, g, name in s.pours:
        out.append(f"poly|{layer}|{net}||{name}|||||||||1|" + corners(g))
        cu = g.difference(unary_union([d for n, d in discs if n != net and d.intersects(g)]))
        for p in getattr(cu, "geoms", [cu]):
            if p.area >= 0.05:
                k += 1
                out.append(f"pour|{layer}|{net}|{name}|{k}||||||||||")
                out.append(f"contour|{layer}|{net}||{k}|||||||||s|" + pts(p.exterior))
                out += [f"contour|{layer}|{net}||{k}|||||||||h|" + pts(h) for h in p.interiors]
    if fault != "cut_short":
        out.append(f"end||||{len(out)}||||||||||")
    return out, s.exp


if __name__ == "__main__":
    if len(sys.argv) < 2 or (len(sys.argv) > 2 and sys.argv[2] not in FAULTS):
        sys.exit(__doc__ + "\nfaults: " + " ".join(FAULTS))
    rows, exp = build(sys.argv[2] if len(sys.argv) > 2 else None)
    Path(sys.argv[1]).write_text("\n".join(rows) + "\n", encoding="utf-8")
    print(len(rows), "rows,", len(exp), "nets with a known delay")
