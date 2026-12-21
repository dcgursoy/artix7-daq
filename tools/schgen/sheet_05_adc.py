"""Sheet 05: ADC_AFE. Two DC coupled analog channels (SMA, 50 ohm match, THS4541-Q1 single
ended to differential driver, 3rd order LC anti alias filter, kickback R-C-R) into the
ADS4245 dual 125 MSPS ADC, plus the ADC's supplies, clock entry, SPI and LVDS outputs.

Design record: docs/sheet_specs/05_ADC_AFE.md (every value and its source).
  * Gain network: SLOS930C Figure 9-4 (Rf 499, Rg1 205, Rt 59, Rg2 = Rt||Rs + Rg1 = 232, Eq. 10).
    Net gain from the SMA node to the ADC pins 2.0 V/V, so 1 Vpp at the SMA is ADC full scale.
  * U502 and U503 are used mirrored: the signal enters IN- and the P output is OUT-. Gain and polarity stay the same
    and the output pairs reach U501 without crossing (docs/layout_plan.md).
  * Input clamp: D501/D502 BAV99 at the signal summing junction, K2 to +3V3_ANA and A1 to GND
    (SLOS930C Figure 9-4 D1). It protects the amplifier, not the ADC inputs.
  * Filter: the SLOS930C Figure 9-4 Bessel ladder (35.7 / C / L / C, 442 ohm load) frequency
    scaled from 20 MHz to 50 MHz (L and C times 20/50), last shunt capacitor split into two
    capacitors to GND for a low common mode path (SBAS533E 8.3.1.1), less the ADC side
    capacitance. Then SBAS533E Figure 8-6: 15 ohm series and 25 ohm / 3.3 pF / 25 ohm across.
  * Vocm from the ADC VCM pin through 100 ohm with 10 nF at Vocm (SLOS930C Figure 9-4); R546
    loads VCM so that it always sources.
  * PD of both amplifiers follows +1V8_AVDD through 10k, so they stop when the ADC loses power.
  * Negative rail per channel: LM7705 with the SNVS420D 6.5 capacitors (power_tree.md 5),
    VDD bypass from SNVS420D Figure 36.
  * ADC: serial interface mode (RESET from the FPGA), CTRL1 to CTRL3 strapped low as in
    SBAS533E Figure 9-1, 22 ohm series on the SPI lines and SDOUT (Figure 9-1),
    0.1 uF at every AVDD and DRVDD pin (9.3.3). +1V8_DRVDD comes from U108, enabled
    together with the bank 15 supply (power_tree.md 3 and 7). Clock arrives AC coupled and terminated
    from sheet 06 (Figure 8-11), so CLKP and CLKM take the ports directly.
"""

import interface
from core import Part, Sheet
from symbols_generic import CAP, RES, IND
from symbols_ic import SYM

PATH = r"C:\Users\Public\Documents\Altium\Artix7_DAQ\05_ADC_AFE.SchDoc"
POWER = dict(interface.POWER_NETS)
POWER.update({"-0V23_CH1": "bar", "-0V23_CH2": "bar"})  # sheet only rails, LM7705 outputs

PORTS, IO = interface.ports("sheet_05_adc")

ADC = SYM["ADS4245_RGC"]
FDA = SYM["THS4541Q1_RGT"]
NEG = SYM["LM7705_DGK"]
SMA = SYM["SMA_EDGE"]
CLAMP = SYM["BAV99_SOT23"]

TI = "Texas Instruments"
MPN_ADC = {"Manufacturer": TI, "Manufacturer Part Number": "ADS4245IRGCR", "LCSC": "C2670792",
           "Description": "ADC dual 14 bit 125 MSPS, DDR LVDS, 1.8 V, VQFN-64 RGC (ADS4225IRGCT fits the same pads)"}
MPN_FDA = {"Manufacturer": TI, "Manufacturer Part Number": "THS4541QRGTRQ1", "LCSC": "C2868716",
           "Description": "Fully differential amplifier 850 MHz GBW, negative rail input, rail to rail output, VQFN-16 RGT"}
