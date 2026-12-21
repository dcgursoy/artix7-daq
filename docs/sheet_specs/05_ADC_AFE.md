# 05 ADC_AFE

Phase 4 design record for sheet 05, December 21, 2026, updated the same day for the input clamps, the DRVDD regulator U108, my decisions and an independent review. Generator `tools/schgen/sheet_05_adc.py`, drawing `05_ADC_AFE.SchDoc`. The build check (`python build_sheets.py <out> sheet_05_adc`) reports 84 parts and 89 nets with no problem of any kind, and every port of the sheet lands on a pin.

## Sources

PDF page numbers count from the first page of each file.

| Short name | Document | Copy used |
|---|---|---|
| SBAS533E | ADS422x and ADS424x datasheet, Rev. E, February 2023 | not in this repository |
| SLOS930C | THS4541-Q1 datasheet, Rev. C, October 2024 | not in this repository |
| SLOS375B | THS4541 datasheet, Rev. B, February 2024 (same circuits as SLOS930C, cited by power_tree.md) | not in this repository |
| SNVS420D | LM7705 datasheet, Rev. D, May 2018 | not in this repository |
| DS181 | Artix 7 data sheet v1.27.1, July 3, 2024 | not in this repository |
| UG471 | 7 Series SelectIO Resources User Guide v1.10, May 8, 2018 | docs.amd.com |
| BAV99 | Nexperia BAV99 product data sheet, July 1, 2022 | LCSC copy for C2500 |
| BAT54S | Nexperia BAT54S product data sheet, July 1, 2022, used only to judge a clamp at the ADC | LCSC copy for C47546 |
| JELF243A | Murata reference specification JELF243A-0024Y-01, LQW18AN**00D series | LCSC copy for C98089 |
| SBVS338H | TPS7A20 datasheet, Rev. H, July 2024 | not in this repository |
| YAGEO | CC0805KKX7R8BB475 part sheet with typical curves, which YAGEO says are not a specification, read December 21, 2026 | yageogroup.com/download/specsheet/CC0805KKX7R8BB475 |
| Pin tables | ADS4245_RGC, THS4541Q1_RGT, LM7705_DGK, SMA_EDGE, BAV99_SOT23 pin CSVs | docs/part_verification/phase3 |
| power_tree.md | Sections 1, 3, 5 and 7 | docs |

## Purpose

The sheet carries both analog channels from their SMA connectors to the ADS4245, the ADC itself with its supply decoupling, the entry of the 125 MHz sample clock, the serial control interface and the 15 LVDS pairs that leave for FPGA bank 15. Each channel is DC coupled, presents 50 Ω at its SMA, clamps the amplifier input against overloads, converts the single ended input to differential in a THS4541-Q1, limits the bandwidth to about 50 MHz with a third order LC filter and drives the ADC input through the kickback network SBAS533E recommends. One LM7705 per channel makes the minus 0.232 V rail that gives the amplifier's output common mode loop enough headroom at the ADC's 0.95 V common mode.

## Parts

Channel 2 uses the channel 1 resistor and capacitor numbers plus 20. Generic resistors and capacitors take their part numbers from docs/sheet_specs/passives.csv when the sheet is built.

| Designators (CH1, CH2) | Symbol | Value | Function | MPN, LCSC (stock at JLCPCB, Dec 21 2026) | Source |
|---|---|---|---|---|---|
| U501 | ADS4245_RGC | ADS4245IRGCR | Dual 14 bit 125 MSPS ADC | ADS4245IRGCR, C2670792 (3) | parts.csv, architecture doc |
| U502, U503 | THS4541Q1_RGT | THS4541QRGTRQ1 | ADC driver, one per channel | THS4541QRGTRQ1, C2868716 (259) | parts.csv |
| U504, U505 | LM7705_DGK | LM7705MM/NOPB | Minus 0.232 V rail for U502, U503 | LM7705MM/NOPB, C129980 (1,941) | parts.csv, power_tree.md 5 |
| J501, J502 | SMA_EDGE | SMA | Analog inputs CH1 and CH2 | SMA-KE-347-H13.5-1.6, C5723200 (842) | parts.csv |
| D501, D502 | BAV99_SOT23 | BAV99,215 | Input clamp, one per channel | BAV99,215, C2500 (1,110,406, Basic) | SLOS930C Figure 9-4 D1 |
| R501, R521 | RES | 59 Ω 1% 1/2 W 1210 | Input termination Rt | | SLOS930C Figure 9-4 R4, Eq. 7 |
| R502, R522 | RES | 205 Ω 1% 1/10 W 0603 | Rg1, signal side gain resistor, 83 mW at minus 5 V in | | SLOS930C Figure 9-4 R7, Eq. 9 |
| R503, R523 | RES | 232 Ω 1% 0402 | Rg2, nonsignal side, Rt ∥ Rs + Rg1 | | SLOS930C Eq. 10 |
| R504, R524 | RES | 499 Ω 1% 0402 | Rf1, FB+ to IN− | | SLOS930C Figure 9-4 R9 |
| R505, R525 | RES | 499 Ω 1% 0402 | Rf2, FB− to IN+ | | SLOS930C Figure 9-4 R8 |
| R506, R507, R526, R527 | RES | 35.7 Ω 1% 0402 | Filter source resistors | | SLOS930C Figure 9-4 R12, R13 |
| C501, C521 | CAP | 12 pF 5% 50 V C0G 0402 | Filter shunt 1, across the pair | | Figure 9-4 C5 scaled, calculation 4 |
| L501, L502, L503, L504 | IND | 100 nH 5% 0603 wirewound | Filter series inductors, 0.68 Ω and 220 mA, resonant above 1.8 GHz | LQW18ANR10J00D, C98089 (17,384, Extended) | Figure 9-4 L2, L3 scaled, calculation 4, JELF243A P.2/11 |
| C502, C503, C522, C523 | CAP | 120 pF 5% 50 V C0G 0402 | Filter shunt 2, each side to GND | | Figure 9-4 C6 scaled and split, calculation 4 |
| R508, R528 | RES | 442 Ω 1% 0402 | Filter load across the pair | | SLOS930C Figure 9-4 R15 |
| R509, R510, R529, R530 | RES | 15 Ω 1% 0402 | Series resistor at each ADC input | | SBAS533E 8.3.1.1 and Figure 8-6 |
| R511, R512, R531, R532 | RES | 24.9 Ω 1% 0402 | Kickback R-C-R across the ADC inputs | | SBAS533E Figure 8-6 (25 Ω) |
| C504, C524 | CAP | 3.3 pF ±0.25 pF 50 V C0G 0402 | Kickback R-C-R capacitor | | SBAS533E Figure 8-6 |
| R513, R533 | RES | 100 Ω 1% 0402 | ADC VCM to amplifier Vocm | | SLOS930C Figure 9-4 R11 |
| R514, R534 | RES | 10 kΩ 1% 0402 | PD of U502 and U503 from +1V8_AVDD | | SLOS930C Table 6.6 thresholds, calculation 10 |
| R546 | RES | 10 kΩ 1% 0402 | Load that keeps the ADC's VCM sourcing | | SBAS533E Table 7.7, calculation 5 |
| R547 | RES | 10 kΩ 1% 0402 | RESET_ADC to GND at U501, keeps RESET low while the FPGA pin floats | | DS181 Table 3, SBAS533E Table 7.8 |
| C505, C525 | CAP | 10 nF 10% 50 V X7R 0402 | Vocm pin filter | | SLOS930C Figure 9-4 C3 |
| C506, C526 | CAP | 100 nF 16 V X7R 0402 | THS4541 Vs+ pins 5 to 8 | | SLOS930C 8.1.1, power_tree.md 5 |
| C507, C527 | CAP | 100 nF 16 V X7R 0402 | THS4541 Vs− pins 13 to 16 | | SLOS930C 8.1.1 (split supply) |
| C508, C528 | CAP | 100 nF 16 V X7R 0402 | THS4541 Vs+ to Vs− | | SLOS930C 8.1.1 (optional, lowers HD2) |
| C509, C529 | CAP | 4.7 µF 10% 25 V X7R 0805 | LM7705 CFLY | | SNVS420D 6.5, power_tree.md 5 |
| C510, C530 | CAP | 22 µF 20% 25 V X5R 0805 | LM7705 CRES | | SNVS420D 6.5 |
| C511, C531 | CAP | 22 µF 20% 25 V X5R 0805 | LM7705 COUT | | SNVS420D 6.5 |
| C512, C532 | CAP | 100 nF 16 V X7R 0402 | LM7705 output noise | | SNVS420D 10.1 |
| C513, C533 | CAP | 10 µF 10% 10 V X5R 0603 | LM7705 VDD bulk | | SNVS420D Figure 36 C9 |
| C514, C534 | CAP | 100 nF 16 V X7R 0402 | LM7705 VDD pin | | SNVS420D Figure 36 C10, Section 9 |
| C548 | CAP | 2.2 µF 10% 16 V X5R 0603 | +3V3_ANA bulk shared by U502 and U503 | | SLOS930C 8.1.1, power_tree.md 5 |
| C541 to C544 | CAP | 100 nF 16 V X7R 0402 | U501 AVDD pins 16, 22, 33, 34 | | SBAS533E 9.3.3 |
| C545, C546 | CAP | 100 nF 16 V X7R 0402 | U501 DRVDD pins 1, 48 | | SBAS533E 9.3.3 |
| C547 | CAP | 100 nF 16 V X7R 0402 | U501 VCM pin 23 | | SBAS533E Figure 9-1 |
| R541 to R545 | RES | 22 Ω 1% 0402 | Series resistors on RESET, SCLK, SDATA, SEN and SDOUT | | SBAS533E Figure 9-1 |

