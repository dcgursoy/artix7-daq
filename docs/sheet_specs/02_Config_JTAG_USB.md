# 02 Config_JTAG_USB

Sheet file `02_Config_JTAG_USB.SchDoc`, generator `tools/schgen/sheet_02_config.py`, drafted 2026-12-21 in Phase 4 and updated the same day with the coordinator's decisions.

## Purpose

This sheet turns the USB C data pair into a JTAG cable and a UART for the host, and it holds everything the FPGA needs to configure itself. U201 (FT2232H) runs channel A as the MPSSE JTAG engine that Vivado programs with `program_ftdi`, and channel B as a UART to the FPGA. U202 stores the FT2232H configuration, Y201 clocks it and U204 protects the USB lines. J202 is the 2 mm AMD cable header in parallel with channel A. U301 part 1 is bank 0 of the XC7A35T, with the mode, CFGBVS, PROGRAM_B, INIT_B and DONE circuits, the JTAG pins and the XADC supply pins. U203 is the W25Q128JV flash the FPGA boots from in master SPI x4 mode.

## Sources

| Short name | Document | Used for |
|---|---|---|
| FT_000061 | FTDI FT2232H datasheet, version 2.6, clearance FTDI#77 | Pin functions, supply wiring, EEPROM, crystal, I/O levels |
| FT_000114 | FTDI FT2232H Mini Module datasheet, version 1.7, clearance FTDI#72, LCSC datasheet copy for C17634560 | VPHY and VPLL ferrite bead value |
| UG908 | AMD Vivado Programming and Debugging, 2025.2, released 2025-11-20, web page "Programming FTDI Devices for Vivado Hardware Manager Support" | program_ftdi, channel A as JTAG |
| Trenz | Trenz Electronic wiki page "AMD FTDI JTAG Programmer", wiki.trenz-electronic.de/display/PD/AMD+FTDI+JTAG+Programmer, last modified January 14, 2026, read 2026-12-21. Third party source, not AMD | ADBUS4 and ADBUS6 functions, FT_PROG warning |
| Ethereal Wake | "Xilinx JTAG Support on FTDI", etherealwake.com/2024/06/xilinx-ftdi-jtag, June 23, 2024, copyright Jonathan McGee, read 2026-12-21. Third party source, not AMD | ADBUS4 to ADBUS7 on six AMD boards |
| UG1366 | AMD VCK190 Evaluation Board User Guide, v1.2, September 13, 2024, sections "System Reset POR_B" and "PMC MIO[42:43] UART0", read on docs.amd.com on 2026-12-21 | FT4232HL U20 as a POR_B source, its port AD as JTAG |
| ftdieeprom.tcl | AMD script `scripts/program_ftdi/ftdieeprom.tcl` in Vivado 2025.2.1, FT2232H record | What program_ftdi writes to U202 |
| UG470 | AMD 7 Series FPGAs Configuration User Guide, v1.17, December 5, 2023, fetched from docs.amd.com on 2026-12-21 | Mode pins, CFGBVS, pullups, master SPI x4, JTAG pins |
| UG480 | AMD XADC User Guide, v1.11, June 13, 2022 (Japanese edition) | XADC pins when only on chip sensors are used |
| UG475 | AMD 7 Series Packaging and Pinout, v1.20, March 13, 2024 | DXP, DXN, VCCBATT, CFGBVS |
| UG483 | AMD 7 Series PCB Design Guide, v1.14 | VCCO_0 decoupling |
| DS181 | AMD Artix 7 Data Sheet, v1.27.1, July 3, 2024 | LVCMOS33 input levels, CIN, VCCBATT, TCK limits |
| DS593 | AMD Platform Cable USB II, v1.5.1, August 6, 2018 | J202 pinout, VREF, cable output stage, isolation options |
| SLLSEG9C | TI TPD2E2U06, June 2013, revised December 2019 | ESD part wiring |
| DS21794G | Microchip 93LC56B | EEPROM pins |
| W25Q128JV | Winbond W25Q128JV, revision J, April 25, 2024 | Flash pins, /CS pullup note |
| Hosonic | Hosonic E3SB12E00004KE crystal specification, version 10C0, issued 2015-09-06 | CL, ESR, tolerances |
| KENTO | KENTO KT-0603G specification, revision A.0, 2018-12-06 | LED forward voltage and current |
| GZ10130000 | Sunlord GZ Series ferrite bead specification, SPEC No. GZ10130000, Rev. 01, PDF created 2013-11-19, LCSC copy for C74328 | Land pattern of FB201 and FB202 |
| GZ sheet | Sunlord GZ Series catalogue sheet, revised 2024/6/19, the PDF JLCPCB links for C1002 | Bead rating and body |
| Project | `docs/power_tree.md`, `docs/parts.csv`, `docs/design_log.md`, `docs/sheet_specs/ferrite_filters.md`, `docs/sheet_specs/passives.csv`, pin tables and `H_config_parts.json` in `docs/part_verification/phase3/` | Rails, part picks, pin numbers, footprints |

Page numbers are PDF pages. For FT_000061, UG470, UG480, UG483 and DS593 the PDF page equals the printed page. FT_000114 Figure 5.1 is on PDF page 10, printed page 9.

## Parts

