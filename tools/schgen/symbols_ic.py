"""IC and connector symbols for Artix7_DAQ, drawn from the verified pin tables in
docs/part_verification/phase3/<SYMBOL>_pins.csv. Pin numbers and names are the
datasheet's (every CSV row cites its page); only the side and order below are
drafting choices: supplies and inputs left, outputs right, ground and exposed
pads at the bottom.
"""

from pin_tables import from_table

IC = []


def add(sym):
    IC.append(sym)
    return sym


# Group A, TI power and protection (A_power.json / A_power.md)
add(from_table("TPS62130_RGT", "TI TPS62130A 3 to 17 V 3 A step-down converter, VQFN-16 RGT 3x3 with thermal pad",
               "U?",
               left=["11", "12", "10", None, "13", "9", "7", "8"],
               right=["1", "2", "3", None, "14", "5", None, "4"],
               bottom=["6", "15", "16", None, "17"], width=1200))

add(from_table("TPS51200_DRC", "TI TPS51200 sink and source DDR termination regulator, VSON-10 DRC with thermal pad",
               "U?",
               left=["10", "2", None, "1", "7"],
               right=["3", "5", "6", None, "9"],
               bottom=["8", "4", None, "11"], width=1200))

add(from_table("TPS7A20_DBV", "TI TPS7A20 300 mA low noise LDO, SOT-23-5 DBV (EN has an internal pulldown)",
               "U?", left=["1", "3", None, "4"], right=["5"], bottom=[None, "2"], width=800))

add(from_table("TLV733P_DBV", "TI TLV733P 300 mA LDO with active discharge, SOT-23-5 DBV (EN has no pulldown)",
               "U?", left=["1", "3", None, "4"], right=["5"], bottom=[None, "2"], width=800))

add(from_table("TPS259474_RPW", "TI TPS259474L 2.7 to 23 V eFuse, OVLO, latch off, reverse blocking, VQFN-HR-10 RPW",
               "U?",
               left=["5", None, "1", "2"],
               right=["6", None, "3", "4"],
               bottom=["7", "9", "10", None, "8"], width=1300))

add(from_table("LM7705_DGK", "TI LM7705 low noise minus 0.23 V negative bias generator, VSSOP-8 DGK",
               "U?",
               left=["4", "3", None, "1", "8"],
               right=["6", "7"],
               bottom=["2", "5"], width=1000))

add(from_table("TVS2200_DRV", "TI TVS2200 22 V flat clamp surge protection diode, WSON-6 DRV with thermal pad",
               "D?",
               left=["4", "5", "6"],
               right=["1", "2", "3", None, "7"], width=1000))

add(from_table("TPD2E2U06_DRL", "TI TPD2E2U06 two channel ESD protection for USB 2.0, SOT-5X3 DRL",
               "U?",
               left=["3", "5"],
               right=["1", "2"],
               bottom=[None, "4"], width=800))

# J_supervisor.json: holds +3V3 off long enough for the RTL8211F after a restart
add(from_table("TPS3808_DBV", "TI TPS3808G01 supply supervisor, 0.405 V sense threshold, delay set by CT, SOT-23-6 DBV",
               "U?", left=["6", "3", None, "5"], right=["1", None, "4"], bottom=[None, "2"], width=1000))

# I_power_parts.json: anode on the left (+2V5), cathode on the right (+3V3), beside U107
add(from_table("B5819W_SOD123", "JSCJ B5819W SL 40 V 1 A Schottky diode, SOD-123 (pin 1 cathode, pin 2 anode)",
               "D?", left=["2"], right=["1"], width=600))


# Group B, analog and digital ICs (B_ics.json / B_ics.md)
add(from_table("THS4541Q1_RGT", "TI THS4541-Q1 850 MHz negative rail input fully differential amplifier, VQFN-16 RGT",
               "U?",
               left=["3", "2", None, "9", "12"],     # IN- on top: the board uses the amplifier mirrored, see sheet_05_adc
               right=["11", "10", None, "1", "4"],
               top=["5", "6", "7", "8"],
               bottom=["13", "14", "15", "16", None, "17"], width=1200))

