# Layout plan

Written December 21, 2026, after the Phase 6 schematic review. This is the plan for Phase 7, the board layout. It says what the board looks like, which numbers every route has to meet, in which order the work is done and how each step is checked. Eleven separate studies stand behind it, and their data sits in docs/layout. Each choice names its source, and choices without a published number say so.

## 1. The board in short

| Item | Choice | Why |
|---|---|---|
| Size | 100 x 100 mm, 3 mm corner radius, four M3 holes 4 mm from the edges | All 429 parts take 36 percent of the top side. A 90 x 90 mm board costs almost the same and squeezes the analog filters |
| Layers | 6, JLC06161H-3313F, 1.55 mm | Section 2 |
| Order | L1 signal, L2 GND, L3 signal, L4 power, L5 GND, L6 signal | Architecture document. The production oscilloscope ScopeFun v2 uses the same order with this FPGA package and a x16 DDR3 |
| Large parts | All on top | Simple to assemble and probe |
| Bottom side | 13 small capacitors under U301, nothing else | +1V0 leaves the BGA through one neck, and capacitors around the outside give about five times the impedance at 10 MHz (own calculation, UG483 page 32) |
| Assembly | JLCPCB Standard, both sides | JLCPCB lists the FPGA and the SMA jacks as Standard only |
| Vias | 0.2 mm hole and 0.45 mm pad for signals, 0.3 mm hole for power | Inside JLCPCB's normal limits. Via in pad is not needed for either BGA |

![Floorplan](layout/floorplan.png)

## 2. Stackup and trace widths

JLCPCB's default 6 layer stack, JLC06161H-3313, puts L3 0.55 mm from the ground on L2 and only 0.11 mm from the power layer L4. About 82 percent of the return current of L3 would then run on the split power layer. JLC06161H-3313F moves the thin cores, so 85 percent of it runs on L2. The plan uses 3313F for that reason. JLCPCB's price list shows between $33 and $67 more for a stack that is not the default one.

| Layer | Copper | Dielectric to the next layer |
|---|---|---|
| L1 signal | 35 µm | 0.0994 mm prepreg, Dk 4.1 |
| L2 GND | 15.2 µm | 0.15 mm core, Dk 4.36 |
| L3 signal | 15.2 µm | 0.92 mm |
| L4 power | 15.2 µm | 0.15 mm core, Dk 4.36 |
| L5 GND | 15.2 µm | 0.0994 mm prepreg, Dk 4.1 |
| L6 signal | 35 µm | |

| Impedance | L1 and L6, track and gap | L3, track and gap | Used for |
|---|---|---|---|
| 50 Ω | 0.16 mm | 0.20 mm | DDR3L, RGMII, flash, SMA inputs |
| 100 Ω pair | 0.125 and 0.20 mm | 0.135 and 0.20 mm | ADC data, clocks, DDR3L CK and DQS, Ethernet |
| 100 Ω pair at a BGA | 0.10 and 0.12 mm | 0.10 and 0.12 mm | Breakout only |
| 90 Ω pair | 0.14 and 0.15 mm | 0.155 and 0.15 mm | USB |

The widths come from JLCPCB's impedance calculator on December 21, 2026 and from a separate field solution, which agree within 0.3 Ω. Between the pads of U401 an L3 track narrows to 0.15 mm. A single line takes 6.01 ps per mm on L1 and L6 and 6.99 ps per mm on L3, and a coupled 100 Ω pair on L1 or L6 takes 5.76 ps per mm (JLCPCB's calculator). Lengths are therefore always compared as time.

If 3313F cannot be ordered, the default 3313 is the fallback. L1 and L6 keep their widths. L3 changes to 0.14 mm for 50 Ω, and L4 must then be one unbroken copper area under every L3 track.

## 3. Floorplan

The origin is the lower left corner. docs/layout/floorplan.csv holds the large and critical parts, and tools/pcb/floorplan/floorplan.py checks it, fills in the small parts and draws the picture. An independent review moved seven parts so that every supply rail fits on L4 in one piece.

