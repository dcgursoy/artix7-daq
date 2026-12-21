# Artix7_DAQ power tree

Phase 2, December 20, 2026, updated December 21, 2026 for the ADC DRVDD regulator, the bank 34 move and the +3V3, +1V8 and +1V35 feedback dividers. This document fixes every regulator, its feedback and enable network, the power good chain and the order the rails come up. The datasheet section behind each value is named next to it, and docs/design_log.md records why each choice was made. I decided the open questions on December 20 and 21, 2026, and section 9 records them.

## 1. Rails

| Net | Voltage | Made by | Fed from | Loads | Budget |
|---|---|---|---|---|---|
| VBUS | 4.75 to 5.5 V | J101 TYPE-C-31-M-12 | USB C source advertising 5 V at 3 A, a requirement printed on the silkscreen | U100 | 3.0 A |
| +5V0 | 5 V | U100 TPS259474LRPWR eFuse | VBUS | Four bucks and U106 | See section 8 |
| +1V0 | 1.004 V | U101 TPS62130ARGTR | +5V0 | FPGA VCCINT and VCCBRAM | 1.5 A |
| +1V8 | 1.800 V | U102 TPS62130ARGTR | +5V0 | FPGA VCCAUX, then filtered +1V8_VCCADC | 0.33 A |
| +3V3 | 3.307 V | U104 TPS62130ARGTR | +5V0 | FPGA VCCO 0 and 14, RTL8211F, FT2232H, W25Q128JV, 100 MHz oscillator, U105, U107, U108, U402 VIN, and up to 0.5 A for accessories on J301 | 1.85 A |
| +1V35 | 1.345 V | U103 TPS62130ARGTR | +5V0 | DDR3L VDD and VDDQ, FPGA VCCO 34 and 35, U402 VLDOIN | 1.15 A |
| VTT_DDR | 0.673 V | U402 TPS51200DRCR | +1V35 | DDR3L address and command termination | 0.5 A sink or source |
| VREF_DDR | 0.673 V | U402 REFOUT | +1V35 through the REFIN divider | DDR3L VREFCA and VREFDQ, and the VREF pins of banks 34 and 35 | 10 mA limit |
| +1V8_AVDD | 1.8 V | U105 TPS7A2018PDBVR | +3V3 | ADC AVDD | 0.13 A |
| +2V5 | 2.5 V | U107 TLV73325PDBVR | +3V3 | FPGA VCCO 15 | 0.1 A |
| +3V3_ANA | 3.3 V | U106 TPS7A2033PDBVR | +5V0 | Two THS4541-Q1, two LM7705, 125 MHz ADC clock | 0.1 A |
| -0V23_CH1 and -0V23_CH2 | minus 0.232 V | U504 and U505 LM7705MM/NOPB | +3V3_ANA | THS4541-Q1 negative supply, one each | 14 mA each |
| +1V8_DRVDD | 1.8 V | U108 TPS7A2018PDBVR | +3V3 | ADC DRVDD | 0.12 A |
| +1V8_VCCADC | 1.8 V | FB102 BLM18PG121SN1D low pass filter | +1V8 | FPGA VCCADC | A few mA |

## 1A. USB C input stage

The board is a 5 V only USB C sink with no Power Delivery negotiation. USB PD R3.3 Table 4.9 sets vSafe5V at 4.75 to 5.5 V. The Type-C Cable and Connector Specification Release 2.5 allows a further 500 mV of cable drop on VBUS (Section 4.4.1). It lets a sink draw 3.0 A only when the source advertises 3.0 A through a 10 kΩ Rp (Table 4-20).

