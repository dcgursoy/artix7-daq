# 04 DDR3L

Sheet file `04_DDR3L.SchDoc`, generator `tools/schgen/sheet_04_ddr3l.py`, drafted 2026-12-21 in Phase 4 and revised the same day after an independent review.

## Purpose

This sheet holds the capture memory U401, the terminations at the far end of its address, command and clock lines, and U402, which makes VTT_DDR and VREF_DDR. The memory runs x16 at 650 Mb/s from the MIG controller in U301. The FPGA side of every signal is on the FPGA_Banks sheet.

## Sources

| Short name | Document | Used for |
|---|---|---|
| Rev. P | Micron 4Gb x4, x8, x16 DDR3L SDRAM, Rev. P 5/17 | Balls, supplies, VREF, ZQ, NC, initialization |
| TN-41-13 | Micron TN-41-13 DDR3 Point-to-Point Design Support, Rev. B 08/13. The micron.com links return 404, so the copy came from cdn.hackaday.io | Memory decoupling, ODT advice |
| UG586 | AMD 7 Series MIS v4.2, November 13, 2024 | Terminations, RESET#, VTT capacitors, routing rules |
| SLUS812E | TI TPS51200, revised September 2025 | U402 |
| UG483 | AMD 7 Series PCB Design Guide v1.14 | FPGA VREF pin capacitors |
| DS181 | AMD Artix 7 DC and AC characteristics v1.27.1 | FPGA pin leakage, LVCMOS33 threshold |
| SLUSC35B | TI AM3358-EP datasheet, April 2015, revised April 2019, fetched from ti.com | CK termination for one x16 DDR3 device, bypass capacitor counts, VREF capacitors |
| UG933 | AMD Zynq 7000 PCB Design Guide v1.12, September 27, 2016, copy from cdn.hackaday.io | Relation of termination to trace impedance |
| SPRABI1D | TI DDR3 design requirements for KeyStone devices, Section 6.2.1, read on ti.com | Cross check of the CK termination |
| Project | `docs/power_tree.md` section 4, `docs/parts.csv`, the pin tables in `docs/part_verification/phase3` | Values already decided, part numbers, pin numbers |

Page numbers are PDF pages. The file `4Gb_DDR3L_dtsheet.pdf` is Rev. M 08/15. The ball map, the ball descriptions and Tables 23 and 24 used here read the same in Rev. M and Rev. P.

## Parts