| Part | Centre x, y in mm | Rotation | Reason |
|---|---|---|---|
| U301 FPGA | 54, 46 | 0 | Bank 15 faces up, banks 34 and 35 left, bank 14 down and right |
| U401 DDR3L | 29.5, 46.5 | 180 | 28 crossings against 157 or more in other rotations. 12 mm between the bodies leaves room for length matching |
| VTT resistors, U402 | Left of U401 | | End of the fly by line, as UG586 page 177 asks |
| U501 ADC | 60, 69 | 180 | The fewest crossings of all rotations, 7 to 9 depending on the offset. They vanish when the pairs wrap the corner |
| J501 and J502 | Top edge, 24 mm apart | | The input path runs straight down to the ADC |
| U701 PHY and J701 | 72, 32 and right edge | 180, 270 | RGMII pins meet the balls in order |
| J101 USB, U201 | Bottom left | | Short USB pair and 5 V input |
| U103 for 1.35 V | 9, 45.5 | 180 | Beside the memory it feeds |
| U101, U102, U104 for 1.0, 1.8 and 3.3 V | Below U301 | 180 | Close to their loads. The nearest switching node is 45.6 mm from the ADC inputs, and the coupling estimate asks for 30 mm |
| U106 for the analog 3.3 V | 38.6, 80.6 | 0 | Its 5 V feed runs up the empty left edge and not across the digital half |
| J202 JTAG | 37.75, 21.2 | 90 | Out of the way of the header lines |
| J301 header | Bottom edge | | Below the bank 14 balls it uses |

SMA jacks and the USB connector sit on opposite edges, so JLCPCB can put its handling rails left and right. J701 is the one connector on a third edge. Its face stays 0.3 mm inside the edge so that a rail can attach there. If JLCPCB objects, the jack is soldered by hand after the rails are off.

Four small changes to the schematic came out of this study and are already made. The amplifiers U502 and U503 are used mirrored and Y601 has its outputs exchanged, because those pairs crossed in every placement. DDR_DQ4 and DDR_DQ5 traded balls, which shortens the longest line of byte 0 by 21 ps. The UART moved to balls R5 and T5 and the header shifted by one pair, which cuts the crossings there from 22 to 12.

## 4. Planes and power

L2 and L5 are solid ground without splits. L4 is divided as in the picture below. The shapes are stored in docs/layout/l4_regions.json, none of them overlap, and ground fills the rest. L3 carries no track across a gap in L4 even though L2 is its main reference.

![Power layer L4](layout/l4_plan.png)

| Rail | Shape on L4 | Narrowest neck | Vias, 0.3 mm | Calculated drop |
|---|---|---|---|---|
| +1V0 | Under the centre of U301, leaving to the south | 3.1 mm | 8 | 13 mV at 1.5 A on L4 alone |
| +1V35 | Whole left side, under U401 and U402 | 7 mm | 8 | 1.8 mV |
| +3V3 | Lower right, then up past U107 to the analog regulators | 5 mm | 8 | 6.6 mV |
| +2V5 | Upper right of U301 | 1 mm | 2 | 0.2 mV |
| +1V8 | Strip through U301, fed on L6 at 1.5 mm | 1 mm | 2 | About 11 mV with the feed |
| +5V0 | Lower left to the bucks, and a 2 mm strip up the left edge to U106 | 3.2 mm to the bucks | 6 or more at each buck | 34 mV at the farthest buck |
| Analog rails | Islands near U501 | 1 mm | 2 | Small |

The +3V3 balls E7, L6 and P7 lie outside the +3V3 shape and get short links on L1 or L6. RGMII uses L1 and L3 and not L6, because the +1V8 feed crosses there. L4 is unbroken +3V3 under those lines.

