# Phase 3 land patterns, group A_power

All eight parts in this group are Texas Instruments. Every land pattern comes from the TI package drawing pages (PACKAGE OUTLINE, EXAMPLE BOARD LAYOUT and EXAMPLE STENCIL DESIGN) at the end of each datasheet, read from the local copies downloaded in Phases 1 and 2. All seven footprints have status **MANUFACTURER**. The data is in `A_power.json` in the schema of the GaN project, and each IC has a pin table CSV beside it.

Units are mm, top view, origin at the body centre, +x right and +y up, with TI's orientation kept so pin 1 is at the top left in every footprint. Dimensions in parentheses on TI's land pattern pages are reference values and are used as given. TI gives R0.05 on all pad corners, and `corner_pct` is the Altium value 0.05 / (short side / 2). Composite pads were checked against the vector outlines in the PDFs, and every pad coordinate was cross checked by measuring the drawings. The working script and page renders are not part of the repo.

| Footprint | Parts | Refs | Symbol | Min pad gap | Exposed pad |
|---|---|---|---|---|---|
| TI_RGT0016C_VQFN16 | TPS62130ARGTR | U101 U102 U103 U104 | TPS62130_RGT | 0.26 | 17, 1.68 square |
| TI_DRC0010J_VSON10 | TPS51200DRCR | U402 | TPS51200_DRC | 0.26 | 11, 1.65 x 2.4 plus four tabs |
| TI_DBV0005A_SOT23_5 | TPS7A2018PDBVR, TPS7A2033PDBVR, TLV73325PDBVR | U105 U106 U107 | TPS7A20_DBV and TLV733P_DBV | 0.35 | none |
| TI_RPW0010A_VQFNHR10 | TPS259474LRPWR | U100 | TPS259474_RPW | 0.20 | none, IN and OUT are long bars |
| TI_DGK0008A_VSSOP8 | LM7705MM/NOPB | U504 U505 | LM7705_DGK | 0.20 | none |
| TI_DRV0006A_WSON6 | TVS2200DRVR | D101 | TVS2200_DRV | 0.25 | 7, 1.0 x 1.6 |
| TI_DRL0005A_SOT5X3 | TPD2E2U06DRLR | U204 | TPD2E2U06_DRL | 0.20 | none |

Pin tables written are `TPS62130_RGT_pins.csv`, `TPS51200_DRC_pins.csv`, `TPS7A20_DBV_pins.csv`, `TLV733P_DBV_pins.csv`, `TPS259474_RPW_pins.csv`, `LM7705_DGK_pins.csv`, `TVS2200_DRV_pins.csv` and `TPD2E2U06_DRL_pins.csv`. Every pad number in each footprint has a row in its pin table and the other way round.

## Items that need a decision

1. **TPS51200 land pattern conflict.** Figure 7-12 "Recommended Land Pad Pattern" in SLUS812E (PDF page 28) shows a 3 mm x 1.9 mm land pad with four vias for a 2.48 mm x 1.74 mm exposed die pad. The DRC0010J package drawing in the same PDF gives an exposed pad of 1.65 ±0.1 x 2.4 ±0.1 (page 37) and a 1.65 x 2.4 land with tabs (page 38). The JSON follows the package drawing. Figure 7-12 looks like an older package, and a 1.9 mm wide land would sit only 0.15 mm from the signal pads. I still had to confirm this.
2. **TPS259474L thermal vias.** Section 8.4.1 (PDF page 63) asks for thermal vias under IN and OUT, and Figure 8-22 shows four inside each pad, but no size or position is given. In a 0.3 mm wide pad they would need filled and capped via in pad, which is a JLCPCB option to choose at layout.
3. **0.20 mm pad gaps.** RPW, DGK and DRL have 0.20 mm gaps between pads. With a 0.05 mm NSMD opening per side the mask web is 0.10 mm, which should be checked against JLCPCB's mask bridge capability when the board rules are set.

## 1. TPS62130ARGTR, RGT0016C (VQFN 16, 3 x 3)

The source is SLVSAG7F Rev. F (November 2011, revised November 2021) with package drawing 4222419/E 07/2025. The outline is on PDF page 40, the land pattern on page 41 and the stencil on page 42. The pinout is Figure 6-1 and Table 6-1 on page 3.

The pads are 16 of 0.6 x 0.24 on a 2.8 mm centre span at 0.5 mm pitch, running counter clockwise from pad 1 at (-1.4, +0.75). Pad 17 is a 1.68 mm square. The paste equals the pads for the signal pins, and pad 17 gets one 1.55 mm square aperture for 85 % coverage on a 0.125 mm stencil. NSMD with 0.07 mm maximum opening is preferred. TI shows five optional 0.2 mm vias at the centre and at (±0.58, ±0.58), all under the paste, so they should be filled, plugged or tented. Section 11.3 (page 29) says inner ground layers can connect to vias under the IC.