add(from_table("ADS4245_RGC",
               "TI ADS4245 dual 14 bit 125 MSPS ADC, DDR LVDS names; the ADS4225 fits the same pads "
               "(pins 40, 41, 60, 61 are NC on it), VQFN-64 RGC with exposed pad",
               "U?",
               left=["29", "30", None, "19", "20", None, "23", None, "25", "26", None,
                     "12", "13", "14", "15", None, "35", "36", "37"],
               right=["57", "56", None,
                      "41", "40", "43", "42", "45", "44", "47", "46", "51", "50", "53", "52", "55", "54", None,
                      "61", "60", "63", "62", "3", "2", "5", "4", "7", "6", "9", "8", "11", "10", None,
                      "64"],
               top=["16", "22", "33", "34", None, "1", "48"],
               bottom=["17", "18", "21", "24", "27", "28", "31", "32", None, "49", "65", None,
                       "38", "39", "58", "59"], width=1800))

add(from_table("FT2232HL_LQFP64", "FTDI FT2232H dual high speed USB to multipurpose UART/FIFO, LQFP-64",
               "U?",
               left=["8", "7", None, "2", "3", "6", None, "14", "13", None, "63", "62", "61", None, "60", "36"],
               right=["16", "17", "18", "19", "21", "22", "23", "24", None,
                      "26", "27", "28", "29", "30", "32", "33", "34", None,
                      "38", "39", "40", "41", "43", "44", "45", "46", None,
                      "48", "52", "53", "54", "55", "57", "58", "59"],
               top=["50", "49", None, "12", "37", "64", None, "20", "31", "42", "56", None, "4", "9"],
               bottom=["1", "5", "11", "15", "25", "35", "47", "51", None, "10"], width=1800))

add(from_table("93LC56B_OT", "Microchip 93LC56B 2 Kbit Microwire EEPROM, 16 bit words, SOT-23-6 OT",
               "U?", left=["5", "4", "3"], right=["1"], top=["6"], bottom=["2"], width=800))

add(from_table("W25Q128JVS_SOIC8", "Winbond W25Q128JV 128 Mb quad SPI flash, IQ option with QE fixed at 1, SOIC-8 208 mil",
               "U?", left=["1", "6"], right=["5", "2", "3", "7"], top=["8"], bottom=["4"], width=1800))

add(from_table("RTL8211F_QFN40", "Realtek RTL8211F-CG gigabit Ethernet PHY, RGMII, QFN-40 5x5 with exposed pad",
               "U?",
               left=["20", "19", "18", "17", "16", "15", None,
                     "27", "26", "25", "24", "23", "22", None,
                     "13", "14", "31", "12", None, "36", "37", "35"],
               right=["1", "2", "4", "5", "6", "7", "9", "10", None,
                      "32", "33", "34", None, "39", "30"],
               top=["11", "40", "29", "28", None, "3", "8", "38", "21"],
               bottom=[None, "41"], width=2100))

add(from_table("DDR3L_x16", "Micron MT41K256M16TW DDR3L 4 Gb x16, 96 ball FBGA 8x14",
               "U?",
               left=["N3", "P7", "P3", "N2", "P8", "P2", "R8", "R2", "T8", "R3", "L7", "R7", "N7", "T3", "T7",
                     None, "M2", "N8", "M3", None,
                     "J7", "K7", "K9", "L2", "J3", "K3", "L3", "K1", "T2", None, "L8"],
               right=["E3", "F7", "F2", "F8", "H3", "H8", "G2", "H7", "D7", "C3", "C8", "C2", "A7", "A2", "B8", "A3",
                      None, "F3", "G3", "E7", None, "C7", "B7", "D3"],
               top=["B2", "D9", "G7", "K2", "K8", "N1", "N9", "R1", "R9", None,
                    "A1", "A8", "C1", "C9", "D2", "E9", "F1", "H2", "H9", None, "M8", "H1"],
               bottom=["A9", "B3", "E1", "G8", "J2", "J8", "M1", "M9", "P1", "P9", "T1", "T9", None,
                       "B1", "B9", "D1", "D8", "E2", "E8", "F9", "G1", "G9", None,
                       "J1", "J9", "L1", "L9", "M7"], width=3000))


