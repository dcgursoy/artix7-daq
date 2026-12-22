"""Writes tools/pcb/copper/power.psv, the copper of the power block (USB C input, eFuse, four bucks, U109, +1V0 and +1V8 on L6).

    uv run --no-project --with numpy --with shapely python tools/pcb/route_power/gen_power.py

The four bucks are one pattern in the frame of the converter (origin in the middle of U10n, which stands at 180 degrees), after
SLVSAG7F Figure 11-1. The eFuse follows SLVSFC9C Section 8.4 and Figure 8-22.

After a part move: a whole buck follows its U10n in floorplan_placed.csv, and the script stops when a part of a buck does not sit where
the pattern expects it. The links between the bucks, the L6 areas and the vias round U100, U109 and J101 are plain coordinates here and
have to be looked at again. Then run merge.py, clear.py, measure_power.py and draw_power.py."""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "checks"))
import boardlib as B  # noqa: E402

OUT = HERE.parent / "copper" / "power.psv"
rows = []


def n(v):
    return f"{v:.4f}".rstrip("0").rstrip(".")


def track(net, layer, w, *pts):
    for a, b in zip(pts, pts[1:]):
        if math.dist(a, b) > 1e-6:
            rows.append(f"track|{layer}|{net}||power|{n(a[0])}|{n(a[1])}|{n(b[0])}|{n(b[1])}|{n(w)}|||||")


def via(net, *pts, small=False):
    d, h = (0.45, 0.2) if small else (0.6, 0.3)
    for x, y in pts:
        rows.append(f"via|L1-L6|{net}||power|{n(x)}|{n(y)}|||{d}|||{h}||")


def poly(net, layer, name, prio, *pts):
    rows.append(f"poly|{layer}|{net}||{name}|||||{prio}||||0|" + ";".join(f"{n(x)},{n(y)}" for x, y in pts) + ";")


def cutout(layer, name, x0, y0, x1, y1):
    rows.append(f"cutout|{layer}||{name}|||||||||||" + ";".join(f"{n(x)},{n(y)}" for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))) + ";")


def rect(x0, y0, x1, y1):
    return (x0, y0), (x1, y0), (x1, y1), (x0, y1)


def note(s):
    rows.append("# " + s)


# ---------------------------------------------------------------- parts
bd = B.Board(B.DUMP)
MOVES = {}                        # ref -> (x, y), rotation stays


def move(ref, dx, dy):
    """from the place the floorplan gives (floorplan_placed.csv), so that a second run on a board that already has the move does not add it again"""
    x, y, rot = PLACED[ref]
    MOVES[ref] = (x + dx, y + dy)
    rows.append(f"move|top||{ref}||{n(x + dx)}|{n(y + dy)}|||||{n(rot)}|||")


PLACED = {}
for line in (B.TABLES / "floorplan_placed.csv").read_text(encoding="utf-8").splitlines():
    f = line.split(",")
    if len(f) >= 4:
        try:
            PLACED[f[0]] = (float(f[1]), float(f[2]), float(f[3]))
        except ValueError:
            pass


def pin(name):
    """middle of a pad after the moves"""
    ref = name.split(".")[0]
    p = bd.pin[name][0]
    if ref in MOVES:
        c = bd.comps[ref]
        return p.x - c[0] + MOVES[ref][0], p.y - c[1] + MOVES[ref][1]
    return p.x, p.y


# ---------------------------------------------------------------- the buck pattern
VIAS_OUT = [(2.55 + 0.6 * k, -3.35) for k in range(6)] + [(2.6, -2.70), (2.6, -2.05)]
VIAS_IN = [(x, y) for x in (-4.15, -4.85) for y in (0.05, 0.75, 1.45)]
VIAS_GND = [(-0.45, 0.45), (0.45, 0.45), (-0.45, -0.45), (0.45, -0.45),      # thermal pad, 4 of 0.3 mm carry more than TI's 5 of 0.2 mm
            (0.5, -2.05), (1.15, -2.05),                                      # PGND pins
            (-1.98, -2.35), (-2.15, -3.0), (-2.8, -2.95),                     # C1n1
            (-0.65, -3.1), (0.0, -4.2),                                       # C1n4
            (-3.275, 1.275), (-3.275, 2.5), (-0.1, 3.2)]                      # C1n2, C1n3, R1n2