| Ref | Symbol | Value | Function | MPN and LCSC | Source |
|---|---|---|---|---|---|
| U201 | FT2232HL_LQFP64 | FT2232HL-REEL | USB to JTAG (A) and UART (B) | FTDI FT2232HL-REEL, C27882 | parts.csv |
| U202 | 93LC56B_OT | 93LC56BT-I/OT | FT2232H configuration EEPROM | Microchip 93LC56BT-I/OT, C190271 | parts.csv |
| U203 | W25Q128JVS_SOIC8 | W25Q128JVSIQ | Configuration flash | Winbond W25Q128JVSIQ, C97521 | parts.csv |
| U204 | TPD2E2U06_DRL | TPD2E2U06DRLR | USB D+ and D− ESD | TI TPD2E2U06DRLR, C1972959 | parts.csv |
| U301 part 1 | XC7A35T_FTG256 | XC7A35T-1FTG256C | Bank 0 configuration, JTAG, XADC | AMD XC7A35T-1FTG256C, C1521698 | parts.csv |
| Y201 | E3SB_XTAL | 12 MHz | FT2232H crystal | Hosonic E3SB12E00004KE, C2757519 | parts.csv |
| J202 | CONN_JTAG14_XILINX | 87831-1420 | AMD 2 mm JTAG header | Molex 87831-1420, C240854 | parts.csv |
| SW201 | SW_TACT_TS1187A | TS-1187A | PROGRAM_B push button | XKB TS-1187A-B-A-B, C318884 | parts.csv (same part as SW301), UG470 Table 2-4 |
| D201 | LED | Green | DONE indicator | KENTO KT-0603G, C12624 | parts.csv |
| FB201, FB202 | FB | 600 Ω | VPHY and VPLL filter beads | Sunlord GZ1608D601TF, C1002 (new pick) | FT_000061 Figure 6.1, FT_000114 Figure 5.1 |
| C201 | CAP | 100 nF | U201 VREGIN, CAP 100nF 10% 16V X7R 0402 | passive | FT_000061 Figure 6.1, p.27 |
| C202 | CAP | 4.7 µF | U201 VREGOUT, CAP 4.7uF 10% 16V X5R 0603 | passive | FT_000061 p.50 (3.3 µF minimum), FT_000114 Figure 5.1 C2 |
| C203 to C205 | CAP | 100 nF | U201 VCORE pins 12, 37, 64, CAP 100nF 10% 16V X7R 0402 | passive | FT_000061 Figure 6.1 |
| C206 to C209 | CAP | 100 nF | U201 VCCIO pins 20, 31, 42, 56, CAP 100nF 10% 16V X7R 0402 | passive | FT_000061 Figure 6.1 |
| C210, C212 | CAP | 4.7 µF | VPHY and VPLL after the bead, CAP 4.7uF 10% 16V X5R 0603 | passive | FT_000061 Figure 6.1 |
| C211, C213 | CAP | 100 nF | VPHY pin 4 and VPLL pin 9, CAP 100nF 10% 16V X7R 0402 | passive | FT_000061 Figure 6.1 |
| C214 | CAP | 100 nF | U202 VCC, CAP 100nF 10% 16V X7R 0402 | passive | FT_000061 Figure 7.1 |
| C215, C216 | CAP | 33 pF | Y201 load capacitors, CAP 33pF 5% 50V C0G 0402 | passive | Calculation 1 |
| C217 | CAP | 100 nF | U203 VCC, CAP 100nF 10% 16V X7R 0402 | passive | Open question 3 |
| C218 | CAP | 470 nF | VCCADC_0 to GNDADC_0, CAP 470nF 10% 50V X5R 0402 | passive | UG480 Figure 6-1, power_tree.md 6 |
| C219 | CAP | 100 nF | VCCADC_0 to GNDADC_0 at the balls, CAP 100nF 10% 16V X7R 0402 | passive | UG480 Figure 6-1 note 1 |
| C220 | CAP | 47 µF | VCCO_0 at U301 L6, CAP 47uF 20% 10V X5R 1206 | passive | UG483 Table 2-2 bank 0 column, power_tree.md 2 |
| R201 | RES | 12 kΩ | U201 REF to GND, RES 12k 1% 0402 | passive | FT_000061 Table 3.3, p.27 |
| R202 | RES | 1 kΩ | U201 RESET# pullup, RES 1k 1% 0402 | passive | FT_000061 Figure 6.1, p.26 |
| R203, R204 | RES | 10 kΩ | EECS and EECLK pullups, RES 10k 1% 0402 | passive | FT_000061 Figure 6.1 and Figure 7.1 |
| R205 | RES | 10 kΩ | EEPROM DO pullup, RES 10k 1% 0402 | passive | FT_000061 Table 3.4 |
| R206 | RES | 2.2 kΩ | EEPROM DO to EEDATA, RES 2.2k 1% 0402 | passive | FT_000061 Table 3.4 |
| R207, R208, R210 | RES | 220 Ω | Series isolation TCK, TDI, TMS at U201, RES 220R 1% 0402 | passive | Calculation 2 |
| R209 | RES | 330 Ω | Series isolation TDO at U201, RES 330R 1% 0402 | passive | Calculation 2 |
| R211, R212 | RES | 4.7 kΩ | PROGRAM_B and INIT_B pullups, RES 4.7k 1% 0402 | passive | UG470 Table 2-4, Figure 2-14 |
| R213 | RES | 330 Ω | DONE pullup, RES 330R 1% 0402 | passive | UG470 Figure 2-14 |
| R214 | RES | 150 Ω | DONE LED series resistor, RES 150R 1% 0402 | passive | Calculation 3 |
| R215 | RES | 2.2 kΩ | FCS_B pullup, RES 2.2k 1% 0402 | passive | UG470 Table 2-4 (4.7 kΩ or less) |
| R216, R217 | RES | 4.7 kΩ | D02 and D03 pullups, RES 4.7k 1% 0402 | passive | UG470 Table 2-4, Figure 2-14 |
| R218 | RES | 10 kΩ | FTDI_RXD pullup, RES 10k 1% 0402 | passive | Calculation 5 |
| R219 | RES | 10 kΩ | ADBUS4 pullup, VCCO_TAG_ON high, RES 10k 1% 0402 | passive | Trenz and Ethereal Wake, JTAG section |

50 parts. The one new part number is the ferrite bead, Sunlord GZ1608D601TF (C1002), a JLCPCB Basic part with 787,684 in stock on 2026-12-21. The GZ sheet (p.3) rates it 600 Ω at 100 MHz, 0.45 Ω maximum DC resistance and 200 mA. Its footprint SUNLORD_GZ1608_0603 is recorded in `H_config_parts.json`. Sunlord's Table 4-1 (GZ10130000 p.3) gives the gap, land length and land width each as 0.60 to 0.80 mm, and the footprint uses the middle of each range, 0.70 mm. SW201, D201, FB201 and FB202 are approved and listed in parts.csv.

The passives match rows of `passives.csv`. The catalogue now also lists a 3.3 µF part (C51412), a 2.4 kΩ part (C25882) and a 470 nF X7R part in 0402 (C471404). C202, R215 and C218 keep the parts they were drawn with, because those still meet their sources, as explained below.