| Part | Value | Source |
|---|---|---|
| J101 receptacle | Korean Hroparts TYPE-C-31-M-12 (C165948), 16 pin, rated 5 A and 20 V | HRO drawing rev A note 4 |
| CC1 and CC2 | One 5.1 kΩ 1 percent resistor each to GND, in 0603 so a 20 V short on the neighboring VBUS pin stays within its power rating | Type-C R2.5 Table 4-28 |
| D101 VBUS TVS | TVS2200DRVR (C523793) footprint, with a 22 V standoff and 27.7 V maximum clamp at 24 A. It is fitted if JLCPCB has stock at ordering and left empty otherwise, with the eFuse's 28 V rating and the input capacitors as the remaining protection (decided Dec 20, 2026) | TVS2200 SLVSED5C, TPS25947 Section 8.3.1 |
| U100 input capacitors | 1 µF 50 V X7R and 0.1 µF at IN, keeping VBUS capacitance under the 10 µF the Type-C spec allows | TPS25947 Section 8.3.1, Type-C R2.5 Table 4-3 |
| U100 eFuse | TPS259474LRPWR (C2864845). Input 2.7 to 23 V, 28 V absolute maximum, 45 mΩ maximum on resistance, reverse current blocking, latches off after an overcurrent trip | SLVSFC9C Tables 6.1, 6.3 and 6.5, Section 7.3.7 |
| EN/UVLO | 470 kΩ pullup to IN, at least the 350 kΩ the datasheet asks for above 5 V | SLVSFC9C Table 6.3 note 2 |
| OVLO divider | 402 kΩ over 100 kΩ, 1 percent. The supply is cut off at 6.02 V typical (5.84 to 6.24 V worst case) and reconnects at 5.47 V typical (5.32 to 5.69 V). vSafe5V reaches 5.5 V, so the earlier 5.69 V setting could keep the board off after a plug in transient until it was unplugged. I chose 402 kΩ on December 21, 2026. In an overvoltage fault U106 can see up to 6.24 V, above its 6.0 V recommendation and below its 6.5 V absolute maximum | SLVSFC9C Equation 2, Table 6.5, SBVS338H Sections 5.1 and 5.3 |
| ILM resistor | 1.10 kΩ 1 percent, giving 3.03 A typical. The 1.65 kΩ row of Table 6.5 (1.800, 2.028 and 2.200 A) spreads minus 11.2 to plus 8.5 percent, which with the 1 percent resistor gives 2.66 to 3.32 A here | SLVSFC9C Equation 5, Table 6.5 |
| dVdt capacitor | 3.3 nF 50 V. The output rises at about 0.6 V/ms, so 100 µF on +5V0 draws about 61 mA of inrush and the rail settles in about 8 ms | SLVSFC9C Equations 3 and 4 |
| PG | Drives U101 EN through a 100 kΩ pullup to +5V0 and 100 kΩ to GND, so the pin stays at or below its 5 V recommended maximum | SLVSFC9C Table 6.3 |
| PGTH | 100 kΩ over 47 kΩ from OUT, so PG asserts at 3.75 V (Phase 4) | SLVSFC9C Equation 16 |
| ITIMER | 2.2 nF, about 1.8 ms of overcurrent blanking (Phase 4) | SLVSFC9C Equation 18 |
| +5V0 bulk | Two 22 µF 25 V X5R 0805 (Phase 4) | See docs/sheet_specs/01_Power.md |
| USB data | D+ and D− pass through a TPD2E2U06DRLR (C1972959, 1.5 pF typical) at the connector on their way to the FT2232H | SLLSEG9C |

Holding U101 until the eFuse reports power good keeps the buck start up current out of the eFuse's soft start.

## 2. Buck converters, four TPS62130ARGTR

All four use the TI 1 V reference circuit, SLVSAG7F Figure 9-49 (PDF page 27), with only the feedback divider changed.

| Part | Value | Source |
|---|---|---|
| PVIN capacitor | 10 µF ceramic, X5R or X7R | Section 9.2.2.2.2.2 and Figure 9-49 |
| AVIN capacitor | 0.1 µF to AGND | Section 9.2.2.2.2.2 |
| Inductor | Coilcraft XGL4030-222MEC (C6616463), 2.2 µH plus or minus 20 percent, 15 mΩ maximum DCR, saturation 3.1 A at 10 percent drop and 7.0 A at 30 percent drop | Table 9-2 standard value, Figure 9-49, Coilcraft Doc 1575-1 |
| Output capacitor | 22 µF ceramic, X5R or X7R | Section 9.2.2.2.2.1 and Figure 9-49 |
| SS/TR capacitor | 3.3 nF, giving a 1.65 ms ramp | Equation 10 and Figure 9-49 |
| PG pullup | 100 kΩ | Table 9-1 and Figure 9-49 |
| FSW | Tied to GND, 2.5 MHz | Section 8.3.5 |
| DEF | Tied to GND, nominal output | Section 8.3.4 |

The output capacitance on each rail, including all downstream decoupling, must stay inside the 10 to 200 µF range that Table 9-2 (PDF page 14) marks as proven for 2.2 µH. The FPGA share comes from UG483 v1.14 Table 2-2 (PDF page 15), which has an exact row for the XC7A35T in FTG256. One 47 µF covers up to four VCCO banks at the same voltage, per the note to that table.

