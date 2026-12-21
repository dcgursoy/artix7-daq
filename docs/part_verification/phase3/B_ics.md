# Phase 3 library data, group B_ics

This group covers the ADC driver, the ADC, the USB bridge with its EEPROM, the configuration flash and the Ethernet PHY. Land patterns are in `B_ics.json` and pin tables are in the six `*_pins.csv` files next to it. All units are millimetres, the origin is the package centre and every footprint is a top view.

| Ref | Part | Footprint | Status | Pin table |
|---|---|---|---|---|
| U502 U503 | THS4541QRGTRQ1 | TI_RGT0016A_VQFN16 | MANUFACTURER | THS4541Q1_RGT_pins.csv |
| U501 | ADS4245IRGCR (ADS4225 alternate) | TI_RGC0064H_VQFN64 | MANUFACTURER | ADS4245_RGC_pins.csv |
| U201 | FT2232HL-REEL | FTDI_LQFP64_10X10_P050 | DERIVED, unverified | FT2232HL_LQFP64_pins.csv |
| U202 | 93LC56BT-I/OT | MCHP_OT_SOT23_6 | MANUFACTURER | 93LC56B_OT_pins.csv |
| U203 | W25Q128JVSIQ | WINBOND_S_SOIC8_208MIL | DERIVED, unverified | W25Q128JVS_SOIC8_pins.csv |
| U701 | RTL8211F-CG | REALTEK_QFN40_5X5_P040 | DERIVED, unverified | RTL8211F_QFN40_pins.csv |

## THS4541QRGTRQ1, TI_RGT0016A_VQFN16

Source is SLOS930C revision C. The outline is on p.57, the land pattern on p.58 and the stencil on p.59, all for drawing RGT0016A 4219032/A. The pinout is Figure 5-1 and Table 5-1 on p.3.

The pads are 0.6 by 0.24 with R0.05 corners on a 0.5 pitch, centred 1.4 from the package centre. The exposed pad 17 is 1.45 square. The stencil uses apertures equal to the signal pads and one 1.34 square aperture on the exposed pad. TI states 86 % coverage while the arithmetic gives 85.4 %. TI shows four optional vias of 0.2 drill at plus or minus 0.475 in x and y. The smallest pad gap is 0.26.

Flags and unverified items.

* The drawing used is RGT0016A. The TPS62130 datasheet carries RGT0016C, so the two RGT land patterns come from different drawings and share the signal pads, but the TPS62130 footprint in A_power.json has a 1.68 exposed pad against 1.45 here, so the two parts should keep separate footprints.
* SLOS930C carries two RGT drawings, RGT0016A and RGT0016H, and does not say which orderable uses which. I took RGT0016A for THS4541QRGTRQ1 because RGT0016H has the wettable flank features of the THS4541W-Q1 and because the catalog THS4541 datasheet SLOS375B carries only RGT0016A. This is unverified. RGT0016H would change the exposed pad to 1.66 and the pads to 0.25 wide.
* Pad 17 is not listed in Table 5-1. Its number comes from the drawings. TI says the pad is isolated from the die and must go to a power or ground plane, never floating.
* Pin names use ASCII hyphens where TI prints a minus sign, and PD is marked active low because TI prints it with an overbar.

## ADS4245IRGCR and ADS4225, TI_RGC0064H_VQFN64

Source is SBAS533E revision E. The outline is on p.95, the land pattern on p.96 and the stencil on p.97, all for drawing RGC0064H 4219011/A. The pinout is Figures 6-1 and 6-2 on p.5 and Table 6-1 on p.5 and p.6.

The pads are 0.6 by 0.24 with R0.05 corners on a 0.5 pitch, centred 4.4 from the package centre. The exposed pad 65 is 7.4 square. The stencil uses apertures equal to the signal pads and 36 squares of 0.96 on a 1.16 pitch for the exposed pad, which TI rates at 61 % coverage. TI shows 45 optional vias of 0.2 drill on a 1.16 grid with the four corner positions left empty. The smallest pad gap is 0.26.

The pin table uses the ADS4245 LVDS names from Figure 6-1. The description column gives the ADS4225 name of every pin from Figure 6-2. Pins 40, 41, 60 and 61 are DA0M, DA0P, DB0M and DB0P on the ADS4245 and NC on the ADS4225. The CMOS mode names sit in a separate table (Table 6-2 on p.7 and p.8), so they are not captured. Table 6-1 gives both parts' pin numbers side by side, and the ADS4225 pair on each pin carries bits of the same weight as the ADS4245 pair, so the FPGA sees a word aligned to the most significant bit. That last point is my reading of the two figures, not a TI statement.

Flags and unverified items.

* If the ADS4225 is fitted, pins 40, 41, 60 and 61 must be left floating, so their nets must not carry anything that conflicts with an unconnected pin.
* Table 6-1 names the exposed pad PAD under DRGND and the drawing numbers it 65. The symbol pin is 65 named DRGND. Section 9.4.1.3 on p.85 says it connects internally to digital ground and must be soldered to the ground plane.
* Table 6-1 tells the reader to refer to Figures 7-28, 7-29 and 7-45 for the ADS424x NC pins. Those are FFT and clock duty plots with no NC guidance, so the reference looks stale. The NC pins are treated as do not connect.
* SCLK and SEN double as parallel mode control pins when RESET is tied high, so the strap column describes that use.
* The via positions at plus or minus 2.32 are taken as twice the 1.16 typical pitch and the via count was counted on the drawing. Both are unverified. The R0.05 corner is applied to the exposed pad as well, which makes no practical difference.

