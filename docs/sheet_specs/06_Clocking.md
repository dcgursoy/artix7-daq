# 06 Clocking

Sheet file `06_Clocking.SchDoc`, generator `tools/schgen/sheet_06_clocking.py`, drafted 2026-12-21 in Phase 4.

## Purpose

This sheet holds the two LVDS oscillators of the board and the networks that carry their clocks into the receivers. Y601 makes the 125 MHz ADC sample clock for U501. Y602 makes the 100 MHz clock that enters a bank 35 clock capable pair of U301 and feeds the MIG DDR3L controller and the FPGA logic.

The termination, coupling and bias parts at the receiving end are drawn here, so one sheet owns each clock from the oscillator to the receiver pin. On the board they sit at U501 and U301. The ADC and FPGA sheets connect their clock pins straight to the port nets and add nothing to them (see Interface).

## Sources

| Short name | Document | Used for |
|---|---|---|
| YSO230LR | YXC "Differential Oscillator YSO230LR" datasheet, 4 scanned pages, no document number, revision or date. Read from the page images. The copies JLCPCB links for both are byte identical (MD5 697f0bf7f688502aa0a0c7c78634bb86), so both MPNs use the same document | Pinout, supply, OE, output levels, load, test circuits |
| LCSC | Product pages of C5173622 and C27636948, read 2026-12-21 | Both parts are LVDS, 2.5 V to 3.3 V, SMD3225-6P, ±30 ppm, -40 to 85 °C |
| YXC sibling | YXC specification of OB2-WDQYLFB112-100M, a 100 MHz LVDS part of the same YSO230LR series, V.2, 2023/06/20, 5 pages. It covers a sibling part, not Y601 or Y602 | Supply tolerance |
| SNAA377 | TI Termination Guidelines for Differential and Single-Ended Signals, December 2025 | Where the termination of an AC coupled LVDS line goes |
| SNAS605AS | TI LMK0482x datasheet, March 2013, revised May 2020, read from ti.com on 2026-12-21. It covers TI's own LVDS drivers, not Y602 | DC path of an AC coupled LVDS output |
| SBAS533E | TI ADS42xx datasheet, March 2011, revised February 2023 | ADC clock input circuit, limits and bias |
| UG586 | AMD 7 Series MIS v4.2, November 13, 2024 | MIG system clock rules, Figure 65 |
| UG471 | AMD 7 Series SelectIO Resources v1.10, May 8, 2018, fetched from docs.amd.com on 2026-12-21 | DIFF_TERM, IN_TERM, LVDS_25 and DIFF_SSTL135 rules |
| DS181 | AMD Artix 7 DC and AC Switching Characteristics v1.27.1, July 3, 2024 | Input voltage and clamp current limits, differential input levels, leakage, PLL input |
| SBVS338H | TI TPS7A20 datasheet, March 2020, revised July 2024 | LDO start up time and output tolerance |
| Project | `docs/power_tree.md`, `docs/Artix7_DAQ_Architecture.md`, `docs/design_log.md`, `docs/parts.csv`, `docs/part_verification/phase3/YSO230LR_3225_pins.csv` | Rails, decisions, part picks, pin numbers |

Page numbers below are PDF pages. For these documents the PDF page equals the printed page number.

## Parts

