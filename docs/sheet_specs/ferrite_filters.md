# Ferrite bead filters FB101, FB102 and FB103

Note of December 21, 2026. The FB101 filter below is no longer on the board, because ADC DRVDD now comes from its own LDO (U108). The FB102 and FB103 results are used on the Power sheet.

Phase 4 sheet spec, December 21, 2026. This file sizes the capacitors around the three BLM18PG121SN1D beads that power_tree.md section 6 places on +1V8_DRVDD and +1V8_VCCADC. Every number comes from Murata's own SPICE netlist for the bead, Samsung's published DC bias and impedance data for the capacitors, and the script named in section 4. Nothing here has been measured on a board.

## 1. Result

FB101 needs a damped output. With plain ceramics the bead and the output capacitors resonate with 13 to 23 dB of peaking, so the recommended network adds a 0.56 Ω resistor in series with the 10 µF bulk capacitor. That holds the peak to 2.2 dB at 57 kHz, and to 3.0 dB in the worst tolerance corner, with no extra DC drop.

| FB101 result | Value |
|---|---|
| LC resonance, recommended network | 51 kHz from 0.87 µH and 11.2 µF effective, gain peak 2.2 dB at 57 kHz, Q about 1.3 |
| Worst tolerance corner | 3.0 dB peak, resonance between 45 and 82 kHz |
| Attenuation at 2.0 MHz, bead input to DRVDD | 51.2 dB nominal, 45.7 dB worst corner |
| Attenuation at 2.5 MHz, bead input to DRVDD | 56.4 dB nominal, 50.5 dB worst corner |
| Attenuation from the U102 output with the 10 µF input capacitor and a 10 nH feed | 78.7 dB at 2.0 MHz, 81.4 dB at 2.5 MHz |
| DC drop at 120 mA | 4.8 mV typical, 6.0 mV at the 0.05 Ω maximum, about 7.4 mV if the bead warms to 85 °C |

| FB101 part | Position | Value | Voltage | Dielectric | Size | Data used |
|---|---|---|---|---|---|---|
| C_in | FB101 input pad to GND, on +1V8 | 10 µF | 16 V | X5R or X7R | 0805 | CL21A106KOQNNN, 9.08 µF at 1.8 V |
| C_pin, two | One at DRVDD pin 1 and one at DRVDD pin 48, to DRGND | 0.1 µF | 16 V | X7R | 0402 | CL05B104KO5NNN, 0.100 µF at 1.8 V |
| C_b | +1V8_DRVDD near the ADC, to GND | 2.2 µF | 16 V | X5R | 0603 | CL10A225KO8NNN, 1.875 µF at 1.8 V |
| R_d | Damping leg, in series with C_d | 0.56 Ω, 1 percent | Any rating, it carries only ripple | Thick film | 0402 or 0603 | Ideal resistor plus 0.5 nH |
| C_d | Damping leg, from R_d to GND | 10 µF | 16 V | X5R or X7R | 0805 | CL21A106KOQNNN, 9.08 µF at 1.8 V |

FB102 with only the UG480 capacitors resonates at about 165 kHz with a 20 dB peak (Q about 10). It still gives 43.4 dB of attenuation at 2.0 MHz and 47.4 dB at 2.5 MHz. Nothing should be added on the +1V8 side of FB102 as long as its input pad sits on the VCCAUX copper beside a VCCAUX decoupling capacitor. Section 6.2 shows that an input capacitor leaves the peak where it is, and that a small one fed through a trace makes the 2 MHz attenuation worse. The peak sits on the VCCADC side. I recommend the same 0.56 Ω and 10 µF damping pair as FB101 across VCCADC and GNDADC, which lowers the peak to 1.6 dB at 30 kHz (2.7 dB worst corner) and leaves the 2.0 to 2.5 MHz attenuation unchanged. This pair goes beyond what UG480 shows, so it is a design choice of its own.

