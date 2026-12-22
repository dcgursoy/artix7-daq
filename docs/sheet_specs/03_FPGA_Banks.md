# 03 FPGA_Banks

Sheet file `03_FPGA_Banks.SchDoc`, generator `tools/schgen/sheet_03_fpga.py`, pin plan `docs/pinout/fpga_pin_plan.csv`, drafted 2026-12-21 in Phase 4.

## Purpose

This sheet holds U301 parts 2 to 7, which are I/O banks 14, 15, 34 and 35, the core supplies and the ground balls. Part 1, the configuration bank 0, is on sheet 02. The sheet also holds the FPGA decoupling, the PUDC_B resistor, four status LEDs, two buttons and the expansion header J301.

The generator reads every I/O net from the pin plan, so the plan and the schematic cannot differ. It stops if a row disagrees with the AMD package file, if a ball or a net repeats, if a port of this sheet has no ball, or if a direction disagrees with `interface.py`.

## Sources

| Short name | Document | Used for |
|---|---|---|
| Package file | `docs/ref/xc7a35tftg256pkg.txt`, dated 10/4/2013 | Every ball number, pin name, bank and byte group |
| UG586 | AMD 7 Series MIS v4.2, November 13, 2024 | DDR3 pin rules (p.48, p.171, p.172), VREF (p.173), I/O standards (p.180), system clock (p.188) |
| UG471 | AMD 7 Series SelectIO v1.10, May 8, 2018, from docs.amd.com | VREF pins (p.18), IN_TERM (p.33), DRIVE (p.48), DIFF_TERM (p.49), INTERNAL_VREF (p.50), bank rules (p.97), Table 1-55 (p.98 to p.100), IDELAYE2 (p.115) |
| UG472 | AMD 7 Series Clocking v1.14, July 30, 2018, from docs.amd.com | Clock capable inputs (p.30, p.31), BUFIO (p.21, p.49) |
| UG475 | AMD 7 Series Packaging v1.20, March 13, 2024 | Pin definitions (Table 1-12, p.21 to p.26), bank columns (Figure 1-6, p.35) |
| UG470 | AMD 7 Series Configuration v1.17, December 5, 2023, from docs.amd.com | Configuration pins in banks 14 and 15 (Tables 2-2 and 2-4, p.18 to p.28, Table 2-6, p.30) |
| UG483 | AMD 7 Series PCB Design v1.14, May 21, 2019 | Decoupling (Table 2-2, p.15, Table 2-5, p.19 and p.20), VREF capacitors (p.36) |
| DS181 | AMD Artix 7 data sheet v1.27.1, July 3, 2024 | Levels and limits (Tables 1, 2, 3, 8, 11 and 16) |
| Rev. P | Micron 4Gb DDR3L SDRAM Rev. P 5/17 | RESET# levels (p.20) |
| SLVSAG7F | TI TPS62130 | Short circuit behaviour of U104 (Section 8.4.4, p.12), power save threshold (Section 8.4.1, p.11) |
| KENTO | KT-0603R and KT-0603G specifications, revision A.0, 2018-12-06 | LED forward voltage and intensity (p.3 to p.5) |
| XKB | TS-1187A-X-X-X drawing, revision A0 | Switch contacts and rating |
| BOOMELE | 2.54-2xnP box header drawing, no revision or date | 1 A contact rating |
| Samsung | product.samsungsem.com chart data for CL21A476MQYNNN and CL31A476MPHNNN, read 2026-12-21 | DC bias loss of the 47 µF parts |

Page numbers are PDF pages.

## Pin plan summary

| Bank | VCCO | I/O balls | Used | Spare | Spare balls |
|---|---|---|---|---|---|
| 14 | 3.3 V | 50 | 47 | 3 | M15 (EMCCLK), R10, T12 (DOUT_CSO_B) |
| 15 | 2.5 V | 50 | 35 | 15 | D8, D9 (VREF), D10, D11, E11, E12, E13, F13, F14, G11, G12 (VREF), G14, G15 (RS0), H11, H14 (RS1) |
| 34 | 1.35 V | 20 | 12 | 8 | L5, P5, R1, R2, R3, T2, T3, T4 |
| 35 | 1.35 V | 50 | 42 | 8 | A3, A7, B7, D4, D6, E5, H5, K5 |

The used counts include the three VREF balls and PUDC_B. The CSV also lists the 22 bank 0 balls that sheet 02 wires, which makes 158 rows. Supply and ground balls of the other banks are not in the CSV because the symbol ties them by name.