| Rail | Capacitance on the rail | Nominal total |
|---|---|---|
| +1V0 | 22 µF converter output. VCCINT takes 100 µF, two 4.7 µF and three 0.47 µF. VCCBRAM takes 47 µF and 0.47 µF | About 180 µF, inside 200 µF |
| +1V8 | 22 µF converter output. VCCAUX takes 47 µF, two 4.7 µF and three 0.47 µF. Plus the VCCADC filter in section 6 | About 80 µF |
| +3V3 | 22 µF converter output. One 47 µF for bank 14 and one for bank 0, since UG483 Table 2-2 gives bank 0 its own column, and two 4.7 µF and four 0.47 µF for bank 14. Plus the PHY, FT2232H, flash, 4.7 µF at U402 VIN and 1 µF at each LDO input | About 170 µF including the PHY's and FT2232H's supply capacitors, inside 200 µF |
| +1V35 | 22 µF converter output. One 47 µF shared by banks 34 and 35, and two 4.7 µF and four 0.47 µF for each of them. Two 10 µF at U402 VLDOIN. Two 10 µF and twelve small capacitors at the DDR3L | About 137 µF, 164 µF with every part 20 percent high |

UG483 (PDF page 14) assumes AC ripple of up to 2 percent on VCCINT after a 1 percent DC tolerance. Here the worst case of +1V0 in PWM leaves 1.9 percent to the upper edge of the 5 percent window and 3.1 percent to the lower edge for ripple and transients. In power save, which U101 enters only below about 0.1 A, 0.9 percent remains at the upper edge.

| Designator | Rail | R1 top | R2 bottom | Nominal | Worst case in PWM | Worst case in power save | Allowed window | Peak inductor current with 20 percent margin |
|---|---|---|---|---|---|---|---|---|
| U101 | +1V0 | 51 kΩ | 200 kΩ | 1.004 V | 0.981 to 1.031 V | 0.977 to 1.041 V | 0.95 to 1.05 V, DS181 Table 2 | 1.92 A |
| U102 | +1V8 | 15 kΩ | 12 kΩ | 1.800 V | 1.748 to 1.854 V | 1.739 to 1.873 V | 1.71 to 1.89 V, DS181 Table 2 VCCAUX | 0.56 A |
| U104 | +3V3 | 47 kΩ | 15 kΩ | 3.307 V | 3.195 to 3.422 V | 3.182 to 3.456 V | 2.97 V (FT2232H Table 5.2, RTL8211F Table 55) to 3.465 V (DS181 Table 2), also under the RTL8211F's 3.6 V absolute maximum (Table 54) | 2.40 A |
| U103 | +1V35 | 15 kΩ | 22 kΩ | 1.345 V | 1.310 to 1.382 V | 1.304 to 1.396 V | 1.283 to 1.425 V DC, Micron 4Gb DDR3L Rev. P Table 23 and its note 3, and at most 1.417 V for VCCO 34 and 35, DS181 Table 2 note 5 | 1.52 A |

R1 follows Equation 6, R1 = R2 × (VOUT / 0.8 V minus 1), with every R2 below the 400 kΩ limit in Section 9.2.2.1. The 1.0 V divider is the one TI shows in Figure 9-49. All six values are E24 and 1 percent. The worst case uses the feedback ranges over junction temperature in Table 7.5, which are 785.6 to 814.4 mV in PWM and 781.6 to 822.4 mV in power save. It adds 1 percent resistors, the FB leakage of up to 100 nA through R1 (Table 7.5) and, in PWM, the 0.05 percent per amp load regulation. It leaves out output ripple, which stays small with 22 µF and 2.5 MHz switching.

Phase 2 had left out the FB leakage and used 470 kΩ over 150 kΩ for +3V3 and 200 kΩ over 160 kΩ for +1V8. The leakage adds 47 mV through 470 kΩ and 20 mV through 200 kΩ. In power save +3V3 could then reach 3.50 V against its 3.465 V limit, and +1V8 1.891 V against 1.89 V. On December 21, 2026 the dividers became 47 kΩ over 15 kΩ and 15 kΩ over 12 kΩ. The ratios are the same, the leakage adds less than 5 mV, and the dividers draw 53 µA and 67 µA. +1V0 stays inside its window with the leakage, so its divider did not change.

The +1V35 divider changed the same day. With 110 kΩ over 160 kΩ the leakage took the rail to 1.410 V in power save, only 7 mV under the 1.417 V limit of VCCO 34 and 35. With 15 kΩ over 22 kΩ the nominal falls by 4.5 mV, the leakage adds 1.5 mV instead of 11 mV, and about 21 mV remains at each end of the window. 11 kΩ over 16 kΩ would keep the 1.350 V ratio, but both are JLCPCB Extended parts, while 15 kΩ (C25756) and 22 kΩ (C25768) are Basic.

The peak current uses Equations 7 and 8 with the inductance 20 percent low and the 5.5 V vSafe5V maximum as the input. On the 1.0 V rail the 80 ns minimum on time from Section 8.4.2 lowers the switching frequency to about 2.28 MHz at 5.5 V in, and that lower frequency is in the figure.

