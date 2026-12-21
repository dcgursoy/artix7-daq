# Phase 3 group C_bga: BGA land patterns

Files: `C_bga.json` (2 footprints), `DDR3L_x16_pins.csv` (96 balls). The FPGA pin table is built separately from the AMD package file and is not part of this group.

## AMD_FTG256_BGA256 (U301, XC7A35T-1FTG256C)

- Status: MANUFACTURER. Land from AMD UG475 v1.20 (March 13, 2024), Appendix A, p.336-337. Table A-1 (p.337), FT/FTG column: package land pad opening (SMD) 0.40 mm, maximum PCB solder land L 0.40 mm, PCB solder mask opening M 0.50 mm, pitch 1.00 mm. AMD suggests NSMD board pads with the land 1:1 to the package SMD pad (p.336).
- Pads: 256 round Ø0.40 NSMD pads. Mask opening Ø0.50, which is an Altium mask expansion of 0.05 mm per side. AMD gives no stencil aperture, so the paste list is empty and the board default applies.
- Outline: UG475 Figure 4-10 (p.264). Body 17.00 x 17.00 BSC. Height A is 1.40 nom and 1.55 max. Standoff A1 is 0.30 / 0.40 / 0.50. Balls Øb are 0.40 / 0.50 / 0.60, Sn/4.0Ag/0.5Cu. The 16 x 16 full matrix has e = 1.00 and D1/E1 = 15.00 REF, centred on the body. Coplanarity is 0.15. The package conforms to JEDEC MS-034 AAF-1 except for the ball size.
- Ball names: taken from the Pin column of `docs/ref/xc7a35tftg256pkg.txt`. The file has 256 balls and all 256 are unique. Rows A B C D E F G H J K L M N P R T (I, O, Q and S are skipped), columns 1-16, with no depopulated positions.
- Pin 1: ball A1 is at (-7.5, +7.5), the top-left corner in top view. The p.264 top view shows "A1 CORNER - MARKED" at the top left. Columns run left to right and rows run top to bottom.
- Min pad gap 0.60 mm. Mask web 0.50 mm.
- Flags:
  - L = 0.40 mm is AMD's maximum land. It is used at the maximum because that is also the recommended 1:1 ratio to the package pad.
  - Assembly: MSL 3, 260 C peak (UG475 Table 5-3, p.324).
- Unverified: none.

## MICRON_TW_FBGA96 (U401, MT41K256M16TW-107:P)

- Status: MANUFACTURER, taken from Micron's general BGA guidance. The datasheet has no board land. The land comes from Micron CSN-33 "BGA Manufacturer's User Guide" Rev. G 4/2020, Table 3 (p.5). For a package with SMD ball pads of Ø0.42 SMO, Micron gives a PCB NSMD pad of Ø0.34 (ratio 1:0.8). The alternative in the same table is a PCB SMD pad with a Ø0.42 mask opening (1:1).
- Pads: 96 round Ø0.34 NSMD pads. Paste apertures are Ø0.34, 1:1 to the land per CSN-33 p.8.
- Outline: Micron 4Gb DDR3L datasheet Rev. P 5/17, Figure 13 (p.27). Body 8 ±0.1 x 14 ±0.1, height 1.1 ±0.1 (1.2 max), standoff 0.34 ±0.05, coplanarity 0.12. The 96 balls are Ø0.47 post-reflow on Ø0.42 SMD package pads, SAC302. The ball grid is 0.8 mm pitch, 6.4 CTR x 12 CTR, centred on the body.
- Ball map: datasheet Figure 7 (p.17, top view). Ball types come from Table 4 (p.20-21). Rows A-T with I, O, Q and S skipped. Columns 1-3 and 7-9 are populated; columns 4-6 have no balls.
- Pin 1: ball A1 is at (-3.2, +6.0), the top-left corner in top view. On p.27 the bottom view has "Ball A1 ID (covered by SR)" at the top right, and the top-view outline has the mark at the top left.
- Cross-check: Micron's current Rev. R 09/18 (archived Micron URL) has an identical Figure 7 (p.18) and Figure 13 (p.28).
- Min pad gap 0.46 mm. The mask web is 0.38 mm with the Ø0.42 openings.
- Flags:
  - The raw ball diameter is not published. CSN-33 picks 1:0.8 or 1:1 by raw ball versus SMO. Only the post-reflow Ø0.47 is known.
  - CSN-33 says "Under no circumstances should the PCB be designed to have larger pad/opening sizes than the package." The Ø0.34 copper and the Ø0.42 mask opening both meet it. I chose Ø0.42 over the first Ø0.44 proposal for that reason.
  - Use teardrop trace-to-pad connections on the NSMD pads (CSN-33 p.4).
  - Stencil: CSN-33 asks for an aperture diameter at least 3 times the stencil thickness. Ø0.34 apertures therefore need a stencil no thicker than 0.113 mm. Confirm the JLCPCB stencil thickness at ordering.
  - Centre "Nonconductive overmold" strip, 1.8 CTR wide, with an unexplained 0.155 dimension (p.27).
  - Datasheet conflict: Table 4 (p.21) says VDD and VDDQ are "1.5V ±0.075V". p.1 and Table 23 (p.48) give 1.35 V (1.283-1.45 V). Table 23 governs, and Rev. R has the same Table 4 text.
  - ZQ (L8) needs an external 240 Ω resistor to VSSQ. NC balls J1, J9, L1, L9 and M7 are left unconnected.
- Unverified:
  - The NSMD mask opening Ø0.42 is a reading of CSN-33's rule; Micron gives no value.
  - The choice of the 1:0.8 row over the 1:1 row (see the raw ball flag above).

## DDR3L_x16_pins.csv

The table has 96 rows. By type: input 29, bidirectional 20 (DQ0-15 and the four strobes), power 20 (VDD 9, VDDQ 9, VREFCA, VREFDQ), ground 21 (VSS 12, VSSQ 9), no connect 5 and analog 1 (ZQ). Active low: CS#, RAS#, CAS#, WE#, RESET# and A12/BC# (the BC# function only). CK#, LDQS# and UDQS# are differential complements, so they are marked "no".