| Byte group | Contents |
|---|---|
| Bank 34 T0 | DDR_DQ8 to DDR_DQ15, DDR_DM1, DDR_DQS1 on L3 (N3, N2), VREF on N4. The group is full |
| Bank 34 T1 | Spare |
| Bank 35 T0 | 7 address lines, VREF on D5, 4 spare |
| Bank 35 T1 | 9 address lines, SYSCLK on L11 (E3, D3), 1 spare |
| Bank 35 T2 | 8 address and control lines, DDR_CK on L17 (G2, G1), 2 spare |
| Bank 35 T3 | DDR_DQ0 to DDR_DQ7, DDR_DM0, DDR_DQS0 on L21 (J3, H3), VREF on J4. The group is full |
| Bank 35 single pins | DDR_RESET_N on IO_0 (E6), IO_25 spare |
| Bank 15 T0 and T1 | ADC channel A pairs, ADC_CLKOUT on L12 (D13, C13), ADC_DB0, ADC_DB2 and ADC_DB4 |
| Bank 15 T2 and T3 | ADC_DB6 to ADC_DB12, ADC_SDOUT and the ADC serial lines |
| Bank 14 T0 | QSPI, PUDC_B, PHY reset and interrupt, three LEDs |
| Bank 14 T1 | RGMII transmit, MDC, MDIO, buttons, expansion pair 7 |
| Bank 14 T2 | RGMII receive with RXC on L13 P (N11), expansion pairs 5 and 6 |
| Bank 14 T3 | Expansion pairs 0 to 4, UART on L23 (R5, T5) |
| Bank 14 single pins | LED0 on IO_0 (K12), VTT_PG on IO_25 (P6) |

A script separate from the generator checked the CSV against the package file and the rules below. It found no error.

## Parts

| Designator | Symbol | Value | Function | MPN and LCSC | Source |
|---|---|---|---|---|---|
| U301 parts 2 to 7 | XC7A35T_FTG256 | XC7A35T-1FTG256C | FPGA banks, supplies, ground | AMD XC7A35T-1FTG256C, C1521698 | parts.csv |
| J301 | CONN_02x12_BOX | 2x12 2.54 mm | Expansion header | BOOMELE 2.54-2\*12P, C9137 | parts.csv |
| SW301 | SW_TACT_TS1187A | TS-1187A | Logic reset | XKB TS-1187A-B-A-B, C318884 | parts.csv |
| SW302 | SW_TACT_TS1187A | TS-1187A | User button | XKB TS-1187A-B-A-B, C318884 | parts.csv |
| D301, D302 | LED | Green | LED0 and LED1 | KENTO KT-0603G, C12624 | parts.csv |
| D303, D304 | LED | Red | LED2 and LED3 | KENTO KT-0603R, C2286 | parts.csv |
| C301 | CAP | 100 µF 20 % 6.3 V X5R 1206 | VCCINT | passive | UG483 Table 2-2 |
| C302, C303 | CAP | 4.7 µF 10 % 16 V X5R 0603 | VCCINT | passive | UG483 Table 2-2 |
| C304 to C306 | CAP | 470 nF 10 % 50 V X5R 0402 | VCCINT | passive | UG483 Table 2-2 |
| C307, C308 | CAP | 47 µF 0805 and 470 nF 0402 | VCCBRAM | passive | UG483 Table 2-2 |
| C309 to C314 | CAP | 47 µF, two 4.7 µF, three 470 nF | VCCAUX | passive | UG483 Table 2-2 |
| C315 | CAP | 47 µF 20 % 10 V X5R 1206 | VCCO bank 14 | passive, C96123 | UG483 Table 2-2, Calculation 6 |
| C316 to C321 | CAP | two 4.7 µF, four 470 nF | VCCO bank 14 | passive | UG483 Table 2-2 |
| C322 | CAP | 47 µF 20 % 10 V X5R 1206 | VCCO bank 15 | passive, C96123 | UG483 Table 2-2, Calculation 6 |
| C323 to C328 | CAP | two 4.7 µF, four 470 nF | VCCO bank 15 | passive | UG483 Table 2-2 |
| C329 | CAP | 47 µF 20 % 6.3 V X5R 0805 | VCCO banks 34 and 35, shared | passive | UG483 Table 2-2 note 3 |
| C330 to C335 | CAP | two 4.7 µF, four 470 nF | VCCO bank 34 | passive | UG483 Table 2-2 |
| C336 to C341 | CAP | two 4.7 µF, four 470 nF | VCCO bank 35 | passive | UG483 Table 2-2 |
| C342, C343, C344 | CAP | 22 nF 10 % 50 V X7R 0402 | VREF at N4, D5 and J4 | passive | UG483 p.36, Calculation 1 |
| C345 | CAP | 4.7 µF 10 % 16 V X5R 0603 | J301 +3V3 | passive | Expansion header section |
| C346, C347 | CAP | 100 nF 10 % 16 V X7R 0402 | J301 pins 1 and 19 | passive | Expansion header section |
| R301 | RES | 1 kΩ 1 % 0402 | PUDC_B to +3V3 | passive | UG470 Table 2-4, p.22 |
| R302, R303 | RES | 10 kΩ 1 % 0402 | Button pullups | passive | Calculation 4 |
| R304, R305 | RES | 330 Ω 1 % 0402 | Button to FPGA series | passive | Calculation 4 |
| R306 to R321 | RES | 330 Ω 1 % 0402 | J301 series protection | passive | Calculation 3 |
| R322 to R325 | RES | 330 Ω 1 % 0402 | LED series | passive | Calculation 2 |

