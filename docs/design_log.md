# Artix7_DAQ design log

I write one dated entry per working session, with what changed, why, and the datasheet section behind it. PDF page numbers count from the first page of the file.

## December 21, 2026. Phase 3 close and Phase 4 start

### Phase 3 close

I went with the TPS51200 package land pattern, the 0.34 mm DDR3L land and a 25 MHz crystal with margin. Phases 1 to 3 are now in three local commits.

The RTL8211F crystal is now the Lucki L327S250L11L (C5261161, Extended, 2,640 in stock). Lucki's own sheet gives 12 pF, plus or minus 10 ppm, plus or minus 20 ppm from minus 40 to 85 °C and 2 ppm first year aging, which adds up to plus or minus 32 ppm. Its ESR is 20 Ω, while the YXC part had 50 Ω and sat right at the PHY's limit. The sheet doesn't call the 20 Ω a maximum, but the approval sheet of the 22 pF version of the same crystal does. The land pattern is identical to the YXC footprint. I still gave the part its own footprint LUCKI_L327S_SMD3225_4PAD and symbol XTAL25_L327S250L11L, so the BOM names the right one. The YXC symbol and footprint stay in the libraries unused.

### Phase 4 method

I generate the sheets from Python, as I did for the GaN drive project. tools/schgen/interface.py lists every signal that crosses sheets with its direction, so the two ends of a port can only change together. Each sheet module places parts and draws wires, and build_sheets.py checks the module before Altium draws anything. It looks for duplicate designators, pins that are neither connected nor marked no connect, nets that short or open in the drawn wiring, and symbols on top of each other. apply_jobs.pas then redraws the sheet in Altium.

All eight sheets exist and are in the project. The seven parts of the FPGA symbol can now sit on different sheets, so bank 0 is on Config_JTAG_USB and the other banks are on FPGA_Banks.

### Power sheet

The record of this sheet is docs/sheet_specs/01_Power.md. Phase 2 had left three values open. The eFuse PGTH pin needs a divider, because PG only asserts above 1.20 V on that pin (SLVSFC9C Section 7.3.11). I used 100 kΩ over 47 kΩ from the output, which sets PG at 3.75 V. That is below the 4.16 V worst case input and above the bucks' 3 V minimum. ITIMER gets 2.2 nF for about 1.8 ms of overcurrent blanking, so a short current spike doesn't latch the board off. TI uses the same value in its own example (Equation 18). Two 22 µF capacitors add bulk on +5V0. The ferrite filter capacitors have to wait until I have checked them against Murata's model of the bead, as planned in Phase 2.

### Bank 35 pin budget

I counted MIG's pin rules against bank 35, and the interface doesn't fit the way the architecture doc draws it. Bank 35 has 50 I/O in four byte groups of 12 plus two single pins. A x16 DDR3L needs two data byte groups of 11 pins (8 DQ, DM and the DQS pair) and 27 address, command, control, clock and reset pins. UG586 v4.2 (PDF page 171) puts address and control in byte groups that hold no data, and it allows the two single pins only next to an address group that has a spare pin or holds CK. The 100 MHz clock also needs a clock capable pair, and all four of bank 35's pairs are in the middle byte groups. With DM and CS kept, I get 51 pins or more. There are two ways around it.
- Keep everything in bank 35, turn off the MIG data mask and chip select options and use internal VREF, which UG586 allows at 800 Mb/s and below. The clock then goes on a spare clock pair inside a data byte group. UG586 PDF page 22 says the data mask cannot be turned off for an AXI interface, so the FPGA design would have to use MIG's native interface.
- Move one data byte to bank 34 byte group T0, which is complete in this package (the package file lists 12 pins with a DQS pair). Bank 34 then runs at 1.35 V, which the architecture doc already allows, and the expansion header and LEDs move to bank 14. DM, CS, AXI and external tracking VREF all stay.

I chose the second one on December 21, 2026. Bank 34 now runs at 1.35 V, and I have updated the architecture doc and the power tree. MIG gets to check the pinout in Phase 5.

### Decisions on the ADC supply and inputs

While drafting the ADC sheet I noticed that DRVDD, taken from the 1.8 V buck, would come up about 2 ms before bank 15's 2.5 V supply and stay up after it at power down. DS181 Table 2 note 8 allows 10 mA per pin into an unpowered bank. SBAS533E gives no output current limit for the ADC's LVDS outputs, so I couldn't show that they stay inside that. I added a second TPS7A2018, U108, that is enabled together with the 2.5 V LDO, and the DRVDD ferrite filter is gone. The +3V3 budget rises to 1.35 A and the +1V8 budget falls to 0.33 A. I recomputed the buck peak currents to match.

The architecture doc had no input range. I chose 1 Vpp at full scale, which is TI's own gain of 2 circuit for the THS4541 (SLOS930C Figure 9-4), with a BAV99 clamp on each input as in that figure.

### Review results and second round of decisions

Every sheet went through a pin by pin review against its datasheets. The review found no netlist error on any of them, but it raised four questions. This is how I settled them.

- The eFuse overvoltage cutoff moves from 5.69 V to 6.02 V, with R104 at 402 kΩ. At the old setting the eFuse reconnected only below 5.17 V, so a legal source at 5.5 V could stay locked out after a transient.
- The DDR3L clock termination is 49.9 Ω per leg for a 100 Ω pair. UG586 contradicts itself between Figure 64, its caption and its text. My first note also cited AMD UG933 in support, which was wrong, since UG933 gives 80 Ω differential for DDR3 and 100 Ω only for DDR2. The value still rests on the UG586 text (PDF page 175) and on TI's AM3358 rule that each leg equals the trace impedance (SLUSC35B Table 7-68 row 19).
- I accept ADC input overdrive, with a stated limit. Every pin stays inside its absolute maximum up to 0.85 V either side of ground at the SMA. A later study found that other gain resistor values would hold the ADC pins to 1.86 V, at the cost of about 3 dB more third harmonic distortion. I didn't use that option, but it is recorded in docs/sheet_specs/05_ADC_AFE.md.
- The SW pins of the TPS62130A symbol become power pins, which clears a false rule error on every buck.

### Other choices in this round

- The output pins of the TPS7A20, TLV733P, LM7705 and TPS51200 symbols become power pins for the same reason as the SW pins. Only the electrical type changed.
- DDR byte 1 goes to bank 34 and byte 0 stays, because that way the two byte lanes don't cross on the way to the memory (UG586 page 172 allows it).
- D102, a B5819W Schottky, carries current from +2V5 to +3V3 at power down so it does not flow through U107 (SBVS235C Section 7.3.3). C158 gives U107 the 1 µF its pin table recommends.
- R144 bleeds +3V3, because the RTL8211F needs its supplies at 0 V for at least 100 ms between power cycles (Rev. 1.7 Table 53 note 2).
- The amplifiers take their enable from +1V8_AVDD, so they stop driving the ADC when its supply falls.
- Each FPGA VREF pin gets 22 nF, which keeps VREF_DDR under the TPS51200's 0.47 µF limit with worst case parts.
- The VTT_PG pullup is 10 kΩ. With 100 kΩ and 15 µA of leakage the pin could sit below the FPGA's input threshold.
- ADBUS4 of the FT2232H gets a 10 kΩ pullup. A Trenz page reports that AMD's programmed FTDI devices use it as an enable. I could not read AMD's own schematic XTP610. I settled the question in Phase 6 below.
- R209 in the TDO line is 330 Ω, which gives the AMD cable margin while the FTDI EEPROM is blank.
- The header J301 has no fuse. U104 limits its own current, and the sheet states a 0.5 A accessory limit.
- The 47 µF capacitors on +3V3 and +2V5 are 10 V 1206 parts, because the 0805 parts lose about half their value at those voltages.

### Smaller choices made while drafting

- PUDC_B is tied high, so the FPGA's I/O float during configuration instead of being pulled up (UG470 Table 2-4).
- PHY_RST_N gets a 1 kΩ pulldown. Realtek gives no value for the PHY's internal pull up on that pin, and 1 kΩ works for any pull up above 3.4 kΩ.
- The VCCADC filter gets 0.56 Ω in series with 10 µF across it. In Murata's SPICE model of the bead, the plain UG480 values peak by about 20 dB near 165 kHz. The added pair holds that to 1.6 dB (docs/sheet_specs/ferrite_filters.md).
- Bank 0 gets its own 47 µF, because UG483 Table 2-2 gives it a separate column.
- The LM7705 VDD pins get 10 µF and 0.1 µF, as SNVS420D Figure 36 shows. I had missed that figure in Phase 2.
- The Config sheet also gets a PROGRAM_B button and a DONE LED, since UG470 recommends the button.

### Phase 4 result

All eight sheets are drawn and saved, and Altium compiles the project with no errors. I compared the netlist it compiles with the design in tools/schgen. All 307 nets match pin by pin, and the other 85 nets are single pins marked no connect. The hierarchy check finds no unmatched port or sheet entry, and the drafting check has nothing left to fix. The board has 423 parts, and every resistor and capacitor has a JLCPCB part number and a footprint.