Pin numbers come only from the phase 3 pin tables. Bank 0 balls come from `xc7a35tftg256pkg.txt` through `symbols_fpga.build()`, and bank 0 has a single VCCO_0 ball, L6.

## Connections and values

### USB and ESD

USB_DP and USB_DN arrive as ports from J101 on the Power sheet and go straight to U201 DP (pin 8) and DM (pin 7), as Figure 6.1 (p.50) draws them with no series parts. FTDI's Mini Module differs and shows 10 Ω in each line (open question 2). U204 shunts both lines to GND. TI's simplified schematic (SLLSEG9C p.1) puts D− on pin 3 and D+ on pin 5 with pin 4 to ground, and the sheet follows it. Pins 1 and 2 are NC and may float (SLLSEG9C p.3), so they carry No ERC markers. U204 belongs at the connector, so it is drawn at the port end of the lines and the layout notes place it next to J101.

### FT2232H supplies

The board takes all its power from USB VBUS, so the bus powered wiring of Figure 6.1 applies, with +3V3 standing in for the example's 3.3 V LDO. The FT2232H data and power always come and go together, which is also why PWRSAV# (BCBUS7, pin 59) stays open as in Figure 6.1. Table 3.3 (p.10) says PWRSAV# is only for self powered designs.

* VREGIN (50) takes +3V3 with C201 100 nF. Section 4.2 (p.27) asks for a filter capacitor at VREGIN and Figure 6.1 shows 100 nF on the 3.3 V node.
* VREGOUT (49) feeds the three VCORE pins (12, 37, 64) on the sheet only rail FT_VCORE. Table 3.2 (p.10) names 3.3 µF and p.50 calls that the minimum. C202 is 4.7 µF, the value FTDI fits at VREGOUT on its own Mini Module (FT_000114 Figure 5.1, C2), because a 3.3 µF part could fall below the minimum with its tolerance. Each VCORE pin gets 100 nF (C203 to C205) as in Figure 6.1.
* The four VCCIO pins (20, 31, 42, 56) all go to +3V3 with 100 nF each (C206 to C209). Table 3.2 warns that leaving any VCCIO pin open makes the part fail.
* VPHY (4) and VPLL (9) each get their own filter from +3V3, a bead followed by 4.7 µF and 100 nF, which is Figure 6.1. FT_000061 asks for an LC filter (Table 3.2) but gives no inductor value. FTDI's own FT2232H Mini Module (FT_000114 Figure 5.1, PDF p.10) uses 600 Ω 0.5 A beads (FB2, FB3) in that place, so FB201 and FB202 are 600 Ω beads. VPHY and VPLL draw 60 mA at most (Table 5.4, p.49), so the 200 mA Basic part has three times margin and drops at most 27 mV. FTDI draws the 4.7 µF parts as polarized capacitors. A ceramic of the same value is used here, which is accepted as drawn. Calculation 4 estimates the resonance.
* The eight GND pins and AGND (10) share one ground bus, as Figure 6.1 ties AGND to GND.

Section 4.2 (p.27) also contains the sentence "connect VREGOUT to the pins that require the +1.8V including VREGIN". That contradicts the sentence before it, Table 3.2 and Figures 6.1 to 6.4, which all put VREGIN on 3.3 V. The sheet follows Table 3.2 and Figure 6.1 (open question 4).

### FT2232H control pins

* REF (6) goes to GND through R201, 12 kΩ 1 percent (Table 3.3, p.10, and Section 4.2, p.27).
* RESET# (14) is pulled to +3V3 through R202, 1 kΩ. Section 4.2 (p.26) says RESET# should be tied to VCCIO when unused and Figure 6.1 uses 1 kΩ.
* TEST (13) goes to GND for normal operation (Table 3.3).
* PWREN# (60) and SUSPEND# (36) are outputs with no user here and carry No ERC markers.

### Crystal

Y201 sits between OSCI (2) and OSCO (3) with a load capacitor from each side to GND, as Figure 6.5 (p.54) shows. Y201 pins 2 and 4 are its case grounds (Hosonic p.4). FTDI shows 27 pF only as an example and asks for the crystal maker's value (p.54), and Hosonic gives CL = 20 pF (p.3). C215 and C216 are 33 pF C0G from Calculation 1, which relies on an assumed stray capacitance. The value is confirmed and gets a frequency check at bring up (see Bring up checks). Hosonic's ±10 ppm tolerance, ±10 ppm stability and ±2 ppm first year aging total 22 ppm against the 30 ppm Table 6.1 allows.

### EEPROM

U202 follows Figure 7.1 (p.55), which draws this exact 93LC56BT-I/OT. EECS (63) goes to CS (5), EECLK (62) to CLK (4) and EEDATA (61) directly to DI (3). DO (1) reaches EEDATA through R206, 2.2 kΩ, and is pulled up by R205, 10 kΩ (Table 3.4, p.10 and 11). Figure 6.1 also pulls EECS and EECLK up with 10 kΩ (R203, R204), and Figure 7.1 shows the same three 10 kΩ pullups. Figure 7.1 labels the series resistor 2k while Table 3.4 and Figures 6.1 to 6.4 say 2.2 kΩ, so the sheet uses 2.2 kΩ. VCC takes +3V3 with C214, the 0.1 µF of Figure 7.1. Section 4.2 (p.27) asks for a 16 bit EEPROM that runs a 1 Mbit/s clock from 3.0 to 3.6 V, which the Phase 1 pick meets.

### JTAG

UG908 says program_ftdi makes channel A the USB to JTAG interface of an FT2232H and leaves the other channel as a UART. FT_000061 Table 3.9 (p.14) maps MPSSE channel A to ADBUS0 TCK out, ADBUS1 TDI out, ADBUS2 TDO in and ADBUS3 TMS out. These four lines run through R207 to R210 to the shared nets JTAG_TCK, JTAG_TDI, JTAG_TDO and JTAG_TMS, which reach U301 bank 0 (TCK L7, TDI N7, TDO N8, TMS M7) and J202 (TMS 4, TCK 6, TDO 8, TDI 10, DS593 Figure 14, p.15).