EXPECT = {"C1{k}1": (-2.95, -1.4), "C1{k}2": (-2.85, 0.65), "C1{k}3": (-2.85, 1.9), "C1{k}4": (0.9, -3.25), "L10{k}": (4.75, -1.3),
          "R1{k}1": (2.25, 2.55), "R1{k}2": (0.25, 2.55), "R1{k}3": (2.25, 3.7)}


def buck(k, rail, en, pg, vias_out=VIAS_OUT, vias_in=VIAS_IN, gnd=VIAS_GND, vin=None, vout_more=(), pg_via=True, gnd_box=(-5.3, -4.75, 2.9, 4.2)):
    note(f"U10{k} {rail}")
    cx, cy, _ = PLACED[f"U10{k}"]
    g = lambda *pts: [(cx + x, cy + y) for x, y in pts]
    for ref, (dx, dy) in EXPECT.items():
        x, y, _ = PLACED[ref.format(k=k)]
        if math.dist((x, y), (cx + dx, cy + dy)) > 0.011:
            sys.exit(f"{ref.format(k=k)} is not where the buck pattern expects it")
    move(f"C1{k}1", 0.025, 0)     # 0.60 mm between the pad and PVIN instead of 0.625
    s = rail.strip("+")
    sw, fb, ss = f"SW_{s}", f"FB_{s}", f"SS_{s}"
    # input: PVIN and AVIN, C1n1 and C1n2 in one area
    core = [(-1.1, -0.92), (-1.1, 0.40), (-2.1, 0.40), (-2.15, 0.95), (-2.72, 0.95), (-2.72, 0.17)]
    poly("+5V0", "L1", f"PWR_VIN_{s}", 2, *g(*core, *(vin or [(-3.8, 0.17), (-3.8, 1.8), (-5.2, 1.8), (-5.2, -0.92)])))
    via("+5V0", *g(*vias_in))
    # switch node, only from the pins to the first third of the inductor pad
    poly(sw, "L1", f"PWR_{sw}", 2, *g((1.1, -0.9), (1.1, 0.41), (4.2, 0.41), (4.2, -0.65), (2.9, -0.65), (2.5, -0.9)))
    cutout("L1", f"PWR_CUT_L10{k}", *g((3.0, -1.62))[0], *g((6.5, -0.7))[0])       # no copper of any net under the inductor body
    # output
    poly(rail, "L1", f"PWR_OUT_{s}", 3, *g((1.42, -3.9), (1.42, -2.55), (2.2, -2.3), (2.2, -1.7), (6.6, -1.7), *(vout_more or [(6.6, -3.75)]), (2.25, -3.75), (2.2, -3.9)))
    via(rail, *g(*vias_out))
    # enable leaves between the pads of C1n1, VOS goes to L6 and to the far side of the output capacitor, both as TI draws them
    track(en, "L1", 0.15, *g((-0.75, -1.4), (-0.75, -1.2), (-2.3, -1.2), (-2.55, -1.45)))
    via(en, *g((-2.55, -1.45)), small=True)
    track(rail, "L1", 0.2, *g((-0.25, -1.4), (-0.25, -1.95), (-1.25, -1.97)))
    track(rail, "L1", 0.3, *g((1.8, -3.6), (1.8, -4.25)))
    track(rail, "L6", 0.2, *g((-1.25, -1.97), (-0.9, -1.99), (0.9, -3.3), (1.8, -4.25), (1.8, 1.4), (2.95, 2.55), (3.4, 2.55)))
    track(rail, "L1", 0.2, *g((3.4, 2.55), (2.75, 2.55)))
    via(rail, *g((-1.25, -1.97), (1.8, -4.25), (3.4, 2.55)))
    # quiet parts
    track(fb, "L1", 0.15, *g((0.75, 1.4), (0.75, 2.55), (1.75, 2.55)))
    track(ss, "L1", 0.15, *g((-1.4, 0.75), (-1.9, 0.75), (-1.9, 1.55), (-2.25, 1.9), (-2.425, 1.9)))
    track(pg, "L1", 0.15, *g((1.4, 0.75), (1.95, 0.75), (2.25, 1.05), (2.25, 3.2), (1.75, 3.7)))
    if pg_via:
        track(pg, "L1", 0.15, *g((1.75, 3.7), (1.05, 3.7)))
        via(pg, *g((1.05, 3.7)), small=True)
    via("GND", *g(*gnd))
    poly("GND", "L1", f"PWR_GND_{s}", 6, *g(*rect(*gnd_box)))


