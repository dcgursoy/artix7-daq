# Sheet 01 Power

Phase 4, December 21, 2026. Generator `tools/schgen/sheet_01_power.py`, drawn into `01_Power.SchDoc`.

## Purpose

The sheet takes 5 V from the USB C receptacle through the eFuse and makes every board rail except VTT_DDR and VREF_DDR (DDR3L sheet) and the two minus 0.23 V amplifier rails (ADC_AFE sheet). Almost every value is fixed in docs/power_tree.md, which names the datasheet section behind it. This record lists what the sheet adds or settles beyond that document.

## Parts

| Designator | Part | Value or function | Source |
|---|---|---|---|
| J101 | TYPE-C-31-M-12 (C165948) | USB C receptacle | power_tree.md 1A |
| R101, R102 | 5.1 kΩ 1 % 0603 | CC1 and CC2 Rd | Type-C R2.5 Table 4-28 |
| C101, C102 | 1 µF 50 V X7R 0805, 100 nF 50 V 0603 | VBUS input capacitors, under 10 µF | TPS25947 Section 8.3.1, Type-C R2.5 Table 4-3 |
| D101 | TVS2200DRVR (C523793) | VBUS TVS, fitted only if in stock at ordering | power_tree.md 1A, decision of Dec 20 2026 |
| U100 | TPS259474LRPWR (C2864845) | eFuse | power_tree.md 1A |
| R103 | 470 kΩ | EN/UVLO pullup to VBUS | SLVSFC9C Table 6.3 note 2 |
| R104, R105 | 402 kΩ, 100 kΩ | OVLO divider, 6.02 V | SLVSFC9C Equation 2 |
| R106 | 1.10 kΩ | ILM, 3.03 A | SLVSFC9C Equation 5 |
| C103 | 3.3 nF 50 V | dVdt, 0.6 V/ms | SLVSFC9C Equations 3 and 4 |
| C104 | 2.2 nF 50 V | ITIMER, about 1.8 ms blanking | SLVSFC9C Equation 18, new here |
| R109, R110 | 100 kΩ, 47 kΩ | PGTH divider from OUT, PG at 3.75 V | SLVSFC9C Equation 16, new here |
| R107, R108 | 100 kΩ, 100 kΩ | eFuse PG pullup and divider into U101 EN | power_tree.md 1A |
| C105, C106 | 22 µF 25 V X5R 0805 | +5V0 bulk | new here |
| U101 to U104 | TPS62130ARGTR (C337502) | 1.0 V, 1.8 V, 1.35 V, 3.3 V bucks | power_tree.md 2 |
| L101 to L104 | XGL4030-222MEC (C6616463) | 2.2 µH | power_tree.md 2 |
| C1n1, C1n2, C1n3, C1n4 | 10 µF 25 V 0805, 100 nF, 3.3 nF, 22 µF 25 V 0805 | PVIN, AVIN, SS/TR, output | SLVSAG7F Figure 9-49 |
| R1n1, R1n2 | see the divider table in power_tree.md 2 | feedback divider | SLVSAG7F Equation 6 |
| R1n3 | 100 kΩ | PG pullup | SLVSAG7F Table 9-1 |
| U105, U106 | TPS7A2018PDBVR, TPS7A2033PDBVR | +1V8_AVDD, +3V3_ANA | power_tree.md 3 |
| U107 | TLV73325PDBVR | +2V5 for VCCO 15 | power_tree.md 3 |
| U108 | TPS7A2018PDBVR | +1V8_DRVDD for the ADC, decided Dec 21 2026 | power_tree.md 3 |
| C151 to C157 | 1 µF 50 V X7R 0805 | LDO inputs and the TPS7A20 outputs | SBVS338H Section 5.3, SBVS235C Section 8.1.1 |
| FB102, FB103 | BLM18PG121SN1D (C14709) | VCCADC filter, GNDADC return | power_tree.md 6 |
| R161, C161 | 0.56 Ω and 10 µF 25 V X5R 0805 | damping across VCCADC and GNDADC | docs/sheet_specs/ferrite_filters.md |
| D102 | B5819W SL (C8598) | reverse current path from +2V5 to +3V3 | SBVS235C Section 7.3.3 |
| C158, R144 | 1 µF, 1 kΩ | U107 output, +3V3 bleed | SBVS235C pin table, Realtek Rev 1.7 Table 53 |
| TP101 to TP111 | 1.0 mm test pads | every rail and GND | bring up |

## Decisions made on this sheet