The ERC still gives 152 warnings. They all fall into three classes, and I know where each one comes from.

| Class | Why it is expected |
|---|---|
| Bidirectional pin meets an output or input pin or port | FPGA I/O and FT2232H bus pins are typed bidirectional, and they meet the ADC, PHY and sheet ports that have a direction |
| Net with no driving source | The net is driven through a passive part only, such as a feedback divider, a soft start capacitor, a crystal, a pullup or a coupling capacitor |
| VREF_DDR joins I/O and power pins | The FPGA VREF balls are ordinary I/O pins in AMD's package file, and U402 REFOUT is a power pin |

### Things learned about Altium

- If you place a copy of a library symbol, Altium copies its unique IDs too. My parts ended up sharing IDs, and the compiler merged them. The drawing script now gives every object its own ID and derives each part's ID from its designator, so a redraw keeps the link to the PCB.
- After I redraw a sheet that has parts on it, Altium's compiled model keeps the old parts and reports duplicates that are not in the file. Closing and reopening the project clears it.
- A copied symbol sometimes arrives without its pins, and the ERC doesn't report that as an error. tools/schgen/check_pins.py now compares every placed part with its symbol, and check_ids.py checks the IDs.

### Phase 5 pin check in Vivado

Vivado 2025.2.1 is installed now and knows the part xc7a35tftg256-1. docs/pinout/fpga_pin_plan.csv holds the ball, net, bank, I/O standard and rule for every FPGA pin I use. tools/pinout/make_xdc.py turns it into two constraint files, one with every pin for the I/O check and one with the DDR3L pins under MIG's port names.

All 132 user pins load at their planned balls, and Vivado's design rule check reports no violations. That check misses some faults, so tools/pinout/vivado_io_check.py also writes a small test design that uses every pin and runs it through synthesis and placement. The planned pinout places with no violations.

I also gave each check pinouts with a deliberate fault, to see whether it would catch them.

| Deliberate fault | Result |
|---|---|
| ADC_RESET set to 3.3 V logic in the 2.5 V bank 15 | Refused by rule BIVC-1 |
| Bank 15 internal reference set to 0.675 V in place of 0.9 V | Flagged by a warning, rule BIIVRC-1 |
| RGMII_RXC moved to a pin that is not clock capable | Refused by the placer, Place 30-574 |
| Bank 15 internal reference left out | Not caught |

The last row needed a fix. ADC_SDOUT is read as HSTL_I_18 and needs a 0.9 V reference. Both reference balls of bank 15 are free, so Vivado assumes the board supplies the voltage there, and it doesn't. The constraint file now sets the internal reference itself, along with the termination of the ADC pairs, the pull down on ADC_SDOUT and the 3.3 V configuration voltage. Any FPGA design for this board has to start from that file.

Bank 34 has only one bonded reference ball, while UG471 speaks of using both. Vivado accepts the bank as planned. It also accepts an internal reference of 0.675 V in banks 34 and 35. That is still the fallback, and it needs no board change.

### Phase 5 DDR3L pinout in MIG

MIG 4.2 took the planned pinout for the MT41K256M16TW-107 with a 16 bit bus, data mask, chip select and external reference. From the 100 MHz oscillator it set the PLL multiplier to 13 and the memory period to 3077 ps, which is the planned 650 Mb/s. I had entered a CAS latency of 5, and MIG raised it to 6. That answers the first open question, because MIG accepts data byte 1 in byte group T0 of bank 34.

Generating the core proves little, though. In batch mode MIG also generated files for a pinout that broke its rules on purpose. So tools/pinout/mig_2_place.tcl builds MIG's example design and places it, which ties every memory pin to the fixed DDR3L hardware beside it.

- The planned pinout places, and all 51 memory and clock pins sit on their planned balls.
- In the faulty pinout I traded DDR_DQ8 with an address pin of bank 35 and moved the DQS1 pair to ordinary pins. The placer refused it with errors 30-370 and 30-99.

The rule check of the placed example design lists four warnings. Two are about its four test ports, which have no pins on this board. One asks for the configuration voltage that my own constraint file sets, and one is about clock buffering inside the MIG core. None names a memory pin.

Some things are still not covered. The Validate button of the MIG wizard exists only in its window, and I didn't press it. The design was not routed, so there is no timing result yet. MIG also needs a 200 MHz reference clock, which the FPGA design has to make from the 100 MHz input.

### Phase 6 ERC and schematic review

I ran the ERC on the compiled project and got 0 errors and 152 warnings, all in the three classes of the Phase 4 table. The hierarchy, drafting, pin and ID checks found nothing. Altium's netlist matches the design in tools/schgen pin by pin. All 256 FPGA balls match AMD's package file, and all 158 rows of the pin plan match the netlist.

Then the netlist that Altium compiled was read again in six passes, one each for power, configuration and clocks, DDR3L, the ADC and its inputs, Ethernet with bank 14, and the parts and records. No connection was wrong, but the passes led to these changes.

| Change | Reason |
|---|---|
| U109 (TPS3808G01DBVR), C145, C146 and R145 added, the 1 kΩ bleed R144 replaced by R144 and R146 at 200 Ω each | After a short dip on VBUS the power good chain brought +3V3 back within about 3 ms. The RTL8211F needs it off and at 0 V for at least 100 ms (Rev. 1.7 Table 53). U109 holds it off for at least 0.21 s, and 0.20 s is needed (SBVS050N Section 6.6 and Equation 1). The delay stays under 0.83 s, so USB still connects within the 1 s of the USB 2.0 connect timing change notice |
| R141 and R142 to 47 kΩ over 15 kΩ, R121 and R122 to 15 kΩ over 12 kΩ | Phase 2 left out the converter's FB leakage of up to 100 nA (SLVSAG7F Table 7.5). In power save +3V3 could reach 3.50 V against the 3.465 V limit of DS181 Table 2, and +1V8 1.891 V against 1.89 V. Lower resistors with the same ratios give 3.456 V and 1.873 V |
| R131 and R132 to 15 kΩ over 22 kΩ | +1V35 could reach 1.410 V against 1.417 V. The new nominal of 1.345 V leaves about 21 mV at both limits |
| R429 and R430 to 499 Ω, C407 to 22 nF | The lower +1V35 shrinks Micron's VREF window, which is 1 percent of VDD. Half the divider resistance halves the error from the REFIN input current. At 25 °C the worst case fits at the lowest rail with 0.14 mV to spare |
| R547, 10 kΩ from RESET_ADC to GND | An unconfigured FPGA pin may leak 15 µA (DS181 Table 3). Through the ADC's own 150 kΩ that is 2.25 V, above the 1.3 V input high level (SBAS533E Table 7.8) |
| C712 and C713 from 15 pF to 18 pF | The reference boards imply between 1 and 9.8 pF of stray capacitance per pin. 18 pF centres that range on the crystal's 12 pF |
| R607 named as 560 Ω in place of 1 kΩ, still not fitted | No source gave 1 kΩ. SNAS605AS page 105 uses 560 Ω |
| Output slew and drive, and UNUSEDPIN set to PULLNONE, in the FPGA constraint file | The pin plan asked for fast RGMII outputs and the file left them at Vivado's slow default. Vivado's default pulldown on unused pins could change the PHY straps |

With the new constraint file, all 132 pins place in Vivado with 0 rule violations.

A seventh pass looked only at the changed circuits. It showed that the +2V5 capacitors empty into +3V3 through D102, and that my first delay of up to 1.8 s was too long for USB. The values in the table already take both into account.

Comparing the netlists after the redraw turned up a side effect. The new 0.1 percent 499 Ω part in passives.csv had been picked for four amplifier resistors that ask for 1 percent. tools/schgen/sourcing.py now prefers the tolerance that is asked for, and the four parts are back to what they were.

### The FT2232H and XTP610

AMD's download of XTP610 is an empty archive. I signed in and tried again and got the same, so I haven't read AMD's schematic. Two other sources settle ADBUS4 to ADBUS7. A page by Jonathan McGee (etherealwake.com, June 23, 2024) compares the FTDI wiring of six AMD boards, the VCK190 among them. ADBUS4 senses the target supply, ADBUS5 is an optional output enable, and ADBUS6 and ADBUS7 are resets for processor devices. AMD's UG1366 confirms that the FTDI chip can drive POR_B on the VCK190, and the Trenz page agrees on ADBUS4 and ADBUS6. The sheet already ties ADBUS4 to +3V3 through R219 and leaves the others open, so I didn't have to change anything.

### Accepted limits

