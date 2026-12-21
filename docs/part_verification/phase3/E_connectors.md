# Phase 3 land patterns, group E_connectors

Connectors, the PHY crystal, the push buttons and the status LED part numbers for the Artix7_DAQ board. The land pattern data is in `E_connectors.json` and the pin tables are in the six `*_pins.csv` files named below.

All datasheets were downloaded on 2026-12-20 from LCSC (and AMD for DS593). Land pattern pages were rendered to PNG and read from the image. Stock comes from JLCPCB's own parts search API, queried on 2026-12-20 local time (2026-12-21 00:01 UTC). The jlcsearch mirror was checked as well and lags by a few hundred parts at most.

Conventions are mm, top view, origin at the body centre, +x right and +y up. Through hole pads use layer `multi`. The one exception is the bottom layer ground pads of the edge launch SMA, which use layer `bottom`.

## Selections

| Ref | Function | MPN | Manufacturer | LCSC | JLCPCB type | Stock 2026-12-20 |
|---|---|---|---|---|---|---|
| J701 | RJ45 with gigabit magnetics and 2 LEDs | HR911130A | HanRun | C54408 | Extended | 29,127 |
| Y701 | 25 MHz crystal for the RTL8211F | X322525MOB4SI (YSX321SL series) | YXC | C9006 | **Basic** | 287,458 |
| J501, J502 | SMA edge launch, 50 ohm, for a 1.6 mm board | SMA-KE-347-H13.5-1.6 | XUNPU | C5723200 | Extended | 848 |
| J202 | 2.0 mm 2 x 7 shrouded JTAG header | 87831-1420 | Molex | C240854 | Extended | 4,347 |
| J301 | 2.54 mm 2 x 12 shrouded box header | 2.54-2*12P Straight IDC Header, No Ejector | BOOMELE | C9137 | Extended | 14,928 |
| SW301, SW302 | SMD tactile switch 5.1 x 5.1 x 1.5 | TS-1187A-B-A-B | XKB | C318884 | **Basic** | 674,427 |
| Red status LED | 0603 red, on LED0603_WE | KT-0603R | Hubei KENTO | C2286 | **Basic** | 9,463,323 |
| Green status LED | 0603 green, on LED0603_WE | KT-0603G | Hubei KENTO | C12624 | Extended (no Basic 0603 green exists) | 360,150 |

No connector in these categories is Basic or Preferred at JLCPCB, so each connector is the Extended part with good stock and the most complete drawing.

## Footprints

| Footprint | Part | Refs | Status | Min pad gap | Pin table |
|---|---|---|---|---|---|
| HANRUN_HR911130A_RJ45_1000BT_MAGJACK_2LED_TH | HR911130A | J701 | DERIVED pads on the HanRun hole pattern | 0.84 | HR911130A_pins.csv |
| YXC_YSX321SL_SMD3225_4PAD | X322525MOB4SI | Y701 | MANUFACTURER | 0.50 | XTAL_YSX321SL_pins.csv |
| XUNPU_SMA-KE-347-H13.5-1.6_EDGE_1.6MM | SMA-KE-347-H13.5-1.6 | J501, J502 | MANUFACTURER top pads, DERIVED bottom pads | 1.625 | SMA_EDGE_pins.csv |
| MOLEX_87831-1420_2x7_P2.00_SHROUDED_VERT_TH | 87831-1420 | J202 | DERIVED pads on the Molex hole pattern | 0.55 | CONN_JTAG14_XILINX_pins.csv |
| BOOMELE_BOX_HEADER_2x12_P2.54_VERT_TH | C9137 | J301 | DERIVED pads on the BOOMELE hole pattern | 0.94 | CONN_02x12_BOX_pins.csv |
| XKB_TS-1187A_SMD_5.1x5.1_4PAD | TS-1187A-B-A-B | SW301, SW302 | MANUFACTURER | 3.0 | SW_TACT_TS1187A_pins.csv |

The through hole connectors give hole positions and hole sizes but no pad diameters. Every derived pad keeps an annular ring of at least 0.254 mm. The smallest ring is 0.275 mm on the Molex header.

---

## 1. J701 HanRun HR911130A

**Source.** HanRun drawing "HR911130A, 100/1000Base-T Magnetics, Single Port RJ45 Connector with Integrated Magnetics and LED", Rev A, two pages with no date (the PDF was made in 2008). Page 1 has the electrical specification and the internal schematic. Page 2 has the mechanical views, the LED table and the "Mounting Pattern (Component Side View)".