| Ref | Symbol | Value | Function | MPN and LCSC | Source |
|---|---|---|---|---|---|
| U401 | DDR3L_x16 | MT41K256M16TW-107:P | 4 Gb x16 DDR3L | Micron MT41K256M16TW-107:P, C253882 | parts.csv |
| U402 | TPS51200_DRC | TPS51200DRCR | VTT regulator and VREF buffer | TI TPS51200DRCR, C34771 | parts.csv |
| R401 to R415 | RES | 49.9 Ω 1 % 0402 | DDR_A0 to DDR_A14 to VTT_DDR | passive | UG586 p.175 |
| R416 to R418 | RES | 49.9 Ω 1 % 0402 | DDR_BA0 to DDR_BA2 to VTT_DDR | passive | UG586 p.175 |
| R419 to R424 | RES | 49.9 Ω 1 % 0402 | RAS, CAS, WE, CS, CKE and ODT to VTT_DDR | passive | UG586 p.175 |
| R425, R426 | RES | 49.9 Ω 1 % 0402 | CK pair termination legs | passive | UG586 Figure 64 for the circuit, open question 1 for the value |
| R427 | RES | 4.7 kΩ 1 % 0402 | RESET# pulldown | passive | UG586 p.177 |
| R428 | RES | 240 Ω 1 % 0402 | RZQ at ball L8 | passive | Rev. P p.21 and p.159 |
| R429, R430 | RES | 499 Ω 0.1 % 0402 | REFIN divider | YAGEO RT0402BRD07499RL, C852807 | power_tree.md section 4, Calculation 3 |
| R431 | RES | 10 kΩ 1 % 0402 | PGOOD pullup to +3V3 | passive | SLUS812E 6.3.6, Calculation 9 |
| R432 | RES | 0 Ω 0402 | VOSNS sense tap at the VTT island, series position of the sense filter | passive | SLUS812E 7.2.2.3 and Figure 7-10 (R4) |
| C401 | CAP | 4.7 µF 16 V X5R 0603 | U402 VIN | passive | SLUS812E 7.2.2.1 and Table 7-1 |
| C402, C403 | CAP | 10 µF 10 V X5R 0603 | U402 VLDOIN | passive | SLUS812E 7.4 and Table 7-1 |
| C404 to C406 | CAP | 10 µF 10 V X5R 0603 | U402 VO | passive | SLUS812E 7.2.2.3 |
| C407 | CAP | 22 nF 50 V X7R 0402 | REFIN filter | passive | power_tree.md section 4 |
| C408 | CAP | 100 nF 16 V X7R 0402 | REFOUT | passive | SLUS812E Table 4-1 |
| C409, C410 | CAP | 100 nF 16 V X7R 0402 | VREFCA ball M8 and VREFDQ ball H1 | passive | SLUSC35B Section 7.7.2.3.3.10 (p.171) |
| C411 to C416 | CAP | 1 µF 25 V X5R 0402 | VTT island, one per four resistors | passive | UG586 p.175 and p.646 item 12 |
| C417 | CAP | 100 µF 6.3 V X5R 1206 | VTT island bulk, one per 25 resistors | passive | UG586 p.175 |
| C418 | CAP | 100 nF 16 V X7R 0402 | CK termination node to +1V35 | passive | UG586 Figure 64, p.176 |
| C419 | CAP | DNP, 0402 | Not fitted. VOSNS to GND at U402, capacitor position of the sense filter. The Description names 10 nF 50 V X7R as the starting value | passive, Fitting is "Not fitted" | SLUS812E 7.2.2.3 and Figure 7-10 (C9), Calculation 10 |
| C421 to C424 | CAP | 1 µF 25 V X5R 0402 | U401 core supply | passive | TN-41-13 p.8 and p.9 |
| C425 to C428, C431 to C434 | CAP | 100 nF 16 V X7R 0402 | U401 I/O supply | passive | TN-41-13 p.8 and p.9, count from SLUSC35B Table 7-65 |
| C429, C430 | CAP | 10 µF 10 V X5R 0603 | U401 bulk | passive | SLUSC35B Table 7-64 |
| TP401, TP402 | TP | 1.0 mm pad | VTT_DDR and VREF_DDR for bring up | none | same as the Power sheet |

The sheet has 69 parts, one of them not fitted, and introduces no new non passive part. On 2026-12-21 JLCPCB showed 1,774 of U401 and 45,392 of U402. Every resistor and capacitor finds a part in `passives.csv`.

Pin numbers come from `DDR3L_x16_pins.csv` and `TPS51200_DRC_pins.csv`. A script compared all 96 balls of U401 in the generator with that table and found no difference.

## Connections and values

### U401 memory

**Bytes.** DDR_DQ0 to DDR_DQ7, DDR_DQS0 and DDR_DM0 go to the lower byte balls with LDQS and LDM. DDR_DQ8 to DDR_DQ15, DDR_DQS1 and DDR_DM1 go to the upper byte with UDQS and UDM. Rev. P Table 4 (p.20 and p.21) defines the two bytes.

**Supplies.** VDD and VDDQ both connect to +1V35, because Rev. P Table 23 notes 1 and 2 (p.48) ask the two to track and to sit at the same level. VSS and VSSQ both connect to GND.

**Address.** A 256 Meg x 16 part uses A0 to A14 and BA0 to BA2 (Rev. P Table 2, p.2). There is no A15 on this part.

**VREF balls.** C409 and C410 put 0.1 µF at each of the two VREF balls. TI asks for 0.1 µF bypass capacitors near each device connection of the DDR3 reference (SLUSC35B Section 7.7.2.3.3.10, p.171). Rev. P and TN-41-13 give no value. Calculation 2 shows that the total still fits the REFOUT limit.

**ZQ.** R428 is the 240 Ω 1 percent resistor from ball L8 to VSSQ that calibrates the output drivers and the on die termination (Rev. P p.21 and p.159). It belongs to this device alone.

**NC balls.** J1, J9, L1, L9 and M7 stay unconnected, as Rev. P Table 4 asks (p.21).

**Data mask.** The FPGA drives both DM lines, so they need no pulldown. UG586 asks for one only when DM is not driven (p.177).

**RESET#.** The line has no termination. R427 is the 4.7 kΩ pulldown UG586 gives (p.177). It keeps RESET# low while power ramps and until U301 is configured, which Micron's initialization needs (Rev. P p.135). Calculation 5 shows the level.