# U101, +1V0. Its power good is the enable of U102, over L1 above L101 and 4 mm of L6
buck(1, "+1V0", "PG_5V0", "PG_1V0", pg_via=False, vout_more=[(6.6, -3.75), (5.5, -3.75), (5.5, -5.1), (3.9, -5.1), (3.9, -3.75)])
track("PG_1V0", "L1", 0.15, (47.75, 31.625), (49.5, 31.625), (51.3, 29.8), (52.45, 29.8), (52.85, 29.4), (52.85, 27.4))
via("PG_1V0", (52.85, 27.4), small=True)
track("PG_1V0", "L6", 0.15, (52.85, 27.4), (52.85, 26.5), (54.55, 24.8), (54.75, 24.55))

# +5V0 on L1 beside the L4 shape, from U101 to U104. The L4 shape is a sieve under U101
poly("+5V0", "L1", "PWR_5V0_L1", 4, (39.7, 30.4), (41.75, 30.4), (41.75, 27.55), (41.45, 27.4), (41.45, 21.0), (42.6, 19.9), (45.2, 19.9), (45.2, 17.15), (42.0, 17.15), (39.7, 19.4))
via("+5V0", *[(x, y) for x in (42.75, 43.45) for y in (18.15, 18.85, 19.55)])

# U102, +1V8. The +5V0 shape on L4 reaches it only below C121, so its input area turns down there
buck(2, "+1V8", "PG_1V0", "PG_1V8", pg_via=False,
     vias_in=[(x, y) for x in (-4.7, -4.05) for y in (-2.4, -3.05, -3.7)], vin=[(-5.0, 0.17), (-5.0, -4.05), (-3.75, -4.05), (-3.75, -0.92)],
     # the vias to the L6 feed stand at the right end of L102, so that the header lines get through on L3 and L6 left of them
     vias_out=[(5.55, -3.35), (6.15, -3.35), (6.8, -2.7), (6.8, -2.05)], gnd_box=(-3.75, -4.75, 2.9, 4.2),
     vout_more=[(6.6, -1.72), (7.12, -1.72), (7.12, -3.0), (6.4, -3.75), (5.5, -3.75), (5.5, -5.1), (3.9, -5.1), (3.9, -3.75)])
track("+5V0", "L1", 0.25, (53.4, 26.0), (53.4, 30.0), (53.7, 30.3), (59.75, 30.3), (60.05, 30.0), (60.05, 29.7))      # pull-up R123
track("+5V0", "L1", 0.25, (53.4, 30.0), (52.95, 30.45), (52.5, 30.45), (52.2, 30.75), (52.2, 31.9), (51.9, 32.2), (48.25, 32.2))  # pull-up R113