The series resistors exist because two masters can reach the same pins. The AMD cable tristates its drivers between operations behind 30.1 Ω and 20 kΩ pullups (DS593 p.20). In MPSSE mode the FT2232H drives TCK, TDI and TMS as outputs (Table 3.9), and with a blank EEPROM channel A starts as a UART whose TXD and RTS# outputs land on TCK and TDO (Table 3.5, p.11, and Section 4.2, p.27). Without resistors either case puts two push pull drivers against each other. DS593 Figure 16 (p.17) shows AMD's other answer, multiplexers switched by the cable's PGND pin, which needs a new part. The resistors sit at U201 so the FPGA and header side of each line stays strong. With 220 Ω the contention current stays below 14 mA and the cable can always pull a line low against the FT2232H. It can pull a line high in typical conditions but not in every worst case. The 330 Ω of R209 keeps the FPGA's TDO below the cable's low threshold even if ADBUS2 drives high (Calculation 2). So the resistors protect the drivers in a clash, and the working rule is to close the FT2232H's channel A in Vivado before using a cable on J202. They also slow the edges, which with the FPGA and FT2232H timing limits TCK to 15 MHz or less, and to 10 MHz or less while an idle cable hangs on J202. No external JTAG pullups are added, because TCK, TMS, TDI and TDO have internal pullups (UG470 Table 3-1, p.64) and UG470 asks for 10 kΩ only on buffered lines (Table 2-4, p.20).

UG908 also asks for FTDI connectivity "including ADBUS0-7" to match the VCK190 schematic XTP610. AMD's XTP610 download stays an empty archive even with a signed in account (tried twice on December 21, 2026), so the pins were settled from other sources.

* Ethereal Wake tabulates the FTDI pins of AMD's KR260, KV260, SP701, VCK190, VCU128 and ZCU216. ADBUS4 is VCCO_ON, an input that is high when the target is powered. ADBUS5 is OE_B, an optional active low output enable for level shifters. ADBUS6 is POR_B and ADBUS7 is SRST_B, resets for processor devices that stay open for plain FPGAs. For the VCK190 it lists only VCCO_ON and POR_B as used.
* UG1366 confirms the POR_B part. It names the FTDI chip U20, an FT4232HL, as one source of POR_B, and its port table gives port AD to the JTAG chain.
* The Trenz wiki describes FTDI devices that carry AMD's cable EEPROM and is consistent with this on ADBUS4 and ADBUS6. It calls ADBUS4 VCCO_TAG_ON, an input that must be high or floating to enable JTAG, and ADBUS6 FTDI_PROG_B, an optional output. It does not mention ADBUS5 or ADBUS7.

The sheet matches this for an FPGA without a processor. ADBUS4 is tied high to +3V3, which is VCCO_0, and ADBUS5, ADBUS6 and ADBUS7 stay open. The use of ADBUS4 rests on two agreeing third party sources, and that of ADBUS5 and ADBUS7 on Ethereal Wake alone. None of the three rests on AMD's schematic itself.

Trenz measured a floating ADBUS4 at only about 2.5 V against the 2.0 V input threshold. R219 therefore pulls ADBUS4 to +3V3 with 10 kΩ. The pin's leakage of about 10 µA (FT_000061 Table 5.3) drops 0.1 V on it, so ADBUS4 sits at 3.08 V or more. With a blank U202 the same pin is the DTR# output (Table 3.5), which sinks only 0.35 mA through R219.

J202 VREF (pin 2) goes straight to +3V3, the bank 0 supply. DS593 p.20 says VREF must be a regulated voltage with no current limiting resistor in series, and the cable powers its buffers from it. Pins 3, 5, 7, 9 and 11 are GND (DS593 Figure 15 note 2). PGND (13) is an optional open drain signal and HALT/INIT/WP (14) is not used for 7 series JTAG, so both stay open with pins 1 and 12, as the pin table records.

### UART

Channel B in RS232 mode puts TXD on BDBUS0 (38) as an output and RXD on BDBUS1 (39) as an input (Table 3.5, p.11). They leave the sheet as FTDI_TXD and FTDI_RXD. R218 pulls FTDI_RXD to +3V3, because the FPGA pin that drives it floats until configuration ends (see PUDC_B below). Handshake pins and every other unused pin of U201 carry No ERC markers. The only "tie to VCCIO" notes in FT_000061 concern the SIWU pins in FIFO and bit bang modes (Tables 3.6 to 3.8), which this board does not use.

### Configuration mode and bank 0 supply

* M[2:0] = 001 selects master SPI for x1, x2 and x4 (UG470 Table 2-2, p.18). M0 (M9) goes to +3V3, M1 (M10) and M2 (M11) to GND, directly as Figure 2-14 shows and Table 2-4 (p.20) allows.
* CFGBVS (E7) goes to VCCO_0. Table 2-4 (p.20) and UG475 Table 1-12 (p.22) require this when VCCO_0 is 2.5 V or 3.3 V. Bank 14 also runs at 3.3 V, which Table 2-4 asks for when its configuration pins are used.
* VCCO_0 (L6) is +3V3 with its own 47 µF, C220. UG483 Table 2-2 (p.15) gives bank 0 of the XC7A35T in FTG256 a separate column with one 47 µF and no smaller capacitors, and power_tree.md section 2 follows that strict reading. UG483 Table 2-5 (p.19) asks for X7R or X5R at 6.3 V or more and allows a body smaller than its 1210, so the CL31A476MPHNNNE fits, an X5R part rated 10 V in 1206. It still loses about 43 percent of its capacitance at 3.3 V (03_FPGA_Banks.md, Calculation 6), a loss UG483 does not mention, and its ESR was not checked against the 1 to 40 mΩ of Table 2-5.
* VCCBATT (F8) goes to GND. The AES key battery is not used, and UG470 Table 2-4 (p.28), UG470 Table 5-7 (p.80) and DS181 Table 2 note 9 (p.3) allow GND or VCCAUX. Figure 2-14 shows GND.

### PROGRAM_B, INIT_B, DONE