- Each buck is one repeated block of 12 x 9 mm. The input loop stays under 6 mm² with C1n1 within 0.6 mm of PVIN (SLVSAG7F Section 11.1 asks for the shortest loop and gives no number).
- Both sense pins of each buck connect at its own output capacitor, as SLVSAG7F Section 11.1 draws it. That would leave 18 mV for +1V0 at the FPGA, less than the 20 mV of ripple UG483 expects. So +1V0 gets a second area on L6 in parallel, which was calculated to cut the drop to about 3.4 mV. The solved drop on the finished copper is 11.2 mV with the ground return and leaves about 20 mV (design log, Dec 22).
- R429, R430 and C407 take +1V35 at U401 and not at the converter, because the drop along the rail would use up the VREF margin.
- There is one ground plane for analog and digital (SBAS533E Section 9.4.1.1). The area above U501 is a dead end for all digital current. Only the analog 3.3 V supply of the second channel passes between the two channels, on a path fixed at placement.
- L2 is open under pins 1 to 4 and 10 to 11 of each amplifier and under their gain resistors (SLOS930C Section 9.4.1). L4 to L6 stay solid there. TI asks to open the power plane too, and keeping L4 closed is our own choice because it lies more than 1 mm below.
- Every signal that changes layers gets a ground via within 1.27 mm (UG586 page 642).

### Heat

Vivado estimates 0.7 W for the memory interface and 0.8 W for a design that fills 76 percent of the FPGA at 125 MHz, so 2 W with static loss is a fair upper value. With 2 W the model gives about 82 °C at the FPGA in a 25 °C room, against the 85 °C limit of the commercial grade (DS181 Table 2). With 1 W it is 63 °C. The model is good to about 10 °C. At 2 W in a 40 °C room it would be 95 °C, which is too hot. The plan therefore keeps a 20 x 20 mm area above U301 free for a stick on heatsink, and any FPGA design whose power report shows more than 1.5 W has to fit one. U301 also gets a full field of ground vias. The board needs feet, because covering its underside adds about 17 °C.

## 5. Rules for each group of signals

docs/layout/net_constraints.csv gives the class of each of the 394 nets, and diff_pairs.csv and length_groups.csv list the pairs and groups. Package delays from Vivado are in package_delays.csv and count in every match.

| Group | Layers | Match | Accept | Source |
|---|---|---|---|---|
| DDR3L byte 0, DQ and DM to DQS0 | L3 | 5 ps | 10 ps | UG586 page 178. The own budget leaves 77 ps |
| DDR3L byte 1, DQ and DM to DQS1 | L6 | 5 ps | 10 ps | Same |
| CK after DQS at U401, both bytes | L3 | 60 to 100 ps later | 50 to 1,600 ps later | UG586 pages 178 and 221. Any value above 0 works, 150 ps is AMD's wish |
| Address and control to CK | L3, L6 and L1 | 25 ps | 100 ps early to 50 ps late | UG586 page 178, relaxed in Table 69 |
| ADC data to ADC_CLKOUT | L1, six pairs on L6 | 30 ps | 100 ps, CLKOUT never the longest | SBAS533E Table 7-1 and DS181 Table 47 leave about 200 ps |
| RGMII transmit and receive, each to its clock | L1 and L3 | 10 ps | 50 ps, TXC not longer than the shortest data line | RTL8211F Rev 1.7 Table 60 |
| Halves of a DQS, CK or clock pair | One layer | 2 ps | 5 ps | Own choice |
| Halves of an ADC or Ethernet pair | One layer | 3 ps | 10 ps | Own choice |
| USB pair | L1 | 0.5 mm | 1.27 mm | TI SPRAAR7J |
| Flash data to CCLK | L1 and L6 | 8.3 mm | CCLK under 40 mm | UG933 page 68, own limit |

The accept limits of the DDR3L rows are our own choice. AMD's Tables 68 and 69 have no row for a 667 Mb/s part. Their nearest row allows about 150 ps, far more than these limits.

Other rules that matter.