**CKE and ODT.** Both go to VTT_DDR through 49.9 Ω, because UG586 lists them with the terminated control signals (p.175). They sit near 0.673 V until the FPGA drives them. Micron allows every input other than RESET# to be undefined during the power ramp (Rev. P p.135), and the MIG controller drives CKE low before it releases RESET#.

### Terminations

**Address, command and control.** UG586 asks for a pullup to VTT at the far end of each line when a component is used, with 40 Ω at 1,333 Mb/s and above and 50 Ω acceptable below that rate (p.175). The board runs at 650 Mb/s with 50 Ω traces, so all 24 resistors are 49.9 Ω, the nearest 1 percent value. power_tree.md already sized VTT_DDR for this. Micron's fly by example in TN-41-13 Figure 7 (p.20) shows 30 Ω, but that is a DDR3-1333 simulation with four memories on the line, and page 15 says the values are not a recommendation.

**Clock pair.** UG586 recommends the circuit of Figure 64 for CK (p.176). Each line ends in a resistor, and the two resistors meet at a node that couples to VCCO through 0.1 µF. The sheet draws that circuit with C418 to +1V35. R425 and R426 are 49.9 Ω, half of the 100 Ω pair. I confirmed that value on December 21, 2026 (open question 1).

**Data, strobes and masks.** These have no external resistors. The memory's ODT terminates writes and the FPGA's IN_TERM terminates reads (UG586 p.175 to p.177).

### VTT island

UG586 asks for 1 µF per four terminations and 100 µF per 25, spread evenly among the resistors (p.175 and p.646 item 12). The 24 resistors take six 1 µF capacitors, C411 to C416, and one 100 µF, C417. The sheet draws the capacitors in the order they should sit on the board, one after each group of four resistors.

### U402 regulator

Each connection was checked against SLUS812E while drawing.

| Pin | Connection | Check in SLUS812E |
|---|---|---|
| 10 VIN | +3V3 with C401 | 2.375 to 3.5 V recommended (Section 5.3). +3V3 is at most 3.456 V |
| 2 VLDOIN | +1V35 with C402 and C403 | 1.1 to 3.5 V (Section 7.4), two 10 µF recommended there. See open question 2 |
| 1 REFIN | Divider of R429 and R430, 499 Ω each, with C407, 22 nF | 0.5 to 1.8 V (Section 5.3). The divider gives 0.673 V nominal |
| 7 EN | PG_1V35 | EN must never exceed VIN (Section 6.3.5). Its pullup on the Power sheet goes to +3V3, the VIN rail |
| 3 VO | VTT_DDR with C404 to C406 at the pin | More than 20 µF for stability (Section 7.2.2.3) |
| 5 VOSNS | VTT_SNS, tapped from the island through R432, with the empty position C419 to GND | Section 7.5.1 asks for a separate sense track to the load side. Section 7.2.2.3 and Figure 7-10 show the filter |
| 6 REFOUT | VREF_DDR with C408 | 0.1 µF at the pin and under 0.47 µF in total (Table 4-1) |
| 9 PGOOD | VTT_PG with R431 to +3V3 | Open drain, 3.5 V maximum recommended (Section 5.3), pullup of 1 to 100 kΩ (Section 6.3.6) |
| 4, 8, 11 | GND | GND and PGND connect to the thermal pad (Section 7.5.1) |

**Sense net.** R432 makes VOSNS a net of its own, VTT_SNS, so the layout cannot merge the sense track with the power path. SLUS812E Section 7.2.2.3 asks for an RC filter between the output and VOSNS when the output capacitors have more than 2 mΩ of ESR. The board starts with 0 Ω and no capacitor. If the loop shows peaking at bring up, R432 and C419 take the filter without a board change.

**PGOOD pullup.** SLUS812E Table 7-1 uses 100 kΩ. Calculation 9 shows that leakage could then hold VTT_PG below the input threshold of the FPGA, so R431 is 10 kΩ.

### Memory decoupling

UG586 v4.2 gives no decoupling values for the memory. A search of the whole document for decoupling and bypass finds only the VTT capacitors. Rev. P gives none either. Two other sources give numbers.

| Source | Small capacitors at the memory | Bulk at the memory |
|---|---|---|
| TN-41-13 p.8 and p.9 | Four on each side of the package, eight in all. 1.0 or 0.1 µF for the core and a smaller value for the I/O | None given |
| SLUSC35B Tables 7-64 and 7-65 (p.169 and p.170) | At least 12 per DDR3 device, 0.85 µF in all, 0402 or smaller, within 150 mil | At least two per DDR3 device, 20 µF in all |

