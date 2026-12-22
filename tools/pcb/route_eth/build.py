"""Routes the Ethernet block and writes tools/pcb/copper/ethernet.psv. About 20 seconds.

  uv run --no-project --with numpy --with shapely --with numba python tools/pcb/route_eth/build.py [-o FILE] [--critical]

By hand stand the RGMII and MDI lines, the flash, the management lanes, the supplies of the PHY and the tight vias. Bumps and hooks are solved
for the wanted delay with the numbers of checks/delays.py. The maze router (maze.py, auto.py) adds the LED lines, single stubs, the supply vias
and the ground vias. It keeps clear of all other files in tools/pcb/copper, so run it again when lvds.psv, power.psv or usb.psv change.
--critical writes only RGMII, MDI and the PHY supplies. Every part that moves stands in moves(), no move is longer than about 2 mm.
check.sh DIR runs the project checks and nets.py on DIR/ethernet.psv, widths.py measures the supply necks, neighbours.py tests whether the balls
of U301 beside the block can still get out, draw.py makes pictures."""
import argparse, math, sys
from pathlib import Path
from design import Design, meander, length, PS, Z, COPPER, OUT
from auto import Auto

W = {"L1": 0.16, "L3": 0.20, "L6": 0.16}
VIA = (Z["L3"] - Z["L1"]) * 7.0                             # ps of a via used from L1 to L3


def package():
    import csv, geo
    return {r["net"]: (float(r["min_ps"]) + float(r["max_ps"])) / 2 for r in csv.DictReader(open(geo.ROOT / "docs/layout/package_delays.csv", encoding="utf-8-sig")) if r["min_ps"]}


PKG = package()


def moves(d):
    m = d.move
    # receive side of U701, left
    m("R716", 67.0, 31.8, 0); m("R717", 66.2, 32.95, 0)
    m("R718", 67.25, 35.7, 270); m("R719", 68.4, 35.9, 270); m("R720", 69.55, 36.03, 270); m("R721", 68.3, 37.54, 0)
    m("R708", 62.8, 31.05, 0); m("R709", 62.75, 32.1, 0);
    # supplies of U701, left and below
    m("C702", 67.4, 29.35, 90); m("C701", 65.5, 29.0, 0); m("C715", 65.5, 30.5, 0)
    m("C703", 71.0, 27.55, 0); m("C710", 71.0, 26.2, 0); m("R701", 70.9, 24.95, 0); m("C712", 71.0, 23.4, 0); m("R707", 70.9, 22.0, 0)
    m("Y701", 73.55, 24.2, 270); m("R722", 75.75, 23.6, 90); m("C713", 76.2, 21.95, 180)
    m("C708", 73.5, 27.55, 90); m("C704", 74.9, 27.7, 90)
    # series resistors of the transmit lines beside U301
    m("R723", 63.75, 37.1, 0); m("R724", 63.75, 38.15, 0); m("R725", 63.75, 39.2, 0); m("R726", 63.75, 40.25, 0); m("R727", 66.15, 39.8, 0); m("R728", 66.15, 40.85, 0)
    # above U701
    m("C705", 74.5, 36.0, 270); m("C709", 75.75, 36.55, 270); m("C711", 72.75, 38.0, 270)
    m("R702", 74.1, 39.4, 0); m("R706", 76.2, 37.95, 0); m("R710", 76.2, 39.0, 180)
    m("C161", 71.3, 41.4, 180); m("R161", 68.9, 41.75, 180)
    # straps on the left
    m("R703", 63.0, 30.0, 180); m("R704", 63.0, 28.95, 180); m("R705", 63.0, 27.9, 180)


# ---------------------------------------------------------------- RGMII transmit, L1 without a via
TXR = dict(TXC="R723", TX_CTL="R724", TXD0="R725", TXD1="R726", TXD2="R727", TXD3="R728")


def rgmii_tx(d, tune):
    """U301 ball, series resistor beside U301, U701 pin. Four resistors stand in the first column, those of TXD2 and TXD3 in the second.
    Behind the first column TX_CTL, TXD0 and TXD1 dip one inside the other, which brings the short lines near the long ones. Low bumps in the lanes bring TXD0 and TXD2 the rest.
    lane = height past C161, cut = corner above the pin, large outside so that TXD3 passes the ground via at 71.15, 40.85"""
    first = dict(TXC=[(59.5, 38.0), (60.0, 37.5), (62.6, 37.5), (63.0, 37.1)], TX_CTL=[(61.0, 39.0), (62.1, 39.0), (62.95, 38.15)], TXD0=[(62.5, 39.5), (62.8, 39.2)],
                 TXD1=[(61.0, 40.0), (62.6, 40.0), (62.85, 40.25)], TXD2=[(62.4, 40.5), (62.73, 40.83), (64.62, 40.83)], TXD3=[(61.0, 41.0), (62.4, 41.0), (62.58, 41.18), (65.2, 41.18), (65.53, 40.85)])
    second = dict(TXC=[(66.0, 37.1), (67.05, 38.15)], TX_CTL=[(64.7, 38.15), (64.8, 38.05), (64.8, 37.6), (64.9, 37.5), (65.89, 37.5), (66.89, 38.5)],
                  TXD0=[(64.7, 39.2), (65.16, 38.74), (65.16, 37.96), (65.26, 37.86), (65.74, 37.86), (66.73, 38.85)],
                  TXD1=[(65.3, 39.2), (65.52, 38.98), (65.52, 38.25), (65.62, 38.25), (65.92, 38.55), (65.92, 39.1), (66.02, 39.2), (67.0, 39.2), (67.35, 39.55)], TXD2=[(66.75, 39.9)], TXD3=[(67.0, 40.5)])
    lane = dict(TXC=38.15, TX_CTL=38.5, TXD0=38.85, TXD1=39.55, TXD2=39.9, TXD3=40.5)
    cut = dict(TXC=0.35, TX_CTL=0.35, TXD0=0.35, TXD1=0.75, TXD2=1.0, TXD3=1.5)
    for k, r in TXR.items():
        px, py = d.p("U701." + next(p.name for p in d.net_pads["PHY_" + k] if p.ref == "U701"))
        ball = next(p for p in d.net_pads["RGMII_" + k] if p.ref == "U301")
        half = d.line("RGMII_" + k, "L1", W["L1"], (ball.x, ball.y), *first[k], r + ".1")
        pts = [d.p(r + ".2"), *second[k], (px - cut[k], lane[k]), (px, lane[k] - cut[k]), (px, py)]
        if k in tune:
            t = dict(tune[k])
            t["start"] = t.pop("x") - second[k][-1][0]
            pts = meander(pts, len(second[k]), extra=(t.pop("ps") - PKG["RGMII_" + k]) / PS["L1"] - length(half) - length(pts), **t)
        d.line("PHY_" + k, "L1", W["L1"], *pts)