| Ref | Symbol | Value | Function | MPN and LCSC | Source |
|---|---|---|---|---|---|
| Y601 | YSO230LR_3225 | 125 MHz | ADC sample clock oscillator, LVDS | YXC OB3225125MLDB6SI-00, C5173622 | parts.csv, YSO230LR p.1 |
| Y602 | YSO230LR_3225 | 100 MHz | MIG and system clock oscillator, LVDS | YXC OB2EL89CLIB112YLC-100M, C27636948 | parts.csv, YSO230LR p.1 |
| C601 | CAP | 100 nF | Y601 VDD bypass at pin 6, CAP 100nF 10% 16V X7R 0402 | passive | YSO230LR p.2 note, p.3 note 1 |
| C602 | CAP | 10 µF | Y601 VDD bulk, CAP 10uF 10% 25V X5R 0805 | passive | YSO230LR p.3 LVDS test circuit |
| C603, C604 | CAP | 100 nF | ADC clock AC coupling at U501 CLKP and CLKM, CAP 100nF 10% 16V X7R 0402 | passive | SBAS533E Figure 8-11, p.55 |
| C605 | CAP | 100 nF | Y602 VDD bypass at pin 6, CAP 100nF 10% 16V X7R 0402 | passive | YSO230LR p.2 note, p.3 note 1 |
| C606 | CAP | 10 µF | Y602 VDD bulk, CAP 10uF 10% 25V X5R 0805 | passive | YSO230LR p.3 LVDS test circuit |
| C607, C608 | CAP | 100 nF | SYSCLK coupling capacitors CAC at U301, CAP 100nF 10% 16V X7R 0402 | passive | UG586 Figure 65, p.189 |
| R601 | RES | 100 Ω | ADC clock line termination at U501, RES 100R 1% 1/16W 0402 | passive | SBAS533E Figure 8-11, YSO230LR p.1 output load |
| R602 | RES | 100 Ω | SYSCLK receiver termination RDIFF at U301, RES 100R 1% 1/16W 0402 | passive | UG586 Figure 65, p.189 |
| R603, R604 | RES | 10 kΩ | SYSCLK_P and SYSCLK_N bias RBIAS to +1V35, RES 10k 1% 1/16W 0402 | passive | UG586 p.189, Calculation 3 |
| R605, R606 | RES | 10 kΩ | SYSCLK_P and SYSCLK_N bias RBIAS to GND, RES 10k 1% 1/16W 0402 | passive | UG586 p.189, Calculation 3 |
| R607 | RES | DNP | Not fitted. Position across SYSCLK_OSC_P and SYSCLK_OSC_N next to Y602 for a DC path, RES 560R 1% 0402 if ever fitted | passive, Fitting is "Not fitted" | SNAS605AS p.105, see the R607 paragraph |

Seventeen parts are drawn and sixteen are fitted. No new non passive part is introduced. Y601 and Y602 were picked in Phase 1 and Phase 3 (parts.csv lists 2,998 and 2,853 in stock on 2026-12-20).

Pin numbers come from `YSO230LR_3225_pins.csv` (1 OE, 2 NC, 3 GND, 4 OUT+, 5 OUT-, 6 VDD, YSO230LR p.2 table and Figure 1) and `ADS4245_RGC_pins.csv` (CLKP 25, CLKM 26, SBAS533E Table 6-1).

## Connections and values

### Both oscillators

**Supply.** Y601 runs from +3V3_ANA as power_tree.md section 5 sets, and Y602 from +3V3 as power_tree.md section 1 and open item 3 set. The datasheet gives 2.5 V to 3.3 V for LVDS (p.1), and both LCSC listings name 2.5 V to 3.3 V, so the 1.8 V variant and its separate test circuit on p.4 do not apply. Neither document gives a tolerance on that range. +3V3 can reach 3.456 V (power_tree.md section 2, U104 row), 0.156 V above the printed 3.3 V. The YXC specification of the sibling part OB2-WDQYLFB112-100M gives the supply as 2.5 to 3.3 V plus or minus 10 percent (p.3), which is 2.25 V to 3.63 V and covers it. That document is evidence for the series and not a rating of Y602 itself. +3V3_ANA stays below 3.35 V with the 1.5 percent tolerance of the TPS7A20 (SBVS338H p.1). Each part draws at most 40 mA in the 3225 LVDS column (p.1), which power_tree.md section 8 already budgets.

**Decoupling.** The datasheet asks for a 0.01 µF to 0.1 µF bypass capacitor as near as possible to the supply pin (p.2 note) and calls it required (p.3 note 1). C601 and C605 are 0.1 µF at pin 6. Its LVDS test circuit adds 10 µF on VDD (p.3), so C602 and C606 are 10 µF next to the 0.1 µF. Y602 gets the same pair as Y601 because it is the same datasheet and the same test circuit.