# U103, +1V35. One ground via less at C131 keeps the +5V0 strip on L4 3 mm wide there
buck(3, "+1V35", "PG_3V3", "PG_1V35", pg_via=False, gnd=[v for v in VIAS_GND if v != (-2.8, -2.95)], vout_more=[(6.6, -3.75), (5.5, -3.75), (5.5, -5.1), (4.1, -5.1), (4.1, -3.75)])

# pull-up R133 stands over the +1V35 shape, the nearest +3V3 on L4 is beside U201
via("+3V3", (18.75, 27.55))
track("+3V3", "L1", 0.2, (18.75, 27.55), (17.5, 27.55), (15.95, 29.1), (15.95, 49.6), (15.35, 50.2), (12.55, 50.2), pin("R133.2"))

# U104, +3V3, with the bleed pair R144 and R146
buck(4, "+3V3", "EN_3V3", "PG_3V3", vout_more=[(6.6, -2.0), (8.45, -2.0), (8.45, -2.9), (6.6, -2.9), (6.6, -3.75)])
track("+3V3", "L1", 0.25, (51.75, 21.8), (52.1, 21.45), (53.0, 21.45), (53.7, 20.75), (53.7, 20.4), (54.55, 20.4))
via("+3V3", (54.55, 20.4), (57.85, 18.85))
track("+3V3", "L1", 0.4, (57.0, 18.85), (57.85, 18.85))
for y in (17.35, 20.55):
    track("GND", "L1", 0.4, (57.0, y), (57.85, y))
    via("GND", (57.85, y))

# ---------------------------------------------------------------- +1V0 and +1V8 on L6
note("L6 areas")
poly("+1V0", "L6", "PWR_1V0_L6", 2, (47.7, 24.75), (52.2, 24.75), (52.2, 27.6), (54.3, 28.9), (54.3, 36.6), (57.4, 40.0), (57.4, 50.4), (52.2, 50.4), (50.9, 49.1), (50.9, 37.5),
     (49.45, 36.2), (49.45, 30.3), (47.7, 28.5))
poly("+1V8", "L6", "PWR_1V8_L6", 2, (62.5, 22.3), (64.45, 22.3), (66.05, 23.9), (66.05, 42.0), (66.8, 42.8), (67.6, 42.8), (67.6, 43.6), (66.7, 43.6), (66.2, 44.1), (66.2, 45.2), (65.4, 45.2), (65.4, 43.9),
     # the bulge to the west passes the ground via of RGMII_RXC at (65.1, 31.85), which closes the strip
     (64.45, 42.9), (64.45, 33.2), (63.5, 32.7), (63.5, 31.0), (64.45, 30.6), (64.45, 25.2), (62.5, 23.25))
via("+1V8", (65.8, 44.8), (66.3, 43.18), (67.2, 43.18))
track("+1V8", "L1", 0.4, pin("C310.2"), pin("C311.2"))
track("+1V8", "L1", 0.4, (66.3, 43.18), pin("C311.2"))
track("+1V8", "L1", 0.4, pin("FB102.1"), (67.2, 43.1), (68.2, 43.1), pin("C309.2"))

# ---------------------------------------------------------------- U109, +3V3 restart delay
note("U109")
track("+5V0", "L1", 0.25, pin("U109.6"), pin("C145.2"))
track("+5V0", "L1", 0.25, pin("C145.2"), (11.0, 20.875), (11.25, 20.6))
via("+5V0", (11.3, 20.55))
track("GND", "L1", 0.25, pin("C145.1"), (10.3, 22.4))
via("GND", (10.3, 22.4))
track("+5V0", "L1", 0.25, pin("U109.3"), (6.75, 17.55))
via("+5V0", (6.7, 17.55))
track("GND", "L1", 0.25, pin("U109.2"), (6.75, 18.5))
via("GND", (6.7, 18.5))
track("+5V0", "L1", 0.25, pin("R145.2"), (7.8, 22.6))
via("+5V0", (7.8, 22.6))
track("EN_3V3", "L1", 0.15, pin("U109.1"), pin("R145.1"))
track("EN_3V3", "L1", 0.15, pin("R145.1"), (7.05, 20.9), (6.75, 20.6), (6.75, 19.65))
via("EN_3V3", (6.75, 19.55), small=True)
track("CT_3V3", "L1", 0.15, pin("U109.4"), pin("C146.2"))
track("GND", "L1", 0.25, pin("C146.1"), (9.4, 14.6))
via("GND", (9.45, 14.6))
track("PG_1V8", "L1", 0.15, pin("U109.5"), (11.3, 18.5))
via("PG_1V8", (11.3, 18.5), small=True)
via("GND", (11.3, 17.4))