The sheet has 80 designators, and U301 appears as six of its seven parts. No new non passive part was added. JLCPCB stock on 2026-12-21 was 227 for C1521698, 14,928 for C9137, 668,348 for C318884, 9,429,123 for C2286 and 357,341 for C12624.

All passives match a row of the passive catalog. C315 and C322 take the Samsung CL31A476MPHNNNE (C96123, Basic, 495,400 in stock on 2026-12-21), and C342 to C344 the Fenghua 0402B223K500NT (C1532, Basic).

## Connections and values

### DDR3L in banks 34 and 35

The pin rules come from UG586 p.171 and p.172, and from the list the MIG tool verifies on p.48.

| Rule | How the plan meets it |
|---|---|
| DQ and DM sit in the byte group of their DQS, and one byte lane holds one strobe set | Byte 0 fills bank 35 T3. Byte 1 fills bank 34 T0 |
| DQS sits on the DQS pair of its byte group | DDR_DQS0 is on L21 of bank 35. DDR_DQS1 is on L3 of bank 34 |
| All address and control in one bank | All 24 lines and CK are in bank 35 |
| Address and control stay out of data byte groups | They use T0, T1 and T2, which hold no data |
| CK on a P and N pair in a control byte group | DDR_CK is on L17 in T2 |
| RESET_N on any available pin | DDR_RESET_N is on IO_0 of bank 35 |
| A VREF pin carries no signal when VREF is external | N4, D5 and J4 carry only VREF_DDR |
| System clock on an SRCC or MRCC pair in the memory column, best in the address bank | SYSCLK is on L11, an SRCC pair in T1 of bank 35 |
| At most three consecutive banks in one column | Banks 34 and 35 are neighbours in the right column (UG475 Figure 1-6) |

With external VREF each data group keeps exactly the 11 pins a byte with mask and strobe needs, because one of its 12 pins is a VREF pin.

**Where the bytes sit.** Bank 34 has one usable data group, T0. The other byte could sit in T0 or T3 of bank 35. T3 is next to bank 34 in the ball array, so both bytes leave the package side by side in rows H to P, and the address lines leave above them in rows A to H. The memory's data balls are in rows A to H and its address balls in rows J to T. With U401 turned by 180 degrees on the left of U301, data faces data and address faces address. U401's upper byte is then the lower of the two, in line with bank 34. So byte 1 is in bank 34 T0 and byte 0 in bank 35 T3, as decided on December 21, 2026. On average a data ball is within about 0.5 mm of the height of its partner on U401, against 3 to 4 mm with the bytes the other way round, and the bytes do not cross. UG586 p.172 allows byte groups to be swapped freely.

**Balls inside each group.** Each net got the ball that keeps the vertical order of the matching balls on U401, assuming that placement. UG586 allows free swaps inside a byte and between the address groups, so layout may change them. A swap edits only the CSV. One swap was made before layout, on December 21, 2026. DDR_DQ4 moved to J5 and DDR_DQ5 to H1 inside T3, because a test routing showed that the longest line of byte 0 gets 21 ps shorter.

**SYSCLK.** All four clock pairs of bank 35 are in T1 and T2. L12 and L13 touch the VREF ball D5, and L14 sits among the control lines. L11 avoids both and has the ground ball D2 beside it. An SRCC pair reaches the PLL of its own clock region and the global buffers just as an MRCC pair does (UG472 p.31). The termination and the bias parts are on sheet 06, so this sheet adds nothing.

**RESET_N.** IO_0 also meets the stricter rule for the single pins, because T0 next to it is an address group with spare pins. Using it keeps a byte group pin free.