**OE, pin 1.** OE is an active high enable. The datasheet specifies the operating current with OE = VDD and the 10 µA disable current with OE = GND (p.1 current rows and remarks), with VIH of 70 percent of VDD and VIL of 30 percent of VDD (p.1 input voltage row). It does not say whether OE has an internal pull up, even though the test circuit switch has an OPEN position (p.3). So OE is tied directly to the oscillator's own VDD node for an always running clock, as power_tree.md section 5 states for Y601.

**NC, pin 2.** Left open as in every test circuit (p.3 and p.4), with a No ERC marker.

### Y601 to the ADS4245 clock input

**Topology.** SBAS533E Figure 8-11 (p.55) shows the LVDS clock driving circuit. The pair runs from the source, a 100 Ω resistor sits across it at the end of the line, and a 0.1 µF capacitor in each leg feeds CLKP and CLKM. Section 8.3.2 (p.55) explains that the clock inputs are biased to VCM through internal 5 kΩ resistors (Figure 8-13, p.56), so no external bias is needed. R601 is that 100 Ω and C603 and C604 are the 0.1 µF capacitors.

**Swapped outputs.** Y601 drives ADC_CLK_OSC_P from OUT- (pin 5) and ADC_CLK_OSC_N from OUT+ (pin 4) since December 21, 2026. OUT+ and OUT- run the same way round the package as CLKP and CLKM of U501, so the pair crossed in every placement. The swap inverts the sample clock, which only moves the sampling to the other edge of the oscillator. Y602 is unchanged, with OUT+ on SYSCLK_OSC_P.

**The oscillator load is met.** The YSO230LR output load condition is 100 Ω connected between OUT+ and OUT- (p.1), and the 3.3 V LVDS test circuit draws it as a DC resistor across the outputs (p.3). Figure 8-11 places the 100 Ω on the oscillator side of the capacitors, so the oscillator sees exactly the load of its test circuit. The two documents agree here. SNAA377 section 3.3.2 (p.14) gives the same rule for receivers with internal bias, which is to terminate the LVDS driver before the coupling capacitors.

**Why AC coupling.** The oscillator outputs sit between VOL of 0.9 V minimum and VOH of 1.6 V maximum (p.1), while the ADC holds its clock pins at VCM, 0.95 V (Table 7.7, p.17). The capacitors let each side keep its own common mode.

**Rate, duty cycle and amplitude.** 125 MSPS is the top of the 80 to 125 MSPS range for the ADS4245 with low speed mode disabled, which is the default after reset (Table 7.3, p.9). The 45 to 55 percent duty cycle (YSO230LR p.1) sits inside the 35 to 65 percent the ADC accepts in that mode (Table 7.3, p.10). Table 7.3 gives 0.7 Vpp differential as the nominal LVDS amplitude, which is what a 350 mV LVDS swing produces. The YSO230LR does not specify its differential output swing (see Open questions).

**Jitter.** The datasheet gives 0.1 ps rms typical from 12 kHz to 20 MHz at 125 MHz (p.1). design_log.md (December 20 entry, Phase 1 detail, item 4) already shows that this keeps the clock far from limiting the ADC SNR.

### Y602 to the bank 35 clock pair

**Why AC coupling and bias.** Bank 35 runs at VCCO 1.35 V for DDR3L (architecture doc, FPGA bank plan). DS181 Table 2 (p.2) limits the I/O input voltage to VCCO + 0.20 V, which is 1.55 V at 1.35 V and 1.48 V at the low end of the ±5 percent VCCO tolerance of note 5 (p.3). The oscillator VOH can reach 1.6 V (YSO230LR p.1). A DC coupled LVDS line would therefore violate the input limit, and the decision recorded in design_log.md (December 20 entry) and architecture open item 7 is to AC couple and bias the clock as UG586 Figure 65 shows.

**The circuit.** UG586 p.189 (Figure 65) and UG471 p.92 and p.93 (Figure 1-72, the same circuit and text) give it. The line from the oscillator ends in a coupling capacitor CAC in each leg. On the FPGA side of the capacitors each pin has one RBIAS to VCCO and one RBIAS to ground, and RDIFF of 100 Ω sits across the pins. The text sets the values. All RBIAS are equal so the input common mode is VCCO/2, RBIAS is in the 10 kΩ to 100 kΩ range, CAC is typically 100 nF, and all parts sit close to the FPGA inputs.

