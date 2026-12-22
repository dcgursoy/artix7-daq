# Copper files

Every routed block is one file here, `<block>.psv`. The union of these files is all the copper on the board.
`apply_copper.pas` removes every loose track, arc, via and polygon from the board and draws the files again, so a block is
changed by changing its file and never by hand in Altium.

## Format

The rows of tools/pcb/checks/dump_board.pas, 15 fields split by `|`, millimetres from the lower left board corner.

    kind|layer|net|owner|name|x1|y1|x2|y2|w|h|rot|hole|shape|extra
    track|L1|NET||block|x1|y1|x2|y2|w|||||
    arc|L1|NET||block|xc|yc|start deg|end deg|w|radius||||         counterclockwise from start to end
    via|L1-L6|NET||block|x|y|||pad|||hole||
    poly|L1|NET||NAME|||||priority||||0|x,y;x,y;...                 outline of a pour, straight edges, not yet poured
    cutout|L2||NAME|||||||||||x,y;x,y;...                           opening in every pour of that layer
    move|top||REF||x|y|||||rot|||                                   new part position, at most a few mm, only your own parts

A pour is poured by Altium with the clearance rules, so the outline may run over other nets. Priority 1 is poured first,
larger numbers later, and a later pour keeps clear of an earlier one. Same net pads join a pour solid, through hole pads
and the small pads in the ground fills of L1 and L6 by relief spokes. Only through vias exist (L1-L6).

## Inputs

- Board as it is in Altium: C:\Users\Public\altium_mcp\artix7\board.psv (dump format 2, pads with nets and sizes)
- Nets and their classes: docs/layout/net_constraints.csv. Rules: tools/pcb/rules/rules.txt, explained in tools/pcb/rules.py
- Plan: docs/layout_plan.md sections 2, 4 and 5. Power shapes on L4: docs/layout/l4_regions.json
- Checkers: tools/pcb/checks (delays, planes, vias, pairs, and merge.py with clear.py once they are there)

## Limits

| Item | Value |
|---|---|
| Track and gap, smallest | 0.10 mm, only in the rooms of U301 and U401. 0.15 mm track and 0.15 mm gap elsewhere when there is room |
| 50 ohm line | 0.16 mm on L1 and L6, 0.20 mm on L3 |
| 100 ohm pair, width and gap | 0.125 and 0.20 on L1 and L6, 0.135 and 0.20 on L3. 0.10 and 0.12 at chip pins |
| 90 ohm pair | 0.14 and 0.15 on L1 |
| Signal via | 0.45 mm pad, 0.20 mm hole |
| Power and ground via | 0.60 mm pad, 0.30 mm hole. Inside the rooms of U301 and U401 0.45 and 0.20 |
| Hole to hole | 0.25 mm edge to edge, also on one net |
| Copper to board edge | 0.30 mm |
| Via in an SMD pad | Not allowed, except in the thermal pad under a chip |
| Pour to other nets | 0.20 mm, 0.30 mm to 50, 90 and 100 ohm lines |
| Power copper to anything | 0.20 mm |
| Layers | Signals on L1, L3, L6. L2 and L5 are solid ground. L4 is the power split. No signal on L2, L4, L5 |

Every ground and supply pad gets its own via or a pour with vias, within 1 mm of the pad where parts allow. Two vias for
each decoupling capacitor pad pair at least. Ground via within 1.27 mm of every signal via of a 50, 90 or 100 ohm line.

## Who owns what

| File | Nets and parts |
|---|---|
| route_ddr (own folder) | DDR3L, VREF_DDR, VTT, U401, U402, and the part of U301 that faces them |
| route_lvds (own folder) | ADC data pairs, ADC and system clock, ADC serial lines, Y601, Y602 |
| power.psv | VBUS, +5V0, the four bucks U101 to U104 with their sense, enable and power good nets, U100, U109, D101, the L6 area of +1V0 and the L6 feed of +1V8 |
| ethernet.psv | U701, J701, Y701, L701, RGMII, MDI, PHY supplies, U203 with the flash lines and CCLK, U107 and FB102, FB103 |
| usb.psv | J101 data and CC lines, U204, U201, Y201, U202, J202, FB201, FB202, the JTAG and UART lines up to the edge of the room of U301 |
| analog.psv | J501, J502, U502 to U505, U105, U106, U108, all of U501 except the LVDS pairs, the ADC clock and the serial lines |
| fanout.psv | Ground and supply balls and bottom capacitors of U301 and U401, all other ground and supply pads that no block covers |
| stitch.psv | Ground vias every 5 mm that tie the ground fills together. Written by route_slow/stitch.mjs after everything else is routed |
| slow.psv | Expansion header J301, LEDs, buttons, resets, configuration straps, and everything still open |
| planes.psv | L2 and L5 ground, the L4 shapes, ground on L1, L3 and L6, stitching vias |

A block may use another block's area only on a layer the owner leaves free, and lists that in its report. Outside its own
area a block keeps to short, straight crossings.

## After the copper

Four steps finish the board once the copper is drawn. All of them can run again at any time.

1. Paste `tools/pcb/finish_courtyards.pas`. It thins the courtyard lines on the board, so that touching parts are not reported.
2. Run `python tools/pcb/silk/strings.py`, paste `tools/pcb/silk/measure.pas`, then run `tools/pcb/silk/place.py`. The labels for people stand in `tools/pcb/silk/labels.csv`. `tools/pcb/silk/draw.py` makes a picture.
3. Paste `tools/pcb/silk/apply_silk.pas`. It moves the designators, hides those without a clear spot and writes the labels.
4. Paste `tools/pcb/silk/a1_dots.pas`. It marks ball A1 of U301 and U401.
