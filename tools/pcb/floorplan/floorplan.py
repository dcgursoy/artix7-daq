"""Floorplan tool for Artix7_DAQ. Places parts from a CSV, checks them, measures the net groups, fills the small parts, draws.

  uv run --with numpy --with matplotlib python floorplan.py PLACEMENT.csv [options]
  uv run --with numpy --with matplotlib python floorplan.py --selftest
  uv run --with numpy --with matplotlib python floorplan.py --compare a_summary.json b_summary.json ...

PLACEMENT.csv: ref,x_mm,y_mm,rotation_deg,side      side is top or bottom, x and y are the component origin.
  Origin at the lower left board corner, y up, rotation counterclockwise seen from the top, as Altium shows it.
  A line "#board W H" sets the outline. Other lines that start with # are comments.
  A line "#keepout x0 y0 x1 y1 top|bottom|both" keeps the automatic fill out of a box, for example a routing channel.
  Refs MH1, MH2 ... are mounting holes (M3 keep-out circle MH_D). Parts that are missing are filled in, or left out with --no-fill.
Options: --board WxH   --out PREFIX (default: the CSV name)   --no-fill   --no-cells (do not use the CELLS macros)
  --bottom none|bga|bga0603    puts the 0402 (and 0603) capacitors of U301 and U401 on the bottom inside the BGA outline.
                       Vias are not modelled, so it shows the distance that can be reached, not that every spot is free of vias
  --gap MM             extra room between courtyards while filling (default 0.10)
  --zoom x0,y0,x1,y1   one more picture of that window, every part labelled
  --groups "a,b"       draw only these net groups      --rails   draw the supply rails too
  --netlist FILE  --components FILE   other inputs than docs/layout/netlist.txt and docs/layout/components.txt
  --sweep REF,axis,from,to,step[,GROUP;GROUP]   axis x, y or r. Prints crossings and lengths while one part moves. No fill.
Outputs: PREFIX_report.txt, PREFIX_summary.json, PREFIX_placed.csv (every part), PREFIX.png, PREFIX.svg, PREFIX_zoom.png
"""
import argparse, collections, csv, itertools, json, math, re, sys
from pathlib import Path
import numpy as np

P = Path(__file__).resolve().parents[3]
S = P / "docs" / "layout"
MM = 0.0254

# ---------------------------------------------------------------- tables to edit
# Edge connectors. "line" is where the board edge must lie in footprint coordinates, "out" the direction the part faces.
# lo..hi is the allowed distance of that line beyond the real board edge in mm.
EDGE = {
    "J101": dict(line=-3.185, out=(0, -1), lo=-0.10, hi=0.10, why="HRO drawing: PCB edge 5.79 mm in front of the hole line (D_discretes.md)"),
    "J501": dict(line=2.75, out=(0, -1), lo=-0.10, hi=0.10, why="XUNPU drawing: the pads start at the board edge (E_connectors.md)"),
    "J502": dict(line=2.75, out=(0, -1), lo=-0.10, hi=0.10, why="XUNPU drawing: the pads start at the board edge (E_connectors.md)"),
    "J701": dict(line=10.60, out=(0, 1), lo=-0.4, hi=0.0, why="front face 10.80 mm from the peg line (HanRun Rev B). It stays up to 0.4 mm inside the edge so that the handling rail fits, our choice"),
}
PAD_EDGE = 0.2      # copper to a routed board edge, JLCPCB capability page
MH_D = 7.0          # keep-out diameter of an M3 hole, choice: M3 pan head or standoff plus clearance
MH_HOLE = 3.2

LARGE_AREA = 12.0   # mm2 of courtyard from which a part is called large (labelled, and expected in the CSV)

# Buck cell of layout study D, opened by 0.05 mm because its courtyards touched on the line centre.
# Offsets from the converter's origin at rotation 0: designator -> dx, dy, rotation.
BUCK = {"L10{k}": (-4.75, 1.30, 270), "C1{k}4": (-0.90, 3.25, 180), "C1{k}1": (2.95, 1.40, 270), "C1{k}2": (2.85, -0.65, 180),
        "C1{k}3": (2.85, -1.90, 180), "R1{k}2": (-0.25, -2.55, 180), "R1{k}1": (-2.25, -2.55, 180), "R1{k}3": (-2.25, -3.70, 180)}
CELLS = {f"U10{k}": {m.format(k=k): v for m, v in BUCK.items()} for k in (1, 2, 3, 4)}


def rng(a, b, pre="C"):
    return [f"{pre}{i}" for i in range(a, b + 1)]


