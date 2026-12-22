"""Sheet 07 Ethernet: RTL8211F-CG gigabit PHY on RGMII at 3.3 V, 25 MHz crystal, HR911130A MagJack.

Values come from the RTL8211F(I)-CG datasheet Rev. 1.7 (Track ID JATR-8275-15) unless a
comment names another source. The switching regulator capacitors come from the Rev. 1.1
draft of the same datasheet (Section 9.1, Figure 10, Table 50), as docs/power_tree.md 5A
explains. Values the datasheet does not give (RSET, per pin decoupling, the centre tap
capacitor, the crystal load capacitors) are explained in docs/sheet_specs/07_Ethernet.md
together with the reference designs they were checked against, and listed there as open
questions.

RXC, RXCTL and RXD0 to RXD3 leave U701 through 22 ohm series resistors. The PHY side nets are
PHY_RXC, PHY_RX_CTL and PHY_RXD0 to PHY_RXD3 and carry the straps; the FPGA side nets are the
RGMII_RX ports. R722 is a 0 ohm position in series with XTAL_OUT.

TXC, TXCTL and TXD0 to TXD3 pass R723 to R728 (49.9 ohm) right at U301. The value comes from the simulation in
tools/si with the IBIS model of the FPGA (docs/design_log.md, December 22, 2026). The PHY side nets are PHY_TXC,
PHY_TX_CTL and PHY_TXD0 to PHY_TXD3.

Strap summary (Rev 1.7 Tables 10 and 11, Section 7.9 Figure 5), latched during power up or reset:
  PHYAD[2:0] = 001   RXD3 up, RXC down, RXCTL down
  PLLOFF = 0         RXD2 down
  TXDLY = 1          RXD1 up    (Artix-7 HR banks have no ODELAY, UG471 v1.10 p.134)
  RXDLY = 1          RXD0 up
  CFG_EXT = 1        LED0 up    (RGMII pads from the external DVDD_RG = +3V3)
  CFG_LDO = 00       LED1 down, LED2 down (external pad supply is 3.3 V; LED1 and LED2 drive active high)
"""

from core import Part, Sheet
from interface import POWER_NETS, ports
from symbols_generic import CAP, IND, RES
from symbols_ic import SYM

PATH = r"C:\Users\Public\Documents\Altium\Artix7_DAQ\07_Ethernet.SchDoc"
POWER = dict(POWER_NETS)
POWER["+1V0_PHY"] = "bar"  # sheet only rail: U701 REG_OUT through L701, feeds only AVDD10 and DVDD10 (Section 9.1)
PORTS, IO = ports("sheet_07_ethernet")

MPN = {
    "U701": {"Manufacturer": "Realtek", "Manufacturer Part Number": "RTL8211F-CG", "LCSC": "C187932"},
    "J701": {"Manufacturer": "HanRun", "Manufacturer Part Number": "HR911130A", "LCSC": "C54408"},
    "Y701": {"Manufacturer": "Lucki", "Manufacturer Part Number": "L327S250L11L", "LCSC": "C5261161"},
    "L701": {"Manufacturer": "Coilcraft", "Manufacturer Part Number": "XGL4030-222MEC", "LCSC": "C6616463"},
}

C100N = "CAP 100nF 10% 16V X7R 0402"
C4U7 = "CAP 4.7uF 10% 16V X5R 0603"
CXTAL = "CAP 18pF 5% 50V C0G 0402"
R4K7 = "RES 4.7k 1% 1/16W 0402"
R22 = "RES 22R 1% 1/16W 0402"
R49R9 = "RES 49.9R 1% 1/16W 0402"


def vpart(sym, ref, x, y, value, desc, top, bottom):
    """Vertical two-pin part (rotation 90): pin 2 on top, pin 1 below."""
    return Part(ref, sym, x, y, 90, value, {"Description": desc}, {"2": top, "1": bottom}, stub=100)