| FB102 and FB103 result | UG480 capacitors only | With the damping pair |
|---|---|---|
| LC resonance | 166 kHz from 1.74 µH (both beads) and 0.53 µF effective | Damped, gain peak at 30 kHz |
| Gain peak | 20.3 dB, Q about 10, worst corner 21.8 dB | 1.6 dB, worst corner 2.7 dB |
| Attenuation at 2.0 MHz | 43.4 dB nominal, 38.3 dB worst corner | 43.8 dB nominal, 38.9 dB worst corner |
| Attenuation at 2.5 MHz | 47.4 dB nominal, 42.3 dB worst corner | 47.7 dB nominal, 42.7 dB worst corner |
| DC drop at 25 mA through FB102 and FB103 | 2.0 mV typical, 2.5 mV maximum | Same |

| FB102 part | Position | Value | Voltage | Dielectric | Size | Data used |
|---|---|---|---|---|---|---|
| None | +1V8 side of FB102 | Nothing added | | | | Section 6.2 |
| C 470 nF | VCCADC to GNDADC at the balls | 470 nF | 10 V | X7R | 0402 | CL05B474KP5NNN, 0.429 µF at 1.8 V |
| C 100 nF | VCCADC to GNDADC, closest to the balls | 0.1 µF | 16 V | X7R | 0402 | CL05B104KO5NNN, 0.100 µF at 1.8 V |
| R_d2, recommended addition | Damping leg, in series with C_d2 | 0.56 Ω, 1 percent | Any rating | Thick film | 0402 or 0603 | Same line as FB101 R_d |
| C_d2, recommended addition | Damping leg, from R_d2 to GNDADC | 10 µF | 16 V | X5R or X7R | 0805 | CL21A106KOQNNN, 9.08 µF at 1.8 V |

The damping legs work at 30 to 60 kHz, where a few nH of trace makes no difference. They can sit a short distance from the ADC pins or outside the BGA field, while the 0.1 µF and 470 nF parts keep the places next to the pins and balls. Both filters add about 33 µF nominal to the +1V8 rail, which moves the section 2 total from about 90 µF to about 123 µF, still inside the 10 to 200 µF that SLVSAG7F Table 9-2 allows for 2.2 µH.

## 2. Bead model

The model is Murata's SPICE netlist for the BLM18PG121SN1. The trailing D in BLM18PG121SN1D only selects taping (JENF243A, item 2, code 9), so the netlist covers the fitted part.

| Item | Netlist | Cross check |
|---|---|---|
| File | BLM18PG121SN1.mod | BLM18PG121SN1.s2p |
| Archive | BLM18-n-v22 ZIP, the file inside is dated June 8, 2026 | BLM18-s-v22 ZIP, the file inside is dated June 8, 2026 |
| Murata page | SPICE Model, Ferrite Beads, page marked Last Update 9/8/2026 | S-Parameter, Ferrite Beads, page marked Last Update 9/8/2026 |
| Page URL | https://www.murata.com/en-us/tool/data/spicedata/netlist-ferritebead | https://www.murata.com/en-us/tool/data/sparameterdata/sparameter-ferritebead |
| Download URL | https://www.murata.com/-/media/webrenewal/tool/netlist/ferritebeads/v22/blm18-n-v22.ashx | https://www.murata.com/-/media/webrenewal/tool/sparameter/ferritebeads/v22/blm18-s-v22.ashx |
| Conditions stated in the file | 1 MHz to 3 GHz, 25 °C, 0 A DC bias, small signal | Typical values, small signal, 20 °C, no DC current (page remark) |
| Retrieved | December 21, 2026 | December 21, 2026 |

The netlist is three parallel RL sections in series with a series resistor, with a small capacitor across the first two sections. Murata's terms limit the data to checking characteristics and circuit simulation and forbid reproducing it, so the netlist stays out of this repository and this file gives only derived figures. The netlist has 40 mΩ of DC resistance, against the 50 mΩ maximum in the reference specification. Below about 1 MHz it behaves as that resistance in series with 0.87 µH, the sum of its three inductances.