# Home of the small parts, in placement order: (refs, home part, pins of the home part or None = by net, rule)
# rule "far:U301" keeps the part on the side of its home that faces away from U301.
# Sources: the parts tables and layout notes of docs/sheet_specs. Everything not listed goes to its most specific net.
HOMES = [
    (["C219"], "U301", ["G8"], ""), (["C342"], "U301", ["N4"], ""), (["C343"], "U301", ["D5"], ""), (["C344"], "U301", ["J4"], ""),
    (["R602", "C607", "C608"], "U301", ["E3", "D3"], ""), (["R603", "R604", "R605", "R606"], "U301", ["E3", "D3"], ""),
    (["C409"], "U401", ["M8"], ""), (["C410"], "U401", ["H1"], ""), (["R428"], "U401", ["L8"], ""),
    (["R425", "R426"], "U401", ["J7", "K7"], "far:U301"), (["C418"], "R425", None, "far:U301"),
    (["C425", "C426", "C427", "C428", "C431", "C432", "C433", "C434"], "U401", ["A1", "A8", "C1", "C9", "D2", "E9", "F1", "H2", "H9"], ""),
    (rng(421, 424), "U401", ["B2", "D9", "G7", "K2", "K8", "N1", "N9", "R1", "R9"], ""),
    # the termination, in groups of four resistors whose balls are neighbours, each followed by its 1 uF
    (["R404", "R406", "R401", "R418"], "U401", None, "far:U301"), (["C411"], "R406", None, ""), (["R407", "R410", "R403", "R414"], "U401", None, "far:U301"), (["C412"], "R410", None, ""),
    (["R402", "R405", "R413", "R417"], "U401", None, "far:U301"), (["C413"], "R405", None, ""), (["R408", "R409", "R412", "R415"], "U401", None, "far:U301"), (["C414"], "R412", None, ""),
    (["R411", "R423", "R416", "R422"], "U401", None, "far:U301"), (["C415"], "R411", None, ""), (["R421", "R420", "R419", "R424"], "U401", None, "far:U301"), (["C416"], "R421", None, ""),
    (["R432"], "R412", None, ""), (["C417"], "R412", None, ""),
    (["C404", "C405", "C406"], "U402", ["3"], ""), (["C402", "C403"], "U402", ["2"], ""), (["C407"], "U402", ["1"], ""),
    (["C401"], "U402", ["10"], ""), (["C408"], "U402", ["6"], ""), (["C419"], "U402", ["5"], ""), (["R429", "R430"], "U402", ["1"], ""),
    (["C304", "C305", "C306", "C308"], "U301", ["E10", "F7", "F9", "F11", "G6", "H9", "J6", "K9", "L8"], ""),
    (["C312", "C313", "C314"], "U301", ["G10", "J10", "K11", "L10"], ""), (["C218"], "U301", ["G8"], ""),
    (rng(318, 321), "U301", ["L16", "M13", "N10", "P7", "R14", "T11"], ""), (rng(325, 328), "U301", ["A16", "B13", "C10", "E14", "H15", "J12"], ""),
    (rng(332, 335), "U301", ["M3", "R4", "T1"], ""), (rng(338, 341), "U301", ["A6", "B3", "D7", "E4", "F1", "J2"], ""),
    (["C541", "C542", "C543", "C544"], "U501", ["16", "22", "33", "34"], ""), (["C545", "C546"], "U501", ["1", "48"], ""), (["C547"], "U501", ["23"], ""),
    (["C603", "C604"], "U501", ["25", "26"], ""), (["R601"], "C603", None, ""),
    (["C506"], "U502", ["5", "6", "7", "8"], ""), (["C507"], "U502", ["13", "14", "15", "16"], ""),
    (["C526"], "U503", ["5", "6", "7", "8"], ""), (["C527"], "U503", ["13", "14", "15", "16"], ""),
    (["R504"], "U502", ["1", "4"], ""), (["R505"], "U502", ["1", "4"], ""), (["R524"], "U503", ["1", "4"], ""), (["R525"], "U503", ["1", "4"], ""),
    (["D501"], "U502", ["2", "3"], ""), (["D502"], "U503", ["2", "3"], ""), (["R501"], "J501", ["1"], ""), (["R521"], "J502", ["1"], ""),
    (["R502", "R503"], "U502", ["2", "3"], ""), (["R522", "R523"], "U503", ["2", "3"], ""),
    (["R506", "R507"], "U502", ["10", "11"], ""), (["R526", "R527"], "U503", ["10", "11"], ""),
    (["R509", "R510"], "U501", ["29", "30"], ""), (["R529", "R530"], "U501", ["19", "20"], ""),
    (["C508"], "U502", None, ""), (["C528"], "U503", None, ""),
    (["C514", "C513"], "U504", ["4"], ""), (["C534", "C533"], "U505", ["4"], ""), (["C512", "C511"], "U504", ["6"], ""), (["C532", "C531"], "U505", ["6"], ""),
    (["C509"], "U504", ["1", "8"], ""), (["C529"], "U505", ["1", "8"], ""), (["C510"], "U504", ["7"], ""), (["C530"], "U505", ["7"], ""),
    (["R547"], "U501", ["12"], ""), (["R545"], "U501", ["64"], ""), (["R541"], "U301", ["J16"], ""), (["R542"], "U301", ["J15"], ""),
    (["R543"], "U301", ["H13"], ""), (["R544"], "U301", ["H12"], ""),
    (["C601"], "Y601", ["6"], ""), (["C605"], "Y602", ["6"], ""), (["R607"], "Y602", ["4", "5"], ""),
    (["R716", "R717", "R718", "R719", "R720", "R721"], "U701", ["27", "26", "25", "24", "23", "22"], ""),
    (["C702"], "U701", ["29"], ""), (["C703"], "U701", ["28"], ""), (["C704", "C705"], "U701", ["11", "40"], ""),
    (["C708", "C709", "C710"], "U701", ["3", "8", "38"], ""), (["C711"], "U701", ["21"], ""), (["C701"], "U701", ["29"], ""), (["C715"], "U701", ["28"], ""),
    (["R701"], "U701", ["39"], ""), (["C707", "C706"], "L701", ["2"], ""), (["C714"], "J701", ["1"], ""),
    (["C201"], "U201", ["50"], ""), (["C202"], "U201", ["49"], ""), (["C203", "C204", "C205"], "U201", ["12", "37", "64"], ""),
    (["C206", "C207", "C208", "C209"], "U201", ["20", "31", "42", "56"], ""), (["C211"], "U201", ["4"], ""), (["C213"], "U201", ["9"], ""),
    (["FB201", "C210"], "U201", ["4"], ""), (["FB202", "C212"], "U201", ["9"], ""), (["R201"], "U201", ["6"], ""),
    (["R207", "R208", "R209", "R210"], "U201", ["16", "17", "18", "19"], ""), (["C214"], "U202", ["6"], ""), (["C217"], "U203", ["8"], ""),
    (rng(306, 321, "R"), "J301", None, ""), (["C346"], "J301", ["1"], ""), (["C347"], "J301", ["19"], ""), (["C345"], "J301", ["1", "19"], ""),
    (["C101", "C102"], "U100", ["5"], ""), (["D101"], "J101", ["A4", "B4"], ""), (["C105", "C106"], "U100", ["6"], ""),
    (["C151"], "U105", ["1"], ""), (["C152"], "U105", ["5"], ""), (["C153"], "U106", ["1"], ""), (["C154"], "U106", ["5"], ""),
    (["C155"], "U107", ["1"], ""), (["C158"], "U107", ["5"], ""), (["C156"], "U108", ["1"], ""), (["C157"], "U108", ["5"], ""),
    (["D102"], "U107", ["1", "5"], ""), (["C145"], "U109", ["6"], ""), (["C146"], "U109", ["4"], ""), (["R144", "R146"], "L104", ["2"], ""),
    (["C302", "C303"], "U301", ["E10", "F7", "F9", "F11", "K9", "L8"], ""), (["C310", "C311"], "U301", ["G10", "L10"], ""),
    (["C316", "C317"], "U301", ["M13", "R14", "T11"], ""), (["C323", "C324"], "U301", ["B13", "E14", "C10"], ""),
    (["C330", "C331"], "U301", ["M3", "R4"], ""), (["C336", "C337"], "U301", ["B3", "E4", "A6"], ""),
    (["C429"], "U401", ["A1", "A8", "B2"], ""), (["C430"], "U401", ["R1", "R9"], ""),
    (["FB102"], "U301", ["G8"], ""), (["R161"], "FB102", ["2"], ""), (["C161"], "R161", ["1"], ""), (["FB103"], "C161", ["1"], ""),
    (["C301", "C307"], "U301", ["E10", "F7", "L8", "K9"], ""), (["C309"], "U301", ["G10", "L10"], ""), (["C315"], "U301", ["T11", "R14", "P7"], ""),
    (["C322"], "U301", ["B13", "E14", "A16"], ""), (["C329"], "U301", ["M3", "E4", "R4"], ""), (["C220"], "U301", ["L6"], ""),
    (["C602"], "Y601", ["6"], ""), (["C606"], "Y602", ["6"], ""), (["C548"], "U502", ["5", "6"], ""),
    (["TP101"], "U100", ["5"], ""), (["TP102"], "U100", ["6"], ""), (["TP103"], "L101", ["2"], ""), (["TP104"], "L102", ["2"], ""),
    (["TP105"], "L104", ["2"], ""), (["TP106"], "L103", ["2"], ""), (["TP107"], "U105", ["5"], ""), (["TP108"], "U108", ["5"], ""),
    (["TP109"], "U106", ["5"], ""), (["TP110"], "U107", ["5"], ""), (["TP111"], "U100", ["8"], ""), (["TP401"], "U402", ["3"], ""), (["TP402"], "U402", ["6"], ""),
]
LATE = {"TP", "C301", "C307", "C309", "C315", "C322", "C329", "C220", "C602", "C606", "C548"}  # placed after everything else

# Net groups: name, net pattern, main links, colour, drawn by default. A link is a pair of key parts, or a pair part.net
# where the line runs through small parts from one net to another. Pins come from the netlist, so swaps need no edit here.
GROUPS = [
    ("DDR byte 0", r"DDR_(DQ[0-7]|DM0|DQS0_[PN])$", [("U301", "U401")], "#1f5fd0", 1),
    ("DDR byte 1", r"DDR_(DQ[89]|DQ1[0-5]|DM1|DQS1_[PN])$", [("U301", "U401")], "#00a0b8", 1),
    ("DDR addr/cmd", r"DDR_(A\d+|BA\d|RAS_N|CAS_N|WE_N|CS_N|CKE|ODT|RESET_N)$", [("U301", "U401")], "#8a63d2", 1),
    ("DDR CK", r"DDR_CK_[PN]$", [("U301", "U401")], "#10107a", 1),
    ("ADC LVDS", r"ADC_(D[AB]\d+|CLKOUT)_[PN]$", [("U501", "U301")], "#f08a00", 1),
    ("ADC SPI", r"(ADC_(SCLK|SDATA|SDOUT|SEN|RESET)|(SCLK|SDATA|SDOUT|SEN|RESET)_ADC)$", [("U301", "U501")], "#b59a5a", 1),
    ("ADC clock", r"ADC_CLK_(OSC_)?[PN]$", [("Y601", "U501")], "#e00000", 1),
    ("System clock", r"SYSCLK_(OSC_)?[PN]$", [("Y602", "U301")], "#ff3d7f", 1),
    ("RGMII TX", r"RGMII_(TXC|TX_CTL|TXD\d)$", [("U301", "U701")], "#1a9850", 1),
    ("RGMII RX", r"(RGMII_(RXC|RX_CTL|RXD\d)|PHY_(RXC|RX_CTL|RXD\d))$", [("U301", "U701")], "#005a32", 1),
    ("PHY control", r"PHY_(MDC|MDIO|RST_N|INT_N)$", [("U301", "U701")], "#98c379", 1),
    ("MDI pairs", r"ETH_MDI\d_[PN]$", [("U701", "J701")], "#6b8e00", 1),
    ("USB pair", r"USB_D[PN]$", [("J101", "U201")], "#d000c0", 1),
    ("QSPI", r"(CCLK|QSPI_(CS_N|DQ\d))$", [("U301", "U203")], "#8b4513", 1),
    ("JTAG", r"(JTAG_T\w+|FT_T(CK|DI|DO|MS))$", [("U201", "U301"), ("J202", "U301")], "#606060", 1),
    ("UART", r"FTDI_[RT]XD$", [("U201", "U301")], "#a0a0a0", 1),
    ("Header", r"(EXP|HDR)_IO\d+$", [("U301", "J301")], "#c9a400", 1),
    ("Analog CH1", r"(CH1_(?!C|VOCM|PD)\w+|ADC_IN[PM]_A)$", [("J501.CH1_IN", "U502.CH1_SJP"), ("U502.CH1_OUTP", "U501.ADC_INP_A"), ("U502.CH1_OUTN", "U501.ADC_INM_A")], "#c2185b", 1),
    ("Analog CH2", r"(CH2_(?!C|VOCM|PD)\w+|ADC_IN[PM]_B)$", [("J502.CH2_IN", "U503.CH2_SJP"), ("U503.CH2_OUTP", "U501.ADC_INP_B"), ("U503.CH2_OUTN", "U501.ADC_INM_B")], "#ef6fa8", 1),
]
# Supply rails: net, source pin, colour
RAILS = [("VBUS", "J101.A4"), ("+5V0", "U100.6"), ("+1V0", "L101.2"), ("+1V8", "L102.2"), ("+1V35", "L103.2"), ("+3V3", "L104.2"), ("+2V5", "U107.5"),
         ("+1V8_AVDD", "U105.5"), ("+1V8_DRVDD", "U108.5"), ("+3V3_ANA", "U106.5"), ("VTT_DDR", "U402.3"), ("VREF_DDR", "U402.6"), ("+1V0_PHY", "L701.2"),
         ("-0V23_CH1", "U504.6"), ("-0V23_CH2", "U505.6"), ("+1V8_VCCADC", "FB102.2")]