The sheet meets both. Each quarter of the ball grid gets one 1 µF for the core and two 0.1 µF for the I/O, which makes 12 small capacitors and 4.8 µF. C429 and C430 add 20 µF of bulk. TN-41-13 places capacitors at the center of the upper and lower quarters on each side. TI's table is written for its own processor, but its memory rows cover the same kind of device, one x16 DDR3 part, so its higher count is the safer one.

TN-41-13 offers 0.1 µF or 1.0 µF for the core. The core keeps 1 µF so the small capacitors alone carry a refresh well inside Micron's noise limit (Calculation 4).

## Calculations

**1. Capacitance on +1V35.** power_tree.md section 2 lists 22 µF at the converter, 47 µF shared by banks 34 and 35, two 4.7 µF and four 0.47 µF for each of those banks, and two 10 µF at VLDOIN. That is 22 + 47 + 2 × 11.28 + 20, or 111.6 µF, and the FPGA sheet carries the same bank capacitors. This sheet adds 2 × 10 µF, 4 × 1 µF, 8 × 0.1 µF and the 0.1 µF of C418, which is 24.9 µF. The total is 136.5 µF nominal and 164 µF with every part 20 percent high, inside the 10 to 200 µF range.

**2. Capacitance on VREF_DDR.** C408, C409 and C410 give 0.3 µF. The three 22 nF at the FPGA VREF pins add 0.066 µF. The nominal total is 0.366 µF, and 0.403 µF if every part is 10 percent high. Both are under the 0.47 µF limit of SLUS812E Table 4-1. The 47 nF first planned at the FPGA pins would have reached 0.485 µF in that corner.

**3. VREF accuracy.** Micron allows plus or minus 1 percent of VDD (Rev. P Table 24, p.49), which is 13.45 mV at the 1.345 V nominal. The errors at 25 °C are 12 mV of REFOUT tolerance, 0.67 mV of divider mismatch and 0.25 mV from the REFIN current, 12.92 mV in all. At the lowest +1V35 of 1.304 V (power_tree.md section 2) the limit falls to 13.04 mV and the errors add to 12.90 mV, so 0.14 mV remains. The earlier 1.00 kΩ pair would have been 0.11 mV over there, so R429 and R430 became 499 Ω on December 21, 2026. The pair draws 1.35 mA from +1V35. Its source resistance is 250 Ω, which puts the filter corner with C407 at 29 kHz.

R429 and R430 also drift by up to 25 ppm per °C (passives.csv, YAGEO RT0402BRD07499RL). If they drifted in opposite directions over the 60 °C from 25 to 85 °C, REFIN would move by 0.673 V × 25 ppm × 60, about 1.0 mV. The sum would then be 13.9 mV, 0.5 mV over the limit at the nominal rail and 0.8 mV over it at 1.304 V. The margins above cover opposite drifts of only about 13 ppm per °C in each resistor at the nominal rail and 3.5 ppm per °C at the lowest. Both resistors are the same part and sit side by side, so they should drift almost together and the real figure should be far smaller. No tracking limit was looked up, so this is an expectation and not a guarantee. REFOUT alone takes 12 mV of the window, so no choice of divider changes this picture much.

**4. Refresh droop.** A refresh draws up to 156 mA (Rev. P Table 22, IDD5B, p.46) for 260 ns (tRFC for 4 Gb, p.85). That is 41 nC. On the 4.8 µF of small capacitors it moves the supply by 8.5 mV, and with the 20 µF of bulk by 1.6 mV, even if nothing else on the rail helped. Micron allows 50 mV of AC noise (Table 23 note 2, p.48).

**5. RESET# level before configuration.** The FPGA pin leaks at most 15 µA (DS181 Table 3) and the memory input at most 2 µA (Rev. P Table 23). Through 4.7 kΩ that is 0.08 V, below 0.2 × VDDQ, which is 0.257 V at 1.283 V. The result needs PUDC_B high, so the FPGA's own pullups stay off before configuration. The Ethernet sheet already relies on PUDC_B being tied high. When the FPGA drives RESET# high, R427 takes 0.29 mA.

**6. VTT current.** With +1V35 at its highest 1.396 V, 24 × 0.698 V / 49.9 Ω is 0.336 A at most, inside the 0.5 A budget. Each resistor then dissipates 9.8 mW, well under the 62.5 mW rating of an 0402 part.