def rgmii_rx(d, tune):
    """U701 pin, L1, resistor, L1, via, L3, via, ball"""
    d.via("GND", 69.55, 37.63, True)
    L = {}
    def l3_tuned(k, l3, l1, more, vias):
        """draws the long L3 piece. ps is the delay the whole chain must get"""
        if k in tune:
            t = dict(tune[k])
            now = sum(map(length, l1)) * PS["L1"] + (length(l3) + more) * PS["L3"] + vias * VIA + PKG["RGMII_" + k]
            l3 = meander(l3, extra=(t.pop("ps") - now) / PS["L3"], **t)
        return d.line("RGMII_" + k, "L3", W["L3"], *l3)
    def net(k, phy, stub, via, l3, bvia):
        a, b = "PHY_" + k, "RGMII_" + k
        p1 = d.line(a, "L1", W["L1"], *phy)
        r = d.line(b, "L1", W["L1"], stub, via)
        d.via(b, *via)
        ball = next(p for p in d.net_pads[b] if p.ref == "U301")
        t = d.line(b, "L1", W["L1"], bvia, (ball.x, ball.y))
        q = l3_tuned(k, l3, [p1, r, t], 0.0, 2)
        d.via(b, *bvia)
        L[b] = [p1, r, q, t]
    net("RXC", ["U701.27", (68.3, 31.4), (67.9, 31.8), "R716.2"], "R716.1", (65.95, 31.8),
        [(56.0, 41.0), (55.5, 40.5), (55.5, 36.5), (56.1, 35.9), (61.85, 35.9), (65.95, 31.8)], (56.0, 41.0))
    net("RX_CTL", ["U701.26", (68.57, 31.8), (67.62, 32.75), (67.1, 32.75), "R717.2"], "R717.1", (65.7, 33.52),
        [(57.0, 41.0), (56.5, 40.5), (56.5, 36.85), (57.1, 36.25), (62.97, 36.25), (65.7, 33.52)], (57.0, 41.0))
    net("RXD0", ["U701.25", (68.62, 32.2), (67.46, 33.36), (67.46, 34.99), "R718.2"], "R718.1", (66.6, 36.3),
        [(57.0, 39.0), (57.5, 38.5), (57.5, 37.2), (58.1, 36.6), (66.3, 36.6), (66.6, 36.3)], (57.0, 39.0))
    net("RXD1", ["U701.24", (68.67, 32.6), (67.95, 33.32), (67.95, 34.95), "R719.2"], "R719.1", (68.3, 36.9),
        [(58.0, 39.0), (58.5, 38.5), (62.3, 38.5), (62.45, 38.65), (67.7, 38.65), (68.3, 38.05), (68.3, 36.9)], (58.0, 39.0))
    net("RXD2", ["U701.23", (68.72, 33.0), (68.41, 33.31), (68.41, 34.6), (69.31, 35.5), "R720.2"], "R720.1", (69.55, 36.98),
        [(59.0, 39.0), (59.5, 39.5), (62.3, 39.5), (62.4, 39.6), (68.7, 39.6), (70.05, 38.25), (70.05, 37.4), (69.63, 36.98), (69.55, 36.98)], (59.0, 39.0))
    # data 3 crosses under data 2 on L3 before its resistor
    a = "PHY_RXD3"
    p = [d.line(a, "L1", W["L1"], "U701.22", (68.85, 33.5))]
    d.via(a, 68.85, 33.5)
    p.append(d.line(a, "L3", W["L3"], (68.85, 33.5), (68.5, 33.85), (68.5, 36.5), (68.95, 36.95)))
    d.via(a, 68.95, 36.95)
    p.append(d.line(a, "L1", W["L1"], (68.95, 36.95), "R721.2"))
    b = "RGMII_RXD3"
    r = d.line(b, "L1", W["L1"], "R721.1", (67.25, 37.54), (67.25, 37.5))
    d.via(b, 67.25, 37.5)
    d.via(b, 58.0, 38.0)
    t = d.line(b, "L1", W["L1"], (58.0, 38.0), "U301.T13")
    q = l3_tuned("RXD3", [(58.0, 38.0), (58.5, 37.5), (62.6, 37.5), (67.25, 37.5)], [p[0], p[2], r, t], length(p[1]), 4)
    L[b] = p + [r, q, t]
    return L