The largest operating peak is 2.40 A on +3V3, below the inductor's 3.1 A rating at a 10 percent drop. In an overload the converter's own limit takes over at 3.6 to 4.9 A (Table 7.5), and the XGL4030 still holds 70 percent of its inductance at 7.0 A. Coilcraft's TI example part, the XFL4020-222, saturates at 3.7 A for a 30 percent drop, below that limit, which is why the taller XGL4030 was chosen. The XGL4030 is 3.1 mm tall and costs about $5.52 each at JLCPCB, with 3,784 in stock. No 2.2 µH power inductor is a JLCPCB Basic or Preferred part.

## 3. Linear regulators

| Designator | Part | Input | Output | Capacitors | Dissipation and temperature rise | Source |
|---|---|---|---|---|---|---|
| U105 | TPS7A2018PDBVR | +3V3 | +1V8_AVDD | 1 µF in, 1 µF out, plus the ADC's 0.1 µF per supply pin | (3.422 minus 1.8 V) × 0.13 A is 0.21 W, about 39 °C at 187.1 °C/W | SBVS338H Sections 5.3 and 5.4, SBAS533E Section 9.3.3 |
| U106 | TPS7A2033PDBVR | +5V0 | +3V3_ANA | 1 µF in, 1 µF out, plus the local amplifier and oscillator capacitors in section 5 | (5.5 minus 3.3 V) × 0.1 A is 0.22 W, about 41 °C | SBVS338H Sections 5.3 and 5.4 |
| U108 | TPS7A2018PDBVR | +3V3 | +1V8_DRVDD | 1 µF in, 1 µF out, plus the ADC's 0.1 µF per DRVDD pin | (3.422 minus 1.8 V) × 0.12 A is 0.19 W, about 36 °C at 187.1 °C/W | SBVS338H Sections 5.3 and 5.4, SBAS533E Section 9.3.3 |
| U107 | TLV73325PDBVR | +3V3 | +2V5 | 1 µF in, plus the bank 15 decoupling of 47 µF, two 4.7 µF and four 0.47 µF as its output capacitance | (3.422 minus 2.5 V) × 0.1 A is 0.09 W, about 21 °C at 228.4 °C/W | SBVS235C Sections 6.4, 6.5 and 8.1.1 |

TPS7A20 needs at least 0.47 µF of effective input capacitance and between 0.47 and 200 µF of effective output capacitance (SBVS338H Section 5.3, notes 2 and 3). The P suffix adds active output discharge when EN goes low (Section 6.3.7). The 1.8 V output sits 1.35 V below its 3.3 V input at worst, far above the 205 mV maximum dropout for the SOT-23 package in Section 5.5. The 3.3 V analog output from 5 V has 1.45 V of headroom at a 4.75 V input against a 145 mV maximum dropout.

U107 was the LP5907MFX-2.5/NOPB in Phase 1, but SNVS798Q (Recommended Operating Conditions, PDF page 6) allows at most 10 µF on its output. UG483 Table 2-2 puts about 58 µF on bank 15, so the LP5907 cannot drive it. The TLV73325PDBVR (C882825, 3,261 in stock) is stable with or without output capacitors and recommends at most 100 µF (SBVS235C Section 8.1.1, PDF page 16). It holds 1.4 percent over temperature, its dropout is at most 290 mV at 300 mA against about 0.7 V of headroom (Section 6.5), and its P version discharges the output when disabled (Section 7.3.1).

Its current limit folds back during start up, and Section 7.3.3 warns that a constant current load during start up can keep it from reaching full voltage. The short circuit current is about 140 mA (Section 6.5). DS181 Table 6 asks each VCCO bank for only its quiescent current plus 40 mA at power on, well below that. Charging the 58 µF at the folded back limit takes about 1 ms.

U108 replaced the filtered 1.8 V buck as the DRVDD source on December 21, 2026. SBAS533E Table 7.8 (PDF page 18) gives no output current limit for the ADC's LVDS outputs. With DRVDD on the 1.8 V buck, those outputs could drive the unpowered bank 15 for about 2 ms at power up and for longer at power down. DS181 Table 2 note 8 allows up to 10 mA per pin and 200 mA per bank into an unpowered bank, but nothing proved the ADC stays under that. U108 shares its enable with U107, so DRVDD and VCCO 15 now rise and fall together, and the ferrite pi filter on DRVDD is gone.

## 4. DDR3L termination, U402 TPS51200DRCR

Values follow SLUS812E Figure 7-1 and Table 7-1 (PDF page 17), with VDDQ at 1.35 V instead of 1.5 V.