# ---------------------------------------------------------------- eFuse
note("U100")
move("C102", -0.45, 0)            # frees the north end of the OUT pad
move("R103", -0.30, 0)
move("TP101", -0.20, 0)
move("C105", 0.50, -0.18)         # room for ILM and the ground via of pin 8
move("R106", 0, -0.06)
move("R109", -0.10, 0)
# VBUS enters at the south end of IN over C101, and C102 hangs on the north end
poly("VBUS", "L1", "PWR_VBUS_U100", 2, (11.05, 7.82), (13.53, 7.82), (13.53, 9.6), (12.45, 9.6), (12.45, 10.4), (12.05, 10.4), (12.05, 9.65), (11.05, 9.8))
via("VBUS", (11.37, 9.45), (11.37, 8.85), (11.37, 8.25), (12.0, 8.12), (12.62, 8.12), (13.22, 8.25), (13.22, 8.9))
track("VBUS", "L1", 0.3, pin("U100.5"), (12.25, 12.45), (11.95, 12.9), pin("C102.2"))
track("VBUS", "L1", 0.3, pin("C102.2"), (11.35, 13.75), (10.0, 13.75), pin("R103.2"))
track("VBUS", "L1", 0.3, pin("R103.2"), pin("TP101.1"))
track("VBUS", "L1", 0.3, pin("R103.2"), (9.75, 12.15), pin("R104.2"))
# +5V0 leaves at the north end over C106 into L4
poly("+5V0", "L1", "PWR_5V0_U100", 2, (12.55, 11.0), (12.95, 11.0), (12.95, 12.2), (15.1, 12.2), (15.1, 14.35), (13.35, 14.35), (13.35, 15.4), (15.9, 15.4), (15.9, 17.2), (11.6, 17.2),
     (11.6, 15.5), (12.5, 15.5), (12.5, 12.6))
