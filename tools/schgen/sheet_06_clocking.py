"""Sheet 06: the two LVDS oscillators and their receiver networks.

Y601 (YXC OB3225125MLDB6SI-00, 125 MHz LVDS) clocks the ADS4245. The line ends in
100 ohm and two 0.1 uF series capacitors at U501 CLKP/CLKM, as SBAS533E Figure 8-11
shows; the ADC biases its clock pins to VCM through internal 5 kOhm (Section 8.3.2).
Y602 (YXC OB2EL89CLIB112YLC-100M, 100 MHz LVDS) is the MIG and system clock on a
bank 35 clock pair at VCCO 1.35 V. It is AC coupled and biased to VCCO/2 as UG586 v4.2
Figure 65 (PDF page 189) and UG471 v1.10 Figure 1-72 (PDF page 93) show: 100 nF CAC,
four 10k RBIAS from +1V35 and GND, 100 ohm RDIFF at the FPGA pins, DIFF_TERM unused.
Both oscillators get 0.1 uF at VDD and the 10 uF of the YSO230LR LVDS test circuit
(datasheet p.3); OE is tied to VDD (p.1 and p.2: OE high enables, OE = GND disables).
R607 is an unfitted position across the Y602 outputs, a DC path if bring up needs one.
The receiver-side parts are drawn here but sit at U501 and U301 on the board; the
ADC and FPGA sheets wire the port nets straight to the pins. Design record:
docs/sheet_specs/06_Clocking.md.
"""

from core import Part, Sheet
from interface import POWER_NETS, ports
from symbols_generic import CAP, RES
from symbols_ic import IC

PATH = r"C:\Users\Public\Documents\Altium\Artix7_DAQ\06_Clocking.SchDoc"
POWER = POWER_NETS
PORTS, IO = ports("sheet_06_clocking")

OSC = next(s for s in IC if s.name == "YSO230LR_3225")

C100N = "CAP 100nF 10% 16V X7R 0402"
C10U = "CAP 10uF 10% 16V X5R 0805"
R100 = "RES 100R 1% 1/16W 0402"
R10K = "RES 10k 1% 1/16W 0402"


def vpart(sym, ref, x, y, value, desc, top, bottom):
    """Vertical two-pin part (rotation 90): pin 2 on top, pin 1 below."""
    return Part(ref, sym, x, y, 90, value, {"Description": desc}, {"2": top, "1": bottom}, stub=100)


def hcap(ref, x, y, value, desc, left, right, stub=200):
    """Horizontal series capacitor: pin 1 left, pin 2 right."""
    return Part(ref, CAP, x, y, 0, value, {"Description": desc}, {"1": left, "2": right}, stub=stub)


def osc_block(s, ref, y0, rail, value, mpn, lcsc, desc, line, caps, swap=False):
    """Oscillator at (4000, y0) with its supply rail, decoupling and OE tie.
    Returns the pin ends of the P and N line. swap: OUT+ drives the N line (inverts the clock)."""
    p, n = ("5", "4") if swap else ("4", "5")
    x0 = 4000
    s.add(Part(ref, OSC, x0, y0, 0, value,
               {"Manufacturer": "YXC", "Manufacturer Part Number": mpn, "LCSC": lcsc, "Description": desc},
               {"1": "~" + rail, "2": None, "3": "GND", p: f"~{line}_P", n: f"~{line}_N", "6": "~" + rail}))
    yr = y0 + 800  # supply rail
    s.wire((1800, yr + 200), (1800, yr), (4400, yr), s.end(ref, "6"))
    s.label(rail, 1800, yr + 200, "U")
    # 0.1 uF nearest the VDD pin, then the 10 uF bulk (YSO230LR p.2 note, p.3 LVDS test circuit)
    for (cref, cval, cdesc), x in zip(caps, (3200, 2600)):
        s.add(vpart(CAP, cref, x, y0 + 300, cval, cdesc, "~" + rail, "GND"))
        s.wire(s.end(cref, "2"), (x, yr))
        s.junction(x, yr)
    # OE (pin 1) tied to VDD: OE high enables the output (p.1 current consumption remark, p.2 pin table)
    oe = s.end(ref, "1")
    s.wire(oe, (3600, oe[1]), (3600, yr))
    s.junction(3600, yr)
    return s.end(ref, p), s.end(ref, n)