**CAC.** C607 and C608 are 100 nF, the typical value UG586 names.

**RBIAS.** R603 and R604 run from +1V35, which is the bank 35 VCCO rail (power_tree.md section 1), so the bias follows VCCO/2 as UG586 intends. R605 and R606 run to GND. All four are 10 kΩ, the low end of the range, because the lower resistance keeps the FPGA input leakage from moving the bias (Calculation 3).

**RDIFF.** R602 is 100 Ω across SYSCLK_P and SYSCLK_N at the FPGA pins. The internal DIFF_TERM cannot be used, because UG471 p.49 allows DIFF_TERM for LVDS_25 only at VCCO 2.5 V, and UG471 Table 1-55 note 1a (p.100) and UG586 p.189 criterion 1 require DIFF_TERM = FALSE in a bank at another VCCO. On the FPGA side of the capacitors R602 also holds the DC difference between the pins to under 2 mV (Calculation 3). SNAA377 section 3.3.2 (p.13) supports the position. Where an external resistor network sets the receiver common mode, as in its LVPECL and HCSL examples, it terminates after the capacitors and says that this provides the 100 Ω the LVDS driver needs. So this drawing keeps the Figure 65 position (see Open question 1).

**R607, not fitted.** An empty 0402 position sits across SYSCLK_OSC_P and SYSCLK_OSC_N next to Y602. It allows a DC path between the outputs without a board change if bring up shows that Y602 needs one. The value is 560 Ω. SNAS605AS Section 10.4.2 (p.105) says that TI's own LVDS driver needs a DC path between its outputs at start up and places 560 Ω close to them when the termination sits in the receiver. The oscillator would then see 560 Ω in parallel with 99 Ω, about 84 Ω, and a 350 mV output would drive 0.63 mA of DC through it. That is under a fifth of the DC current of the 100 Ω load in the datasheet test circuit, so R607 gives a DC path and does not recreate that load. The sheet named 1 kΩ before December 21, 2026, and no source gave that value.

**I/O standard for the XDC.** Use `IOSTANDARD DIFF_SSTL135` on SYSCLK_P and SYSCLK_N with `IN_TERM` left at NONE, its default, and set the MIG top level parameter `DIFF_TERM_SYSCLK` to "FALSE".

- UG586 p.175 and p.188 say that MIG assigns DIFF_SSTL15 to a system clock on CCIO pins inside a DDR3 memory bank at 1.5 V, and that an LVDS source can drive those pins because DIFF_SSTL15 and LVDS use the same differential receiver. DIFF_SSTL135 is the 1.35 V member of the same differential SSTL family, the one that matches this bank.
- UG471 Table 1-55 (p.98) allows DIFF_SSTL135 inputs in an HR bank at any VCCO, and the bank is at 1.35 V anyway.
- DS181 Table 10 (p.10) gives DIFF_SSTL135 a VICM of 0.300 V minimum, 0.675 V typical and 1.000 V maximum, and a VID of 0.100 V minimum with no maximum. The VCCO/2 bias lands on the typical VICM.
- IN_TERM is supported for DIFF_SSTL135 in HR banks (UG471 Table 1-7, p.33). It must stay NONE because R602 and the RBIAS network already terminate and bias the pins.
- UG586 p.162 lists DIFF_TERM_SYSCLK as a MIG top level parameter, and UG586 p.189 notes that the DIFF_TERM parameter in the top level module may need changing.
- LVDS_25 with DIFF_TERM FALSE is also allowed (UG471 p.92 and Table 1-55 note 1, DS181 Table 11 note 1, p.11). It is not recommended because DS181 Table 11 (p.11) caps VIDIFF at 600 mV, and the YSO230LR only bounds its differential output by VOH and VOL, which allows up to 700 mV (Calculation 4). DIFF_SSTL135 has no VID maximum.