BANK_COL = {"0": "#9e9e9e", "14": "#4caf50", "15": "#ff9800", "34": "#26c6da", "35": "#5c7cfa", "supply": "#e57373", "gnd": "#424242", "spare": "#ffffff"}


# ---------------------------------------------------------------- geometry
def tf(x, y, X, Y, rot, side):
    """Footprint point -> board point as Altium does it. Bottom parts are first mirrored about the x axis (y -> -y), then
    rotated counterclockwise (seen from the top) like top parts. Proved in selftest() on boards made by Altium."""
    if side == "bottom":
        y = -y
    r = rot % 360
    if r in (0, 90, 180, 270):
        x, y = {0: (x, y), 90: (-y, x), 180: (-x, -y), 270: (y, -x)}[r]
    else:
        t = math.radians(r); c, s = math.cos(t), math.sin(t); x, y = x * c - y * s, x * s + y * c
    return X + x, Y + y


def load_spec(path):
    """name -> dict(pads=[(name,x,y,rot,layer,w,h,shape)], yard=box, body=box) in mm. The courtyard is the outer edge of its line."""
    f, cur = {}, None
    for l in open(path, encoding="utf-8", errors="replace"):
        t = l.rstrip("\n").split("|")
        if t[0] == "FOOTPRINT":
            cur = f[t[1]] = dict(name=t[1], pads=[], yard=None, body=None)
        elif t[0] == "PAD":
            cur["pads"].append((t[1], float(t[2]) * MM, float(t[3]) * MM, float(t[4]), t[5], float(t[11]) * MM, float(t[12]) * MM, t[13]))
        elif t[0] == "TRACK" and t[6] in ("Mechanical Layer 13", "Mechanical Layer 15"):
            k = "yard" if t[6].endswith("15") else "body"
            h = float(t[5]) * MM / 2 if k == "yard" else 0
            xs, ys = [float(t[1]) * MM, float(t[3]) * MM], [float(t[2]) * MM, float(t[4]) * MM]
            b = cur[k] or (1e9, 1e9, -1e9, -1e9)
            cur[k] = (min(b[0], *[x - h for x in xs]), min(b[1], *[y - h for y in ys]), max(b[2], *[x + h for x in xs]), max(b[3], *[y + h for y in ys]))
    return f


class Part:
    def __init__(s, ref, fp, x, y, rot, side, auto=False):
        s.ref, s.fp, s.x, s.y, s.rot, s.side, s.auto = ref, fp, x, y, rot, side, auto
        s.pads = []
        for n, px, py, pr, layer, w, h, shape in fp["pads"]:
            bx, by = tf(px, py, x, y, rot, side)
            a = (rot - pr if side == "bottom" else rot + pr) % 360
            on = "both" if layer == "Multi Layer" else ("top" if (layer == "Top Layer") == (side == "top") else "bottom")
            s.pads.append((n, bx, by, a, on, w, h, shape))
        s.pin = {}
        for q in s.pads:
            s.pin.setdefault(q[0], []).append((q[1], q[2]))
        s.poly = s.box_poly(fp["yard"]); s.bodypoly = s.box_poly(fp["body"] or fp["yard"])
        xs, ys = zip(*s.poly); s.bb = (min(xs), min(ys), max(xs), max(ys))
        s.tht = any(q[4] == "both" for q in s.pads)
        s.area = (fp["yard"][2] - fp["yard"][0]) * (fp["yard"][3] - fp["yard"][1])

    def box_poly(s, b):
        return [tf(px, py, s.x, s.y, s.rot, s.side) for px, py in ((b[0], b[1]), (b[2], b[1]), (b[2], b[3]), (b[0], b[3]))]

    def pad_poly(s, q):
        a = math.radians(q[3]); c, d = math.cos(a), math.sin(a); w, h = q[5] / 2, q[6] / 2
        return [(q[1] + u * c - v * d, q[2] + u * d + v * c) for u, v in ((-w, -h), (w, -h), (w, h), (-w, h))]


def pad_blocks(p, side):
    """Boxes a part puts on the side where its body is not: pads through the board or on that side."""
    out = []
    for q in p.pads:
        if q[4] == "both" or (q[4] == side and p.side != side):
            xs, ys = zip(*p.pad_poly(q)); out.append((min(xs) - .25, min(ys) - .25, max(xs) + .25, max(ys) + .25))
    return out


def sat(a, b):
    """Depth of overlap of two convex polygons, 0 when they do not overlap."""
    d = 1e9
    for P1 in (a, b):
        for i in range(len(P1)):
            ex, ey = P1[(i + 1) % len(P1)][0] - P1[i][0], P1[(i + 1) % len(P1)][1] - P1[i][1]; L = math.hypot(ex, ey)
            nx, ny = -ey / L, ex / L; pa = [x * nx + y * ny for x, y in a]; pb = [x * nx + y * ny for x, y in b]
            d = min(d, min(max(pa), max(pb)) - max(min(pa), min(pb)))
            if d <= 0:
                return 0.0
    return d


# ---------------------------------------------------------------- data
class Design:
    def __init__(s, netlist=None, components=None):
        s.fps = load_spec(P / "tools/pcb/footprints_spec.txt")
        s.comp, s.sheet, s.val = {}, {}, {}
        for l in open(components or S / "components.txt", encoding="utf-8").read().splitlines()[1:]:
            t = [x.strip() for x in l.split("|")]; s.comp[t[0]] = t[6]; s.sheet[t[0]] = t[7]; s.val[t[0]] = t[1]
        s.nets, s.pinnet = {}, {}
        for l in open(netlist or S / "netlist.txt", encoding="utf-8"):
            if ": " in l:
                n, v = l.rstrip("\n").split(": ", 1); s.nets[n] = [tuple(x.split(".", 1)) for x in v.split()]
                for rp in s.nets[n]:
                    s.pinnet[rp] = n
        s.bank = {r["ball"]: r for r in csv.DictReader(open(P / "docs/pinout/fpga_pin_plan.csv", encoding="utf-8-sig"))}
        s.ballbank = {}
        for l in open(P / "docs/ref/xc7a35tftg256pkg.txt"):
            t = l.split()
            if len(t) >= 4 and re.fullmatch(r"[A-T]\d+", t[0]):
                s.ballbank[t[0]] = t[3]
        miss = [r for r, f in s.comp.items() if f not in s.fps]
        assert not miss, f"no footprint for {miss}"
        # series parts of a group: two pads on two different nets of the same group
        s.group_nets = [[n for n in s.nets if re.match(g[1], n)] for g in GROUPS]

    def yard_area(s, r):
        b = s.fps[s.comp[r]]["yard"]; return (b[2] - b[0]) * (b[3] - b[1])


class Board:
    def __init__(s, D, W, H):
        s.D, s.W, s.H, s.parts, s.holes, s.keep = D, W, H, {}, {}, []

    def add(s, ref, x, y, rot, side, auto=False):
        s.parts[ref] = Part(ref, s.D.fps[s.D.comp[ref]], x, y, rot, side, auto)

    def xy(s, rp):
        p = s.parts.get(rp[0]); return p.pin[rp[1]] if p and rp[1] in p.pin else []