| Frequency | Netlist impedance | Resistive part | Reactive part | S2P file |
|---|---|---|---|---|
| 1.0 MHz | 5.46 Ω | 0.47 Ω | 5.43 Ω | Same to 0.01 Ω |
| 2.0 MHz | 10.75 Ω | 1.71 Ω | 10.61 Ω | Same to 0.01 Ω |
| 2.5 MHz | 13.29 Ω | 2.58 Ω | 13.04 Ω | Same to 0.01 Ω |
| 10 MHz | 40.34 Ω | 21.24 Ω | 34.29 Ω | Same to 0.01 Ω |
| 100 MHz | 122.95 Ω | 110.75 Ω | 53.41 Ω | Same to 0.01 Ω |

The 123 Ω at 100 MHz matches the 120 Ω rating. The S2P file agrees with the netlist to the last printed digit, so the two files describe the same characteristic and the check confirms the netlist was read correctly. It is not an independent measurement.

The resonances in this file fall between 30 and 220 kHz, below the 1 MHz bottom of Murata's stated range. There the netlist is simply 0.87 µH plus 40 mΩ, so the corner study in section 4 scales all three inductances from 0.75 to 1.25 times. That range covers the 25 percent impedance tolerance and some loss of inductance under DC current. I found no Murata data for this part under DC current. The 120 mA DRVDD load is 6 percent of the 2 A rating, and I assumed its effect stays inside the 0.75 corner.

## 3. Capacitor data at 1.8 V

Samsung Electro-Mechanics publishes chart data on its MLCC product pages at product.samsungsem.com/mlcc, one page per part number, retrieved December 21, 2026. The DC bias curve is the typical capacitance change at 25 °C measured at 1 kHz. The impedance and resistance curves are typical values at 0 V and 25 °C. The script reads the change at 1.8 V, takes the resistance curve as the ESR at each frequency, and takes the ESL from the impedance at five times the self resonance. Each capacitor and resistor also gets an assumed 0.5 nH for its pads and vias.

| Part | Value | Voltage | Dielectric | Size | Change at 1.8 V | C at 1.8 V | ESR at 100 kHz | ESR at 2 MHz | ESL |
|---|---|---|---|---|---|---|---|---|---|
| CL05B104KO5NNN | 0.1 µF | 16 V | X7R | 0402 | minus 0.5 % | 0.100 µF | 341 mΩ | 31 mΩ | 0.19 nH |
| CL05A474KP5NNN | 470 nF | 10 V | X5R | 0402 | minus 13.9 % | 0.405 µF | 144 mΩ | 21 mΩ | 0.22 nH |
| CL05B474KP5NNN | 470 nF | 10 V | X7R | 0402 | minus 8.6 % | 0.429 µF | 147 mΩ | 19 mΩ | 0.20 nH |
| CL10B474KA8NNN | 470 nF | 25 V | X7R | 0603 | plus 2.2 % | 0.480 µF | 55 mΩ | 11 mΩ | 0.28 nH |
| CL05A105KA5NQN | 1 µF | 25 V | X5R | 0402 | minus 9.8 % | 0.902 µF | 48 mΩ | 8 mΩ | 0.21 nH |
| CL10B105KA8NNN | 1 µF | 25 V | X7R | 0603 | minus 1.8 % | 0.982 µF | 50 mΩ | 9 mΩ | 0.28 nH |
| CL05A225MQ5NSN | 2.2 µF | 6.3 V | X5R | 0402 | minus 31.6 % | 1.504 µF | 35 mΩ | 7 mΩ | 0.23 nH |
| CL10A225KO8NNN | 2.2 µF | 16 V | X5R | 0603 | minus 14.8 % | 1.875 µF | 27 mΩ | 6 mΩ | 0.35 nH |
| CL10A106KP8NNN | 10 µF | 10 V | X5R | 0603 | minus 28.9 % | 7.11 µF | 8 mΩ | 4 mΩ | 0.34 nH |
| CL21A106KOQNNN | 10 µF | 16 V | X5R | 0805 | minus 9.2 % | 9.08 µF | 7 mΩ | 5 mΩ | 0.41 nH |
| CL21B106KOQNNN | 10 µF | 16 V | X7R | 0805 | minus 9.6 % | 9.04 µF | 7 mΩ | 4 mΩ | 0.37 nH |
| CL21A106KAYNNN | 10 µF | 25 V | X5R | 0805 | minus 10.4 % | 8.96 µF | 6 mΩ | 4 mΩ | 0.35 nH |