- +3V3 can reach 3.456 V in power save, 6 mV above the LVCMOS33 input high maximum of DS181 Table 8. U104 only enters power save below about 0.15 A, and the parts on +3V3 draw more than that.
- If R429 and R430 drift in opposite directions by their full 25 ppm per °C over 60 °C, the VREF error passes Micron's window by 0.5 mV at the nominal rail. The older divider passed it by 0.7 mV.
- 18 pF raises the estimated drive of the Ethernet crystal to about 0.5 mW at most, or 0.66 mW with the shunt capacitance counted, against 0.5 mW in Table 56. Both figures assume a full swing at the pin. R722 is there so I can lower the drive once I have measured the first board.
- U104's own thermal restart, a short on +3V3 at J301 or an accessory that drives J301 all bypass U109, so the PHY's off time is not guaranteed in those cases.
- JLCPCB has 3 of the ADS4245IRGCR and none of the ADS4225 on December 21, 2026. The board needs one.

### Checks left for the first board and for layout

- Measure +1V0_PHY after a power cut. The RTL8211F note asks that it reaches 0 V too, and the bleed acts on +3V3 only.
- Pull PG_1V8 low for about 10 µs and time EN_3V3, because TI gives no discharge time for U109's delay capacitor.
- Check pin 1 of J301 against a real header and cable before the layout is frozen.
- Done on December 22, 2026. The RGMII outputs run at 16 mA behind 49.9 Ω, as the entry on the signal simulation explains. I ran Vivado's noise report on December 21 and again after that change, and all 88 outputs pass.

### Layout plan and the schematic changes it needed

The plan for Phase 7 is docs/layout_plan.md, and eleven studies went into it. The board is 100 x 100 mm on the JLC06161H-3313F stack, in place of JLCPCB's default. All large parts are on top, with 13 capacitors under U301 and the memory 12 mm to the left of the FPGA. The plan gives the reasons.

Some crossings could not be avoided by moving parts, so I made four changes to the finished schematic.

- U502 and U503 are used mirrored. The signal enters the inverting input and the P output is OUT-. The amplifier is symmetric, so gain and polarity stay the same. OUT+ and OUT- run the same way round their package as INP and INM do round the ADC, which made every pair cross once.
- Y601 drives the N line from OUT+. This inverts the sample clock and changes only the sampling edge.
- DDR_DQ4 moved to ball J5 and DDR_DQ5 to H1. In a test routing, the slowest line of byte 0 gets 21 ps faster that way and needs 27 mm of length matching in place of 61 mm.
- The UART moved to R5 and T5, and the header signals shifted by one pair. Crossings between header, UART and FPGA fall from 22 to 12, and EXP_IO14 is still clock capable on N13.

Exactly 34 pins changed their net, and nothing else did. The ERC still gives 0 errors and 152 explained warnings, and the netlist matches the design with 0 differences. Vivado places all 132 pins of the new plan with 0 rule violations. The MIG example design places with all 51 memory and clock pins on their planned balls.

I changed two project options as well. The comparison of net and component classes is off, because otherwise the netlist import would propose to delete the classes the layout needs. Automatic cross references are off because they spoiled the schematic print of the GaN project (its log entry D-072).

For the heat calculation I now use Vivado's power estimate in place of my rough budget. It gives 0.68 W dynamic for the memory interface and 0.84 W for a test design that fills 76 percent of the lookup tables, 80 of 90 multipliers and 30 of 50 memory blocks at 125 MHz, plus 0.18 W of static loss at 50 °C. Vivado rates its own confidence as low, because I gave it no simulated activity.

### Review of the layout plan

The plan was checked twice. After the first check I corrected the +1V0 margin, the cost sum, the signal delays and the breakout rule. The second check found that the +5V0 rail could not be drawn in one piece with the first floorplan, that the picture had 42 parts on the bottom where the plan promised 13, and that header lines crossed the pins of J202. I adopted its corrected floorplan, which moves U104, U106, U107, J202, U201, U202 and U402. All six digital rails now fit on L4 without overlap, with at most 34 mV of drop on +5V0 and 6.6 mV on +3V3.

The board file Artix7_DAQ.PcbDoc has existed since stage 7.1. It holds the 3313F stack, the 100 x 100 mm outline with 3 mm corners and four M3 holes, and all three read back from Altium as planned.

### Netlist on the board without the import dialog

Since stage 7.3, all 429 parts and 309 nets are on the board. A script put them there, because Altium's own import needs a person to click it. The script copies each footprint from the library, joins every pad to its net and writes the same link fields the import writes. I tried it on copies of the board first, which was worth it. Altium holds the footprint that is open in the library editor at an offset, and that had put the FPGA 1.8 m away. Copied pads also shared internal IDs. Both are fixed. On the real board all 1,614 pads match the footprint data, the floorplan and the netlist within 0.02 µm, and Altium's comparison with the schematic is empty.

## December 20, 2026. Phase 1 part selection and Phase 2 power tree

### Review outcome for Phase 1

I approved the Phase 1 picks and chose the ADS4245IRGCR (C2670792) over the ADS4225, which is out of stock. Figures 6-1 and 6-2 of SBAS533E (PDF page 5) show that the two parts share their pins, with the data aligned at the most significant bit. The board routes all 15 LVDS pairs, so I can fit either chip. The ADS4225 leaves only pins 40 and 41 and pins 60 and 61 unconnected. The ADS4245 gives 73.4 dBFS SNR at 20 MHz against 70.8 dBFS for the ADS4225 (Tables 7.5 and 7.6), and it costs about $110 against $53. JLCPCB had only 3 in stock, so the ADS4225 stays in parts.csv as the fallback.

The architecture doc is now Rev 2. I updated its ADC rows, block diagram, data rate, clocking jitter target and open items for the ADS4245 and filled the TBD rows of the Main parts table. Where the ADC datasheet's text disagrees with its spec tables, I go by the tables. That means VCM of 0.95 V (Table 7.7) and aperture jitter of 140 fs (Table 7.9). The two LM7705 converters stay. Table 7.8 (PDF page 18) also answers the old question about the ADC SPI pins on a 2.5 V bank. The inputs need 1.3 V for a high and accept 1.8 V and 3.3 V logic, so 2.5 V drive works.

### Phase 2 power tree

The full power tree is in docs/power_tree.md. Here I only summarize the decisions and the datasheet sections behind them.

The four TPS62130A bucks copy TI's 1 V reference circuit, SLVSAG7F Figure 9-49 (PDF page 27). That is 10 µF in, 0.1 µF on AVIN, 2.2 µH, 22 µF out, 3.3 nF soft start and a 100 kΩ PG pullup. I only changed the feedback divider. The 1.0 V divider of 51 kΩ over 200 kΩ is TI's own. The 1.8 V, 1.35 V and 3.3 V dividers are 200 kΩ over 160 kΩ, 110 kΩ over 160 kΩ and 470 kΩ over 150 kΩ. They are all E24 values from Equation 6, with R2 under the 400 kΩ limit of Section 9.2.2.1. With the 785.6 to 814.4 mV reference range of Table 7.5 and 1 percent resistors, each rail stays inside its window in the worst case. Those windows come from DS181 Table 2 for VCCINT and VCCAUX, Micron Table 23 for DDR3L, and FT2232H, RTL8211F and DS181 limits for 3.3 V.

The check marks of SLVSAG7F Table 9-2 got lost in the text extraction, so I recovered them from the glyph positions on PDF page 14. With 2.2 µH, every output capacitance from 10 to 200 µF is proven stable. Adding the UG483 v1.14 Table 2-2 decoupling for the XC7A35T in FTG256 puts the 1.0 V rail near 180 µF. That is the highest of the four and still inside the range.

The rails come up in the order 1.0 V, 1.8 V, 3.3 V, then 1.35 V together with the three LDOs, and VTT last. The previous power good enables each step. This meets the DS181 order of VCCINT, VCCBRAM, VCCAUX and then VCCO. It also meets Micron's power up Condition A and the RTL8211F's 0.5 to 100 ms rise time for its 3.3 V supply (Table 53). The A version of the TPS62130 is needed here because it holds PG low while disabled (Section 8.3.3).

I moved away from TI's 10 kΩ example for the TPS51200 REFIN divider. The Micron VREF window is plus or minus 13.5 mV (Table 24). REFOUT tolerance of 12 mV, divider mismatch and the 1 µA maximum REFIN current through 5 kΩ could add up to about 24 mV. Two 1.00 kΩ 0.1 percent resistors bring the worst case to about 13.2 mV. The REFIN capacitor goes from 1000 pF to 10 nF to keep TI's filter corner.

U107 is no longer the Phase 1 pick. The LP5907MFX-2.5/NOPB allows at most 10 µF on its output (SNVS798Q, PDF page 6), and UG483 puts about 58 µF on bank 15. I replaced it with the TLV73325PDBVR (C882825). SBVS235C Section 8.1.1 says it is stable with or without output capacitors up to a recommended 100 µF, and it keeps active discharge and SOT-23-5. Its start up foldback current of about 140 mA is far above the bank's DS181 Table 6 power on need.