* PROGRAM_B (L9) has R211, 4.7 kΩ to VCCO_0 (Table 2-4, p.21, asks for 4.7 kΩ or less). Table 2-4 also recommends a push button to GND, which is SW201.
* INIT_B (K10) has R212, 4.7 kΩ to VCCO_0 (Table 2-4, p.21, 4.7 kΩ or less).
* DONE (H10) has R213, 330 Ω to VCCO_0 as in Figure 2-14 (p.51). Table 2-4 (p.22) says DONE has an internal pullup of about 10 kΩ and that the external 330 Ω circuit may still be used. D201 with R214 hangs from DONE to GND, so it lights only after the FPGA releases DONE. R213 and R214 in series set the LED current, and DONE then sits at the LED voltage plus the drop on R214, well above VIH (Calculation 3). While DONE is low the FPGA sinks 10.5 mA, inside the 12 mA drive of its dedicated outputs (UG470 p.17), and the LED is dark.

### Flash

U203 is wired as Figure 2-14 (p.51) and Table 2-4 (pp.24 to 27) describe.

| FPGA function | Ball and sheet | Flash pin | Net | Pullup |
|---|---|---|---|---|
| CCLK_0 | E8, this sheet | CLK (6) | CCLK | none |
| FCS_B | L12, FPGA sheet | /CS (1) | QSPI_CS_N | R215 2.2 kΩ to +3V3 |
| D00_MOSI | J13, FPGA sheet | DI IO0 (5) | QSPI_DQ0 | none |
| D01_DIN | J14, FPGA sheet | DO IO1 (2) | QSPI_DQ1 | none |
| D02 | K15, FPGA sheet | /WP IO2 (3) | QSPI_DQ2 | R216 4.7 kΩ to +3V3 |
| D03 | K16, FPGA sheet | /HOLD IO3 (7) | QSPI_DQ3 | R217 4.7 kΩ to +3V3 |

Table 2-4 asks for 4.7 kΩ or less on FCS_B (p.27) and exactly 4.7 kΩ on D02 and D03 (p.26), all to VCCO_14. Figure 2-14 draws 2.4 kΩ on FCS_B. R215 is 2.2 kΩ, which meets the table and is close to the figure. VCCO_14 is the same +3V3 rail. The FCS_B pullup also keeps /CS tracking VCC at power up, as W25Q128JV pp.10 and 13 ask. UG470 (p.53, Power-on Sequence Precautions) wants the flash ready before the FPGA sends its read command, and that holds here because both run from +3V3 and the FPGA waits at least 10 ms after power up (DS181 Table 66 TPOR, p.58) while the flash needs only 20 µs after its supply is valid (W25Q128JV tVSL, PDF p.62). The IQ part ships with QE fixed at 1, so pins 3 and 7 work as IO2 and IO3 (design log, Phase 1 item 3). The datasheet gives no decoupling value, so C217 is the usual 100 nF at VCC (open question 3). UG470 Figure 2-14 notes 4 and 6 say CCLK may need termination and the flash data lines may need series resistors, both decided by simulation. The decision is to fit neither and to keep these traces short, as the layout notes say.

### PUDC_B high during configuration

The FPGA sheet ties PUDC_B to +3V3 through a resistor. That disables the internal pullups on every SelectIO pin, so banks 14, 15, 34 and 35 float from power up until configuration ends (UG470 Table 2-4, p.22, and p.81). UG470 Table 2-2 note 1 (p.18) says PUDC_B is independent of the configuration interfaces, so master SPI works with it high. Figure 2-14 draws PUDC_B at GND, so each line on this sheet was checked for a dependence on those pullups.

| Line | What holds it while the FPGA pin floats | Result |
|---|---|---|
| QSPI_CS_N | R215 2.2 kΩ | High within 0.04 V of the flash supply (Calculation 5), so the flash stays deselected until the FPGA drives FCS_B |
| QSPI_DQ2, QSPI_DQ3 | R216 and R217 4.7 kΩ | High within 0.08 V of the supply. UG470 asks for external resistors here in any case |
| QSPI_DQ0 | Nothing after the read command and address | UG470 p.49 note 4 says MOSI goes high impedance there. The flash treats its input as don't care during the dummy clocks and wants the pin released before data starts (W25Q128JV p.32) |
| QSPI_DQ1 | The flash while it is selected, nothing while /CS is high | The FPGA reads it only while the flash drives it |
| CCLK | The FPGA itself in master mode | Dedicated bank 0 pin, not a SelectIO pin |
| FTDI_RXD | R218 10 kΩ | Holds the UART idle level, so the host sees no false characters. FT_000061 (p.8) promises an internal pullup only for pins marked `**`, and RXD is not one of them |
| FTDI_TXD | U201 drives it | No change |
| JTAG pins | Their own pullups | Active regardless of the mode (UG470 Table 3-1 note 1, p.64) |
| PROGRAM_B, INIT_B, DONE | R211, R212, R213 | External resistors, so no change. INIT_B's external pullup is required (UG470 Figure 2-14 note 2) |

### XADC and temperature diode

The XADC only monitors on chip temperature and supplies (power_tree.md section 6).

* VCCADC_0 (G8) takes +1V8_VCCADC from FB102 on the Power sheet. C219 100 nF and C218 470 nF go from VCCADC_0 to GNDADC_0 at the balls, which is UG480 Figure 6-1 (p.64) for the on chip reference with the 100 nF closest (note 1). Table 1-1 (p.8) forbids tying VCCADC to GND and asks for the 1.8 V supply even when the XADC is unused. The 0.56 Ω and 10 µF damping pair for this filter is on the Power sheet next to FB102 (power_tree.md section 6).
* GNDADC_0 (G7) is the GNDADC net that FB103 returns to GND on the Power sheet (UG480 Table 1-1 and Figure 6-1).
* VREFP_0 (J8) and VREFN_0 (H7) go to GNDADC, which selects the on chip reference (UG480 p.63, Figure 6-1, Table 1-1).
* VP_0 (H8) and VN_0 (J7) go to GND when unused (UG480 Table 1-1).
* DXP_0 (K8) and DXN_0 (K7) go to GND when unused (UG475 Table 1-12, p.26).

## Calculations

### 1. Crystal load capacitors

The two capacitors appear in series to the crystal, together with the stray capacitance of the pins and traces.