**I/O standards.** DQ, DM, address and control use SSTL135. DQS and CK use DIFF_SSTL135. DQ and DQS take the IN_TERM value chosen in the MIG tool (UG586 p.29 and p.180), and 50 Ω matches the board traces. SYSCLK uses DIFF_SSTL135 with IN_TERM NONE and the MIG parameter DIFF_TERM_SYSCLK set to FALSE, as sheet 06 worked out. UG586 names only the 1.5 V standards, so the 1.35 V names are the matching members of UG471 Table 1-55. Digilent's MIG file for the Arty board, an XC7A35T with DDR3L, uses the same standards.

UG586 p.180 uses LVCMOS15 for RESET_N. LVCMOS15 needs 1.5 V, and at 1.35 V an HR bank offers only the SSTL135 outputs. The line has no termination, so an SSTL135 output still swings close to both rails (Calculation 5).

**VREF.** VREF_DDR feeds N4, D5 and J4, each with 22 nF. DS181 Table 16 note 1 and UG586 p.173 ask for a VREF that tracks half of VDD at the top data rate.

### ADC in bank 15

**LVDS pairs.** All 15 pairs use true L pairs with P on P (UG475 p.21). The standard is LVDS_25 with DIFF_TERM TRUE, which needs VCCO of 2.5 V (UG471 p.49 and Table 1-55). The ADC output levels sit inside the input range of DS181 Table 11, as sheet 05 shows. ADC_CLKOUT is on L12, an MRCC pair. A BUFIO reaches one bank only (UG472 p.21), so clock and data share the bank and either BUFIO or BUFR capture works.

**Order.** The ADC's outputs run around its package in the order DA0 to DA12, CLKOUT, DB0 to DB12. The plan gives them the balls in the same order around the top right corner of U301, so no pair has to cross another pair. Six pairs still need their own two legs crossed, as the layout notes explain.

**Configuration pins in this bank.** H14 and G15 are RS1 and RS0. They stay high impedance in SPI mode (UG470 Table 2-4, p.28), so leaving them empty is only a precaution, taken because the bank has pins to spare. J15 and J16 are the BPI flash controls FOE_B and FWE_B, and D15, which carries ADC_DB6_N, is ADV_B. All three are high impedance in SPI mode too (p.27 and p.28), and so are the BPI address pins that carry other ADC nets. D9 and G12 are the VREF pins. They stay spare, which leaves an external VREF possible by rework.

**Serial lines.** ADC_RESET, ADC_SCLK, ADC_SDATA and ADC_SEN are LVCMOS25 outputs. Sheet 05 shows the margins.

**ADC_SDOUT.** I checked sheet 05's proposal against UG471 and it holds on paper.

- HSTL_I_18 is available in HR banks, its input accepts any VCCO and its VREF is 0.9 V (Table 1-55, p.99).
- 0.90 is one of the four valid INTERNAL_VREF settings, and the bank's VREF pins stay normal I/O (p.50).
- The bank takes one VREF value (p.50). No other input in bank 15 uses a VREF.
- The rules on p.97 reject inputs whose own VCCO requirement differs from the bank. Their example is HSTL_I_DCI_18, which needs 1.8 V. The plain HSTL_I_18 input has no such requirement.
- The standard cannot drive out of a 2.5 V bank, and ADC_SDOUT is an input only.

The ADC leaves SDOUT in high impedance while its READOUT bit is 0 (SBAS533E p.61), so the ball gets a PULLDOWN in the XDC. That pull draws at most 0.33 mA (DS181 Table 3), which costs about 7 mV in R545 when the ADC drives the line high.

### Bank 14

**Configuration pins.** QSPI_DQ0 to QSPI_DQ3 and QSPI_CS_N sit on D00_MOSI, D01_DIN, D02, D03 and FCS_B, their fixed places for master SPI x4 (UG470 Table 2-4 and Figure 2-14). Their pullups are on sheet 02. EMCCLK and DOUT_CSO_B stay open, as UG470 allows. The FPGA ignores RDWR_B and CSI_B in SPI mode (UG470 p.23 and p.24), so they serve as RGMII inputs.

**PUDC_B.** R301 ties it to +3V3 through 1 kΩ, the largest value UG470 Table 2-4 allows. All I/O then float until configuration ends. The resistors on the other sheets set the safe levels, such as the pulldowns on PHY_RST_N and DDR_RESET_N.