def cap_row(s, x_port, y_rail, rail, caps, pitch=600):
    """A rail wire at y_rail with its power port standing above the left end, and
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


def strap(s, ref, x, y, value, desc, net, up, func):
    """Strap, pull up or pull down resistor centred at (x, y) with the signal side
    brought out to a horizontal net label. up: resistor to +3V3 (label below),
    otherwise to GND (label above)."""
    if up:
        s.add(vpart(RES, ref, x, y, value, desc, "+3V3", "~" + net))
        yl = y - 400
        s.wire(s.end(ref, "1"), (x, yl), (x + 200, yl))
        if func:
            s.text(x + 200, yl - 300, func)
    else:
        s.add(vpart(RES, ref, x, y, value, desc, "~" + net, "GND"))
        yl = y + 400
        s.wire(s.end(ref, "2"), (x, yl), (x + 200, yl))
        if func:
            s.text(x + 200, yl + 300, func)
    s.label(net, x + 200, yl, "R")


def build():
    s = Sheet(PATH, POWER, PORTS, IO)

    # ---------------- U701 RTL8211F-CG ----------------
    XP, YP = 7200, 11600
    s.add(Part("U701", SYM["RTL8211F_QFN40"], XP, YP, 0, "RTL8211F-CG",
               {**MPN["U701"], "Description": "Gigabit Ethernet PHY, RGMII, internal 1.0 V switching regulator, QFN-40 5x5"},
               {
                   # RGMII from and to U301 bank 14 (Table 3); TX comes through 49.9 ohm at U301, RX leaves through 22 ohm
                   "20": "PHY_TXC", "19": "PHY_TX_CTL", "18": "PHY_TXD0", "17": "PHY_TXD1",
                   "16": "PHY_TXD2", "15": "PHY_TXD3",
                   "27": "~PHY_RXC", "26": "~PHY_RX_CTL", "25": "~PHY_RXD0", "24": "~PHY_RXD1",
                   "23": "~PHY_RXD2", "22": "~PHY_RXD3",
                   # management, interrupt, reset (Tables 4 and 5)
                   "13": "PHY_MDC", "14": "PHY_MDIO", "31": "PHY_INT_N", "12": "PHY_RST_N",
                   # clock (Table 2): crystal on XTAL_IN and XTAL_OUT, CLKOUT unused and floating
                   "36": "~PHY_XTAL_IN", "37": "~PHY_XTAL_OUT", "35": None,
                   # MDI straight to the MagJack (Table 1, internal termination per Section 7.7)
                   "1": "~ETH_MDI0_P", "2": "~ETH_MDI0_N", "4": "~ETH_MDI1_P", "5": "~ETH_MDI1_N",
                   "6": "~ETH_MDI2_P", "7": "~ETH_MDI2_N", "9": "~ETH_MDI3_P", "10": "~ETH_MDI3_N",
                   # LED and pad supply straps (Tables 6, 7, 10, 11 and Section 7.9)
                   "32": "PHY_LED0", "33": "PHY_LED1", "34": "PHY_LED2",
                   # regulator and reference (Table 8)
                   "39": "~PHY_RSET", "30": "~PHY_REG_OUT",
                   # supplies (Table 9): DVDD_RG on +3V3 because CFG_EXT = 1 and CFG_LDO = 00
                   "11": "+3V3", "40": "+3V3", "29": "+3V3", "28": "+3V3",
                   "3": "+1V0_PHY", "8": "+1V0_PHY", "38": "+1V0_PHY", "21": "+1V0_PHY",
                   "41": "GND",
               }))
    xr = XP + 3500  # right pin ends

    # ---------------- MAC interface ports (U301 bank 14, LVCMOS33) ----------------
    s.text(1100, 14100, "MAC INTERFACE TO U301 BANK 14 (3.3 V)")
    # transmit lines: port, 49.9 ohm at the U301 ball, label to the U701 pin. Pin 1 of each resistor is the U301 side.
    # Two columns, so that designators and values fit between rows 200 mil apart
    for i, k in enumerate(["TXC", "TX_CTL", "TXD0", "TXD1", "TXD2", "TXD3"]):
        ref, y = f"R{723 + i}", 13600 - 200 * i
        s.add(Part(ref, RES, 3300 + 800 * (i % 2), y, 0, "49.9",
                   {"Description": f"{R49R9} (RGMII_{k} series, at the U301 ball)"}, {"1": "~RGMII_" + k, "2": "~PHY_" + k}))
        s.wire(s.end(ref, "1"), (2400, y))
        s.label("RGMII_" + k, 2400, y, "L")
        s.wire(s.end(ref, "2"), (4800, y))
        s.label("PHY_" + k, 4800, y, "R")
    s.port_row(["PHY_MDC", "PHY_MDIO", "PHY_INT_N", "PHY_RST_N"], 2600, 12200, "L")

    # ---------------- RGMII receive outputs: U701 pin, strap node, 22 ohm, port ----------------
    # The six pins sit 100 mil apart. Each line steps to its own 300 mil row, the outer lines
    # nearest U701, so no line crosses another. Pin 2 of each resistor is the U701 side.
    xres = 4300
    rx = [("R716", "27", "PHY_RXC", "RGMII_RXC", 11300, 5800),
          ("R717", "26", "PHY_RX_CTL", "RGMII_RX_CTL", 11000, 5700),
          ("R718", "25", "PHY_RXD0", "RGMII_RXD0", 10700, 5600),
          ("R719", "24", "PHY_RXD1", "RGMII_RXD1", 10400, 5600),
          ("R720", "23", "PHY_RXD2", "RGMII_RXD2", 10100, 5700),
          ("R721", "22", "PHY_RXD3", "RGMII_RXD3", 9800, 5800)]
    for ref, pin, inner, port, y, xv in rx:
        s.add(Part(ref, RES, xres, y, 0, "22", {"Description": f"{R22} ({port} series, at U701 pin {pin})"},
                   {"2": "~" + inner, "1": "~" + port}))
        pe = s.end("U701", pin)
        s.wire(pe, (xv, pe[1]), (xv, y), s.end(ref, "2"))
        s.label(inner, xres + 500, y, "R")
        s.wire(s.end(ref, "1"), (2400, y))
        s.label(port, 2400, y, "L")

    # ---------------- 1.0 V switching regulator output and RSET ----------------
    # RSET (pin 39) to GND. Realtek gives no value; 2.49k 1% is what every reference design on file uses.
    s.add(vpart(RES, "R701", xr + 500, YP - 1800, "2.49k",
                "RES 2.49k 1% 1/16W 0402 (RSET, U701 pin 39, value from reference designs)", "~PHY_RSET", "GND"))
    s.wire((xr, YP - 1400), (xr + 500, YP - 1400), s.end("R701", "2"))
    # REG_OUT (pin 30) -> L701 -> +1V0_PHY with 4.7 uF + 0.1 uF X5R (Rev 1.1 Section 9.1.1, Figure 10)
    yl = YP - 2800
    s.add(Part("L701", IND, xr + 500, yl, 0, "2.2uH",
               {**MPN["L701"], "Description": "Inductor 2.2uH 20% 15 mOhm XGL4030 (REG_OUT, Rev 1.7 Table 8, at least 600 mA per Rev 1.1 Table 50)"},
               {"1": "~PHY_REG_OUT", "2": "~+1V0_PHY"}))
    s.wire((xr, YP - 1500), (xr + 100, YP - 1500), (xr + 100, yl), s.end("L701", "1"))
    s.label("PHY_REG_OUT", xr + 100, yl + 400, "U")
    xc1, xc2 = xr + 1100, xr + 1700
    s.add(vpart(CAP, "C706", xc1, yl - 400, "4.7uF",
                f"{C4U7} (Cout1, within 200 mil of L701, Rev 1.1 Figure 10)", "~+1V0_PHY", "GND"))
    s.add(vpart(CAP, "C707", xc2, yl - 400, "100nF",
                f"{C100N} (Cout2, within 200 mil of L701, Rev 1.1 Figure 10)", "~+1V0_PHY", "GND"))
    s.wire(s.end("L701", "2"), (xc1, yl), (xc2, yl))
    s.wire(s.end("C706", "2"), (xc1, yl))
    s.wire(s.end("C707", "2"), (xc2, yl))
    s.junction(xc1, yl)
    s.wire((xc2, yl), (xc2, yl + 300))
    s.junction(xc2, yl)
    s.label("+1V0_PHY", xc2, yl + 300, "U")
    s.text(xr + 300, yl - 1300, "REG_OUT feeds only AVDD10 and DVDD10 (Section 9.1).")
    s.text(xr + 300, yl - 1500, "L701 within 200 mil of pin 30, C706 and C707 within 200 mil of L701.")

    # ---------------- J701 HanRun HR911130A ----------------
    XJ = 14000
    s.add(Part("J701", SYM["HR911130A"], XJ, YP, 0, "HR911130A",
               {**MPN["J701"], "Description": "RJ45 with 1000BASE-T magnetics, Bob Smith termination, green and yellow LEDs, through hole"},
               {"2": "~ETH_MDI0_P", "3": "~ETH_MDI0_N", "4": "~ETH_MDI1_P", "7": "~ETH_MDI1_N",
                "5": "~ETH_MDI2_P", "6": "~ETH_MDI2_N", "8": "~ETH_MDI3_P", "9": "~ETH_MDI3_N",
                "1": "~ETH_CT",
                "11": "PHY_LED2", "12": "LED_GRN_K", "14": "PHY_LED1", "13": "LED_YEL_K",
                "10": "~GND", "SH1": "~GND", "SH2": "~GND"}))
    # MDI pairs: PHY right pins and J701 left pins share their rows, so each pair is a straight wire
    for p_phy, p_j in (("1", "2"), ("2", "3"), ("4", "4"), ("5", "7"), ("6", "5"), ("7", "6"), ("9", "8"), ("10", "9")):
        s.wire(s.end("U701", p_phy), s.end("J701", p_j))
    # chip side centre taps (pin 1) to GND through 100 nF (Radxa ROCK 3A; datasheet and HanRun silent)
    ct = s.end("J701", "1")
    s.add(vpart(CAP, "C714", XJ - 500, ct[1] - 900, "100nF",
                f"{C100N} (J701 pin 1 chip side centre taps to GND)", "~ETH_CT", "GND"))
    s.wire(ct, (XJ - 500, ct[1]), s.end("C714", "2"))
    s.label("ETH_CT", XJ - 500, ct[1] - 600, "U")
    # pin 10 (Bob Smith node behind the jack's 1000 pF 2 kV) and both shield legs to GND, like the USB C shell
    p10 = s.end("J701", "10")
    sh1, sh2 = s.end("J701", "SH1"), s.end("J701", "SH2")
    yg = sh1[1] - 300
    s.wire(sh1, (sh1[0], yg))
    s.wire(sh2, (sh2[0], yg))
    s.wire(p10, (p10[0] + 200, p10[1]), (p10[0] + 200, yg), (sh1[0], yg))
    s.junction(sh2[0], yg)
    s.tap("GND", XJ + 1300, yg, "D", 200)
    s.text(XJ - 300, YP + 300, "J701 green LED = U701 LED2 (1000M), yellow LED = U701 LED1 (100M)")
    # LED series resistors on the cathodes (Section 7.9 Figure 5, LED + 510 ohm to GND for active high)
    s.text(16500, 10500, "J701 LED RESISTORS (Figure 5)")
    strap(s, "R714", 16800, 9800, "510", "RES 510R 1% 1/16W 0402 (J701 green LED cathode, Figure 5)",
          "LED_GRN_K", False, "")
    strap(s, "R715", 18300, 9800, "510", "RES 510R 1% 1/16W 0402 (J701 yellow LED cathode, Figure 5)",
          "LED_YEL_K", False, "")

    # ---------------- 25 MHz crystal ----------------
    xc, yc = 4200, 8600
    s.add(Part("Y701", SYM["XTAL25_L327S250L11L"], xc, yc, 0, "25MHz",
               {**MPN["Y701"], "Description": "Crystal 25 MHz fundamental, CL 12 pF, ESR 20 ohm, +/-10 ppm, +/-20 ppm -40 to 85 C, 3225"},
               {"1": "~PHY_XTAL_IN", "3": "~XTAL_OUT_Y701", "2": "GND", "4": "GND"}))
    xa, xb = xc - 500, xc + 2100
    ya = yc - 100
    s.add(vpart(CAP, "C712", xa, ya - 500, "18pF", f"{CXTAL} (XTAL_IN load, see spec for the calculation)",
                "~PHY_XTAL_IN", "GND"))
    s.add(vpart(CAP, "C713", xb, ya - 500, "18pF", f"{CXTAL} (XTAL_OUT load, see spec for the calculation)",
                "~XTAL_OUT_Y701", "GND"))
    # R722: 0 ohm position between U701 XTAL_OUT and the crystal, so a real value can cut the drive level
    s.add(vpart(RES, "R722", xb, ya + 500, "0",
                "RES 0R 0402 (XTAL_OUT series position, raise if the crystal drive level is too high)",
                "~PHY_XTAL_OUT", "~XTAL_OUT_Y701"))
    s.wire(s.end("U701", "36"), (xa, s.end("U701", "36")[1]), (xa, ya))
    s.wire(s.end("Y701", "1"), (xa, ya), s.end("C712", "2"))
    s.junction(xa, ya)
    s.wire(s.end("U701", "37"), (xb, s.end("U701", "37")[1]), s.end("R722", "2"))
    s.wire(s.end("R722", "1"), (xb, ya))
    s.wire(s.end("Y701", "3"), (xb, ya), s.end("C713", "2"))
    s.junction(xb, ya)
    s.label("PHY_XTAL_IN", xa + 1200, s.end("U701", "36")[1], "R")
    s.tap("PHY_XTAL_OUT", xb, ya + 800, "L", 100)
    s.tap("XTAL_OUT_Y701", xb, ya + 200, "R", 100)
    s.text(3900, 9000, "25 MHz CRYSTAL (Table 56)")

    # ---------------- supply decoupling ----------------
    s.text(4000, 14400, "SUPPLY DECOUPLING. Each 0.1 uF at its own pin, C701 and C702 within 200 mil of DVDD33 pin 29.")
    cap_row(s, 4000, 15800, "+3V3", [
        ("C701", "4.7uF", f"{C4U7} (Cin1, DVDD33 pin 29, Rev 1.1 Figure 10)"),
        ("C702", "100nF", f"{C100N} (Cin2, DVDD33 pin 29, Rev 1.1 Figure 10)"),
        ("C703", "100nF", f"{C100N} (DVDD_RG pin 28)"),
        ("C715", "4.7uF", f"{C4U7} (DVDD_RG pin 28 bulk)"),
        ("C704", "100nF", f"{C100N} (AVDD33 pin 11)"),
        ("C705", "100nF", f"{C100N} (AVDD33 pin 40)"),
    ])
    cap_row(s, 8400, 15800, "+1V0_PHY", [
        ("C708", "100nF", f"{C100N} (AVDD10 pin 3)"),
        ("C709", "100nF", f"{C100N} (AVDD10 pin 8)"),
        ("C710", "100nF", f"{C100N} (AVDD10 pin 38)"),
        ("C711", "100nF", f"{C100N} (DVDD10 pin 21)"),
    ])

    # ---------------- straps, pull ups and pull downs ----------------
    s.text(13800, 16100, "HARDWARE STRAPS (latched during power up or reset) AND PULL UPS TO +3V3")
    xs = [14000 + 1200 * i for i in range(6)]
    up = [
        ("R702", "4.7k", f"{R4K7} (RXD3 strap, PHYAD0 = 1)", "PHY_RXD3", "PHYAD0 = 1"),
        ("R703", "4.7k", f"{R4K7} (RXD1 strap, TXDLY = 1)", "PHY_RXD1", "TXDLY = 1"),
        ("R704", "4.7k", f"{R4K7} (RXD0 strap, RXDLY = 1)", "PHY_RXD0", "RXDLY = 1"),
        ("R705", "4.7k", f"{R4K7} (LED0 strap, CFG_EXT = 1)", "PHY_LED0", "CFG_EXT = 1"),
        ("R706", "1.5k", "RES 1.5k 1% 1/16W 0402 (MDIO pull up, Section 7.11.2)", "PHY_MDIO", "MDIO 1.5k"),
        ("R707", "4.7k", f"{R4K7} (INTB/PMEB pull up, Section 7.4)", "PHY_INT_N", "INTB 4.7k"),
    ]
    for (ref, val, desc, net, func), x in zip(up, xs):
        strap(s, ref, x, 15300, val, desc, net, True, func)
    s.text(13800, 12400, "STRAPS AND PULL DOWNS TO GND")
    down = [
        ("R708", "4.7k", f"{R4K7} (RXC strap, PHYAD1 = 0)", "PHY_RXC", "PHYAD1 = 0"),
        ("R709", "4.7k", f"{R4K7} (RXCTL strap, PHYAD2 = 0)", "PHY_RX_CTL", "PHYAD2 = 0"),
        ("R710", "4.7k", f"{R4K7} (RXD2 strap, PLLOFF = 0)", "PHY_RXD2", "PLLOFF = 0"),
        ("R711", "4.7k", f"{R4K7} (LED1 strap, CFG_LDO0 = 0)", "PHY_LED1", "CFG_LDO0 = 0"),
        ("R712", "4.7k", f"{R4K7} (LED2 strap, CFG_LDO1 = 0)", "PHY_LED2", "CFG_LDO1 = 0"),
        ("R713", "1k", "RES 1k 1% 1/16W 0402 (PHYRSTB pull down, holds reset until U301 drives it)",
         "PHY_RST_N", "PHYRSTB 1k"),
    ]
    for (ref, val, desc, net, func), x in zip(down, xs):
        strap(s, ref, x, 13300, val, desc, net, False, func)

    # ---------------- notes ----------------
    notes = [
        "NOTES",
        "1. U701 RTL8211F-CG, datasheet Rev. 1.7. RGMII pads run from DVDD_RG = +3V3 (CFG_EXT = 1, CFG_LDO = 00, Tables 10 and 11) to match U301 bank 14 at 3.3 V.",
        "2. Straps latch during power up or reset (Section 6). PHY address 1. PLLOFF 0 keeps the PLL running in ALDPS. Rev 1.7 documents no register for the RGMII delays.",
        "3. TXDLY = 1. Artix-7 has only HR banks and HR banks have no ODELAY (UG471 v1.10 p.134), so U301 sends TXC edge aligned with ODDR and U701 adds 2 ns.",
        "4. RXDLY = 1. U701 delays RXC by 2 ns and gives at least 1.2 ns setup and hold at its pins (Table 60). U301 needs 1.76 ns hold with BUFIO (DS181 Table 47, -1),",
        "   so IDELAYE2 on RX_CTL and RXD0 to RXD3 is required, 0.56 to 1.58 ns, centre 1.07 ns, about 14 taps at 200 MHz.",
        "5. R716 to R721 (22 ohm) sit at U701 with the straps on the U701 side. R723 to R728 (49.9 ohm, from the simulation in tools/si) sit at U301, whose TX pins use DRIVE 16 and SLEW FAST.",
        "   U301 keeps the RGMII RX pins as inputs with no PULLUP or PULLDOWN. PUDC_B is tied high on the FPGA sheet, so the pins float during configuration (UG470 Table 2-4).",
        "6. PHY_RST_N. R713 1k holds PHYRSTB low until U301 is configured. Realtek gives no value for the internal pull up, and 1k works down to 3.4 k of it. U301 drives the pin with at least 4 mA.",
        "   U301 then holds it low at least 10 ms, releases it, and waits for PHY_INT_N to go low (register accessible interrupt, on by default) before MDIO access.",
        "   Without the interrupt, wait for the 1.0 V rise, then 72 ms and 100 ms more (Section 7.17 footnote, Table 53 note 6).",
        "7. MDIO 1.5k pull up (Section 7.11.2). MDC up to 12.5 MHz (Table 59, t3 = 80 ns). INTB/PMEB is open drain with a 4.7k pull up to 3.3 V (Section 7.4).",
        "8. LEDs (Section 7.9 Figure 5). LED0 is pulled up, so it is active low, and drives no LED. LED1 and LED2 are pulled down, so they drive active high.",
        "   LED2 (1000M link) lights the green J701 LED and LED1 (100M link) the yellow one, each through 510 ohm to GND. U301 may change the functions (Page 0xd04 Reg 16).",
        "9. REG_OUT feeds only AVDD10 and DVDD10 (Section 9.1). Layout per Rev 1.1 Section 9.1.1. DVDD33 trace wider than 40 mil, REG_OUT trace wider than 60 mil,",
        "   L701 and C701 on the U701 side, no vias in the DVDD33 and REG_OUT traces, C701 and C702 within 200 mil of pin 29.",
        "10. RSET 2.49k 1% comes from reference designs. Rev 1.1, 1.4 and 1.7 give no value (open question in the spec).",
        "11. Y701 CL 12 pF. C712 = C713 = 2 x CL - Cpar, with Cpar (XTAL pin + trace, per side) 1 to 9.8 pF in the reference designs. 18 pF centres that range. Check at bring up (spec).",
        "    Check the frequency on the first board at CLKOUT pin 35 (125 MHz by default) against the 18 ppm left after crystal tolerance, stability and aging.",
        "    R722 is a 0 ohm position in series with XTAL_OUT. Fit a real value if the crystal drive level turns out too high.",
        "12. MDI pairs as 100 ohm differential pairs, U701 straight to J701, no series parts (internal termination, Section 7.7).",
        "13. J701 pin 1 joins the four chip side centre taps and goes to GND through C714. Pin 10 (Bob Smith node, behind 1000 pF 2 kV inside the jack)",
        "    and both shield legs go to GND, as the USB C shell does on sheet 01.",
        "14. CLKOUT is unused and stays open (Table 2). U301 may clear PHYCR2 bit 0 (Page 0xa43 Reg 25) to stop it.",
        "15. +3V3 rises in 1.65 ms, inside Table 53 Rt1 (0.5 to 100 ms). After a power off, +3V3 and +1V0_PHY must both reach 0 V and stay off at least 100 ms (Rt2, note 2).",
    ]
    for i, line in enumerate(notes):
        s.text(700, 6900 - 250 * i, line)
    return s
