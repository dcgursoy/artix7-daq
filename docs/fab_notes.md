# Artix-7 DAQ Rev A, fabrication notes ADQ-FAB-A

These notes belong to the Gerber and drill files in `Artix7_DAQ_RevA_Gerber_Drill.zip`. JLCPCB's limits come from its capabilities page and its impedance calculator, both read on December 21, 2026. Confirm every option on the order page, because the limits and prices change.

## 1. Board

| Item | Value |
|---|---|
| Outline | 100 x 100 mm with 3 mm corner radius, drawn in GM1. The middle of the 0.1 mm line is the board edge |
| Layers | 6 |
| Stack | JLC06161H-3313F, 1.6 mm class, 1.55 mm nominal |
| Copper | 1 oz outside (35 µm), 0.5 oz inside (15.2 µm) |
| Finish | ENIG |
| Solder mask | Both sides. The narrowest web between two openings is 0.10 mm |
| Legend | Both sides. Lines from 0.15 mm, letters 1.0 mm high |
| Smallest track and gap | 0.10 mm and 0.10 mm, only in the breakouts of U301, U401 and U501 |
| Smallest via | 0.20 mm hole in a 0.45 mm pad |
| Fiducials | 3 on each side, 1 mm copper in a 2 mm mask opening |

The stack matters. Do not replace 3313F with the default 3313. The signals on L3 use L2 as their reference, and the default stack would put them next to the split power layer L4 instead.

| File | Layer | Dielectric to the next layer |
|---|---|---|
| GTO, GTP, GTS | Top legend, paste and mask | |
| GTL | L1 signal, 35 µm | 0.0994 mm prepreg, Dk 4.1 |
| G1 | L2 ground, 15.2 µm | 0.15 mm core, Dk 4.36 |
| G2 | L3 signal, 15.2 µm | 0.92 mm |
| G3 | L4 power, 15.2 µm | 0.15 mm core, Dk 4.36 |
| G4 | L5 ground, 15.2 µm | 0.0994 mm prepreg, Dk 4.1 |
| GBL | L6 signal, 35 µm | |
| GBS, GBP, GBO | Bottom mask, paste and legend | |
| GM1 | Board outline | |

The Gerber files use inches with 2 digits before and 5 after the point. The zero point is the lower left corner of the board, seen from the top, in the Gerber, drill and placement files alike.

## 2. Controlled impedance

Order the board with impedance control. All values are ±10 percent.

| Impedance | L1 and L6, track and gap | Reference | L3, track and gap | Reference | Lines |
|---|---|---|---|---|---|
| 50 Ω | 0.16 mm | L2 and L5 | 0.20 mm | L2 | DDR3L data, address and control, RGMII, flash, SMA inputs |
| 100 Ω pair | 0.125 and 0.20 mm | L2 and L5 | 0.135 and 0.20 mm | L2 | ADC data, clocks, DDR3L clock and strobes, Ethernet |
| 90 Ω pair | 0.14 and 0.15 mm | L2 | not used | | USB |

Short pieces of these lines are narrower where they leave a BGA or the ADC, down to 0.10 mm. They are breakouts and not part of the impedance control.

## 3. Holes

| Hole | Count | Plated | Use |
|---|---|---|---|
| 0.20 mm | 589 | yes | Vias with a 0.45 mm pad |
| 0.30 mm | 974 | yes | Vias for power and ground |
| 0.60 mm slot | 4 | yes | Shell of the USB connector J101 |
| 0.89 mm | 10 | yes | J701 |
| 0.90 mm | 14 | yes | J202 |
| 1.00 mm | 24 | yes | J301 |
| 1.02 mm | 4 | yes | J701 |
| 1.63 mm | 2 | yes | Shield of J701 |
| 0.60 mm | 2 | no | Pegs of J101 |
| 3.20 mm | 4 | no | Mounting holes for M3 |
| 3.25 mm | 2 | no | Pegs of J701 |

That is 1629 holes, of which 1563 are vias. All vias go from L1 to L6. There are no blind or buried vias.

## 4. Vias

- Fill all vias with epoxy and cap them with copper. 73 of them sit inside solder pads, mostly the thermal pads of the regulators, the amplifiers, the ADC and the PHY, and an open hole there would draw the solder away.
- Cover all other vias with solder mask on both sides. The files contain no mask opening for a via.
- At 12 vias the corner of a neighbouring mask opening reaches up to 0.009 mm into the hole. The fill and the cap make that harmless.

## 5. Points the file check may ask about

- The pads of J501 and J502 reach the board edge on purpose. They are edge connectors.
- The outlines of J101, J501 and J502 on the legend continue past the board edge. Cut them off at the edge.
- The six holes without plating that belong to connectors and the mounting holes have copper flashes no larger than the hole. The drill removes them.
- Lands of vias and pins are left out on inner layers where nothing connects to them.
- C303 and C344 on the bottom have their pads 0.325 mm apart.
- The 13 test points and the two empty parts C419 and R607 need no parts. The test points have no paste opening.

## 6. Checks on these files

`tools/release/check_fab.py` reads the finished files and compares them with the board in Altium. The result on December 22, 2026 has no failure.

- The copper of all six layers equals the copper on the board.
- All 1629 holes have the right place, size and plating.
- Every one of the 1591 mask openings on the top and the 99 on the bottom belongs to a pad.
- No copper other than pads is open in the mask, so the rings round the fiducials are bare.
- Every soldered SMD pad has paste, except the bottom legs of J501 and J502, which are soldered by hand.
- The outline is closed and measures 100.000 x 100.000 mm.

The design rule check in Altium has 0 violations on the same board, and the netlist of the schematic equals the board.