def build():
    s = Sheet(PATH, POWER, PORTS, IO)

    # ---------------- Y601, 125 MHz ADC sample clock ----------------
    s.text(1000, 16100, "125 MHz ADC SAMPLE CLOCK (Y601, +3V3_ANA)")
    p, n = osc_block(
        s, "Y601", 14300, "+3V3_ANA", "125MHz", "OB3225125MLDB6SI-00", "C5173622",
        "Oscillator 125 MHz LVDS, 2.5 to 3.3 V, 0.1 ps rms jitter typ (12 kHz to 20 MHz), 3225 6 pad, ADC sample clock",
        "ADC_CLK_OSC",
        [("C601", "100nF", f"{C100N} (Y601 VDD pin 6)"), ("C602", "10uF", f"{C10U} (Y601 VDD bulk)")],
        swap=True)  # the pair then reaches CLKP and CLKM without crossing. An inverted sample clock changes nothing
    yp, yn = 14700, 13700
    s.wire(p, (5400, p[1]), (5400, yp), (12800, yp))
    s.wire(n, (5600, n[1]), (5600, yn), (12800, yn))
    # 100 ohm across the line at its end, then 0.1 uF into each clock pin (SBAS533E Figure 8-11)
    s.add(vpart(RES, "R601", 12200, 14200, "100", f"{R100} (ADC clock line termination, at U501)",
                "~ADC_CLK_OSC_P", "~ADC_CLK_OSC_N"))
    s.wire(s.end("R601", "2"), (12200, yp))
    s.junction(12200, yp)
    s.wire(s.end("R601", "1"), (12200, yn))
    s.junction(12200, yn)
    s.add(hcap("C603", 13000, yp, "100nF", f"{C100N} (ADC clock AC coupling, at U501 CLKP pin 25)",
               "~ADC_CLK_OSC_P", "ADC_CLK_P"))
    s.add(hcap("C604", 13000, yn, "100nF", f"{C100N} (ADC clock AC coupling, at U501 CLKM pin 26)",
               "~ADC_CLK_OSC_N", "ADC_CLK_N"))
    s.text(11400, 15400, "R601, C603 and C604 sit at U501 pins 25 and 26 (SBAS533E Figure 8-11).")
    s.text(11400, 15200, "The ADC sheet wires CLKP and CLKM straight to ADC_CLK_P and ADC_CLK_N.")

    # ---------------- Y602, 100 MHz system and MIG clock ----------------
    s.text(1000, 11900, "100 MHz SYSTEM AND MIG CLOCK (Y602, +3V3) INTO A BANK 35 CLOCK PAIR AT VCCO 1.35 V")
    p, n = osc_block(
        s, "Y602", 9900, "+3V3", "100MHz", "OB2EL89CLIB112YLC-100M", "C27636948",
        "Oscillator 100 MHz LVDS, 2.5 to 3.3 V, 0.3 ps rms jitter typ (12 kHz to 20 MHz), 3225 6 pad, MIG and system clock",
        "SYSCLK_OSC",
        [("C605", "100nF", f"{C100N} (Y602 VDD pin 6)"), ("C606", "10uF", f"{C10U} (Y602 VDD bulk)")])
    yp, yn = 10400, 9200
    s.wire(p, (5400, p[1]), (5400, yp), (11400, yp))
    s.wire(n, (5600, n[1]), (5600, yn), (11400, yn))
    # unfitted DC path across the Y602 outputs, on the oscillator side of the capacitors (spec, open question 1)
    r607 = s.add(vpart(RES, "R607", 6200, 9800, "DNP",
                       "RES 560R 1% 0402 (not fitted, DC path for Y602 if bring up shows it is needed)",
                       "~SYSCLK_OSC_P", "~SYSCLK_OSC_N"))
    r607.params["Fitting"] = "Not fitted"
    s.wire(s.end("R607", "2"), (6200, yp))
    s.junction(6200, yp)
    s.wire(s.end("R607", "1"), (6200, yn))
    s.junction(6200, yn)
    # CAC, then RBIAS and RDIFF at the FPGA pins (UG586 v4.2 Figure 65)
    s.add(hcap("C607", 11600, yp, "100nF", f"{C100N} (SYSCLK CAC, at U301 bank 35)", "~SYSCLK_OSC_P", "~SYSCLK_P"))
    s.add(hcap("C608", 11600, yn, "100nF", f"{C100N} (SYSCLK CAC, at U301 bank 35)", "~SYSCLK_OSC_N", "~SYSCLK_N"))
    s.wire(s.end("C607", "2"), (14400, yp))
    s.label("SYSCLK_P", 14400, yp, "R")
    s.wire(s.end("C608", "2"), (14400, yn))
    s.label("SYSCLK_N", 14400, yn, "R")
    s.add(vpart(RES, "R603", 12400, 10800, "10k", f"{R10K} (SYSCLK_P RBIAS to +1V35, at U301)", "+1V35", "~SYSCLK_P"))
    s.add(vpart(RES, "R605", 12400, 10000, "10k", f"{R10K} (SYSCLK_P RBIAS to GND, at U301)", "~SYSCLK_P", "GND"))
    s.wire(s.end("R603", "1"), (12400, yp))
    s.wire(s.end("R605", "2"), (12400, yp))
    s.junction(12400, yp)
    s.add(vpart(RES, "R604", 13000, 9600, "10k", f"{R10K} (SYSCLK_N RBIAS to +1V35, at U301)", "+1V35", "~SYSCLK_N"))
    s.add(vpart(RES, "R606", 13000, 8800, "10k", f"{R10K} (SYSCLK_N RBIAS to GND, at U301)", "~SYSCLK_N", "GND"))
    s.wire(s.end("R604", "1"), (13000, yn))
    s.wire(s.end("R606", "2"), (13000, yn))
    s.junction(13000, yn)
    s.add(vpart(RES, "R602", 13600, 9800, "100", f"{R100} (SYSCLK RDIFF, at U301 bank 35 clock pins)",
                "~SYSCLK_P", "~SYSCLK_N"))
    s.wire(s.end("R602", "2"), (13600, yp))
    s.junction(13600, yp)
    s.wire(s.end("R602", "1"), (13600, yn))
    s.junction(13600, yn)
    s.text(11000, 11700, "C607, C608 and R602 to R606 sit at the U301 bank 35 clock pair (UG586 Figure 65).")

    notes = [
        "NOTES",
        "1. Y601 and Y602 are YXC YSO230LR LVDS oscillators (2.5 to 3.3 V, 40 mA max). Each has 0.1 uF at VDD pin 6 and the",
        "   10 uF of the datasheet LVDS test circuit. OE pin 1 is tied to VDD, since OE high enables and OE = GND disables. NC pin 2 is open.",
        "2. ADC clock per SBAS533E Figure 8-11. The 100 ohm R601 ends the line and is the 100 ohm LVDS load the oscillator is specified into.",
        "   Y601 OUT+ drives the N line on purpose, so the pair reaches U501 without crossing. The ADC then samples on the other edge.",
        "   C603 and C604 block its DC level (VOL 0.9 V min to VOH 1.6 V max). U501 biases CLKP and CLKM to VCM (0.95 V) through 5 kOhm.",
        "3. SYSCLK per UG586 v4.2 Figure 65. VIN in a 1.35 V bank stops at VCCO + 0.2 V (DS181 Table 2), below the oscillator VOH of",
        "   1.6 V max, so C607 and C608 block the DC and R603 to R606 (10k, low end of the 10k to 100k range) bias each pin to VCCO/2.",
        "   R602 is the 100 ohm receiver termination because DIFF_TERM must stay FALSE outside a 2.5 V bank (UG471 Table 1-55 note 1).",
        "4. XDC for SYSCLK_P/N: IOSTANDARD DIFF_SSTL135, IN_TERM NONE (the default). MIG parameter DIFF_TERM_SYSCLK = FALSE.",
        "5. Layout: route ADC_CLK_OSC and SYSCLK_OSC as 100 ohm differential pairs over solid GND. R601, C603 and C604 go at U501",
        "   pins 25 and 26. C607, C608 and R602 to R606 go at the U301 clock pair balls, R602 nearest the balls. C601 and C605 sit",
        "   at pin 6 of their oscillator with a direct GND via.",
        "6. R607 (560 ohm) is not fitted. It sits next to Y602 as a DC path across OUT+ and OUT- in case bring up shows Y602 needs one.",
    ]
    for i, line in enumerate(notes):
        s.text(1000, 7400 - 300 * i, line)
    return s