**RGMII.** The six transmit lines fill one corner of byte group T1. The six receive lines are in T2. RGMII_RXC enters on N11, the P side of the MRCC pair L13, because a single ended clock must use the P side (UG472 p.31, UG475 p.25). From there BUFIO, BUFR and BUFG all reach the receive pins, which are in the same bank. RGMII_RX_CTL uses the N side of that pair, which UG472 allows as a normal I/O. Every I/O has an IDELAYE2 (UG471 p.115), which the receive data needs.

The receive pins must have no PULLUP or PULLDOWN in the XDC, because the PHY reads its straps on those lines. PHY_RST_N needs a drive of at least 4 mA against its 1 kΩ pulldown. None of these nets uses RS0 or RS1, which are in bank 15.

**Other signals.** VTT_PG has a 3.3 V level, so it is on P6 in bank 14. The buttons and the LEDs take the inner balls that the fast interfaces leave. The UART was on N13 and P13 until December 21, 2026. It moved to R5 (FTDI_TXD, an FPGA input) and T5 (FTDI_RXD, an FPGA output), and the expansion signals shifted by one pair to make room. The line crossings at J301 and U201 fall from 22 to 12 that way. The HDR_IO numbers on the J301 pins did not change.

### Core supplies and decoupling

VCCINT and VCCBRAM share +1V0, as DS181 Table 2 note 3 asks when both run at the same voltage. The capacitor counts are the FTG256 row for the XC7A35T in UG483 Table 2-2 (p.15), which power_tree.md section 2 already adopted. One 47 µF serves banks 34 and 35 together under note 3 of that table. Bank 0's own 47 µF is on sheet 02.

Table 2-5 of UG483 lets a capacitor be smaller than the size it names and asks for at least 6.3 V. C315 and C322 are 10 V parts in 1206, because the 6.3 V 0805 part loses about half its capacitance at 3.3 V. The 47 µF and 100 µF parts on +1V0, +1V35 and +1V8 stay at 6.3 V (Calculation 6).

### Status LEDs

Four LEDs run active high from bank 14, two green and two red. They stay dark until configuration ends because the pins float. All use 330 Ω, which the board already needs elsewhere (Calculation 2). A suggested use is LED0 heartbeat, LED1 DDR3L calibration done, LED2 capture running and LED3 error.

### Buttons

Each switch pulls its node to GND against 10 kΩ. A 330 Ω resistor separates the node from the FPGA ball. It limits the current to about 10 mA if a design drives the pin by mistake while the button is pressed, and it adds some impedance against static discharge from a finger.

There is no debounce capacitor. A capacitor would turn the release into a slow edge of about a millisecond, and DS181 gives no hysteresis for LVCMOS33 inputs, so the input could still toggle. The XKB drawing gives no bounce time either. The FPGA logic should synchronize the input and wait for it to stay stable for about 10 to 20 ms, a value that can be tuned on the board.

### Expansion header J301

| Pin | Net | Pin | Net |
|---|---|---|---|
| 1 | +3V3 | 2 | HDR_IO0 |
| 3 | HDR_IO1 | 4 | GND |
| 5 | HDR_IO2 | 6 | HDR_IO3 |
| 7 | GND | 8 | HDR_IO4 |
| 9 | HDR_IO5 | 10 | GND |
| 11 | HDR_IO6 | 12 | HDR_IO7 |
| 13 | GND | 14 | HDR_IO8 |
| 15 | HDR_IO9 | 16 | GND |
| 17 | HDR_IO10 | 18 | HDR_IO11 |
| 19 | +3V3 | 20 | HDR_IO12 |
| 21 | HDR_IO13 | 22 | GND |
| 23 | HDR_IO14 | 24 | HDR_IO15 |

**Signal count.** The header carries 16 I/O, six grounds and two +3V3 pins. Bank 14 has three more balls, so 18 I/O would fit, but only by giving up two of the grounds.

**Order.** A ribbon cable puts pins 1 to 24 side by side. In this order every I/O pair has a ground or a decoupled +3V3 wire next to it, which limits crosstalk between pairs. The pairs are true L pairs on U301. HDR_IO14 comes from N13, a clock capable P pin (L11P SRCC), and pin 22 beside it is ground, so it can take an external clock. HDR_IO12 comes from P10, which is clock capable too (L14P SRCC).

**Protection.** Each I/O has 330 Ω in series (Calculation 3). It survives a short to GND or +3V3 and a 3.3 V accessory that drives the board while it is off. It also survives a 5 V signal while the board runs, but only as long as the ball is an input or high impedance. Two cases are not covered. A ball that drives low into 5.5 V sinks 16.8 mA, and the resistor then dissipates 93 mW, more than its 62.5 mW rating. A 5 V signal while the board is off exceeds the clamp limit. The cost is speed, and outputs into a cable are good to about 10 MHz. A faster accessory needs lower values in the same 0402 positions.