# Group D, discretes and connectors (D_discretes.json / D_discretes.md)
add(from_table("YSO230LR_3225", "YXC YSO230LR differential LVDS oscillator, 3225 six pad (Y601 125 MHz, Y602 100 MHz)",
               "Y?", left=["1", "2"], right=["4", "5"], top=["6"], bottom=["3"], width=1000))

add(from_table("E3SB_XTAL", "Hosonic E3SB 3225 crystal, pins 1 and 3 crystal, pins 2 and 4 ground",
               "Y?", left=["1"], right=["3"], bottom=["2", "4"], width=800,
               rename={"1": "XTAL1", "3": "XTAL2"}))

add(from_table("TYPE-C-31-M-12", "Korean Hroparts TYPE-C-31-M-12 USB C receptacle, 16 pin USB 2.0",
               "J?",
               left=["A4", "A9", "B4", "B9"],
               right=["A5", "B5", None, "A6", "B6", "A7", "B7", None, "A8", "B8"],
               bottom=["A1", "A12", "B1", "B12", None, "SH1", "SH2", "SH3", "SH4"], width=1200))


# Group E, remaining connectors, crystal and switches (E_connectors.json / E_connectors.md)
# Display names for numbered pins come from each pin's description in the CSV.
add(from_table("HR911130A", "HanRun HR911130A RJ45 with gigabit magnetics and two LEDs, through hole "
               "(CT = the four chip side centre taps joined, pin 1; GRN and YEL = LED anode A and cathode K)",
               "J?",
               left=["2", "3", "4", "7", "5", "6", "8", "9", None, "1"],
               right=["11", "12", "14", "13", None, "10"],
               bottom=[None, "SH1", "SH2"], width=1300,
               rename={"1": "CT", "11": "GRN_A", "12": "GRN_K", "13": "YEL_K", "14": "YEL_A"}))

add(from_table("XTAL_YSX321SL", "YXC YSX321SL 3225 crystal (Y701 25 MHz), pins 1 and 3 crystal, 2 and 4 ground",
               "Y?", left=["1"], right=["3"], bottom=["2", "4"], width=800,
               rename={"1": "XTAL1", "3": "XTAL2"}))

add(from_table("XTAL25_L327S250L11L", "Lucki L327S250L11L 25 MHz 12 pF 3225 crystal (Y701), pins 1 and 3 crystal, 2 and 4 ground",
               "Y?", left=["1"], right=["3"], bottom=["2", "4"], width=800,
               rename={"1": "XTAL_IN", "3": "XTAL_OUT"}))

add(from_table("SMA_EDGE", "XUNPU SMA-KE-347 edge launch SMA jack for a 1.6 mm board, 50 ohm",
               "J?", left=["1"], right=[], bottom=[None, "2"], width=600))

add(from_table("CONN_JTAG14_XILINX", "Molex 87831-1420 2 mm 2x7 shrouded header, AMD/Xilinx 14 pin JTAG pinout (DS593)",
               "J?",
               left=["1", "3", "5", "7", "9", "11", "13"],
               right=["2", "4", "6", "8", "10", "12", "14"], width=1600,
               rename={"1": "NC"}))

add(from_table("CONN_02x12_BOX", "2.54 mm 2x12 shrouded box header (expansion), odd pins left, even right",
               "J?",
               left=[str(n) for n in range(1, 25, 2)],
               right=[str(n) for n in range(2, 25, 2)], width=600))

add(from_table("SW_TACT_TS1187A", "XKB TS-1187A SMD tactile switch, A and B joined, C and D joined, press joins both pairs",
               "SW?", left=["A", "B"], right=["C", "D"], width=600))

# Group G, ADC sheet parts (G_adc_parts.json). K2 and the common node sit where the clamp on the
# ADC sheet needs them: K2 goes to the positive rail, A1 to ground, the common node to the signal.
add(from_table("BAV99_SOT23", "Nexperia BAV99 high speed switching diode, two diodes in series, SOT-23 "
               "(1 = A1 anode of diode 1, 2 = K2 cathode of diode 2, 3 = common node K1 and A2)",
               "D?", left=["2", None, "1"], right=[None, "3"], width=600))

# by library name, for the sheet modules: SYM["TPS62130_RGT"]
SYM = {s.name: s for s in IC}