The 0603 10 µF part loses 29 percent at 1.8 V against 9 percent for the 0805 parts, which is why the 10 µF positions are 0805. The 470 nF X7R 0402 keeps 91 percent and is the one chosen for the XADC balls. Samsung lists CL10A475KO8NNN and CL21A226MAQNNN as not recommended for new designs, so no 4.7 µF 0603 or 22 µF 0805 appears here. The part numbers are the data sources. Any X5R or X7R part of the same value, voltage and size with a similar DC bias curve can go in the BOM. JLCPCB stock was not checked for this file.

## 4. Method

The scripts are not in this repository.

| Script or file | What it does |
|---|---|
| Folder | not in this repository |
| ferrite_filters.py | Reads the Murata netlist, solves it by nodal analysis at each frequency, checks it against the S2P file, builds every network in this file and writes the tables and plots |
| sem_mlcc_parse.py | Reads the chart data embedded in the saved Samsung pages and prints the capacitance at 1.8 V, ESR and ESL |
| ferrite\model\BLM18PG121SN1.mod and .s2p | Murata's files, kept out of the project because of Murata's terms |
| ferrite\out\results.txt and results.json | Every number in this file |
| ferrite\out\fb101.png and fb102.png | Transfer function plots from 10 kHz to 100 MHz |

The run command is in the docstring at the top of ferrite_filters.py, and a run takes about 3 seconds.

For FB101 the transfer function is the DRVDD voltage over the voltage at the bead input, with the bead in series and all output capacitors in parallel to ground. The input capacitor drops out of that ratio when the bead input is driven from a stiff node, so section 5.3 adds a feed from the U102 output with 3, 10 or 20 nH and 10 mΩ to show what the input capacitor does. For FB102 the transfer function is the voltage from VCCADC to GNDADC over the voltage from +1V8 to GND. The capacitors connect VCCADC to GNDADC, so FB102 and FB103 are both in series in that loop and the bead inductance doubles. The ADC and the XADC are treated as constant current loads that add no impedance.

The gain peak is the largest gain below 10 MHz. Q in the tables is that peak as a plain ratio, which equals the usual Q of a lightly damped second order low pass. Attenuation is the gain in dB with the sign turned around.

The corner study takes every combination of bead inductance times 0.75, 1 and 1.25, capacitance times 0.75, 1 and 1.1, and damping resistance times 0.95 and 1.05. The 0.75 capacitance corner covers a 10 percent tolerance stacked on the 15 percent X5R change over temperature.

## 5. FB101, +1V8_DRVDD

### 5.1 Plain capacitors

SBAS533E Section 9.3.1 asks for at least a ferrite and capacitor pi filter on DRVDD, and Section 9.3.3 asks for 0.1 µF at each supply pin. The ADS4245 has two DRVDD pins, 1 and 48 (part_verification/phase3/ADS4245_RGC_pins.csv). The bead's DC resistance of 40 mΩ is far below the 0.2 to 2 Ω characteristic impedance of these networks, so every plain choice rings.