The BAV99 symbol, pin table and SOT-23 footprint and the LQW18A footprint are in docs/part_verification/phase3 (BAV99_SOT23_pins.csv and G_adc_parts.json).

## Connections and values

### Input and termination

J501 feeds channel A of the ADC and J502 channel B, as the SMA_EDGE pin table states. The four ground legs of each SMA (pin 2) go to GND. The termination Rt sits at the SMA node and the input is DC coupled as the architecture doc asks. Rt is a 1210 rated 0.5 W and Rg1 an 0603 rated 0.1 W, so that a signal generator set to 10 Vpp does not burn them.

The input has three separate limits, measured at the SMA node (calculation 9).

| Limit | At the SMA | What sets it |
|---|---|---|
| Operating full scale | plus or minus 0.5 V | 2 Vpp at the ADC |
| Every pin inside its absolute maximum | plus or minus 0.85 V | The ADC input pins at 1.9 V, reached at minus 0.88 V or plus 0.95 V in the worst case. The amplifier input follows only at about minus 2 V |
| Resistor power | plus or minus 5 V | Rt and Rg1 both reach their rated power at 5.4 V. This is a limit against burning parts and not a safe operating range |

No signal may be connected while the board is unpowered. The upper clamp diode would lift +3V3_ANA through the 205 Ω, with up to 21 mA at 5 V. U106 allows its output only 0.3 V above its input (SBVS338H 5.1 note 2) and asks for reverse current to stay below 5 percent of the rated current, 15 mA, and only briefly (6.3.7). The ADC inputs may then also sit at most 0.3 V above ground, since their limit is AVDD plus 0.3 V.

### Input clamp

Each channel has one BAV99 wired as D1 in SLOS930C Figure 9-4 (PDF page 47). The common node (pin 3, K1 and A2) sits on the summing junction of the signal side, K2 (pin 2) goes to the amplifier's positive supply and A1 (pin 1) to ground. The pin functions come from Table 2 of the Nexperia data sheet (PDF page 2). TI puts no extra resistor between the SMA and the diode. The 205 Ω gain resistor already stands between them, and it limits the clamp current, so the drawing here is the same.

TI's Vcc is +3V3_ANA on this board and TI's ground is GND. TI's amplifier has its negative supply on ground, while ours sits at minus 0.232 V, and the lower diode still goes to GND rather than to that rail. The LM7705 is built to sink the amplifier's supply current, and a clamp on its output would pull current out of it instead. Clamping to GND also helps, because the amplifier's input limit is 0.5 V below its negative supply (SLOS930C Table 6.1), which is minus 0.73 V here and only minus 0.5 V in TI's circuit.

In normal use neither diode conducts, because the summing junction stays between 0.12 and 0.49 V. The clamp matters most for negative overloads. Without it, minus 5 V at the SMA would pull the amplifier input to about minus 1.9 V, far past its limit. With it the input stops at about minus 0.88 V. That is still 0.15 V past the limit when the diode has its maximum forward voltage, and TI's own circuit has the same property. The 13 mA involved stays inside the amplifier's 20 mA input current rating even if all of it entered the pin (calculation 9).

The clamp protects the amplifier. It does not limit what the amplifier drives into the ADC (open item 1).

### Gain network and amplifier pins

