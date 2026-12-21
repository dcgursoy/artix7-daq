# Phase 3 land patterns, group D: discretes, clocks, USB C, chip passives

Units are mm, in top view, with +x right and +y up. The origin is the body centre.
The pad data is in `D_discretes.json`. Rendered pages were working files and are not kept.

## Summary

| Footprint | Refs | Pads | Min gap | Body max (x, y, h) | Status | Pin table |
|---|---|---|---|---|---|---|
| COILCRAFT_XGL4030_SMD4040 | L101-L104, L701 | 2 x 0.98 x 3.4 at x +/-1.185 | 1.39 | 4.3 x 4.3 x 3.1 | MANUFACTURER (Coilcraft) | XGL4030_pins.csv |
| YXC_YSO230LR_3225_6PAD | Y601, Y602 | 6 x 0.9 x 1.1, x -1.2/0/+1.2, y +/-0.8 | 0.30 | 3.3 x 2.6 x 1.2 | MANUFACTURER (YXC) | YSO230LR_3225_pins.csv |
| HOSONIC_HCX-3SB_3225_4PAD | Y201 | 4 x 1.4 x 1.2 at (+/-1.1, +/-0.8) | 0.40 | 3.3 x 2.6 x 0.75 | MANUFACTURER (Hosonic) | E3SB_XTAL_pins.csv |
| HRO_TYPE-C-31-M-12_USBC16 | J101 | 12 SMD positions (16 pad names), 4 plated slots, 2 NPTH | 0.20 | 9.09 x 7.50 x 3.36 | MANUFACTURER (HRO) | TYPE-C-31-M-12_pins.csv |
| FB0603_BLM18 | FB101-FB103 | 2 x 0.65 x 0.70 at x +/-0.675 | 0.70 | 1.75 x 0.95 x 0.95 | MANUFACTURER (Murata, copied from GaN) | FB_pins.csv |
| R0402, R0603, R0805, R1210 | not assigned | reused unchanged from GaN | | | MANUFACTURER (Yageo) | RES_pins.csv |
| C0402, C0603, C0805, C1206, C1210 | not assigned | reused unchanged from GaN | | | MANUFACTURER (Murata etc.) | CAP_pins.csv |
| LED0603_WE | not assigned | reused unchanged from GaN | | | MANUFACTURER (Wurth) | LED_pins.csv |

## Coilcraft XGL4030-222MEC (L101-L104, L701)

**Source:** Coilcraft XGL4030 datasheet. Doc 1575-1 to 1575-4 are all revised 02/19/26.
URL: https://www.coilcraft.com/getmedia/032d9c73-4222-482f-b6bc-7808590e27c9/xgl4030.pdf.
The land pattern and the dimensions are on PDF p.4 (Doc 1575-4), next to the L vs frequency plot.

- **Land pattern:** pads 0.98 wide and 3.4 long, 2.37 apart centre to centre. The dashed extension lines run
  through the pad centres. That gives pads at x = +/-1.185, a 1.39 gap and a 3.35 outer span.
- **Terminals:** 0.82 +/-0.05 wide and 1.57 +/-0.25 apart. The pads cover them with 0.09 mm spare inside and
  0.07 mm outside.
- **Body:** 4.0 +/-0.3 square and 3.1 max high. The "*" note covers only the T and S terminations, not E.
- **FLAG, pad numbering:** Coilcraft does not number the terminals. I made pad 1 the start (short) lead under
  the top-side bar. In Coilcraft's top view the bar is on the right, so pad 1 is at +x. Coilcraft says to connect
  the high dv/dt node there, so the SW node goes on pin 1. Polarity affects only EMI. Mark pad 1 on the silkscreen,
  and make sure the CPL rotation puts the bar over pad 1.

## YXC YSO230LR 3225 differential oscillators (Y601 125 MHz, Y602 100 MHz)

**Source:** YXC "Differential Oscillator YSO230LR" datasheet, 4 scanned pages. It has no document number,
revision or date. I read it from the page images.

- **Land pattern (p.2, "3.2*2.5mm" row):**
  - "2.4" is measured between the centres of the outer pads, so the pitch is 1.2, the same as the package.
  - Each pad is 0.9 wide (x) and 1.1 high (y).
  - The two rows are 0.5 apart, which puts the pad centres at y = +/-(0.25 + 0.55) = +/-0.80.
  - Pads in a row are 0.30 apart.
  - The drawing is not to scale, so I used the labelled values.