The ferrite bead for the DRVDD and VCCADC filters is the Murata BLM18PG121SN1D (C14709), a JLCPCB Basic part with 3,170,553 in stock. It drops at most 6 mV at the 120 mA DRVDD load (JENF243A-0003AJ-01 P.1/12). The XADC wiring follows UG480 v1.11 for the on-chip reference.

All four bucks and the RTL8211F regulator use the same inductor, the Coilcraft XGL4030-222MEC (C6616463). It keeps 70 percent of its inductance up to 7.0 A, above the TPS62130's 3.6 to 4.9 A current limit (Coilcraft Doc 1575-1 and SLVSAG7F Table 7.5). TI's own example inductor, the XFL4020-222, reaches that 30 percent drop at 3.7 A, inside the limit range. JLCPCB has no 2.2 µH power inductor as a Basic or Preferred part.

The USB C input is a 5 V only sink. It uses two 5.1 kΩ Rd resistors (Type-C R2.5 Table 4-28), the HRO TYPE-C-31-M-12 receptacle and a TPS259474L eFuse. The eFuse cuts off at 5.52 to 5.89 V, so the TPS7A2033 on +5V0 never sees more than its 6.0 V recommended input. It limits current near 3 A, ramps +5V0 at about 0.6 V/ms, and blocks reverse current (SLVSFC9C Equations 2 to 5). Its PG now starts the whole chain. The TPD2E2U06 protects D+ and D−.

I took the RTL8211F regulator values from the Rev. 1.1 draft of its datasheet, because Rev. 1.7 drops them. They are 2.2 µH rated for at least 600 mA, then 4.7 µF and 0.1 µF X5R within 200 mil (Figure 10, PDF page 53).

I propose two clock parts for Phase 3. One is the Hosonic E3SB12E00004KE 12 MHz crystal for the FT2232H, at 22 ppm worst case including first year aging against FTDI's 30 ppm. The other is the Taitien OXETDLJTNF 100 MHz oscillator for system logic, with 40 ps period jitter against DS181's 1 ns PLL input limit (Table 38).

Three findings needed a decision.

- The VBUS TVS that fits, the TVS2200, is out of stock.
- The board draws about 2 A, which a USB C sink may only take from a 3 A source (Type-C R2.5 Section 4.5.1.3.2).
- The MIG system clock cannot come from bank 14. UG475 v1.20 Figure 1-6 (PDF page 35) puts banks 14 and 15 in one column and banks 34 and 35 in the other. UG586 v4.2 (PDF pages 171, 172 and 188) requires the system clock on a clock capable pin in the memory's column, and the package file shows bank 34 has none bonded out. UG586 PDF page 103 also limits the MIG PLL multiplier to 16, so a 100 MHz clock can reach 650 Mb/s but not 667 Mb/s.

The package file xc7a35tftg256pkg.txt (dated 10/4/2013) was downloaded from AMD unchanged for Phase 3. It is AMD's own file, so it is not in this repository.

I decided all three. One 100 MHz LVDS oscillator, the YXC OB2EL89CLIB112YLC-100M (C27636948), goes on a bank 35 clock pair, AC coupled and biased per UG586 Figure 65 (PDF page 189). It clocks MIG and the logic, and DDR3L runs at 650 Mb/s, still 2.6 times the capture stream. JLCPCB links the same YSO230LR datasheet for it as for the ADC clock, which gives 0.3 ps typical jitter at 100 MHz and the same 3225 footprint. D101 keeps the TVS2200 footprint, and I will only fit it if it is in stock when I order. The board doesn't sense CC, so its documents state that it needs a 5 V 3 A USB C source.

### Phase 3 libraries

The project now has Artix7_DAQ.SchLib and Artix7_DAQ.PcbLib, added to Artix7_DAQ.PrjPcb. They hold 31 symbols and 37 footprints. Every symbol has a footprint and every footprint has a symbol, as docs/part_verification/phase3/library_map.csv lists. Nothing is placed on a schematic yet.

I copied the toolchain from the GaN project into tools/. Each package's land pattern is a JSON record in docs/part_verification/phase3 that names the page of the drawing. Each IC's pins are in a CSV where every row cites its datasheet page. tools/pcb/footprints.py and tools/schgen/build_symbols.py turn those files into Altium batch specs. The footprints get silkscreen kept 0.3 mm from copper, a pin 1 dot, an assembly outline on Mechanical 13 and a courtyard on Mechanical 15.

I made four changes to the copied generator. It reads phase3. An empty paste list now means the pads keep their own 1:1 paste, where GaN read it as no paste. Stencil apertures equal to a pad are dropped so the pad keeps its rounded corners. Pads on the bottom layer are supported.

The FPGA symbol and pin table come only from AMD's package file (tools/schgen/symbols_fpga.py). The symbol has seven parts, for configuration, banks 14, 15, 34 and 35, core supplies and ground. The script refuses to write it unless all 256 balls appear exactly once. I checked the ball names in the FTG256 footprint against the same file.

The data was extracted in groups for TI power parts, ICs, BGAs, discretes and connectors. Every footprint was then reviewed again against its drawing, independently of the first pass. The TI power, IC and BGA reviews passed every pad, pitch, pad 1 position and pin table, and they led to these changes.

- The FT2232HL footprint now uses FTDI's own land pattern from TN_166 v1.0 Figure 26.2, with 1.65 by 0.30 mm pads at 11.15 mm across. The datasheet points to TN_166 in Section 8. The first pass had missed that reference and derived an IPC pattern.
- The DDR3L uses Micron CSN-33 Table 3, a 0.34 mm non solder mask defined pad for the 0.42 mm package pad, with a 0.42 mm mask opening so the opening is not larger than the package pad.
- The FTG256 uses UG475 Table A-1, a 0.40 mm land with a 0.50 mm mask opening, set per pad.
- The RTL8211F exposed pad gets a 3 by 3 paste windowpane at about 69 percent coverage. Realtek gives no stencil, so this is an engineering choice.
- Two notes in the data were wrong and are corrected, the TPS25947 IN to OUT voltage and the 93LC56 rotation direction.

The connector review confirmed every hole size and position, the RJ45 pair mapping and the JTAG pinout against AMD DS593. It also found that the RJ45 data came from HanRun's 2008 Rev A drawing, while LCSC now links Rev B. The holes are the same, but the front face is 10.80 mm from the peg line instead of 10.92. I moved the footprint to Rev B, with a 0.07 mm pad shift and the Rev B body size. Three notes were corrected.

On a screenshot of the first RTL8211F symbol, the names of the top supply pins ran over the names on the left side. tools/schgen/layout.py now places top and bottom pins in the band between the two name columns and grows the body until no names can meet. I rebuilt all 25 IC and connector symbols with it.

I picked the remaining parts with JLCPCB stock checked on December 20, 2026.

- HanRun HR911130A MagJack (C54408)
- YXC X322525MOB4SI 25 MHz crystal (C9006, Basic)
- XUNPU SMA-KE-347 edge SMA (C5723200, 848 in stock)
- Molex 87831-1420 JTAG header (C240854)
- BOOMELE 2 by 12 box header (C9137)
- XKB TS-1187A switch (C318884, Basic)
- KENTO 0603 LEDs (C2286 red, Basic, and C12624 green)

### Phase 3 decisions, December 21, 2026

The TPS51200 footprint uses TI's dimensioned DRC0010J land pattern, and I left the Figure 7-12 sketch aside. The DDR3L keeps the 0.34 mm non solder mask defined land of CSN-33 Table 3. The 25 MHz crystal still has to be replaced with one that has ESR margin under the RTL8211F's 50 ohm limit and a load capacitance stated by its maker. So far the work is committed locally, without a push from the command line, and Altium 365 syncs the commits.

### Phase 1 detail

The sections below are the Phase 1 record as I wrote it for review. The 2.5 V regulator and the ADC changed afterwards, as described above.

### What changed

I created docs/parts.csv and this log. The CSV holds the four parts the architecture doc already fixes and my fifteen new picks for the TBD functions. I checked JLCPCB stock on each part page on December 20, 2026. I haven't changed the architecture doc. The edits I propose to it are listed at the end of this entry and wait for my approval.

### Documents read

| Document | Revision | Copy used |
|---|---|---|
| ADS422x and ADS424x datasheet | SBAS533E, February 2023 | ti.com |
| THS4541 datasheet | SLOS375B, February 2024 | ti.com |
| THS4541-Q1 datasheet | SLOS930C, October 2024 | ti.com |
| LM7705 datasheet | SNVS420D, May 2018 | ti.com |
| TPS51200 datasheet | SLUS812E, September 2025 | ti.com |
| TPS6213x datasheet | SLVSAG7F, November 2021 | ti.com |
| TPS7A20 datasheet | SBVS338H, July 2024 | ti.com |
| LP5907 datasheet | SNVS798Q, July 2025 | ti.com |
| Artix 7 data sheet DS181 | v1.27.1, July 3, 2024 | docs.amd.com |
| UG908 Programming and Debugging | 2025.2, November 20, 2025 | docs.amd.com web pages |
| FT2232H datasheet FT_000061 | Version 2.6 | University mirror, because ftdichip.com refused the download |
| 93AA56, 93LC56, 93C56 datasheet | DS21794G | JLCPCB datasheet link for C190271 |
| W25Q128JV datasheet | Revision J, April 25, 2024 | JLCPCB datasheet link for C97521 |
| YXC YSO230LR differential oscillator datasheet | Not stated on the document | JLCPCB datasheet link for C5173622 |

