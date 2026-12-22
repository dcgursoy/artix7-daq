"""Design rules, net classes, pairs and breakout rooms of Artix7_DAQ.PcbDoc as data (docs/layout_plan.md, stage 7.2).

Run it from anywhere, it needs only the standard library.   python tools/pcb/rules.py
It reads docs/layout/*.csv and writes the data files that the Altium scripts read, all in tools/pcb/rules.
    classes.txt   net classes and classes of pairs with their members by name (make_classes)
    pairs.txt     the differential pair objects (make_pairs)
    rooms.txt     the breakout rooms round U301, U401, U501 and Y601 (make_rooms)
    rules.txt     edits of Altium's default rules, then the project rules (make_rules)
The scripts are tools/pcb/apply_rules.pas, rules/apply_rooms.pas, rules/make_pairs.pas and tools/pcb/dump_rules.pas,
and tools/pcb/check_rules.py compares what they made with this file. rules/drc_coupon.pas places the faults of
rules/coupon.txt, which prove that the rules bite. All scripts read data files, so no long script has to be
pasted and no coordinate is ever typed.

Facts of Altium behind the structure (GaN_Joint_Drive, docs/design_log.md, Phase 3)
  * A rule added by script becomes priority 1 of its kind. So the list below runs from general to special, and the
    last rule of a kind that matches an object is the one Altium applies.
  * Classes bind their members by name, so everything here can be made before the netlist is on the board. Only the
    pair objects need nets.
  * Altium judges scripted objects on old scope data until the board is reloaded. Reload before any DRC that counts.
  * "ignore pad to pad inside a footprint" is not reachable from a script, so special spacing is written for copper
    that is not a pad (CU), and pads of a part's own land pattern keep the general minimum.

ADQ_Pref_* rules are guidance. They hold the preferred spacing of the DDR3L lines and coarse length groups while
routing. The spacing may fall under three widths for up to 31.75 mm of routed length (REVIEW), and Altium cannot
measure that, so the report tool decides and the sign off DRC runs without them.

Sources are named beside each number. "PLAN n" is docs/layout_plan.md section n, "REVIEW" is the plan review of
December 21, 2026, "F1" is JLCPCB's capability page as recorded in the GaN project
(docs/part_verification/phase3/F1_jlcpcb_fab.md, 1 oz values), "GaN" is a value proven on that board and "OWN" is our
own choice without a published number. All lengths are in mm.
"""

import csv
import importlib.util
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAYOUT = ROOT / "docs" / "layout"
OUT = HERE / "rules"

LAYERS = ("L1", "L2", "L3", "L4", "L5", "L6")
ON = {"L1": "L1_TOP", "L3": "L3_SIG", "L6": "L6_BOT"}      # names given by board/stackup.pas