**Supply.** The +3V3 pins connect straight to the rail, with 4.7 µF and one 100 nF at each pin. No datasheet sets these values. C346 and C347 return the signal current of the +3V3 wires to ground. Sixteen outputs into 50 pF each move 2.6 nC, which is 13 mV on 200 nF. C345 is local bulk beside the 170 µF already on the rail. If the output is shorted below 0.5 V, U104 reduces its current limit to 1.6 A typical (SLVSAG7F Section 8.4.4). The board then resets, and the two 1 A contacts share that current. A partial overload can instead trip the eFuse U100, which latches off until the USB cable is unplugged and plugged in again. There is no fuse, because U104 limits its own current and recovers when the short is gone (decided December 21, 2026). Accessories may draw at most 0.5 A in total from pins 1 and 19 (Calculation 7). That load needs about 4.5 V at U100, so the board then wants a short, good cable and a 5 V 3 A source. The sheet states both.

## Calculations

**1. Capacitance on VREF_DDR.** The DDR3L sheet has 3 × 100 nF. Three 22 nF here bring the total to 0.366 µF, or 0.403 µF with every part 10 percent high. SLUS812E Table 4-1 asks for less than 0.47 µF. The 47 nF first planned would have reached 0.485 µF in that corner. UG483 p.36 allows 0.022 to 0.47 µF at each pin.

**2. LED current.** The KENTO curves (p.5) give about 1.93 V for the red part near 4 mA and 2.47 V for the green part near 2.5 mA.

| LED | Typical current at 3.307 V | Expected intensity |
|---|---|---|
| Red | (3.307 − 1.93) / 330 = 4.2 mA | 145 to 300 mcd at 20 mA (p.3) times about 0.22 (p.5), 32 to 66 mcd |
| Green | (3.307 − 2.47) / 330 = 2.5 mA | 210 to 430 mcd at 5 mA (p.3) times about 0.6 (p.5), 125 to 260 mcd |

The highest green bin drops about 2.9 V at 1 mA, which leaves (3.182 − 2.9) / 330 = 0.9 mA at the lowest supply. That is still visible. LVCMOS33 at DRIVE 8 loses at most 0.4 V at 8 mA (DS181 Table 8), so the real currents are slightly lower. The four LEDs draw under 17 mA in all.

**3. Header series resistors.** DS181 Table 2 limits the current through a pin's clamp diode to 10 mA, and note 8 limits a bank to 200 mA. DS181 gives no diode voltage, so the first case assumes none and the second takes the 0.55 V that Table 1 allows above VCCO.

| Case | Current with 330 Ω − 1 % | Limit |
|---|---|---|
| 5.5 V applied to an input, board on, VCCO 3.182 V | (5.5 − 3.182) / 327 = 7.1 mA | 10 mA |
| 3.465 V applied, board off | (3.465 − 0.55) / 327 = 8.9 mA | 10 mA |
| The same on all 16 pins | 143 mA | 200 mA per bank |
| Output shorted to the other rail | 3.456 / 327 = 10.6 mA, 37 mW | 16 mA largest drive setting (UG471 Table 1-8), 62.5 mW |
| Output driving low into 5.5 V, not covered | 5.5 / 327 = 16.8 mA, 93 mW | The same two limits, both exceeded |

At 4.5 V the resistor in the last case would sit just at its rating, so a design should keep a header pin as an input until the accessory's level is known to be 3.3 V. With 220 Ω the second case would be 13 mA, over the limit, which is why the header does not reuse the 220 Ω of the JTAG lines. An input sees 330 Ω into 8 pF of die capacitance (DS181 Table 3), a time constant of 2.6 ns. An output into 50 pF of cable, an assumed value, has 16.5 ns and rises in about 36 ns.

**4. Button levels.** Pressed, the ball sees 0 V through 330 Ω. The 15 µA leakage of DS181 Table 3 adds 5 mV, against a VIL of 0.8 V. Released, the leakage through 10.33 kΩ costs 0.16 V, so the ball sits at 3.03 V or more against a VIH of 2.0 V (DS181 Table 8). The switch carries 0.33 mA of its 50 mA rating.

**5. DDR_RESET_N level.** DS181 Table 8 gives SSTL135 at least VCCO/2 + 0.15 V at 13 mA, so the output resistance is at most (0.675 − 0.15) / 13 mA = 40 Ω. The 4.7 kΩ pulldown draws 0.29 mA, which costs 12 mV. The high level is then about 1.34 V, above the 0.8 × VDD of 1.08 V that Micron asks for (Rev. P p.20). The low level is near 0 V.

