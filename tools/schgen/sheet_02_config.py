"""Sheet 02 Config_JTAG_USB: FT2232H USB bridge (channel A JTAG, channel B UART), its EEPROM and
12 MHz crystal, USB ESD, the 2 mm AMD JTAG header, bank 0 of the XC7A35T (configuration, JTAG,
XADC) and the W25Q128JV master SPI x4 configuration flash.

Sources (details and page numbers in docs/sheet_specs/02_Config_JTAG_USB.md):
  FT2232H  FT_000061 v2.6: Table 3.2 to 3.5 and 3.9 (PDF p.10 to 14), Section 4.2 (p.26 and 27),
           Figure 6.1 bus powered example (p.50), Figure 6.5 and Table 6.1 (p.54), Figure 7.1 (p.55).
           FTDI FT2232H Mini Module FT_000114 v1.7 Figure 5.1 (p.9) for the VPHY/VPLL bead value.
  JTAG     AMD UG908 2025.2 (program_ftdi uses channel A), FT2232H Table 3.9 MPSSE pin map,
           Trenz "AMD FTDI JTAG Programmer" wiki page (third party) for ADBUS4 VCCO_TAG_ON,
           AMD DS593 v1.5.1 p.15 to 20 (header, VREF), UG470 v1.17 Table 2-4 and 3-1.
  Config   AMD UG470 v1.17 Figure 2-14 Master SPI x4 (PDF p.51) and Table 2-4 (p.20 to 28).
  XADC     AMD UG480 v1.11 Table 1-1 (p.8) and Figure 6-1 (p.64), UG475 v1.20 Table 1-12 (p.24, 26).
           PUDC_B is tied high on the FPGA sheet, so no SelectIO pullup is active during configuration.
           Every level this sheet needs then comes from its own resistors (R211 to R213, R215 to R218).
  VCCO_0   UG483 v1.14 Table 2-2 (p.15): bank 0 of the XC7A35T FTG256 has its own column with one
           47 uF, drawn here as C220 (power_tree.md section 2).
  Flash    W25Q128JV Rev J pin table (p.6), /CS pull-up note (p.10, 13).
  USB ESD  TI SLLSEG9C simplified schematic (p.1): D- on pin 3, D+ on pin 5.
"""

from core import Part, Sheet
from interface import POWER_NETS, ports
from symbols_fpga import build as build_fpga
from symbols_generic import CAP, FB, LED, RES
from symbols_ic import SYM

PATH = r"C:\Users\Public\Documents\Altium\Artix7_DAQ\02_Config_JTAG_USB.SchDoc"
POWER = dict(POWER_NETS)
POWER["FT_VCORE"] = "bar"  # sheet only rail: U201 VREGOUT 1.8 V to its VCORE pins (FT_000061 Table 3.2)
PORTS, IO = ports("sheet_02_config")

XC7A = build_fpga()[1]

MPN = {
    "U201": {"Manufacturer": "FTDI", "Manufacturer Part Number": "FT2232HL-REEL", "LCSC": "C27882"},
    "U202": {"Manufacturer": "Microchip", "Manufacturer Part Number": "93LC56BT-I/OT", "LCSC": "C190271"},
    "U203": {"Manufacturer": "Winbond", "Manufacturer Part Number": "W25Q128JVSIQ", "LCSC": "C97521"},
    "U204": {"Manufacturer": "Texas Instruments", "Manufacturer Part Number": "TPD2E2U06DRLR", "LCSC": "C1972959"},
    "U301": {"Manufacturer": "AMD", "Manufacturer Part Number": "XC7A35T-1FTG256C", "LCSC": "C1521698"},
    "Y201": {"Manufacturer": "Hosonic", "Manufacturer Part Number": "E3SB12E00004KE", "LCSC": "C2757519"},
    "J202": {"Manufacturer": "Molex", "Manufacturer Part Number": "87831-1420", "LCSC": "C240854"},
    "SW201": {"Manufacturer": "XKB", "Manufacturer Part Number": "TS-1187A-B-A-B", "LCSC": "C318884"},
    "D201": {"Manufacturer": "KENTO", "Manufacturer Part Number": "KT-0603G", "LCSC": "C12624"},
    "FB": {"Manufacturer": "Sunlord", "Manufacturer Part Number": "GZ1608D601TF", "LCSC": "C1002"},
}

C100N = "CAP 100nF 10% 16V X7R 0402"
C4U7 = "CAP 4.7uF 10% 16V X5R 0603"