MPN_NEG = {"Manufacturer": TI, "Manufacturer Part Number": "LM7705MM/NOPB", "LCSC": "C129980",
           "Description": "Negative bias generator, minus 0.232 V fixed, 20 mA, VSSOP-8"}
MPN_SMA = {"Manufacturer": "XUNPU", "Manufacturer Part Number": "SMA-KE-347-H13.5-1.6", "LCSC": "C5723200",
           "Description": "SMA jack, edge launch for a 1.6 mm board, 50 ohm"}

MPN_CLAMP = {"Manufacturer": "Nexperia", "Manufacturer Part Number": "BAV99,215", "LCSC": "C2500",
             "Description": "Switching diode pair in series, 100 V, 1.5 pF per diode, SOT-23"}
MPN_IND = {"Manufacturer": "Murata", "Manufacturer Part Number": "LQW18ANR10J00D", "LCSC": "C98089"}

C100N = "CAP 100nF 10% 16V X7R 0402"


def res(ref, x, y, rot, value, desc, n1, n2, stub=100):
    return Part(ref, RES, x, y, rot, value, {"Description": desc}, {"1": n1, "2": n2}, stub=stub)


def cap(ref, x, y, rot, value, desc, n1, n2, stub=100):
    return Part(ref, CAP, x, y, rot, value, {"Description": desc}, {"1": n1, "2": n2}, stub=stub)


def vcap(ref, x, y, value, desc, top, bottom="GND"):
    """Vertical capacitor, pin 2 on top (rotation 90)."""
    return cap(ref, x, y, 90, value, desc, bottom, top)


def vres(ref, x, y, value, desc, top, bottom):
    return res(ref, x, y, 90, value, desc, bottom, top)