**eFuse power good threshold.** Phase 2 did not cover the PGTH pin. PG asserts only when PGTH is above 1.20 V (SLVSFC9C Section 7.3.11 and Table 6.5), so PGTH needs a divider. TI's Equation 16 gives the threshold as 1.20 V times (R109 + R110) over R110. With 100 kΩ and 47 kΩ from OUT, PG asserts at 3.75 V and releases at 3.41 V typical. With 1 percent resistors and the 1.223 V maximum threshold, it asserts by 3.88 V at worst. The lowest legal input is a 4.75 V source less 0.5 V on the VBUS wire, 0.25 V on the ground wire (Type-C R2.5 Section 4.4.1) and 0.09 V across the eFuse, about 3.9 V, so PG always asserts. The divider draws 34 µA, more than the 20 µA (20 times the 1 µA PGTH leakage) the datasheet asks for in Section 8.2.2.4.

**eFuse overcurrent blanking.** ITIMER left open makes the circuit breaker trip on any current above 3.03 A, and the L version then stays latched off until VBUS is removed. A 2.2 nF capacitor gives about 1.51 V × 2.2 nF / 1.8 µA, or 1.8 ms of blanking (Equation 18), the same value TI's example in Section 8.2.2.6 uses. The fast trip at twice the limit still protects against shorts.

**+5V0 bulk.** Each buck has its own 10 µF at PVIN. Two 22 µF 25 V capacitors at the eFuse output add bulk for load steps. power_tree.md assumed 100 µF in its inrush estimate. The real total is about 86 µF nominal and less after DC bias, so the inrush stays below the 61 mA estimate.

**Shell.** The USB C shell tabs connect to GND. The board is bus powered, so the cable's ground already ties it to the host.

**ADC DRVDD.** U108, a second TPS7A2018, makes +1V8_DRVDD from +3V3 and shares its enable with U107. The ADC's LVDS outputs therefore never drive bank 15 while its 2.5 V supply is off. Phase 2 had fed DRVDD from the 1.8 V buck through a ferrite pi filter, and I chose the LDO on December 21, 2026.

**VCCADC filter damping.** Murata's SPICE model of FB102 shows the UG480 filter peaking by about 20 dB near 165 kHz. 0.56 Ω in series with 10 µF across +1V8_VCCADC and GNDADC holds the peak to 1.6 dB and leaves the rejection at 2 MHz unchanged. The 470 nF and 100 nF sit at the FPGA balls on the Config_JTAG_USB sheet.

**U107 output and reverse current.** C158 puts 1 µF at the TLV73325 output, as its pin table recommends. At power down +3V3 collapses faster than the 60 µF on +2V5, and SBVS235C Section 7.3.3 warns against forcing OUT above IN, so a Schottky from +2V5 to +3V3 carries that current instead of the regulator.

**+3V3 bleed.** R144 empties +3V3 after power down with a time constant of about 0.2 s. The RTL8211F needs its supplies at 0 V for at least 100 ms before power returns (Rev. 1.7 Table 53 note 2).

**Behaviour to know at bring up.** A reverse current event at the eFuse also pulls its PG low after 12 µs (SLVSFC9C Table 7-5), so a fast dip on VBUS can restart the board. After unplugging, PG is only weakly low and U101 may restart briefly from the charge on +5V0. Neither is harmful.

**Overvoltage cutoff.** The threshold moved from 5.69 V to 6.02 V on December 21, 2026. At 5.69 V the eFuse reconnected only below 5.17 V, while a legal source may sit at 5.5 V, so a transient could lock the board off until it was unplugged. The hysteresis is fixed near 9 percent, so no divider removes both that risk and every excursion above U106's 6.0 V recommendation. I chose the higher threshold, which keeps U106 under its 6.5 V absolute maximum.

**Test pads.** One 1.0 mm pad on each rail and on GND, for bring up.

## Interface

Ports USB_DP and USB_DN go to the Config_JTAG_USB sheet, where U204 sits. PG_1V35 (U103 PG) goes to the DDR3L sheet as the VTT regulator enable. All rails are global power ports.

## Layout notes

Each buck needs its 10 µF and 100 nF next to PVIN and AVIN and the shortest SW, inductor, 22 µF and PGND loop (SLVSAG7F Section 11). The eFuse IN and OUT pins carry heat and need copper with vias (SLVSFC9C Section 8.4.1). The ILM pin needs less than 50 pF of parasitic capacitance (Section 8.1 note).

## Open questions

None on this sheet.