# ---------------------------------------------------------------- MDI
def offset(c, h):
    """line beside a centre line at h mm to the left, mitred"""
    out = []
    for i, p in enumerate(c):
        ds = []
        for a, b in ((c[i - 1], p) if i else (p, c[1]), (p, c[i + 1]) if i < len(c) - 1 else (c[-2], p)):
            l = math.dist(a, b)
            ds.append(((b[0] - a[0]) / l, (b[1] - a[1]) / l))
        nx, ny = -(ds[0][1] + ds[1][1]), ds[0][0] + ds[1][0]
        k = h / (1 + ds[0][0] * ds[1][0] + ds[0][1] * ds[1][1])
        out.append((p[0] + nx * k, p[1] + ny * k))
    return out


def solve(way, want, lo, hi):
    """parameter of a way that grows with it, for a wanted length"""
    if not length(way(lo)) <= want <= length(way(hi)):
        raise ValueError(f"no solution: {length(way(lo)):.2f} to {length(way(hi)):.2f}, wanted {want:.2f}")
    for _ in range(60):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if length(way(m)) < want else (lo, m)
    return way(lo)


def mdi(d):
    """The pairs run coupled between the pads of the first pin row of J701. One half goes on to the second row, the other one hooks back
    into the first row, so that both ends have the same length. Pair 2 does that on L6."""
    w, h, L = 0.125, 0.1625, {}
    J = lambda k: next((q.x, q.y) for q in d.net_pads[k] if q.ref == "J701")
    U = lambda k: next((q.x, q.y) for q in d.net_pads[k] if q.ref == "U701")

    def add(k, lay, pts):
        L.setdefault(k, []).append(d.line(k, lay, w, *pts))

    def legs(n, centre):
        N, P = offset(centre, h), offset(centre, -h)
        p, m = U(f"ETH_MDI{n}_P"), U(f"ETH_MDI{n}_N")
        return [p, (74.9, p[1])] + P, [m, (74.9, m[1])] + N

    def hook(a, pad, up, c=0.2):
        """from the end of a leg round into its pad from the far side, the column x is free"""
        return lambda x: [a, (x, a[1] + up * (x - a[0])), (x, pad[1] - up * c), (x - c, pad[1]), pad]

    for n, centre in ((0, [(75.0, 30.4), (77.845, 27.555), (80.45, 27.555)]), (3, [(75.0, 33.6), (76.575, 35.175), (80.45, 35.175)])):
        p, m = legs(n, centre)
        a, b = f"ETH_MDI{n}_P", f"ETH_MDI{n}_N"
        p += [(81.3, p[-1][1]), (81.3 + h, J(a)[1]), J(a)]
        m += solve(hook(m[-1], J(b), 1), length(p) - length(m), 80.6, 81.4)[1:]
        add(a, "L1", p); add(b, "L1", m)
    # pair 1 passes between pads 5 and 7, P goes down behind pad 5 and N climbs over pad 7
    p, m = legs(1, [(75.0, 31.6), (77.4, 31.6), (78.435, 32.635), (80.75, 32.635)])
    a, b = "ETH_MDI1_P", "ETH_MDI1_N"
    p += [(80.9, p[-1][1]), (81.28, p[-1][1] - 0.38), (81.28, 30.4), (81.585, 30.095), J(a)]
    e, pad = m[-1], J(b)
    m += solve(lambda y: [e, (81.2, e[1] + 81.2 - e[0]), (81.2, y - 0.2), (81.0, y), (80.4, y), (pad[0], y - 0.39), pad], length(p) - length(m), 34.4, 34.9)[1:]
    add(a, "L1", p); add(b, "L1", m)
    # pair 2 changes to L6
    a, b = "ETH_MDI2_P", "ETH_MDI2_N"
    p, m = legs(2, [(75.0, 32.4), (76.0, 32.4), (76.25, 32.65), (76.35, 32.65)])
    add(a, "L1", p + [(76.55, 32.3), (76.8, 32.3)]); add(b, "L1", m + [(76.55, 33.0), (76.8, 33.0)])
    d.via(a, 76.8, 32.3); d.via(b, 76.8, 33.0)
    m = [(76.8, 33.0), (77.1, 33.0), (77.3, 32.7975), (81.3, 32.7975), (81.4625, 32.635), J(b)]
    p = [(76.8, 32.3), (77.1, 32.3), (77.3, 32.4725), (80.45, 32.4725)]
    p += solve(hook(p[-1], J(a), -1), length(m) - length(p) + length(L[b][0]) - length(L[a][0]), 80.6, 81.5)[1:]
    add(a, "L6", p); add(b, "L6", m)
    return L