Unless a note says otherwise, stock numbers are the JLCPCB assembly library stock shown on each jlcpcb.com part page, not the LCSC retail stock.

Vivado is not installed on this laptop, so I took the supported flash list from the UG908 2025.2 web pages and not from the Vivado tools. Phase 5 needs Vivado 2025.2.1 for the I/O planner and the MIG wizard.

### 1. USB bridge, FT2232HL-REEL, C27882

The architecture doc fixes the FT2232H. Its datasheet lists two 64 pin packages, the FT2232HL in LQFP and the FT2232HQ in QFN (FT_000061 PDF page 3). JLCPCB has both in stock, 257 of the LQFP and 737 of the QFN. I chose the LQFP because it costs $10.32 there against $29.16 for the QFN at quantity one, and because its visible leads are easier to inspect and rework.

UG908 2025.2, section Programming FTDI Devices for Vivado Hardware Manager Support, states that program_ftdi supports the FT232H, FT2232H and FT4232H. It configures channel A as the JTAG interface, and the other channels stay in UART mode. That closes open item 3 for the FTDI part. The same section asks that the FTDI connections, including ADBUS0 to ADBUS7, match the AMD VCK190 schematic (XTP610), so Phase 4 should follow that schematic for channel A.

The FT2232H needs a 12 MHz crystal with a tolerance of 30 ppm and parallel cut. The datasheet shows 27 pF load capacitors as an example (FT_000061 Section 6.3, Figure 6.5 and Table 6.1, PDF page 54). I haven't chosen the crystal yet.

### 2. FTDI EEPROM, 93LC56BT-I/OT, C190271

FT_000061 Section 7, EEPROM Configuration (PDF page 55), requires a 93LC46, 93LC56 or 93LC66 that is 16 bits wide and works from 3.0 to 3.6 V. Section 4.2 (PDF page 27) adds that it must handle a 1 Mbit/s clock. UG908 does not name an EEPROM type, so I follow the FTDI datasheet.

In DS21794G the Device Selection Table (PDF page 1) shows the 93LC56B as the 16 bit version without an ORG pin, rated 2.5 to 5.5 V, and offered in SOT-23 (OT). Table 1-2 (PDF page 4) gives a 2 MHz maximum clock for 2.5 V to 5.5 V, which covers the 1 Mbit/s. I chose the SOT-23-6 because it is small and has 7,280 in stock. The SOIC-8 93LC56B-I/SN (C183620, 8,395 in stock) does the same job if I need a fallback.

### 3. Configuration flash, W25Q128JVSIQ, C97521

UG908 2025.2, Artix 7 Configuration Memory Devices, Table 2 lists the 128 Mb SPI parts Vivado supports for Artix 7 in x1, x2 and x4 modes. The Winbond w25q128jvq is on it with manufacturer ID EF, type 40 and capacity 18. So are the Micron mt25ql128, Infineon s25fl128s and s25fl127s, ISSI is25lp128f, Macronix mx25l12835f and GigaDevice gd25b128e.

The W25Q128JV datasheet matches that entry. Section 8.1.1 (PDF page 22) gives the JEDEC ID EFh 4018h for the IQ ordering option. Section 11 (PDF page 75) says the Q option ships with the Quad Enable bit fixed at 1 and the HOLD function disabled, so the fourth data line works for quad reads without any setup. The SOIC-8 208 mil package and the 2.7 to 3.6 V supply suit bank 14 at 3.3 V.

It is a JLCPCB Basic part with 109,679 in stock, so there is no extended part fee. This pick closes the architecture's open item 4.

### 4. ADC sample clock, YXC OB3225125MLDB6SI-00, C5173622

My target is below 0.5 ps rms. The YSO230LR datasheet that JLCPCB links for this part gives 0.1 ps typical rms jitter from 12 kHz to 20 MHz at 125 MHz in its specification table (PDF page 1). The same table gives LVDS output from 2.5 to 3.3 V, 40 mA maximum in the 3225 package and an OE pin. The pinout is on PDF page 2. JLCPCB lists the part as 125 MHz LVDS, 2.5 to 3.3 V, SMD3225-6P with 2,998 in stock.

The datasheet gives only a typical jitter figure, with no maximum. It also does not decode the ordering code, so I only have JLCPCB's listing to link the part number to this series datasheet.

Using Equation 2 in ADS4225 Section 9.2.2.4 (PDF page 82), 0.1 ps alone limits SNR at 50 MHz to about 90 dB. Combined with the ADC's own 140 fs aperture jitter from Table 7.9 (PDF page 18), the limit is about 85 dB. The ADC itself reaches roughly 70 dB, so the clock should not limit it even at several times the typical jitter.

ADS4225 Section 8.3.2 (PDF page 55) accepts LVDS on CLKP and CLKM through 0.1 µF AC coupling (Figure 8-11), with the inputs biased internally through 5 kΩ resistors. Table 7.3 lists 0.7 Vpp as the typical LVDS clock amplitude.

I rejected the Huaxin YF6125M00033001 (C7503143, 921 in stock). It quotes 0.3 ps maximum, but the specification table in its linked datasheet is written for 100 MHz while the listing says 125 MHz.

### 5. ADC driver, THS4541QRGTRQ1, C2868716, with LM7705MM/NOPB, C129980

The ADS4225 needs a 2 Vpp differential input centered on VCM within 50 mV (Table 7.3, PDF page 9). VCM is 0.95 V typical and can supply 4 mA (Table 7.7, PDF page 17). Section 8.3.1.1 (PDF page 53) asks for a differential, low impedance drive with 5 to 15 Ω in series with each input.

The THS4541 suits a DC coupled single ended input because its input range reaches 0.1 V below the negative rail at 25 °C (SLOS375B Table 6.5, PDF page 6). Its output common mode loop needs headroom above the negative supply, at most 0.91 V from 0 to 70 °C and 0.94 V from minus 40 to 85 °C (Table 6.5, PDF page 7). Section 7.3 (PDF page 26) puts the lower Vocm limit at about 0.95 V over the full temperature range. If the negative rail is ground, the 0.95 V VCM leaves only 10 to 40 mV of margin.

TI's own example in Section 9.2.2, Figure 9-4 (PDF page 48), does drive a 0.95 V VCM ADC from a single supply. Section 9.3 (PDF page 50) recommends the LM7705 when more swing toward the negative rail is needed, so I added one per channel. Its output is minus 0.232 V typical and stays between minus 0.25 and minus 0.209 V up to 20 mA load over temperature (SNVS420D Table 6.5, PDF page 4). That raises the Vocm headroom to about 1.16 V in the worst case, against the 0.94 V the amplifier needs. With one LM7705 per amplifier, each converter runs near the quiescent current of a single THS4541, 10.5 mA maximum at 25 °C and 11 mA over temperature (SLOS930C Table 6.5, PDF page 7). That is inside the 20 mA the LM7705 table characterizes.

JLCPCB has 2 of the commercial THS4541IRGTR in stock and 19 of the THS4541IRUNR. It has 259 of the automotive THS4541QRGTRQ1, which comes in the same 16 pin RGT VQFN, so I picked that one. Its datasheet (SLOS930C) repeats the headroom limits on PDF page 7. I also looked at the ADA4930-1 (103 in stock), ADA4932-2 (133), THS4520 (85) and LTC6406 (11), but only checked their stock.

The drivers run from a 3.3 V analog LDO and the minus 0.232 V rail, about 3.53 V in total, inside the 2.7 to 5.4 V range (Table 6.6, PDF page 8). The 3 V table gives HD2 of minus 92 dBc and HD3 of minus 89 dBc at 10 MHz with a 2 Vpp output. The tables have no distortion at 50 MHz. That is only in the typical plots, which I could not read as text, so Phase 2 should check them before fixing the gain and filter values. The output has to swing 0.45 to 1.45 V on each side. That is inside the output limits of the negative rail plus 0.25 V and the positive rail minus 0.25 V over temperature (Table 6.5, PDF page 6).

### 6. DDR3L termination, TPS51200DRCR, C34771

SLUS812E lists DDR3L support on PDF page 1. Table 5.5 (PDF page 5) gives VO of 0.675 V within 15 mV for the DDR3L case, VO within 25 mV of REFOUT from minus 2 A to 2 A, and a source and sink current limit of at least 3 A. Section 4, Pin Configuration and Functions (PDF page 3), takes VIN from a 2.5 V or 3.3 V rail with a 1 to 4.7 µF capacitor. It needs 0.1 µF on REFOUT and keeps the total REFOUT capacitance below 0.47 µF.

