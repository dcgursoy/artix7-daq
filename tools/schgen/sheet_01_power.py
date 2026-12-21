"""Sheet 01 Power: USB C input, eFuse, four bucks, restart delay, four LDOs, ferrite filtered rails.

Every value comes from docs/power_tree.md (Phase 2), which names the datasheet
section behind it, except where a comment below names its own source (Phase 4
additions: TPS25947 PGTH divider and ITIMER capacitor, +5V0 bulk capacitors,
test pads, U108 for ADC DRVDD, U109 for the +3V3 restart delay, the VCCADC filter damping from docs/sheet_specs/ferrite_filters.md).
"""

from core import Part, Sheet
from interface import POWER_NETS, ports
from symbols_generic import CAP, FB, IND, RES, TP
from symbols_ic import SYM

PATH = r"C:\Users\Public\Documents\Altium\Artix7_DAQ\01_Power.SchDoc"
POWER = dict(POWER_NETS)
PORTS, IO = ports("sheet_01_power")

TI = "Texas Instruments"
MPN = {
    "J101": {"Manufacturer": "Korean Hroparts Elec", "Manufacturer Part Number": "TYPE-C-31-M-12", "LCSC": "C165948"},
    "U100": {"Manufacturer": TI, "Manufacturer Part Number": "TPS259474LRPWR", "LCSC": "C2864845"},
    "D101": {"Manufacturer": TI, "Manufacturer Part Number": "TVS2200DRVR", "LCSC": "C523793"},
    "buck": {"Manufacturer": TI, "Manufacturer Part Number": "TPS62130ARGTR", "LCSC": "C337502"},
    "ind": {"Manufacturer": "Coilcraft", "Manufacturer Part Number": "XGL4030-222MEC", "LCSC": "C6616463"},
    "U105": {"Manufacturer": TI, "Manufacturer Part Number": "TPS7A2018PDBVR", "LCSC": "C963430"},
    "U106": {"Manufacturer": TI, "Manufacturer Part Number": "TPS7A2033PDBVR", "LCSC": "C2862740"},
    "U107": {"Manufacturer": TI, "Manufacturer Part Number": "TLV73325PDBVR", "LCSC": "C882825"},
    "U109": {"Manufacturer": TI, "Manufacturer Part Number": "TPS3808G01DBVR", "LCSC": "C19653"},
    "fb": {"Manufacturer": "Murata", "Manufacturer Part Number": "BLM18PG121SN1D", "LCSC": "C14709"},
}

def vcap(ref, x, y, value, desc, top, bottom="GND"):
    """Vertical capacitor centred at (x, y): pin 2 on top."""
    return Part(ref, CAP, x, y, 90, value, {"Description": desc}, {"2": top, "1": bottom}, stub=100)


def vres(ref, x, y, value, desc, top, bottom):
    return Part(ref, RES, x, y, 90, value, {"Description": desc}, {"2": top, "1": bottom}, stub=100)