via("+5V0", *[(12.95, y) for y in (12.95, 13.6, 14.25, 14.9)], (13.75, 14.0), (14.4, 14.0), *[(x, y) for y in (15.75, 16.4) for x in (12.95, 13.6, 14.25)], (12.3, 15.85), (12.3, 16.5))
track("EN_EFUSE", "L1", 0.15, pin("U100.1"), (11.0, 11.7), (10.6, 12.1), pin("R103.1"))
track("OVLO", "L1", 0.15, pin("U100.2"), (10.75, 11.225), (10.425, 10.9), pin("R104.1"), pin("R105.2"))
track("PG_5V0", "L1", 0.15, pin("U100.3"), (10.95, 10.775), (10.5, 10.325), (9.1, 10.325), pin("R107.1"), pin("R108.2"))
via("PG_5V0", (7.875, 9.7), small=True)
track("PGTH", "L1", 0.15, (11.45, 10.3), (11.15, 10.3), (10.6, 9.75), pin("R109.1"), pin("R110.2"))
track("ITIMER", "L1", 0.15, (13.4, 11.7), (13.9, 11.7), (14.25, 12.05), (15.6, 12.05), pin("C104.2"))
track("ILM", "L1", 0.15, (13.4, 11.27), (14.25, 11.27), (14.54, 10.98), (14.54, 10.0), (15.05, 9.45), pin("R106.2"))
track("DVDT", "L1", 0.15, (13.5, 10.3), (13.75, 10.2), (14.0, 9.95), pin("C103.2"))
track("GND", "L1", 0.25, pin("U100.8"), (14.02, 10.77))
via("GND", (14.02, 10.77))
# +5V0 at C105, the test pad and the two dividers
poly("+5V0", "L1", "PWR_5V0_C105", 3, *rect(14.8, 10.1, 16.2, 11.55))
via("+5V0", (15.85, 10.5), (15.85, 11.15))
track("+5V0", "L1", 0.4, pin("TP102.1"), (15.85, 9.95), (15.85, 10.5))
track("+5V0", "L1", 0.25, pin("R109.2"), (9.1, 8.4), (9.1, 8.15))
track("+5V0", "L1", 0.25, pin("R107.2"), (9.1, 8.15))
via("+5V0", (9.1, 8.15))
for a, b in ((pin("C101.1"), (12.0, 6.45)), (pin("C101.1"), (12.62, 6.45)), (pin("C102.1"), (11.1, 14.75)), (pin("C104.1"), (16.05, 14.1)), (pin("C105.1"), (17.52, 10.5)),
             (pin("C105.1"), (17.52, 11.15)), (pin("C106.1"), (15.15, 14.9)), (pin("R105.1"), (8.1, 11.9)), (pin("R108.1"), (5.6, 9.7)), (pin("R110.1"), (10.6, 6.05)),
             (pin("C103.1"), (14.2, 7.52)), (pin("R106.1"), (15.3, 7.72)), (pin("TP111.1"), (15.0, 6.7))):
    track("GND", "L1", 0.25, a, b)
    via("GND", b)
via("GND", (7.4, 8.55))
track("GND", "L1", 0.25, (7.4, 8.55), (6.3, 8.55), pin("R108.1"))
poly("GND", "L1", "PWR_GND_U100", 6, *rect(4.9, 5.6, 18.4, 15.4))

# ---------------------------------------------------------------- VBUS from J101
note("VBUS from J101 over D101, then L6")
poly("VBUS", "L1", "PWR_VBUS_J101A", 2, (21.25, 6.6), (21.95, 6.6), (21.95, 7.6), (22.53, 7.62), (22.53, 8.95), (21.95, 9.3), (21.95, 9.56), (21.42, 9.6), (21.42, 10.68), (20.13, 10.68), (20.13, 10.05), (20.78, 10.05), (20.78, 8.2), (21.25, 7.65))
via("VBUS", (21.62, 7.95), (22.22, 7.95), (21.62, 8.6), (22.22, 8.6), (21.62, 9.25), (21.1, 10.25), (20.45, 10.35))
poly("VBUS", "L1", "PWR_VBUS_J101B", 2, (26.05, 6.6), (26.75, 6.6), (26.75, 7.5), (27.0, 7.75), (28.55, 7.75), (28.55, 8.42), (27.12, 8.45), (27.12, 9.08), (26.45, 9.08), (26.45, 8.45), (26.0, 8.45), (26.0, 7.6))
via("VBUS", (26.35, 8.1), (27.0, 8.1), (27.65, 8.1), (28.25, 8.1), (26.78, 8.76))
poly("VBUS", "L6", "PWR_VBUS_L6", 2, (10.95, 7.45), (28.6, 7.45), (28.6, 10.6), (25.8, 10.6), (24.2, 12.3), (10.95, 12.3))
via("GND", (20.1, 8.82), (20.1, 9.4))
poly("GND", "L1", "PWR_GND_D101", 6, *rect(18.3, 8.0, 20.75, 10.2))

OUT.write_text("# written by tools/pcb/route_power/gen_power.py\n" + "\n".join(rows) + "\n", encoding="utf-8", newline="\n")
print(OUT, len(rows), "rows")