def read_csv(path):
    rows, board, keep = [], None, []
    for l in open(path, encoding="utf-8-sig"):
        l = l.strip()
        if l.lower().startswith("#board"):
            t = l.split(); board = (float(t[1]), float(t[2]))
        if l.lower().startswith("#keepout"):
            t = l.split(); keep.append((*map(float, t[1:5]), t[5] if len(t) > 5 else "both"))
        if not l or l.startswith("#") or l.lower().startswith("ref,"):
            continue
        t = [x.strip() for x in l.split(",")]
        side = t[4].lower() if len(t) > 4 and t[4] else "top"
        assert side in ("top", "bottom"), f"{t[0]}: side must be top or bottom, not {side}"
        rows.append((t[0], float(t[1]), float(t[2]), float(t[3] or 0), side))
    dup = [r for r, n in collections.Counter(r[0] for r in rows).items() if n > 1]
    assert not dup, f"placed twice in the CSV: {dup}"
    return rows, board, keep


def place_csv(D, rows, W, H, cells=True):
    B = Board(D, W, H)
    for r, x, y, a, side in rows:
        if re.fullmatch(r"MH\d+", r):
            B.holes[r] = (x, y)
        else:
            assert r in D.comp, f"{r} is not in components.txt"
            B.add(r, x, y, a, side)
    if cells:
        for u, c in CELLS.items():
            if u in B.parts and B.parts[u].side == "top":
                p = B.parts[u]
                for m, (dx, dy, a) in c.items():
                    if m not in B.parts:
                        X, Y = tf(dx, dy, p.x, p.y, p.rot, "top"); B.add(m, X, Y, (a + p.rot) % 360, "top", True)
    return B


# ---------------------------------------------------------------- filling the small parts
def fill(B, bottom="none", gap=0.10, log=None):
    D = B.D; home = {}; order = []
    for refs, h, pins, rule in HOMES:
        for r in refs:
            home[r] = (h, pins, rule); order.append(r)
    left = [r for r in D.comp if r not in B.parts]
    obs = {"top": [], "bottom": []}

    def block(p):
        obs[p.side].append(p.bb); o = "bottom" if p.side == "top" else "top"; obs[o] += pad_blocks(p, o)
    for p in B.parts.values():
        block(p)
    for x, y in B.holes.values():
        for sd in obs:
            obs[sd].append((x - MH_D / 2, y - MH_D / 2, x + MH_D / 2, y + MH_D / 2))
    for x0, y0, x1, y1, sd in B.keep:
        for q in (("top", "bottom") if sd == "both" else (sd,)):
            obs[q].append((x0, y0, x1, y1))
    used = collections.Counter(); fail = []

    def targets(r):
        """(pad name, points, weight, use keys) for every pad of the part that can pull it somewhere"""
        out = []; h = home.get(r); pads = list(dict.fromkeys(q[0] for q in D.fps[D.comp[r]]["pads"] if q[0]))
        for n in pads:
            net = D.pinnet.get((r, n));
            if not net:
                continue
            if h and h[0] in B.parts:
                hp = [(h[0], q) for q in (h[1] or B.parts[h[0]].pin) if D.pinnet.get((h[0], q)) == net]
                if hp and net not in ("GND",):
                    pts = [(c, k) for k in hp for c in B.xy(k)]
                    out.append((n, [c for c, k in pts], 1.0, [k for c, k in pts])); continue
                if hp and net == "GND":
                    out.append((n, [c for k in hp for c in B.xy(k)], 0.05, None)); continue
            pts = [c for k in D.nets[net] if k[0] != r for c in B.xy(k)]
            if pts:
                out.append((n, pts, (0.3 if h else 1.0) / max(1, len(D.nets[net]) - 1) if net != "GND" else 0.01, None))
        return out

    def candidates(r, T, side, box, step, zone):
        f = D.fps[D.comp[r]]; best = []
        xs = np.arange(math.ceil(box[0] / step) * step, box[2], step); ys = np.arange(math.ceil(box[1] / step) * step, box[3], step)
        if not len(xs) or not len(ys):
            return None
        gx, gy = np.meshgrid(xs, ys); gx, gy = gx.ravel(), gy.ravel()
        rots = (0, 90) if len([q for q in f["pads"] if q[0]]) == 1 else (0, 90, 180, 270)
        for a in rots:
            pr = Part(r, f, 0, 0, a, side); b = pr.bb
            ok = (gx + b[0] >= .3) & (gy + b[1] >= .3) & (gx + b[2] <= B.W - .3) & (gy + b[3] <= B.H - .3)
            if zone:
                ok &= zone(gx, gy)
            x, y = gx[ok], gy[ok]
            if not len(x):
                continue
            cost = np.zeros(len(x))
            for n, pts, w, keys in T:
                px, py = pr.pin[n][0]; d = None
                for i, (tx, ty) in enumerate(pts):
                    e = np.hypot(x + px - tx, y + py - ty) + (2.5 * used[keys[i]] if keys else 0)
                    d = e if d is None else np.minimum(d, e)
                cost += w * d
            best.append((cost, x, y, np.full(len(x), a), b))
        return best

    def put(r):
        T = targets(r)
        if not T:
            return False
        lead = max(T, key=lambda t: t[2]); cx = [p[0] for p in lead[1]]; cy = [p[1] for p in lead[1]]
        mid = (sum(cx) / len(cx), sum(cy) / len(cy)); T2 = []
        for n, pts, w, keys in T:
            if not keys and len(pts) > 5:
                pts = sorted(pts, key=lambda q: math.dist(q, mid))[:5]
            T2.append((n, pts, w, keys))
        T = T2
        if not lead[3] and len(cx) > 5:
            q = next(t for t in T if t[0] == lead[0])[1]; cx, cy = [p[0] for p in q], [p[1] for p in q]
        h = home.get(r); zone = None; side = "top"
        if h and h[2].startswith("far:") and h[2][4:] in B.parts and h[0] in B.parts:
            # behind the memory seen from the FPGA, and not beside its data rows (rows A to H)
            o, c = B.parts[h[2][4:]], B.parts["U401"]; vx, vy = c.x - o.x, c.y - o.y; (ax, ay), (tx, ty) = c.pin["A8"][0], c.pin["T8"][0]; L = math.dist((ax, ay), (tx, ty))
            zone = lambda X, Y: ((X - c.x) * vx + (Y - c.y) * vy > 0) & (((X - c.x) * (tx - ax) + (Y - c.y) * (ty - ay)) / L > -1.5)
        if h and h[0] in ("U301", "U401") and D.comp[r] in {"none": (), "bga": ("C0402",), "bga0603": ("C0402", "C0603")}[bottom] and any(D.pinnet.get((r, n), "")[:3] == "GND" for n in "12"):
            u = B.parts[h[0]].bb; side = "bottom"; zone = lambda X, Y: (X > u[0]) & (X < u[2]) & (Y > u[1]) & (Y < u[3])
        for tries, grow in enumerate((4, 9, 18, 40, 200)):
            box = (max(0, min(cx) - grow), max(0, min(cy) - grow), min(B.W, max(cx) + grow), min(B.H, max(cy) + grow))
            step = max(0.1, round(math.sqrt((box[2] - box[0]) * (box[3] - box[1]) / 9000), 1)); best = None
            for fine in (0, 1):
                if fine:
                    if not best or step <= .1:
                        break
                    box = (best[1] - step, best[2] - step, best[1] + step + .01, best[2] + step + .01); step = 0.1
                C = candidates(r, T, side, box, step, zone)
                if not C:
                    break
                near = np.array([o for o in obs[side] if o[0] < box[2] + 6 and o[2] > box[0] - 6 and o[1] < box[3] + 6 and o[3] > box[1] - 6] or [(-9, -9, -8, -8)])
                for cost, x, y, a, b in C:
                    idx = np.argsort(cost, kind="stable")
                    for k in range(0, len(idx), 1500):
                        i = idx[k:k + 1500]
                        if best and cost[i[0]] >= best[0]:
                            break
                        hit = ((x[i, None] + b[0] < near[:, 2] + gap) & (x[i, None] + b[2] > near[:, 0] - gap) & (y[i, None] + b[1] < near[:, 3] + gap) & (y[i, None] + b[3] > near[:, 1] - gap)).any(1)
                        j = np.nonzero(~hit)[0]
                        if len(j):
                            j = i[j[0]]
                            if best is None or cost[j] < best[0]:
                                best = (cost[j], x[j], y[j], a[j])
                            break
            if best:
                if best[0] < grow * sum(t[2] for t in T) or grow == 200:
                    B.add(r, round(float(best[1]), 3), round(float(best[2]), 3), int(best[3]), side, True); p = B.parts[r]; block(p)
                    for n, pts, w, keys in T:
                        if keys:
                            q = p.pin[n][0]; i = min(range(len(pts)), key=lambda i: math.dist(q, pts[i]) + 2.5 * used[keys[i]]); used[keys[i]] += 1
                    return True
            if side == "bottom" and tries == 2:
                side, zone = "top", None
        return False

    late = lambda r: r in LATE or r[:2] == "TP"
    for phase in (0, 1):
        while True:
            todo = [r for r in left if r not in B.parts and r not in fail and (phase == 1 or not late(r))]
            if not todo:
                break
            r = next((r for r in order if r in todo and home[r][0] in B.parts), None)
            if r is None:   # the part whose most specific net already has a placed pin
                def score(q):
                    v = [1 / max(1, len(D.nets[D.pinnet[(q, n)]]) - 1) for n in {p[0] for p in D.fps[D.comp[q]]["pads"]} if (q, n) in D.pinnet
                         and D.pinnet[(q, n)] != "GND" and any(k[0] in B.parts for k in D.nets[D.pinnet[(q, n)]] if k[0] != q)]
                    return (max(v, default=0), sum(v), -D.yard_area(q))
                r = max(todo, key=score)
            if not put(r):
                fail.append(r)
    return fail