**Internal schematic (p.1).** The jack has four 1CT:1CT transformers followed by common mode chokes.
* **Centre taps.** All four chip side centre taps are joined inside and come out on **P1**. On the cable side each centre tap goes through 75 ohm to one node. That node reaches **P10** through 1000 pF 2 kV, which is a Bob Smith termination.
* **Pairs.** P2/P3 are MDI 0+/- and go to J1/J2 (pair A). P4/P7 are MDI 1+/- and go to J3/J6 (B). P5/P6 are MDI 2+/- and go to J4/J5 (C). P8/P9 are MDI 3+/- and go to J7/J8 (D). Pair 1 uses pins 4 and 7, which are not adjacent.
* **LEDs.** The green LED runs from 11 (anode) to 12 (cathode) and is the left LED seen from the front. The yellow LED runs from 14 (anode) to 13 (cathode) and is the right LED. Both are rated 1.8 V min and 2.8 V max forward voltage at 20 mA (p.2 table).
* **Shield.** The shield legs go in the two 1.63 mm holes. HanRun gives them no pin name.

**Land pattern (p.2).** Hole sizes are 0.89 mm for the 10 signal pins, 1.02 mm for the 4 LED pins, 1.63 mm for the 2 shield legs and 3.25 mm for the 2 pegs. HanRun dimensions everything from the line through the two pegs. The front face is 10.92 mm in front of that line and the body is 21.30 mm deep, so the body centre is 0.27 mm in front of it and every y value was shifted by 0.27. The RJ45 opening faces +y with the front face at y = +10.65. The p.2 front view confirms this orientation, because P1 and the green LED both appear on the left when you look into the port.

**Flags**
* RTL8211F Rev 1.7 says nothing about the magnetics centre taps, and HanRun gives no application circuit for P1. The Radxa ROCK 3A v1.31 schematic ties its jack centre taps to GND through 100 nF with an RTL8211F, but its symbol numbers the pins differently from HanRun. The treatment of P1 and P10 stays open for the schematic phase.
* The RTL8211F LED pins are also the CFG_EXT and CFG_LDO straps, so the strap level sets the LED drive polarity (Rev 1.7 section 7.9). The LED wiring is therefore a schematic decision.
* Board level spacing from P10 to the chip side pad 8 is 1.04 mm. That is fine for ESD, but it is not a hipot creepage distance. HanRun rates 1500 Vrms only inside the jack.
* HR911130C (C50933) has a different hole pattern and is not a drop in alternative.

**Unverified**
* Pad diameters are derived, as listed below.

  | Holes | Pad | Ring |
  |---|---|---|
  | 0.89 mm signal | 1.50 mm, pad 1 square | 0.305 mm |
  | 1.02 mm LED | 1.70 mm | 0.34 mm |
  | 1.63 mm shield | 2.40 mm | 0.385 mm |

* Plating is my choice because HanRun does not state it. The 3.25 mm peg holes are taken as non-plated because the side view draws plastic posts. The 1.63 mm shield holes are taken as plated.
* **LED pin x positions.** HanRun dimensions 13.25 mm between the outer LED pins and 2.54 mm between pins 12 and 11. I assumed pins 14 and 13 are also 2.54 mm apart and that the group is centred, which puts the inner pins 8.17 mm apart. The drawing is not to scale there. It draws about 7.5 mm in the mounting pattern and about 8.9 mm in the bottom view, so check a sample or the HanRun 3D model before release.
* **Pin 5 offset.** The printed 0.64 mm offset of pin 5 from the centre line is read as 0.635 mm. That value makes the ten signal pins symmetric at plus and minus 5.715 mm, the same x as the pegs.
* **Front face distance.** The mounting pattern gives 10.92 mm from the peg line to the front face and the side view gives 10.90 mm. I used 10.92.
* **Tolerance.** The title block default tolerance is plus or minus 0.25 mm. The body size is taken at nominal plus 0.25 mm.
* The names SH1, SH2, NP1 and NP2 are proposals.

## 2. Y701 YXC X322525MOB4SI (YSX321SL series)

**Source.** YXC "Crystal Unit YSX321SL" datasheet, one page with no revision printed (PDF modified 2025-05-08). The land pattern is the p.1 "Top View Suggested Layout" and the outline and pin numbering are the p.1 top, side and bottom views and the "Top View Crystal Connection".