* CL = C215 × C216 / (C215 + C216) + Cstray, so C215 = C216 = 2 × (CL − Cstray).
* CL = 20 pF (Hosonic p.3). FT_000061 gives no OSCI or OSCO capacitance, so Cstray of 3 to 5 pF for the pins and two short traces is an assumption.
* 2 × (20 − 5) = 30 pF and 2 × (20 − 3) = 34 pF. 33 pF is the E12 value inside that span.
* With 33 pF the effective load is 16.5 pF plus 3 to 5 pF, so 19.5 to 21.5 pF against the 20 pF the crystal is cut for.

Hosonic gives no motional capacitance, so the pulling in ppm per pF cannot be computed. The 8 ppm left between the crystal's 22 ppm and FTDI's 30 ppm covers this mismatch only if the stray estimate holds. The drive level (200 µW maximum, Hosonic p.3) cannot be checked because FTDI gives no oscillator data.

### 2. JTAG series resistors

The board values on +3V3 are 3.182 V at least, 3.307 V nominal and 3.456 V at most, with the converter's power save mode counted (power_tree.md section 2). The FPGA inputs need 0.8 V or less for a low and 2.0 V or more for a high (DS181 Table 8, p.9). The FT2232H inputs have the same two limits (FT_000061 Table 5.3, p.48).

**Cable output.** DS593 Table 9 (p.33) gives the Platform Cable USB II a VOL of 0.40 V at most at 16 mA and a VOH of 2.25 V at least at 8 mA, both at a VREF of 3.3 V. The table does not say where on the output they apply. The cable's own 30.1 Ω resistor (p.20 and Figure 20) drops 0.48 V at 16 mA, more than the whole VOL limit, so the limits must describe the buffer before that resistor. That makes the cable's source resistance at most 0.40 V / 16 mA + 30.1 Ω = 55 Ω for a low and (3.3 − 2.25) V / 8 mA + 30.1 Ω = 161 Ω for a high.

| Clash on TCK, TDI or TMS | Formula | Level at the FPGA | Margin |
|---|---|---|---|
| Cable low against an ideal FT2232H high | 3.456 × 55.1 / 275.1 | 0.69 V | 0.11 V below VIL |
| Cable high against an FT2232H low at its 4 mA setting, typical 90 Ω | 3.3 × 310 / 471 | 2.17 V | 0.17 V above VIH |
| Cable high against an FT2232H low at its 16 mA setting, typical 35 Ω | 3.3 × 255 / 416 | 2.02 V | 0.02 V above VIH |
| Cable high against an ideal FT2232H low | 3.3 × 220 / 381 | 1.90 V | 0.10 V below VIH, not a valid high |

The largest contention current is 3.456 V / 250.1 Ω = 13.8 mA even with a perfect cable driver. That is under the FT2232H's 16 mA drive setting and the cable's 24 mA absolute maximum (DS593 Table 7, p.33). So the drivers are safe in every case, but a cable high against a strongly driven FT2232H low is not guaranteed on paper. With +3V3 at its low end of 3.182 V the 16 mA row falls to 1.95 V, under VIH, and the 4 mA row to 2.09 V. AMD's EEPROM script sets 4 mA (ftdieeprom.tcl), and the rule to close channel A before using a cable already covers this case. With a blank U202 only the first row applies to TCK, because UART TXD idles high there.

**TDO with U202 blank and a cable on J202.** ADBUS2 is then the RTS# output and can drive high against a low TDO through R209. DS181 Table 8 and UG470 p.17 give the FPGA's 12 mA driver a VOL of 0.40 V at most, so at most 33 Ω. The cable adds its 20 kΩ pullup. DS593 Table 9 asks for 0.45 V or less for a low and 1.35 V or more for a high.

| RTS# state | TDO level at the cable | Against DS593 Table 9 |
|---|---|---|
| High, ideal FT2232H driver, FPGA at its VOL limit | 0.32 V at 9.5 mA | 0.13 V of margin |
| High, typical FT2232H output, 80 Ω from its 3.14 V at 2 mA | 0.27 V at 7.8 mA | 0.18 V of margin |
| Low, FPGA driving high from 3.182 V | 2.89 V | 1.5 V of margin |

R209 was 220 Ω at first, which put the first row at 0.46 V, just over the limit. It is 330 Ω since December 21, 2026, which costs about 1.6 ns on TDO, and the header should work before U202 is written.

**TDO with U202 written.** Writing U202 does not make ADBUS2 an MPSSE input. A driver command enables MPSSE (FT_000061 Section 4.6, p.34), and it is not among the EEPROM options of Section 7 (p.55). AMD's program_ftdi sets channel A to FIFO mode and channel B to a virtual COM port (ftdieeprom.tcl, IFAIsFifo7 1 and BIsVCP7 1). Until a program enables MPSSE, ADBUS2 is then FIFO data bit D2, which is normally an input and drives only while RD# is low (Table 3.7, p.12). RD# is ACBUS2 (28), which is open on this board, and Table 3.1 (p.9) marks no internal pullup on it in FIFO mode. So a conflict is unlikely with U202 written but not excluded, and the 330 Ω of R209 covers it as in the table above.

**TCK speed.** The FT2232H's 30 MHz MPSSE maximum is out of reach. The FPGA changes TDO on the falling edge of TCK and the FT2232H samples it on the next rising edge, so one half period must hold the whole round trip.

* The FPGA takes 7 ns at most from TCK to TDO (DS181 Table 66, p.59).
* The FT2232H needs 11 ns of setup (FT_000061 Table 4.3 t6, p.34).
* The 220 Ω edges add RC delay on TCK, and on TDO at ADBUS2. The estimate uses about 20 pF on TCK, which is 8 pF for the FPGA pin (DS181 Table 3) plus an assumed 12 pF for trace and header, and an assumed 10 pF at ADBUS2.

| Case | TCK edge | TDO edge | Half period | Maximum TCK |
|---|---|---|---|---|
| No series resistors at all | 0 | 0 | 18.0 ns | 27.8 MHz |
| 220 Ω, inputs switching at half supply | 3.0 ns | 1.5 ns | 22.6 ns | 22 MHz |
| 220 Ω, inputs switching at the 0.8 V limit | 6.2 ns | 3.1 ns | 27.4 ns | 18 MHz |
| Idle cable adding 25 pF, half supply | 6.9 ns | 1.5 ns | 26.4 ns | 19 MHz |
| Idle cable adding 25 pF, 0.8 V limit | 14.0 ns | 3.1 ns | 35.2 ns | 14 MHz |