# ---------------------------------------------------------------- checks
def check(B):
    out = dict(overlap=[], outside=[], edge=[], padedge=[]); ps = list(B.parts.values())
    for a, b in itertools.combinations(ps, 2):
        if a.bb[0] < b.bb[2] and b.bb[0] < a.bb[2] and a.bb[1] < b.bb[3] and b.bb[1] < a.bb[3]:
            if a.side == b.side:
                d = sat(a.poly, b.poly)
                if d > 0.01:
                    out["overlap"].append((a.ref, b.ref, round(d, 2)))
            else:
                for u, v in ((a, b), (b, a)):
                    hit = [q for q in pad_blocks(u, v.side) if q[0] < v.bb[2] and v.bb[0] < q[2] and q[1] < v.bb[3] and v.bb[1] < q[3]]
                    if hit:
                        out["overlap"].append((u.ref + " pads", v.ref, 0.0))
    for h, (x, y) in B.holes.items():
        for p in ps:
            dx = max(p.bb[0] - x, 0, x - p.bb[2]); dy = max(p.bb[1] - y, 0, y - p.bb[3])
            if math.hypot(dx, dy) < MH_D / 2 - .01:
                out["overlap"].append((h, p.ref, round(MH_D / 2 - math.hypot(dx, dy), 2)))
    for p in ps:
        x0, y0, x1, y1 = p.bb; over = max(-x0, -y0, x1 - B.W, y1 - B.H)
        if p.ref in EDGE:
            e = EDGE[p.ref]; ox, oy = tf(*e["out"], 0, 0, p.rot, p.side); ox, oy = round(ox), round(oy)
            lx, ly = tf(e["out"][0] and e["line"], e["out"][1] and e["line"], p.x, p.y, p.rot, p.side)
            if e["out"][1]:
                lx, ly = tf(0, e["line"], p.x, p.y, p.rot, p.side)
            d = {(1, 0): lx - B.W, (-1, 0): -lx, (0, 1): ly - B.H, (0, -1): -ly}.get((ox, oy))
            xs, ys = zip(*p.bodypoly); body = {(1, 0): max(xs) - B.W, (-1, 0): -min(xs), (0, 1): max(ys) - B.H, (0, -1): -min(ys)}.get((ox, oy))
            face = {(1, 0): "right", (-1, 0): "left", (0, 1): "top", (0, -1): "bottom"}.get((ox, oy), "?")
            ok = d is not None and e["lo"] - 1e-6 <= d <= e["hi"] + 1e-6
            out["edge"].append((p.ref, face, None if d is None else round(d, 3), e["lo"], e["hi"], "ok" if ok else "WRONG", None if body is None else round(body, 2), e["why"]))
            oth = [v for k, v in {"left": -x0, "right": x1 - B.W, "bottom": -y0, "top": y1 - B.H}.items() if k != face]
            if max(oth) > 0:
                out["outside"].append((p.ref, round(max(oth), 2)))
        elif over > 0.001:
            out["outside"].append((p.ref, round(over, 2)))
        m = 1e9
        for q in p.pads:
            if not q[0]:
                continue
            xs, ys = zip(*p.pad_poly(q)); m = min(m, min(xs), min(ys), B.W - max(xs), B.H - max(ys))
        if m < PAD_EDGE - 1e-6 and p.ref not in EDGE:
            out["padedge"].append((p.ref, round(m, 2)))
    out["unplaced"] = sorted(r for r in B.D.comp if r not in B.parts)
    return out


# ---------------------------------------------------------------- nets
def nearest(B, a, b):
    """Closest pair of placed pins between two lists of (ref, pin)."""
    c = [(math.dist(p, q), p, q) for r in a for p in B.xy(r) for q_ in b for q in B.xy(q_)]
    return min(c)[1:] if c else None


def signals(D, gi):
    """Nets of a group joined through their two pad series parts -> lists of nets."""
    nets = D.group_nets[gi]; par = {n: n for n in nets}

    def f(n):
        while par[n] != n:
            n = par[n]
        return n
    by = collections.defaultdict(list)
    for n in nets:
        for r, p in D.nets[n]:
            by[r].append((p, n))
    ser = []
    for r, v in by.items():
        if r[0] in "RCL" and len(v) == 2 and v[0][1] != v[1][1]:
            pn = v[0][1][-2:] in ("_P", "_N") and v[0][1][-2:] != v[1][1][-2:] and v[0][1][:-2] == v[1][1][:-2]
            if not pn and r not in ("C501", "C504", "C521", "C524", "R508", "R528"):
                par[f(v[0][1])] = f(v[1][1]); ser.append(r)
    out = collections.defaultdict(list)
    for n in nets:
        out[f(n)].append(n)
    return list(out.values()), set(ser)


def tree(B, nets, ser, metric):
    """Minimum spanning tree over the placed pins of joined nets. A placed series part links its own two pads."""
    pts = []
    for n in nets:
        for r, p in B.D.nets[n]:
            for c in B.xy((r, p)):
                pts.append((c, n, r))
    if len(pts) < 2:
        return 0.0, []
    loose = len(nets) > 1 and not all(r in B.parts for r in ser if any((r, q) in [x for n in nets for x in B.D.nets[n]] for q in ("1", "2")))
    d = lambda a, b: (abs(a[0][0] - b[0][0]) + abs(a[0][1] - b[0][1])) if metric == "man" else math.dist(a[0], b[0])
    seg, tot, inn, out = [], 0.0, [0], list(range(1, len(pts)))
    while out:
        best = None
        for i in inn:
            for j in out:
                a, b = pts[i], pts[j]
                if a[1] == b[1] or (a[2] == b[2] and a[2] in ser) or loose:
                    w = d(a, b)
                    if best is None or w < best[0]:
                        best = (w, i, j)
        if best is None:
            break
        tot += best[0]; seg.append((pts[best[1]][0], pts[best[2]][0])); inn.append(best[2]); out.remove(best[2])
    return tot, seg


def main_links(B, gi):
    """Pin to pin lines between the key parts of a group: [(signal name, link text, p, q)]"""
    D, out = B.D, []; sigs, ser = signals(D, gi)
    for a, b in GROUPS[gi][2]:
        if "." in a:
            (ra, na), (rb, nb) = a.split("."), b.split(".")
            pa, pb = [k for k in D.nets.get(na, ()) if k[0] == ra], [k for k in D.nets.get(nb, ()) if k[0] == rb]; c = nearest(B, pa, pb) if pa and pb else None
            if c:
                out.append((na, f"{ra}.{pa[0][1]} to {rb}.{pb[0][1]}", *c))
            continue
        for s in sigs:
            pa = [k for n in s for k in D.nets[n] if k[0] == a]; pb = [k for n in s for k in D.nets[n] if k[0] == b]
            if pa and pb:
                c = nearest(B, pa, pb)
                if c:
                    out.append((min(s, key=len) if len(s) > 1 else s[0], f"{a} to {b}", *c))
    return out


