"""Sheet 03 FPGA_Banks: U301 parts 2 to 7 (banks 14, 15, 34 and 35, core supplies, ground), their
decoupling, PUDC_B, four status LEDs, two buttons and the expansion header J301.

Every I/O ball gets its net from docs/pinout/fpga_pin_plan.csv, so the pin plan and the schematic
cannot differ. Balls the plan does not list stay open. load_plan() checks the plan against the AMD
package file and against interface.py before anything is drawn.

Sources (details and page numbers in docs/sheet_specs/03_FPGA_Banks.md):
  Pins         docs/ref/xc7a35tftg256pkg.txt through symbols_fpga.build()
  DDR3L pins   UG586 v4.2 p.48, p.171 to 173, p.180
  Decoupling   UG483 v1.14 Table 2-2 (p.15), Table 2-5 (p.19 and 20), VREF p.36; power_tree.md section 2
  PUDC_B       UG470 v1.17 Table 2-4 (p.22): 1 kohm or less to VCCO_14 or GND
  LEDs         KENTO KT-0603R and KT-0603G specifications A.0 (p.3 to 5)
  Buttons      XKB TS-1187A drawing A0
  Header       BOOMELE 2.54-2xnP drawing (1 A per contact), DS181 Table 2 (10 mA clamp current limit)
"""

import csv
from pathlib import Path

from core import Part, Sheet
from interface import POWER_NETS, ports
from symbols_fpga import build as build_fpga
from symbols_generic import CAP, LED, RES
from symbols_ic import SYM

PATH = r"C:\Users\Public\Documents\Altium\Artix7_DAQ\03_FPGA_Banks.SchDoc"
POWER = dict(POWER_NETS)
PORTS, IO = ports("sheet_03_fpga")

PLAN = Path(__file__).resolve().parents[2] / "docs" / "pinout" / "fpga_pin_plan.csv"
PKG_ROWS, XC7A = build_fpga()
PART_OF_BANK = {"14": 2, "15": 3, "34": 4, "35": 5}
VCCO = {"14": "+3V3", "15": "+2V5", "34": "+1V35", "35": "+1V35"}
LOCAL = {"PUDC_B", "BTN_RST_N", "BTN_USER_N", "VREF_DDR", *(f"LED{i}" for i in range(4)),
         *(f"EXP_IO{i}" for i in range(16))}

MPN = {
    "U301": {"Manufacturer": "AMD", "Manufacturer Part Number": "XC7A35T-1FTG256C", "LCSC": "C1521698"},
    "J301": {"Manufacturer": "BOOMELE", "Manufacturer Part Number": "2.54-2*12P", "LCSC": "C9137"},
    "SW": {"Manufacturer": "XKB", "Manufacturer Part Number": "TS-1187A-B-A-B", "LCSC": "C318884"},
    "Red": {"Manufacturer": "KENTO", "Manufacturer Part Number": "KT-0603R", "LCSC": "C2286"},
    "Green": {"Manufacturer": "KENTO", "Manufacturer Part Number": "KT-0603G", "LCSC": "C12624"},
}

C100U = ("100uF", "CAP 100uF 20% 6.3V X5R 1206")
C47U = ("47uF", "CAP 47uF 20% 6.3V X5R 0805")
C47U_HV = ("47uF", "CAP 47uF 20% 10V X5R 1206")  # +3V3 and +2V5, less DC bias loss than the 0805
C4U7 = ("4.7uF", "CAP 4.7uF 10% 16V X5R 0603")
C470N = ("470nF", "CAP 470nF 10% 16V X5R 0402")
C100N = ("100nF", "CAP 100nF 10% 16V X7R 0402")
C22N = ("22nF", "CAP 22nF 10% 16V X7R 0402")

# J301 in ribbon cable order: every EXP pair has a ground or a decoupled +3V3 conductor beside it
J301 = {"1": "+3V3", "4": "GND", "7": "GND", "10": "GND", "13": "GND", "16": "GND", "19": "+3V3", "22": "GND"}
for _i, _pin in enumerate(p for p in map(str, range(1, 25)) if p not in J301):
    J301[_pin] = f"HDR_IO{_i}"