# ---------------------------------------------------------------- supplies of the PHY
def phy_power(d):
    G, P33, P10 = "GND", "+3V3", "+1V0_PHY"
    # REG_OUT, 1.55 mm wide, no via
    d.poly("L1", "PHY_REG_OUT", "PHY_REG_OUT", 1, [(66.0, 25.55), (69.5, 25.55), (69.5, 29.4), (69.9, 29.8), (69.9, 30.1), (69.975, 30.1), (69.975, 30.3), (68.95, 30.3), (67.95, 29.3), (67.95, 26.45), (66.0, 26.45)])
    # DVDD33 and DVDD_RG, neck of 0.6 mm at pins 28 and 29, no via between the capacitors and the pins
    d.line(P33, "L1", 0.6, (69.675, 30.8), (68.7, 30.8))
    d.poly("L1", P33, "PHY_3V3", 2, [(65.85, 28.6), (66.7, 28.6), (66.7, 29.45), (67.82, 29.45), (68.87, 30.5), (69.2, 30.5), (69.2, 31.1), (65.85, 31.1)])
    for x, y in ((66.2, 29.75), (66.85, 29.92), (66.98, 30.62)):
        d.via(P33, x, y, True)
    # +1V0_PHY from L701 to L6 and up to the pins
    d.poly("L1", P10, "PHY_1V0_L1", 1, [(65.6, 21.4), (69.95, 21.4), (69.95, 22.95), (69.25, 23.2), (69.25, 24.1), (65.75, 24.1), (65.6, 23.0)])
    for x, y in ((68.4, 22.6), (69.05, 22.6), (69.7, 22.5), (68.4, 21.85), (69.05, 21.85)):
        d.via(P10, x, y, True)
    d.poly("L6", P10, "PHY_1V0_L6", 1, [(67.9, 21.4), (70.1, 21.4), (70.1, 22.8), (69.5, 23.4), (69.5, 28.6), (70.0, 29.1), (76.2, 29.1), (76.2, 34.3), (76.8, 34.9), (76.8, 36.5), (75.0, 38.1), (72.9, 38.1), (72.9, 35.3), (69.2, 35.3), (69.2, 30.0), (67.9, 28.7)])
    w = 0.2
    d.line(P10, "L1", w, "U701.21", (69.575, 34.25)); d.via(P10, 69.6, 34.27, True)
    d.line(P10, "L1", w, "U701.3", (75.3, 31.0), (75.55, 30.9)); d.via(P10, 75.55, 30.9, True)
    d.line(P10, "L1", w, "U701.8", (75.3, 33.0), (75.6, 33.1)); d.via(P10, 75.6, 33.1, True)
    d.line(P10, "L1", w, "U701.38", (73.0, 28.4), (73.3, 28.1), "C708.2")
    d.line(P33, "L1", w, (73.85, 29.45), (73.85, 29.15), (74.6, 28.4), "C704.2")
    d.line(P33, "L1", w, (73.85, 34.55), (73.85, 34.9), (74.45, 35.5), "C705.2")
    # exposed pad, vias on the webs of the paste windows
    for x in (71.4, 72.6):
        for y in (30.6, 31.4, 32.6, 33.4):
            d.via(G, x, y, True)
    # under J701 nothing behind the pin rows, layout_plan.md section 5
    for l in ("L1", "L2", "L3", "L6"):
        d.cutout(l, f"J701_{l}", [(83.7, 23.0), (99.4, 23.0), (99.4, 41.0), (83.7, 41.0)])


# ---------------------------------------------------------------- crystal, RSET, LED and interrupt pins below U701
def phy_bottom(d):
    G, w = "GND", 0.15
    d.line("PHY_XTAL_IN", "L1", w, "U701.36", (72.2, 28.15), (72.5, 27.85), (72.5, 25.6))
    d.line("PHY_XTAL_IN", "L1", w, (72.3, 24.925), (71.875, 24.5), (71.875, 23.85), "C712.2")
    d.line("PHY_XTAL_OUT", "L1", w, "U701.37", (72.6, 28.15), (72.9, 27.85), (72.9, 26.9), (73.2, 26.6), (75.35, 26.6), (75.95, 26.0), (75.95, 24.3), "R722.2")
    d.line("XTAL_OUT_Y701", "L1", w, "Y701.3", "R722.1", "C713.2")
    d.line("PHY_RSET", "L1", w, "U701.39", (73.4, 28.77), (73.45, 28.72)); d.via("PHY_RSET", 73.45, 28.72)
    d.line("PHY_RSET", "L3", w, (73.45, 28.72), (72.5, 27.77), (72.5, 26.9), (71.6, 26.0), (71.6, 25.5)); d.via("PHY_RSET", 71.6, 25.5)
    d.line("PHY_RSET", "L1", w, (71.6, 25.5), "R701.2")
    for n, pin, x, y in (("PHY_LED0", 32, 70.65, 28.85), ("PHY_LED2", 34, 71.5, 28.85)):
        q = d.p(f"U701.{pin}")
        d.line(n, "L1", w, q, (q[0], y + abs(x - q[0])), (x, y)); d.via(n, x, y)
    d.line("PHY_LED1", "L1", w, "U701.33", (71.0, 29.15), (71.075, 29.075), (71.075, 28.2)); d.via("PHY_LED1", 71.05, 28.18)
    d.line("PHY_INT_N", "L1", w, "U701.31", (70.2, 28.35), (70.1, 28.25)); d.via("PHY_INT_N", 70.1, 28.25)
    # vias of the capacitors that are packed too tightly for the automatic ones
    for net, pin, x, y in ((G, "C703.1", 70.0, 27.5), (G, "C710.1", 70.0, 26.2), (G, "R701.1", 69.85, 24.95), (G, "C712.1", 70.0, 23.4), (G, "Y701.2", 72.7, 22.1), (G, "Y701.4", 75.25, 25.3),
                           (G, "C713.1", 77.2, 21.95), (G, "C708.1", 74.1, 27.2), (G, "C704.1", 75.5, 27.25), ("+3V3", "C704.2", 75.5, 28.15), ("+1V0_PHY", "C708.2", 74.1, 27.95),
                           ("+3V3", "C703.2", 71.92, 27.6), ("+1V0_PHY", "C710.2", 71.42, 26.83), ("+3V3", "R707.2", 71.95, 21.8), (G, "C702.1", 67.4, 28.3), (G, "C701.1", 64.8, 28.25),
                           (G, "C715.1", 64.8, 29.75), (G, "C707.1", 67.5, 20.3), (G, "C706.1", 66.0, 19.45), (G, "C705.1", 75.05, 36.95), (G, "C709.1", 76.35, 37.0), ("+1V0_PHY", "C709.2", 76.4, 36.13),
                           ("+1V0_PHY", "C711.2", 73.35, 37.55), (G, "C711.1", 73.35, 38.45), ("+3V3", "C705.2", 75.1, 35.55)):
        d.line(net, "L1", 0.3, pin, (x, y)); d.via(net, x, y, True)
    # C708 and C710 stand outside the +1V0_PHY pour on L6
    d.line("+1V0_PHY", "L6", 0.5, (74.1, 27.95), (74.1, 29.6)); d.line("+1V0_PHY", "L6", 0.3, (71.42, 26.83), (71.4, 26.85), (69.2, 26.85))