def channel(s, k, ux, y0):
    """Signal path of one channel. ux: THS4541 origin x. y0: the IN+ / OUT+ pin row.
    The positive path runs on row P = y0 + 600, the negative path on row N = y0 - 1200."""
    ch, b, adc = k + 1, 20 * k, "AB"[k]
    pre = f"CH{ch}_"
    P, N = y0 + 600, y0 - 1200
    r = lambda n: f"R{500 + b + n}"
    c = lambda n: f"C{500 + b + n}"
    vneg = f"-0V23_CH{ch}"

    # ---- input: SMA, 59 ohm termination, gain resistors (SLOS930C Figure 9-4, Eq. 7 to 10) ----
    xs = ux - 2600                                   # SMA SIG pin end on row P
    s.add(Part(f"J50{ch}", SMA, xs - 200, P - 100, 180, "SMA",
               {**MPN_SMA, "Description": MPN_SMA["Description"] + f", analog input CH{ch} (ADC channel {adc})"},
               {"1": "~" + pre + "IN", "2": "~GND"}))
    gx, gy = xs - 700, P + 500                       # SMA GND legs (pin 2) point up: loop down to a ground
    s.wire((gx, gy), (gx, gy + 100), (gx - 300, gy + 100), (gx - 300, P - 400))
    s.label("GND", gx - 300, P - 400, "D")
    xn = xs + 400
    s.add(vres(r(1), xn, P - 400, "59", "RES 59R 1% 1/2W 1210 (50 ohm input match Rt; 0.5 W is reached at 5.4 V)",
               "~" + pre + "IN", "GND"))
    s.add(res(r(2), ux - 1000, P, 0, "205", "RES 205R 1% 1/10W 0603 (Rg1, signal side gain resistor; 83 mW at -5 V in)",
              "~" + pre + "IN", "~" + pre + "SJP"))
    s.wire(s.end(f"J50{ch}", "1"), (xn, P), s.end(r(2), "1"))
    s.wire((xn, P), s.end(r(1), "2"))
    s.junction(xn, P)
    # signal summing junction: Rg1, Rf1 (up to the FBN label, pin FB+) and the IN- pin
    s.add(vres(r(4), ux - 400, P + 400, "499", "RES 499R 1% 1/16W 0402 (Rf1, FB+ to IN-)",
               pre + "FBN", "~" + pre + "SJP"))
    s.wire(s.end(r(2), "2"), (ux - 600, P), (ux - 400, P))
    s.wire(s.end(r(4), "1"), (ux - 400, P), (ux - 400, y0), (ux - 200, y0))
    s.junction(ux - 400, P)
    # input clamp at the summing junction, behind the 205 ohm Rg1 (SLOS930C Figure 9-4 D1):
    # K2 to the positive amplifier supply, A1 to GND, common node to the junction
    d = f"D50{ch}"
    s.add(Part(d, CLAMP, ux - 1700, P + 1000, 0, "BAV99,215",
               {**MPN_CLAMP, "Description": MPN_CLAMP["Description"] + f", CH{ch} input clamp"},
               {"3": "~" + pre + "SJP", "2": "~+3V3_ANA", "1": "~GND"}))
    s.wire(s.end(d, "3"), (ux - 600, P))
    s.junction(ux - 600, P)
    s.wire_label(pre + "SJP", ux - 600, P + 100, vertical=True)
    s.wire(s.end(d, "2"), (ux - 2100, P + 900), (ux - 2100, P + 1100))
    s.label("+3V3_ANA", ux - 2100, P + 1100, "U")
    s.wire(s.end(d, "1"), (ux - 2100, P + 700), (ux - 2100, P + 500))
    s.label("GND", ux - 2100, P + 500, "D")
    # other summing junction: IN+ pin, Rg2 to GND, Rf2 (left to the FBP label, pin FB-)
    xj = ux - 1500
    s.add(vres(r(3), xj, N - 400, "232", "RES 232R 1% 1/16W 0402 (Rg2 = Rt||Rs + Rg1, nonsignal side)",
               "~" + pre + "SJN", "GND"))
    s.add(res(r(5), xj - 500, N, 0, "499", "RES 499R 1% 1/16W 0402 (Rf2, FB- to IN+)", pre + "FBP", "~" + pre + "SJN"))
    s.wire((ux - 200, y0 - 100), (xj, y0 - 100), (xj, N), s.end(r(3), "2"))
    s.wire(s.end(r(5), "2"), (xj, N))
    s.junction(xj, N)

    # ---- the amplifier ----
    s.add(Part(f"U50{2 + k}", FDA, ux, y0 + 100, 0, "THS4541QRGTRQ1",
               {**MPN_FDA, "Description": MPN_FDA["Description"] + f", CH{ch} ADC driver"},
               # The amplifier is used mirrored: the signal enters IN- and the P output is OUT-. Both halves are the same, so gain
               # and polarity do not change, and OUT+/OUT- then meet INP/INM of U501 without crossing on the board.
               {"3": "~" + pre + "SJP", "2": "~" + pre + "SJN", "9": pre + "VOCM", "12": pre + "PD",
                "11": "~" + pre + "OUTP", "10": "~" + pre + "OUTN", "1": pre + "FBP", "4": pre + "FBN",
                "Vs+": "+3V3_ANA", "Vs-": vneg, "17": "~GND"}))
    pad = s.end(f"U50{2 + k}", "17")                 # thermal pad: GND, kept clear of the Vs- port
    s.wire(pad, (pad[0] + 400, pad[1]), (pad[0] + 400, pad[1] - 300))
    s.label("GND", pad[0] + 400, pad[1] - 300, "D")

    # ---- output network: P row and N row ----
    x_ro, x_ca, x_l, x_cb, x_r15, x_rs, x_k, x_end = (ux + d for d in (3200, 3800, 4400, 5000, 5500, 6100, 6700, 7200))
    s.wire((ux + 1700, y0), (ux + 1900, y0), (ux + 1900, P))                       # OUT- up to row P
    s.wire((ux + 1700, y0 - 100), (ux + 2700, y0 - 100), (ux + 2700, N))          # OUT+ down to row N
    s.add(res(r(6), x_ro, P, 0, "35.7", "RES 35.7R 1% 1/16W 0402 (filter source R, P path from OUT-)", "~" + pre + "OUTP", "~" + pre + "F1P"))
    s.add(res(r(7), x_ro, N, 0, "35.7", "RES 35.7R 1% 1/16W 0402 (filter source R, N path from OUT+)", "~" + pre + "OUTN", "~" + pre + "F1N"))
    s.wire((ux + 1900, P), s.end(r(6), "1"))
    s.wire((ux + 2700, N), s.end(r(7), "1"))
    s.add(vcap(c(1), x_ca, y0 - 300, "12pF", "CAP 12pF 5% 50V C0G 0402 (filter shunt 1, differential)",
               "~" + pre + "F1P", "~" + pre + "F1N"))
    ind = "IND 100nH 5% 220mA 0603 wirewound, DCR 0.68 ohm max, SRF 1.8 GHz min (filter series L)"
    s.add(Part(f"L50{1 + 2 * k}", IND, x_l, P, 0, "100nH", {**MPN_IND, "Description": ind},
               {"1": "~" + pre + "F1P", "2": "~" + pre + "F2P"}))
    s.add(Part(f"L50{2 + 2 * k}", IND, x_l, N, 0, "100nH", {**MPN_IND, "Description": ind},
               {"1": "~" + pre + "F1N", "2": "~" + pre + "F2N"}))
    s.add(vcap(c(2), x_cb, P - 400, "120pF", "CAP 120pF 5% 50V C0G 0402 (filter shunt 2, P side to GND)",
               "~" + pre + "F2P"))
    s.add(vcap(c(3), x_cb, N - 400, "120pF", "CAP 120pF 5% 50V C0G 0402 (filter shunt 2, N side to GND)",
               "~" + pre + "F2N"))
    s.add(vres(r(8), x_r15, y0 - 300, "442", "RES 442R 1% 1/16W 0402 (filter load, differential)",
               "~" + pre + "F2P", "~" + pre + "F2N"))
    inp, inm = f"ADC_INP_{adc}", f"ADC_INM_{adc}"
    s.add(res(r(9), x_rs, P, 0, "15", "RES 15R 1% 1/16W 0402 (series R at the ADC INP pin)", "~" + pre + "F2P", "~" + inp))
    s.add(res(r(10), x_rs, N, 0, "15", "RES 15R 1% 1/16W 0402 (series R at the ADC INM pin)", "~" + pre + "F2N", "~" + inm))
    s.add(vres(r(11), x_k, P - 300, "24.9", "RES 24.9R 1% 1/16W 0402 (kickback R-C-R, INP side)", "~" + inp, "~" + pre + "RC1"))
    s.add(vcap(c(4), x_k, y0 - 300, "3.3pF", "CAP 3.3pF 0.25pF 50V C0G 0402 (kickback R-C-R)", "~" + pre + "RC1", "~" + pre + "RC2"))
    s.add(vres(r(12), x_k, y0 - 900, "24.9", "RES 24.9R 1% 1/16W 0402 (kickback R-C-R, INM side)", "~" + pre + "RC2", "~" + inm))
    s.tap(pre + "RC1", x_k, P - 600, "R", 200)
    s.tap(pre + "RC2", x_k, P - 1200, "R", 200)
    # row P
    s.wire(s.end(r(6), "2"), (x_ca, P), s.end(f"L50{1 + 2 * k}", "1"))
    s.wire(s.end(f"L50{1 + 2 * k}", "2"), (x_cb, P), (x_r15, P), s.end(r(9), "1"))
    s.wire(s.end(r(9), "2"), (x_k, P), (x_end, P))
    # row N
    s.wire(s.end(r(7), "2"), (x_ca, N), s.end(f"L50{2 + 2 * k}", "1"))
    s.wire(s.end(f"L50{2 + 2 * k}", "2"), (x_cb, N), (x_r15, N), s.end(r(10), "1"))
    s.wire(s.end(r(10), "2"), (x_k, N), (x_end, N))
    # shunt elements to the rows
    s.wire((x_ca, P), s.end(c(1), "2"))
    s.wire((x_ca, N), s.end(c(1), "1"))
    s.wire((x_cb, P), s.end(c(2), "2"))
    s.wire((x_cb, N), s.end(c(3), "2"))
    s.wire((x_r15, P), s.end(r(8), "2"))
    s.wire((x_r15, N), s.end(r(8), "1"))
    s.wire((x_k, P), s.end(r(11), "2"))
    s.wire(s.end(r(11), "1"), s.end(c(4), "2"))
    s.wire(s.end(c(4), "1"), s.end(r(12), "2"))
    s.wire(s.end(r(12), "1"), (x_k, N))
    for x in (x_ca, x_cb, x_r15, x_k):
        s.junction(x, P)
        s.junction(x, N)
    s.label(inp, x_end, P, "R")
    s.label(inm, x_end, N, "R")
    s.text(xs - 1100, P + 1100, f"CHANNEL {ch} (ADC {adc})")