**7. VTT start up.** VTT_DDR carries 30 + 6 + 100 µF, so charging it to 0.673 V takes 92 µC. U402 charges it at half of its 3 to 4.5 A source limit (Section 6.3.4 and Table 5.5), 1.5 to 2.25 A, which takes 41 to 61 µs. U103 is rated for 3 A and carries little else at that moment, because the FPGA is not configured and the memory is in reset.

**8. VO capacitance.** Three 10 µF parts at minus 10 percent tolerance and minus 15 percent over temperature leave 23 µF, still above the 20 µF minimum. The bias of 0.673 V on 10 V parts costs almost nothing.

**9. PGOOD high level.** With PGOOD off, its own leakage of up to 1 µA (SLUS812E Table 5.5) and up to 15 µA at the FPGA pin (DS181 Table 3) flow through R431. With +3V3 at its lowest 3.182 V, 100 kΩ plus 1 percent would leave 1.57 V, below the 2.0 V that DS181 Table 8 (p.9) asks for a LVCMOS33 high. 10 kΩ leaves 3.02 V. When PGOOD is low, R431 sinks 0.35 mA, far below the 4 mA at which SLUS812E gives 0.4 V.

**10. VOSNS filter start values.** SLUS812E Section 7.2.2.3 asks for a filter time constant equal to or slightly below the output capacitance times its ESR. At the 2 mΩ threshold and 136 µF that is 272 ns. 22 Ω with 10 nF gives 220 ns. These are only starting values, since the real ESR has to be measured first.

## Interface

The sheet uses all 51 ports that `interface.py` lists for `sheet_04_ddr3l`, with the same names and directions. No change is proposed.

| Port | Note for the other sheet |
|---|---|
| PG_1V35 | Power sheet, U103 PG with its 100 kΩ pullup to +3V3 |
| VTT_PG | 3.3 V level, so it needs a bank 14 pin |
| DDR_RESET_N | Any pin of bank 34 or 35. The pulldown is on this sheet |
| VREF_DDR | Global rail. The FPGA sheet adds its three 22 nF VREF pin capacitors and nothing else |
| DDR_CK_P, DDR_CK_N | The termination is on this sheet, so the FPGA sheet adds none |

## Layout notes for later

- **Order along each line.** Every address, command, control and clock line runs from U301 to U401 and then to its termination, with no branches (UG586 p.172). The resistors sit past the memory, as close to it as possible (p.177).
- **VTT island.** Use a copper island on the surface at the resistors, with one 1 µF between every four resistors (UG586 p.175 and p.646). Place C417 near the middle. U402 VO feeds the island through a wide path, and U402 should sit next to the island.
- **Sense track.** R432 sits on the island among the resistors. VTT_SNS runs from it to VOSNS on its own track, and C419 sits at U402.
- **CK termination.** R425, R426 and C418 sit together at the end of the pair, with a +1V35 via at C418.
- **Impedance.** 50 Ω single ended and 100 Ω differential. UG586 accepts these below 1,333 Mb/s (p.175). They must match the termination values.
- **Byte lanes.** All lines of one byte run on the same layer from U301 to U401 except in the breakout (UG586 p.642 item 2), over a solid reference plane, and as short as possible (p.172).
- **Matching.** DQ and DM to their DQS within 5 ps. Address, command and control to CK within 25 ps, with 8 ps as the goal. CK arrives 150 to 1,600 ps after DQS at the memory. The bytes in one bank stay within 1 ns of each other (UG586 p.178 and p.180). Package delays count. Tables 68 and 69 relax these limits at lower speeds, to 148 ps and 150 ps for an 800 Mb/s FPGA with an 1,866 memory, but they have no row for the 667 Mb/s limit of a -1 part with DDR3L. docs/layout_plan.md section 5 sets the limits the board is accepted with, and it takes CK as little as 50 ps after DQS, because UG586 p.221 accepts any value above 0.
- **Swapping.** Data lines may swap inside a byte group and address lines may swap between address groups, on the FPGA side only (UG586 p.171 and p.172). The FPGA pinout has to be chosen with the routing. DDR_DQ4 moved to ball J5 of U301 and DDR_DQ5 to ball H1 on December 21, 2026, inside byte group T3 of bank 35, because a test routing showed that the longest line of byte 0 gets 21 ps shorter. The MIG placement check is repeated for this swap, and design_log.md holds the result.
- **Memory capacitors.** Each quarter of the ball grid gets one 1 µF and two 0.1 µF, as close as possible, with the vias on the memory side of each capacitor (TN-41-13 p.8 and p.9). C429 and C430 go one at each end of U401. All of them sit on the top side beside the package. The small capacitors and the DDR3L routing have priority over them (SLUSC35B Table 7-64 note 1).
- **VREF.** Route VREF_DDR with extra spacing (UG586 p.173). C409 and C410 sit at their balls and C408 at U402.
- **U402.** C402, C403 and C404 to C406 go next to their pins, and the thermal pad needs many ground vias (SLUS812E Section 7.5.1).
- **MIG settings.** The ODT setting should match the trace impedance (UG586 p.642 item 4). For 45 to 60 Ω traces TN-41-13 suggests a 40 Ω driver and a 60 Ω termination (p.15). Simulate before fixing them.