REFOUT holds REFIN within 12 mV at 1 mA load and can source and sink at least 10 mA (Table 5.5, PDF page 6). It can therefore feed VREFCA, VREFDQ and the bank 35 VREF pins if the MIG wizard asks for external VREF. VO needs at least 20 µF, typically three 10 µF ceramics (PDF page 1). There are 45,666 in stock.

### 7. Switching regulators, four TPS62130ARGTR, C337502

One part covers the 1.0 V, 1.8 V, 1.35 V and 3.3 V rails, so all the bucks share one footprint and one library part.

The input range is 3 to 17 V (SLVSAG7F Section 7.3, PDF page 4) with a 20 V absolute maximum (Section 7.1), which leaves wide margin for the USB 5 V input. The output covers 0.9 to 6 V at up to 3 A.

The feedback reference is 785.6 to 814.4 mV over junction temperature in PWM mode (Table 7.5, PDF page 5), about 1.8 percent. DS181 Table 2 (PDF page 2) allows VCCINT from 0.95 to 1.05 V, so resistor tolerance and ripple still have about 3 percent to share.

I need the A version for sequencing. The Device Comparison Table (PDF page 3) and Section 8.3.3 (PDF page 10) say the TPS62130A holds PG low when EN is low, in UVLO or in thermal shutdown, while the plain TPS62130 lets PG float. With PG pulled up and wired to the next EN, the A version keeps the next rail off until the previous one is good. PG rises at 92 to 98 percent of VOUT (Table 7.5) and needs a pullup below 7 V. EN switches high below 0.9 V. The SS/TR pin sources 2.5 µA (Table 7.5) to set ramps inside the 0.2 to 50 ms window of DS181 Table 7 (PDF page 9).

DS181, Power On/Off Power Supply Sequencing (PDF page 8), recommends VCCINT, then VCCBRAM, then VCCAUX, then VCCO. It allows VCCINT and VCCBRAM on one supply when their voltages match. VCCAUX must rise before the 3.3 V VCCO rail, so the 1.8 V rail cannot be an LDO from 3.3 V. An LDO from 5 V would burn about 1.3 W at 0.42 A, so I made it a buck.

Equation 1 in Section 8.4.2 (PDF page 11) estimates the on time as VOUT divided by VIN times 400 ns. For 1.0 V from 5 V that is 80 ns, which is the stated minimum on time. The datasheet says the switching frequency then drops and the output stays in regulation. Phase 2 should choose the FSW setting for the 1.0 V rail with this in mind. Table 9-2 (PDF page 14) lists the proven inductor and capacitor pairs for Phase 2. There are 5,852 in stock, and the board needs four.

### 8. Linear regulators

ADC AVDD gets a TPS7A2018PDBVR (C963430, 31,129 in stock). ADS4225 Section 9.3.1 (PDF page 84) recommends a low noise LDO for AVDD, separate from DRVDD. AVDD draws 105 mA typical and 130 mA maximum at 125 MSPS (Table 7.7, PDF page 17). The TPS7A20 supplies 300 mA with 7 µVrms noise and holds its output within 1.5 percent (SBVS338H Section 5.5, PDF pages 6 and 7). Its PSRR is 95 dB at 1 kHz and 45 dB at 1 MHz, and it accepts 1.6 to 6.0 V in (Section 5.3, PDF page 5). It runs from the 3.3 V buck. The P suffix adds active output discharge (Section 6.3.7, PDF page 26).

The analog 3.3 V rail gets a TPS7A2033PDBVR (C2862740, 55,557 in stock), fed from 5 V. It supplies the two THS4541-Q1 drivers and the two LM7705 converters, and I propose it also supplies the 125 MHz oscillator. The load is about 85 mA before the driver output currents, using the 11 mA amplifier maximum, the matching LM7705 input current and the oscillator's 40 mA maximum. Its 6.0 V maximum recommended input covers the USB 5 V rail.

VCCO bank 15 at 2.5 V gets an LP5907MFX-2.5/NOPB (C165132, 7,109 in stock), fed from 3.3 V. The TPS7A2025PDBVR shows 0 in stock, so I used the LP5907, which supplies 250 mA from 2.2 to 5.5 V in (SNVS798Q Section 5.3, PDF page 4) against a 0.1 A budget. The LP5907 datasheet itself points to the TPS7A20 as the newer part, so the TPS7A2025PDBVR can replace it if stock returns. Both regulators from the 3.3 V rail start with the VCCO group, which matches the DS181 order.

### 9. Rails without their own regulator

ADC DRVDD comes from the 1.8 V buck through a ferrite bead pi filter. ADS4225 Section 9.3.2 (PDF page 84) says a switching supply can power DRVDD without issue, and Section 9.3.1 asks for at least a ferrite and capacitor pi filter when AVDD and DRVDD share a source. DRVDD in LVDS mode draws 99 mA typical and 120 mA maximum (Table 7.7, PDF page 17). The architecture's power table only has 0.1 A for it. The 1.8 V buck budget becomes about 0.42 A before VCCADC.

VCCADC also comes from the 1.8 V buck through a filter, as the architecture doc already says. DDR3L VREF comes from the TPS51200 REFOUT unless the MIG wizard chooses otherwise in Phase 5.

### 10. Stock recheck of the fixed parts

The XC7A35T-1FTG256C shows 227, down from about 510 in the architecture doc. The MT41K256M16TW-107:P shows 1,809, down from about 2,200. The RTL8211F-CG shows 55,820.

The ADS4225IRGCT shows 0 at JLCPCB, and so does the ADS4225IRGCR (C2670971). LCSC is out of its own stock too, with 1,976 available from other suppliers at an estimated 14 to 17 business days. JLCPCB does have two parts from the same datasheet in the same 64 pin RGC package. The ADS4245IRGCR (C2670792) is the 14 bit, 125 MSPS part the architecture doc names as the upgrade, with 3 in stock. The ADS4226IRGCR (C2670784) is the 12 bit part rated to 160 MSPS, with 3 in stock. The ADS4245 adds the DA12 and DB12 output pairs (Figure 6-1 against Figure 6-2, PDF page 5), so bank 15 would need 15 LVDS pairs instead of 13. I have not changed the ADC choice because the architecture doc fixes it.

### Open questions

1. Which ADC to use, given the stock above. Keeping the ADS4225 means a pre-order through LCSC's other suppliers. The ADS4245IRGCR drops in with two more LVDS pairs and 14 bit samples, which the 16 bit storage plan already assumes. The ADS4226IRGCR drops in with no pin plan change.
2. The ADS4225 datasheet disagrees with itself in two places. Section 8.3.1.2 (PDF page 54) speaks of a 1.5 V common mode at VCM, while Table 7.7 gives VCM as 0.95 V and Table 7.3 ties the input common mode to VCM. Table 7.9 gives 140 fs aperture jitter, while Section 9.2.2.4 says 85 fs. I used 0.95 V and 140 fs. Neither conflict changes a pick, since the THS4541 handles either VCM value and the oscillator margin covers either jitter value. I still have to confirm that Table 7.7 and Table 7.9 govern.
3. Whether the two LM7705 converters stay. TI's Figure 9-4 shows the single supply approach working. The LM7705 adds two small parts in exchange for about 220 mV of common mode margin.
4. FTDI's site refused the download of the FT2232H datasheet, so mine came from a university mirror of version 2.6. I should check it against FTDI's own copy before Phase 3.

### Parts still to choose

The TBD list missed some parts the board needs. These are the 100 MHz system clock oscillator, the 12 MHz crystal for the FT2232H, the 25 MHz crystal for the RTL8211F, the USB C receptacle with its CC resistors and input protection, the RJ45 jack with magnetics, the SMA connectors, the 2 mm JTAG header, the four buck inductors and the ferrite beads. The inductors and ferrites belong with the Phase 2 power tree. I can pick the rest at the start of Phase 3.

### Proposed architecture doc edits after approval

1. Fill the TBD rows of the Main parts table with the picks above and their LCSC numbers.
2. Update the stock notes for the FPGA and the DDR3L, and record the ADC stock problem and its resolution.
3. Raise the ADC DRVDD budget in the power tree to 0.12 A, set the 1.8 V row to a buck, and add the analog 3.3 V LDO and the minus 0.232 V driver rails.
4. Mark open items 3 and 4 as closed and open item 5 as closed except for the 100 MHz oscillator. Mark open item 2 as answered for VCM and supply current, with the datasheet conflict noted.


## Dec 21 2026, design rules on the board and tested with planted faults

The 70 project rules, 30 classes, 35 pairs and 4 rooms are on the board. I read the saved file back, and it matches the rule source with 0 differences.