- **Pinout:** 1 OE, 2 NC, 3 GND, 4 OUT+, 5 OUT-, 6 VDD, from the p.2 table and Figure 1. Pin 1 is bottom left in
  the p.2 top view, numbered counter-clockwise. The land drawing and the bottom view show the chamfered pin-1
  terminal in the same place. Figure 1 shows the same order rotated 90 degrees.
- **FLAGS:**
  - OE: the sheet does not say whether OE has an internal pull-up, so tie it to VDD. OE = GND disables the
    output (10 uA max), VIH is 70 % of VDD and VIL is 30 % of VDD.
  - NC is left open in the test circuits.
  - Bypass VDD with 0.01 to 0.1 uF.
- **UNVERIFIED:**
  - The sheet has no ordering-code table, so neither MPN can be decoded from it. The 3225 package for both comes
    from the "3225" in OB3225125MLDB6SI-00 and from LCSC's SMD3225-6P package field.
  - design_log.md says JLCPCB links the same sheet for C27636948. I did not compare that PDF with the local copy.
  - The sheet gives the terminal pitch and size but not how far the terminals sit from the body edge. If they
    sit at the edge, the pads overlap them by 0.2 mm inside, 0.1 mm outside and 0.15 mm on each side.

## Hosonic E3SB12E00004KE 12 MHz crystal (Y201)

**Source:** Hosonic "SMD Crystal Unit Specifications", version 10C0, issued 2015/9/6 (Rev 1.0). The package type
is HCX-3SB.
URL: https://wmsc.lcsc.com/wmsc/upload/file/pdf/v2/lcsc/2106062307_Hosonic-Elec-E3SB12E00004KE_C2757519.pdf.

- **Land pattern (p.4 "Recommended Solder Pattern"):** 1.40 / 0.80 / 1.40 across and 1.20 / 0.40 / 1.20 down.
  That gives 1.40 x 1.20 pads at (+/-1.10, +/-0.80).
  - The terminals are 1.00 x 0.90 at the corners, with gaps of 1.20 across and 0.70 down.
  - The pads overlap them by 0.20 mm in x and 0.15 mm in y.
- **Pins confirmed:** the p.4 table lists #1 and #3 as X'tal and #2 and #4 as GND. The crystal is drawn between
  #1 and #3. Both p.4 views put #1 bottom left, numbered counter-clockwise.
- The smallest gap is 0.40 mm, between each crystal pad and a GND pad. The lid has no pin-1 mark, so add a
  silkscreen dot.

## HRO TYPE-C-31-M-12 USB C receptacle (J101)

**Source:** HRO drawing TYPE-C-31-M-12, Rev. A "NEW", drawn 2020.12.08, 1 sheet. Its title field reads "DETECTOR
SWITCHS". The PCB layout is the p.1 "RECOMMEND P.C.B LAYOUT(COMPONENT SIDE)", toleranced at +/-0.05.

**Frame:** the origin is the centre of the 8.94 x 7.35 top-view outline. The mating face points to -y.

| Feature | Position | Size | Source dimension |
|---|---|---|---|
| Front face of the body | y = -3.675 | | 7.35 / 2 |
| PCB edge | y = -3.185 | | hole line - 5.79 |
| Front shell slots SH1, SH2 | (+/-4.325, -1.075) | plated slot 0.60 x 1.40, copper 0.90 x 1.70 | side view 2.60; slot pitch 8.65 |
| NPTH NP1, NP2 | (+/-2.89, 2.605) | o0.60, non-plated | rear slot - 0.50; 5.78 |
| Rear shell slots SH3, SH4 | (+/-4.325, 3.105) | plated slot 0.60 x 1.70, copper 0.90 x 2.00 | front slot + 4.18 |
| Signal pads | y = 3.675 | 0.30 x 1.14 (8), 0.60 x 1.14 (4) | spans 3.105 to 4.245 (hole + 1.64) |

- **Pad x positions:**
  - The narrow pads sit at +/-0.25, +/-0.75, +/-1.25 and +/-1.75, from the 0.50, 1.50, 2.50 and 3.50 dimensions.
  - A4/B9 and B4/A9 sit at +/-2.40 (4.80).
  - A1/B12 and B1/A12 sit at +/-3.20 (6.40).
  - Every gap is 0.20.