**6. Capacitance under DC bias.** Samsung's typical curves at 25 °C give these losses. Bold marks the parts fitted.

| Rail | 100 µF 6.3 V 1206, C15008 | 47 µF 6.3 V 0805, C16780 | 47 µF 10 V 1206, C96123 |
|---|---|---|---|
| +1V0 | **10 %, 90 µF left** | **9 %, 43 µF left** | 3 % |
| +1V35 | | **17 %, 39 µF left** | 8 % |
| +1V8 | | **28 %, 34 µF left** | 17 %, 39 µF left |
| +2V5 | | 41 %, 28 µF left | **30 %, 33 µF left** |
| +3V3 | | 54 %, 22 µF left | **43 %, 27 µF left** |

The loss is small on +1V0 and moderate on +1V35. On +1V8 it is 28 percent, and the 1206 part would win back only 5 µF, so C309 keeps the 0805 part. UG483 Table 2-5 specifies nominal values, and its own suggested 6.3 V part loses capacitance in the same way, although AMD gives no figure.

**7. Header supply.** The limit for accessories is 0.5 A in total from J301 pins 1 and 19. power_tree.md includes it in its budget of 1.85 A on +3V3, against U104's 3 A. J301 adds 4.9 µF to the roughly 170 µF on +3V3, still under the 200 µF limit.

The USB input sets the tighter limit. power_tree.md section 8 allows for 4.0 V at U100 after the cable drop and for an eFuse trip from 2.66 A, which together give 10.6 W. The table takes 88 percent average converter efficiency, which is an assumption until it is measured, 0.1 A through U106 and 45 mΩ in U100.

| Load | Power out of the four bucks | Voltage needed at the bucks | Voltage needed at U100 |
|---|---|---|---|
| Without accessories | 8.11 W | 8.11 / 0.88 / 2.56 A = 3.60 V | 3.7 V |
| With 0.5 A on J301 | 9.76 W | 9.76 / 0.88 / 2.56 A = 4.33 V | 4.45 V |

Without accessories the board runs even at 4.0 V. With 0.5 A it does not, since that would take 98 percent efficiency. The 0.5 A limit therefore holds only with about 4.5 V or more at U100, which a short, good cable and a 5 V 3 A source provide. At 5 V the margin with accessories is about 13 percent.

**8. Upper LVCMOS33 input level.** DS181 Table 8 lists 3.450 V as the highest LVCMOS33 input level, and +3V3 could reach 3.456 V in power save (power_tree.md section 2). This is accepted. In PWM the rail stops at 3.422 V, and U104 enters power save only when its load falls below half the inductor ripple current (SLVSAG7F Section 8.4.1). That is about 0.1 A, or 0.15 A at 5.5 V in with the inductor 20 percent low. The ADC regulators alone draw about 0.2 A typical (SBAS533E Table 7.7), and the FT2232H, the PHY and Y602 come on top. Only a design that powers down the ADC could come near the threshold. The excess would then be 6 mV over a recommended level, while DS181 Table 2 allows inputs up to VCCO plus 0.20 V.

## Interface

The sheet uses all 110 ports that `interface.py` lists for `sheet_03_fpga`, with the same names and directions. No change is proposed.

Notes for the other sheets.

- Sheet 02 keeps the pullups on QSPI_CS_N, QSPI_DQ2, QSPI_DQ3 and FTDI_RXD, and the 47 µF of bank 0.
- Sheet 04 keeps the pullup on VTT_PG and the pulldown on DDR_RESET_N. VREF_DDR gets only C342 to C344 here.
- Sheet 06 keeps every part on SYSCLK. The pair is E3 and D3.
- Sheet 07 keeps the pulls on PHY_MDIO, PHY_INT_N and PHY_RST_N.

### Phase 5 tasks