| Pin | Connection | Source |
|---|---|---|
| REFIN | Divider of two 499 Ω 0.1 percent resistors from +1V35 to GND, giving 0.673 V, with 22 nF to GND | Changed from Figure 7-1 for VREF accuracy, see below |
| VIN | +3V3 with 4.7 µF | Section 7.2.2.1 asks for 1 to 4.7 µF, Table 7-1 uses 4.7 µF |
| VLDOIN | +1V35 with two 10 µF | Section 7.2.2.2 |
| VO | VTT_DDR with three 10 µF at the regulator, more than the 20 µF minimum | Section 7.2.2.3 |
| VTT island | One 1 µF per four termination resistors and one 100 µF per 25, spread among the resistors | UG586 v4.2 Termination, PDF page 175, and Appendix A item 12 |
| VOSNS | VTT_DDR at the termination resistors through its own net, with a 0 Ω resistor at the island end and an unfitted capacitor at the pin | Section 4 pin functions, Section 7.2.2.3 and Figure 7-10 |
| REFOUT | VREF_DDR with 0.1 µF. The total capacitance on REFOUT, including the DDR3L VREF pins and bank 35 VREF pins, must stay under 0.47 µF | Section 4 pin functions |
| EN | U103 PG, which is pulled up to +3V3 because EN must stay at or below 3.5 V | Section 5.3 |
| PGOOD | 10 kΩ pullup to +3V3, routed to an FPGA input. 100 kΩ, as in Table 7-1, could sit below the LVCMOS33 threshold with 15 µA of FPGA leakage | Section 6.3.6 |

The REFIN divider is the one place this design departs from TI's example. Micron's 4Gb DDR3L datasheet (Rev. P, Table 24, PDF page 49) holds VREFCA and VREFDQ to 0.49 to 0.51 times VDD, which is plus or minus 13.45 mV at the 1.345 V nominal. Three errors stack up against that limit.

- REFOUT may sit 12 mV from REFIN (SLUS812E Table 5.5, PDF page 6).
- A divider of equal resistors with tolerance t moves REFIN by 0.673 V times t.
- The REFIN input current of up to 1 µA (Table 5.5, PDF page 5) flows through the divider's source resistance.

TI's 10 kΩ 1 percent pair could add 6.73 mV plus 5 mV, about 24 mV in all. Two 499 Ω 0.1 percent resistors add 0.67 mV plus 0.25 mV, 12.92 mV in all, which leaves 0.53 mV at the nominal rail. The window shrinks with the rail faster than the errors do. At the 1.304 V worst case the window is 13.04 mV and the stack 12.90 mV, so 0.14 mV remains. An earlier 1.00 kΩ pair would have been 0.11 mV over there. The pair draws 1.35 mA from +1V35. The REFIN capacitor rises from 1000 pF to 22 nF, which puts the filter corner at 29 kHz, close to TI's 32 kHz, with the lower source resistance.

The VREF pins of banks 34 and 35 also take VREF_DDR. UG586 (VREF, PDF page 173) asks for a VREF that tracks VDD/2 at a speed grade's maximum data rate, and DS181 Table 16 (PDF page 15) shows 667 Mb/s is the DDR3L maximum for a -1 part with the 4:1 controller. Its note 1 says VREF tracking is required. UG483 (PDF page 36) asks for 0.022 to 0.47 µF at each VREF pin. The package file gives three VREF pins, one in bank 34 byte group T0 and two in bank 35 (T0 and T3). With 0.1 µF on REFOUT, 22 nF at each of the three FPGA VREF pins and 0.1 µF at each of the two DDR3L VREF pins, the total is 0.37 µF nominal and 0.40 µF with every part 10 percent high, under the 0.47 µF REFOUT limit. 47 nF per pin would reach 0.49 µF in that worst case.

The terminations set the VTT load. UG586 (PDF page 175) puts address, bank address, RAS, CAS, WE, CS, CKE and ODT on pullups to VTT, and accepts 50 Ω below 1333 Mb/s. A 4 Gb x16 part uses 15 address and 3 bank address lines, so 24 resistors in all. Each draws at most 0.673 V over 50 Ω, 13.5 mA, if the FPGA driver had no resistance. That bounds VTT at about 0.32 A of sink or source current, inside the 0.5 A budget and far below the 3 A minimum current limit of Table 5.5. The same 24 resistors call for six 1 µF and one 100 µF on the VTT island.

REFOUT follows REFIN whatever the state of EN, and VO tracks REFOUT once REFIN passes 0.39 V (Section 6). So VREF_DDR follows half of VDDQ while +1V35 ramps, and VTT_DDR turns on when U103 reports power good. Sourcing or sinking 0.5 A across 0.673 V dissipates 0.34 W, about 28 °C at the 84.6 °C/W in Section 5.4.

## 5. Analog front end supplies

+3V3_ANA feeds the THS4541-Q1 positive supplies with one 0.1 µF capacitor at each amplifier and a shared 2.2 µF nearby (SLOS930C Section 8.1.1, PDF page 33).