Flags
- Table 6-1 names the exposed pad "Exposed Thermal Pad" without a number. The stencil page calls it exposed pad 17, so it is pad 17, and it must connect to AGND (6), PGND (15 and 16) and the ground plane.
- The minimum gap is 0.26 mm between adjacent pads and from the pad ends to pad 17.
- The land pattern matches the GaN project's TI_RTE0016C_WQFN16 in every dimension. It stays separate because RGT is 1.0 mm high against 0.8 mm for RTE.
- TPS62130A pulls PG low while EN is low, where the TPS62130 leaves it high impedance (Device Comparison Table, page 3).

## 2. TPS51200DRCR, DRC0010J (VSON 10, 3 x 3)

The source is SLUS812E Rev. E (February 2008, revised September 2025) with package drawing 4218878/B 07/2018. The outline is on PDF page 37, the land pattern on page 38 and the stencil on page 39. The pinout is Figure 4-1 and Table 4-1 on page 3.

The signal pads are ten of 0.6 x 0.24 on a 2.8 mm centre span at 0.5 mm pitch, with pad 1 at (-1.4, +1.0). Pad 11 is a 1.65 x 2.4 rectangle with two 0.25 mm wide tabs at each end, centred at x = ±0.25 and reaching y = ±1.7. In the JSON it is five primitives all named 11, which are the main rectangle and four 0.25 x 0.6 tabs centred at (±0.25, ±1.4). The tabs start inside the main pad so the union has TI's square inner corners and the copper outline equals TI's. The paste prints pad 11 through two 1.5 x 1.06 apertures at y = ±0.63 and four 0.25 x 0.34 apertures at (±0.25, ±1.53), which TI states is 80 % coverage on a 0.125 mm stencil. In Altium the pad 11 paste has to be drawn as these apertures with pad paste turned off. TI's optional vias are four of 0.2 mm at (0, ±0.95) and (±0.575, 0). Section 7.5.1 (page 26) asks for numerous ground vias on the thermal pad.

Flags
- The land pattern conflict with Figure 7-12 described in the decision list above.
- Table 4-1 has no row for the thermal pad. Figure 4-1 calls it "Thermal Pad" and the drawing numbers it 11. GND and PGND connect to it directly (Section 7.5.1).
- The tabs reach 0.15 mm past the 3.1 mm maximum body edge, as TI draws them.
- The minimum gap is 0.26 mm between signal pads and 0.275 mm from the signal pads to pad 11.

## 3 and 4. TPS7A2018PDBVR, TPS7A2033PDBVR and TLV73325PDBVR, DBV0005A (SOT 23 5)

The sources are SBVS338H Rev. H (March 2020, revised July 2024) with the outline on PDF page 56, land pattern on page 57, stencil on page 58 and pinout on page 4, and SBVS235C Rev. C (October 2014, revised July 2019) with the outline on page 36, land pattern on page 37, stencil on page 38 and pinout on page 4. Both PDFs carry drawing 4214839/K 08/2024.

One footprint serves all three parts. The three DBV pages of the two datasheets are the same drawing revision and render pixel identical. They also match the GaN project's TI_DBV0005A_SOT23_5 entry exactly, with 1.1 x 0.6 pads at x = ±1.3 on 0.95 mm pitch, R0.05 corners, NSMD 0.07 mm, paste equal to the pads on a 0.125 mm stencil and a 1.75 x 3.05 x 1.45 body. No differences were found.

The pinouts are also the same in function. TPS7A20 is 1 IN, 2 GND, 3 EN, 4 N/C and 5 OUT, and TLV733P is 1 IN, 2 GND, 3 EN, 4 NC and 5 OUT. Only the no connect spelling differs. They still get separate symbols and pin tables as asked. One electrical difference matters for the schematic. TPS7A20 EN has an internal 500 kΩ pulldown, while TLV733P EN has none and must be driven or tied to IN (SBVS235C Section 7.3.2, page 14).

Flags
- Outline note 5 allows a support pin between pins 4 and 5. It needs no pad.
- The minimum gap is 0.35 mm.

## 5. TPS259474LRPWR, RPW0010A (VQFN HR 10, 2 x 2)

The source is SLVSFC9C Rev. C (October 2020, revised May 2026) with package drawing 4225183/A 08/2019. The outline is on PDF page 72, the land pattern on page 73 and the stencil on page 74. The pinout is Figure 5-1 and Table 5-1 on pages 5 and 6, and the variant pin names come from the Device Comparison Table on page 4.