The resistors are the ones in SLOS930C Figure 9-4 (PDF page 47), a DC coupled gain of 2 interface to a 0.95 V VCM ADC. Rf is 499 Ω on both sides, Rg1 205 Ω and Rt 59 Ω. Rg2 is a single 232 Ω, which is Rt ∥ Rs + Rg1 as Equation 10 allows, so the two feedback dividers balance with no jumper network. Equations 7 to 10 (PDF pages 37 and 38) confirm these values give a 49.9 Ω input and 2.33 V/V from the SMA node to the amplifier outputs (calculation 1).

The architecture doc fixes the ADC full scale at 2 Vpp. I decided on December 21, 2026 that 1 Vpp at the SMA, plus 4 dBm into 50 Ω, is full scale. That is the gain of the datasheet circuit, 2.0 V/V from the SMA node to the ADC pins.

U502 and U503 are used mirrored. The signal enters the IN− side, with Rf1 from FB+ (pin 4) to IN− (pin 3) and Rf2 from FB− (pin 1) to IN+ (pin 2). A positive input then raises OUT− (pin 11), which drives INP, so a positive voltage gives a positive ADC code. The two halves of the amplifier are the same, so the gain is that of the unmirrored circuit. The change was made on December 21, 2026, before layout. OUT+ and OUT− run the same way round the package as INP and INM of U501, so the pairs crossed in every placement. The net names keep their meaning for the ADC side. CHx_OUTP comes from OUT− and CHx_OUTN from OUT+ (pin 10), and in the same way CHx_FBP is on FB− and CHx_FBN on FB+. Rf connects at the FB pins, which duplicate the outputs next to the inputs for exactly this purpose (SLOS930C 9.4.1).

PD (pin 12) follows +1V8_AVDD through 10 kΩ (R514, R534). This departs from SLOS930C 8.1.1 and 8.3.2.1, which tie PD to the positive supply when only enabled operation is wanted. The reason is the power down. U105 and U106 are disabled together, but AVDD carries 105 mA on about 1.4 µF and falls in tens of microseconds, while +3V3_ANA has about 34 µF and keeps the amplifiers running for about 0.35 ms. They would drive their output common mode into an ADC whose inputs may not exceed AVDD plus 0.3 V. With PD on AVDD they stop as AVDD falls. PD needs 1.7 V above Vs− to be on, 1.49 V at most, and AVDD is at least 1.77 V, which leaves 0.28 V (calculation 10). SLOS930C 8.3.2.1 itself says the threshold suits 1.8 V logic, and Figure 6-56 shows no useful difference in supply current. The 10 kΩ limits the current into PD to about 0.13 mA while AVDD is up and Vs+ is not.

The thermal pad (pin 17) is isolated from the die and goes to GND (SLOS930C 9.3). Vs+ (pins 5 to 8) is +3V3_ANA and Vs− (pins 13 to 16) is the channel's minus 0.232 V rail.

### Output filter and ADC input network

The architecture asks for a third order low pass around 50 MHz and a small RC network at the ADC inputs. SLOS930C Figure 9-4 contains a third order ladder of 35.7 Ω, 33 pF across the pair, 250 nH in each line, 180 pF across the pair and 442 Ω across the pair, which TI describes as a 20 MHz Bessel response with 0.85 V/V insertion loss. My simulation of that ladder gives minus 3 dB at 19.7 MHz and 0.861 V/V, which matches. I frequency scaled it to 50 MHz by multiplying every L and C by 20/50, kept the resistors, and then made three changes (calculation 4).

1. The second shunt capacitor is split into two capacitors from each line to GND. SBAS533E 8.3.1.1 asks for a common mode impedance below 50 Ω for the sampling switch currents, and a capacitor across the pair offers none. Two 120 pF to GND give the same differential value as 60 pF across, and at 125 MHz each input then sees 15 Ω in series with 10.6 Ω of capacitive reactance, about 18 Ω of common mode impedance.
2. The ADC side capacitance of about 7 pF (ADC input and the R-C-R) is taken out of that capacitor, so 72 pF across became 60 pF across.
3. The 6.2 Ω isolation resistor of Figure 9-4 is replaced by the network SBAS533E Figure 8-6 recommends below 150 MHz, 15 Ω in series with each input and 25 Ω, 3.3 pF, 25 Ω across the pins. SBAS533E 8.3.1.1 asks for 5 to 15 Ω in series and suggests this external R-C-R for better glitch filtering. 24.9 Ω is the nearest E96 value to 25 Ω.

The result is minus 3 dB at 50.6 MHz, a group delay flat within 0.15 ns up to 40 MHz, 4.8 dB of attenuation at 62.5 MHz and 16.4 dB at 125 MHz. Plus or minus 5 percent on the L and C values moves the corner between 48.3 and 52.9 MHz. The response type is TI's Bessel, which favors step response over stopband attenuation. I confirmed it on December 21, 2026.

### Output common mode

The ADC's VCM pin (pin 23) has 0.1 µF to GND (SBAS533E Figure 9-1) and feeds each amplifier's Vocm pin through 100 Ω with 10 nF at the pin, as SLOS930C Figure 9-4 shows (R11 and C3). VCM can supply 4 mA (SBAS533E Table 7.7). Each Vocm input is 47 kΩ to the amplifier's midsupply of 1.53 V (SLOS930C Table 6.5), so the two together push about 26 µA into the VCM node. SBAS533E does not say whether VCM can sink current, so R546, 10 kΩ from ADC_VCM to GND, draws 95 µA and VCM always sources. The worst case common mode error at the ADC pins is minus 39 to plus 22 mV against the plus or minus 50 mV SBAS533E Table 7.3 allows (calculation 5).

SLOS930C Figure 9-4 has a misprint, which SLOS375B Figure 9-4 (PDF page 48) repeats. The node between R11 and C3 is labelled Vcc. Read literally it would join the ADC's 0.95 V output to the amplifier supply. It must read Vocm, because the 0.95 V drives that pin and Vocm has no other source in the figure. The sheet is drawn that way.

### Negative rail

Each LM7705 uses the capacitors power_tree.md section 5 fixes from SNVS420D Section 6.5, which are 4.7 µF flying (nearest standard value to the 5 µF test value), 22 µF reservoir and 22 µF output, plus 100 nF on the output for noise (Section 10.1). SD (pin 3) goes to GND, which keeps the part on (pin functions, PDF page 3). VSS (pins 2 and 5) is GND. VDD (pin 4) is +3V3_ANA with its own 10 µF and 0.1 µF as SNVS420D Figure 36 (PDF page 19) shows. power_tree.md section 5 now cites the same figure.