**PLL input.** DS181 Table 38 (p.40) allows a 30 to 70 percent duty cycle between 50 and 199 MHz and input period jitter below 20 percent of the period or 1 ns. The oscillator gives 45 to 55 percent and 0.3 ps rms typical at 100 MHz (YSO230LR p.1).

## Calculations

1. **Coupling capacitor reactance.** X = 1 / (2π f C). For C603 and C604 at 125 MHz, X = 1 / (2π × 125 MHz × 100 nF) = 0.013 Ω. For C607 and C608 at 100 MHz, X = 0.016 Ω. Both are negligible against the 100 Ω terminations and the 5 kΩ bias resistances around them, so the capacitors pass the clock unchanged.

2. **ADC input corner and pin voltage, steady state only.** Each clock pin has 5 kΩ to VCM inside the ADC (SBAS533E Section 8.3.2). The corner with 100 nF is 1 / (2π × 5 kΩ × 100 nF) = 318 Hz, far below 125 MHz. Each pin swings by the oscillator's single ended peak to peak level, which is at most VOH max minus VOL min, 1.6 V minus 0.9 V = 0.7 V (YSO230LR p.1). With a 45 to 55 percent duty cycle the AC coupled excursion is at most 0.55 × 0.7 V = 0.385 V either side of VCM. The pins then stay between 0.565 V and 1.335 V, inside the minus 0.3 V to AVDD + 0.3 V absolute maximum (Table 7.1, p.9), which is 2.0 V at the 1.7 V minimum AVDD (Table 7.3, p.9). Calculation 5 covers the start up step.

3. **SYSCLK bias point and leakage.**
   - Each pin sees two 10 kΩ resistors, a Thevenin source of VCCO/2 behind 5 kΩ (5.05 kΩ with 1 percent parts).
   - VICM = VCCO × R605 / (R603 + R605). At the nominal 1.345 V this is 0.673 V. Over the +1V35 range of 1.304 V to 1.396 V (power_tree.md section 2, U103 row) and 1 percent resistors it spans 0.645 V to 0.705 V.
   - DS181 Table 3 (p.3) allows 15 µA input leakage per pin. Through 5.05 kΩ that moves a pin by at most 76 mV, so VICM stays between 0.569 V and 0.781 V, inside the DIFF_SSTL135 range of 0.300 V to 1.000 V (DS181 Table 10, p.10).
   - Between the pins R602 is in parallel with the 10 kΩ path through the two bias networks, 100 Ω ∥ 10 kΩ = 99.0 Ω. Opposite 15 µA leakages on the two pins then make 15 µA × 99 Ω = 1.5 mV of DC differential offset, or 1.6 mV with the worst mismatch of 1 percent bias resistors, small against the 100 mV VID minimum.
   - Without R602 on this side the offset would be about 165 mV. Leakage gives 2 × 15 µA × 5.05 kΩ = 151.5 mV with all resistors 1 percent high, and opposite 1 percent errors in the two dividers give 1.396 V × 0.01 = 14.0 mV. These two corners need different resistor errors, so the largest offset of any single combination is 164 mV.
   - With 100 kΩ RBIAS, the top of the UG586 range, the Thevenin resistance would be 50 kΩ and the leakage shift 0.75 V, which would push VICM out of range. That is why 10 kΩ is used.
   - The two dividers draw 1.345 V / 20 kΩ = 67.3 µA each from +1V35, 135 µA in all.

4. **SYSCLK pin voltage, steady state with +1V35 up.** The excursion is at most 0.385 V around VICM as in Calculation 2. The pins then stay between 0.569 V minus 0.385 V = 0.184 V and 0.781 V + 0.385 V = 1.166 V. DS181 Table 2 (p.2) allows minus 0.20 V to VCCO + 0.20 V, which is at least 1.50 V on the 1.304 V minimum +1V35. The differential input equals the oscillator's differential output, between an unspecified minimum and 0.7 V. A typical 350 mV LVDS swing is far above the 100 mV VID minimum, but the YSO230LR does not guarantee a minimum (Open question 2). Calculation 5 covers the start up step.