def vpart(sym, ref, x, y, value, desc, top, bottom, extra=None):
    """Vertical two-pin part (rotation 90): pin 2 on top, pin 1 below."""
    return Part(ref, sym, x, y, 90, value, {"Description": desc, **(extra or {})},
                {"2": top, "1": bottom}, stub=100)


def hpart(sym, ref, x, y, value, desc, left, right, stub=200):
    """Horizontal two-pin part: pin 1 left, pin 2 right."""
    return Part(ref, sym, x, y, 0, value, {"Description": desc}, {"1": left, "2": right}, stub=stub)


def cap_row(s, x_port, y_rail, rail, caps, pitch=600):
    """A rail wire at y_rail with its power port standing above the left end and
    vertical capacitors hanging from it, each with its own GND port."""
    xs = [x_port + 600 + i * pitch for i in range(len(caps))]
    for (ref, val, desc), x in zip(caps, xs):
        s.add(vpart(CAP, ref, x, y_rail - 400, val, desc, "~" + rail, "GND"))
        s.wire(s.end(ref, "2"), (x, y_rail))
    s.wire((x_port, y_rail), (xs[-1], y_rail))
    for x in xs[:-1]:
        s.junction(x, y_rail)
    s.wire((x_port, y_rail), (x_port, y_rail + 200))
    s.label(rail, x_port, y_rail + 200, "U")


