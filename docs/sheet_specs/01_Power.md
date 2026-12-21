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
| C105, C106 | 22 µF 25 V X5R 0805 | +5V0 bulk | engineering choice, see below |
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
| C158 | 1 µF 50 V X7R 0805 | U107 output | SBVS235C pin table |
| U109 | TPS3808G01DBVR (C19653) | keeps +3V3 off for at least 0.21 s after a restart | SBVS050N Sections 6.6 and 7, Realtek Rev 1.7 Table 53 |
| C145, C146 | 100 nF 16 V X7R, 82 nF 50 V X7R 0603 | U109 supply and delay | SBVS050N Table 5-1, Section 6.6 and Equation 1 |
| R145 | 100 kΩ | U109 output pullup into U104 EN | SBVS050N Section 6.6 test condition |
| R144, R146 | 200 Ω 0603 each | +3V3 bleed, 100 Ω together | calculation below |
| TP101 to TP111 | 1.0 mm test pads | every rail and GND | bring up |

## Decisions made on this sheet

**eFuse power good threshold.** Phase 2 did not cover the PGTH pin. PG asserts only when PGTH is above 1.20 V (SLVSFC9C Section 7.3.11 and Table 6.5), so PGTH needs a divider. TI's Equation 16 gives the threshold as 1.20 V times (R109 + R110) over R110. With 100 kΩ and 47 kΩ from OUT, PG asserts at 3.75 V and releases at 3.41 V typical. With 1 percent resistors and the 1.223 V maximum threshold, it asserts by 3.88 V at worst. The lowest legal input is a 4.75 V source less 0.5 V on the VBUS wire, 0.25 V on the ground wire (Type-C R2.5 Section 4.4.1) and 0.09 V across the eFuse, about 3.9 V, so PG always asserts. The divider draws 34 µA, more than the 20 µA (20 times the 1 µA PGTH leakage) the datasheet asks for in Section 8.2.2.4.

**eFuse overcurrent blanking.** ITIMER left open makes the circuit breaker trip on any current above 3.03 A, and the L version then stays latched off until VBUS is removed. A 2.2 nF capacitor gives about 1.51 V × 2.2 nF / 1.8 µA, or 1.8 ms of blanking (Equation 18), the same value TI's example in Section 8.2.2.6 uses. The fast trip at twice the limit still protects against shorts.

**+5V0 bulk.** Each buck has its own 10 µF at PVIN. Two 22 µF 25 V capacitors at the eFuse output add bulk for load steps. No datasheet sets this value. SLVSAG7F page 15 recommends 10 µF per converter, which is fitted, and says that more lowers the input ripple. SLVSFC9C page 61 asks for more than 1 µF close to the eFuse OUT pin, so C105 or C106 sits there. The rail carries 85 µF nominal. At the 0.61 V/ms ramp that draws 52 mA, and about 103 mA with high capacitors and the highest dVdt pin current.

**Shell.** The USB C shell tabs connect to GND. The board is bus powered, so the cable's ground already ties it to the host.

**ADC DRVDD.** U108, a second TPS7A2018, makes +1V8_DRVDD from +3V3 and shares its enable with U107. The ADC's LVDS outputs therefore never drive bank 15 while its 2.5 V supply is off. Phase 2 had fed DRVDD from the 1.8 V buck through a ferrite pi filter, and I chose the LDO on December 21, 2026.

**VCCADC filter damping.** Murata's SPICE model of FB102 shows the UG480 filter peaking by about 20 dB near 165 kHz. 0.56 Ω in series with 10 µF across +1V8_VCCADC and GNDADC holds the peak to 1.6 dB and leaves the rejection at 2 MHz unchanged. The 470 nF and 100 nF sit at the FPGA balls on the Config_JTAG_USB sheet.

**U107 output and reverse current.** C158 puts 1 µF at the TLV73325 output, as its pin table recommends. At power down +3V3 collapses faster than the 60 µF on +2V5, and SBVS235C Section 7.3.3 warns against forcing OUT above IN, so a Schottky from +2V5 to +3V3 carries that current instead of the regulator.