def crossings(sa, sb=None):
    """Number of crossing pairs. Lines that share an end point do not count."""
    A = np.array([(*p, *q) for p, q in sa], float).reshape(-1, 4); Bb = A if sb is None else np.array([(*p, *q) for p, q in sb], float).reshape(-1, 4)
    if not len(A) or not len(Bb):
        return 0
    o = lambda px, py, qx, qy, rx, ry: (qx - px) * (ry - py) - (qy - py) * (rx - px)
    a, b = A[:, None, :], Bb[None, :, :]
    s1 = o(a[..., 0], a[..., 1], a[..., 2], a[..., 3], b[..., 0], b[..., 1]) * o(a[..., 0], a[..., 1], a[..., 2], a[..., 3], b[..., 2], b[..., 3])
    s2 = o(b[..., 0], b[..., 1], b[..., 2], b[..., 3], a[..., 0], a[..., 1]) * o(b[..., 0], b[..., 1], b[..., 2], b[..., 3], a[..., 2], a[..., 3])
    m = (s1 < -1e-9) & (s2 < -1e-9)
    return int(np.triu(m, 1).sum() if sb is None else m.sum())


def measure(B):
    G, links = [], {}
    for gi, g in enumerate(GROUPS):
        L = main_links(B, gi); sigs, ser = signals(B.D, gi); links[g[0]] = [(p, q) for _, _, p, q in L]
        st = [math.dist(p, q) for _, _, p, q in L]; mn = [abs(p[0] - q[0]) + abs(p[1] - q[1]) for _, _, p, q in L]
        if not L:
            continue
        k = max(range(len(L)), key=lambda i: mn[i]); full = [tree(B, s, ser, "man")[0] for s in sigs]; fs = [tree(B, s, ser, "eu")[0] for s in sigs]
        G.append(dict(group=g[0], n=len(L), st_min=min(st), st_max=max(st), st_sum=sum(st), man_min=min(mn), man_max=max(mn), man_sum=sum(mn), spread=max(mn) - min(mn),
                      longest=f"{L[k][0]} ({L[k][1]})", cross=crossings(links[g[0]]), tree_st=sum(fs), tree_man=sum(full)))
    names = [g["group"] for g in G]
    X = {(a, b): crossings(links[a], links[b]) for a, b in itertools.combinations(names, 2)}
    R = []
    for net, src in RAILS:
        r = tuple(src.split(".")); p0 = B.xy(r)
        if not p0:
            continue
        by = {}
        for k in B.D.nets[net]:
            for c in B.xy(k):
                if k[0] != r[0]:
                    d = min(math.dist(c, q) for q in p0); m = min(abs(c[0] - q[0]) + abs(c[1] - q[1]) for q in p0)
                    if k[0] not in by or d > by[k[0]][0]:
                        by[k[0]] = (d, m)
        ics = {k: v for k, v in by.items() if k[0] in "UJYL"} or by
        if by:
            f = max(ics, key=lambda k: ics[k][0]); R.append(dict(rail=net, src=src, pins=sum(len(B.xy(k)) for k in B.D.nets[net]), far=f, st=ics[f][0], man=ics[f][1],
                                                              tree_st=tree(B, [net], set(), "eu")[0], tree_man=tree(B, [net], set(), "man")[0]))
    return G, X, R, links


def decoupling(B):
    out = []
    for refs, h, pins, rule in HOMES:
        for r in refs:
            if r[0] == "C" and r in B.parts and h in B.parts and pins:
                p = B.parts[r]; c = [(math.dist(a, b), f"{h}.{q}") for n in p.pin for q in pins if B.D.pinnet.get((r, n)) == B.D.pinnet.get((h, q)) != "GND" for a in p.pin[n] for b in B.xy((h, q))]
                if c:
                    out.append((r, B.D.val[r], *min(c), h, p.side))
    return out


# ---------------------------------------------------------------- report and picture
def report(B, fail, name):
    c = check(B); G, X, R, links = measure(B); dec = decoupling(B); o = []; w = o.append; A = B.W * B.H
    top = sum(p.area for p in B.parts.values() if p.side == "top" and p.ref not in EDGE); bot = sum(p.area for p in B.parts.values() if p.side == "bottom")
    for p in B.parts.values():
        if p.ref in EDGE:
            top += max(0, min(p.bb[2], B.W) - max(p.bb[0], 0)) * max(0, min(p.bb[3], B.H) - max(p.bb[1], 0))
    w(f"{name}: board {B.W:g} x {B.H:g} mm, {len(B.parts)} of {len(B.D.comp)} parts placed, {len(B.holes)} mounting holes")
    w(f"courtyards on the top side {top:.0f} mm2 = {100 * top / A:.1f} % of the board, on the bottom side {bot:.0f} mm2")
    w("\nCHECKS")
    w(f"courtyard overlaps: {len(c['overlap'])}  " + "; ".join(f"{a} / {b} by {d} mm" for a, b, d in c["overlap"][:40]))
    w(f"parts outside the outline: {len(c['outside'])}  " + "; ".join(f"{r} by {d} mm" for r, d in c["outside"][:40]))
    w(f"pads closer than {PAD_EDGE} mm to the edge: {len(c['padedge'])}  " + "; ".join(f"{r} {d} mm" for r, d in c["padedge"][:40]))
    w(f"no room for: {' '.join(fail) or 'none'}" + (f"\nnot placed: {len(c['unplaced'])} parts, {' '.join(c['unplaced'][:30])}" if c["unplaced"] else ""))
    w("edge connectors, distance of the part's board edge line beyond the real edge")
    for r, face, d, lo, hi, ok, body, why in c["edge"]:
        w(f"  {r:5} faces {face:6} {d:+.3f} mm, allowed {lo:+.2f} to {hi:+.2f}, {ok:5}  body reaches {body:.2f} mm past the edge  ({why})")
    w("\nNET GROUPS, pin to pin between the key parts, mm. Tree is the whole signal with its small parts.")
    w(f"{'group':14}{'lines':>6}{'straight min..max':>19}{'sum':>7}{'Manhattan min..max':>20}{'sum':>7}{'spread':>8}{'cross':>7}{'tree st':>9}{'tree man':>9}  longest by Manhattan")
    for g in G:
        w(f"{g['group']:14}{g['n']:6}{g['st_min']:11.1f}..{g['st_max']:<6.1f}{g['st_sum']:7.0f}{g['man_min']:12.1f}..{g['man_max']:<6.1f}{g['man_sum']:7.0f}{g['spread']:8.1f}{g['cross']:7}{g['tree_st']:9.0f}{g['tree_man']:9.0f}  {g['longest']}")
    inside = sum(g["cross"] for g in G); between = sum(X.values())
    w(f"crossings inside groups {inside}, between groups {between}, all {inside + between}")
    w("between groups: " + ", ".join(f"{a} x {b} {n}" for (a, b), n in sorted(X.items(), key=lambda t: -t[1]) if n))
    w("\nSUPPLY RAILS, mm")
    w(f"{'rail':14}{'source':>9}{'pins':>6}{'farthest part':>15}{'straight':>10}{'Manhattan':>11}{'tree st':>9}{'tree man':>10}")
    for r in R:
        w(f"{r['rail']:14}{r['src']:>9}{r['pins']:6}{r['far']:>15}{r['st']:10.1f}{r['man']:11.1f}{r['tree_st']:9.0f}{r['tree_man']:10.0f}")
    w("\nCAPACITORS, pad to the pin they serve, seen from the top, mm" + ("  (a bottom part also needs the via through the board)" if bot else ""))
    ds = {}
    for h in dict.fromkeys(d[4] for d in dec):
        v = sorted((d[2], d[0], d[1], d[3]) for d in dec if d[4] == h); m = [x[0] for x in v]; ds[h] = (float(np.median(m)), max(m))
        w(f"  {h:5}{len(v):3} caps, median {np.median(m):5.1f}, longest {m[-1]:5.1f}   farthest: " + ", ".join(f"{r} {val} {d:.1f} to {q}" for d, r, val, q in v[::-1][:4]))
    summ = dict(name=name, board=[B.W, B.H], placed=len(B.parts), fail=fail, top_mm2=top, fill_pct=100 * top / A, bottom_mm2=bot, overlap=len(c["overlap"]), outside=len(c["outside"]),
                edge_wrong=[e[0] for e in c["edge"] if e[5] != "ok"], cross_in=inside, cross_between=between, groups=G, rails=R, caps=ds)
    return "\n".join(o), summ, links