| Output network | Gain peak | At | Q | Attenuation at 2.0 MHz | Attenuation at 2.5 MHz | Output impedance peak |
|---|---|---|---|---|---|---|
| Two 0.1 µF only | 22.6 dB | 381 kHz | 13.5 | 28.4 dB | 32.3 dB | 28.2 Ω |
| Two 0.1 µF and 1 µF 0402 | 21.3 dB | 162 kHz | 11.6 | 44.1 dB | 48.4 dB | 10.3 Ω |
| Two 0.1 µF and 10 µF 0805 | 15.6 dB | 56 kHz | 6.0 | 65.9 dB | 62.9 dB | 1.85 Ω |
| Two 0.1 µF and two 10 µF 0805 | 13.3 dB | 39 kHz | 4.6 | 72.0 dB | 69.0 dB | 1.03 Ω |
| Recommended, two 0.1 µF, 2.2 µF and 0.56 Ω with 10 µF | 2.2 dB | 57 kHz | 1.3 | 51.2 dB | 56.4 dB | 0.56 Ω |

Bringing the plain network under 6 dB needs a Q of 2, so a characteristic impedance of about 0.09 Ω against the roughly 47 mΩ of bead and capacitor resistance. That means about 100 µF behind the bead. A resistor in series with the bead would also damp it but costs DC drop. A resistor and capacitor leg in parallel with the output damps the resonance with no DC current in the resistor, so that is the method used.

### 5.2 Damping leg

The sweep keeps two 0.1 µF at the pins, puts 10 µF 0805 behind the damping resistor and tries three choices for the direct capacitor.

| Direct capacitor | Best damping resistor | Gain peak at that value | Attenuation at 2.0 MHz |
|---|---|---|---|
| None | 1.5 Ω | 0.1 dB | 29 dB |
| 1 µF 0603 X7R | 0.68 Ω | 1.3 dB | 45 dB |
| 2.2 µF 0603 X5R | 0.56 Ω | 2.2 dB | 51 dB |

Without a direct capacitor the resistor hides the 10 µF at 2 MHz and only the two 0.1 µF are left, so the attenuation falls to 29 dB. The 2.2 µF direct capacitor sets the 2 MHz attenuation and the 10 µF behind 0.56 Ω sets the damping. From 0.47 to 0.68 Ω the peak stays between 2.2 and 2.5 dB, so the choice is not sensitive to the resistor.

### 5.3 Input capacitor and the feed from U102

The ripple starts at the U102 output capacitor. FB101 sits near the ADC, so a trace or pour of some nH separates the two. This table uses the recommended output network and gives attenuation from the U102 output to DRVDD.

| Feed inductance | Input capacitor | Gain peak | Attenuation at 2.0 MHz | Attenuation at 2.5 MHz |
|---|---|---|---|---|
| 3 nH | None | 2.0 dB | 51.2 dB | 56.5 dB |
| 3 nH | 1 µF 0402 | 2.0 dB | 46.3 dB | 47.7 dB |
| 3 nH | 10 µF 0805 | 2.0 dB | 69.2 dB | 72.2 dB |
| 3 nH | 10 µF 0805 and 0.1 µF 0402 | 2.0 dB | 69.1 dB | 72.1 dB |
| 10 nH | None | 2.0 dB | 51.3 dB | 56.5 dB |
| 10 nH | 1 µF 0402 | 2.0 dB | 46.9 dB | 60.8 dB |
| 10 nH | 10 µF 0805 | 2.1 dB | 78.7 dB | 81.4 dB |
| 20 nH | None | 2.0 dB | 51.4 dB | 56.6 dB |
| 20 nH | 1 µF 0402 | 2.0 dB | 57.8 dB | 69.0 dB |
| 20 nH | 10 µF 0805 | 2.2 dB | 84.6 dB | 87.2 dB |

A 1 µF input capacitor resonates with a 3 to 10 nH feed between 1.6 and 2.8 MHz, right on the switching frequency, and can lose up to 9 dB there. A 10 µF capacitor moves that resonance to 0.4 to 0.8 MHz and adds 16 to 33 dB at 2.0 to 2.5 MHz. A 0.1 µF beside it changes the 2.0 and 2.5 MHz figures by 0.1 dB or less, so the input side gets the single 10 µF 0805. The input resonance is damped well enough that the overall peak stays near 2 dB.