TCK is therefore set to 15 MHz or less. DS593 gives no capacitance for the cable or its 6 inch ribbon, so the 25 pF is an assumption. At 15 MHz the 0.8 V case leaves room for only about 19 pF of cable, so an idle cable on J202 calls for 10 MHz or less, which leaves room for about 70 pF, or for unplugging it. The FT2232H's own output resistance slows TCK a little more, and 15 MHz without a cable and 10 MHz with one still hold with its typical 90 Ω added. In the other direction the cable drives TCK itself and starts at 6 MHz by default (DS593 p.8).

### 3. DONE LED

| Quantity | Value | Source |
|---|---|---|
| VF at 5 mA | 2.6 to 3.1 V in bins, ±0.05 V | KENTO p.4 |
| Typical VF at 1 to 2 mA | about 2.4 to 2.5 V | KENTO p.5 curve |
| VCCO_0 | 3.182 to 3.456 V, 3.307 V nominal | power_tree.md section 2 |
| LVCMOS33 VIH | 2.0 V | DS181 Table 8, p.9 |

* LED current I = (VCCO_0 − VF) / (330 + 150) Ω. With a typical 2.45 V it is (3.307 − 2.45) / 480 = 1.8 mA.
* DONE voltage = VF + 150 Ω × I, which is always above VF. Typically 2.45 + 0.27 = 2.72 V. At the lowest supply and a low 2.3 V forward voltage it is still 2.58 V, so DONE reads high with more than 0.5 V of margin.
* In the highest VF bin the LED drops about 2.85 V at 1 mA, which gives about 0.95 mA. The KENTO curve (p.5) puts 1 mA near a quarter of the 5 mA intensity, so the dimmest part still gives roughly 50 mcd.
* While DONE is low, R213 carries 3.456 / 330 = 10.5 mA and dissipates 36 mW, inside an 0402's 62.5 mW. The LED current is 30 mA maximum (KENTO p.3) and never approached.

### 4. VPHY and VPLL filters

The bead drops at most 60 mA × 0.45 Ω = 27 mV. From the 3.182 V worst case of +3V3, VPHY stays at 3.155 V or more, above the 3.0 V minimum of Table 5.4 (p.49).

The filter's resonance is mild, so it is accepted as drawn. An independent review estimated a Q of about 1 to 3, and Sunlord's own data agrees with it.

* The GZ1608D601TF curve (GZ10130000 p.14) reads about 50 Ω of reactance at 10 MHz, which is about 0.8 µH.
* With 3.5 to 4.8 µF after DC bias the resonance sits between about 70 and 95 kHz, and the characteristic impedance is 0.4 to 0.5 Ω.
* With the bead's 0.45 Ω maximum DC resistance, Q is about 1. Sunlord gives no typical value, and Q would reach 3 only if the bead were near 0.15 Ω.
* A Q of 1 peaks by about 3 dB and a Q of 3 by about 10 dB, against about 20 dB for the undamped VCCADC filter in ferrite_filters.md.

FTDI's Mini Module uses the same topology, a 600 Ω bead followed by 4.7 µF and 100 nF on each pin (FT_000114 Figure 5.1), although its 4.7 µF parts are polarized.

### 5. Levels on lines the FPGA leaves floating

The leakage is 15 µA for an FPGA pin (DS181 Table 3, p.3), 2 µA for a flash pin (W25Q128JV Section 9.4, PDF p.63) and 10 µA typical for a tristated FT2232H pin (FT_000061 Table 5.3, p.48).

| Line | Drop on the pullup | Lowest level at 3.182 V | Needed high level |
|---|---|---|---|
| QSPI_CS_N | 17 µA × 2.2 kΩ = 0.04 V | 3.14 V | 2.23 V, 0.7 times VCC |
| QSPI_DQ2, QSPI_DQ3 | 17 µA × 4.7 kΩ = 0.08 V | 3.10 V | 2.23 V |
| FTDI_RXD | 25 µA × 10 kΩ = 0.25 V | 2.93 V | 2.0 V (FT_000061 Table 5.3) |

FT_000061 gives no maximum for its leakage, so the FTDI_RXD row uses the typical figure and relies on almost 1 V of margin. Once configured, the FPGA sinks 3.456 V / 10 kΩ = 0.35 mA through R218 to send a low.

## Interface

Ports come from `interface.ports("sheet_02_config")` unchanged. No interface change is proposed.

| Port | Direction here | Pins on this sheet | Other end |
|---|---|---|---|
| USB_DP | bidirectional | U204.5, U201.8 | Power sheet, J101 A6 and B6 |
| USB_DN | bidirectional | U204.3, U201.7 | Power sheet, J101 A7 and B7 |
| QSPI_CS_N | input | U203.1, R215 | FPGA sheet, FCS_B L12 |
| QSPI_DQ0 | bidirectional | U203.5 | FPGA sheet, D00_MOSI J13 |
| QSPI_DQ1 | bidirectional | U203.2 | FPGA sheet, D01_DIN J14 |
| QSPI_DQ2 | bidirectional | U203.3, R216 | FPGA sheet, D02 K15 |
| QSPI_DQ3 | bidirectional | U203.7, R217 | FPGA sheet, D03 K16 |
| FTDI_TXD | output | U201.38 BDBUS0 | FPGA sheet, R5, a bank 14 input |
| FTDI_RXD | input | U201.39 BDBUS1, R218 | FPGA sheet, T5, a bank 14 output |

Power nets used are +3V3, GND, +1V8_VCCADC and GNDADC. FT_VCORE is a power port net that exists only on this sheet. FT_VPHY and FT_VPLL are local wired nets. CCLK, the JTAG nets and the PROGRAM_B, INIT_B and DONE nets stay on this sheet because U301 part 1 is drawn here.