# ---------------------------------------------------------------- slow nets and straps by the maze router
CRYSTAL = [("ALL", 71.75, 21.9, 75.2, 26.5)]                 # nothing under Y701
JACK = [("L1", 83.4, 22.9, 99.6, 41.1), ("L3", 83.4, 22.9, 99.6, 41.1), ("L6", 83.4, 22.9, 92.4, 41.1), ("VIA", 77.9, 22.9, 99.6, 41.1), ("L6", 75.9, 26.9, 83.4, 41.1), ("VIA", 75.9, 26.9, 83.4, 37.2)]
FEED = [("L6", 61.3, 20.0, 67.7, 41.0), ("L6", 65.5, 41.0, 67.7, 43.6)]      # way of the +1V8 feed of the power block to its vias at 66.3,43 and 66.9,43
SUPPLY = [("L1", 67.6, 25.2, 69.85, 30.4), ("L1", 65.5, 28.3, 69.3, 31.15), ("L1", 65.3, 21.1, 70.2, 24.4),       # pours that must stay whole
          ("L6", 67.6, 21.1, 70.4, 29.0), ("L6", 68.9, 28.95, 76.5, 35.6), ("L6", 72.6, 35.0, 77.1, 38.4), ("VIA", 67.4, 23.0, 70.0, 30.5)]
BASE = CRYSTAL + JACK + FEED + SUPPLY


def straps(d, r):
    w = dict(L1=0.16, L3=0.20, L6=0.16)
    d.line("PHY_RXC", "L1", 0.16, "R716.2", (67.5, 31.3), (64.0, 31.3), (63.75, 31.05), "R708.2")
    d.line("PHY_RX_CTL", "L1", 0.16, "R717.2", (66.45, 32.4), (63.65, 32.4), (63.35, 32.1), "R709.2")
    # data 0 and 1 go down to their straps on L3
    n = "PHY_RXD0"
    d.via(n, 67.46, 33.7); d.line(n, "L3", 0.2, (67.46, 33.7), (67.6, 33.56), (67.6, 29.45), (67.25, 29.1), (64.2, 29.1), (64.1, 29.0)); d.via(n, 64.1, 29.0); d.line(n, "L1", 0.16, (64.1, 29.0), "R704.1")
    n = "PHY_RXD1"
    d.via(n, 67.95, 34.7); d.line(n, "L3", 0.2, (67.95, 34.7), (66.6, 34.7), (66.25, 34.35), (66.25, 33.2), (66.45, 33.0), (66.45, 31.7), (65.1, 30.35), (64.15, 30.35), (64.1, 30.3)); d.via(n, 64.1, 30.3); d.line(n, "L1", 0.16, (64.1, 30.3), "R703.1")
    d.via("GND", 66.85, 34.15, True)
    # data 2 and 3 reach theirs on L3 below the top pins of U701, right of the management vias
    n = "PHY_RXD3"
    d.line(n, "L3", 0.2, (68.5, 35.5), (71.6, 35.5), (72.15, 34.95), (73.9, 34.95), (74.15, 35.2), (74.15, 38.63), (73.95, 38.83)); d.via(n, 73.95, 38.83); d.line(n, "L1", 0.16, (73.95, 38.83), "R702.1")
    n = "PHY_RXD2"
    d.via(n, 69.0, 34.9); d.line(n, "L1", 0.16, (69.0, 34.9), (68.86, 35.05))
    d.line(n, "L3", 0.2, (69.0, 34.9), (69.08, 34.82), (70.2, 34.82), (70.52, 34.5), (74.2, 34.5), (74.5, 34.8), (74.5, 37.55), (75.1, 38.15)); d.via(n, 75.1, 38.15)       # 1.20 mm from the ground via of C705
    d.line(n, "L1", 0.16, (75.1, 38.15), (75.1, 38.45), (75.45, 38.8), "R710.2")