5. **Start up step at both receivers.** Calculations 2 and 4 hold only once the coupling capacitors have charged. When an oscillator starts, its outputs rise from 0 V to their common mode, about 1.25 V as the midpoint of VOL 0.9 V and VOH 1.6 V (YSO230LR p.1). If the rise is fast, the uncharged 100 nF capacitors pass all of it to the receiver pins.
   - Without clamping, each pin would move to its bias plus 1.25 V, with peaks at its bias plus the 1.6 V VOH. It would then return to its bias with a time constant of 5 kΩ × 100 nF = 0.5 ms, so 5 percent of the step is left after 1.5 ms.
   - The table compares those peaks with the absolute maximum ratings. The charge is 100 nF times the excess, which assumes the clamp holds the pin at the rating, since neither datasheet gives a clamp voltage.

   | Receiver state when the clock starts | Bias | Level after the step | Peak | Absolute maximum | Excess at the peak | Charge per pin |
   |---|---|---|---|---|---|---|
   | U301, +1V35 off | 0 V | 1.25 V | 1.60 V | 0.55 V, VCCO + 0.55 V, DS181 Table 1 (p.1) | 1.05 V | 105 nC |
   | U301, +1V35 on | 0.673 V | 1.92 V | 2.27 V | 1.90 V, the same row | 0.38 V | 38 nC |
   | U501, AVDD off | 0 V | 1.25 V | 1.60 V | 0.3 V, AVDD + 0.3 V, SBAS533E Table 7.1 (p.9) | 1.30 V | 130 nC |
   | U501, AVDD at 1.8 V | 0.95 V | 2.20 V | 2.55 V | 2.10 V, the same row | 0.45 V | 45 nC |

   - Every case exceeds a voltage rating if the rise is fast, also with the receiver powered. DS181 Table 4 (p.4) does not help, because it rates overshoot as a share of the unit interval and this step lasts far longer than one.
   - **FPGA.** DS181 Table 2 (p.2) allows current through a forward biased clamp diode in a powered or unpowered bank, up to IIN of 10 mA per pin and 200 mA per bank (note 8, p.3). The two clock pins at their limit add 20 mA to the bank. The capacitor current is C × dV/dt, so it stays under 10 mA for any rise slower than 0.1 V/µs, which is 1.6 V in 16 µs. For a faster rise only the oscillator's own output current limits it. A traditional LVDS driver sources 3.5 mA (SNAA377 section 3.3.1, p.12), and at that current the 105 nC flows in 30 µs with the pin well inside 10 mA. The YSO230LR gives neither its output current limit nor the rise time of its common mode, so the documents make a violation unlikely and do not rule it out.
   - **ADC.** SBAS533E gives no clamp current limit for CLKP and CLKM, only the voltage range of Table 7.1 and the remark in its note 2 that the ESD diodes turn on outside it. At 3.5 mA the 130 nC would flow in 37 µs. No rating shows that this is allowed.
   - **Before the receiver is powered.** Once the step has decayed the pins swing up to 0.385 V either side of 0 V. On U301 that is inside the absolute maximum of minus 0.4 V to 0.55 V and outside the recommended range of DS181 Table 2, minus 0.20 V to VCCO + 0.20 V, which is 0.20 V at VCCO = 0. On U501 it is outside the 0.3 V of SBAS533E Table 7.1 and its note 2. A typical 350 mV LVDS swing gives about 0.19 V and stays inside all of them.
   - **When an oscillator stops.** The step reverses. A fast fall from 1.25 V to 0 V would take a powered U301 pin to 0.673 V minus 1.25 V = minus 0.577 V, below the minus 0.4 V rating, and a powered U501 pin to minus 0.30 V, right at its rating. A supply that falls over much more than the 0.5 ms time constant makes this step small.

6. **SYSCLK high pass corners.** For the differential signal the two capacitors in series (50 nF) see 99 Ω, a corner of 1 / (2π × 99 Ω × 50 nF) = 32 kHz. For the common mode each capacitor sees 5 kΩ, a corner of 318 Hz. Both are far below 100 MHz.

7. **Termination power.** At the 0.7 V maximum differential output, R601 and R602 each dissipate 0.7² / 100 Ω = 4.9 mW, far below the 1/16 W rating of an 0402 resistor.