def table(name):
    with open(LAYOUT / f"{name}.csv", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


NETS = table("net_constraints")
NET = {r["net"]: r for r in NETS}
PAIRS = table("diff_pairs")

# ------------------------------------------------------------------------------------------------ numbers
# Hard minimum for track and gap is 0.10 (PLAN 5, JLCPCB). The limit stored in Altium sits 1 um lower, because a
# 0.15 track between two 0.45 vias at 0.8 pitch leaves exactly 0.10 and Altium's rounding turned such exact fits into
# hundreds of false hits on the GaN board (0.12499 against 0.125, its log entry D-068).
MIN = 0.099

# Widths for impedance, PLAN 2 (JLCPCB calculator and own field solution). TOL is OWN: it absorbs unit rounding and
# still allows no other width (REVIEW 1, "real widths only" outside the breakout areas).
TOL = 0.005
W_SE50 = {"outer": 0.16, "inner": 0.20}
W_P100 = {"outer": 0.125, "inner": 0.135}
G_P100 = 0.20
W_P90 = {"outer": 0.14, "inner": 0.155}
G_P90 = 0.15
GAP_TOL = 0.01           # OWN, 5 percent of the 0.20 gap
W_BO, G_BO = 0.10, 0.12  # pair at a BGA, PLAN 2
W_U401 = 0.15            # single line between the pads of U401, PLAN 2. L6 needs it as much as L3, because a 0.16
#                          track between two 0.45 vias at 0.8 pitch would leave 0.095

# Spacing of the DDR3L lines in the open area. 3 widths in a group is PLAN 5, 4 widths to others is the brief
DDR_IN, DDR_OUT = 3, 4


def per_layer(d):
    """outer value on L1 and L6, inner value on L2 to L5. Only L3 of the inner layers carries tracks."""
    return {l: d["outer"] if l in ("L1", "L6") else d["inner"] for l in LAYERS}


def around(v, tol):
    return (round(v - tol, 4), v, round(v + tol, 4))


# ------------------------------------------------------------------------------------------------ classes
def by_class(*names):
    return [r["net"] for r in NETS if r["class"] in names]


def by_group(name):
    return [r["net"] for r in NETS if name in r["length_group"].split("; ")]


def net_classes():
    """Class -> nets. First the 16 classes of net_constraints.csv as they stand, then classes derived from its other
    columns. Members are always listed by name, never by wildcard."""
    out = {}
    for r in NETS:
        out.setdefault(r["class"], []).append(r["net"])
    # length groups, with the DQS and CK pairs that the class column keeps apart
    for g, name in (("DDR_BYTE0", "GRP_BYTE0"), ("DDR_BYTE1", "GRP_BYTE1"), ("DDR_CA", "GRP_CA"),
                    ("RGMII_TX", "GRP_RGMII_TX"), ("ADC_CLK_CHAIN", "GRP_ADC_CLK")):
        out[name] = by_group(g)
    # 50 ohm lines, PLAN 2: DDR3L, RGMII, flash and the SMA inputs. The impedance column leaves the flash empty, the
    # plan does not. DDR_RESET_N and DDR_CK_TT stay out, both are slow or local
    out["IMP_SE50"] = [r["net"] for r in NETS if r["impedance_ohm"] == "50" or r["class"] == "FAST_SE"]
    out["IMP_P100"] = [r["net"] for r in NETS if r["impedance_ohm"] == "100"]
    # aggressors for the quiet and analog nets
    out["NOISY"] = [r["net"] for r in NETS if r["sensitivity"] == "noisy" and not r["class"].startswith("PWR")]
    return out


CLASSES = net_classes()


def pair_classes():
    """Classes of pairs, named DP_ + the net class of the pair's nets."""
    out = {}
    for p in PAIRS:
        a, b = NET[p["positive_net"]]["class"], NET[p["negative_net"]]["class"]
        if a != b:
            raise SystemExit(f"pair {p['pair']} joins classes {a} and {b}")
        out.setdefault("DP_" + a, []).append(p["pair"])
    return out


PAIR_CLASSES = pair_classes()


# ------------------------------------------------------------------------------------------------ breakout rooms
def footprints():
    spec = importlib.util.spec_from_file_location("adq_footprints", HERE / "footprints.py")
    mod = importlib.util.module_from_spec(spec)
    keep, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = keep
    return mod, {fp["footprint"]: fp for fp in mod.load()}


F, FOOTPRINTS = footprints()
FP_OF = {}
for _line in (LAYOUT / "components.txt").read_text(encoding="utf-8").splitlines()[1:]:
    _c = [x.strip() for x in _line.split(" | ")]
    FP_OF[_c[0]] = _c[6]

# part -> margin beyond the outer pad edges. 2 mm is REVIEW 1. Y601 has no breakout: its room only lets the
# oscillator's own supply and ground copper reach its pins beside the clock pins (1.0 mm, OWN)
ROOM_MARGIN = {"U301": 2.0, "U401": 2.0, "U501": 2.1, "Y601": 1.0}


def rooms():
    """name -> (part, x0, y0, x1, y1) from docs/layout/floorplan.csv. Run this file and apply_rooms.pas again after a
    move of one of these parts. Each room's scope is its part, so Altium's own room rule flags a room left behind."""
    pos = {}
    for r in csv.reader(open(LAYOUT / "floorplan.csv", encoding="utf-8")):
        if len(r) >= 5 and r[0] in ROOM_MARGIN:
            pos[r[0]] = (float(r[1]), float(r[2]), int(float(r[3])) % 360)
    out = {}
    for ref, m in ROOM_MARGIN.items():
        x, y, rot = pos[ref]
        fp = FOOTPRINTS[FP_OF[ref]]
        box = [f(v) for f, v in zip((min, min, max, max), zip(*[F.pad_box(p) for p in fp["pads"]]))]
        court = F.courtyard_box(fp)
        if any(abs(a) - m > abs(b) + 1e-9 for a, b in zip(court, box)):
            raise SystemExit(f"{ref}: the courtyard reaches out of the room")
        turn = {0: lambda u, v: (u, v), 90: lambda u, v: (-v, u), 180: lambda u, v: (-u, -v),
                270: lambda u, v: (v, -u)}[rot]
        a, b = turn(box[0], box[1]), turn(box[2], box[3])
        xs, ys = sorted((a[0], b[0])), sorted((a[1], b[1]))
        out[f"ADQ_RM_{ref}"] = (ref, round(x + xs[0] - m, 3), round(y + ys[0] - m, 3),
                                round(x + xs[1] + m, 3), round(y + ys[1] + m, 3))
    return out


ROOMS = rooms()


# ------------------------------------------------------------------------------------------------ query pieces
def nc(*names):
    for n in names:
        if n not in CLASSES:
            raise SystemExit(f"no net class {n}")
    q = " Or ".join(f"InNetClass('{n}')" for n in names)
    return f"({q})" if len(names) > 1 else q


def nets(*names):
    for n in names:
        if n not in NET:
            raise SystemExit(f"no net {n}")
    q = " Or ".join(f"InNet('{n}')" for n in names)
    return f"({q})" if len(names) > 1 else q


def dp(*names):
    q = " Or ".join(f"InDifferentialPairClass('{n}')" for n in names)
    return f"({q})" if len(names) > 1 else q


def comps(*refs):
    for r in refs:
        if r not in FP_OF:
            raise SystemExit(f"no part {r}")
    q = " Or ".join(f"InComponent('{r}')" for r in refs)
    return f"({q})" if len(refs) > 1 else q


def room(*refs):
    q = " Or ".join(f"WithinRoom('ADQ_RM_{r}')" for r in refs)
    return f"({q})" if len(refs) > 1 else q


def layer(*ls):
    q = " Or ".join(f"OnLayer('{ON[l]}')" for l in ls)
    return f"({q})" if len(ls) > 1 else q


def parts_on(*names):
    """Parts with a pin on one of the nets, from the pins column."""
    return sorted({p.split(".")[0] for n in names for p in NET[n]["pins"].split()})


CU = "(IsTrack Or IsArc Or IsVia Or IsFill Or IsRegion Or InPolygon)"   # copper that is not a pad (GaN)
TRK = "(IsTrack Or IsArc)"
P100 = ("DP_DDR_DIFF", "DP_ADC_LVDS", "DP_CLK_DIFF", "DP_ETH_MDI")
POWER = ("PWR_HIGH", "PWR_LOW", "SW_NODE", "GND")
BUCK_SW = ("SW_1V0", "SW_1V8", "SW_1V35", "SW_3V3")
DDR_GROUPS = ("GRP_BYTE0", "GRP_BYTE1", "GRP_CA")
QUIET_AT_CLOCK = ("GND", "+1V8_AVDD", "ADC_VCM", "+3V3_ANA")


# ------------------------------------------------------------------------------------------------ mask
def mask_rules():
    """Solder mask expansion of the land patterns that cannot take the general 0.05. The web between two openings has
    to stay 0.10 (PLAN 5), so the expansion is half of what is left of the smallest pad gap, rounded down to 5 um.
    Pads with their own expansion (both BGAs) are not touched, their pad value wins over a rule."""
    by_exp = {}

    def most(dx, dy):
        """Largest expansion that leaves a web of 0.101. Between corner pads the web shrinks in both directions."""
        lo, hi = 0.0, 0.06
        for _ in range(30):
            e = (lo + hi) / 2
            lo, hi = (e, hi) if math.hypot(max(dx - 2 * e, 0), max(dy - 2 * e, 0)) >= 0.101 else (lo, e)
        return lo

    for name, fp in FOOTPRINTS.items():
        if name not in FP_OF.values():
            continue
        pads = [p for p in fp["pads"] if p.get("mask_exp") is None]
        gap, room_left = 9.0, 0.06
        for i, a in enumerate(pads):
            for b in pads[i + 1:]:
                if a["name"] == b["name"] or (a.get("layer") == "bottom") != (b.get("layer") == "bottom"):
                    continue
                A, B = F.pad_box(a), F.pad_box(b)
                dx, dy = max(A[0] - B[2], B[0] - A[2], 0), max(A[1] - B[3], B[1] - A[3], 0)
                g = math.hypot(dx, dy)
                if g > 0.001:                       # touching pads are one land, for example A1 and B12 of J101
                    gap, room_left = min(gap, g), min(room_left, most(dx, dy))
        exp = math.floor(room_left / 0.005 + 1e-6) * 0.005
        if exp < 0.05 - 1e-9:
            by_exp.setdefault(round(exp, 3), []).append((name, gap))
    out = []
    for exp, fps in sorted(by_exp.items(), reverse=True):
        q = " Or ".join(f"HasFootprint('{n}')" for n, _ in sorted(fps))
        out.append((f"ADQ_Mask_{round(exp * 1000):03d}um", "mask", f"IsPad And ({q})", "All", {"expansion": exp},
                    f"Pad gap down to {min(g for _, g in fps):.3f}, the web stays 0.10 (PLAN 5)"))
    return out


# ------------------------------------------------------------------------------------------------ length
PS_OUTER, PS_L3 = 6.0, 6.9          # ps per mm, PLAN 2


def package_ps():
    d = {}
    for r in table("package_delays"):
        if r["min_ps"]:                                 # empty for the balls Vivado gives no delay for
            d.setdefault(r["net"], []).append((float(r["min_ps"]) + float(r["max_ps"])) / 2)
    return {n: sum(v) / len(v) for n, v in d.items()}


PKG = package_ps()


def group_tol(name, window_ps, ps_mm):
    """Altium compares copper length and knows nothing of package delay. So the window is the match target plus the
    spread of the package delays, which a group matched as time never exceeds. The delay report decides."""
    v = [PKG[n] for n in CLASSES[name] if n in PKG]
    return round((2 * window_ps + max(v) - min(v)) / ps_mm, 1)


def pair_tol(cls, accept_ps):
    """Accepted skew inside a pair (PLAN 5) plus the largest package skew of the class, on L1 or L6."""
    skew = [abs(PKG[p["positive_net"]] - PKG[p["negative_net"]]) for p in PAIRS
            if p["pair"] in PAIR_CLASSES[cls] and p["positive_net"] in PKG and p["negative_net"] in PKG]
    return round((accept_ps + max(skew, default=0)) / PS_OUTER, 2)


# ------------------------------------------------------------------------------------------------ rules
def width(mn, pf, mx):
    return {"layers": {l: (mn, pf, mx) for l in LAYERS}}


def width_z(d, tol=TOL):
    return {"layers": {l: around(v, tol) for l, v in per_layer(d).items()}}


def pair_z(w, g, uncoupled):
    return {"layers": {l: around(v, TOL) + around(g, GAP_TOL) for l, v in per_layer(w).items()}, "uncoupled": uncoupled}


def breakout_width(pref):
    """0.10 up to the full 50 ohm width inside a room (REVIEW 1)."""
    top = per_layer(W_SE50)
    return {"layers": {l: (MIN, pref[l], round(top[l] + TOL, 4)) for l in LAYERS}}


# Altium's own rules, edited in place. They keep their names and stay last in priority
DEFAULTS = [
    ("Clearance", "clearance", {"gap": MIN}),                       # 0.10, PLAN 5
    ("Width", "width", width(MIN, 0.15, 20.0)),                     # 0.10 PLAN 5. 0.15 and 20 OWN
    ("RoutingVias", "via", {"hole": (0.20, 0.20, 0.30), "dia": (0.45, 0.45, 0.60)}),   # PLAN 1, REVIEW 4. 0.30/0.60 at most
    ("HoleSize", "hole", {"min": 0.195, "max": 3.30}),              # 0.20 via less 5 um of rounding, 3.25 in J701
    ("HoleToHoleClearance", "h2h", {"gap": 0.25}),                  # F1 asks 0.20 between vias, 0.25 is GaN
    ("SolderMaskExpansion", "mask", {"expansion": 0.05}),           # GaN and docs/part_verification/phase3/A_power.md
    ("MinimumSolderMaskSliver", "sliver", {"gap": 0.10}),           # PLAN 5
    ("SilkToSolderMaskClearance", "silkmask", {"gap": 0.15}),       # F1, pad to legend
    ("SilkToSilkClearance", "silksilk", {"gap": 0.15}),             # as wide as the thinnest legend line JLCPCB prints, PLAN 5
    ("PolygonConnect", "polyconnect", {"style": "relief", "conductor": 0.25, "gap": 0.25, "entries": 4}),  # GaN
    # the eight analog filter pairs have no impedance (diff_pairs.csv), so this only keeps them drawable. OWN
    ("DiffPairsRouting", "diffpair", {"layers": {l: (MIN, 0.20, 1.0, MIN, 0.20, 5.0) for l in LAYERS}, "uncoupled": 25.0}),
    ("RoutingLayers", "layers", {"off": ["L2", "L4", "L5"]}),       # planes and pours only, PLAN 4
    # The footprints have no 3D bodies, so Altium measures the box of all primitives of a part, and the outer edge of
    # the courtyard line on Mechanical 15 encloses them all (footprints.py). It already holds 0.25 of excess, so
    # courtyards may touch and not overlap (GaN D-028)
    ("ComponentClearance", "component", {"gap": 0.0, "vgap": 0.254}),
]


def ddr_spacing():
    """Preferred spacing in the open area, per layer because the widths differ. Tracks and arcs only: vias and pads
    sit in the rooms or at the termination. Byte 0 runs on L3, byte 1 on L6, address on both (PLAN 5)."""
    out = []
    w = {"outer": W_SE50["outer"], "L3": W_SE50["inner"]}
    where = {"outer": ("L1", "L6"), "L3": ("L3",)}
    for k in ("outer", "L3"):
        out.append((f"ADQ_Pref_DDR_others_{k}", "clearance", f"{nc(*DDR_GROUPS)} And {TRK} And {layer(*where[k])}", TRK,
                    {"gap": round(DDR_OUT * w[k], 3)}, "DDR3L line to any other track, 4 widths in the open area"))
    for g, ks in (("GRP_BYTE0", ("L3",)), ("GRP_BYTE1", ("outer",)), ("GRP_CA", ("outer", "L3"))):
        for k in ks:
            q = f"{nc(g)} And {TRK} And {layer(*where[k])}"
            out.append((f"ADQ_Pref_DDR_{g[4:]}_{k}", "clearance", q, q, {"gap": round(DDR_IN * w[k], 3)},
                        "Inside one DDR3L group, 3 widths in the open area"))
    return out


def ddr_pairs():
    """The two halves of a DDR3L pair are closer than 3 widths by design. Their gap is the pair rule's business."""
    return [(f"ADQ_Clr_Half_{p['pair']}", "clearance", nets(p["positive_net"]), nets(p["negative_net"]), {"gap": MIN},
             "The two halves of one pair, the pair rule sets the gap") for p in PAIRS if p["pair"] in PAIR_CLASSES["DP_DDR_DIFF"]]


VREF_PARTS = parts_on("VREF_DDR")
CLK_NETS = CLASSES["GRP_ADC_CLK"]
CLK_PARTS = parts_on(*CLK_NETS)
# solid connection: high current pads and every thermal pad. 0402 parts keep the relief so they do not tombstone
FILLS = "(InNamedPolygon('L1_GND') Or InNamedPolygon('L3_GND') Or InNamedPolygon('L6_GND'))"
SOLID_PARTS = ("U100", "U101", "U102", "U103", "U104", "L101", "L102", "L103", "L104", "L701")
THERMAL_PADS = ("U402-11", "U501-65", "U502-17", "U503-17", "U701-41")
for _p in THERMAL_PADS:
    if _p.replace("-", ".") not in NET["GND"]["pins"].split():
        raise SystemExit(f"{_p} is not a ground pad")

# (name, kind, scope 1, scope 2, values, comment). Order matters, see the head of this file
RULES = [
    # ------------------------------------------------------------ clearance
    # A pour stays 0.20 from everything (OWN) and 0.30 from impedance controlled copper on the signal layers, which is
    # three times the 0.0994 dielectric, so the pour does not lower the impedance (OWN). In the rooms both fall to 0.10,
    # because 0.20 round a 0.45 via at 0.8 pitch would leave no copper of L2 and L5 between the vias
    ("ADQ_Clr_Pour", "clearance", "InPolygon", "All", {"gap": 0.20}, "Pour to anything"),
    ("ADQ_Clr_Pour_Imp", "clearance", f"InPolygon And {layer('L1', 'L3', 'L6')}", nc("IMP_SE50", "IMP_P100", "USB_90"),
     {"gap": 0.30}, "Pour to impedance controlled copper, 3 x the 0.0994 dielectric"),
    # high current copper, 0.20 OWN. Pads are left out, U100 and U201 have pad gaps of 0.20
    ("ADQ_Clr_Power", "clearance", f"{nc('PWR_HIGH', 'SW_NODE')} And {CU}", CU, {"gap": 0.20}, "High current and switching copper"),
    # REG_OUT 0.4 wide on pin 30 leaves 0.10 to pin 31 and to the 0.6 copper on pins 28 and 29 (REVIEW 2)
    ("ADQ_Clr_REG_OUT", "clearance", nets("PHY_REG_OUT"), f"{nets('+3V3')} Or ({comps('U701')} And IsPad)", {"gap": MIN},
     "Neck of REG_OUT at U701 pin 30"),
    *ddr_spacing(),
    *ddr_pairs(),
    # PLAN 5 gives 0.5 for VREF_DDR. The same value for the other quiet nets (feedback, soft start, crystals) is OWN
    ("ADQ_Clr_Quiet", "clearance", f"{nc('QUIET')} And {CU}", f"{nc('NOISY')} And {CU}", {"gap": 0.50},
     "Feedback, crystal and reference copper to switching and fast copper"),
    ("ADQ_Clr_VREF_a", "clearance", nets("VREF_DDR"), CU, {"gap": 0.50}, "VREF_DDR to other copper, PLAN 5"),
    ("ADQ_Clr_VREF_b", "clearance", f"{nets('VREF_DDR')} And {CU}", "All", {"gap": 0.50}, "VREF_DDR to other copper, PLAN 5"),
    # the pads next to the pin where VREF lands are closer than 0.5 in every one of its parts. 0.20 OWN
    ("ADQ_Clr_VREF_own", "clearance", nets("VREF_DDR"), f"{comps(*VREF_PARTS)} And IsPad", {"gap": 0.20},
     "VREF_DDR to the pads of its own parts"),
    ("ADQ_Clr_VREF_U402", "clearance", nets("VREF_DDR"), nets("VTT_SNS", "PG_1V35"), {"gap": 0.20},
     "Pins 5 and 7 of U402 sit 0.5 mm from VREF_DDR at pin 6, so their tracks cannot keep 0.5"),
    # breakout, REVIEW 1. Anything that lies wholly in a room may come down to 0.10. A line that crosses the edge of the
    # room does not count as inside, so the router has to end a segment inside the edge
    ("ADQ_Clr_Breakout", "clearance", room("U301", "U401"), "All", {"gap": MIN}, "Ball fields of U301 and U401 plus 2 mm"),
    # the ground fills of L1, L3 and L6 would come to 0.10 mm of the lines in the two ball fields and pull their impedance down. InNamedPolygon
    # holds for the poured copper, while a connection rule sees the polygon itself and needs IsPolygon and its name (tested Dec 22)
    ("ADQ_Clr_Fill", "clearance", FILLS, f"(Not InNet('VREF_DDR')) Or {room('U301', 'U401')}", {"gap": 0.20}, "Ground fills in the ball fields, OWN"),
    ("ADQ_Clr_Fill_Imp", "clearance", FILLS, nc("IMP_SE50", "IMP_P100", "USB_90"), {"gap": 0.30}, "Ground fills to impedance lines in the ball fields, OWN"),
    # analog against fast and switching copper. The plan asks for 30 mm to the bucks, which the floorplan holds. OWN 1.0
    ("ADQ_Clr_Analog", "clearance", f"{nc('ANALOG')} And {CU}", f"{nc('NOISY')} And {CU}", {"gap": 0.998},
     "Analog copper to fast and switching copper"),
    # ADC clock, PLAN 5: 1 mm from everything else
    ("ADQ_Clr_ADC_CLK_a", "clearance", nc("GRP_ADC_CLK"), CU, {"gap": 0.998}, "ADC clock to other copper, PLAN 5"),
    ("ADQ_Clr_ADC_CLK_b", "clearance", f"{nc('GRP_ADC_CLK')} And {CU}", "All", {"gap": 0.998}, "ADC clock to other copper, PLAN 5"),
    # exceptions the pins force. U501 has 0.26 between pads, Y601 0.30. OWN 0.20 and 0.25
    ("ADQ_Clr_ADC_CLK_own", "clearance", nc("GRP_ADC_CLK"), f"{comps(*CLK_PARTS)} And IsPad", {"gap": 0.20},
     "ADC clock to the pads of its own parts"),
    ("ADQ_Clr_ADC_CLK_pins", "clearance", f"{nc('GRP_ADC_CLK')} And {room('U501', 'Y601')}", nets(*QUIET_AT_CLOCK), {"gap": 0.20},
     "Ground and quiet supply copper beside the clock pins of U501 and Y601"),
    ("ADQ_Clr_ADC_CLK_in", "clearance", nc("GRP_ADC_CLK"), nc("GRP_ADC_CLK"), {"gap": MIN}, "Inside the clock chain, the pair rule sets the gap"),
    # keep outs are not copper, so special spacing does not apply to them, and the four M3 holes lie in their own
    # keep outs (GaN D-028 and D-045). AsMM is needed, a unit inside the number breaks every rule lookup
    ("ADQ_Clr_KeepOut", "clearance", "IsKeepOut", "All", {"gap": MIN}, "Keep outs are not copper"),
    ("ADQ_Clr_KeepOut_self", "clearance", "IsKeepOut", "IsKeepOut", {"gap": 0.0}, "Keep outs may overlap"),
    ("ADQ_Clr_KeepOut_MH", "clearance", "IsKeepOut", "IsPad And (AsMM(HoleSize) > 3.1)", {"gap": 0.0}, "M3 hole inside its own keep out"),
    # ------------------------------------------------------------ width
    # Rails run in pours, which no width rule measures. These hold their tracks, so the least width is what fits a
    # 0.24 pad (OWN), and the real necks of PLAN 4 and the 1.02 and 0.60 of DVDD33 are for the plane check
    ("ADQ_W_GND", "width", nc("GND"), "", width(0.15, 0.30, 20.0), "Ground tracks, OWN"),
    ("ADQ_W_PowerLow", "width", nc("PWR_LOW"), "", width(0.15, 0.50, 20.0), "Low current rails, OWN"),
    ("ADQ_W_PowerHigh", "width", f"{nc('PWR_HIGH')} Or {nets(*BUCK_SW)}", "", width(0.20, 1.00, 20.0), "High current rails and buck nodes, OWN"),
    ("ADQ_W_Input3A", "width", nets("VBUS", "+5V0"), "", width(0.20, 3.00, 20.0), "3 A path 3 mm preferred, PLAN 5. Least width is for taps"),
    # 1.52 PLAN 5. 0.40 at pin 30 is REVIEW 2, wider copper would touch the 0.10 to the neighbours
    ("ADQ_W_REG_OUT", "width", nets("PHY_REG_OUT"), "", width(0.40, 1.52, 5.0), "U701 regulator output"),
    ("ADQ_W_SE50", "width", nc("IMP_SE50"), "", width_z(W_SE50), "50 ohm lines, PLAN 2"),
    ("ADQ_W_P100", "width", nc("IMP_P100"), "", width_z(W_P100), "Tracks of the 100 ohm pairs, PLAN 2"),
    ("ADQ_W_P90", "width", nc("USB_90"), "", width_z(W_P90), "Tracks of the USB pair, PLAN 2"),
    ("ADQ_W_Breakout_U301", "width", f"{nc('IMP_SE50', 'IMP_P100')} And {room('U301')}", "", breakout_width(per_layer(W_SE50)),
     "Down to 0.10 in the ball field, REVIEW 1"),
    ("ADQ_W_Breakout_U401", "width", f"{nc('IMP_SE50', 'IMP_P100')} And {room('U401')}", "", breakout_width({l: W_U401 for l in LAYERS}),
     "Down to 0.10 in the ball field, 0.15 between pads, PLAN 2"),
    ("ADQ_W_Breakout_U501", "width", f"{nc('IMP_P100')} And {room('U501')}", "", breakout_width({l: W_BO for l in LAYERS}),
     "Down to 0.10 at the pin rows, REVIEW 1"),
    # ------------------------------------------------------------ vias
    ("ADQ_Via_Power", "via", nc(*POWER), "", {"hole": (0.30, 0.30, 0.40), "dia": (0.60, 0.60, 0.80)}, "0.3 hole for power, PLAN 1"),
    ("ADQ_Via_Power_BGA", "via", f"{nc(*POWER)} And {room('U301', 'U401', 'U501')}", "", {"hole": (0.20, 0.20, 0.40), "dia": (0.45, 0.45, 0.80)},
     "Ground and supplies in the ball fields and at the pins of U501, where a 0.60 via does not fit"),
    ("ADQ_Ring_Via", "annular", "IsVia", "", {"min": 0.120}, "0.2 / 0.45 leaves 0.125, less 5 um of rounding (GaN D-068)"),
    ("ADQ_Ring_PTH", "annular", "IsPad And (HoleSize > 0)", "", {"min": 0.145}, "F1 asks 0.15 at 1 oz, J101 has exactly that"),
    # ------------------------------------------------------------ mask
    *mask_rules(),
    ("ADQ_Mask_ViaTent", "mask", "IsVia", "All", {"expansion": -0.508}, "All vias tented (GaN D-068), OWN"),
    ("ADQ_Paste_TP", "paste", "IsPad And HasFootprint('TP_SMD_1R0')", "All", {"expansion": -0.51}, "No solder paste on the bare test pads, OWN"),
    # ------------------------------------------------------------ polygon connection
    # the last rule of a kind wins, so SMD pads in general come first, then the fills, then the pads that must stay solid even there
    ("ADQ_Poly_SMD", "polyconnect", "IsPad And (HoleSize = 0)", "All", {"style": "direct"},
     "SMD pads join the small power and ground areas directly, relief spokes did not fit there (DRC of Dec 22), OWN"),
    ("ADQ_Poly_Fill", "polyconnect", "IsPad And (HoleSize = 0)", "IsPolygon And ((Name = 'L1_GND') Or (Name = 'L6_GND'))",
     {"style": "relief", "conductor": 0.25, "gap": 0.25, "entries": 4}, "Small pads in the large ground fills keep spokes for soldering, OWN"),
    ("ADQ_Poly_Solid", "polyconnect", f"IsPad And ({' Or '.join([comps(*SOLID_PARTS)] + [f'(Name = {chr(39)}{p}{chr(39)})' for p in THERMAL_PADS])})",
     "All", {"style": "direct"}, "Converter, inductor and thermal pads, OWN"),
    ("ADQ_Poly_Hole", "polyconnect", "IsPad And (HoleSize > 0)", "All", {"style": "relief", "conductor": 0.25, "gap": 0.25, "entries": 4},
     "Through hole pads need the relief for soldering"),
    ("ADQ_Poly_Via", "polyconnect", "IsVia", "All", {"style": "direct"}, "Vias join a pour directly"),
    # ------------------------------------------------------------ differential pairs
    # longest uncoupled length is OWN. Altium counts every place wider than the pair gap, so also the breakouts and the
    # tuning bumps. The ADC pairs reach 11.5 mm that way. checks/pairs.py holds 5 mm per leg with coupling up to 0.30 mm.
    # USB has 8.4 mm in all, most of it at the two rows of J101. 10 for Ethernet, pair 2 lands between the pads of pair 1
    # the lower limits are the breakout's 0.10 and 0.12, because Altium never finds a pair inside a room (coupon case 20).
    # ADQ_W_P100 still holds the width outside the rooms, and checks/pairs.py measures the gap there
    ("ADQ_DP_100", "diffpair", dp("DP_DDR_DIFF", "DP_ADC_LVDS", "DP_CLK_DIFF"), "",
     {"layers": {l: (MIN, v, round(v + TOL, 4), MIN, G_P100, round(G_P100 + GAP_TOL, 3)) for l, v in per_layer(W_P100).items()},
      "uncoupled": 12.0}, "100 ohm pairs, PLAN 2"),
    ("ADQ_DP_ETH", "diffpair", dp("DP_ETH_MDI"), "", pair_z(W_P100, G_P100, 10.0), "100 ohm pairs to J701, PLAN 2"),
    ("ADQ_DP_USB", "diffpair", dp("DP_USB_90"), "", pair_z(W_P90, G_P90, 9.0), "90 ohm pair, PLAN 2"),
    # ------------------------------------------------------------ layers, PLAN 5. L1 is always open for the breakout
    ("ADQ_Lay_Byte0_CK", "layers", f"{nc('GRP_BYTE0')} Or {nets('DDR_CK_P', 'DDR_CK_N')}", "", {"off": ["L2", "L4", "L5", "L6"]}, "Byte 0 and CK on L3"),
    ("ADQ_Lay_Byte1", "layers", nc("GRP_BYTE1"), "", {"off": ["L2", "L3", "L4", "L5"]}, "Byte 1 on L6"),
    ("ADQ_Lay_Outer", "layers", nc("ADC_LVDS", "FAST_SE", "ETH_MDI"), "", {"off": ["L2", "L3", "L4", "L5"]}, "ADC data, flash and MDI on L1 and L6"),
    ("ADQ_Lay_RGMII", "layers", nets(*sorted(n for n in NET if n.startswith(("RGMII_", "PHY_RX")))), "", {"off": ["L2", "L4", "L5", "L6"]},
     "RGMII on L1 and L3, PLAN 4"),
    ("ADQ_Lay_Top", "layers", f"{nc('USB_90', 'GRP_ADC_CLK')} Or {nets(*[f'ETH_MDI{k}_{s}' for k in (0, 1, 3) for s in 'PN'])}", "",
     {"off": ["L2", "L3", "L4", "L5", "L6"]}, "USB, ADC clock and MDI pairs 0, 1 and 3 on L1 only"),
    ("ADQ_Lay_Cutout", "layers", "IsRegion", "", {"off": []}, "Openings in the ground pours are not signals"),
    # ------------------------------------------------------------ board edge
    ("ADQ_Edge", "outline", "Not (OnLayer('Top Overlay') Or OnLayer('Bottom Overlay'))", "", {"gap": 0.30}, "Copper to the edge, PLAN 5"),
    # REVIEW 5: parts 2.5 from the edge. Altium's edge rule sees copper and not courtyards, so this holds the pads and
    # the floorplan tool holds the bodies
    ("ADQ_Edge_Parts", "outline", "IsPad", "", {"gap": 2.50}, "Pads of all parts but the edge connectors"),
    ("ADQ_Edge_Conn", "outline", f"IsPad And ({comps('J101', 'J701')} Or (AsMM(HoleSize) > 3.1))", "", {"gap": 0.30}, "Edge connectors and M3 holes"),
    ("ADQ_Edge_SMA", "outline", f"IsPad And {comps('J501', 'J502')}", "", {"gap": 0.0}, "The SMA pads start at the board edge"),
    # ------------------------------------------------------------ length
    ("ADQ_Pref_Match_Byte0", "matched", nc("GRP_BYTE0"), "", {"tol": group_tol("GRP_BYTE0", 5, PS_L3), "halves": 0}, "Coarse, 5 ps target plus package spread on L3"),
    ("ADQ_Pref_Match_Byte1", "matched", nc("GRP_BYTE1"), "", {"tol": group_tol("GRP_BYTE1", 5, PS_OUTER), "halves": 0}, "Coarse, 5 ps target plus package spread on L6"),
    ("ADQ_Pref_Match_ADC", "matched", nc("ADC_LVDS"), "", {"tol": group_tol("ADC_LVDS", 30, PS_OUTER), "halves": 0}, "Coarse, 30 ps target plus package spread"),
    ("ADQ_Pref_Match_RGMII_TX", "matched", nc("GRP_RGMII_TX"), "", {"tol": group_tol("GRP_RGMII_TX", 10, PS_OUTER), "halves": 0}, "Coarse, 10 ps target plus package spread"),
    # address lines run on to VTT behind U401 and RGMII receive passes a resistor, so Altium's net length says nothing there
    *[(f"ADQ_Match_{c[3:]}", "matched", dp(c), "", {"tol": pair_tol(c, ps), "halves": 1}, f"Halves of a pair, {ps} ps accepted plus package skew")
      for c, ps in (("DP_DDR_DIFF", 5), ("DP_CLK_DIFF", 5), ("DP_ADC_LVDS", 10), ("DP_ETH_MDI", 10))],
    ("ADQ_Match_USB_90", "matched", dp("DP_USB_90"), "", {"tol": 1.27, "halves": 1}, "Halves of the USB pair, PLAN 5"),
    ("ADQ_Len_CCLK", "length", nets("CCLK"), "", {"min": 0.0, "max": 40.0}, "PLAN 5"),
    ("ADQ_Len_Summing", "length", nets("CH1_SJP", "CH1_SJN", "CH2_SJP", "CH2_SJN"), "", {"min": 0.0, "max": 5.0}, "Summing junctions, PLAN 5"),
]


# ------------------------------------------------------------------------------------------------ flat form
def flat(kind, v):
    """The values of a rule as the list of numbers that stands in rules.txt, in the order the scripts use."""
    if kind == "width":
        return [x for l in LAYERS for x in v["layers"][l]]
    if kind == "diffpair":
        return [x for l in LAYERS for x in v["layers"][l]] + [v["uncoupled"]]
    if kind == "via":
        return [*v["hole"], *v["dia"]]
    if kind == "layers":
        return [0 if l in v["off"] else 1 for l in LAYERS]
    if kind == "polyconnect":
        return [1, 0, 0, 0] if v["style"] == "direct" else [0, v["conductor"], v["gap"], v["entries"]]
    return [v[k] for k in {"clearance": ("gap",), "hole": ("min", "max"), "h2h": ("gap",), "mask": ("expansion",), "paste": ("expansion",),
                           "sliver": ("gap",), "silkmask": ("gap",), "silksilk": ("gap",), "component": ("gap", "vgap"), "annular": ("min",),
                           "outline": ("gap",), "matched": ("tol", "halves"), "length": ("min", "max")}[kind]]


def is_pref(name):
    return name.startswith("ADQ_Pref_")


def check_names():
    names = [r[0] for r in RULES]
    if len(set(names)) != len(names):
        raise SystemExit("two rules have the same name")
    for n in names + list(ROOMS):
        if not n.startswith("ADQ_"):
            raise SystemExit(f"{n} lacks the prefix ADQ_")
    for r in RULES:
        for t in (r[0], r[2], r[3], r[5]):
            if "|" in t or '"' in t or not t.isascii():
                raise SystemExit(f"{r[0]}: a field holds a character the data file cannot carry")
        for t in (r[2], r[3]):
            if t.count("(") != t.count(")") or t.count("'") % 2:
                raise SystemExit(f"{r[0]}: unbalanced scope {t}")


# ------------------------------------------------------------------------------------------------ writers
def write(name, lines):
    OUT.mkdir(exist_ok=True)
    (OUT / name).write_text("\n".join(lines) + "\n", encoding="ascii")


def make_classes():
    """kind|name|members separated by blanks. N is a class of nets, P a class of pairs."""
    L = [f"N|{n}|{' '.join(dict.fromkeys(m))}" for n, m in CLASSES.items()]
    L += [f"P|{n}|{' '.join(m)}" for n, m in PAIR_CLASSES.items()]
    write("classes.txt", L)
    return len(CLASSES), len(PAIR_CLASSES)


def make_pairs():
    write("pairs.txt", [f"{p['pair']}|{p['positive_net']}|{p['negative_net']}" for p in PAIRS])
    return len(PAIRS)


def make_rooms():
    write("rooms.txt", [f"{n}|{r[0]}|" + "|".join(f"{v:.3f}" for v in r[1:]) for n, r in ROOMS.items()])
    return len(ROOMS)


def make_rules():
    """D is an edit of a default rule, R a project rule: type|name|kind|scope 1|scope 2|comment|values"""
    num = lambda v: " ".join(f"{x:.4f}".rstrip("0").rstrip(".") for x in v).replace(" ", "|")
    L = [f"D|{n}|{k}|All|All||{num(flat(k, v))}" for n, k, v in DEFAULTS]
    L += [f"R|{n}|{k}|{a}|{b or 'All'}|{c}|{num(flat(k, v))}" for n, k, a, b, v, c in RULES]
    write("rules.txt", L)
    return len(DEFAULTS), len(RULES)


def main():
    check_names()
    c, p = make_classes()
    n = make_pairs()
    m = make_rooms()
    d, r = make_rules()
    kinds = {}
    for x in RULES:
        kinds[x[1]] = kinds.get(x[1], 0) + 1
    print(f"{c} net classes, {p} classes of pairs, {n} pairs, {m} rooms, {d} default rules edited, {r} project rules")
    print("  " + ", ".join(f"{k} {v}" for k, v in kinds.items()) + f". Guidance rules {sum(is_pref(x[0]) for x in RULES)}")
    for name, q in ROOMS.items():
        print(f"  {name}  x {q[1]} to {q[3]}, y {q[2]} to {q[4]}")


if __name__ == "__main__":
    main()