def buck(s, n, bx, by, out, r1, r2, en, pg, pg_rail):
    """One TPS62130A from SLVSAG7F Figure 9-49 with its own divider.

    n: designator digit (U10n, L10n, C1n1.., R1n1..). bx: left edge of the block.
    by: top edge of the IC body. r1, r2: feedback divider (top, bottom) per Equation 6.
    """
    X, Y = bx + 2000, by
    u, lref = f"U10{n}", f"L10{n}"
    c, r = f"C1{n}", f"R1{n}"
    vout = "~" + out
    s.add(Part(u, SYM["TPS62130_RGT"], X, Y, 0, "TPS62130ARGTR",
               {**MPN["buck"], "Description": f"3 A step-down converter, {out}"},
               {"11": "+5V0", "12": "+5V0", "10": "+5V0", "13": en, "9": f"SS_{out[1:]}",
                "7": "GND", "8": "GND", "1": f"~SW_{out[1:]}", "2": f"~SW_{out[1:]}", "3": f"~SW_{out[1:]}", "14": vout,
                "5": f"FB_{out[1:]}", "4": pg, "6": "GND", "15": "GND", "16": "GND", "17": "GND"}))
    # switch node: the three SW pins joined on a riser, then the inductor
    s.add(Part(lref, IND, X + 2300, Y - 100, 0, "2.2uH",
               {**MPN["ind"], "Description": "Inductor 2.2uH 20% 15 mOhm XGL4030"},
               {"1": f"~SW_{out[1:]}", "2": vout}))
    s.wire((X + 1600, Y - 100), (X + 2100, Y - 100))
    s.wire((X + 1600, Y - 200), (X + 1800, Y - 200))
    s.wire((X + 1600, Y - 300), (X + 1800, Y - 300), (X + 1800, Y - 100))
    s.junction(X + 1800, Y - 200)
    s.junction(X + 1800, Y - 100)
    # output rail: inductor, VOS sense, output capacitor, divider, rail port
    s.wire((X + 2500, Y - 100), (X + 3900, Y - 100))
    s.wire((X + 1600, Y - 500), (X + 2600, Y - 500), (X + 2600, Y - 100))
    s.junction(X + 2600, Y - 100)
    s.add(vcap(f"{c}4", X + 2900, Y - 400, "22uF", "CAP 22uF 25V X5R 0805 (output, Figure 9-49)", vout))
    s.wire((X + 2900, Y - 200), (X + 2900, Y - 100))
    s.junction(X + 2900, Y - 100)
    s.add(Part(f"{r}1", RES, X + 3500, Y - 400, 90, r1, {"Description": f"RES {r1} 1% 0402 (R1, Equation 6)"},
               {"2": vout, "1": f"~FB_{out[1:]}"}, stub=100))
    s.add(Part(f"{r}2", RES, X + 3500, Y - 1000, 90, r2, {"Description": f"RES {r2} 1% 0402 (R2, Equation 6)"},
               {"2": f"~FB_{out[1:]}", "1": "GND"}, stub=100))
    s.wire((X + 3500, Y - 200), (X + 3500, Y - 100))
    s.junction(X + 3500, Y - 100)
    s.wire((X + 3500, Y - 600), (X + 3500, Y - 800))
    s.tap(f"FB_{out[1:]}", X + 3500, Y - 700, "R", 300)
    s.label(out, X + 3900, Y - 100, "R")
    # PG pull up
    s.add(vres(f"{r}3", X + 2400, Y - 1500, "100k", f"RES 100k 1% 0402 (PG pull up to {pg_rail})", pg_rail, pg))
    # input, AVIN and soft start capacitors in a row under the left pins
    s.add(vcap(f"{c}1", bx + 1000, Y - 1400, "10uF", "CAP 10uF 25V X5R 0805 (PVIN, Figure 9-49)", "+5V0"))
    s.add(vcap(f"{c}2", bx + 600, Y - 1400, "100nF", "CAP 100nF 16V X7R 0402 (AVIN, Figure 9-49)", "+5V0"))
    s.add(vcap(f"{c}3", bx + 200, Y - 1400, "3.3nF", "CAP 3.3nF 50V X7R 0402 (SS/TR, 1.65 ms, Equation 10)",
               f"SS_{out[1:]}"))


