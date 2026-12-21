"""Sheet 04 DDR3L: Micron MT41K256M16TW-107:P (U401), fly-by terminations to VTT, and the
TPS51200 VTT regulator and VREF buffer (U402).

The memory runs x16 at 650 Mb/s from the MIG controller in U301 banks 34 (byte 1) and 35.
U402 follows docs/power_tree.md section 4 (SLUS812E Figure 7-1 at VDDQ = 1.35 V). The
terminations follow UG586 v4.2 PDF pages 175 to 177 and Appendix A item 12. The memory
decoupling follows Micron TN-41-13 Rev. B pages 8 and 9 for the placement and the 1 uF and
0.1 uF values, and TI SLUSC35B Tables 7-64 and 7-65 for the count and the bulk.
docs/sheet_specs/04_DDR3L.md gives the source of every value and the open questions.

RTT_CK is 49.9 ohm per leg and was confirmed on December 21, 2026: UG586 Figure 64 draws 30 ohm per
leg, its caption says 80 ohm differential, and its text accepts 100 ohm differential below
1333 Mb/s. The circuit is the same for all of them, so only this value would change.
"""

from core import Part, Sheet
from interface import POWER_NETS, ports
from symbols_generic import CAP, RES, TP
from symbols_ic import SYM

PATH = r"C:\Users\Public\Documents\Altium\Artix7_DAQ\04_DDR3L.SchDoc"
POWER = dict(POWER_NETS)
PORTS, IO = ports("sheet_04_ddr3l")

MPN = {
    "U401": {"Manufacturer": "Micron", "Manufacturer Part Number": "MT41K256M16TW-107:P", "LCSC": "C253882"},
    "U402": {"Manufacturer": "Texas Instruments", "Manufacturer Part Number": "TPS51200DRCR", "LCSC": "C34771"},
}

R49R9 = "RES 49.9R 1% 1/16W 0402"
# Value and description of the two CK termination legs (49.9 ohm, confirmed, spec open question 1)
RTT_CK = ("49.9", R49R9)
C100N = "CAP 100nF 10% 16V X7R 0402"
C1U = "CAP 1uF 10% 25V X5R 0402"
C10U = "CAP 10uF 10% 10V X5R 0603"

ADDR = [f"DDR_A{i}" for i in range(15)]
BANK = [f"DDR_BA{i}" for i in range(3)]
CTRL = ["DDR_RAS_N", "DDR_CAS_N", "DDR_WE_N", "DDR_CS_N", "DDR_CKE", "DDR_ODT"]
TERMINATED = ADDR + BANK + CTRL  # 24 lines pulled to VTT_DDR (UG586 PDF page 175)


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


def term_row(s, x0, y_rail, items, pitch=500):
    """One VTT_DDR rail with its terminations and island capacitors hanging from it, in board order.
    items: (ref, net) for a 49.9 ohm termination, (ref, None, value, description) for a capacitor."""
    xs = [x0 + pitch * i for i in range(len(items))]
    for it, x in zip(items, xs):
        ref, net = it[0], it[1]
        if net:
            s.add(vpart(RES, ref, x, y_rail - 400, "49.9", f"{R49R9} ({net} to VTT)", "~VTT_DDR", net))
        else:
            s.add(vpart(CAP, ref, x, y_rail - 400, it[2], it[3], "~VTT_DDR", "GND"))
        s.wire(s.end(ref, "2"), (x, y_rail))
    s.wire((xs[0], y_rail), (xs[-1], y_rail))
    for x in xs[1:-1]:
        s.junction(x, y_rail)
    s.wire((xs[0], y_rail), (xs[0], y_rail + 200))
    s.junction(xs[0], y_rail)
    s.label("VTT_DDR", xs[0], y_rail + 200, "U")