def management_vias(d):
    """MDIO, MDC and reset, three lanes on L3 above the receive lines. They stay below the gap between +3V3 and +1V8 on L4 and step down
    at x = 66 to pass two flash vias"""
    w = 0.15
    def lane(n, via, up, y, y2, xs, left, ball):
        """from the via above U701 to its lane, along it and to the via at the ball"""
        q = [via] + up
        c = q[-1][0] + q[-1][1]
        d.line(n, "L3", w, *q, (c - y2, y2), (xs + y - y2, y2), (xs, y), *left)
        d.via(n, *left[-1]); d.line(n, "L1", w, left[-1], *ball)
    n = "PHY_MDIO"; d.line(n, "L1", w, "U701.14", (72.57, 34.9), (72.57, 35.99), (72.68, 36.1)); d.via(n, 72.68, 36.1)
    lane(n, (72.68, 36.1), [], 40.65, 39.95, 66.15, [(63.0, 40.65), (62.15, 41.5)], ["U301.N16"])
    n = "PHY_MDC"; d.line(n, "L1", w, "U701.13", (73.0, 35.38), (73.02, 35.4)); d.via(n, 73.02, 35.4)
    lane(n, (73.02, 35.4), [(73.15, 35.53), (73.15, 36.3)], 41.0, 40.25, 66.3, [(63.2, 41.0), (62.58, 41.62), (62.58, 42.32), (62.4, 42.5)], ["U301.M16"])
    n = "PHY_RST_N"; d.line(n, "L1", w, "U701.12", (73.4, 35.05), (73.5, 35.15), (73.5, 35.65), (73.6, 35.75)); d.via(n, 73.6, 35.75)
    lane(n, (73.6, 35.75), [(73.6, 36.4)], 41.35, 40.55, 66.45, [(63.35, 41.35), (63.0, 41.7), (63.0, 42.2)], [(62.7, 42.2), (62.5, 42.0), (60.2, 42.0), (60.0, 42.2), (60.0, 43.0), "U301.L14"])


def management(d, r):
    w = 0.15
    r.route("PHY_LED0", "R705.1", "U701.32", w, "L1 L3", closed=BASE)
    n = "PHY_INT_N"                                        # to its pull up and round the receive lines to the ball
    d.line(n, "L3", w, (70.1, 28.25), (70.55, 27.8), (70.55, 22.65)); d.via(n, 70.55, 22.65); d.line(n, "L1", w, (70.55, 22.65), "R707.1")
    d.line(n, "L3", w, (70.55, 26.85), (65.25, 26.85), (60.9, 31.2)); d.via(n, 60.9, 31.2)
    d.line(n, "L6", w, (60.9, 31.2), (60.5, 31.6), (60.5, 36.3), (59.5, 37.3), (59.5, 41.5), (59.0, 42.0)); d.via(n, 59.0, 42.0); d.line(n, "L1", w, (59.0, 42.0), "U301.M14")
    r.route("PHY_MDIO", "R706.1", "U701.14", w, "L1 L3 L6", closed=BASE)
    n = "PHY_RST_N"
    d.line(n, "L3", w, (72.85, 37.15), (72.85, 39.0), (73.15, 39.3), (74.9, 39.3), (75.45, 39.85), (75.45, 40.0)); d.via(n, 75.45, 40.0); d.line(n, "L1", w, (75.45, 40.0), "R713.2")
    d.line("+3V3", "L1", 0.3, "R702.2", (74.72, 40.05)); d.via("+3V3", 74.72, 40.05, True)


def jack(d, r):
    w = 0.15
    d.line("ETH_CT", "L1", 0.3, "J701.1", "C714.2")
    r.route("LED_GRN_K", "R714.2", "J701.12", w, "L1 L6", closed=BASE)
    r.route("PHY_LED2", "R712.2", "J701.11", w, "L1 L6", closed=BASE)
    r.route("LED_YEL_K", "R715.2", "J701.13", w, "L1 L6", closed=BASE)
    r.route("PHY_LED1", "R711.2", "J701.14", w, "L1 L6", closed=BASE)
    r.route("PHY_LED2", "U701.34", "J701.11", w, "L1 L6", closed=BASE, cost=(1.5, 1.2, 1.0))
    d.line("PHY_LED1", "L3", w, (71.05, 28.18), (70.9, 28.03), (70.9, 26.2), (71.0, 26.1), (71.0, 21.4), (71.05, 21.35)); d.via("PHY_LED1", 71.05, 21.35)      # past the supply of C710
    r.route("PHY_LED1", (71.05, 21.35, "L6"), "J701.14", w, "L1 L6", closed=BASE, cost=(1.5, 1.6, 1.0), margin=9)