## Interface

| Port | Direction | What the net is | Far end |
|---|---|---|---|
| ADC_CLK_P | output | Capacitor side of C603, biased to VCM by the ADC | U501 CLKP, pin 25, on the ADC_AFE sheet |
| ADC_CLK_N | output | Capacitor side of C604, biased to VCM by the ADC | U501 CLKM, pin 26, on the ADC_AFE sheet |
| SYSCLK_P | output | FPGA side of C607 with R602, R603 and R605 | P pin of the bank 35 clock capable pair, U301 part 5, on the FPGA_Banks sheet |
| SYSCLK_N | output | FPGA side of C608 with R602, R604 and R606 | N pin of the same pair |

The port names and directions match `interface.ports("sheet_06_clocking")`. No change to `interface.py` is proposed.

**What the ADC sheet must hold at the ADC pins.** Nothing besides the wire. The ADC_AFE sheet connects U501 pin 25 to ADC_CLK_P and pin 26 to ADC_CLK_N and places no coupling capacitor, termination or bias on them. R601, C603 and C604 on this sheet are the whole Figure 8-11 network, and the ADC biases the pins itself (SBAS533E Section 8.3.2). A second set of capacitors or a second 100 Ω resistor would double the network.

**What the FPGA sheet must hold.** Likewise nothing besides the wire from the two balls of the chosen bank 35 clock pair to SYSCLK_P and SYSCLK_N. The MIG pinout run (architecture open item 1) chooses the pair. The bank 35 pin budget decision of December 21 (design_log.md) moved one DDR3L data byte to bank 34 and left the clock on a bank 35 clock pair at VCCO 1.35 V, so it does not change this sheet.

Local nets are `ADC_CLK_OSC_P` and `ADC_CLK_OSC_N` (Y601 to R601 and the capacitors) and `SYSCLK_OSC_P` and `SYSCLK_OSC_N` (Y602 to C607 and C608, with the unfitted R607). Their _P and _N suffixes let Altium build differential pairs for the routed lines.

## Layout notes

- Route ADC_CLK_OSC and SYSCLK_OSC as 100 Ω differential pairs, the LVDS impedance target of the stackup (architecture doc, Stackup), over unbroken GND on L2 or L5. Match the P and N lengths within each pair to 2 ps, and accept 5 ps (docs/layout_plan.md section 5).
- Place R601 at the end of the ADC clock line and C603 and C604 between R601 and U501 pins 25 and 26, as close to the pins as placement allows, in the order of SBAS533E Figure 8-11.
- Place Y601 near U501 to keep the 125 MHz line short, and keep it away from the ADC LVDS output pairs, the analog inputs and the buck converters.
- Place C607, C608 and R602 to R606 at the bank 35 clock pair balls of U301, as UG586 p.189 asks. Put R602 nearest the balls, since the trace from R602 to the balls is the only stub on a discretely terminated input (UG471 p.49 names that stub as the reason internal termination is better).
- Put the empty R607 position next to Y602 with its pads directly on the pair, so it adds no stub.
- Take the RBIAS supply from the bank 35 VCCO (+1V35) copper next to U301 and give R605 and R606 short GND vias.
- Keep the SYSCLK pair clear of the DDR3L byte lane routing and the VTT island, and do not let it cross a split in the L4 power plane.
- Put C601 and C605 at pin 6 of their oscillator with a direct GND via, and C602 and C606 next to them.
- Leave pad 2 (NC) of each oscillator unconnected.

## Open questions