Each LM7705 uses the capacitors it is characterized with in SNVS420D Section 6.5. That means 5 µF flying, 22 µF reservoir and 22 µF output, all low ESR, plus 100 nF on the output for noise (Section 10.1). The nearest standard flying capacitor is 4.7 µF, which sits inside a 10 percent tolerance of 5 µF. SD is tied to GND, since a low SD keeps the part on (Section 4 pin functions). The VDD pin gets 10 µF and 0.1 µF, as SNVS420D Figure 36 (PDF page 19) shows and Section 9 asks for. Phase 2 had missed the figure.

The 125 MHz oscillator runs from +3V3_ANA with 0.1 µF at its supply pin and the 10 µF its test circuit shows (YSO230LR datasheet PDF pages 2 and 3). Its OE pin is tied high.

## 5A. RTL8211F internal 1.0 V regulator

The RTL8211F-CG makes its own 1.0 V core supply with an internal switching regulator, which cannot be turned off. REG_OUT (pin 30) feeds only DVDD10 and AVDD10 through an external inductor (Rev. 1.7 Table 8 and Section 9.1). Rev. 1.7 gives only the inductor value, 2.2 or 4.7 µH. Its capacitor values and inductor rating come from the older Rev. 1.1 draft of the same datasheet, Section 9.1 and Figure 10 (PDF page 53). That draft is the copy Radxa and Pine64 host publicly.

| Part | Value | Source |
|---|---|---|
| L701 | The same XGL4030-222MEC as the bucks. Rev. 1.1 Table 50 asks for at least 600 mA and DCR under 0.8 Ω | Rev. 1.1 Section 9.1.2 |
| REG_OUT output | 4.7 µF and 0.1 µF X5R within 200 mil of the inductor, and a REG_OUT trace wider than 60 mil | Rev. 1.1 Figure 10 and Section 9.1.3 |
| DVDD33 input | 4.7 µF and 0.1 µF within 200 mil of pin 29 | Rev. 1.1 Section 9.1.1 |

Rev. 1.1 Section 9.1.4 measured 101 mA into the regulator from 3.3 V during gigabit traffic. That figure is not in Rev. 1.7. Six third party boards that use this PHY all fit 4.7 µF and 0.1 µF after the inductor, which agrees with Figure 10.

## 6. Ferrite filtered rails

FB102 and FB103 are the Murata BLM18PG121SN1D (C14709), a JLCPCB Basic part. Murata reference specification JENF243A-0003AJ-01 (P.1/12) rates it at 120 Ω plus or minus 25 percent at 100 MHz, 2 A at 85 °C and 0.05 Ω maximum DCR. The DRVDD pi filter with FB101 is gone, because U108 now makes DRVDD.

+1V8_VCCADC follows UG480 v1.11. VCCADC ties to the 1.8 V VCCAUX supply through a low pass filter and is never left unconnected, even when the XADC is unused (Table 1-1). The filter keeps noise on the reference output to 1 LSB, 250 µV, or less (Analog Power Supply and Ground section). Here that filter is FB102 with a 470 nF and a 100 nF capacitor at the balls, as Figure 6-1 shows. Checked against Murata's SPICE model of the bead (docs/sheet_specs/ferrite_filters.md), those values alone peak by about 20 dB near 165 kHz, so 0.56 Ω in series with 10 µF sits across +1V8_VCCADC and GNDADC. That holds the peak to 1.6 dB and leaves the attenuation at 2 MHz unchanged. The XADC only monitors on-chip temperature and supplies, so VREFP and VREFN tie to GNDADC to select the on-chip reference. GNDADC returns to ground through a third bead, FB103, the same part, as UG480 suggests for this low cost case. VP_0 and VN_0 go to GND.

## 7. Power good chain and order

```
 U100 PG ─▶ U101 EN ─▶ +1V0 ─ PG ─▶ U102 EN ─▶ +1V8 ─ PG ─▶ U109 ─▶ U104 EN ─▶ +3V3 ─ PG ─┬▶ U103 EN ─▶ +1V35 ─ PG ─▶ U402 EN ─▶ VTT_DDR
                                                                                          ├▶ U105 EN ─▶ +1V8_AVDD
                                                                                          ├▶ U108 EN ─▶ +1V8_DRVDD
                                                                                          ├▶ U106 EN ─▶ +3V3_ANA ─▶ LM7705s, drivers, ADC clock
                                                                                          └▶ U107 EN ─▶ +2V5
```