### 5.4 Tolerance corners

Across the 18 corners of section 4 the recommended network peaks at 2.0 to 3.0 dB between 45 and 82 kHz. The worst peak comes with the bead at 1.25 times, the capacitors at 0.75 times and the resistor 5 percent low. The attenuation from the bead input ranges from 45.7 to 54.1 dB at 2.0 MHz and from 50.5 to 59.5 dB at 2.5 MHz, before the input capacitor's contribution.

### 5.5 DC drop

At 120 mA (SBAS533E Table 7.7, LVDS mode maximum) the netlist's 40 mΩ drops 4.8 mV and the 0.05 Ω maximum drops 6.0 mV. If the bead conductor warms to 85 °C its resistance rises by roughly 0.39 percent per °C, about 7.4 mV. From the 1.748 V worst case of U102 (section 2 of power_tree.md) DRVDD stays at 1.740 V or more, above the ADC's 1.7 V minimum. The damping resistor carries no DC current.

### 5.6 Light load operation of U102

SLVSAG7F Section 8.4.2 says the TPS62130 enters power save mode below half the inductor ripple current and then lowers its switching frequency in proportion to the load. From Equations 1 and 2 at 5 V in, each pulse lasts 144 ns on and about 256 ns off, peaks at 0.21 A and delivers about 42 nC. The pulse rate is then about the load current divided by 42 nC, 2.4 MHz at 100 mA and 240 kHz at 10 mA. With DRVDD drawing 99 mA typical the rail stays near 2 to 2.5 MHz, but with the ADC and FPGA idle the pulse rate could reach the 30 to 220 kHz band where the plain networks peak. The damped networks have no peak to excite. I did not check the ADC's DRVDD current in its power down modes.

## 6. FB102 and FB103, +1V8_VCCADC

### 6.1 UG480 capacitors

UG480 v1.11 Figure 6-1, in its on chip reference case, filters VCCAUX into VCCADC with a ferrite bead and puts 100 nF and 470 nF from VCCADC to GNDADC, with GNDADC returned to ground through a second bead. DS181 v1.27.1 Table 3 gives ICCADC as 25 mA maximum, and Figure 6-1 marks about 20 mA.

| Network | Resonance | Gain peak | Q | Attenuation at 2.0 MHz | Attenuation at 2.5 MHz |
|---|---|---|---|---|---|
| 470 nF X5R 0402 and 100 nF, FB103 shorted | 239 kHz | 21.2 dB | 11.4 | 36.8 dB | 40.9 dB |
| 470 nF X5R 0402 and 100 nF, FB102 and FB103 | 169 kHz | 20.7 dB | 10.8 | 42.9 dB | 46.9 dB |
| 470 nF X7R 0603 and 100 nF, FB102 and FB103 | 158 kHz | 22.1 dB | 12.8 | 44.3 dB | 48.3 dB |
| 470 nF X7R 0402 and 100 nF, FB102 and FB103, chosen | 165 kHz | 20.3 dB | 10.3 | 43.4 dB | 47.4 dB |

FB103 adds about 6 dB at 2 MHz because it doubles the series inductance. In the corners the chosen network peaks at 19.3 to 21.8 dB between 141 and 220 kHz. It gives 38.3 to 46.1 dB of attenuation at 2.0 MHz and 42.3 to 50.0 dB at 2.5 MHz.

### 6.2 The +1V8 side of FB102

Near the FPGA, +1V8 is the VCCAUX copper with 47 µF, two 4.7 µF and three 0.47 µF on it (power_tree.md section 2). The table models FB102 fed from that copper through 3 or 10 nH, with and without a capacitor at the bead input.