## FT2232HL-REEL, FTDI_LQFP64_10X10_P050

Source is FTDI FT_000061 version 2.6. The outline is Figure 8.2 in Section 8.2 on p.58. The pinout is Figure 3.1 on p.8 and Tables 3.1 to 3.4 on p.9 to p.11. FTDI gives no land pattern, so this one is DERIVED to IPC-7351B nominal and is unverified.

The pads are 1.60 by 0.25 on a 0.5 pitch, centred 5.675 from the package centre. The arithmetic, with every intermediate value, is in the JSON flags. In short Z is 12.95, G is 9.75 and X is 0.25, all rounded to the nearest 0.05. The smallest pad gap is 0.25. There is no exposed pad and no stencil or via data.

Flags and unverified items.

* The IPC-7351B fillet goals and the fabrication and placement tolerances were applied from memory of the standard and should be checked against the Altium IPC Compliant Footprint Wizard before use.
* Pin 59 is BCBUS7 in Table 3.1 and Figure 3.1 but PWRSAV# in Table 3.3. The table keeps BCBUS7 and explains the PWRSAV# function in the description.

## 93LC56BT-I/OT, MCHP_OT_SOT23_6

Source is Microchip DS21794G. The outline is drawing C04-028B on p.17 and the recommended land pattern is drawing C04-2028A on p.18. The pinout is the Package Types figure on p.2 and Table 3-1 on p.12.

The pads are 0.60 by 1.10 on a 0.95 pitch with the rows 2.80 apart, which matches G of 1.70, GX of 0.35 and Z of 3.90 in the Microchip table. The footprint is drawn the way Microchip draws it, with the pads along x and pin 1 at the bottom left. Rotating it by 90 degrees gives the usual SOT-23 view. The smallest pad gap is 0.35.

Flags. The SOT-23 pin order differs from the 8 pin packages. Pin 1 is DO, 2 is VSS, 3 is DI, 4 is CLK, 5 is CS and 6 is VCC, and there is no ORG pin. CS is active high.

## W25Q128JVSIQ, WINBOND_S_SOIC8_208MIL

Source is the Winbond W25Q128JV datasheet revision J dated April 25, 2024. The outline is Section 10.1 on PDF p.68, printed p.67. The pinout is Figure 1a and the Section 3.3 table on PDF p.6, printed p.5. Winbond gives no land pattern, so this one is DERIVED to IPC-7351B nominal and is unverified.

The pads are 1.60 by 0.55 on a 1.27 pitch with centres 3.60 either side of the package centre. Z is 8.80, G is 5.60 and X is 0.55. Pin 1 is top left as in Figure 1a, while the Section 10.1 outline is drawn rotated. The smallest pad gap is 0.72.

Flags and unverified items.

* The outline table lists D, D1, E and E1 all as body sizes near 5.2 and cites JEDEC MS-012, which is the 150 mil SOIC. The body is taken as the larger 5.38 square and the table values are used as printed.
* The IQ suffix has the QE bit fixed to 1 at the factory, so pins 3 and 7 act as IO2 and IO3 and the write protect and hold functions are off.
* Figure 1a names pin 7 as hold or reset, but Section 4.6 says a dedicated reset pin exists only on the 16 pin SOIC and the BGA, and the HOLD/RST status bit in Figure 4c has no description. The pin name is kept exactly as Figure 1a prints it.
* The IPC fillet goals and tolerances were applied from memory and should be checked against the Altium wizard.

## RTL8211F-CG, REALTEK_QFN40_5X5_P040

Source is the Realtek RTL8211F datasheet revision 1.7 dated 28 December 2016, track ID JATR-8275-15. The outline is Section 11 on PDF p.68, printed p.61. The pinout is Figure 4 on printed p.6 and Tables 1 to 9 on printed p.7 to p.11. Realtek gives no land pattern, so this one is DERIVED to IPC-7351B nominal and is unverified.

The pads are 0.80 by 0.20 on a 0.4 pitch, centred 2.425 from the package centre. Z is 5.65, G is 4.05 and X is 0.20. The exposed pad 41 is the nominal 3.60 square, which leaves 0.225 between it and the signal pads. Realtek gives no stencil or via guidance, so the paste list is empty and the via array is a layout decision. Pin 1 is at the top of the left column, which matches the Section 11 drawing. Figure 4 shows the same pinout turned 90 degrees.

The strap column records the configuration function of each strap pin. These are RXD3 for PHYAD0, RXC for PHYAD1, RXCTL for PHYAD2, RXD2 for PLLOFF, RXD1 for TXDLY, RXD0 for RXDLY, LED0 for CFG_EXT, LED1 for CFG_LDO0 and LED2 for CFG_LDO1.

Flags and unverified items.

* The corner pads at each package corner are only 0.177 apart on the diagonal, which is the smallest gap in this footprint. Along a side the gap is 0.20.
* Realtek gives the body as 5.00 basic with no tolerance, so the calculation used zero body tolerance. A tolerance of 0.10 would lengthen the pads to 0.85 at the same centre.
* Every strap pin needs an external pull resistor according to Section 7.8, and Section 7.9 says the pins must not be tied straight to a rail. With only the internal pulls the PHY would come up at address 1 with a 2.5 V RGMII pad supply, so the straps must be set to match the FPGA bank voltage.
* Pin 30 is the 1.0 V switching regulator output on the RTL8211F-CG and needs a 2.2 or 4.7 uH inductor. The LDO_OUT name applies only to the RTL8211FD.
* The IPC fillet goals and tolerances were applied from memory, and the exposed pad land size is my choice.