To test the rules, I made a throwaway copy of the board without parts and gave it copper with 15 planted faults and 5 legal cases. The first run missed 3 faults. A new board leaves the checks for routing layers, via style, component clearance and pair routing switched off, and Altium offers no script access to that setting. `tools/pcb/rules/drc_options.py` switches them on in the saved file and raises the limit of 500 violations to 5000. The second run caught all 15.

The same test showed that a pair rule limited to a room never applies in Altium. The three rules that allowed 0.10 mm tracks with 0.12 mm gap at the chips had been doing nothing. The main pair rule now accepts that narrow geometry everywhere, the width rule still catches narrow pair tracks outside the rooms, and `tools/pcb/checks/pairs.py` measures the gap there.

## Dec 21 2026, slots of the USB-C jack turned by 90 degrees

The clearance checker found a real mistake in the footprint of J101. Its four shell legs go through slots. The footprint stored them with angle 0, which in Altium runs along X, while the pads are long in Y. The drill would have cut 0.25 to 0.40 mm past both sides of the pads, and I could not have fitted the jack. A USB-C jack on another board of mine, with slots along X at angle 0, confirmed the convention. The footprint source, the library and the board now use 90 degrees. No other footprint has a slot.

## Dec 21 2026, first five blocks drawn in Altium and checked

I routed the ADC, analog, power and USB blocks and the planes offline as copper files and drew them into the board with one script. Altium's rule check found no short. The only spacing violation was 0.0003 mm of rounding at the 1 mm limit round the ADC clock, so that limit is now 0.998 mm.

Some of my rules turned out to be too literal, so I changed them.

- Openings in the ground pour counted as signals on a plane layer. They are now exempt.
- RGMII may use L3 and not L6, as the plan says. I had it the other way round in the first rule.
- The solder mask web between the corner pads of the Ethernet PHY came out at 0.078 mm. The expansion is now 0.025 mm there, which keeps 0.10 mm.
- Altium counts tuning bumps and breakouts as uncoupled length. The ADC pairs reach 11.5 mm that way, so their limit is 12 mm. At 250 Mb/s this is a small part of the bit time, and the halves still match within 1.5 ps. The USB pair is only 8.6 mm long and mostly lies at the two pad rows of the jack, so its limit is 9 mm. I set both limits myself.
- The board edge rule ignores the silkscreen of connectors that reach over the edge.

Altium also reported fifteen pairs of parts as touching, though their pads are at least 0.5 mm apart. Only the drawn courtyard lines meet, because Altium counts the line width. I will make the lines thinner in the finishing stage.

## Dec 21 2026, all blocks routed, four rule decisions while merging them

The DDR3L, ADC, analog, power, USB and Ethernet blocks are routed and accepted. Fanout joined 184 of 185 supply and ground pads, and the slow router closed 56 of 59 nets, the 16 header nets among them. Merging the blocks raised four questions, which I settled like this.

- The 50, 90 and 100 ohm lines need a ground via within 1.27 mm of a layer change, as the copper rules of tools/pcb/copper/README.md say. Slow and quiet nets do not, because L2 lies 0.15 mm from every L1 and L3 track and carries their return. Four receive lines of the PHY still lack such a via and get one.
- For the same reason a slow or quiet track on L3 may cross a gap between two shapes of L4. Every 50, 90 and 100 ohm line still keeps unbroken L4 under it.
- VREF_DDR keeps 0.5 mm from other nets, except VTT_SNS and PG_1V35. Those two leave U402 at pins 5 and 7, only 0.5 mm from VREF_DDR at pin 6, so they keep 0.2 mm.
- Slow tracks stay out of the +1V0 and +1V8 areas on L6, because a track through them cut the +1V0 path to the FPGA below the planned width.

Two layer changes of the PHY receive lines, PHY_RXD3 at (68.85, 33.50) and PHY_RXD2 at (69.00, 34.90), have no ground via within 1.27 mm. U701's pins, its +1V0_PHY via and R719 to R721 leave no room, and making room would move resistors more than 2 mm. Both lines go from L1 to L3, and both layers use L2 as their reference. The return current passes from one side of L2 to the other through the opening around the via, so it needs no stitching via. I also widened the +1V8 neck on L4 east of U301 from 0.95 to 1.05 mm, which is as far as the 0.15 mm gap to +3V3 below allows.

The +1V0 path on L4 from the converter to U301 measures 2.95 mm at its narrowest, where the plan asks 3.1 mm. Two lines of ball vias of U301 bound it, and M9 and R9 have no other place. The +1V0 area on L6 carries current in parallel, so I accepted the neck. (Corrected on Dec 22. This entry first gave a drop of 3.6 mV with 28 mV of margin. The solved drop was 13.5 mV, see the entry on the first full DRC.)

I relaxed three rules so the slow router can close the last six short nets. It may run ball escapes on L6 inside the room of U301 as long as +1V0 keeps 2.95 mm and one piece. VTT_SNS may come to 0.25 mm of DDR3L lines for at most 5 mm, because it carries a DC sense voltage. Five pull and series resistors of U301 may move up to 4 mm.

## Dec 22 2026, all 59 slow nets closed

The slow router closed the last net, BTN_RST_N, by letting ground ball N15 share the via of its neighbour. That freed the place at (60, 40.75) for the via of ball N14. The full set of offline checks then found one new fault. EXP_IO2 crossed the +5V0 strip on L1 and had a via in the +5V0 channel on L4, which left 1.39 mm for the current of U102 and U104 where 1.5 mm is planned. The router now keeps foreign vias and L1 tracks out of that channel, and I routed EXP_IO2 again on its own through the free area east of it.

All 309 nets are now in one piece, with no short and no spacing fault. Three open points remain, and I have accepted them. They are the two PHY receive vias without a ground via beside them and the 2.95 mm neck of +1V0. The via of QSPI_CS_N that lay too far from ground in the earlier run has moved, so it needs no exception.

## Dec 22 2026, first full DRC with all copper on the board

All ten copper files are drawn in Altium. The first full DRC found no short, but 19 pads and one supply feed were not connected. My offline checks had missed them for two reasons, and both are fixed.

- Altium joins SMD pads to a pour with four thin spokes, and in the small power areas these spokes often did not fit. SMD pads now join pours directly. Through hole pads keep the spokes for soldering. The ground fills on L1 and L6 are not on the board yet, and their small pads get spokes again when I add them.
- The +1V8 feed on L6 was only 0.15 mm wide between two vias at (65.1, 31.85) and (65.95, 31.8), and Altium removes copper that narrow. planes.py reported 1.52 mm there because it fills the holes around foreign vias. The feed now bulges 0.95 mm to the west at that spot.

I added a check, tools/pcb/checks/drop.py, that solves the voltage drop of 13 supply nets on the copper that was really poured. It showed that the 3.6 mV I gave earlier for +1V0 was wrong. The real drop to the worst ball was 13.5 mV at 1.5 A. The rail may only lose 11.4 mV, because 31.4 mV remain to the lower edge of the FPGA window and UG483 expects up to 20 mV of ripple. I brought the drop down with four changes.

- The border between +1V0 and +1V35 on L4 moved 1.1 mm west under the FPGA.
- The +3V3 link of ball L6 moved from L6 to L3, because it cut the +1V0 area on L6.
- The +1V0 tracks between the balls went from 0.2 to 0.3 mm.
- There are two more +1V0 vias, at (56.7, 50) and (52.9, 50).

The worst ball now sits 9.9 mV below the point where the feedback divider of U101 takes its voltage, and the ground return adds 1.3 mV. That is 11.2 mV at 20 °C, just inside the limit. Copper at 70 °C has about 20 percent more resistance, which gives 13.4 mV and leaves 18 mV for ripple, a little less than UG483 assumes. I accept this because 1.5 A is my own upper estimate. I still have to run the AMD Power Estimator to see the real current, and at 1.25 A the hot case fits as well. Moving the feedback tap closer to the FPGA would gain about 2 mV more, but R111 is closed in on L1, so I would have to find new places for the parts around U101.

There were smaller corrections too. The QSPI_DQ2 via was 0.001 mm too close to QSPI_CS_N. The short pair tracks at the DDR3L strobes and clock went from 0.16 to 0.125 mm. Two unused vias on PG_1V8 and PG_1V35 are gone.

The second DRC has no violation in any electrical rule, and every net is connected. It still lists 4110 silkscreen reports, because I haven't placed the designators yet, and 38 reports of touching courtyards, which come from the line width of the courtyard drawings. The offline clearance check still lists 33 spots that Altium accepts. Twenty seven are pours at rounded chip pads, which the offline model draws slightly too large. Six are at the vias of DDR_BA1 and DDR_A2 on the border of the FPGA and memory rooms, where Altium applies the 0.10 mm breakout spacing and the plane keeps 0.099 mm from the via pad.

## Dec 22 2026, ground fills, stitching, courtyards and silkscreen, DRC at zero

Stage 7.11 is done. The full DRC runs to the end with 0 violations on every rule, and the board matches the copper files object for object.