def build():
    s = Sheet(PATH, POWER, PORTS, IO)

    # ================= USB ESD (U204), at the connector end of USB_DP/USB_DN =================
    # Added before U201 so the USB_DP/USB_DN ports sit at U204 and U201 carries net labels.
    s.add(Part("U204", SYM["TPD2E2U06_DRL"], 2600, 11400, 0, "TPD2E2U06DRLR",
               {**MPN["U204"], "Description": "2 channel USB 2.0 ESD protection, 1.5 pF, SOT-5X3"},
               {"3": "USB_DN", "5": "USB_DP", "1": None, "2": None, "4": "GND"}))

    # ================= U201 FT2232HL =================
    unused = ["22", "23", "24", "26", "27", "28", "29", "30", "32", "33", "34", "36",
              "40", "41", "43", "44", "45", "46", "48", "52", "53", "54", "55", "57", "58", "59", "60"]
    nets = {
        "8": "USB_DP", "7": "USB_DN",
        "2": "FT_OSCI", "3": "FT_OSCO", "6": "FT_REF", "14": "FT_RESET_N", "13": "~GND",
        "63": "EE_CS", "62": "EE_CLK", "61": "EE_DATA",
        "16": "FT_TCK", "17": "FT_TDI", "18": "FT_TDO", "19": "FT_TMS",   # Table 3.9 MPSSE
        "21": "~FT_TAG_ON",                                               # ADBUS4, see R219
        "38": "~FTDI_TXD", "39": "~FTDI_RXD",                             # Table 3.5 RS232
        "50": "~+3V3", "49": "~FT_VCORE", "12": "~FT_VCORE", "37": "~FT_VCORE", "64": "~FT_VCORE",
        "20": "~+3V3", "31": "~+3V3", "42": "~+3V3", "56": "~+3V3",
        "4": "~FT_VPHY", "9": "~FT_VPLL",
        **{p: "~GND" for p in ("1", "5", "11", "15", "25", "35", "47", "51", "10")},
        **{p: None for p in unused},
    }
    s.add(Part("U201", SYM["FT2232HL_LQFP64"], 4600, 11000, 0, "FT2232HL-REEL",
               {**MPN["U201"], "Description": "Dual high speed USB to UART/FIFO/MPSSE, LQFP-64"}, nets))

    # top supply pins: VREGIN, VREGOUT + VCORE, VCCIO (Figure 6.1)
    s.wire(s.end("U201", "50"), (5400, 11300), (5000, 11300), (5000, 11500))
    s.label("+3V3", 5000, 11500, "U")
    for p in ("49", "12", "37", "64"):
        x, y = s.end("U201", p)
        s.wire((x, y), (x, 11400))
    s.wire((5500, 11400), (5900, 11400))
    for x in (5600, 5700, 5800):
        s.junction(x, 11400)
    s.wire((5600, 11400), (5600, 11800))
    s.label("FT_VCORE", 5600, 11800, "U")
    for p in ("20", "31", "42", "56"):
        x, y = s.end("U201", p)
        s.wire((x, y), (x, 11400))
    s.wire((6100, 11400), (6400, 11400))
    for x in (6100, 6200, 6300):
        s.junction(x, 11400)
    s.wire((6100, 11400), (6100, 11700))
    s.label("+3V3", 6100, 11700, "U")

    # bottom ground pins (GND x8 and AGND) on one bus
    for p in ("1", "5", "11", "15", "25", "35", "47", "51", "10"):
        x, y = s.end("U201", p)
        s.wire((x, y), (x, 7000))
    s.wire((5400, 7000), (6300, 7000))
    for x in (5500, 5600, 5700, 5800, 5900, 6000, 6100, 6200):
        s.junction(x, 7000)
    s.wire((6200, 7000), (6200, 6800))
    s.label("GND", 6200, 6800, "D")

    # TEST to GND for normal operation (Table 3.3)
    s.wire(s.end("U201", "13"), (3400, 10100))
    s.label("GND", 3400, 10100, "L")

    # ADBUS4 = VCCO_TAG_ON in AMD's FTDI cable firmware, must be high or JTAG is disabled (Trenz wiki)
    s.add(vpart(RES, "R219", 8700, 10900, "10k", "RES 10k 1% 1/16W 0402 (ADBUS4 VCCO_TAG_ON high, Trenz wiki)",
                "+3V3", "~FT_TAG_ON"))
    s.wire(s.end("U201", "21"), (8700, 10500), s.end("R219", "1"))
    s.wire_label("FT_TAG_ON", 8100, 10500)

    # channel B UART to the FPGA sheet (Table 3.5: BDBUS0 TXD out, BDBUS1 RXD in)
    s.wire(s.end("U201", "38"), (8300, 9100))
    s.label("FTDI_TXD", 8300, 9100, "R")
    # R218 holds RXD at the UART idle level while the FPGA pins float (PUDC_B high), see the spec
    s.add(vpart(RES, "R218", 9300, 8700, "10k", "RES 10k 1% 1/16W 0402 (FTDI_RXD idle high during configuration)",
                "+3V3", "~FTDI_RXD"))
    s.wire(s.end("U201", "39"), (7800, 9000), (7800, 8300), (9800, 8300))
    s.wire(s.end("R218", "1"), (9300, 8300))
    s.junction(9300, 8300)
    s.label("FTDI_RXD", 9800, 8300, "R")

    # ---- decoupling (Figure 6.1): 4.7 uF at VREGOUT (3.3 uF minimum, 4.7 uF on FTDI's module), 100 nF per VCORE and VCCIO pin, 100 nF at VREGIN ----
    cap_row(s, 1000, 14600, "FT_VCORE", [
        ("C202", "4.7uF", C4U7 + " (U201 VREGOUT, FT_000061 p.50 minimum 3.3 uF, FT_000114 C2)"),
        ("C203", "100nF", C100N + " (U201 VCORE pin 12)"),
        ("C204", "100nF", C100N + " (U201 VCORE pin 37)"),
        ("C205", "100nF", C100N + " (U201 VCORE pin 64)")])
    cap_row(s, 1000, 13200, "+3V3", [
        ("C201", "100nF", C100N + " (U201 VREGIN pin 50)"),
        ("C206", "100nF", C100N + " (U201 VCCIO pin 20)"),
        ("C207", "100nF", C100N + " (U201 VCCIO pin 31)"),
        ("C208", "100nF", C100N + " (U201 VCCIO pin 42)"),
        ("C209", "100nF", C100N + " (U201 VCCIO pin 56)")])

    # ---- VPHY and VPLL filters: bead + 4.7 uF + 100 nF each (Figure 6.1, Mini Module Figure 5.1) ----
    fbd = "Ferrite bead 600R at 100MHz 200mA 0603"
    s.add(vpart(FB, "FB201", 9200, 13800, "600R", fbd + " (U201 VPHY filter)", "+3V3", "~FT_VPHY", MPN["FB"]))
    s.add(vpart(FB, "FB202", 9200, 12600, "600R", fbd + " (U201 VPLL filter)", "+3V3", "~FT_VPLL", MPN["FB"]))
    s.add(vpart(CAP, "C210", 8000, 13000, "4.7uF", C4U7 + " (U201 VPHY)", "~FT_VPHY", "GND"))
    s.add(vpart(CAP, "C211", 8600, 13000, "100nF", C100N + " (U201 VPHY pin 4)", "~FT_VPHY", "GND"))
    s.add(vpart(CAP, "C212", 8000, 11800, "4.7uF", C4U7 + " (U201 VPLL)", "~FT_VPLL", "GND"))
    s.add(vpart(CAP, "C213", 8600, 11800, "100nF", C100N + " (U201 VPLL pin 9)", "~FT_VPLL", "GND"))
    s.wire(s.end("U201", "4"), (6600, 13400), (9200, 13400), s.end("FB201", "1"))
    s.wire(s.end("U201", "9"), (6700, 12200), (9200, 12200), s.end("FB202", "1"))
    for c, y in (("C210", 13400), ("C211", 13400), ("C212", 12200), ("C213", 12200)):
        x, _ = s.end(c, "2")
        s.wire(s.end(c, "2"), (x, y))
        s.junction(x, y)
    s.tap("FT_VPHY", 7400, 13400, "U", 200)
    s.tap("FT_VPLL", 7400, 12200, "U", 200)

    # ---- REF 12k 1 % to GND (Table 3.3), RESET# 1k to +3V3 (Figure 6.1, Section 4.2) ----
    s.add(vpart(RES, "R201", 1200, 9800, "12k", "RES 12k 1% 1/16W 0402 (U201 REF, FT_000061 Table 3.3)",
                "FT_REF", "GND"))
    s.add(vpart(RES, "R202", 2000, 9800, "1k", "RES 1k 1% 1/16W 0402 (U201 RESET# pull-up, Figure 6.1)",
                "+3V3", "FT_RESET_N"))

    # ---- 12 MHz crystal, load capacitors 2 x (CL - Cstray), see the spec ----
    s.add(Part("Y201", SYM["E3SB_XTAL"], 1400, 8200, 0, "12MHz",
               {**MPN["Y201"], "Description": "Crystal 12 MHz, CL 20 pF, +/-10 ppm, ESR 50R max, 3225"},
               {"1": "~FT_OSCI", "3": "~FT_OSCO", "2": "GND", "4": "GND"}, stub=100))
    cx = "CAP 33pF 5% 50V C0G 0402"
    s.add(vpart(CAP, "C215", 900, 7700, "33pF", cx + " (Y201 load, OSCI)", "~FT_OSCI", "GND"))
    s.add(vpart(CAP, "C216", 3300, 7700, "33pF", cx + " (Y201 load, OSCO)", "~FT_OSCO", "GND"))
    s.wire(s.end("Y201", "1"), (900, 8100), s.end("C215", "2"))
    s.wire(s.end("Y201", "3"), (3300, 8100), s.end("C216", "2"))
    s.tap("FT_OSCI", 1100, 8100, "U", 200)
    s.tap("FT_OSCO", 3100, 8100, "U", 200)

    # ---- U202 93LC56B EEPROM (Table 3.4, Figure 7.1) ----
    s.add(Part("U202", SYM["93LC56B_OT"], 1800, 5200, 0, "93LC56BT-I/OT",
               {**MPN["U202"], "Description": "2 Kbit Microwire EEPROM, 16 bit words, SOT-23-6 (FT2232H config)"},
               {"5": "EE_CS", "4": "EE_CLK", "3": "EE_DATA", "1": "~EE_DO", "6": "+3V3", "2": "GND"}))
    s.add(vpart(RES, "R203", 1000, 6100, "10k", "RES 10k 1% 1/16W 0402 (EECS pull-up, Figure 6.1)", "+3V3", "EE_CS"))
    s.add(vpart(RES, "R204", 1600, 6100, "10k", "RES 10k 1% 1/16W 0402 (EECLK pull-up, Figure 6.1)", "+3V3", "EE_CLK"))
    s.add(vpart(RES, "R205", 3000, 5500, "10k", "RES 10k 1% 1/16W 0402 (EEPROM DO pull-up, Table 3.4)",
                "+3V3", "~EE_DO"))
    s.add(hpart(RES, "R206", 4000, 5100, "2.2k", "RES 2.2k 1% 1/16W 0402 (EEPROM DO to EEDATA, Table 3.4)",
                "~EE_DO", "EE_DATA"))
    s.add(vpart(CAP, "C214", 2600, 6200, "100nF", C100N + " (U202 VCC, Figure 7.1)", "+3V3", "GND"))
    s.wire(s.end("U202", "1"), s.end("R206", "1"))
    s.wire(s.end("R205", "1"), (3000, 5100))
    s.junction(3000, 5100)
    s.tap("EE_DO", 3400, 5100, "D", 200)

    # ================= JTAG: channel A MPSSE through 220R to the shared JTAG net =================
    rj = "RES 220R 1% 1/16W 0402 (FT2232H to JTAG isolation, see spec)"
    for i, sig in enumerate(("TCK", "TDI", "TDO", "TMS")):
        val, desc = ("330", "RES 330R 1% 1/16W 0402 (TDO to ADBUS2, margin with U202 blank, see spec)") if sig == "TDO" else ("220", rj)
        s.add(hpart(RES, f"R{207 + i}", 9600, 10800 - 400 * i, val, desc, f"FT_{sig}", f"JTAG_{sig}"))

    s.add(Part("J202", SYM["CONN_JTAG14_XILINX"], 11400, 10900, 0, "87831-1420",
               {**MPN["J202"], "Description": "2 mm 2x7 shrouded header, AMD JTAG pinout (DS593 Figure 14)"},
               {"1": None, "3": "GND", "5": "GND", "7": "GND", "9": "GND", "11": "GND", "13": None,
                "2": "~+3V3", "4": "JTAG_TMS", "6": "JTAG_TCK", "8": "JTAG_TDO", "10": "JTAG_TDI",
                "12": None, "14": None}, stub=300))
    s.wire(s.end("J202", "2"), (13400, 10800), (13400, 11200))
    s.label("+3V3", 13400, 11200, "U")  # VREF straight to VCCO_0, no series resistor (DS593 p.20)

    # ================= bank 0 support: PROGRAM_B, INIT_B, DONE (UG470 Figure 2-14) =================
    s.add(vpart(RES, "R211", 13400, 15400, "4.7k", "RES 4.7k 1% 1/16W 0402 (PROGRAM_B pull-up, UG470 Table 2-4)",
                "+3V3", "~FPGA_PROG_B"))
    s.add(vpart(RES, "R212", 13400, 14400, "4.7k", "RES 4.7k 1% 1/16W 0402 (INIT_B pull-up, UG470 Table 2-4)",
                "+3V3", "~FPGA_INIT_B"))
    s.add(vpart(RES, "R213", 13400, 13400, "330", "RES 330R 1% 1/16W 0402 (DONE pull-up, UG470 Figure 2-14)",
                "+3V3", "~FPGA_DONE"))
    s.add(Part("SW201", SYM["SW_TACT_TS1187A"], 11600, 14800, 180, "TS-1187A",
               {**MPN["SW201"], "Description": "Tactile switch SMD 5.1x5.1, PROGRAM_B (UG470 Table 2-4)"},
               {"A": "~FPGA_PROG_B", "B": "~FPGA_PROG_B", "C": "GND", "D": "GND"}, stub=100))
    s.wire(s.end("SW201", "A"), s.end("SW201", "B"))
    s.wire(s.end("SW201", "B"), (14800, 15000))
    s.junction(*s.end("SW201", "B"))
    s.wire(s.end("R211", "1"), (13400, 15000))
    s.junction(13400, 15000)
    s.label("FPGA_PROG_B", 14800, 15000, "R")
    s.wire(s.end("R212", "1"), (13400, 14000), (14800, 14000))
    s.label("FPGA_INIT_B", 14800, 14000, "R")
    # DONE LED: lit through R213 + R214 once DONE is released (see the spec for the VIH check)
    s.add(vpart(RES, "R214", 12200, 12600, "150", "RES 150R 1% 1/16W 0402 (DONE LED series)",
                "~FPGA_DONE", "~DONE_LED"))
    s.add(Part("D201", LED, 12200, 12000, 270, "Green",
               {**MPN["D201"], "Description": "LED green 0603, FPGA DONE"},
               {"2": "~DONE_LED", "1": "GND"}, stub=100))
    s.wire(s.end("R213", "1"), (13400, 13000))
    s.wire((12200, 13000), (14800, 13000))
    s.junction(13400, 13000)
    s.wire(s.end("R214", "2"), (12200, 13000))
    s.wire(s.end("R214", "1"), s.end("D201", "2"))
    s.tap("DONE_LED", 12200, 12300, "L", 200)
    s.label("FPGA_DONE", 14800, 13000, "R")

    # ================= U301 part 1: bank 0 configuration, JTAG and XADC =================
    s.add(Part("U301", XC7A, 16000, 12000, 0, "XC7A35T-1FTG256C",
               {**MPN["U301"], "Description": "AMD Artix-7 XC7A35T FPGA, FTG256, -1 speed grade"},
               {"L9": "FPGA_PROG_B", "K10": "FPGA_INIT_B", "H10": "FPGA_DONE", "E8": "CCLK",
                "M9": "~+3V3", "M10": "~GND", "M11": "~GND", "E7": "~+3V3", "F8": "~GND",
                "L7": "JTAG_TCK", "M7": "JTAG_TMS", "N7": "JTAG_TDI", "N8": "JTAG_TDO",
                "H8": "~GND", "J7": "~GND", "J8": "~GNDADC", "H7": "~GNDADC",
                "K8": "~GND", "K7": "~GND", "G8": "~+1V8_VCCADC", "G7": "~GNDADC",
                "L6": "~+3V3"}, part=1))
    # VCCO_0 with its own 47 uF (UG483 Table 2-2, bank 0 column)
    s.add(vpart(CAP, "C220", 18400, 12800, "47uF", "CAP 47uF 20% 10V X5R 1206 (U301 VCCO_0, UG483 Table 2-2)",
                "~+3V3", "GND"))
    s.wire(s.end("U301", "L6"), (17000, 13200), (18400, 13200), s.end("C220", "2"))
    s.tap("+3V3", 17000, 13200, "U", 200)
    # mode pins M[2:0] = 001 master SPI (UG470 Table 2-2), CFGBVS to VCCO_0 (Table 2-4), VCCBATT to GND
    s.wire(s.end("U301", "M9"), (14200, 11400), (14200, 11600))
    s.label("+3V3", 14200, 11600, "U")
    s.wire(s.end("U301", "M10"), (14400, 11300), (14400, 11100))
    s.label("GND", 14400, 11100, "D")
    s.wire(s.end("U301", "M11"), (15000, 11200), (15000, 11300))
    s.junction(15000, 11300)
    s.wire(s.end("U301", "E7"), (15200, 11000))
    s.label("+3V3", 15200, 11000, "L")
    s.wire(s.end("U301", "F8"), (15700, 10900), (15700, 10600))
    s.label("GND", 15700, 10600, "D")
    # unused VP/VN and DXP/DXN to GND (UG480 Table 1-1, UG475 Table 1-12)
    s.wire(s.end("U301", "H8"), (19600, 11400))
    s.wire(s.end("U301", "J7"), (18200, 11300), (18200, 11400))
    s.junction(18200, 11400)
    s.wire(s.end("U301", "K7"), (19600, 10800))
    s.wire(s.end("U301", "K8"), (18200, 10900), (18200, 10800))
    s.junction(18200, 10800)
    s.wire((19600, 11400), (19600, 10600))
    s.junction(19600, 10800)
    s.label("GND", 19600, 10600, "D")
    # VREFP and VREFN to GNDADC: on-chip reference (UG480 Table 1-1 and Figure 6-1)
    s.wire(s.end("U301", "H7"), (18800, 11100))
    s.wire(s.end("U301", "J8"), (18300, 11200), (18300, 11100))
    s.junction(18300, 11100)
    s.label("GNDADC", 18800, 11100, "R")
    # VCCADC from +1V8_VCCADC with 100 nF and 470 nF to GNDADC at the balls (UG480 Figure 6-1)
    s.add(vpart(CAP, "C219", 18900, 9600, "100nF", C100N + " (VCCADC_0 to GNDADC_0, at the balls, UG480 Fig. 6-1)",
                "~+1V8_VCCADC", "~GNDADC"))
    s.add(vpart(CAP, "C218", 19300, 9600, "470nF", "CAP 470nF 10% 16V X5R 0402 (VCCADC_0 to GNDADC_0, UG480 Fig. 6-1)",
                "~+1V8_VCCADC", "~GNDADC"))
    s.wire(s.end("U301", "G8"), (18500, 10600), (18500, 10000), (19800, 10000))
    s.wire(s.end("C219", "2"), (18900, 10000))
    s.wire(s.end("C218", "2"), (19300, 10000))
    s.junction(18900, 10000)
    s.junction(19300, 10000)
    s.label("+1V8_VCCADC", 19800, 10000, "R")
    s.wire(s.end("U301", "G7"), (18100, 10500), (18100, 9200), (19300, 9200), s.end("C218", "1"))
    s.wire(s.end("C219", "1"), (18900, 9200))
    s.junction(18900, 9200)
    s.tap("GNDADC", 18500, 9200, "D", 200)

    # ================= U203 W25Q128JV, master SPI x4 (UG470 Figure 2-14) =================
    s.add(Part("U203", SYM["W25Q128JVS_SOIC8"], 15000, 6600, 0, "W25Q128JVSIQ",
               {**MPN["U203"], "Description": "128 Mb quad SPI flash, QE fixed at 1, SOIC-8 208 mil (FPGA config)"},
               {"1": "QSPI_CS_N", "6": "CCLK", "5": "QSPI_DQ0", "2": "QSPI_DQ1", "3": "QSPI_DQ2", "7": "QSPI_DQ3",
                "8": "+3V3", "4": "GND"}))
    s.add(vpart(CAP, "C217", 16400, 7400, "100nF", C100N + " (U203 VCC)", "+3V3", "GND"))
    s.add(vpart(RES, "R215", 13600, 8200, "2.2k", "RES 2.2k 1% 1/16W 0402 (FCS_B pull-up, 4.7k or less, UG470 Table 2-4)",
                "+3V3", "QSPI_CS_N"))
    s.add(vpart(RES, "R216", 14200, 8200, "4.7k", "RES 4.7k 1% 1/16W 0402 (D02 pull-up, UG470 Table 2-4)",
                "+3V3", "QSPI_DQ2"))
    s.add(vpart(RES, "R217", 14800, 8200, "4.7k", "RES 4.7k 1% 1/16W 0402 (D03 pull-up, UG470 Table 2-4)",
                "+3V3", "QSPI_DQ3"))
    s.port_row(["QSPI_CS_N", "QSPI_DQ0", "QSPI_DQ1", "QSPI_DQ2", "QSPI_DQ3"], 19600, 7400, "R", pitch=300)

    notes = [
        "NOTES",
        "1. U201 FT2232H, bus powered wiring of FT_000061 Figure 6.1 from +3V3. Channel A MPSSE is the JTAG cable",
        "   (UG908 program_ftdi writes U202 and sets the Manufacturer field to Xilinx). Channel B is the UART.",
        "2. ADBUS0 TCK, ADBUS1 TDI, ADBUS2 TDO, ADBUS3 TMS (FT_000061 Table 3.9). R207-R210 (220R, TDO 330R) keep a clash with an",
        "   AMD cable on J202 under 14 mA. Run TCK at 15 MHz or less, 10 MHz or less with an idle cable on J202.",
        "   R219 holds ADBUS4 high (VCCO_TAG_ON, enables JTAG). ADBUS5 to ADBUS7 open: output enable and processor resets, not needed here.",
        "3. J202 VREF straight to +3V3 (VCCO_0), no resistor (DS593 p.20). PGND, HALT and pins 1, 12 left open.",
        "4. Master SPI x4: M[2:0] = 001, CFGBVS = VCCO_0 = 3.3 V. Pull-ups per UG470 Figure 2-14 and Table 2-4.",
        "5. D201 lights when DONE is released: 330R + 150R keep DONE at about 2.7 V, above the 2.0 V VIH.",
        "6. XADC unused except on-chip sensors: VREFP/VREFN to GNDADC, VP/VN and DXP/DXN to GND, VCCBATT to GND.",
        "7. C220 is the 47 uF UG483 Table 2-2 gives bank 0 in its own column. C218 and C219 sit at the XADC balls.",
        "8. PUDC_B is tied high on the FPGA sheet, so bank I/O float until configuration ends. R215-R217 hold /CS, IO2",
        "   and IO3, and R218 holds the UART line idle. MOSI/IO0 floats after the read command, which the flash ignores.",
        "9. Layout: U204 next to J101, 90R USB pair; Y201 and C215/C216 tight to pins 2/3; J202 near the FPGA.",
        "   CCLK and QSPI traces short and point to point, no termination fitted (UG470 Figure 2-14 notes 4 and 6).",
        "10. Bring up: measure TCK on a long MPSSE shift; it must be within 30 ppm. If not, change C215 and C216.",
        "    Write U202 with program_ftdi only. FT_PROG has made Vivado lose the cable (Trenz wiki).",
        "11. Values and sources: docs/sheet_specs/02_Config_JTAG_USB.md.",
    ]
    for i, line in enumerate(notes):
        s.text(5000, 4200 - 200 * i, line)
    return s