1. **Position of R602, settled on December 21, 2026. The bring up check stays open.** The YSO230LR output load condition is 100 Ω between OUT+ and OUT- (p.1), drawn as a DC resistor in the 3.3 V LVDS test circuit (p.3). UG586 Figure 65 (p.189) and UG471 Figure 1-72 (p.93) put RDIFF on the FPGA side of the coupling capacitors, so Y602 sees its 100 Ω only through the capacitors and has no DC path between its outputs.
   - Reading (a), kept. R602 stays where Figure 65 puts it. SNAA377 section 3.3.2 (p.13) terminates after the capacitors when external resistors set the receiver common mode. The datasheet's own 1.8 V LVDS test circuit (p.4) also loads the output only through 0.1 µF capacitors, though that circuit is for the 1.8 V variant.
   - Reading (b), not used. R602 on the oscillator side of C607 and C608 would give Y602 the DC load of its 3.3 V test circuit, but leakage and resistor mismatch could then make about 165 mV of DC offset between the FPGA pins against the 100 mV VID minimum (Calculation 3).
   - No YXC document says whether the 2.5 V to 3.3 V LVDS output needs a DC load. R607 is the unfitted fallback. TI warns that its own LVDS driver can start with a low amplitude or runt pulses when it has no DC path (SNAS605AS p.105). Check the Y602 output levels and a clean start at bring up with R607 empty.

2. **The YSO230LR gives no minimum differential output swing.** It bounds the LVDS outputs only by VOH 1.6 V maximum and VOL 0.9 V minimum (p.1). So the datasheet cannot show that SYSCLK meets the 100 mV VID minimum of DIFF_SSTL135 (DS181 Table 10, p.10) or UG586 criterion 3 (p.189), nor what amplitude reaches the ADC against the 0.7 Vpp nominal of SBAS533E Table 7.3 (p.10). It also allows up to 700 mV, above the 600 mV VIDIFF maximum of LVDS_25 (DS181 Table 11, p.11), which is one reason this spec names DIFF_SSTL135. Options are to ask YXC for the VOD specification or to measure both clocks at bring up.

3. **I/O standard of the system clock, closed on December 21, 2026 by the MIG run.** UG586 states the MIG assignment only for DDR3 (DIFF_SSTL15, p.175 and p.188) and does not mention DDR3L. The project file for MIG 4.2 named no standard for the clock pins, and the constraint file that MIG generated (mig_7series_0.xdc) puts DIFF_SSTL135 on sys_clk_p at E3 and sys_clk_n at D3. DIFF_TERM_SYSCLK is a parameter of the generated core and not a constraint. It is "FALSE" in mig_7series_0_mig.v, and the synthesis log shows the same value. The I/O report of the placed example design lists both pins as DIFF_SSTL135 with no on chip termination. The Validate button of the wizard was not pressed and the design was not routed, so those two steps confirm nothing yet.

4. **Start up step into the FPGA and the ADC.** Calculation 5 shows that a fast rise of either oscillator's common mode exceeds the receiver's voltage ratings for a short time, with the receiver powered or not. Several inputs are missing. The YSO230LR gives a start up time of 10 ms without saying whether it is a typical or a maximum value (p.1), and gives neither the rise time of its common mode nor its output current limit. SBAS533E gives no clamp current limit for the clock pins.
   - The supply order does not settle it. The U104 power good enables +1V35, +1V8_AVDD and +3V3_ANA together (power_tree.md section 7). The TPS7A20 reaches 95 percent in 1.15 ms at most, but with 1 µF and 1 mA (SBVS338H Section 5.6, p.7), and +3V3_ANA carries more capacitance than that. Y602 already has its supply when +1V35 starts to ramp.
   - Reading (a), drawn and recommended. Accept the step. Both networks are the receiver makers' own circuits (SBAS533E Figure 8-11 and UG586 Figure 65), which show no added protection, and a typical 3.5 mA LVDS driver stays inside the FPGA's 10 mA limit. Ask YXC for the two missing figures, and capture all four receiver pins on a scope at the first power up and power down.
   - Reading (b). Hold each OE low until its receiver is powered. That needs new control nets and changes the OE tie in power_tree.md section 5. It removes only the unpowered cases, because a powered pin still peaks at 2.27 V against 1.90 V on U301 and at 2.55 V against 2.10 V on U501.

5. **Sheet partition for the ADC clock parts, closed on December 21, 2026.** The ADC_AFE sheet adds nothing of its own. Its spec (05_ADC_AFE.md, Clock input) and its generator wire U501 pins 25 and 26 straight to ADC_CLK_P and ADC_CLK_N.