Pads 2, 3, 8 and 9 are 0.6 x 0.25 at (±0.9, ±0.225). IN (5) and OUT (6) are 0.3 x 2.4 bars centred at x = -0.25 and x = +0.25. The corner pads 1, 4, 7 and 10 are L shapes, each made of a 0.6 x 0.3 bar centred at (±0.9, ±0.7) and a 0.25 x 0.65 tab centred at (±0.725, ±0.875) on the inner end, both named with the pin number. These come straight from TI's dimensions, with 1.8 / 2 = 0.9, 0.225 + 0.475 = 0.7, 1.45 / 2 = 0.725 and 1.75 / 2 = 0.875. The paste on a 0.100 mm stencil equals the pads for 2, 3, 8 and 9, uses L shaped apertures of a 0.6 x 0.275 bar and a 0.225 x 0.65 tab on the corner pads (93 %), and splits IN and OUT into two 0.28 x 1.06 apertures each at y = ±0.63 (82 %). NSMD with 0.05 mm maximum opening is preferred.

Flags
- The corner tabs and the IN and OUT bars reach y = ±1.2, which is 0.15 mm past the 2.1 mm maximum body edge.
- The minimum gap is 0.20 mm, between IN and OUT, between those bars and the side pads and tabs, and between neighbouring side pads.
- IN and OUT sit near 5 V on this board. Section 6.1 (page 7) lets IN reach 28 V while OUT sits near 0 V, so TI's own 0.20 mm spacing holds about 28 V between them. This was corrected after the independent review.
- Figure 5-1 prints the shared labels OVLO/OVCSEL, PG/AUXOFF and PGTH/FLT. For the TPS259474x variant Table 5-1 gives OVLO on pin 2, PG on pin 3 and PGTH on pin 4, and those names are used. The L suffix is the latch off version.
- There is no exposed pad, and the land pattern shows no vias. The thermal via question is in the decision list above.

## 6. LM7705MM/NOPB, DGK0008A (VSSOP 8)

The source is SNVS420D Rev. D (November 2008, revised May 2018) with package drawing 4214862/A 04/2023. The outline is on PDF page 25, the land pattern on page 26 and the stencil on page 27. The pinout is on page 3. The land pattern is inside the datasheet, so TI's separate DGK0008A document was not needed.

The pads are eight of 1.4 x 0.45 at x = ±2.2 on 0.65 mm pitch, with pad 1 at (-2.2, +0.975). The paste equals the pads, and the stencil page gives no thickness. NSMD with 0.05 mm maximum opening is preferred.

Flags
- The minimum gap is 0.20 mm between adjacent pads.
- The drawing pages carry leftover PowerPAD boilerplate and the stencil notes skip number 10. There is no exposed pad.
- The datasheet writes the pin names with subscripts. The pin table writes them flat as CF+, VSS, SD, VDD, VSS, VOUT, CRES and CF-, with VSS on pins 2 and 5.

## 7. TVS2200DRVR, DRV0006A (WSON 6, 2 x 2)

The source is SLVSED5C Rev. C (December 2017, revised August 2023) with package drawing 4222173/D 09/2026. The outline is on PDF page 18, the land pattern on page 19 and the stencil on page 20. The pinout is Figure 6-1 and Table 6-1 on page 3.

The signal pads are six of 0.45 x 0.3 at x = ±0.975 on 0.65 mm pitch. Pad 7 is a 1.0 x 1.6 rectangle. The paste equals the signal pads, and pad 7 prints through two 1.0 x 0.7 apertures at y = ±0.45 for 88 % coverage on a 0.125 mm stencil. TI shows two optional 0.2 mm vias at (0, ±0.55), both under the paste.

Flags
- Figure 6-1 is a bottom view. TI's bottom views flip the part top to bottom, so in the top view land pattern GND pins 1 to 3 are on the left and IN pins 4 to 6 are on the right, with pin 1 at the top left. This matches the bottom view outline on page 18.
- The exposed pad is numbered 7 in Figure 6-1 and on the stencil page. Table 6-1 lists it as "Exposed thermal pad" of type GND without a number.
- The package pad has a pin 1 chamfer but the land pad does not.
- The minimum gap is 0.25 mm from the signal pads to pad 7.
- parts.csv shows no JLCPCB stock on Dec 20, 2026, and D101 is footprint only.

## 8. TPD2E2U06DRLR, DRL0005A (SOT 5X3)

The source is SLLSEG9C Rev. C (June 2013, revised December 2019) with package drawing 4220753/E 11/2024. The outline is on PDF page 17, the land pattern on page 18 and the stencil on page 19. The pinout is on page 3.

The pads are five of 0.67 x 0.3 at x = ±0.74 on 0.5 mm pitch. Pins 1 to 3 run down the left, pin 4 is at the bottom right and pin 5 at the top right, and the middle right position has no pad. The paste equals the pads on a 0.1 mm stencil. NSMD with 0.05 mm maximum opening is preferred.

Flags
- The minimum gap is 0.20 mm between adjacent left pads.
- NC pins 1 and 2 may float, be grounded or be tied to VCC.

## Unverified items

- The choice of the DRC0010J package drawing over Figure 7-12 for the TPS51200, until I confirm it.
- Any thermal via pattern under the TPS259474L IN and OUT pads, because TI gives no dimensions for it.