**+3V3 restart delay.** The RTL8211F needs its 3.3 V supply off and at 0 V for at least 100 ms before it returns (Rev. 1.7 Table 53, Rt2 and note 2). The power good chain alone could not give that. A dip on VBUS drops the eFuse's power good for microseconds, and the chain then brought +3V3 back after about 3 ms. U109 now sits between U102's power good and U104's enable. Its output goes low within about 20 µs when PG_1V8 falls and stays low for a set time after PG_1V8 returns.

| Quantity | Value | Source |
|---|---|---|
| Capacitance to empty | 170 µF on +3V3 and 59 µF on +2V5, which D102 joins to it, 274 µF with every part 20 percent high | power_tree.md section 2 |
| Time constant with R144 and R146 at their highest | 101.6 Ω × 274 µF, 28 ms | two 200 Ω in parallel, 1 percent, over temperature |
| Decay from 3.47 V to 0.1 V, no load current | 99 ms | natural logarithm of 34.7 times 28 ms |
| Off time needed | 199 ms | decay plus 100 ms |
| Delay of U109 with 82 nF | 0.28 s minimum, 0.47 s typical, 0.66 s maximum | SBVS050N Equation 1, with the spread Section 6.6 gives at 180 nF |
| Same with capacitor tolerance and X7R temperature change | 0.21 s to 0.83 s | plus or minus 10 percent and 15 percent |

The delay also has an upper limit. The FT2232H runs from +3V3, so the USB data line rises only after it, and the USB 2.0 connect timing change notice allows a bus powered device 1 s from VBUS. The first choice of 180 nF with a single 330 Ω bleed met the PHY rule but could take 1.8 s, so the capacitor became 82 nF and the bleed became stronger. The pair burns 0.12 W in all, 60 mW of the 100 mW each 0603 allows. U109 runs from +5V0, and its SENSE, MR and RESET pins never leave that rail. Its absolute maximum is 7 V, above the 6.24 V corner of the eFuse. Its output is defined from 0.8 V of supply, while U104 needs at least 2.6 V to run, so U104 cannot start in between. The board now powers up in about half a second instead of 7 ms.

Three cases bypass U109. U104 can restart by itself after its own thermal shutdown or after a short on +3V3 at J301, and an accessory that drives J301 can hold +3V3 above 0 V. In those cases, unplug the board for a second before relying on Ethernet.

**Behaviour to know at bring up.** A reverse current event at the eFuse also pulls its PG low after 12 µs (SLVSFC9C Table 7-5), so a fast dip on VBUS can restart the board. U109 then holds +3V3 off long enough for the Ethernet PHY. After unplugging, PG is only weakly low and U101 may restart briefly from the charge on +5V0. That does no harm, because U109 keeps +3V3 off. The bleed acts on +3V3 only, so check on the first board that +1V0_PHY also reaches 0 V. Check the delay after a short dip as well, by pulling PG_1V8 low for about 10 µs and timing EN_3V3. TI's datasheet gives no discharge time for the delay capacitor. Do not probe the CT pin, because a 10 MΩ probe takes a large part of its 220 nA.

**Overvoltage cutoff.** The threshold moved from 5.69 V to 6.02 V on December 21, 2026. At 5.69 V the eFuse reconnected only below 5.17 V, while a legal source may sit at 5.5 V, so a transient could lock the board off until it was unplugged. The hysteresis is fixed near 9 percent, so no divider removes both that risk and every excursion above U106's 6.0 V recommendation. I chose the higher threshold, which keeps U106 under its 6.5 V absolute maximum.

**Test pads.** One 1.0 mm pad on each rail and on GND, for bring up.

## Interface

Ports USB_DP and USB_DN go to the Config_JTAG_USB sheet, where U204 sits. PG_1V35 (U103 PG) goes to the DDR3L sheet as the VTT regulator enable. All rails are global power ports.

## Layout notes

Each buck needs its 10 µF and 100 nF next to PVIN and AVIN and the shortest SW, inductor, 22 µF and PGND loop (SLVSAG7F Section 11). The eFuse IN and OUT pins carry heat and need copper with vias (SLVSFC9C Section 8.4.1). The ILM pin needs less than 50 pF of parasitic capacitance (Section 8.1 note).

## Open questions

None on this sheet.