# ---------------------------------------------------------------- flash U203
def flash(d, r):
    """DQ0, CCLK, DQ3 and DQ1 pass on L6 between the vias of the ADC serial lines and the end of the +1V8 feed. DQ2 leaves the balls on L1. It and the select line cross
    the feed on L1 in the 0.7 mm between TXD3 and FB102. At U203 the vias stand under the body, inside the pad rows"""
    w = 0.16
    def net(n, ball, first, runs, pin):
        p = next(q for q in d.net_pads[n] if q.ref == "U301")
        d.line(n, "L1", w, (p.x, p.y), *first)
        at = first[-1]
        d.via(n, *at)
        for lay, *pts in runs:
            if lay == "V":
                d.via(n, *at)
                continue
            d.line(n, "L6" if lay == "n" else lay, 0.10 if lay == "n" else w, at, *pts[0])
            at = pts[0][-1]
        d.via(n, *at)
        d.line(n, "L1", w, at, pin)
    net("QSPI_DQ0", "J13", [(59.0, 45.0)], [("L6", [(58.5, 45.5), (58.5, 46.3), (58.7, 46.5), (61.95, 46.5)]), ("n", [(62.34, 46.11), (62.34, 45.95), (62.6, 45.69), (62.6, 44.5), (62.8, 44.3)]), ("L6", [(63.16, 43.94), (64.54, 43.94), (65.28, 44.68),
        (65.28, 45.6), (65.88, 46.2), (70.4, 46.2), (70.9, 46.7), (70.9, 50.6), (71.2, 50.9), (71.35, 50.9), (71.65, 50.6), (71.65, 49.905)])], "U203.5")
    net("CCLK", "E8", [(54.0, 50.0)], [("L6", [(54.5, 50.5), (57.3, 50.5), (57.5, 50.3), (57.5, 44.7), (57.7, 44.5), (59.3, 44.5), (59.5, 44.7), (59.5, 45.3), (59.7, 45.5), (61.8, 45.5)]), ("n", [(62.2, 45.5), (62.38, 45.32), (62.38, 44.0), (62.71, 43.67)]),
        ("L6", [(64.65, 43.67), (65.24, 44.26), (69.2, 44.26), (71.3, 46.36), (71.3, 48.285), (71.65, 48.635)])], "U203.6")
    net("QSPI_DQ3", "K16", [(62.0, 44.5), (62.0, 44.55)], [("n", [(62.0, 43.85), (62.45, 43.4), (62.65, 43.4)]), ("L6", [(64.76, 43.4), (65.35, 43.99), (74.5, 43.99), (75.0, 44.49), (75.0, 47.8), (74.5, 48.3), (73.2, 48.3), (72.265, 47.365), (71.85, 47.365)])], "U203.7")
    net("QSPI_DQ1", "J14", [(60.0, 45.0)], [("L6", [(60.5, 44.5), (60.5, 43.7)]), ("n", [(60.75, 43.45), (62.1, 43.45), (62.42, 43.13), (62.65, 43.13)]), ("L6", [(64.87, 43.13), (65.46, 43.72), (74.9, 43.72), (75.4, 44.22), (75.4, 48.3), (75.65, 48.55), (75.9, 48.3), (75.9, 47.365)])], "U203.2")
    d.line("QSPI_DQ2", "L1", w, "U301.K15", (61.0, 44.0), (63.1, 44.0), (63.55, 43.55), (63.55, 41.75), (63.78, 41.52), (67.14, 41.52), (67.59, 41.07)); d.via("QSPI_DQ2", 67.59, 41.07)
    d.line("QSPI_DQ2", "L6", w, (67.59, 41.07), (67.59, 41.19), (68.0, 41.6), (69.15, 41.6), (70.52, 42.97), (76.0, 42.97), (76.5, 43.47), (76.5, 48.635)); d.via("QSPI_DQ2", 76.5, 48.635); d.line("QSPI_DQ2", "L1", w, (76.5, 48.635), "U203.3")
    net("QSPI_CS_N", "L12", [(58.0, 43.0)], [("L6", [(58.5, 42.5), (61.3, 42.5), (61.5, 42.3), (61.5, 40.8), (61.7, 40.6), (63.7, 40.6), (64.15, 41.05), (64.15, 42.3)]), ("V",),
        ("L1", [(64.15, 42.2), (64.51, 41.84), (67.41, 41.84), (68.15, 41.1), (68.2, 41.1)]), ("V",), ("L6", [(68.2, 40.85), (68.5, 40.55), (69.4, 40.55), (71.5, 42.65), (76.2, 42.65), (77.6, 44.05), (77.6, 45.3)])], "U203.1")
    d.via("GND", 68.85, 41.1, True); d.via("GND", 75.95, 46.4, True)
    d.line("QSPI_CS_N", "L1", w, "R215.1", "U203.1")
    d.line("QSPI_DQ2", "L1", w, "U203.3", "R216.1")
    r.route("QSPI_DQ3", "R217.1", "U203.7", w, "L1", closed=BASE)


# ---------------------------------------------------------------- XADC filter, FB102 and FB103
def xadc(d, r):
    V, A, w = "+1V8_VCCADC", "GNDADC", 0.3
    # more +1V8 on L6 at the end of the feed, where the flash lines take its left corner
    d.line("+1V8", "L6", 1.0, (65.55, 41.05), (66.9, 42.4), (66.9, 43.0))
    d.line(V, "L1", 0.3, "FB102.2", (65.42, 42.5)); d.line(V, "L1", 0.15, (65.42, 42.5), (65.265, 42.655), (65.265, 46.75), (65.45, 46.935)); d.line(V, "L1", 0.3, (65.5, 46.97), "C218.2")
    d.line(V, "L1", 0.3, "C218.2", (65.9, 47.5)); d.via(V, 65.9, 47.5, True)
    d.line(V, "L1", 0.3, "R161.2", (68.4, 42.35)); d.via(V, 68.4, 42.35, True)
    d.line(V, "L3", 0.3, (68.4, 42.35), (68.4, 44.0), (65.9, 46.5), (65.9, 47.5))
    d.line(V, "L3", 0.2, (65.9, 47.5), (53.5, 47.5), (53.0, 47.0)); d.via(V, 53.0, 47.0)
    d.line(V, "L1", 0.2, "U301.G8", (53.0, 47.0)); d.line(V, "L6", 0.2, (53.0, 47.0), (52.925, 47.075), "C219.2")
    d.line("VCCADC_DAMP", "L1", 0.4, "R161.1", (70.1, 41.75))
    d.line(A, "L1", 0.4, "C161.1", (72.4, 41.0), (73.2, 41.0))
    d.line(A, "L1", 0.4, (72.3, 41.8), (73.0, 42.1)); d.via(A, 73.0, 42.15, True)
    d.line(A, "L1", 0.3, "C218.1", (67.55, 46.95)); d.via(A, 67.55, 46.95, True)
    d.line(A, "L3", 0.3, (73.0, 42.15), (70.6, 44.55), (70.6, 46.6), (70.3, 46.9), (66.715, 46.9), (66.515, 47.1), (66.515, 47.985), (66.2, 48.3))
    d.line(A, "L3", 0.2, (66.2, 48.3), (66.0, 48.5), (66.0, 49.3), (65.8, 49.5), (52.0, 49.5), (51.5, 49.0), (51.5, 47.5), (52.0, 47.0)); d.via(A, 52.0, 47.0)
    d.line(A, "L1", 0.2, "U301.G7", (52.0, 47.0)); d.line(A, "L1", 0.2, "U301.H7", (52.0, 47.0)); d.line(A, "L6", 0.2, (52.0, 47.0), (52.075, 47.075), "C219.1")
    d.via(A, 53.0, 46.0); d.line(A, "L1", 0.2, "U301.J8", (53.0, 46.0)); d.line(A, "L6", 0.2, (53.0, 46.0), (52.0, 47.0))