SNVS420D Figure 36 also has a 120 Ω ferrite and a 470 nF capacitor at the output. Both are left out on purpose. The figure is an evaluation layout that feeds an off board load, while here each LM7705 sits beside its amplifier. The ferrite would put impedance between the 22 µF and the amplifier's Vs− pins, and it filters nothing useful, because the ripple is 4 mVpp at 92 kHz (SNVS420D Table 6.5) and the amplifier's Vs− rejection there is about 84 dB (SLOS930C Figure 6-42), which leaves under 0.3 µV against the ADC's 122 µV step. The 100 nF that Section 10.1 suggests takes the place of the 470 nF.

The supply across each amplifier is 3.3 V plus 0.232 V, inside the 2.7 to 5.4 V operating range (SLOS930C Table 6.3), and VDD with respect to VOUT is 3.53 V, inside the 3.23 to 5.48 V the LM7705 needs (SNVS420D Table 6.3). Each LM7705 carries about 14 mA, inside the 20 mA its output specification covers (calculation 8).

### Amplifier decoupling

Each THS4541-Q1 gets one 0.1 µF at its Vs+ pins and one at its Vs− pins, because SLOS930C 8.1.1 asks for these capacitors on each supply when a split supply is used. The 2.2 µF C548 on +3V3_ANA is shared by both amplifiers, as SLOS930C 8.1.1 and power_tree.md 5 allow. The LM7705 output capacitor serves as the larger capacitor on each negative rail. I also fitted the optional 0.1 µF from Vs+ to Vs− that SLOS930C 8.1.1 says improves second harmonic distortion in bipolar operation.

### ADC supplies, grounds and pads

AVDD (pins 16, 22, 33, 34) is +1V8_AVDD from U105. DRVDD (pins 1, 48) is +1V8_DRVDD from its own TPS7A2018, U108 on the Power sheet, which is enabled together with the 2.5 V supply of bank 15 (power_tree.md 3 and 7). Each of the six supply pins gets its own 0.1 µF as SBAS533E 9.3.3 recommends. SBAS533E asks for no bulk capacitor at DRVDD. Section 9.3.3 names only the 0.1 µF near each pin, and Sections 9.3.3 and 9.4.1.2 say the ADC includes internal decoupling, so little external decoupling is needed. U108's own 1 µF output capacitor is on the Power sheet. AGND, DRGND and the exposed pad (pin 65, connected to DRGND inside) go to the single GND, since SBAS533E 9.4.1.1 finds one ground plane sufficient when the sections are partitioned and 9.4.1.3 asks for the pad to be soldered to the ground plane. Pins 38, 39, 58 and 59 are NC and must float (Table 6-1, PDF page 6), so they carry No ERC markers.

### Clock input

CLKP (pin 25) and CLKM (pin 26) take ADC_CLK_P and ADC_CLK_N directly. Sheet 06 already holds the 100 Ω across the line and the two 0.1 µF series capacitors in the order SBAS533E Figure 8-11 (PDF page 55) shows, with the termination on the oscillator side of the capacitors so the LVDS output keeps its 100 Ω load, and those three parts are placed at U501. Nothing else belongs at the ADC pins. The clock input needs the following.

- AC coupling, because the inputs are biased to VCM through internal 5 kΩ resistors (8.3.2, Figure 8-13).
- About 0.7 Vpp differential for an AC coupled LVDS source (Table 7.3, PDF page 10).
- A duty cycle of 35 to 65 percent with low speed mode disabled (Table 7.3).
- Pin voltages between minus 0.3 V and AVDD plus 0.3 V, and no clock while AVDD is off (Table 7.1 and its note 2). power_tree.md 7 handles the power down order.

### Control pins, reset and serial interface

The ADC runs in serial interface mode with the FPGA driving RESET, because only that mode reaches the high performance setting (register 03h, Table 7-3), the test patterns needed to align the LVDS capture, the data format and the power down bits (Table 8-9).

- CTRL1, CTRL2 and CTRL3 are strapped to GND. TI's own example ties them to ground (SBAS533E Figure 9-1, PDF page 81). All low means normal operation (Table 8-8), the device configures itself from these pins at power up (8.5.4), and every power down mode is also reachable through register 45h, where PDN GLOBAL draws about 3 mW against 20 mW when the pins are used (8.4.1.1). Strapping also keeps the ADC out of undefined states while the FPGA is unconfigured. This frees three bank 15 pins, and interface.py no longer carries ADC_CTRL1 to ADC_CTRL3.
- RESET comes from the FPGA. In serial mode the registers must be initialized by a high pulse of 10 ns to 1 µs, at least 1 ms after AVDD and DRVDD are up. Table 7.11 gives the pulse width both a minimum and a maximum. Then RESET stays low and SEN may go active 100 ns later (8.5.6.1, Table 7.11). R547, 10 kΩ to GND, keeps RESET low while the FPGA pins float. The internal 150 kΩ pulldown (Table 6-1) cannot do it alone, because an FPGA pin may leak 15 µA (DS181 Table 3, PDF page 3). That is 2.25 V across 150 kΩ against a VIH of 1.3 V (Table 7.8), and 0.15 V across 10 kΩ. If PUDC_B enables the FPGA's configuration pullups, RESET is high during configuration, which only puts the ADC in parallel mode until the FPGA takes over (Table 6-1).
- SCLK, SDATA and SEN come from the FPGA. SCLK may run up to 20 MHz (8.5.6). SDATA and SCLK have internal pulldowns and SEN an internal pullup to AVDD (Table 7.8 notes 2 and 3). At 150 kΩ they cannot hold the lines against 15 µA of FPGA leakage either, so the levels are undefined until the FPGA is configured. That does no harm. A register write needs 16 falling edges of SCLK while SEN is low (8.5.6, PDF page 60), which an unconfigured FPGA does not make, and the firmware resets the ADC before use, which returns every register to 0.
- Each of the five lines has the 22 Ω series resistor of SBAS533E Figure 9-1.

Logic levels. Bank 15 drives LVCMOS25. Its VOH is at least VCCO minus 0.4 V, 2.07 V at the lowest VCCO, against the ADC's 1.3 V VIH, and its 0.4 V VOL is specified at the full drive current while the ADC input draws at most 10 µA, so the real low level is about a millivolt against the 0.4 V VIL (DS181 Table 8, PDF page 9, SBAS533E Table 7.8). The highest VCCO of 2.54 V stays far below the 3.9 V absolute maximum of the ADC's digital inputs (Table 7.1). Through SEN's internal pullup the FPGA pushes about 5 µA into AVDD when it drives SEN high, which is harmless.