Notes for the FPGA sheet. PUDC_B (L15) goes high there, and its resistor must be 1 kΩ or less (UG470 Table 2-4, p.22). EMCCLK (M15) is left unconnected in Figure 2-14. The pullups on FCS_B, D02, D03 and FTDI_RXD and the VCCO_0 47 µF are on this sheet, so the FPGA sheet should not repeat them. When the flash is not used after configuration, UG470 p.49 note 3 recommends that the FPGA design drive FCS_B high.

Note for the Power sheet. C218 and C219 sit here at the XADC balls, so FB102's output needs no second 470 nF and 100 nF there. The damping pair stays on the Power sheet.

## Layout notes

* U204 next to J101 on the board, with short D+ and D− stubs and its ground pin straight to the plane. Route USB_DP and USB_DN as a 90 Ω differential pair with the width and gap of docs/layout_plan.md section 2.
* U201 decoupling capacitors at their pins, C202 at VREGOUT pin 49. FB201, FB202 and their capacitors at pins 4 and 9.
* Y201 close to pins 2 and 3 with C215 and C216 at the crystal pads, no other signals under the crystal, and the ground pads into the plane. R201 at pin 6.
* R207 to R210 at the U201 pins, so the shared JTAG nets run from the resistors to the FPGA with J202 on a short stub. Place J202 near the FPGA (DS593 p.28) and treat TCK as a clock (UG470 Table 2-4).
* U203 close to the FPGA, with CCLK (E8) and the four data lines short and point to point. No termination or series resistors are fitted, so the short routing is what keeps these lines clean (UG470 Figure 2-14 notes 4 and 6).
* C219 100 nF closest to G8 and G7, then C218. Run GNDADC as a trace to FB103 and tie VREFP and VREFN to it at the balls (UG480 pp.64 and 68).
* SW201 and D201 where they can be reached and seen. C220 near ball L6.
* program_ftdi must write U202 before Vivado sees the FT2232H as a cable (UG908). J202 serves until then.

## Bring up checks

* **12 MHz crystal.** Run a long MPSSE shift on channel A and measure the TCK frequency at J202 pin 6 with a counter accurate to about 1 ppm. The FT2232H makes its clocks from the crystal through its PLL (FT_000061 Sections 4.1 and 4.2, pp.26 and 27), so TCK carries the same ppm error. It must be within 30 ppm of its nominal value (Table 6.1, p.54). Do not probe OSCI or OSCO, because the probe adds load capacitance. If the frequency is high, raise C215 and C216, and if it is low, reduce them.
* **EEPROM.** Run program_ftdi before expecting Vivado to list the FT2232H, and keep FT_PROG away from U202 afterwards. Trenz reports that Vivado lost the cable once the EEPROM was read back with FT_PROG and written again with the same configuration. UG908 disagrees in part, since it allows FT_PROG for changing the other channels. If the cable disappears, run program_ftdi again.
* **TCK rate.** Set the FT2232H cable to 15 MHz or less in Vivado, and to 10 MHz or less while an idle cable is on J202. If the chain does not read back, lower the rate first, then check that ADBUS4 (U201 pin 21) reads near 3.3 V.
* **Header.** Check that an AMD cable on J202 finds the FPGA with U202 still blank, and measure the TDO low level at J202 pin 8, which must be 0.45 V or less. Repeat both with U202 written, after a power cycle and before Vivado opens channel A, because ADBUS2 is then a FIFO data pin and not an MPSSE input (Calculation 2). Close channel A of the FT2232H in Vivado before using J202.

## Decisions received on 2026-12-21

| Topic | Decision |
|---|---|
| VCCO_0 | Own 47 µF on this sheet, the strict reading of UG483 Table 2-2 |
| VCCADC damping pair | On the Power sheet next to FB102 |
| SW201, D201, FB201, FB202 | Approved and in parts.csv |
| PUDC_B | High through a resistor on the FPGA sheet |
| JTAG series resistors | 220 Ω stay on TCK, TDI and TMS, and R209 on TDO is 330 Ω |
| CCLK and flash data lines | No termination, short traces |
| Crystal load capacitors | 33 pF stay, with the frequency check above |
| ADBUS4 | 10 kΩ to +3V3 (R219) after the independent review, from the Trenz page, which Ethereal Wake supports |
| ADBUS5 to ADBUS7 | Stay open, settled without XTP610 (JTAG section) |
| VPHY and VPLL filters | Accepted as drawn |
| TCK rate | 15 MHz or less |

## Open questions

1. **XTP610.** Closed on December 21, 2026. UG908 2025.2 asks that the FTDI connections "including ADBUS0-7" match the VCK190 schematic XTP610, and AMD's download stays empty even when signed in. ADBUS0 to ADBUS3 follow FT_000061 Table 3.9. ADBUS4 is pulled high on the word of two third party sources, and ADBUS5 to ADBUS7 are open, where UG1366 supports only the reset use of ADBUS6 (JTAG section).
2. **USB series resistors.** FT_000061 Figures 6.1 to 6.4 connect DM and DP directly, while FTDI's Mini Module (FT_000114 Figure 5.1, R4 and R5) puts 10 Ω in each line. The sheet follows the datasheet. Adding the two resistors now would keep both options open.
3. **Flash decoupling.** Settled on December 21, 2026. Winbond gives no value in the W25Q128JV datasheet or in AN0000009. Four outputs that switch the 30 pF test load take 0.41 nC, which moves 100 nF by 4 mV, so C217 is large enough for the edges. The bank 14 capacitors on +3V3 supply slower changes.
4. **Wording conflicts, resolved here but not confirmed.** One sentence in FT_000061 Section 4.2 (p.27) says to connect VREGOUT to VREGIN, against Table 3.2 and Figures 6.1 to 6.4, and the sheet keeps VREGIN on +3V3. Figure 7.1 labels the EEPROM series resistor 2k where Table 3.4 says 2.2 kΩ, and 2.2 kΩ is used. UG480 Table 1-1 (p.8) sends VREFN to GND while p.63 and Figure 6-1 use GNDADC, and the sheet uses GNDADC as power_tree.md does.
5. **R209 value.** Decided on December 21, 2026. R209 is 330 Ω, which gives 0.13 V of margin on TDO while U202 is blank and a cable is on J202 (Calculation 2).