**Check against RTL8211F Rev 1.7 Table 56 (printed p.55, PDF p.62).**
* **Mode.** The crystal is AT cut, fundamental and parallel resonant at 12 pF.
* **Frequency budget.** The worst case is 33 ppm, made up of 10 ppm at 25 C, 20 ppm over -40 to 85 C and 3 ppm per year of aging. That leaves 17 ppm of the 50 ppm budget for load capacitor and layout effects, which Note 3 of the table includes.
* **ESR.** The maximum is 50 ohm, exactly equal to the RTL8211F limit, so there is no margin.
* **Drive level.** The maximum is 200 uW against the 0.5 mW limit.

**Land pattern.** The four pads are 1.4 x 1.2 mm at x = plus or minus 1.10 and y = plus or minus 0.85. Pad 1 is bottom left. The crystal is between pads 1 and 3, and pads 2 and 4 are GND.

**Unverified**
* The 12 pF load, 10 ppm and 20 ppm come from the JLCPCB listing of the order code. The YXC sheet only says "10pF, 20pF, or specify".
* YXC gives no revision date and no stencil or mask guidance.

## 3. J501, J502 XUNPU SMA-KE-347-H13.5-1.6

**Source.** XUNPU manufacture drawing SMA-KE-347-H13.5-1.6, REV A, one sheet with no date. It is rated 50 ohm and 0 to 3 GHz. The land pattern is the "RECOMMENDED P.C.B LAYOUT" and the outline is in the top, side and front views.

**Board thickness.** The part is made for a 1.6 mm board. The part number ends in 1.6, the layout drawing shows a 1.60 mm board, and the gap between the top and bottom legs is 1.75 plus or minus 0.1 mm. The finished 6 layer board must fall between 1.65 and 1.85 mm, so check the ordered thickness and its tolerance.

**Land pattern.** Three top pads, each 1.20 x 4.20 mm, with the outer pad centres 5.65 mm apart. The pads start at the board edge. The origin is the body centre, which is 2.75 mm off the board, so the board edge lies at y = +2.75 and the pads are centred at y = +4.85. The body reaches 9.50 mm past the edge and the flange stands 3.76 mm above the top surface.

**Flags**
* JLCPCB places this part from the top, so the two bottom ground legs need hand soldering. Confirm that with JLCPCB.
* Stock is only 848 and the board needs 2.
* The 1.20 mm centre pad is much wider than a 50 ohm trace. That does not matter much below 62.5 MHz, but check the ground clearance under it in layout.
* The BAT WIRELESS BWSMA-KE-P001 has far more stock, but its datasheet gives no PCB layout and no board thickness, so it was not chosen.

**Unverified**
* XUNPU draws only the top side. The two bottom ground pads mirror the top ground pads, following the front view.
* The pad names are proposals. Pin 1 is the centre conductor and the four ground legs are all named 2.

## 4. J202 Molex 87831-1420

**Sources**
* Molex drawing SD-87831-0001 "Milligrid 2mm pitch, through hole vertical shrouded header", REV A14, released 2018-07-26. The land pattern is the sheet 9 "RECOMMENDED PCB LAYOUT" and the 14 circuit dimensions are in the sheet 10 table, where A = 12.00, C = 16.65 and there is no peg.
* AMD DS593 v1.5.1 "Platform Cable USB II". Figure 14 (p.15) gives the pinout and Table 5 (p.15) lists this exact Molex part as the through hole mating connector.

**Land pattern.** There are 14 holes of 0.90 mm in 7 columns at 2.00 mm pitch, with the rows 2.00 mm apart. Pins sit at x = -6 to +6 and y = plus or minus 1. CKT #1 is bottom left, so the odd circuits are on the -y row, which is the side with the 2.40 mm polarization slot. This matches DS593 Figure 14, which also puts the odd pins on the keyed side. The pads are 1.45 mm with a square pad 1.

**Pinout from DS593 Figure 14.**

| Pin | Signal |
|---|---|
| 1 | no signal |
| 2 | VREF |
| 3, 5, 7, 9, 11 | GND |
| 4 | TMS |
| 6 | TCK |
| 8 | TDO |
| 10 | TDI |
| 12 | NC |
| 13 | PGND |
| 14 | HALT/INIT/WP |