SDOUT is a CMOS output running from DRVDD (register 00h description, PDF page 69). Its high level is only DRVDD minus 0.1 V, at least 1.67 V with DRVDD at its 1.773 V minimum (U108 holds 1.5 percent, SBVS338H PDF page 1), while LVCMOS25 needs 1.7 V (DS181 Table 8). As an LVCMOS25 input it cannot be read reliably. UG471 Table 1-55 (PDF pages 98 to 100) lets an HSTL_I_18 or SSTL18_I input sit in a bank of any VCCO, and UG471 page 50 allows INTERNAL_VREF_BANK15 = 0.90 without a VREF pin. HSTL_I_18 then switches at 1.0 V high and 0.8 V low (DS181 Table 8), which leaves 0.67 V of margin on the high level and 0.70 V on the 0.1 V low level, and its 2.8 V maximum input is well above SDOUT. So the hardware stays a direct connection through R545 and the fix is an FPGA constraint, set in Phase 5 (open item 2).

### LVDS outputs

The 15 pairs go straight to bank 15, which terminates them with DIFF_TERM. SBAS533E 9.2.2.3 says the LVDS outputs connect to the FPGA without extra parts. The ADC's 270 to 430 mV differential swing and 0.9 to 1.25 V common mode (Table 7.8) sit inside the 100 to 600 mV and 0.3 to 1.5 V an LVDS_25 input accepts (DS181 Table 11, PDF page 11), and DIFF_TERM is allowed because VCCO is 2.5 V (UG471 Table 1-55 note 1a). The ADC needs no register change for this link, because after reset every register is 0 (Table 8-9 note 1).

| Register | Setting for this board | Source |
|---|---|---|
| 00h | RESET bit 1 is a software reset. READOUT bit 0 = 1 enables SDOUT and blocks writes | SBAS533E PDF page 69 |
| 01h, F1h | Leave 0, default swing of 350 mV into 100 Ω | PDF pages 69 and 79 |
| 03h | Write 03h, high performance mode | Table 7-3, PDF page 20 |
| 29h | DATA FORMAT 00 is twos complement (default) | PDF page 70 |
| 41h | Leave 00h, DDR LVDS interface and all output buffers on | PDF page 73 |
| 42h | Bit 3 EN DIGITAL = 1 only while test patterns are used. CLKOUT edge position bits stay 00 unless capture timing needs them | PDF page 74 |
| 25h, 2Bh | Test patterns, 011 toggle or 100 ramp, for capture alignment | PDF page 70 |
| 45h | Leave 00h. Bits 6 and 5 must stay 0 for the 100 Ω termination. Bit 2 is PDN GLOBAL and bit 7 STBY | PDF page 75 |
| Low speed mode | Leave off, required from 80 to 125 MSPS | Table 7.3 |

Even bits leave on the rising edge of CLKOUTP and odd bits on the falling edge (Figure 8-21), with a latency of 16 clocks (Table 7.9). At 125 MSPS the data is valid at least 2.3 ns before and 0.35 ns after each CLKOUT edge (Table 7-1, PDF page 20).

### ADS4225 fallback

All 15 pairs stay routed so the ADS4225 fits, as decided in docs/design_log.md. On the ADS4225 pins 40, 41, 60 and 61 (ADC_DA0 and ADC_DB0 here) are NC and must float (Table 6-1, PDF page 6), and its data moves up by two bits on the remaining pairs (Figures 6-1, 6-2). In that build the FPGA must leave DIFF_TERM off on ADC_DA0 and ADC_DB0, so those pins see only an open trace.

## Calculations

The script is not in this repository.

### 1. Gain network (SLOS930C Eq. 7 to 10, PDF pages 37 and 38)