- One DDR3L byte stays on one layer and uses two vias per line. Tracks may be 0.10 mm wide only in the ball fields and about 2 mm around them, and have their full width elsewhere. The spacing is three widths where there is room and may fall to 0.10 mm for up to 31.75 mm of a line (TI SLUSC35B Table 7-69 note 8).
- DDR3L and ADC data lines stay 0.76 mm away from the edges of their reference plane (UG586 page 644).
- The legs of ADC_DA0, DA2, DA4, DA6, DA8 and DA12 cross once at the breakout, with their two vias on opposite sides of the ball row.
- VREF_DDR keeps 0.5 mm from every other net.
- Nothing runs under Y601, Y602, Y201 or Y701. The ADC clock stays on L1 over solid ground with no via and 1 mm from everything else.
- The analog input nets hold their summing junction under 5 mm, and each amplifier capacitor sits within 2.5 mm of its pin (SLOS930C Section 8.1.1).
- ETH_MDI pair 2 changes to L6 at the jack, because its pads sit between the pads of pair 1. Sheet 07 asked for one layer, and the jack does not allow it.
- Under J701 L1 and L2 stay empty behind the pin rows.
- PHY supply copper is at least 1.02 mm for DVDD33 and 1.52 mm for REG_OUT, without vias. Pins 28 and 29 share a neck of 0.6 mm and pin 30 has one of 0.4 mm, because the pins are only 0.4 mm apart. L701 sits within 5 mm of pin 30, and C701, C702, C706 and C707 within 5 mm as well, on the same layer (RTL8211F Rev 1.1 Section 9.1.1, which warns that breaking these rules can damage the chip).
- VBUS and +5V0 up to the bucks carry 3 A in copper at least 3 mm wide.
- Smallest track and gap 0.10 mm, copper to edge 0.3 mm, mask web 0.10 mm, legend 1.0 mm high and 0.15 mm wide (JLCPCB capabilities page, December 21, 2026).
- Three fiducials of 1 mm copper with a 2 mm mask opening sit at least 3.35 mm from the edges, because JLCPCB requires them for Standard assembly. Parts other than the edge connectors stay 2.5 mm away from the edge.

## 6. Stages

Every stage ends with its check and a local commit. Work goes straight on to the next stage. The import was planned as a manual step, but a script does it with the same result.

| Stage | Work | Ends when |
|---|---|---|
| 7.1 Board file | Create the PcbDoc, set the 3313F stack and the outline, holes and keep outs | The stackup read back from Altium equals section 2 |
| 7.2 Rules | Net classes, pairs, widths, clearances and via styles from the CSV files | Every rule reads back unchanged, and a planted fault trips each kind of rule |
| 7.3 Netlist | Parts and nets come onto the board by script (tools/pcb/import), which replaces the Import Changes dialog. Check pin 1 of J301 and the leg gap of the SMA jack on real parts if they are at hand | 429 parts and 309 nets on the board, every pad in place, and an empty change list |
| 7.4 Placement | Place from floorplan_placed.csv, then adjust the small parts | No courtyard overlap, every decoupling distance met, 13 parts on the bottom, nothing above 1.5 mm inside the heatsink area, each supply pad over its own rail, and the DDR3L and ADC routing closes on the final positions |
| 7.5 Ground, power shapes and fanout | L2 and L5 pours, the L4 shapes, thermal vias, dog bones at both BGAs, decoupling vias | Every ball that has a net leaves its BGA, each rail on L4 is one piece, and the L3 split check runs from here on |
| 7.6 DDR3L | Byte lanes, CK, address, VTT, VREF, then length matching | The delay report meets section 5 |
| 7.7 ADC and clocks | 15 LVDS pairs, both clocks, analog paths | The delay report and the analog list of section 7 pass |
| 7.8 Ethernet, USB, flash | RGMII, MDI, USB, CCLK group | Same |
| 7.9 Power on the outer layers | Buck copper, +5V0, the second +1V0 area on L6, analog islands | Necks and via counts meet section 4 |
| 7.10 Slow signals | JTAG, UART, header, LEDs, resets | No open net |
| 7.11 Finish | Ground stitching at 5 mm, silkscreen, test pads, full DRC | DRC shows 0 violations and ran to the end |
| 7.12 Release | Final netlist comparison, Gerber, drill, parts list, placement file, drawings | Files checked against the board and accepted by JLCPCB's file check, then ready to order |