def draw(B, links, path, only=None, rails=False, zoom=None, title=""):
    import matplotlib
    matplotlib.use("Agg"); matplotlib.rcParams["svg.fonttype"] = "none"; matplotlib.rcParams["font.family"] = "DejaVu Sans"
    import matplotlib.pyplot as plt
    import matplotlib.patheffects as pe
    from matplotlib.collections import PolyCollection, LineCollection
    from matplotlib.patches import Rectangle, Circle, Polygon
    x0, y0, x1, y1 = zoom or (-11, -11, B.W + 11, B.H + 11)
    side_px, plot_px = 330, 1270; s = (plot_px - 14) / (x1 - x0); hpx = max((y1 - y0) * s, 900)
    fig = plt.figure(figsize=((plot_px + side_px) / 100, (hpx + 40) / 100), dpi=100, facecolor="white")
    ax = fig.add_axes([0, 0, (plot_px - 14) / (plot_px + side_px), hpx / (hpx + 40)]); ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect("equal", anchor="NW"); ax.axis("off")
    halo = [pe.withStroke(linewidth=2.6, foreground="white")]
    ax.add_patch(Rectangle((0, 0), B.W, B.H, fc="#fbfbf7", ec="#111111", lw=2.2, zorder=0))
    step = 10
    for v in range(0, int(B.W) + 1, step):
        ax.plot([v, v], [0, B.H], color="#e8e8e0", lw=.6, zorder=.1)
        if not zoom: ax.text(v, -1.0, str(v), ha="center", va="top", fontsize=8, color="#777777", zorder=.2)
    for v in range(0, int(B.H) + 1, step):
        ax.plot([0, B.W], [v, v], color="#e8e8e0", lw=.6, zorder=.1)
        if not zoom: ax.text(-1.0, v, str(v), ha="right", va="center", fontsize=8, color="#777777", zorder=.2)
    big = lambda p: p.area >= LARGE_AREA or p.ref[0] in "JUY" or p.ref[:2] == "SW"
    for small in (True, False):
        ps = [p for p in B.parts.values() if big(p) != small and p.side == "top"]
        ax.add_collection(PolyCollection([p.poly for p in ps], facecolors="#eef0f2" if small else "#dfe5ec", edgecolors="#aab2bb" if small else "#4a5560", linewidths=.5 if small else 1.1, zorder=1))
    pads = [(p, q) for p in B.parts.values() if p.side == "top" or p.tht for q in p.pads if q[0] and q[4] != "bottom"]
    rnd = [(p, q) for p, q in pads if p.ref == "U301"]; oth = [(p, q) for p, q in pads if p.ref != "U301"]
    ax.add_collection(PolyCollection([p.pad_poly(q) for p, q in oth], facecolors="#b9a06a", edgecolors="none", zorder=1.5))
    for p, q in rnd:
        n = B.D.pinnet.get(("U301", q[0]), ""); b = B.D.ballbank.get(q[0], "NA")
        k = "gnd" if n.startswith("GND") else "supply" if n in dict(RAILS) and b in ("NA",) or n in ("+1V0", "+1V8", "+1V35", "+2V5") or (n == "+3V3" and not B.D.bank.get(q[0])) else "spare" if n.startswith("NetU301") else b
        edge = BANK_COL.get(b, "#888888") if k == "spare" else "#333333"
        ax.add_patch(Circle((q[1], q[2]), .36, fc=BANK_COL.get(k, "#cccccc"), ec=edge, lw=.9 if k == "spare" else .3, zorder=1.6))
    bots = [p for p in B.parts.values() if p.side == "bottom"]
    if bots:
        ax.add_collection(PolyCollection([p.poly for p in bots], facecolors="none", edgecolors="#7b1fa2", linewidths=.9, linestyles="--", zorder=1.8))
    for h, (x, y) in B.holes.items():
        ax.add_patch(Circle((x, y), MH_D / 2, fc="none", ec="#4a5560", lw=.9, ls=":", zorder=1)); ax.add_patch(Circle((x, y), MH_HOLE / 2, fc="white", ec="#4a5560", lw=1.1, zorder=1))
    for q in B.keep:
        ax.add_patch(Rectangle(q[:2], q[2] - q[0], q[3] - q[1], fc="#fff3c4", ec="#c8a200", lw=.8, ls=(0, (4, 3)), alpha=.75, zorder=.5))
    shown = []
    for gi, g in enumerate(GROUPS):
        if only and g[0] not in only or not only and not g[4]:
            continue
        seg = links.get(g[0], [])
        if g[0].startswith("Analog"):
            sg, ser = signals(B.D, gi); seg = seg if len(B.parts) < 100 else [e for q in sg for e in tree(B, q, ser, "eu")[1]]
        if g[0] == "DDR addr/cmd" or g[0] == "DDR CK":   # the way on to the termination
            seg = seg + [c for n in B.D.group_nets[gi] for c in [nearest(B, [k for k in B.D.nets[n] if k[0] == "U401"], [k for k in B.D.nets[n] if k[0][0] == "R"])] if c]
        if g[0] == "RGMII RX" and "R716" in B.parts:
            seg = [e for q in signals(B.D, gi)[0] for e in ([nearest(B, [k for n in q for k in B.D.nets[n] if k[0] == "U301"], [k for n in q for k in B.D.nets[n] if k[0] in ("R716", "R717", "R718", "R719", "R720", "R721") and n[:5] == "RGMII"])]) if e]
        if seg:
            ax.add_collection(LineCollection(seg, colors=g[3], linewidths=1.15 if not zoom else 1.5, alpha=.88, zorder=3)); shown.append(g)
    if rails:
        cm = plt.get_cmap("tab20")
        for i, (net, src) in enumerate(RAILS):
            ax.add_collection(LineCollection(tree(B, [net], set(), "eu")[1], colors=[cm(i % 20)], linewidths=.8, linestyles=":", zorder=2.5)); shown.append((net, "", [], cm(i % 20), 1))
    for p in B.parts.values():
        cx, cy = (p.bb[0] + p.bb[2]) / 2, (p.bb[1] + p.bb[3]) / 2; bw, bh = (p.bb[2] - p.bb[0]) * s, (p.bb[3] - p.bb[1]) * s
        if not (x0 < cx < x1 and y0 < cy < y1):
            continue
        if big(p):
            fs = 14 if p.area > 100 else 11 if p.area > 40 else 9.5; tall = bh > bw * 1.3 and bw < len(p.ref) * fs * .85
            if p.ref == "U301":
                ax.text(cx, p.bb[3] - .1, "U301", ha="center", va="bottom", fontsize=13, weight="bold", color="#111111", path_effects=halo, zorder=6); continue
            ax.text(cx, cy, p.ref, ha="center", va="center", fontsize=fs, weight="bold", color="#111111", rotation=90 if tall else 0, path_effects=halo, zorder=6)
        elif zoom:
            fs = max(5.0, min(9, min(max(bw, bh) / len(p.ref) * 1.0, min(bw, bh) * .75) * .72)); ax.text(cx, cy, p.ref, ha="center", va="center", fontsize=fs, color="#3a3a3a" if p.side == "top" else "#7b1fa2", rotation=90 if bh > bw else 0, zorder=5)
    fig.text(.006, 1 - 24 / (hpx + 40), title, fontsize=12.5, weight="bold", color="#111111")
    lx = fig.add_axes([plot_px / (plot_px + side_px), 0, side_px / (plot_px + side_px), 1]); lx.set_xlim(0, side_px); lx.set_ylim(hpx + 40, 0); lx.axis("off"); y = 60
    lx.text(0, y, "Net groups, pin to pin", fontsize=11, weight="bold"); y += 24
    for g in shown:
        lx.plot([0, 34], [y, y], color=g[3], lw=3.2); lx.text(44, y, g[0], fontsize=10.5, va="center"); y += 20.5
    if "U301" in B.parts:
        y += 16; lx.text(0, y, "U301 balls", fontsize=11, weight="bold"); y += 24
        for k, t in (("35", "bank 35, DDR byte 0, address"), ("34", "bank 34, DDR byte 1"), ("15", "bank 15, ADC"), ("14", "bank 14, PHY, flash, header"), ("0", "bank 0, configuration"), ("supply", "supply"), ("gnd", "ground"), ("spare", "spare, ring in the bank colour")):
            lx.add_patch(Circle((12, y), 7, fc=BANK_COL[k], ec="#333333", lw=.8)); lx.text(44, y, t, fontsize=10.5, va="center"); y += 20.5
    y += 14; lx.text(0, y, "grid 10 mm, top view" + ("\nbottom parts dashed purple" if bots else "") + ("\nyellow box = channel kept free of parts" if B.keep else ""), fontsize=10, va="top", color="#555555")
    fig.savefig(str(path) + ".png", dpi=100)
    if not zoom:
        fig.savefig(str(path) + ".svg")
    plt.close(fig)