With Rf = 499 Ω, Rs = 50 Ω and a target Av of 2.35 V/V (TI's figure) Equation 7 gives Rt = 59.2 Ω, Equation 9 gives Rg1 = 203 Ω and Equation 10 gives Rg2 = 230 Ω. Avmax is 18.2 V/V (Eq. 8), above the target. TI's standard values are 59 Ω and 205 Ω. Rg2 = Rt ∥ Rs + Rg1 = 59 × 50 / 109 + 205 = 232.1 Ω, so 232 Ω (E96).

Solving the ideal FDA circuit with these values gives an input impedance of 49.94 Ω at the SMA node and a gain of 2.329 V/V from that node to the differential output. Check against TI's table, Rf = 402 Ω and Av = 2 give Rt = 60.1 Ω, Rg1 = 192 Ω and Rg2 = 219 Ω, the exact values of Table 8-1.

### 2. Net gain and full scale

The filter passes (R15 / 2) / (Ro + R15 / 2) = 221 / 256.7 = 0.861 at DC, and 0.857 with the ADC input and the R-C-R included. Net gain from the SMA node to the ADC pins is 2.329 × 0.857 = 1.997 V/V. A 2 Vpp full scale (SBAS533E Table 7.7) then needs 1.0 Vpp at the SMA node, which is 0.354 Vrms or plus 4.0 dBm into 50 Ω.

### 3. Operating point and headroom (Vocm = 0.95 V, Vs+ = 3.3 V, Vs− = minus 0.232 V)

| Condition | SMA node | Amplifier input Vic | CHx_OUTP (OUT−) | CHx_OUTN (OUT+) | ADC INP / INM |
|---|---|---|---|---|---|
| Source at minus full scale | minus 0.463 V | 0.117 V | 0.369 V | 1.531 V | 0.450 / 1.450 V |
| Source at 0 V (50 Ω) | plus 0.035 V | 0.302 V | 0.950 V | 0.950 V | 0.950 / 0.950 V |
| Source at plus full scale | plus 0.534 V | 0.486 V | 1.531 V | 0.369 V | 1.450 / 0.450 V |

The 35 mV at the SMA with a 50 Ω source is the Vocm bias current of 1.3 mA per side flowing back through Rf and Rg into the source, as SLOS930C 8.4.1.2 describes. Both sides carry the same current, so it produces no differential output. With nothing connected to the SMA the imbalance gives about plus 71 mV at the ADC, 3.5 percent of full scale.

| Limit | Requirement | This design | Source |
|---|---|---|---|
| Total supply | 2.7 to 5.4 V | 3.46 to 3.60 V | SLOS930C Table 6.3, TPS7A2033 1.5 percent, LM7705 minus 0.209 to minus 0.251 V |
| Vocm to Vs− | at least 0.94 V (minus 40 to 85 °C) | 0.95 minus (minus 0.209) = 1.159 V | SLOS930C Table 6.5, SNVS420D Table 6.5 |
| Vs+ to Vocm | at least 1.2 V | 3.25 minus 0.95 = 2.30 V | SLOS930C Table 6.5 |
| Input common mode | Vs− to Vs+ minus 1.3 V | 0.117 to 0.486 V inside minus 0.209 to 1.95 V | SLOS930C Table 6.5 |
| Output swing | Vs− plus 0.25 V to Vs+ minus 0.25 V | 0.369 to 1.531 V inside 0.041 to 3.0 V | SLOS930C Table 6.5 |

### 4. Filter (half circuit nodal analysis)

The model drives the ladder from an ideal source and loads it with the ADS4245 input read from SBAS533E Figures 8-4 and 8-5 (8 kΩ and 4 pF differential near 50 MHz, 0.75 kΩ at 200 MHz as in Table 7.7) and an inductor DCR of 0.68 Ω.

| Network | DC gain | Minus 3 dB | 40 MHz | 62.5 MHz | 75 MHz | 125 MHz | 250 MHz |
|---|---|---|---|---|---|---|---|
| SLOS930C Figure 9-4 as drawn | 0.861 | 19.7 MHz | minus 12.2 dB | minus 22.0 dB | minus 26.4 dB | minus 39.2 dB | minus 57.1 dB |
| Scaled by 20/50, no ADC load | 0.861 | 49.3 MHz | minus 1.9 dB | minus 5.0 dB | minus 7.3 dB | minus 16.9 dB | minus 33.5 dB |
| Scaled, with ADC and R-C-R, 72 pF unchanged | 0.860 | 43.5 MHz | minus 2.6 dB | minus 6.1 dB | minus 8.4 dB | minus 18.1 dB | minus 35.3 dB |
| Chosen, 12 pF, 100 nH, 2 × 120 pF to GND | 0.857 | 50.6 MHz | minus 1.75 dB | minus 4.8 dB | minus 7.1 dB | minus 16.4 dB | minus 33.2 dB |

Scaled values are 33 pF × 0.4 = 13.2 pF, 250 nH × 0.4 = 100 nH and 180 pF × 0.4 = 72 pF. Taking about 7 pF of ADC side capacitance off the 72 pF leaves 65 pF. The standard values 12 pF across and 120 pF from each line (60 pF across) give the 50.6 MHz corner. The group delay of the chosen network is 5.55 ns at 1 MHz and 5.58 ns at 40 MHz. With the L and C values all 5 percent low or high the corner moves to 52.9 or 48.6 MHz, and with L and C off in opposite directions it stays between 48.3 and 52.7 MHz.

### 5. Common mode at the ADC pins

- Vocm pin current is (1.534 V midsupply minus 0.95 V) / 47 kΩ plus 0.7 µA bias = 13.1 µA, a 1.3 mV drop in the 100 Ω (SLOS930C Table 6.5).
- Vocm gain is 0.975 to 0.995 (Table 6.5). Read about midsupply that is plus 2.9 to plus 14.6 mV, read about ground minus 4.8 to minus 23.8 mV.
- R546 draws 0.95 V / 10 kΩ = 95 µA against the 26 µA pushed in, so VCM supplies about 69 µA of its 4 mA. While the amplifiers are off it supplies the full 95 µA.
- Common mode offset is plus or minus 5.8 mV (minus 40 to 85 °C).
- The ADC draws 1.5 µA/MSPS per pin, 187.5 µA at 125 MSPS (SBAS533E Table 7.7), through 35.7 + 0.7 + 15 Ω, a 9.7 mV drop.

Worst case minus 39.2 to plus 21.7 mV against VCM plus or minus 50 mV (SBAS533E Table 7.3).

### 6. ADC pins in overdrive

SLOS930C 7.3 (PDF page 26, Equations 2 and 3) shows the common mode loop keeping the outputs symmetric about Vocm, so the high output stops at 2 Vocm minus the level where the low output clips. The first issue used the 0.2 V headroom of Table 6.6 for that level. That figure is for linear operation. In Figure 6-30 (PDF page 15) the outputs of an overdriven amplifier on a 3 V supply reach 2.80 to 2.86 V differential, which is only 70 to 100 mV from each rail.

| Case | Vs− | Headroom | Common mode | Outputs | ADC pin |
|---|---|---|---|---|---|
| Typical | minus 0.232 V | 100 mV | 0.950 V | minus 0.13 and 2.03 V | 1.88 V |
| Typical | minus 0.232 V | 75 mV | 0.950 V | minus 0.16 and 2.06 V | 1.90 V |
| Worst | minus 0.251 V | 75 mV | 0.972 V | minus 0.18 and 2.12 V | 1.96 V |

The absolute maximum is 1.9 V (SBAS533E Table 7.1, the lower of 1.9 V and AVDD plus 0.3 V). There is no margin, and the worst case passes the limit by about 60 mV (open item 1).

Below clipping the pins follow the input. At 1.0 V per volt on each pin, a common mode of 0.972 V and 2 percent of gain error, a pin reaches 1.9 V at 0.91 V either side of the 35 mV balance point, which is minus 0.88 V or plus 0.95 V at the SMA. The sheet states plus or minus 0.85 V.

### 7. Logic levels

| Path | Driver | Receiver | Margin |
|---|---|---|---|
| RESET, SCLK, SDATA, SEN high | LVCMOS25 VOH ≥ VCCO minus 0.4 = 2.065 V (VCCO 2.465 V) | VIH 1.3 V | 0.77 V |
| Same, low | VOL 0.4 V at the full IOL. At DRIVE 4 the output resistance is at most 0.4 V / 4 mA = 100 Ω, and 10 µA gives 1 mV | VIL 0.4 V | about 0.4 V |
| Same, maximum | VCCO max 2.535 V (TLV73325 1.4 percent) | Abs max 3.9 V | 1.37 V |
| SDOUT as LVCMOS25 | VOH ≥ DRVDD minus 0.1 = 1.673 V | VIH 1.700 V | minus 0.027 V, fails |
| SDOUT as HSTL_I_18, VREF 0.90 V | VOH ≥ 1.673 V, VOL ≤ 0.1 V | VIH 1.0 V, VIL 0.8 V | 0.67 V and 0.70 V |
| LVDS data and CLKOUT | VOD 270 to 430 mV, VOCM 0.9 to 1.25 V | VIDIFF 100 to 600 mV, VICM 0.3 to 1.5 V | inside both |

Sources are DS181 Table 8 (PDF page 9) and Table 11 (PDF page 11), SBAS533E Tables 7.1 and 7.8, power_tree.md for VCCO 15 and SBVS338H for DRVDD.

### 8. Supply currents

| Item | Value | Source |
|---|---|---|
| THS4541-Q1 quiescent | 11 mA maximum over temperature | SLOS930C Table 6.5 |
| Amplifier output load | Vocm bias 2 × 1.3 mA to GND, differential load 1.16 V / 513 Ω = 2.3 mA peak | calculation 3 |
| Vs+ current per channel | about 16 mA | sum |
| Vs− current per channel, LM7705 load | about 14 mA, inside the 20 mA SNVS420D Table 6.5 covers. 14 mA × 1.3 Ω ZOUT = 18 mV | SNVS420D Table 6.5 |
| LM7705 input | about 14 mA (98 percent current efficiency) plus 0.15 mA | SNVS420D Table 6.5 |
| +3V3_ANA total | 2 × 30 mA plus 40 mA for the 125 MHz oscillator, about 100 mA | power_tree.md 1, 5, 8 |

The total meets the 0.1 A budget of power_tree.md for +3V3_ANA with nothing to spare. U106 is a 300 mA part, and its 0.22 W dissipation estimate in power_tree.md 3 already assumes 0.1 A. ADC power is 189 mW analog and 179 mW digital (SBAS533E Table 7.7), about 9 °C of rise at 23.9 °C/W (Table 7.4).

### 9. Input overload and the clamp

The script is not in this repository. It forces a voltage at the SMA node, puts the saturated outputs at minus 0.16 and 2.06 V (calculation 6) and gives the amplifier's internal back to back input diodes an assumed 0.7 V. The BAV99 has its maximum forward voltage, 855 mV at 10 mA and 1 V at 50 mA (data sheet Table 7, PDF page 4). The amplifier inputs may range from minus 0.73 to plus 3.8 V and carry 20 mA (SLOS930C Table 6.1, PDF page 4). Section 8.3.3 allows 15 mA through the internal diodes.

| SMA node | IN− without D501 | IN− with D501 | Internal diodes with D501 | D501 | Rg1 | Rt |
|---|---|---|---|---|---|---|
| plus 5 V | plus 2.47 V | plus 2.47 V | 7.1 mA | 0 mA | 31 mW | 0.42 W |
| minus 5 V | minus 1.89 V | minus 0.88 V | 0.8 mA | 13.4 mA | 83 mW | 0.42 W |

Rg1 reaches the 62.5 mW of an 0402 at minus 4.4 V, so it is an 0603 rated 0.1 W, which it reaches at 5.4 V. Rt reaches 0.5 W at 5.4 V as well.

IN− leaves its absolute maximum at about minus 2.0 V at the SMA (minus 0.709 V with the LM7705 at minus 0.209 V) or minus 2.15 V (minus 0.732 V, typical rail). The ADC pins reach their limit long before that (calculation 6), so they set the input range.

The upper diode starts to conduct only above about 8 V at the SMA. The two diodes add at most 3 pF at the summing junction (1.5 pF each, Table 7). With Rg2 and Rf in parallel at 158 Ω that is a pole at 335 MHz, well above the 50 MHz signal band.

Two statements of earlier issues were wrong. The first said the internal diodes alone made plus or minus 5 V safe, which checked the current and not the voltage limit. The second gave the ADC pins a 90 mV margin in overdrive, which used the linear headroom.

### 10. PD from +1V8_AVDD

| Check | Value | Source |
|---|---|---|
| PD needed for on | Vs− plus 1.7 V, at most minus 0.209 plus 1.7 = 1.491 V | SLOS930C Tables 6.5 and 6.6, SNVS420D Table 6.5 |
| PD available | 1.8 V less 1.5 percent, 1.773 V, less 0.5 mV for 50 nA in 10 kΩ | SBVS338H PDF page 1, SLOS930C Table 6.6 |
| Margin | 0.28 V, and 0.07 V before the LM7705 has started | |
| Certain off | below Vs− plus 0.7 V, 0.45 V | SLOS930C Table 6.6 |
| Typical switching point | 1.1 to 1.3 V above Vs−, about 0.9 to 1.1 V on AVDD | SLOS930C Figure 6-56, PDF page 20 |
| +3V3_ANA, 3.3 to 2.47 V | 34 µF at 80 mA, 0.35 ms, until 2.7 V is left across the amplifier | capacitors of sheets 01, 05 and 06, SLOS930C Table 6.3 |
| +1V8_AVDD, 1.8 to 0.45 V | 1.4 µF at 105 mA, 18 µs, or up to 0.3 ms if only the 150 Ω discharge of U105 acts | SBAS533E Table 7.7, SBVS338H Table 5.5 |

The amplifier turns off 60 ns after PD falls (Table 6.6). The ADC current fades as AVDD falls, so the real time lies between the two AVDD figures. At the typical switching point AVDD plus 0.3 V is still above the 0.95 V common mode.

## Interface

Ports from `interface.ports("sheet_05_adc")`.

| Port | Direction | Pin |
|---|---|---|
| ADC_CLK_P, ADC_CLK_N | input | U501 pins 25, 26 |
| ADC_DA0_P/N to ADC_DA12_P/N | output | U501 pins 41/40, 43/42, 45/44, 47/46, 51/50, 53/52, 55/54 |
| ADC_DB0_P/N to ADC_DB12_P/N | output | U501 pins 61/60, 63/62, 3/2, 5/4, 7/6, 9/8, 11/10 |
| ADC_CLKOUT_P, ADC_CLKOUT_N | output | U501 pins 57, 56 |
| ADC_RESET, ADC_SCLK, ADC_SDATA, ADC_SEN | input | R541 to R544, then U501 pins 12 to 15 |
| ADC_SDOUT | output | R545, from U501 pin 64 |

Power nets used are +1V8_AVDD, +1V8_DRVDD, +3V3_ANA and GND from interface.POWER_NETS, plus the sheet only power ports -0V23_CH1 and -0V23_CH2.

FPGA constraints for Phase 5.

- LVDS_25 with DIFF_TERM TRUE on the 15 pairs, ADC_CLKOUT on a clock capable pair (architecture doc). For an ADS4225 build, DIFF_TERM FALSE on ADC_DA0 and ADC_DB0.
- ADC_RESET is pulsed high for 10 ns to 1 µs, not longer (SBAS533E Table 7.11).
- LVCMOS25 on ADC_RESET, ADC_SCLK, ADC_SDATA and ADC_SEN. DRIVE 4 and SLEW SLOW are suggested, to be checked against the SCLK edge in Phase 5.
- HSTL_I_18 on ADC_SDOUT with INTERNAL_VREF_BANK15 = 0.90. SDOUT is high impedance while READOUT is 0, so the logic ignores the pin then.
- The bank's VREF pins become normal I/O with INTERNAL_VREF (UG471 page 50).

## Layout notes

- Each SMA lands on a 50 Ω line with Rt at the connector. Rg1 and Rg2 sit at the amplifier with minimal trace on their summing junction side, and Rf goes on the FB pins with no extra trace (SLOS930C 9.4.1).
- D501 and D502 sit right at the summing junction, on the amplifier side of Rg1, with a direct via to GND at pin 1 and the +3V3_ANA capacitor close to pin 2.
- Open the ground plane L2 under the amplifier's input and output pins (SLOS930C 9.4.1). TI asks to open the power plane as well. It stays closed as our own choice, because L4 lies more than 1 mm below in the chosen stack.
- The 0.1 µF amplifier supply capacitors go within 0.1 inch of the pins with short wide connections. C548 may sit farther away (SLOS930C 8.1.1).
- Each LM7705 sits next to its amplifier with CFLY, CRES and COUT on short traces, laid out like SNVS420D Figure 35, since the part is sensitive to the resistance to its capacitors (Section 10.1). The DC bias of the 4.7 µF CFLY is checked, because Section 6.5 characterizes 5 µF. YAGEO's typical curve shows a loss of about 5 percent at 3.3 V, which leaves about 4.5 µF, or 4.0 µF with the 10 percent tolerance. By Equation 4 (PDF page 16) the pump's resistance then rises from 2.2 to 2.7 Ω, which costs about 8 mV at 14 mA ahead of the post regulator. The part is accepted on that estimate, since SNVS420D gives no minimum for CFLY.
- Keep the P and N halves of the filter symmetric, return C502 and C503 to the same ground area, and put R509, R510 and the R-C-R right at U501's input pins.
- Route INP and INM of each channel as a close pair and perpendicular to the clock pair (SBAS533E 9.4.1.4). One ground plane, with analog, digital and clock areas partitioned (9.4.1.1).
- U501's 0.1 µF capacitors go very close to their supply pins (9.4.1.2). The exposed pad is soldered to GND with a via array as SLOA122 and SLUA271 describe (9.4.1.3). The THS4541 pads also go to GND.
- Route the 15 LVDS pairs as 100 Ω differential pairs to bank 15, matched to ADC_CLKOUT within 30 ps and accepted within 100 ps (docs/layout_plan.md section 5). At 125 MSPS the window is 2.3 ns setup and 0.35 ns hold at minimum (Table 7-1). Table 7.3 asks for at most 5 pF on each output, which this link cannot meet, because an FPGA pin alone may be 8 pF (DS181 Table 3). Section 9.2.2.3 still allows a direct FPGA connection, and Table 7.9 notes 2 and 4 characterize the timing at 5 pF through a 100 Ω line. The extra capacitance may therefore cost part of the window, which has to be checked in timing.
- R541 to R544 go at the FPGA end of their lines and R545 at U501 pin 64, as source series resistors. R547 goes at U501 pin 12.
- R601, C603 and C604 on sheet 06 go at U501's clock pins.

## Decided on December 21, 2026

- Full scale is 1 Vpp at the SMA, with the gain of 2 as drawn.
- The filter stays TI's Bessel response.
- One BAV99,215 per channel, D501 and D502, wired as SLOS930C Figure 9-4 shows.
- The LM7705 VDD capacitors follow SNVS420D Figure 36, and power_tree.md cites it.
- DRVDD comes from U108, enabled together with the bank 15 supply. This resolves the earlier question about the ADC driving bank 15 while it was unpowered, because DRVDD and VCCO 15 now rise and fall together (power_tree.md 3).
- ADC_CTRL1 to ADC_CTRL3 are out of interface.py.
- L501 to L504 have a footprint, MURATA_LQW18A_0603, from the land pattern in JELF243A P.7/11.
- The question whether the ADC's VCM pin can sink current is closed. R546 makes it source at all times.
- PD of both amplifiers follows +1V8_AVDD, after the independent review.
- R547 pulls RESET low, because the FPGA's leakage could lift it past VIH.

## Open items

1. ADC inputs in overdrive, decided on December 21, 2026. I accepted the present values with a stated limit of 0.85 V either side of ground at the SMA. The options are kept here for reference. Above about 0.9 V at the SMA, 5 dB over full scale, the ADC pins can reach 1.88 to 1.96 V against their 1.9 V absolute maximum (calculation 6). D501 and D502 do not help here. There are three ways to go.

   - Accept it. Nothing changes, and the board documents plus or minus 0.85 V as the safe input.
   - Clamp the ADC pins. A clamp diode to AVDD does not work, because the worst pin voltage is only 0.19 V above the lowest AVDD. The BAT54S, a low drop Schottky pair, needs up to 0.24 V for 0.1 mA (its data sheet Table 7), so it would hardly conduct. A useful clamp needs a rail near 1.6 V that the board does not have. Its capacitance, up to 10 pF per diode and 20 pF per line, would pull the filter corner from 50.6 to 43.6 MHz unless the 120 pF capacitors drop to 100 pF. That capacitance changes with voltage and so adds distortion, for which I found no published figure.
   - Trade amplifier gain for filter loss. With R508 and R528 at 249 Ω, the four 120 pF capacitors at 130 pF, Rt 60.4 Ω, Rg1 182 Ω and Rg2 210 Ω, the full scale stays 1 Vpp, the filter stays a Bessel at 49.9 MHz with the same attenuation, and the worst pin voltage falls to 1.86 V. It costs no parts. The amplifier drives 322 Ω instead of 515 Ω, which SLOS930C Figure 6-34 puts at about 3 dB more third harmonic and 1 dB more second harmonic at 10 MHz, both still near minus 89 dBc.

   The third option is the cleanest. It removes the violation with five changed values per channel, and the ADC is the costliest and scarcest part on the sheet. It is calculated only and not drawn. Keeping the present values, the first option, is acceptable with the input limit stated.
2. SDOUT, closed on December 21, 2026. ADC_SDOUT is read as HSTL_I_18 with INTERNAL_VREF_BANK15 = 0.90, which UG471 Table 1-55 and page 50 allow. Vivado's design rule check and the placement of a test design accept it (design_log.md, Phase 5 pin check in Vivado). Vivado does not notice a missing internal reference, so every design must keep that constraint.