- Done. MIG took the DDR3L balls as a fixed pinout, with DDR3L, x16, data mask on, a 100 MHz differential system clock and external VREF. The Validate button (UG586 p.30) was not pressed, and placing MIG's example design took its place (design_log.md, Phase 5 DDR3L pinout in MIG). The placement is repeated for the swap of DDR_DQ4 and DDR_DQ5, and design_log.md holds the result.
- Done. INTERNAL_VREF is 0.90 for bank 15 only, in docs/pinout/artix7_daq_io.xdc.
- Left to the FPGA design. UG586 p.49 wants sys_rst outside the memory banks. BTN_RST_N in bank 14 or an internal connection meets that.
- Done on December 21, 2026. Vivado's noise report passes for all 88 outputs of the all pins test design. The smallest remaining margin was 42.8 percent in bank 14 and 42.5 percent in bank 35 (DDR_DQ5 at H1). The report was repeated on December 22 with 16 mA on the six transmit lines. Bank 14 now has 28.3 percent left (RGMII_TXD1 at R15) and all 88 outputs still pass. Vivado counts 50 Ω to half the supply as the load and leaves out the 49.9 Ω resistors, so the real margin is larger.

## Layout notes for later

- Put U401 to the left of U301 with its address rows at the top, so it is turned by 180 degrees against the package drawing. Change balls only inside a byte, or among T0, T1 and T2 of bank 35.
- Include the package delays from Vivado in the length matching (UG586 p.177).
- Place the 470 nF parts closest to the balls, then the 4.7 µF, then the bulk parts (UG483 p.36). C342 to C344 go right at N4, D5 and J4.
- Give VREF_DDR extra spacing (UG586 p.173).
- Keep R306 to R321 close to J301, so the traces behind them are protected. C346 and C347 go at pins 1 and 19.
- Print the J301 pin 1 mark, "3.3 V only" and "0.5 A max" on the silkscreen.
- Cross the two legs of six ADC pairs once, at the breakout. Along the top edge of U301 the balls of ADC_DA0, ADC_DA2, ADC_DA4, ADC_DA6, ADC_DA8 and ADC_DA12 run P then N from left to right, while the ADC's pins meet them M then P. The other nine pairs do not need it. The alternative is to connect those six pairs P to N and invert the data in logic. It is noted here and not used.
- Place U701 near the lower right corner of U301. Clockwise from the right side, the balls run MDC, MDIO, TXD3 to TXC, then RXD3 to RXC, which matches the counterclockwise pin order of U701.

## Decided on December 21, 2026

- Byte 1 goes in bank 34 T0 and byte 0 in bank 35 T3, so the data lines do not cross on the way to U401.
- Bank 34 uses its one VREF ball N4, with INTERNAL_VREF 0.675 as the fallback. The three VREF balls get 22 nF each.
- C315 and C322 are 47 µF 10 V 1206 parts, and so is bank 0's C220 on sheet 02. The large capacitors on +1V0, +1V35 and +1V8 stay as they were.
- J301 has no fuse. Accessories may draw 0.5 A in total, with at least about 4.5 V at U100.

## Phase 5 checks, answered on December 21, 2026

1. **MIG support for the partly bonded bank 34.** UG475 p.35 says bank 34 is partially bonded out in FTG256. UG586 does not say whether the MIG tool offers its T0 group in this package. MIG 4.2 accepted data byte 1 there, and its example design places with all 51 memory and clock pins on their planned balls (design_log.md, Phase 5 DDR3L pinout in MIG). That run had DDR_DQ4 on H1 and DDR_DQ5 on J5, so it is repeated with the two swapped. The Validate button of the wizard was not pressed and the design was not routed.

2. **One VREF ball in bank 34.** UG471 p.18 says the two VREF pins of a bank must be used as VREF inputs. FTG256 bonds out only N4 in bank 34, and L19N_T3_VREF_34 has no ball. Vivado accepts N4 as the only one. That is weak evidence, because it also stayed silent when bank 15 had no reference at all. The better support is UG471 p.50, "Each bank has a single VREF plane", which suggests that one ball is enough. No AMD text covers a bank with one bonded VREF ball. The fallback is INTERNAL_VREF 0.675, which UG586 p.173 allows up to 800 Mb/s, and DS181 Table 16 note 2 agrees. The board stays the same either way.

3. **I/O standard names for DDR3L.** UG586 v4.2 never mentions DDR3L or 1.35 V standards. The names here come from UG471 Table 1-55. MIG took them from our project file, and its placed example design uses them on every memory pin, with SSTL135 on DDR_RESET_N, where p.180 says LVCMOS15.

4. **ADC_SDOUT.** HSTL_I_18 with INTERNAL_VREF 0.90 passes every rule I found in UG471. Vivado's design rule check and the placement of a test design accept it (design_log.md, Phase 5 pin check in Vivado). Vivado does not notice a missing INTERNAL_VREF, so every design must keep that constraint.

## Open questions

1. **J301 pin 1.** BOOMELE numbers no pins, so pin 1 and the ribbon order rest on the assumption recorded in Phase 3. It should be checked against a real header and cable before layout is frozen.