**Unverified**
* The pad diameter is derived.
* Molex does not label the PCB layout as a top view. It matches the top view numbering, so I treated it as one.
* DS593 shows pin 1 with no signal and does not list it among the ground pins, so it is entered as no connect.

## 5. J301 BOOMELE 2 x 12 box header

**Source.** BOOMELE drawing for 2.54 mm box headers with 2 x n pins (n from 3 to 40), with no revision or date (the PDF was made in 2013). The land pattern is the "P.C.B Layout" with 1.0 mm holes on a 2.54 mm grid. The body is 38.08 x 9.0 x 8.8 mm nominal for 12 pins per row, with a 4.5 mm key window.

**Flags**
* I chose a shrouded, keyed header so a cable or daughterboard cannot be plugged in reversed onto the power pins. The unshrouded HanElectricity 2541WV-2x12P (C5383110) is the alternative.
* The pads are 1.60 mm with a square pad 1, which leaves a 0.94 mm gap.

**Unverified**
* **Pin numbering.** BOOMELE numbers no pins. I put pin 1 at the end marked by the triangle, in the row next to the keyed wall, with odd pins in that row. Check this against the mating socket before freezing the expansion pinout.
* **Pad diameter.** The pad diameter is derived.
* **Pin field position.** The pin field is assumed to be centred in the body.

## 6. SW301, SW302 XKB TS-1187A-B-A-B

**Source.** XKB drawing TS-1187A-X-X-X, REV A0 (the PDF was made in 2020). The land pattern is the "P.C.B LAYOUT TOP VIEW", which gives 7.0 and 5.0 mm across and 4.5 and 3.0 mm down. The outline, the circuit diagram and the code table are on the same page.

**Land pattern.** Pads are 1.0 x 0.75 mm at x = plus or minus 3.0 and y = plus or minus 1.875. A is top left, B top right, C bottom left and D bottom right. A and B are one contact and C and D are the other.

**Order code.** The code decodes as a 160 gf operating force, 1.5 mm height and a brass keystake. The contacts are rated 50 mA at 12 V.

**Unverified.** No mask or stencil guidance is given.

## 7. Status LEDs on LED0603_WE

* **Red.** KENTO KT-0603R (C2286) is Basic. Its forward voltage is 1.8 V min and 2.4 V max at 20 mA, and it is rated 25 mA DC continuous and 40 mW (KENTO specification A.0, 2018-12-06, p.3).
* **Green.** JLCPCB has no Basic green LED in 0603. The Basic green part is KT-0805G (C2297), which needs an 0805 footprint. I propose KENTO KT-0603G (C12624), an Extended part with 360,150 in stock. Its forward voltage is 2.6 V min and 3.1 V max at 5 mA, and it is rated 30 mA DC continuous and 100 mW (same specification, p.3). Choosing between the two is still open.
* **Polarity.** KENTO numbers the cathode 2. It has the green corner mark on top and the "|" in the symbol (p.2). LED0603_WE numbers the cathode 1. Put the KENTO cathode on footprint pad 1 (K, see LED_pins.csv) and check the polarity in the JLCPCB placement preview.
* **Pad fit.** KENTO suggests 0.70 mm pads with a 0.70 mm gap. LED0603_WE has 0.8 x 0.8 mm pads with a 0.8 mm gap. The KENTO end terminals sit 0.39 to 0.80 mm from the centre, which lands on the WE pads (0.40 to 1.20 mm). The existing footprint therefore fits, although it is not the KENTO pattern.

## Note for the PHY group

The third party RTL8211FD reference schematic (`linuxcnc_8211fd`) numbers the crystal and CLKOUT pins one lower than RTL8211F_QFN40_pins.csv. It has XTAL_IN on 35, XTAL_OUT on 36 and CLKOUT on 34, against 36, 37 and 35 in the pin table. I did not resolve this, because the PHY pinout belongs to that group.

## Review corrections (December 20, 2026)

The independent review confirmed every hole size and position. The RJ45 now follows HanRun's Rev B drawing, which LCSC links today. Its holes are unchanged, but the front face sits 10.80 from the peg line, so the pads moved 0.07 mm and the body is 16.25 by 21.45 by 13.55. The HR911130C note and the P10 to shield spacing were corrected, the peg holes are unnamed, and the SMA note now says the board must be thinner than the 1.75 mm leg gap.