def cap_row(s, x0, yc, caps, rail, gnd="GND", pitch=600):
    """Vertical capacitors centred at yc from x0 on, between a rail wire 400 mil above yc and a
    ground wire 400 mil below. One power port on a riser at the left end of each wire."""
    yr, yg = yc + 400, yc - 400
    xs = [x0 + i * pitch for i in range(len(caps))]
    for (ref, val, desc), x in zip(caps, xs):
        s.add(vcap(ref, x, yc, val, desc, "~" + rail, "~" + gnd))
        s.wire((x, yr), s.end(ref, "2"))
        s.wire((x, yg), s.end(ref, "1"))
    xl = x0 - 300
    s.wire((xl, yr), *[(x, yr) for x in xs])
    s.wire((xl, yg), *[(x, yg) for x in xs])
    for x in xs[:-1]:
        s.junction(x, yr)
        s.junction(x, yg)
    s.wire((xl, yr), (xl, yr + 200))
    s.label(rail, xl, yr + 200, "U")
    s.wire((xl, yg), (xl, yg - 200))
    s.label(gnd, xl, yg - 200, "D")


def supply(s, k, xb, yb):
    """LM7705 negative rail and the local supply, Vocm and bypass capacitors of one channel."""
    ch, b = k + 1, 20 * k
    pre = f"CH{ch}_"
    vneg = f"-0V23_CH{ch}"
    c = lambda n: f"C{500 + b + n}"
    u = f"U50{4 + k}"
    s.add(Part(u, NEG, xb, yb, 0, "LM7705MM/NOPB",
               {**MPN_NEG, "Description": MPN_NEG["Description"] + f", Vs- of U50{2 + k} (CH{ch})"},
               {"4": "~+3V3_ANA", "3": "~GND", "1": "~" + pre + "CFP", "8": "~" + pre + "CFN",
                "6": "~" + vneg, "7": pre + "CRES", "VSS": "GND"}))
    s.wire(s.end(u, "4"), (xb - 300, yb - 100), (xb - 300, yb + 300))
    s.label("+3V3_ANA", xb - 300, yb + 300, "U")
    s.wire(s.end(u, "6"), (xb + 1300, yb - 100), (xb + 1300, yb + 300))
    s.label(vneg, xb + 1300, yb + 300, "U")
    # SD low keeps the part on (SNVS420D pin functions); wired clear of the CFLY loop
    s.wire(s.end(u, "3"), (xb - 1000, yb - 200), (xb - 1000, yb - 1100))
    s.label("GND", xb - 1000, yb - 1100, "D")
    # flying capacitor right under CF+ and CF- (SNVS420D 6.5 test conditions, power_tree.md 5)
    s.add(vcap(c(9), xb - 700, yb - 600, "4.7uF", "CAP 4.7uF 10% 16V X7R 0805 (LM7705 CFLY, low ESR)",
               "~" + pre + "CFP", "~" + pre + "CFN"))
    s.wire(s.end(u, "1"), s.end(c(9), "2"))
    s.wire(s.end(u, "8"), (xb - 300, yb - 500), (xb - 300, yb - 900), (xb - 700, yb - 900), s.end(c(9), "1"))
    s.wire_label(pre + "CFN", xb - 700, yb - 900)
    yc = yb - 300
    s.add(vcap(c(10), xb + 2400, yc, "22uF", "CAP 22uF 20% 10V X5R 0805 (LM7705 CRES, low ESR)", pre + "CRES"))
    # +3V3_ANA bypass: LM7705 VDD (SNVS420D Figure 36), THS4541 Vs+ (SLOS930C 8.1.1), shared 2.2 uF
    row = [(c(13), "10uF", "CAP 10uF 10% 10V X5R 0603 (LM7705 VDD bulk, SNVS420D Figure 36)"),
           (c(14), "100nF", f"{C100N} (LM7705 VDD pin 4, SNVS420D Figure 36)"),
           (c(6), "100nF", f"{C100N} (THS4541 Vs+ pins 5 to 8)")]
    if k == 0:
        row.append(("C548", "2.2uF", "CAP 2.2uF 10% 16V X5R 0603 (+3V3_ANA bulk shared by U502 and U503)"))
    cap_row(s, xb + 4200, yc, row, "+3V3_ANA")
    # negative rail: LM7705 COUT and noise cap (SNVS420D 6.5, 10.1), THS4541 Vs- (SLOS930C 8.1.1)
    cap_row(s, xb + 6900, yc,
            [(c(11), "22uF", "CAP 22uF 20% 10V X5R 0805 (LM7705 COUT, low ESR)"),
             (c(12), "100nF", f"{C100N} (LM7705 VOUT noise, SNVS420D 10.1)"),
             (c(7), "100nF", f"{C100N} (THS4541 Vs- pins 13 to 16)")], vneg)
    s.add(vcap(c(8), xb + 8900, yc, "100nF", f"{C100N} (THS4541 Vs+ to Vs-, SLOS930C 8.1.1 option for HD2)",
               "+3V3_ANA", vneg))
    # PD follows the ADC's AVDD, so the amplifier stops before it can drive an unpowered ADC
    # (on needs Vs- + 1.7 V = 1.49 V at most, AVDD is 1.77 V at least). 10k limits the current
    # into PD while AVDD is up and Vs+ is not. Departs from SLOS930C 8.1.1, which ties PD to Vs+.
    s.add(vres(f"R{514 + b}", xb + 3200, yc, "10k", f"RES 10k 1% 1/16W 0402 (PD of U50{2 + k} from AVDD)",
               "+1V8_AVDD", pre + "PD"))
    # Vocm from the ADC VCM pin: 100 ohm then 10 nF at the Vocm pin (SLOS930C Figure 9-4 R11, C3;
    # that figure prints the R11/C3 node as Vcc, which must read Vocm)
    s.add(vres(f"R{513 + b}", xb + 9700, yc, "100", "RES 100R 1% 1/16W 0402 (VCM to Vocm, SLOS930C Figure 9-4 R11)",
               "ADC_VCM", pre + "VOCM"))
    s.add(vcap(c(5), xb + 10500, yc, "10nF", "CAP 10nF 10% 50V X7R 0402 (Vocm pin, SLOS930C Figure 9-4 C3)", pre + "VOCM"))
    s.text(xb - 600, yb + 700, f"CH{ch} SUPPLIES: U50{4 + k} makes {vneg} (minus 0.232 V) for U50{2 + k} Vs-; "
                               f"Vocm of U50{2 + k} from ADC_VCM")