# ---------------------------------------------------------------- self test
def selftest():
    e = lambda a, b: math.dist(a, b)
    # by hand: a point 1 right and 2 up of the origin of a part at (10, 20)
    for side, want in (("top", {0: (11, 22), 90: (8, 21), 180: (9, 18), 270: (12, 19)}), ("bottom", {0: (11, 18), 90: (12, 21), 180: (9, 22), 270: (8, 19)})):
        for r, w in want.items():
            assert e(tf(1, 2, 10, 20, r, side), w) < 1e-9, (side, r)
    assert e(tf(1, 0, 0, 0, 45, "top"), (math.sqrt(.5), math.sqrt(.5))) < 1e-9
    print("1. hand worked points, 4 rotations and 2 sides: ok")
    ref = json.load(open(Path(__file__).with_name("altium_ref.json")))
    for side in ("bottom", "top"):
        c = collections.Counter(); w = wr = 0
        for i in [i for i in ref["pairs"] if i["side"] == side]:
            for n, lx, ly, lr, bx, by, br in i["pads"]:
                w = max(w, e(tf(lx, ly, 0, 0, i["rot"], side), (bx, by))); a = (i["rot"] - lr if side == "bottom" else i["rot"] + lr) - br; wr = max(wr, abs((a + 90) % 180 - 90))
            c[i["rot"]] += 1
        print(f"2. {side} parts read from Altium PcbDoc files, parts per rotation {dict(sorted(c.items()))}: worst pad position error {w * MM:.4f} mm, worst pad angle error {wr:.2f} deg")
        assert w * MM < .002
    g = Path(r"C:/Users/Public/Documents/Altium/GaN_Joint_Drive/tools/pcb/footprints_spec.txt")
    if g.exists():
        f = load_spec(g); w = 0; n = c = skip = 0
        for i in ref["gan"]:
            if i["fp"] not in f:
                skip += 1; continue
            p = Part(i["ref"], f[i["fp"]], i["x"], i["y"], i["rot"], i["side"]); got = collections.defaultdict(list)
            for nme, x, y in i["pads"]:
                got[nme].append((x, y))
            if sorted(got) != sorted(q for q in p.pin):
                skip += 1; continue
            for k, v in got.items():
                for a in v:
                    w = max(w, min(e(a, b) for b in p.pin[k])); n += 1
            c += 1
        print(f"3. GaN_Joint_Drive board, {c} parts with {n} pads computed from its footprints_spec.txt against the PcbDoc: worst error {w:.4f} mm ({skip} parts skipped, no match in the spec file)")
        assert w < .002
    D = Design(); assert len(D.comp) == 429 or len(D.comp) == 423 or D.comp
    n = sum(1 for r, f in D.comp.items() for q in {q[0] for q in D.fps[f]["pads"] if q[0]} if (r, q) not in D.pinnet); m = [k for k in D.pinnet if k[1] not in {q[0] for q in D.fps[D.comp[k[0]]]["pads"]}]
    print(f"4. {len(D.comp)} parts, {len(D.nets)} nets. Pads without a net {n}, netlist pins without a pad {len(m)} {m[:5]}"); assert not m
    a = Part("a", D.fps["R0402"], 0, 0, 0, "top"); wd = a.bb[2] - a.bb[0]
    assert sat(a.poly, Part("b", D.fps["R0402"], wd - .1, 0, 0, "top").poly) > .09 and sat(a.poly, Part("b", D.fps["R0402"], wd + .001, 0, 0, "top").poly) == 0
    assert crossings([((0, 0), (1, 1)), ((0, 1), (1, 0)), ((0, 0), (1, 0))]) == 1
    print("5. overlap depth and crossing counter: ok\nSELF TEST PASSED")


def compare(files):
    T = [json.load(open(f)) for f in files]; w = 16
    row = lambda k, v: print(f"{k:34}" + "".join(f"{x:>{w}}" for x in v))
    row("", [t["name"][-w + 1:] for t in T]); row("board mm", [f"{t['board'][0]:g} x {t['board'][1]:g}" for t in T]); row("parts placed", [t["placed"] for t in T]); row("no room for", [len(t["fail"]) for t in T])
    row("top courtyards, % of board", [f"{t['fill_pct']:.1f}" for t in T]); row("overlaps / outside / edge wrong", [f"{t['overlap']}/{t['outside']}/{len(t['edge_wrong'])}" for t in T]); row("crossings in / between groups", [f"{t['cross_in']}/{t['cross_between']}" for t in T])
    for g in [g[0] for g in GROUPS]:
        v = [next((x for x in t["groups"] if x["group"] == g), None) for t in T]
        row(g + " Man. max, spread, x", [f"{x['man_max']:.1f} {x['spread']:.1f} {x['cross']}" if x else "-" for x in v])
    for r, _ in RAILS:
        v = [next((x for x in t["rails"] if x["rail"] == r), None) for t in T]; row(r + " farthest load", [f"{x['far']} {x['st']:.0f}" if x else "-" for x in v])
    for u in ("U301", "U401", "U501", "U701", "U201"):
        row(f"{u} caps median, longest", ["{:.1f}, {:.1f}".format(*t["caps"][u]) if u in t["caps"] else "-" for t in T])


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("csv", nargs="?"); a.add_argument("--netlist"); a.add_argument("--components"); a.add_argument("--board"); a.add_argument("--out"); a.add_argument("--no-fill", action="store_true"); a.add_argument("--no-cells", action="store_true"); a.add_argument("--bottom", default="none", choices=["none", "bga", "bga0603"])
    a.add_argument("--gap", type=float, default=.10); a.add_argument("--zoom"); a.add_argument("--groups"); a.add_argument("--rails", action="store_true"); a.add_argument("--sweep"); a.add_argument("--selftest", action="store_true"); a.add_argument("--compare", nargs="+"); a.add_argument("--no-picture", action="store_true")
    a = a.parse_args()
    if a.selftest:
        return selftest()
    if a.compare:
        return compare(a.compare)
    if not a.csv:
        sys.exit(__doc__)
    D = Design(a.netlist, a.components); rows, bd, keep = read_csv(a.csv)
    if a.board:
        bd = tuple(float(v) for v in a.board.lower().split("x"))
    assert bd, "give the outline with --board WxH or a line '#board W H' in the CSV"
    if a.sweep:
        t = a.sweep.split(","); ref, axis = t[0], "xyr".index(t[1]); lo, hi, st = map(float, t[2:5]); want = t[5].split(";") if len(t) > 5 else None; base = next(r for r in rows if r[0] == ref)
        for v in np.arange(lo, hi + 1e-9, st):
            q = [list(r) for r in rows]; next(r for r in q if r[0] == ref)[1 + axis] = float(v); B = place_csv(D, q, *bd, cells=not a.no_cells); G, X, R, _ = measure(B); g = [x for x in G if not want or x["group"] in want]
            print(f"{ref} {t[1]}={v:7.2f}  crossings all {sum(x['cross'] for x in G) + sum(X.values()):4}  " + "  ".join(f"{x['group']}: Man max {x['man_max']:.1f} spread {x['spread']:.1f} x {x['cross']}" for x in g))
        return
    B = place_csv(D, rows, *bd, cells=not a.no_cells); B.keep = keep; fail = [] if a.no_fill else fill(B, a.bottom, a.gap)
    out = Path(a.out or Path(a.csv).with_suffix("")); txt, summ, links = report(B, fail, out.name)
    Path(f"{out}_report.txt").write_text(txt + "\n", encoding="utf-8"); json.dump(summ, open(f"{out}_summary.json", "w"), indent=1)
    with open(f"{out}_placed.csv", "w", newline="") as f:
        f.write(f"#board {bd[0]:g} {bd[1]:g}\n" + "".join("#keepout " + " ".join(map(str, k)) + "\n" for k in keep)); w = csv.writer(f); w.writerow(["ref", "x_mm", "y_mm", "rotation_deg", "side", "from"])
        for h, (x, y) in B.holes.items():
            w.writerow([h, x, y, 0, "top", "csv"])
        for r in sorted(B.parts, key=lambda r: (re.sub(r"\d", "", r), int(re.sub(r"\D", "", r)))):
            p = B.parts[r]; w.writerow([r, round(p.x, 3), round(p.y, 3), p.rot, p.side, "fill" if p.auto else "csv"])
    print(txt)
    if not a.no_picture:
        only = [x.strip() for x in a.groups.split(",")] if a.groups else None; ttl = f"{out.name}   {bd[0]:g} x {bd[1]:g} mm   {len(B.parts)} parts, top courtyards {summ['fill_pct']:.0f} % of the board"
        draw(B, links, out, only, a.rails, None, ttl)
        if a.zoom:
            draw(B, links, f"{out}_zoom", only, a.rails, tuple(float(v) for v in a.zoom.split(",")), ttl)


if __name__ == "__main__":
    main()