| Step | Rail | Enabled by | PG pullup |
|---|---|---|---|
| 0 | +5V0 | U100 soft start once VBUS is present | U100 PG through 100 kΩ to +5V0 and 100 kΩ to GND |
| 1 | +1V0 | U100 PG | 100 kΩ to +5V0 |
| 2 | +1V8 | U101 PG | 100 kΩ to +5V0 |
| 3 | +3V3 | U109, 0.21 to 0.83 s after U102 PG | 100 kΩ to +3V3 |
| 4 | +1V35, +1V8_AVDD, +1V8_DRVDD, +3V3_ANA, +2V5 | U104 PG | U103 PG 100 kΩ to +3V3 |
| 5 | VTT_DDR | U103 PG | U402 PGOOD 10 kΩ to +3V3 |

This order meets DS181 (Power On/Off Power Supply Sequencing, PDF page 8). VCCINT and VCCBRAM share +1V0 as note 3 of Table 2 asks, then VCCAUX follows, and the VCCO rails come last. Each converter waits about 50 µs after EN and ramps in 1.65 ms (Section 8.3.2 and Equation 10), inside the 0.2 to 50 ms window of DS181 Table 7. The converters need about 7 ms in all, and the delay of U109 before +3V3 makes the whole chain about half a second. During that time VCCINT and VCCAUX are up and VCCO is off, which is the order DS181 recommends. PG rises once a rail passes 92 to 98 percent of its value (Table 7.5).

Every enable pin sees a voltage it is rated for. TPS62130A EN is rated to VIN plus 0.3 V (Section 7.1), and the rail it sees is at most 5 V. U103 EN is pulled up to +3V3 and not to its own input. After a normal unplug +5V0 falls more slowly than +3V3, so the limit holds. If an accessory on J301 feeds +3V3 while the board is unpowered, EN can sit above that limit, and R143 (100 kΩ) then holds the current into the pin to about 33 µA. TPS7A20 EN accepts 0 to 6.0 V (Section 5.3). TLV73325 EN must stay at or below its input plus 0.3 V (SBVS235C Section 6.1), and U104 PG is pulled up to +3V3, which is that input. TPS51200 EN accepts up to 3.5 V (Section 5.3), so U103 PG is pulled to +3V3.

The A version holds PG low while its converter is off or in UVLO (Section 8.3.3), so no later rail can start early.

The bucks easily cover the FPGA power on currents. DS181 Table 6 asks VCCINT for its quiescent current plus 120 mA and VCCAUX for its quiescent current plus 40 mA. That is well under the 1.6 A current limit that TPS62130 Section 8.3.2 applies while the output is below 0.5 V.

At power down the eFuse's PG falls first, when +5V0 passes 3.3 to 3.5 V (PGTH falling threshold, SLVSFC9C Table 6.5). That disables U101, and the TPS62130A power good outputs then disable U102, U104 and everything after U104 within microseconds. So all rails switch off nearly together and decay with their loads. DS181 only recommends the reverse order, and VCCO cannot exceed VCCAUX by 2.625 V for anywhere near the 300 ms it allows (DS181 Table 7). The P versions of the TPS7A20 and the TLV733 actively discharge their outputs, so the ADC clock on +3V3_ANA, ADC AVDD and DRVDD switch off together. +3V3_ANA holds more charge than AVDD and falls about 0.3 ms later, so the amplifiers take their enable from AVDD and stop driving the ADC with it (ADC_AFE sheet). SBAS533E Section 7.1 note 2 asks for the clock to be off when AVDD is off. Two parts help the decay. A Schottky from +2V5 to +3V3 beside U107 keeps the 60 µF on +2V5 from discharging backward through U107 when +3V3 falls first (SBVS235C Section 7.3.3), and the bleed pair R144 and R146, 100 Ω together, empties +3V3 in under 0.1 s for the RTL8211F, which needs its supplies at 0 V for at least 100 ms between power cycles (Rev. 1.7 Table 53 note 2).

The DDR3L follows Condition A of Micron's power up sequence (4Gb DDR3L Rev. P, Initialization, PDF page 135).

- VDD and VDDQ come from the single converter U103, as Condition A allows.
- They reach their minimum within the 200 ms tVDDPR limit, since the ramp is 1.65 ms.
- VREFCA and VREFDQ track half of VDD through the REFIN divider.
- VTT turns on only after U103 reports power good, so it never leads VDD (tVTD of 0 or more) and stays at 0.673 V, below the 0.95 V limit.
- Micron asks for RESET# to sit below 0.2 times VDDQ while power ramps and to stay low for at least 200 µs after power is stable. The FPGA's MIG controller drives RESET#, but its pin floats until configuration ends. So RESET# gets the 4.7 kΩ pulldown to GND that UG586 asks for (PDF page 177).

The RTL8211F requirements come from its datasheet Rev. 1.7 (Table 53, PDF page 60, and Section 7.17).