### Ground fills

L1, L3 and L6 carry ground wherever nothing else needs the area, and 190 vias tie the fills to L2 and L5. The vias sit on a 5 mm grid, and 22 grid points had no free place. Five of the 190 are extra vias for fill pieces that no grid via reached. Under J701 the fills are open on L3 and L6 as well as on L1 and L2, so no ground lies behind the pin rows of the transformer.

- Small ground pads join the fill on L1 and L6 with four spokes of 0.25 mm, so the solder joint of a small part doesn't cool faster on its ground side. Altium ignores the scope InNamedPolygon in a connection rule, so the rule names the polygon with IsPolygon and Name.
- The fills keep 0.20 mm from everything and 0.30 mm from the 50, 90 and 100 ohm lines, and this now holds inside the BGA rooms too. Before I added that rule, the breakout spacing of 0.10 mm let the fill come to 0.099 mm of ADC and DDR3L lines, which would have lowered their impedance.

### Courtyards

Altium counts the width of a courtyard line, which is why it reported 38 touching pairs. The lines on the board now have the smallest width there is. The library footprints did not change. One pair remained, C303 and C344 below the FPGA, whose pads are 0.325 mm apart. With DDR_DQ10 on one side and VREF_DDR on the other, neither part has a place to move to. Their two facing sides therefore keep 0.15 mm around the pads instead of 0.25 mm. IPC-7351 allows 0.10 mm for chip parts on a dense board.

### Silkscreen

JLCPCB prints lines from 0.15 mm and letters from 1.0 mm. The texts use Altium's sans serif stroke font with a 0.15 mm line and exactly 1.0 mm of printed height. Arial Narrow Bold would be a little narrower, but its thinnest bars are 0.128 mm at that height.

- Altium's own placement tool left 417 of 429 designators with a problem. tools/pcb/silk/place.py collects every legal spot for each text and then solves for the best choice over all texts at once.
- The board shows 270 designators. Every IC, connector, inductor, diode, crystal, ferrite and switch is among them, and 11 of 13 test points. The other 159 are 157 resistors and capacitors and the test points TP102 and TP401, which show their rail names 5V and VTT instead. The assembly drawing will carry all 429.
- Labels name the USB C supply of 5 V and 3 A, both inputs with their 1 Vpp full scale, the buttons, the LEDs, the rail of each test point and every pin of J301. The two lines below J301 follow its two pin rows. A number there is the HDR_IO number.
- The rule for the gap between two texts went from Altium's default of 0.254 mm to 0.15 mm, the same as the thinnest line JLCPCB prints.

### What is left

The offline clearance check still lists 169 spots that Altium accepts. At 163 of them it draws a rounded pad with square corners, which costs up to 0.02 mm. The other six are the DDR_BA1 and DDR_A2 vias from the entry before this one. The two PHY receive vias without a ground via beside them stay as accepted earlier.

Altium crashed once during this work, with a fault inside its .NET runtime while it reloaded the board. I had saved and committed the board before that, so nothing was lost.

## Dec 22 2026, release files for Rev A

Stage 7.12 is done as far as I can take it without JLCPCB. The folder release/RevA holds the Gerber and drill files, ODB++, parts list, placement file, schematics, assembly drawing, fabrication notes and a README with the order steps. I still have to upload the files and order the board.

The full DRC has 0 violations. ERC has no error and the same 152 warnings as before, which come from pin types. The netlist of the schematic and the board agree, and every document is saved.

### Comparison of the files with the board

An output job can leave something out without a message, so tools/release/check_fab.py reads the finished Gerber and drill files and compares them with the board. All six copper layers, 1629 holes, 1690 mask openings, the paste and the outline agree. The script also looks for copper that the mask leaves open without a pad. I tested that with a false opening, and two of its checks reported it.

### Changes to the board and the sheets

- The outline is now also drawn on Mechanical 1, because the Gerber job needs a layer to take it from.
- The 13 test pads no longer get solder paste. A new rule for the paste layer does this, since the pads stay bare.
- U301 and U401 now have a white dot at ball A1. The script that made the footprints sets its dot beside a pad named 1. A BGA has no such pad, so the two most expensive placements had no mark. I drew the dots on the board, and the library footprints did not change.
- The title blocks now show title, number, revision, sheet number and author. The name D. Gursoy is taken from the GaN project.

### Vias

I will order all vias filled and capped. 73 of them sit in solder pads, mostly under the regulators, amplifiers, ADC and PHY, and would draw solder away if they stayed open. JLCPCB lists the fill as the default for 6 layers.

### Parts list

414 of 429 parts are fitted, in 97 lines, and 13 of them sit on the bottom. C419 and R607 stay empty and the 13 test points are bare pads. The script checks that the schematic, the placement file and the board name the same parts with the same footprint, side and rotation. Two parts are short. JLCPCB had 3 of the ADS4245IRGCR and none of the TVS2200DRVR.

### LED polarity

The footprint has the cathode on pad 1, as on the Würth part it was drawn for. The KENTO data sheet numbers the cathode pin 2. The board is wired correctly, because pad 1 goes to ground, but a machine that follows pin numbers would place the LEDs backwards. That is why the README and the assembly drawing ask to go by the cathode mark.

### Still open before an order

I need to look at pin 1 of J301 on a real header, because BOOMELE numbers no pins. JLCPCB has to confirm the price and the thickness tolerance of 3313F, the placement of the connectors at the board edges and the soldering of the two bottom legs of the SMA jacks. I also still have to run the AMD Power Estimator for +1V0.

## Dec 22 2026, signal simulation and six more resistors

Section 10 of the layout plan still asked for a simulation of the memory lines and the Ethernet clock, so I ran it on the finished board. The memory lines are fine. The Ethernet transmit lines were not, and I added six resistors before ordering anything. The release files are rebuilt.

### Method

Vivado exported the driver models of the exact FPGA with write_ibis. The scripts in tools/si take the traces from the board and simulate every line in the typical, slow and fast corner. The simulator passes 19 checks against known answers, five of them against the waveforms in Vivado's own models. tools/si/README.md lists the assumptions. The most important ones are lines without loss, no crosstalk and a PHY pin of 3 to 8 pF, because Realtek gives no value. I searched the web and found no public model for the memory or the PHY.

### Memory

Every line passes at the planned 650 Mb/s. The needed eyes are Micron's limits for DDR3L-800.

| Lines | Smallest eye | Needed | Largest overshoot |
|---|---|---|---|
| Data, writing | 407 mV | 160 mV | none |
| Data, reading | 311 mV | 90 mV | none |
| Address and control | 407 mV | 160 mV | 0.125 V of 0.4 V allowed |

### Ethernet transmit lines

At 12 mA without a resistor the voltage at the PHY swings from −1.38 to 4.28 V in the fast corner, while Realtek allows −0.3 to 3.6 V. The ringing also crosses the input threshold more than once, and the setup time then falls short by 846 ps. More drive rings harder and less drive is too slow, so no output setting works alone.

I put R723 to R728, 49.9 Ω each, in the six lines beside the FPGA, and the outputs run at 16 mA with fast edges. On December 21 I had decided to leave the transmit lines without resistors, and this changes that. I compared other values too. 43 Ω still overshoots to 3.71 V, and 56 Ω misses the hold time by 16 ps. 49.9 Ω stays between −0.25 and 3.59 V and keeps at least 46 ps of setup and 26 ps of hold when the threshold of the PHY sits at its worst place. With the threshold at 1.4 V more than 550 ps are left. The resistor is the 0402WGF499JTCE, C25120, which the board already used and JLCPCB lists as Basic with 1,656,488 in stock on December 21.

### What stays uncertain

The margin is thin in the slow corner, and the skew between the FPGA outputs still comes off it. The clock edge takes 354 to 708 ps when the PHY pin has 3 or 5 pF. At 8 pF it takes up to 946 ps, and Realtek asks for at most 750 ps. I will only know both once I have the first board. If they are off, I can swap the resistors by hand, and the drive strength is a setting in the FPGA. I can't simulate the receive lines, so their 22 Ω is also a value to check on the first board.

### Changes to the board

The parts and nets came in by script, because Altium's own import opens a dialog. tools/pcb/import/make_add.py finds what the board lacks and add_parts.pas adds it. I routed all six lines again. The clock arrives first at 182.8 ps and the data follow within 7.1 ps. Apart from labels around the PHY, nothing else moved. R726 is the only new part with a printed name, since the others have no room, and the assembly drawing shows them all.

### Checks after the change

The full DRC has 0 violations, and the schematic and the board agree. ERC has no error and 158 warnings. The six new ones say that the nets behind the resistors have no driver, as with the other series resistors. All 132 pins place in Vivado. The noise report passes for all 88 outputs, and the smallest margin fell from 42.8 to 28.3 percent, at RGMII_TXD1. The Gerber files agree with the board. The parts list now has 420 fitted parts of 435, still in 97 lines.