| Feed inductance | Added at the FB102 input | Gain peak | Attenuation at 2.0 MHz | Attenuation at 2.5 MHz |
|---|---|---|---|---|
| 3 nH | Nothing | 20.1 dB | 43.4 dB | 47.4 dB |
| 3 nH | 0.1 µF | 20.1 dB | 43.0 dB | 46.7 dB |
| 3 nH | 0.47 µF | 20.1 dB | 41.4 dB | 43.9 dB |
| 3 nH | 10 µF | 20.3 dB | 61.1 dB | 62.9 dB |
| 10 nH | Nothing | 20.1 dB | 43.4 dB | 47.4 dB |
| 10 nH | 0.1 µF | 20.1 dB | 41.9 dB | 44.9 dB |
| 10 nH | 0.47 µF | 20.1 dB | 33.5 dB | 33.9 dB |
| 10 nH | 10 µF | 20.9 dB | 70.9 dB | 72.3 dB |

An input capacitor does not touch the 20 dB peak, which belongs to the bead and the capacitors at the balls. A 0.1 or 0.47 µF at the input forms a series resonance with the feed between about 2 and 9 MHz and costs up to 13.5 dB at 2.5 MHz. A 10 µF would add 18 to 28 dB at 2 MHz, but the network already gives 43 dB there from the VCCAUX node, which has its own 47 µF and 4.7 µF. So nothing goes on the +1V8 side. FB102's input pad should join the VCCAUX copper directly, next to one of the VCCAUX capacitors, rather than through a long trace.

### 6.3 Damping on the VCCADC side

UG480 asks that the filter keep the noise on the reference output to 1 LSB, 250 µV. A Q of 10 multiplies any +1V8 noise near 165 kHz by 10, and section 5.6 shows the U102 pulse rate can fall into that band at light load. The options all sit across VCCADC and GNDADC, or in series with FB102, on top of the chosen UG480 capacitors.

| Option | Gain peak | At | Attenuation at 2.0 MHz | Attenuation at 2.5 MHz |
|---|---|---|---|---|
| 0.68 Ω and 2.2 µF 0603 | 5.8 dB | 75 kHz | 43.8 dB | 47.7 dB |
| 1.2 Ω and 2.2 µF 0603 | 3.7 dB | 77 kHz | 43.5 dB | 47.5 dB |
| 1.5 Ω and 2.2 µF 0603 | 3.1 dB | 83 kHz | 43.5 dB | 47.5 dB |
| 1.5 Ω and 2.2 µF 0402 6.3 V | 3.9 dB | 89 kHz | 43.5 dB | 47.5 dB |
| 0.47 Ω and 10 µF 0805 | 2.0 dB | 31 kHz | 43.9 dB | 47.8 dB |
| 0.56 Ω and 10 µF 0805, recommended | 1.6 dB | 30 kHz | 43.8 dB | 47.7 dB |
| 0.68 Ω and 10 µF 0805 | 1.2 dB | 29 kHz | 43.7 dB | 47.6 dB |
| 1.0 Ω in series with FB102 | 4.3 dB | 148 kHz | 43.4 dB | 47.4 dB |
| 2.2 Ω in series with FB102 | 0.0 dB | 65 kHz | 43.5 dB | 47.5 dB |

A series resistor would drop 25 to 55 mV at the 25 mA maximum, against 29 mV of room between the 1.739 V worst case of +1V8 and the 1.71 V minimum for VCCADC (DS181 Table 2), before the beads take their own 2.5 mV. The parallel leg costs no voltage, so it is the better choice. The 0.56 Ω and 10 µF 0805 pair is the same two BOM lines as the FB101 damping leg. In the corners it peaks at 0.9 to 2.7 dB between 26 and 41 kHz, with 38.9 to 46.5 dB of attenuation at 2.0 MHz and 42.7 to 50.3 dB at 2.5 MHz. If the BGA area is too crowded, the 1.2 Ω and 2.2 µF 0603 pair is a smaller alternative at 3.7 dB.

### 6.4 DC drop