def load_plan():
    """{bank: {ball: net}} for the four I/O banks, with every I/O ball listed (None when spare)."""
    pkg = {r["pin"]: r for r in PKG_ROWS}
    nets = {b: {} for b in PART_OF_BANK}
    seen = set()
    for row in csv.DictReader(PLAN.open(encoding="utf-8")):
        ball, net = row["ball"], row["net"]
        if ball in seen or pkg[ball]["name"] != row["package_pin_name"] or pkg[ball]["bank"] != row["bank"]:
            raise SystemExit(f"pin plan row {ball} repeats or disagrees with the package file")
        seen.add(ball)
        if row["bank"] == "0":
            continue  # bank 0 is part 1 on sheet 02
        if net not in IO and net not in LOCAL:
            raise SystemExit(f"pin plan net {net} is neither a port of this sheet nor a local net")
        if net in IO and IO[net] != row["direction"]:
            raise SystemExit(f"pin plan direction of {net} disagrees with interface.py")
        nets[row["bank"]][ball] = net
    placed = [n for b in nets.values() for n in b.values()]
    missing = (set(IO) | LOCAL) - set(placed)
    twice = {n for n in placed if placed.count(n) > 1 and n != "VREF_DDR"}
    if missing or twice:
        raise SystemExit(f"pin plan misses {sorted(missing)} or repeats {sorted(twice)}")
    for ball, r in pkg.items():
        if r["bank"] in nets and r["name"].startswith("IO_"):
            nets[r["bank"]].setdefault(ball, None)
        elif r["name"].startswith("VCCO_") and r["bank"] in nets:
            nets[r["bank"]][ball] = VCCO[r["bank"]]
    return nets


def vpart(sym, ref, x, y, value, desc, top, bottom):
    """Vertical two-pin part (rotation 90): pin 2 on top, pin 1 below."""
    return Part(ref, sym, x, y, 90, value, {"Description": desc}, {"2": top, "1": bottom}, stub=100)


def hres(ref, x, y, value, desc, left, right, stub=200):
    """Horizontal resistor: pin 1 left, pin 2 right."""
    return Part(ref, RES, x, y, 0, value, {"Description": desc}, {"1": left, "2": right}, stub=stub)


def cap_row(s, x_port, y_rail, rail, caps, pitch=600):
    """A rail wire with its power port at the left end and capacitors to GND hanging from it.
    caps: [(ref, (value, description), use), ...]"""
    xs = [x_port + 600 + i * pitch for i in range(len(caps))]
    for (ref, (val, desc), use), x in zip(caps, xs):
        s.add(vpart(CAP, ref, x, y_rail - 400, val, f"{desc} ({use})", "~" + rail, "GND"))
        s.wire(s.end(ref, "2"), (x, y_rail))
    s.wire((x_port, y_rail), (xs[-1], y_rail))
    for x in xs[:-1]:
        s.junction(x, y_rail)
    s.wire((x_port, y_rail), (x_port, y_rail + 200))
    s.label(rail, x_port, y_rail + 200, "U")