DDR3L goes first after the ground planes because it has the least freedom. The power shapes on L4 are fixed before any L3 track is drawn, because L3 must not cross their gaps.

### Who routes what

Scripts place the parts, build the BGA fanout, route slow signals and measure everything. That worked on the GaN board. The GaN router never routed a coupled pair, and a trial on this board routed 46 of 49 memory lines but spread one byte over three layers. A new router written for this study did close the whole DDR3L plan at 12 mm without a clearance error, but with 0.10 mm tracks everywhere, without length matching and without all the ground vias. The attempt with real widths is running. So the byte lanes and the pairs get one scripted attempt each. If an attempt does not meet section 5, those groups are left for Altium's interactive router, and the other stages carry on.

## 7. Checks

| Check | Tool | State |
|---|---|---|
| Net classes, pairs and groups against the netlist | tools/pcb/net_tables/check.py | Works, 0 errors |
| Overlaps, edge distances, capacitor distances | tools/pcb/floorplan/floorplan.py | Works |
| Delay of every matched net with vias and package | To write in stage 7.6 | |
| No L3 track over a gap in L4, each rail in one piece | Adapt plane_split.py from the GaN project | |
| Ground via near every layer change | To write in stage 7.6 | |
| Coupling and gap of each pair | To write in stage 7.7 | |
| Clearances, widths, open nets | Altium batch DRC after reloading the board | |

The analog list covers the capacitor distances, the openings in L2, the summing junction length, the 90 degree angle between the inputs and the ADC clock at U501, and the via count under U501, U502 and U503.

The GaN log also gives four habits to keep. The board is reloaded before any DRC that counts, because Altium judges scripted objects on old data. Objects are collected first and edited afterwards, never inside a loop over the board. Altium gets one command at a time. The split check runs before every routing change is applied.

## 8. Cost and parts

| Item for 2 assembled boards, with 35 percent duty | USD |
|---|---|
| Boards, two sided assembly and parts | about 1,294 |
| 3313F stack in place of the default one | about 45 to 90 |
| Total before shipping and sales tax | about 1,340 to 1,385 |

These are sums from JLCPCB's public price pages on December 21, 2026 and not a quote. Two parts can stop the build. JLCPCB has 3 of the ADS4245IRGCR and none of the ADS4225. Of the FT2232HL it shows 239 but lets only 77 be bought. Nothing has been ordered, and whether to buy them early is still open.

## 9. Risks

| Risk | What limits it |
|---|---|
| The scripted router cannot match the memory lines | 12 mm gap, one attempt, then interactive routing |
| The FPGA runs too hot when it is full | Heatsink area, ground vias, feet, and the power report of each FPGA design |
| No published board splits a x16 DDR3 over banks 34 and 35 of this package | MIG places the pinout, and the trial router closed it |
| The SMA jack does not fit the board edge | Leg gap 1.65 to 1.85 mm against 1.55 mm nominal thickness. Ask JLCPCB, or solder the two jacks by hand |
| JLCPCB refuses parts closer than 2.5 mm to the edge | Only the four edge connectors are closer. Ask before ordering, and solder J701 and the SMA jacks by hand if needed |
| 3313F turns out not to be orderable | The default 3313 needs unbroken L4 under every L3 track, which the split does not give everywhere. Ask JLCPCB before stage 7.6 |
| J301 is mirrored | Check pin 1 on a real header before stage 7.11 |

## 10. Not known yet

- JLCPCB's price and tolerance for 3313F, since the public page does not list it.
- The swing and rise time of both oscillators, which YXC does not publish.
- Signal quality of one memory data line, one address line and TXC. A simulation with the vendors' IBIS models follows stage 7.6.
- The effect of the FPGA's 8 pF pins on the ADC timing, because TI specifies 5 pF.