def u107(d, r):
    d.poly("L1", "+2V5", "U107_2V5", 2, [(70.5, 55.5), (71.95, 55.5), (71.95, 57.85), (68.2, 57.85), (68.2, 56.3), (70.5, 56.3)])
    for x in (71.2, 71.85):
        d.via("+2V5", x, 56.67, True)
    d.poly("L1", "+3V3", "U107_3V3", 2, [(73.1, 55.5), (75.4, 55.5), (75.4, 57.85), (73.1, 57.85)])
    for y in (56.1, 56.8, 57.5):
        d.via("+3V3", 75.0, y, True)
    r.route("+2V5", "TP110.1", "U107.5", 0.4, "L1")
    r.route("+2V5", "D102.2", "TP110.1", 0.4, "L1")


def supplies(d, r):
    """a via of its own for every ground and supply pad of the block that has none yet"""
    for pin in ("U107.2", "C155.1", "C158.1", "D102.1", "U203.4", "U203.8", "C217.1", "C217.2", "R215.2", "R217.2", "FB103.1", "R703.2", "R704.2", "R705.2", "R706.2",
                "R708.1", "R709.1", "R710.1", "R711.1", "R712.1", "R713.1", "R714.1", "R715.1", "C714.1"):
        r.supply(pin)


    d.via("+3V3", 77.5, 51.3, True)                         # R216 stands beyond the edge of the +3V3 shape
    r.route("+3V3", "R216.2", (77.5, 51.3, "L1"), 0.3, "L1")


def stitching(d, r):
    """ground vias beside the vias of the signals. Inside the ball field of U301 the ground balls bring them with fanout.psv"""
    mine = {n for n in {t[0] for t in d.tr} if n not in ("GND", "GNDADC") and n[0] != "+"}
    r.ground_vias(mine, skip=lambda x, y: 46.2 < x < 61.8 and 38.2 < y < 53.8, closed=[("VIA", 67.2, 25.0, 70.3, 30.7), ("VIA", 65.4, 28.2, 69.6, 31.5)], keep=[(61.0, 43.0), (62.0, 43.0), (62.0, 38.0), (61.0, 38.0)])      # via places of L15, L16 and T16


# targets in ps and place of the bumps. TXC, TX_CTL, TXD1, TXD3 and RXC have none, the others are brought to them
TX_TUNE = dict(TXD0=dict(ps=186.5, x=67.55, n=4, w=0.4, gap=0.4), TXD2=dict(ps=186.5, x=67.3, n=4, w=0.45, gap=0.45))
RX_TUNE = dict(RX_CTL=dict(ps=256, i=4, start=1.2, n=1, w=0.5, side=-1), RXD0=dict(ps=256, i=3, start=5.8, n=3, w=0.45, gap=0.45, side=-1), RXD1=dict(ps=256, i=3, start=0.45, n=5, w=0.45, gap=0.45),
               RXD2=dict(ps=256, i=3, start=0.15, n=5, w=0.38, gap=0.38), RXD3=dict(ps=256, i=2, start=0.3, n=5, w=0.4, gap=0.45))


def delay(d, nets, vias):
    """ps of a chain of nets as delays.py counts it: every track once, every via L1 to L3, package of the ball"""
    pkg = PKG
    t = sum(math.dist((x1, y1), (x2, y2)) * PS[l] for n, l, x1, y1, x2, y2, w in d.tr if n in nets)
    return t + vias * VIA + next((pkg[n] for n in nets if n in pkg), 0)

def report(d, md):
    for k in ("TXC", "TX_CTL", "TXD0", "TXD1", "TXD2", "TXD3"):
        print(k, round(delay(d, ["RGMII_" + k, "PHY_" + k], 0), 1))
    for k in ("RXC", "RX_CTL", "RXD0", "RXD1", "RXD2", "RXD3"):
        print(k, round(delay(d, ["RGMII_" + k, "PHY_" + k], 4 if k == "RXD3" else 2), 1))
    for k in range(4):
        print("MDI", k, [round(length([q for l in md[f"ETH_MDI{k}_{x}"][:1] for q in l]) + (length(md[f"ETH_MDI{k}_{x}"][1]) if k == 2 else 0), 3) for x in "PN"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("-o", default=str(OUT)); ap.add_argument("--critical", action="store_true")
    a = ap.parse_args()
    # fanout.psv and slow.psv were made around this file, so they are no obstacles here
    d = Design([p for p in sorted(COPPER.glob("*.psv")) if p.stem not in ("ethernet", "planes", "fanout", "slow")])
    moves(d)
    d.place()
    rgmii_tx(d, TX_TUNE)
    rx = rgmii_rx(d, RX_TUNE)
    md = mdi(d)
    phy_power(d)
    phy_bottom(d)
    report(d, md)
    r = Auto(d)
    if not a.critical:
        management_vias(d)
        flash(d, r)
        straps(d, r)
        management(d, r)
        jack(d, r)
        xadc(d, r)
        u107(d, r)
        supplies(d, r)
        stitching(d, r)
    d.write(a.o)
    for x in r.fail:
        print("OPEN", x)
    print(len(d.tr), "tracks", len(d.vi), "vias")