def build():
    s = Sheet(PATH, POWER, PORTS, IO)
    s.group_gap = 200  # VCCINT and VCCBRAM on part 6 share one +1V0 port (DS181 Table 2 note 3)
    plan = load_plan()
    u301 = {**MPN["U301"], "Description": "AMD Artix-7 XC7A35T FPGA, FTG256, -1 speed grade"}

    # ================= U301 parts 2 to 5: I/O banks, nets from the pin plan =================
    place = {"35": (2000, 15400), "34": (9200, 15400), "15": (15400, 15400), "14": (2000, 11000)}
    far = {"J4", "N4"}  # VREF pins between port rows: their power port stands beyond the ports
    for bank, (x, y) in place.items():
        nets = {b: ("~" + n if b in far else n) for b, n in plan[bank].items()}
        s.add(Part("U301", XC7A, x, y, 0, "XC7A35T-1FTG256C", dict(u301), nets, part=PART_OF_BANK[bank]))
        part = s.parts[-1]
        for ball in far & set(plan[bank]):
            _, ex, ey, _ = part.pin_ends(ball)[0]
            if ball == "N4":  # the bank 15 ports stand to its right, so drop below the port rows
                s.wire((ex, ey), (ex + 700, ey), (ex + 700, ey - 300))
                s.label("VREF_DDR", ex + 700, ey - 300, "D")
                continue
            s.wire((ex, ey), (ex + 1300, ey))
            s.label("VREF_DDR", ex + 1300, ey, "R")
    s.text(2000, 12300, "BANK 35, 1.35 V. DDR3L byte 0 in T3, address, command, control and CK in T0 to T2, SYSCLK on L11.")
    s.text(9200, 13900, "BANK 34, 1.35 V. DDR3L byte 1 in T0, other pins spare.")
    s.text(15400, 12300, "BANK 15, 2.5 V. 15 ADC LVDS pairs (DIFF_TERM), ADC SPI, SDOUT as HSTL_I_18.")
    s.text(2000, 7950, "BANK 14, 3.3 V. QSPI, RGMII, PHY management, UART, LEDs, buttons, expansion I/O.")

    # ================= U301 part 6 core supplies and part 7 ground =================
    core = {r["pin"]: {"VCCINT": "+1V0", "VCCBRAM": "+1V0", "VCCAUX": "+1V8"}[r["name"]]
            for r in PKG_ROWS if r["name"] in ("VCCINT", "VCCBRAM", "VCCAUX")}
    s.add(Part("U301", XC7A, 9700, 13400, 0, "XC7A35T-1FTG256C", dict(u301), core, part=6))
    s.add(Part("U301", XC7A, 12500, 13700, 0, "XC7A35T-1FTG256C", dict(u301),
               {r["pin"]: "GND" for r in PKG_ROWS if r["name"] == "GND"}, part=7))

    # ================= decoupling, UG483 Table 2-2 row FTG256 XC7A35T =================
    cap_row(s, 800, 7300, "+1V0", [
        ("C301", C100U, "U301 VCCINT"), ("C302", C4U7, "U301 VCCINT"), ("C303", C4U7, "U301 VCCINT"),
        ("C304", C470N, "U301 VCCINT"), ("C305", C470N, "U301 VCCINT"), ("C306", C470N, "U301 VCCINT"),
        ("C307", C47U, "U301 VCCBRAM"), ("C308", C470N, "U301 VCCBRAM")])
    cap_row(s, 6600, 7300, "+1V8", [
        ("C309", C47U, "U301 VCCAUX"), ("C310", C4U7, "U301 VCCAUX"), ("C311", C4U7, "U301 VCCAUX"),
        ("C312", C470N, "U301 VCCAUX"), ("C313", C470N, "U301 VCCAUX"), ("C314", C470N, "U301 VCCAUX")])
    cap_row(s, 800, 5700, "+3V3", [
        ("C315", C47U_HV, "U301 VCCO_14"), ("C316", C4U7, "U301 VCCO_14"), ("C317", C4U7, "U301 VCCO_14"),
        *((f"C{n}", C470N, "U301 VCCO_14") for n in range(318, 322))])
    cap_row(s, 6600, 5700, "+2V5", [
        ("C322", C47U_HV, "U301 VCCO_15"), ("C323", C4U7, "U301 VCCO_15"), ("C324", C4U7, "U301 VCCO_15"),
        *((f"C{n}", C470N, "U301 VCCO_15") for n in range(325, 329))])
    cap_row(s, 800, 4100, "+1V35", [
        ("C329", C47U, "U301 VCCO_34 and VCCO_35 shared, UG483 Table 2-2 note 3"),
        ("C330", C4U7, "U301 VCCO_34"), ("C331", C4U7, "U301 VCCO_34"),
        *((f"C{n}", C470N, "U301 VCCO_34") for n in range(332, 336)),
        ("C336", C4U7, "U301 VCCO_35"), ("C337", C4U7, "U301 VCCO_35"),
        *((f"C{n}", C470N, "U301 VCCO_35") for n in range(338, 342))])
    cap_row(s, 800, 2500, "VREF_DDR", [
        ("C342", C22N, "U301 VREF ball N4, UG483 p.36"), ("C343", C22N, "U301 VREF ball D5, UG483 p.36"),
        ("C344", C22N, "U301 VREF ball J4, UG483 p.36")])
    s.text(1200, 7400, "VCCINT C301 to C306, VCCBRAM C307 and C308")
    s.text(7000, 7400, "VCCAUX")
    s.text(1200, 5800, "VCCO bank 14")
    s.text(7000, 5800, "VCCO bank 15")
    s.text(1200, 4200, "VCCO banks 34 and 35: C329 shared, C330 to C335 bank 34, C336 to C341 bank 35")
    s.text(1200, 2600, "One at each FPGA VREF ball")

    # ================= PUDC_B: high, so the I/O float during configuration (UG470 Table 2-4) =================
    s.add(vpart(RES, "R301", 20800, 9500, "1k", "RES 1k 1% 1/16W 0402 (PUDC_B to VCCO_14, UG470 Table 2-4)",
                "+3V3", "PUDC_B"))

    # ================= status LEDs, active high =================
    for i, colour in enumerate(("Green", "Green", "Red", "Red")):
        y, ref = 11300 - 400 * i, f"D{301 + i}"
        s.add(hres(f"R{322 + i}", 17600, y, "330", f"RES 330R 1% 1/16W 0402 (LED{i} series)", f"LED{i}", f"~LED{i}_A"))
        s.add(Part(ref, LED, 18700, y, 0, colour, {**MPN[colour], "Description": f"LED {colour.lower()} 0603, status LED{i}"},
                   {"2": f"~LED{i}_A", "1": "GND"}))
        s.wire(s.end(f"R{322 + i}", "2"), s.end(ref, "2"))

    # ================= buttons: 10k pull-up at the switch, 330R in series to the ball =================
    for i, (net, node, use) in enumerate((("BTN_RST_N", "SW_RST_N", "logic reset"), ("BTN_USER_N", "SW_USER_N", "user"))):
        y, sw = 8900 - 1300 * i, f"SW{301 + i}"
        s.add(hres(f"R{304 + i}", 17400, y, "330", f"RES 330R 1% 1/16W 0402 ({sw} to U301)", net, "~" + node))
        s.add(vpart(RES, f"R{302 + i}", 18000, y + 400, "10k", f"RES 10k 1% 1/16W 0402 ({sw} pull-up)", "+3V3", "~" + node))
        s.add(Part(sw, SYM["SW_TACT_TS1187A"], 18900, y + 100, 0, "TS-1187A",
                   {**MPN["SW"], "Description": f"Tactile switch SMD 5.1x5.1, {use}"},
                   {"A": "~" + node, "B": "~" + node, "C": "GND", "D": "GND"}))
        s.wire(s.end(f"R{304 + i}", "2"), s.end(sw, "A"))
        s.wire(s.end(f"R{302 + i}", "1"), (18000, y))
        s.junction(18000, y)
        s.wire(s.end(sw, "A"), s.end(sw, "B"))

    # ================= expansion header J301, 330R in series with every I/O =================
    for i in range(16):
        s.add(hres(f"R{306 + i}", 9100 + 2100 * (i // 8), 11000 - 400 * (i % 8), "330",
                   "RES 330R 1% 1/16W 0402 (J301 series protection)", f"EXP_IO{i}", f"HDR_IO{i}"))
    s.add(Part("J301", SYM["CONN_02x12_BOX"], 13900, 11200, 0, "2x12 2.54mm",
               {**MPN["J301"], "Description": "Box header 2x12 2.54 mm shrouded, expansion I/O at 3.3 V"},
               {p: ("~" + n if n in POWER else n) for p, n in J301.items()}))
    for pin, net in J301.items():
        if net in POWER:  # power pins reach past the net labels of their neighbours
            _, x, y, d = s.part("J301").pin_ends(pin)[0]
            ex = x + (900 if d == "R" else -900)
            s.wire((x, y), (ex, y))
            s.label(net, ex, y, d)
    s.text(12900, 7950, "J301 is 3.3 V only. Accessories may draw 0.5 A in total")
    s.text(12900, 7750, "from pins 1 and 19. The board then needs 4.5 V at U100,")
    s.text(12900, 7550, "so use a short, good cable and a 5 V 3 A source.")
    cap_row(s, 13000, 9300, "+3V3", [
        ("C345", C4U7, "J301 +3V3"), ("C346", C100N, "J301 pin 1"), ("C347", C100N, "J301 pin 19")])

    notes = [
        "NOTES",
        "1. Nets of all I/O balls come from docs/pinout/fpga_pin_plan.csv. Bank 0 (part 1) is on sheet 02.",
        "2. DDR3L pins follow UG586 v4.2 p.48 and p.171 to 173: each byte with its DQS, DM and one VREF pin fills a",
        "   byte group, address and control stay in bank 35 groups without data, CK on a true pair.",
        "3. Data bits may swap inside their byte and address bits inside T0 to T2 during layout, never across.",
        "4. External VREF from U402 REFOUT on N4, D5 and J4. INTERNAL_VREF 0.675 stays a fallback at 650 Mb/s.",
        "5. SYSCLK (L11, SRCC) is terminated and biased on sheet 06. Set DIFF_SSTL135, IN_TERM NONE.",
        "6. ADC pairs LVDS_25 with DIFF_TERM TRUE. ADC_SDOUT is HSTL_I_18 with INTERNAL_VREF_BANK15 = 0.90 and PULLDOWN.",
        "7. RGMII_RXC on the P side of L13 (MRCC). No PULLUP or PULLDOWN on the RGMII receive pins, they are PHY straps.",
        "8. PUDC_B high through R301: every I/O floats until configuration ends.",
        "9. Decoupling is UG483 Table 2-2 for the XC7A35T in FTG256. Place 470 nF first, then 4.7 uF, then bulk.",
        "10. J301 is 3.3 V only, 0.5 A in total for accessories, no fuse (U104 limits its current). While a ball is an input,",
        "   its 330 ohm resistor keeps a wrong 5 V signal under the 10 mA clamp limit of DS181 Table 2. An output is not covered.",
        "11. J301 pairs sit beside a ground or +3V3 conductor of the ribbon. EXP_IO14 can take an external clock (SRCC).",
        "12. Buttons are active low and debounced in the FPGA logic. LEDs are active high.",
        "13. Values and sources: docs/sheet_specs/03_FPGA_Banks.md.",
    ]
    for i, line in enumerate(notes):
        s.text(11600, 6200 - 200 * i, line)
    return s