- Its 3.3 V supply must rise in 0.5 to 100 ms, and a rise faster than 0.1 ms can damage its regulator. The 1.65 ms ramp of +3V3 meets this.
- Its RGMII pad supply DVDD_RG is on the same +3V3 rail, so it is ready within the 0 to 5 ms window (Rt6).
- PHYRSTB has an internal pullup and must be held low for at least 10 ms. The FPGA drives it from bank 14, but the pin floats until configuration ends, so PHYRSTB also needs a pulldown in the Ethernet sheet. After release the registers may be accessed only at the point T2, which the PHY signals on PHY_INT_N (Table 53 note 6). A fixed wait of 72 ms is too short, because that figure leaves out the 1.0 V rise time (Section 7.17, PDF page 37) and the Rt5 window of up to 100 ms.
- The datasheet asks for a 3.3 V source able to supply 1 A (Section 7.16). U104 is a 3 A converter, and its XGL4030 inductor keeps at least 70 percent of its inductance up to 7.0 A, above the converter's own 3.6 to 4.9 A current limit.

## 8. Budget against the USB input

| Rail | Load budget | Output power | Basis |
|---|---|---|---|
| +1V0 | 1.5 A | 1.51 W | Architecture estimate, to be replaced by an AMD Power Estimator run. DS181 Table 6 power on minimum is the quiescent current plus 120 mA |
| +1V8 | 0.33 A | 0.59 W | 0.3 A VCCAUX estimate and VCCADC (25 mA maximum, DS181) |
| +3V3 | 1.85 A | 6.12 W | 1.0 A for VCCO 0 and 14, the PHY, FT2232H, flash, 100 MHz oscillator and the 35 mA bleed pair, 0.5 A for accessories on J301 (docs/sheet_specs/03_FPGA_Banks.md calculation 7), plus 0.13 A into U105, 0.12 A into U108, 0.1 A into U107 and 1 mA into U402 VIN (SLUS812E Table 5.5). FT2232H draws 70 mA core (Table 5.2) and up to 60 mA PHY (Table 5.4) |
| +1V35 | 1.15 A | 1.55 W | DDR3L up to 156 mA (Micron Table 22, PDF page 46, x16 IDD5B in the -1600 and -1866 columns, with 160 mA at -2133), VCCO 34 and 35, and the 0.5 A VTT budget that U402 draws from VLDOIN |
| +3V3_ANA | 0.1 A | 0.5 W drawn from +5V0 | Two drivers at about 16 mA, two LM7705 at about 14 mA, inside the 20 mA SNVS420D Table 6.5 covers, and the oscillator at 40 mA maximum. That is about 100 mA at full scale (docs/sheet_specs/05_ADC_AFE.md calculation 8). The 11 mA in SLOS930C Table 6.5 is only the quiescent current. The budget has nothing to spare, but U106 is rated for 300 mA |

The four bucks deliver about 9.8 W, or 8.1 W without accessories on J301, and U106 draws about 0.5 W from +5V0. A USB C source advertising 3 A gives 15 W at its connector, but two limits apply at the board. The Type-C cable may drop 500 mV on VBUS and 250 mV on ground (R2.5 Section 4.4.1), so U100 may see 4.0 V, and the eFuse can trip from 2.66 A (Table 6.5 tolerance with the 1 percent resistor). At 4.0 V the converters need about 82 percent average efficiency to stay under that trip without accessories. With the 0.5 A on J301 they would need 98 percent, so that load needs about 4.5 V at U100. At 5 V the margin is about 13 percent with accessories and 27 percent without them, assuming 88 percent average efficiency. The RTL8211F datasheet gives no 1000BASE-T current, so its share of the 1.0 A on +3V3 is an estimate. Measure the input current at bring up.

## 9. Open items

1. Decided. D101 keeps the TVS2200 footprint and is fitted only if JLCPCB has stock at ordering.
2. Decided. The board documents that it needs a 5 V 3 A USB C source, on the silkscreen and in the docs, and does not sense CC.
3. Decided. One 100 MHz LVDS oscillator, the YXC OB2EL89CLIB112YLC-100M (C27636948), enters a bank 35 clock pair, AC coupled and biased as UG586 Figure 65 shows. It clocks MIG and the logic, and DDR3L runs at 650 Mb/s. It runs from +3V3 and draws at most 40 mA (YSO230LR datasheet, PDF page 1), inside the +3V3 budget. Bank 34 now holds a DDR3L data byte, so its VCCO and its decoupling moved from +3V3 to +1V35 on December 21, 2026.
4. The AMD Power Estimator run for VCCINT once the logic is sketched.
5. Decided on December 21, 2026. The ADC's DRVDD comes from its own TPS7A2018 (U108), enabled together with the 2.5 V LDO.
6. Done in Phase 4 on December 21, 2026. The decoupling of the PHY's other supplies, the FT2232H's LC filtered VPLL and VPHY, and the DDR3L is on their schematic sheets.