def build():
    s = Sheet(PATH, POWER, PORTS, IO)
    s.group_gap = 300  # one ground port for all ground pins along an IC edge

    # ---------------- USB C input (top band) ----------------
    s.add(Part("J101", SYM["TYPE-C-31-M-12"], 1200, 15600, 0, "TYPE-C-31-M-12",
               {**MPN["J101"], "Description": "USB C receptacle 16 pin, USB 2.0, 5 V 3 A sink"},
               {"A4": "VBUS", "A9": "VBUS", "B4": "VBUS", "B9": "VBUS",
                "A5": "~CC1", "B5": "~CC2", "A6": "~USB_DP", "B6": "~USB_DP", "A7": "~USB_DN", "B7": "~USB_DN",
                "A8": None, "B8": None,
                "A1": "GND", "A12": "GND", "B1": "GND", "B12": "GND",
                "SH1": "GND", "SH2": "GND", "SH3": "GND", "SH4": "GND"}))
    # D+ and D- of both plug orientations joined at the connector
    s.wire((3200, 15200), (3600, 15200))
    s.wire((3200, 15100), (3400, 15100), (3400, 15200))
    s.junction(3400, 15200)
    s.label("USB_DP", 3600, 15200, "R")
    s.wire((3200, 15000), (3600, 15000))
    s.wire((3200, 14900), (3400, 14900), (3400, 15000))
    s.junction(3400, 15000)
    s.label("USB_DN", 3600, 15000, "R")
    # Rd on CC1 and CC2 (Type-C R2.5 Table 4-28), 0603 for a 20 V short to VBUS
    s.add(vres("R101", 4800, 15200, "5.1k", "RES 5.1k 1% 0603 (CC1 Rd)", "~CC1", "GND"))
    s.wire((3200, 15500), (4800, 15500), (4800, 15400))
    s.add(vres("R102", 4400, 15100, "5.1k", "RES 5.1k 1% 0603 (CC2 Rd)", "~CC2", "GND"))
    s.wire((3200, 15400), (4400, 15400), (4400, 15300))
    # VBUS capacitors, under the 10 uF the Type-C spec allows (R2.5 Table 4-3), and the TVS
    s.add(vcap("C101", 5600, 15100, "1uF", "CAP 1uF 50V X7R 0805 (VBUS, TPS25947 Section 8.3.1)", "VBUS"))
    s.add(vcap("C102", 6000, 15100, "100nF", "CAP 100nF 50V X7R 0603 (VBUS)", "VBUS"))
    s.add(Part("D101", SYM["TVS2200_DRV"], 7000, 15200, 270, "TVS2200DRVR",
               {**MPN["D101"], "Description": "22 V flat clamp TVS on VBUS",
                "Fitting": "Fit only if JLCPCB has stock at ordering (decided Dec 20 2026)"},
               {"4": "VBUS", "5": "VBUS", "6": "VBUS", "1": "GND", "2": "GND", "3": "GND", "7": "GND"}))
    # eFuse enable, OVLO divider (SLVSFC9C Table 6.3 note 2, Equation 2)
    s.add(vres("R103", 8200, 15100, "470k", "RES 470k 1% 0402 (EN/UVLO pull up)", "VBUS", "EN_EFUSE"))
    s.vchain(8800, 15200, [
        {"ref": "R104", "sym": RES, "value": "402k", "params": {"Description": "RES 402k 1% 0402 (OVLO top, 6.02 V)"}},
        {"ref": "R105", "sym": RES, "value": "100k", "params": {"Description": "RES 100k 1% 0402 (OVLO bottom)"}},
    ], ["VBUS", "OVLO", "GND"], tap="R")
    s.add(Part("U100", SYM["TPS259474_RPW"], 10000, 15500, 0, "TPS259474LRPWR",
               {**MPN["U100"], "Description": "eFuse 2.7 to 23 V, OVLO, circuit breaker, latch off, reverse blocking"},
               {"5": "VBUS", "1": "EN_EFUSE", "2": "OVLO", "6": "+5V0", "3": "PG_5V0", "4": "PGTH",
                "7": "~DVDT", "9": "~ILM", "10": "~ITIMER", "8": "GND"}))
    s.add(vcap("C103", 9900, 14100, "3.3nF", "CAP 3.3nF 50V X7R 0402 (dVdt, 0.6 V/ms, Equations 3 and 4)", "~DVDT"))
    s.wire((10700, 14700), (10700, 14300), (9900, 14300))
    s.wire_label("DVDT", 10000, 14300)
    s.add(vres("R106", 10300, 13600, "1.10k", "RES 1.10k 1% 0402 (ILM, 3.03 A, Equation 5)", "~ILM", "GND"))
    s.wire((10800, 14700), (10800, 13800), (10300, 13800))
    s.wire_label("ILM", 10400, 13800)
    # ITIMER: 2.2 nF gives about 1.8 ms of overcurrent blanking, as SLVSFC9C Equation 18 and Section 8.2.2.6
    s.add(vcap("C104", 11600, 13800, "2.2nF", "CAP 2.2nF 50V X7R 0402 (ITIMER, 1.8 ms, Equation 18)", "~ITIMER"))
    s.wire((10900, 14700), (10900, 14000), (11600, 14000))
    s.wire_label("ITIMER", 11000, 14000)
    # PGTH divider from OUT: PG asserts at 1.20 V x 147/47 = 3.75 V (SLVSFC9C Equation 16), string current
    # 34 uA, above 20 times the 1 uA PGTH leakage the datasheet asks for
    s.vchain(13000, 15200, [
        {"ref": "R109", "sym": RES, "value": "100k", "params": {"Description": "RES 100k 1% 0402 (PGTH top, PG at 3.75 V)"}},
        {"ref": "R110", "sym": RES, "value": "47k", "params": {"Description": "RES 47k 1% 0402 (PGTH bottom)"}},
    ], ["+5V0", "PGTH", "GND"], tap="L")
    # PG to U101 EN: 100k to +5V0 and 100k to GND keep EN at or below 5 V (power_tree.md 1A)
    s.vchain(14200, 15200, [
        {"ref": "R107", "sym": RES, "value": "100k", "params": {"Description": "RES 100k 1% 0402 (eFuse PG pull up)"}},
        {"ref": "R108", "sym": RES, "value": "100k", "params": {"Description": "RES 100k 1% 0402 (U101 EN divider)"}},
    ], ["+5V0", "PG_5V0", "GND"], tap="L")
    # +5V0 bulk for the four buck inputs and U106 (in addition to each buck's own 10 uF)
    s.add(vcap("C105", 15200, 15100, "22uF", "CAP 22uF 25V X5R 0805 (+5V0 bulk)", "+5V0"))
    s.add(vcap("C106", 15600, 15100, "22uF", "CAP 22uF 25V X5R 0805 (+5V0 bulk)", "+5V0"))

    # ---------------- four bucks, PG chain 1.0 V > 1.8 V > 3.3 V > 1.35 V ----------------
    buck(s, 1, 600, 12400, "+1V0", "51k", "200k", "PG_5V0", "PG_1V0", "+5V0")
    buck(s, 2, 7200, 12400, "+1V8", "15k", "12k", "PG_1V0", "PG_1V8", "+5V0")
    buck(s, 4, 600, 9000, "+3V3", "47k", "15k", "EN_3V3", "PG_3V3", "+3V3")
    buck(s, 3, 7200, 9000, "+1V35", "15k", "22k", "PG_3V3", "PG_1V35", "+3V3")

    s.port_row(["PG_1V35"], 12600, 7000, "R")  # U103 PG, to the VTT regulator enable on the DDR3L sheet

    # ---------------- LDOs, enabled by U104 PG (power_tree.md sections 3 and 7) ----------------
    for ref, sym, y, vin, vout, desc in (
            ("U105", "TPS7A20_DBV", 12400, "+3V3", "+1V8_AVDD", "300 mA low noise LDO, ADC AVDD"),
            ("U106", "TPS7A20_DBV", 10000, "+5V0", "+3V3_ANA", "300 mA low noise LDO, analog 3.3 V"),
            ("U107", "TLV733P_DBV", 7600, "+3V3", "+2V5", "300 mA LDO, FPGA VCCO bank 15")):
        nc = "4"
        s.add(Part(ref, SYM[sym], 15400, y, 0, MPN[ref]["Manufacturer Part Number"],
                   {**MPN[ref], "Description": desc},
                   {"1": vin, "3": "PG_3V3", nc: None, "5": vout, "2": "GND"}))
    s.add(vcap("C151", 14600, 11500, "1uF", "CAP 1uF 50V X7R 0805 (U105 IN, SBVS338H 5.3)", "+3V3"))
    s.add(vcap("C152", 16900, 11500, "1uF", "CAP 1uF 50V X7R 0805 (U105 OUT, SBVS338H 5.3)", "+1V8_AVDD"))
    s.add(vcap("C153", 14600, 9100, "1uF", "CAP 1uF 50V X7R 0805 (U106 IN)", "+5V0"))
    s.add(vcap("C154", 16900, 9100, "1uF", "CAP 1uF 50V X7R 0805 (U106 OUT)", "+3V3_ANA"))
    s.add(vcap("C155", 14600, 6700, "1uF", "CAP 1uF 50V X7R 0805 (U107 IN, SBVS235C 8.1.1)", "+3V3"))
    s.add(vcap("C158", 16900, 6700, "1uF", "CAP 1uF 50V X7R 0805 (U107 OUT, SBVS235C pin table)", "+2V5"))
    # at power down +3V3 collapses faster than +2V5's 60 uF: D102 carries the current instead of U107 (SBVS235C 7.3.3)
    s.add(Part("D102", SYM["B5819W_SOD123"], 18900, 5300, 0, "B5819W",
               {"Manufacturer": "JSCJ", "Manufacturer Part Number": "B5819W SL", "LCSC": "C8598",
                "Description": "Schottky 40 V 1 A SOD-123, +2V5 to +3V3 reverse current path around U107"},
               {"2": "+2V5", "1": "+3V3"}))
    # The RTL8211F needs 3.3 V off and at 0 V for 100 ms before it returns (Rev 1.7 Table 53 Rt2 and note 2). The PG chain
    # alone would bring +3V3 back about 3 ms after a dip. R144 and R146 empty +3V3 and +2V5 (through D102) within 0.1 s, and
    # U109 holds U104 off for 0.21 to 0.83 s after PG_1V8 returns (SBVS050N Section 6.6 scaled to CT = 82 nF, with capacitor
    # tolerance). Under 1 s keeps the FT2232H inside the USB 2.0 connect timing.
    s.add(vres("R144", 6600, 7500, "200", "RES 200R 1% 0603 (+3V3 bleed, 60 mW)", "+3V3", "GND"))
    s.add(vres("R146", 7000, 7000, "200", "RES 200R 1% 0603 (+3V3 bleed, 60 mW)", "+3V3", "GND"))
    s.text(7000, 6200, "+3V3 RESTART DELAY: U109 keeps +3V3 off for 0.21 to 0.83 s (RTL8211F Rev 1.7 Table 53)")
    s.add(Part("U109", SYM["TPS3808_DBV"], 8800, 5800, 0, "TPS3808G01DBVR",
               {**MPN["U109"], "Description": "Supply supervisor, 0.405 V sense, 1 s delay, +3V3 restart delay"},
               {"6": "+5V0", "5": "PG_1V8", "3": "+5V0", "1": "EN_3V3", "4": "CT_3V3", "2": "GND"}))
    s.add(vcap("C145", 7400, 5300, "100nF", "CAP 100nF 16V X7R 0402 (U109 VDD, SBVS050N Table 5-1)", "+5V0"))
    s.add(vres("R145", 11200, 5400, "100k", "RES 100k 1% 0402 (U109 output pull up, U104 EN)", "+5V0", "EN_3V3"))
    s.add(vcap("C146", 12200, 5400, "82nF", "CAP 82nF 50V X7R 0603 (U109 CT, 0.47 s, Equation 1)", "CT_3V3"))

    # ---------------- ADC DRVDD LDO, enabled with U107 so DRVDD never leads VCCO 15 (power_tree.md 3) ----------------
    s.add(Part("U108", SYM["TPS7A20_DBV"], 18800, 7600, 0, "TPS7A2018PDBVR",
               {**MPN["U105"], "Description": "300 mA low noise LDO, ADC DRVDD"},
               {"1": "+3V3", "3": "PG_3V3", "4": None, "5": "+1V8_DRVDD", "2": "GND"}))
    s.add(vcap("C156", 18000, 6700, "1uF", "CAP 1uF 50V X7R 0805 (U108 IN, SBVS338H 5.3)", "+3V3"))
    s.add(vcap("C157", 20300, 6700, "1uF", "CAP 1uF 50V X7R 0805 (U108 OUT, SBVS338H 5.3)", "+1V8_DRVDD"))

    # ---------------- FPGA VCCADC filter (power_tree.md section 6, docs/sheet_specs/ferrite_filters.md) ----------------
    for ref, y, a, b, desc in (
            ("FB102", 12300, "+1V8", "+1V8_VCCADC", "Ferrite 120R at 100 MHz 2 A, FPGA VCCADC filter (UG480 Figure 6-1)"),
            ("FB103", 9600, "GND", "GNDADC", "Ferrite 120R at 100 MHz 2 A, GNDADC return (UG480)")):
        s.add(Part(ref, FB, 19400, y, 0, "120R", {**MPN["fb"], "Description": desc}, {"1": a, "2": b}))
    # 0.56 ohm + 10 uF across VCCADC and GNDADC holds the filter's 165 kHz peak to 1.6 dB (Murata model)
    s.vchain(20800, 11600, [
        {"ref": "R161", "sym": RES, "value": "0.56", "params": {"Description": "RES 0.56R 5% 0402 (VCCADC filter damping)"}},
        {"ref": "C161", "sym": CAP, "value": "10uF", "params": {"Description": "CAP 10uF 25V X5R 0805 (VCCADC filter damping)"}},
    ], ["+1V8_VCCADC", "VCCADC_DAMP", "GNDADC"], tap="L")

    # ---------------- test pads on every rail ----------------
    tps = ["VBUS", "+5V0", "+1V0", "+1V8", "+3V3", "+1V35", "+1V8_AVDD", "+1V8_DRVDD", "+3V3_ANA", "+2V5", "GND"]
    for i, net in enumerate(tps):
        x = 14200 + 700 * (i % 6)
        y = 5200 if i < 6 else 4000
        s.add(Part(f"TP1{i + 1:02d}", TP, x, y, 180 if net != "GND" else 0, "TP",
                   {"Description": f"Test pad 1.0 mm, {net}"}, {"1": net}, stub=100))

    notes = [
        "NOTES",
        "1. 5 V only USB C sink, no PD. Use a source that advertises 5 V 3 A (10k Rp); the board does not read CC.",
        "2. U100 TPS259474L: OVLO 6.02 V typical, current limit 3.03 A with 1.8 ms blanking, latches off, PG at 3.75 V.",
        "3. D101 is fitted only if JLCPCB has the TVS2200 in stock at ordering.",
        "4. Power good chain: U100 > U101 1.0 V > U102 1.8 V > U109 delay > U104 3.3 V > U103 1.35 V, U105, U106, U107, U108.",
        "   U103 PG (PG_1V35) enables the VTT regulator on the DDR3L sheet. Order meets DS181 and Micron Condition A.",
        "5. Bucks: TPS62130A at 2.5 MHz (FSW low), SLVSAG7F Figure 9-49 parts, VOUT = 0.8 V x (1 + R1/R2).",
        "6. Layout: each buck's 10 uF and 100 nF at PVIN/AVIN, the loop SW > L > 22 uF > PGND as short as possible.",
        "7. Values and sources: docs/power_tree.md and docs/sheet_specs/01_Power.md.",
    ]
    for i, line in enumerate(notes):
        s.text(700, 5600 - 250 * i, line)
    return s