- **Checks:**
  - The bottom view puts the front face 6.28 from the peg line, which equals 2.60 + 4.18 - 0.50.
  - So the body overhangs the PCB edge by 6.28 - 5.79 = 0.49 mm.
  - The bottom view's tail pairs (4.55 and 5.05, 6.15 and 6.65) centre on 4.80 and 6.40, which confirms the
    wide-pad pitch.
  - The 0.20 +/-0.05 tails fit inside their pads.

**FLAGS**

- **Stacked contacts:** each 0.60 pad carries two contacts: A1+B12 (GND), A4+B9 (VBUS), B4+A9 (VBUS) and
  B1+A12 (GND). The JSON lists two identical pads at each of these positions, so every symbol pin has a pad. The
  alternative is to stack the symbol pins instead.
- **"6.40" reading:** its extension lines also fall within 0.02 mm of the outer edges of the o0.60 holes
  (6.38). I read it as the A1/B12 pad pitch because the bottom-view tails confirm it.
- **Annular ring:** 0.15 mm on all four slots. Check it against the fab's minimum ring and plated-slot rules.
- **Hole-to-pad gap:** the NPTH edge is 0.20 mm from pads A1/B12 and A4/B9.
- **Tab length:** the tabs reach 1.01 mm below the seat, so on a 1.6 mm board they do not come through. The
  plated slots carry the solder joint.
- **Tab position:** the side view puts the rear tab 6.77 from the front face, against 6.78 from the layout. I
  used the layout value.
- The receptacle is rated 5 A, 20 V (note 4).

**UNVERIFIED**

- **Rear slot vs pad edge:** the rear-slot centre and the signal-pad bottom edge share one drawn line, and the
  0.50 and 4.18 dimensions both start from it. I took them as coincident. The side view, at 4.17 from tab to
  tab, supports reading 4.18 as slot to slot.
- **Plating:** I read it from the drawing graphics only. The hatched copper ring means a plated slot and the
  plain circle means a non-plated hole. The drawing has no PTH or NPTH text.
- **Dimensions given once:** the o0.60 callout has no "2-" prefix, and the slot widths are dimensioned on one
  slot only. I applied both to the mirrored features.
- **Names:** SH1-SH4 and NP1/NP2 are my proposals. HRO gives the shell no pin or net.

## Murata BLM18PG121SN1D ferrite (FB101-FB103)

I copied the verified GaN footprint FB0603_BLM18 (GaN phase4/F_chip_passives.json) unchanged. It has 0.65 x 0.70
pads at +/-0.675.

**Re-check:** I compared it with Murata JENF243A-0003AJ-01, P.9/12, section 10-1, the "BLM18P/BLM18S/BLM18K type"
reflow values a 0.7, b 2.0, c 0.7. That gives a pad length of (2.0 - 0.7) / 2 = 0.65, centred at 0.675. It
matches. The body (P.4/12) is 1.6 +/-0.15 x 0.8 +/-0.15, with T 0.8 +/-0.15. There is no marking.

**FLAGS**

- **Trace width d:** BLM18PG121SN1D is rated 2000 mA at 85 C (P.1), which puts it in Murata's 1.7 to 2.5 A row.
  There d is 1.2 / 0.7 / 0.7 mm for 18 / 35 / 70 um copper. At 35 um or more, d equals c. The Artix7_DAQ docs do
  not record the outer copper weight.
- **Spec revision:** parts.csv, design_log.md and power_tree.md cite JENF243A-0003AC-01. The local copy is
  0003AJ-01 and GaN used 0003AN-01. I did not see 0003AC-01. The land table and the rating I quoted are from
  0003AJ-01.

## Reused chip passives

R0402, R0603, R0805, R1210, C0402, C0603, C0805, C1206, C1210 and LED0603_WE are copied byte-for-byte from GaN
F_chip_passives.json, with their sources. The only addition is a `reuse_note` key.

**FLAG:** their `parts` and `refs` still list the GaN board's parts (e.g. R101, C101, D301). They do not apply
to Artix7_DAQ, whose passive refs are not assigned yet. Do not use them to assign footprints.

GaN phase2 has no RES, CAP or LED pin tables, so I wrote two-row RES_pins.csv, CAP_pins.csv and LED_pins.csv.
In LED_pins.csv, pin 1 is K and pin 2 is A, matching the GaN LED symbol. Wurth's p.1 schematic marks them "-" and
"+". I took that from the GaN record and did not re-read the Wurth sheet. If this board uses a different LED,
re-check the LED0603_WE land pattern and the cathode mark.