The XADC current flows out through FB102 and back through FB103, so it sees both beads. At 25 mA the netlist gives 2.0 mV and the 0.05 Ω maximum gives 2.5 mV. VCCADC stays at 1.736 V or more, above 1.71 V.

## 7. Transfer function from 10 kHz to 100 MHz

Gain in dB. Negative values are attenuation. The FB101 columns run from the bead input except the last, which starts at the U102 output with the 10 µF input capacitor and a 10 nH feed. The plots are fb101.png and fb102.png in the out folder named in section 4.

| Frequency | FB101 plain, two 0.1 µF and 10 µF | FB101 recommended | FB101 recommended from U102 | FB102 UG480 only | FB102 recommended |
|---|---|---|---|---|---|
| 10 kHz | 0.3 | 0.2 | 0.2 | 0.0 | 0.4 |
| 20 kHz | 1.2 | 0.8 | 0.8 | 0.1 | 1.2 |
| 50 kHz | 12.0 | 2.2 | 2.0 | 0.8 | 0.2 |
| 100 kHz | minus 6.9 | 0.1 | 0.1 | 3.9 | minus 5.4 |
| 200 kHz | minus 21.5 | minus 9.5 | minus 8.4 | 6.5 | minus 12.1 |
| 500 kHz | minus 38.6 | minus 25.2 | minus 17.8 | minus 18.2 | minus 22.5 |
| 1 MHz | minus 53.0 | minus 37.6 | minus 50.2 | minus 31.0 | minus 32.4 |
| 2 MHz | minus 65.9 | minus 51.2 | minus 78.7 | minus 43.4 | minus 43.8 |
| 2.5 MHz | minus 62.9 | minus 56.4 | minus 81.4 | minus 47.4 | minus 47.7 |
| 5 MHz | minus 57.4 | minus 65.5 | minus 87.3 | minus 60.6 | minus 60.7 |
| 10 MHz | minus 49.1 | minus 53.5 | minus 75.1 | minus 73.3 | minus 73.6 |
| 20 MHz | minus 76.0 | minus 76.2 | minus 97.8 | minus 77.1 | minus 77.3 |
| 50 MHz | minus 62.5 | minus 63.2 | minus 84.8 | minus 65.4 | minus 66.3 |
| 100 MHz | minus 58.0 | minus 59.2 | minus 80.8 | minus 61.1 | minus 62.6 |

The bump near 10 MHz in the FB101 columns is the 2.2 µF part's ESL resonating against the two 0.1 µF parts. Above about 20 MHz the capacitor ESL and the assumed 0.5 nH mounting set the curve, so those rows depend on the layout more than on the bead.

## 8. Limits and open points

1. Murata's netlist is stated for 1 MHz to 3 GHz with no DC current. Below 1 MHz it reduces to 0.87 µH and 40 mΩ, and the 0.75 to 1.25 inductance corners stand in for both the extrapolation and the 120 mA bias. A check with Murata's SimSurfing DC current curves, or a measurement, would close this.
2. The 0.5 nH mounting inductance and the 3 to 20 nH feeds are assumptions until Phase 5 fixes the layout. Neither changes the resonance or the 2 MHz figures by more than a few dB.
3. The Samsung DC bias and ESR curves are typical values. Another maker's part of the same size can lose more capacitance at 1.8 V, so a substitute should be checked against its own curve.
4. The local text of the Murata reference specification carries the number JENF243A-0003AJ-01 on all twelve pages, while parts.csv, power_tree.md and design_log.md cite JENF243A-0003AC-01. The ratings used here are the same in either case, but the citation should be checked.
5. Closed on December 21, 2026. The FB102 damping pair is an addition to the UG480 network. It is on the Power sheet as R161, 0.56 Ω 5 percent, and C161, 10 µF 25 V X5R 0805, and docs/design_log.md records it. The corners in section 4 already cover a 5 percent resistor. Without the pair the filter still meets the 2.0 to 2.5 MHz attenuation above, with a Q of about 10 near 165 kHz.