def build():
    s = Sheet(PATH, POWER, PORTS, IO)
    s.group_gap = 200  # VDD with VDDQ, and VSS with VSSQ, share one power port along the U401 edge

    # ---------------- ports from and to U301 banks 34 and 35 ----------------
    s.text(1500, 15200, "ADDRESS, COMMAND AND CLOCK FROM U301 BANK 35")
    s.port_row(ADDR + BANK + ["DDR_CK_P", "DDR_CK_N"] + CTRL + ["DDR_RESET_N"], 2600, 14800, "L")
    s.text(10900, 15200, "DATA, BYTE 0 BANK 35, BYTE 1 BANK 34")
    s.port_row([f"DDR_DQ{i}" for i in range(8)] + ["DDR_DQS0_P", "DDR_DQS0_N", "DDR_DM0"]
               + [f"DDR_DQ{i}" for i in range(8, 16)] + ["DDR_DQS1_P", "DDR_DQS1_N", "DDR_DM1"],
               11600, 14800, "R")

    # ---------------- U401 MT41K256M16TW-107:P (balls from Micron 4Gb DDR3L Rev. P Figure 7 and Table 4) ----------------
    X, Y = 5200, 14800
    addr_balls = ["N3", "P7", "P3", "N2", "P8", "P2", "R8", "R2", "T8", "R3", "L7", "R7", "N7", "T3", "T7"]
    dq_balls = ["E3", "F7", "F2", "F8", "H3", "H8", "G2", "H7", "D7", "C3", "C8", "C2", "A7", "A2", "B8", "A3"]
    vdd = ["B2", "D9", "G7", "K2", "K8", "N1", "N9", "R1", "R9"]
    vddq = ["A1", "A8", "C1", "C9", "D2", "E9", "F1", "H2", "H9"]
    vss = ["A9", "B3", "E1", "G8", "J2", "J8", "M1", "M9", "P1", "P9", "T1", "T9"]
    vssq = ["B1", "B9", "D1", "D8", "E2", "E8", "F9", "G1", "G9"]
    nets = {b: f"DDR_A{i}" for i, b in enumerate(addr_balls)}
    nets |= {b: f"DDR_DQ{i}" for i, b in enumerate(dq_balls)}
    nets |= {b: "+1V35" for b in vdd + vddq} | {b: "GND" for b in vss + vssq}
    nets |= {"M2": "DDR_BA0", "N8": "DDR_BA1", "M3": "DDR_BA2",
             "J7": "DDR_CK_P", "K7": "DDR_CK_N", "K9": "DDR_CKE", "L2": "DDR_CS_N",
             "J3": "DDR_RAS_N", "K3": "DDR_CAS_N", "L3": "DDR_WE_N", "K1": "DDR_ODT",
             "T2": "~DDR_RESET_N", "L8": "~DDR_ZQ",
             # lower byte LDQS, LDM is byte 0 and upper byte UDQS, UDM is byte 1
             "F3": "DDR_DQS0_P", "G3": "DDR_DQS0_N", "E7": "DDR_DM0",
             "C7": "DDR_DQS1_P", "B7": "DDR_DQS1_N", "D3": "DDR_DM1",
             "M8": "~VREF_DDR", "H1": "~VREF_DDR",
             # NC balls are left unconnected (Table 4, PDF page 21)
             "J1": None, "J9": None, "L1": None, "L9": None, "M7": None}
    s.add(Part("U401", SYM["DDR3L_x16"], X, Y, 0, "MT41K256M16TW-107:P",
               {**MPN["U401"], "Description": "DDR3L SDRAM 4 Gb x16, 1.35 V, FBGA-96 8x14"}, nets))
    # VREFCA and VREFDQ, one 0.1 uF at each ball
    ca, dq = s.end("U401", "M8"), s.end("U401", "H1")
    yv = 15900
    s.wire(ca, (ca[0], yv))
    s.wire(dq, (dq[0], yv))
    s.wire((ca[0], yv), (10300, yv))
    s.junction(dq[0], yv)
    for ref, x, ball in (("C409", 9700, "VREFCA ball M8"), ("C410", 10300, "VREFDQ ball H1")):
        s.add(vpart(CAP, ref, x, yv - 300, "100nF", f"{C100N} ({ball})", "~VREF_DDR", "GND"))
        s.wire(s.end(ref, "2"), (x, yv))
    s.junction(9700, yv)
    s.tap("VREF_DDR", 8900, yv, "U", 200)
    # RESET# is not terminated, 4.7k to GND holds it low until U301 drives it (UG586 PDF page 177)
    rst, zq = s.end("U401", "T2"), s.end("U401", "L8")
    s.add(vpart(RES, "R427", 3500, 11300, "4.7k", "RES 4.7k 1% 1/16W 0402 (RESET# pull down, UG586 PDF page 177)",
                "~DDR_RESET_N", "GND"))
    s.wire(rst, (3500, rst[1]), s.end("R427", "2"))
    s.wire_label("DDR_RESET_N", 3500, rst[1])
    # RZQ, 240 ohm 1% to VSSQ (Table 4 PDF page 21, ZQ CALIBRATION PDF page 159)
    s.add(vpart(RES, "R428", 4500, 11300, "240", "RES 240R 1% 1/16W 0402 (RZQ, ball L8 to VSSQ)", "~DDR_ZQ", "GND"))
    s.wire(zq, (4500, zq[1]), s.end("R428", "2"))
    s.wire_label("DDR_ZQ", 4500, zq[1])

    # ---------------- U401 decoupling (Micron TN-41-13 pages 8 and 9, TI SLUSC35B Tables 7-64 and 7-65) ----------------
    s.text(4000, 10500, "U401 DECOUPLING. One 1 uF and two 0.1 uF in each quarter of the ball grid, 10 uF at both ends (spec).")
    cap_row(s, 4000, 9900, "+1V35",
            [(f"C{n}", "10uF", f"{C10U} (U401 bulk)") for n in (429, 430)]
            + [(f"C42{i}", "1uF", f"{C1U} (U401 VDD, core)") for i in range(1, 5)]
            + [(f"C42{i}", "100nF", f"{C100N} (U401 VDDQ, I/O)") for i in range(5, 9)]
            + [(f"C{n}", "100nF", f"{C100N} (U401 VDDQ, I/O)") for n in range(431, 435)])

    # ---------------- 24 terminations to VTT_DDR and the VTT island capacitors ----------------
    s.text(13300, 16200, "FLY-BY TERMINATIONS TO VTT_DDR, AT THE FAR END PAST U401 (UG586 PDF page 175). 1 uF per 4 resistors.")
    items = []
    for i, net in enumerate(TERMINATED):
        items.append((f"R{401 + i}", net))
        if i % 4 == 3:
            items.append((f"C{411 + i // 4}", None, "1uF", f"{C1U} (VTT island, one per four terminations)"))
    term_row(s, 13300, 15500, items[:15])
    term_row(s, 13300, 13400, items[15:]
             + [("C417", None, "100uF", "CAP 100uF 20% 6.3V X5R 1206 (VTT island bulk, one per 25 terminations)")])

    # ---------------- CK pair termination (UG586 Figure 64) ----------------
    s.text(13300, 11900, "CK TERMINATION AT THE FAR END (UG586 Figure 64). See note 5.")
    xc, yn = 14600, 10700
    s.add(vpart(CAP, "C418", xc, yn + 400, "100nF", f"{C100N} (CK termination to VDDQ, UG586 Figure 64)",
                "+1V35", "~DDR_CK_TT"))
    s.wire(s.end("C418", "1"), (xc, yn))
    for ref, x, net in (("R425", xc - 600, "DDR_CK_P"), ("R426", xc + 600, "DDR_CK_N")):
        val, desc = RTT_CK
        s.add(vpart(RES, ref, x, yn - 400, val, f"{desc} ({net} termination)", "~DDR_CK_TT", net))
        s.wire((xc, yn), (x, yn), s.end(ref, "2"))
    s.junction(xc, yn)
    s.wire_label("DDR_CK_TT", xc + 100, yn)

    # ---------------- U402 TPS51200 VTT regulator and VREF buffer ----------------
    s.text(3000, 8600, "VTT REGULATOR AND VREF BUFFER (SLUS812E Figure 7-1, docs/power_tree.md section 4)")
    s.port_row(["PG_1V35"], 2600, 8000, "L")
    s.add(Part("U402", SYM["TPS51200_DRC"], 6200, 7600, 0, "TPS51200DRCR",
               {**MPN["U402"], "Description": "3 A sink and source DDR termination regulator with buffered reference, VSON-10"},
               {"10": "~+3V3", "2": "~+1V35", "1": "~VTT_REFIN", "7": "PG_1V35",
                "3": "~VTT_DDR", "5": "~VTT_SNS", "6": "VREF_DDR", "9": "~VTT_PG",
                "8": "GND", "4": "GND", "11": "GND"}))
    vin, vld, refin = (s.end("U402", p) for p in ("10", "2", "1"))
    s.wire(vin, (5700, vin[1]), (5700, 8000))
    s.label("+3V3", 5700, 8000, "U")
    s.wire(vld, (5200, vld[1]), (5200, 8000))
    s.label("+1V35", 5200, 8000, "U")
    # REFIN divider, 0.1 percent for the Micron VREF window (power_tree.md section 4)
    s.vchain(3400, refin[1] + 300, [
        {"ref": "R429", "sym": RES, "value": "1.00k", "params": {"Description": "RES 1.00k 0.1% 1/16W 0402 (REFIN divider top)"}},
        {"ref": "R430", "sym": RES, "value": "1.00k", "params": {"Description": "RES 1.00k 0.1% 1/16W 0402 (REFIN divider bottom)"}},
    ], ["+1V35", "VTT_REFIN", "GND"], tap=None)
    s.wire((3400, refin[1]), refin)
    s.junction(3400, refin[1])
    s.add(vpart(CAP, "C407", 4300, refin[1] - 400, "10nF", "CAP 10nF 10% 50V X7R 0402 (REFIN filter)", "~VTT_REFIN", "GND"))
    s.wire(s.end("C407", "2"), (4300, refin[1]))
    s.junction(4300, refin[1])
    s.wire_label("VTT_REFIN", 4500, refin[1])
    # VO to the island
    vo, vs, pg = (s.end("U402", p) for p in ("3", "5", "9"))
    s.wire(vo, (8300, vo[1]), (8300, 8000))
    s.label("VTT_DDR", 8300, 8000, "U")
    # VOSNS: its own net from the island, 0 ohm at the island end and an unfitted capacitor at U402
    # (filter position of SLUS812E Section 7.2.2.3 and Figure 7-10, R4 and C9)
    s.add(Part("R432", RES, 9800, vs[1], 0, "0",
               {"Description": "RES 0R 1% 0402 (VOSNS sense tap at the VTT island, filter position)"},
               {"1": "~VTT_SNS", "2": "~VTT_DDR"}))
    c419 = s.add(vpart(CAP, "C419", 9000, vs[1] - 400, "DNP",
                       "CAP 10nF 10% 50V X7R 0402 (not fitted, VOSNS filter position, SLUS812E Section 7.2.2.3)",
                       "~VTT_SNS", "GND"))
    c419.params["Fitting"] = "Not fitted"
    s.wire(vs, (9000, vs[1]), s.end("R432", "1"))
    s.wire(s.end("C419", "2"), (9000, vs[1]))
    s.junction(9000, vs[1])
    s.wire_label("VTT_SNS", 8500, vs[1])
    s.wire(s.end("R432", "2"), (10200, vs[1]))
    s.label("VTT_DDR", 10200, vs[1], "R")
    s.text(9000, 7900, "R432 sits at the island, C419 at U402")
    # PGOOD, open drain. 10k keeps the high level above the 2.0 V LVCMOS33 VIH with 16 uA of leakage
    ypg = 6100
    s.add(vpart(RES, "R431", 10700, ypg + 400, "10k", "RES 10k 1% 1/16W 0402 (PGOOD pull up, SLUS812E Section 6.3.6)",
                "+3V3", "~VTT_PG"))
    s.wire(pg, (8100, pg[1]), (8100, ypg), (11600, ypg))
    s.wire(s.end("R431", "1"), (10700, ypg))
    s.junction(10700, ypg)
    s.label("VTT_PG", 11600, ypg, "R")

    s.text(13300, 9100, "U402 CAPACITORS")
    cap_row(s, 13300, 8400, "+3V3", [("C401", "4.7uF", "CAP 4.7uF 10% 16V X5R 0603 (U402 VIN)")])
    cap_row(s, 14900, 8400, "+1V35", [("C402", "10uF", f"{C10U} (U402 VLDOIN)"), ("C403", "10uF", f"{C10U} (U402 VLDOIN)")])
    cap_row(s, 17100, 8400, "VTT_DDR", [(f"C40{i}", "10uF", f"{C10U} (U402 VO)") for i in (4, 5, 6)])
    cap_row(s, 19900, 8400, "VREF_DDR", [("C408", "100nF", f"{C100N} (U402 REFOUT)")])
    for ref, x, net in (("TP401", 13900, "VTT_DDR"), ("TP402", 15100, "VREF_DDR")):
        s.add(Part(ref, TP, x, 6200, 180, "TP", {"Description": f"Test pad 1.0 mm, {net}"}, {"1": net}, stub=100))

    notes = [
        "NOTES",
        "1. U401 runs x16 at 650 Mb/s from the MIG controller. Byte 0 is DQ0 to DQ7 with LDQS and LDM (bank 35), byte 1 is DQ8 to DQ15 with UDQS and UDM (bank 34).",
        "2. Traces are 50 ohm single ended and 100 ohm differential, which UG586 accepts below 1333 Mb/s, so R401 to R424 are 49.9 ohm.",
        "3. Each address, command and clock line runs from U301 to U401 and ends at its termination past U401. C411 to C416 sit between the resistors.",
        "4. RESET# has no termination. R427 holds it low until U301 is configured, which needs PUDC_B high so U301 adds no pull up.",
        "5. R425 and R426 are 49.9 ohm for a 100 ohm pair (confirmed Dec 21 2026). UG586 Figure 64 draws 30 ohm each under an 80 ohm caption, its text accepts 100 ohm.",
        "6. VREF_DDR carries 0.366 uF with the three 22 nF on the FPGA sheet, 0.403 uF at worst. SLUS812E wants less than 0.47 uF on REFOUT.",
        "7. VTT_DDR is a copper island at the terminations. VO feeds it. VTT_SNS starts at R432 on the island and runs to VOSNS as its own track.",
        "8. PG_1V35 is pulled up to +3V3 on the Power sheet, the same rail as VIN, so EN never exceeds VIN (SLUS812E Section 6.3.5).",
        "9. VTT_PG is a 3.3 V signal and belongs on bank 14, not on the 1.35 V banks.",
        "10. Match DQ and DM to DQS within 5 ps and address to CK within 25 ps. CK arrives 150 to 1600 ps after DQS (UG586 PDF page 178).",
        "11. Data lines swap only inside their byte group and only at U301, so U401 keeps DQ0 to DQ15 in order.",
        "12. Values and sources are in docs/sheet_specs/04_DDR3L.md and docs/power_tree.md section 4.",
    ]
    for i, line in enumerate(notes):
        s.text(700, 4700 - 300 * i, line)
    return s