def build():
    s = Sheet(PATH, POWER, PORTS, IO)
    channel(s, 0, 4600, 14000)
    channel(s, 1, 4600, 7400)
    supply(s, 0, 1900, 10800)
    supply(s, 1, 1900, 4200)

    # ---- the ADC ----
    xa, ya = 14600, 13000
    nets = {
        "29": "ADC_INP_A", "30": "ADC_INM_A", "19": "ADC_INP_B", "20": "ADC_INM_B", "23": "ADC_VCM",
        "25": "ADC_CLK_P", "26": "ADC_CLK_N",
        "12": "RESET_ADC", "13": "SCLK_ADC", "14": "SDATA_ADC", "15": "SEN_ADC",
        "35": "GND", "36": "GND", "37": "GND",                      # CTRL1..3 low: normal operation (Table 8-8)
        "57": "ADC_CLKOUT_P", "56": "ADC_CLKOUT_N", "64": "SDOUT_ADC",
        "AVDD": "~+1V8_AVDD", "DRVDD": "+1V8_DRVDD", "AGND": "GND", "DRGND": "GND",
        "38": None, "39": None, "58": None, "59": None,             # NC, must float (Table 6-1)
    }
    # LVDS pairs: ADS4245 names DAnP/DAnM -> ports ADC_DAn_P/_N (all 15 pairs, ADS4225 fits too)
    for p in ADC.pins:
        nm = p.name
        if nm[:2] in ("DA", "DB") and nm[-1] in "PM" and nm[2:-1].isdigit():
            nets[p.number] = f"ADC_{nm[:-1]}_{'P' if nm[-1] == 'P' else 'N'}"
    s.add(Part("U501", ADC, xa, ya, 0, "ADS4245IRGCR", MPN_ADC, nets))

    # AVDD pins drawn by hand so their port sits left of the DRVDD port
    for pin in ("16", "22", "33", "34"):
        x, y = s.end("U501", pin)
        s.wire((x, y), (x, y + 200))
    s.wire((xa + 300, ya + 400), (xa + 600, ya + 400), (xa + 700, ya + 400), (xa + 800, ya + 400), (xa + 900, ya + 400))
    for x in (xa + 600, xa + 700, xa + 800):
        s.junction(x, ya + 400)
    s.label("+1V8_AVDD", xa + 300, ya + 400, "U")
    # 0.1 uF at every AVDD and DRVDD pin (SBAS533E 9.3.3) and at VCM (Figure 9-1)
    cap_row(s, 14900, 14800, [(f"C{541 + i}", "100nF", f"{C100N} (U501 AVDD pin {p})")
                              for i, p in enumerate(("16", "22", "33", "34"))], "+1V8_AVDD")
    cap_row(s, 17700, 14800, [("C545", "100nF", f"{C100N} (U501 DRVDD pin 1)"),
                              ("C546", "100nF", f"{C100N} (U501 DRVDD pin 48)")], "+1V8_DRVDD")
    s.add(vcap("C547", 19300, 14800, "100nF", f"{C100N} (U501 VCM pin 23)", "ADC_VCM"))
    # VCM always sources: 95 uA into 10k against the 26 uA the two Vocm inputs push into it
    s.add(vres("R546", 20100, 14800, "10k", "RES 10k 1% 1/16W 0402 (VCM load, keeps U501 VCM sourcing)", "ADC_VCM", "GND"))
    s.text(14400, 15800, "ADC DECOUPLING: one 0.1 uF at each supply pin and at VCM (SBAS533E 9.3.3, Figure 9-1)")

    # SPI, reset and readout: 22 ohm series as in SBAS533E Figure 9-1
    xr, y = 19300, 8000
    for ref, adc_net, port, what in (("R541", "RESET_ADC", "ADC_RESET", "RESET, at U301"),
                                     ("R542", "SCLK_ADC", "ADC_SCLK", "SCLK, at U301"),
                                     ("R543", "SDATA_ADC", "ADC_SDATA", "SDATA, at U301"),
                                     ("R544", "SEN_ADC", "ADC_SEN", "SEN, at U301"),
                                     ("R545", "SDOUT_ADC", "ADC_SDOUT", "SDOUT, at U501 pin 64")):
        s.add(res(ref, xr, y, 0, "22", f"RES 22R 1% 1/16W 0402 (series {what}, SBAS533E Figure 9-1)", adc_net, port))
        y -= 400
    # RESET stays low while U301 is not configured: 15 uA of pin leakage (DS181 Table 3) into the ADC's own 150k
    # would reach 2.25 V against VIH 1.3 V (SBAS533E Table 7.8). With 10k it is 0.15 V.
    s.add(vres("R547", 17200, 7600, "10k", "RES 10k 1% 1/16W 0402 (RESET pull down while U301 is unconfigured)", "RESET_ADC", "GND"))
    s.text(17000, 8600, "ADC SERIAL INTERFACE (bank 15, 2.5 V)")

    notes = [
        "NOTES",
        "1. Input: 1 Vpp at the SMA (+4 dBm, 50 ohm) = ADC full scale 2 Vpp. Net gain 2.0 V/V, DC coupled, Zin 49.9 ohm (SLOS930C Fig. 9-4, Eq. 7 to 10).",
        "2. Filter: 3rd order Bessel, -3 dB at 51 MHz with the ADC load (Fig. 9-4 ladder scaled by 20/50). 15 R and 24.9 R / 3.3 pF / 24.9 R: SBAS533E Fig. 8-6.",
        "3. Vocm = ADC VCM (0.95 V) via 100 R and 10 nF; R546 keeps VCM sourcing. Vs- = -0.232 V, one LM7705 per channel. PD follows +1V8_AVDD via 10k.",
        "4. ADC serial mode: FPGA pulses RESET high for 10 ns to 1 us, >= 1 ms after AVDD and DRVDD, then holds it low. CTRL1..3 low = normal operation.",
        "5. Kept after reset: DDR LVDS (41h), 350 mV swing, 100 ohm strength (45h). Write 03h = 03h. FPGA DIFF_TERM = TRUE on LVDS_25. SCLK <= 20 MHz.",
        "6. SDOUT is CMOS from DRVDD (VOH >= DRVDD - 0.1 V): read as HSTL_I_18, INTERNAL_VREF_BANK15 = 0.90 (VIH 1.0 V). LVCMOS25 (VIH 1.7 V) fails.",
        "7. ADS4225 fitted: pins 40/41 (DA0) and 60/61 (DB0) are NC and must float, so DIFF_TERM stays off on ADC_DA0 and ADC_DB0 in that build.",
        "8. SMA input: +/-0.5 V full scale. +/-0.85 V keeps every pin inside its absolute maximum. +/-5 V is only the resistor power limit. NO SIGNAL WITH THE BOARD UNPOWERED.",
        "   U502 and U503 are used mirrored (signal into IN-, P output from OUT-) so that their pairs reach U501 without crossing.",
        "9. Layout: pads of U501..U503 to GND. R541..R544 at the FPGA, R545 at U501. 0.1 uF within 0.1 inch of its pin. Inputs perpendicular to the clock.",
    ]
    for i, line in enumerate(notes):
        s.text(800, 2600 - 200 * i, line)
    fw = [
        "FIRMWARE AND FPGA CONSTRAINTS (SBAS533E 8.5, 8.6, Table 7.10, Table 8-9)",
        "a. Wait >= 1 ms after AVDD and DRVDD (t1), RESET high 10 ns to 1 us (t2), low, wait >= 100 ns (t3).",
        "b. SPI: SEN low, 8 bit address then 8 bit data, SDATA latched on SCLK falling edge, SCLK <= 20 MHz.",
        "c. 03h = 03h high performance mode. 41h = 00h DDR LVDS. 45h = 00h normal, 100 ohm strength.",
        "d. 29h DATA FORMAT 00 = twos complement (default). Power down: 45h bit 2 PDN GLOBAL, bit 7 STBY.",
        "e. Link check: 42h bit 3 EN DIGITAL = 1, then 25h / 2Bh test patterns (toggle or ramp).",
        "f. Readout: 00h bit 0 READOUT = 1 blocks writes; SDOUT is high-Z when 0: ignore the FPGA input then.",
        "g. Bank 15: LVDS_25 with DIFF_TERM TRUE; SPI outputs LVCMOS25, DRIVE 4, SLOW (VOH 2.1 V vs VIH 1.3 V).",
        "h. ADC_SDOUT input: HSTL_I_18 with INTERNAL_VREF_BANK15 = 0.90 (UG471 Table 1-55, VCCO any).",
        "i. Data: even bits on CLKOUTP rising edge, odd bits on falling edge (Figure 8-21); latency 16 clocks.",
    ]
    for i, line in enumerate(fw):
        s.text(13900, 5900 - 200 * i, line)
    return s