## Open questions

1. **Value of R425 and R426, decided.** I confirmed 49.9 Ω on December 21, 2026. The generator holds 49.9 Ω in the constant `RTT_CK`. UG586 v4.2 contradicts itself. Its p.175 text sends CK to Figure 63, one resistor across the pair, while the note on p.176 recommends the circuit of Figure 64. Figure 64, read as an image, labels each leg 30 Ω under a caption of 80 Ω differential. Neither Rev. P nor TN-41-13 gives a CK termination value.

   | Source | Trace impedance | Termination across the pair | Each leg | Reflection on a 100 Ω pair |
   |---|---|---|---|---|
   | UG586 Figure 64 labels (p.176) | Not stated | 60 Ω | 30 Ω | 25 percent |
   | UG586 Figures 63 and 64 captions, rule for 1,333 Mb/s and above (p.175 and p.176) | 80 Ω differential | 80 Ω | 40.2 Ω | 11 percent |
   | UG586 rule below 1,333 Mb/s (p.175) | 100 Ω differential | 100 Ω | 49.9 Ω | None |
   | UG933 Tables 5-7 and 5-10, DDR3/3L column (p.63 and p.64) | 80 Ω differential | 80 Ω | 40.2 Ω | 11 percent |
   | UG933 Tables 5-7 and 5-10, DDR2 column | 100 Ω differential | 100 Ω | 49.9 Ω | None |
   | SLUSC35B Figure 7-47, Table 7-68 row 19 and note 12, Table 7-62 row 11 (p.163, p.179, p.167) | Zo of 50 to 75 Ω, pair at 2 × Zo | 2 × Zo | Zo plus or minus 1 Ω, so 49.9 Ω for 50 Ω traces | None |
   | SPRABI1D Section 6.2.1 | Not checked | 78 Ω | 39 Ω | 12 percent |

   The reflection column is (R minus 100) over (R plus 100) for the termination R. Three points support 49.9 Ω.
   - UG586 accepts a 100 Ω pair with a 100 Ω termination at this board's 650 Mb/s.
   - SLUSC35B draws the same circuit as Figure 64 for one x16 DDR3 device, with 0.1 µF to the memory supply, and sets each leg equal to the single ended trace impedance.
   - UG933 always sets the termination equal to the trace impedance. Its DDR3/3L column asks for 80 Ω with 80 Ω traces, and only its DDR2 column shows 100 Ω. It supports the matching rule and does not by itself approve 100 Ω for DDR3L.

   If the stackup later moves CK to 80 Ω differential, the legs become 40.2 Ω (C25111).

2. **VLDOIN capacitance.** SLUS812E gives two rules. Section 7.4 and Table 7-1 use two 10 µF, which power_tree.md follows and the sheet draws. Section 7.2.2.2 says to use about half of the output capacitance in general, and with C417 on the island the output has 136 µF, so half is 68 µF. The +1V35 rail holds about 136 µF in all, but only 20 µF of it is at the pin. The recommendation is to keep two 10 µF and place U402 close to the bulk capacitors. A 47 µF part at the pin would bring the rail to 183 µF nominal and 220 µF at worst, past the 200 µF limit.

## Closed questions

- **VREF_DDR capacitance.** The FPGA VREF pins now get 22 nF each, so the total stays under the REFOUT limit with tolerance (Calculation 2).
- **Count in the Micron decoupling note.** The text of TN-41-13 asks for eight capacitors and its Figure 3 draws nine. The 12 small capacitors now fitted exceed both.
