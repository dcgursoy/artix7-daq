# Sheet 07 Ethernet

Phase 4, December 21, 2026. Generator `tools/schgen/sheet_07_ethernet.py`, drawn into `07_Ethernet.SchDoc`.

## Purpose

The sheet holds the gigabit Ethernet PHY U701 (Realtek RTL8211F-CG), its 25 MHz crystal Y701, the inductor L701 of its internal 1.0 V switching regulator, the HanRun HR911130A MagJack J701, and every strap, pull up, LED and decoupling part around them. The PHY talks RGMII and MDIO to U301 bank 14 at 3.3 V. The sheet makes one local rail, +1V0_PHY, which only the PHY's own 1.0 V pins use.

## Sources

| Short name | Document | Copy used |
|---|---|---|
| Rev 1.7 | Realtek RTL8211F(I)-CG/RTL8211FD(I)-CG datasheet Rev. 1.7, 28 December 2016, Track ID JATR-8275-15. PDF page = printed page + 7 | not in this repository |
| Rev 1.4 | Same datasheet, Rev. 1.4, read only to look for an RSET value | not in this repository |
| Rev 1.1 | Same datasheet, Rev. 1.1 draft, 21 February 2014. Used only for the regulator capacitors and layout rules, as docs/power_tree.md 5A records | not in this repository |
| HanRun | HR911130A drawing Rev A p.1 (internal schematic) and Rev B (footprint), with docs/part_verification/phase3/E_connectors.md and HR911130A_pins.csv | Phase 3 downloads |
| Lucki | L327S250L11L specification sheet (one page, no revision), with F_xtal25.json and XTAL25_L327S250L11L_pins.csv | not in this repository |
| DS181 | Artix 7 FPGAs Data Sheet v1.27.1, July 3, 2024 | not in this repository |
| UG471 | 7 Series FPGAs SelectIO Resources User Guide v1.10, May 8, 2018 (printed page = PDF page) | docs.amd.com |
| UG470 | 7 Series FPGAs Configuration User Guide v1.17, December 5, 2023 | not in this repository |
| Linux driver | drivers/net/phy/realtek/realtek_main.c, torvalds/linux master, fetched December 21, 2026. Not a Realtek document | not in this repository |
| UG908 | Vivado Programming and Debugging 2025.2, page "7 Series Bitstream Settings" | docs.amd.com, read December 21, 2026 |
| UG475 | 7 Series FPGAs Packaging and Pinout v1.20, March 13, 2024 | not in this repository |
| Abracon | ABMM crystal datasheet, revised 02.26.12, only to decode the crystal on the Digilent board | not in this repository |

Third party reference designs served only as cross checks and never override the datasheet. They are Digilent Arty Z7 Rev D.0 sheet 3, Pine64 ROCK64 V2.0 sheet 18 (HY911130A jack, the HR911130A pinout), Radxa ROCK 3A V1.31 page 20, Radxa ROCK 4D V1.11 page 17 and FriendlyElec NanoPi R5S page 22.

## Parts

| Designator | Symbol | Value | Function | MPN and LCSC | Source |
|---|---|---|---|---|---|
| U701 | RTL8211F_QFN40 | RTL8211F-CG | Gigabit PHY, RGMII | Realtek RTL8211F-CG, C187932 | parts.csv, architecture doc |
| J701 | HR911130A | HR911130A | RJ45 with magnetics, Bob Smith network and two LEDs | HanRun HR911130A, C54408 | parts.csv |
| Y701 | XTAL25_L327S250L11L | 25 MHz | PHY crystal, CL 12 pF, ESR 20 Ω | Lucki L327S250L11L, C5261161 | parts.csv |
| L701 | IND | 2.2 µH | Regulator inductor on REG_OUT | Coilcraft XGL4030-222MEC, C6616463 | power_tree.md 5A, Rev 1.7 Table 8 |
| C701 | CAP | 4.7 µF 10 % 16 V X5R 0603 | Cin1 at DVDD33 pin 29 | catalog task | Rev 1.1 Figure 10 |
| C702 | CAP | 100 nF 10 % 16 V X7R 0402 | Cin2 at DVDD33 pin 29 | catalog task | Rev 1.1 Figure 10 |
| C703 | CAP | 100 nF 10 % 16 V X7R 0402 | DVDD_RG pin 28 | catalog task | Reference designs, see decisions |
| C715 | CAP | 4.7 µF 10 % 16 V X5R 0603 | DVDD_RG pin 28 bulk | Samsung CL10A475KO8NNNC, C19666 in passives.csv | Reference designs, see supplies |
| C704, C705 | CAP | 100 nF 10 % 16 V X7R 0402 | AVDD33 pins 11 and 40 | catalog task | Reference designs |
| C706 | CAP | 4.7 µF 10 % 16 V X5R 0603 | Cout1 after L701 | catalog task | Rev 1.1 Figure 10, Rev 1.7 Section 9.1 |
| C707 | CAP | 100 nF 10 % 16 V X7R 0402 | Cout2 after L701 | catalog task | Rev 1.1 Figure 10, Rev 1.7 Section 9.1 |
| C708 to C710 | CAP | 100 nF 10 % 16 V X7R 0402 | AVDD10 pins 3, 8 and 38 | catalog task | Reference designs |
| C711 | CAP | 100 nF 10 % 16 V X7R 0402 | DVDD10 pin 21 | catalog task | Reference designs |
| C712, C713 | CAP | 18 pF 5 % 50 V C0G 0402 | Crystal load capacitors | Fenghua 0402CG180J500NT, C1549 in passives.csv | Calculation 1, open question 2 |
| C714 | CAP | 100 nF 10 % 16 V X7R 0402 | J701 chip side centre taps to GND | catalog task | Radxa ROCK 3A, settled list |
| R701 | RES | 2.49 kΩ 1 % 0402 | RSET to GND | catalog task | Reference designs, open question 1 |
| R702 to R705 | RES | 4.7 kΩ 1 % 0402 | Straps pulled up (PHYAD0, TXDLY, RXDLY, CFG_EXT) | catalog task | Rev 1.7 Tables 10 and 11, Section 7.9 |
| R706 | RES | 1.5 kΩ 1 % 0402 | MDIO pull up | catalog task | Rev 1.7 Section 7.11.2 |
| R707 | RES | 4.7 kΩ 1 % 0402 | INTB/PMEB pull up | catalog task | Rev 1.7 Section 7.4 |
| R708 to R712 | RES | 4.7 kΩ 1 % 0402 | Straps pulled down (PHYAD1, PHYAD2, PLLOFF, CFG_LDO0, CFG_LDO1) | catalog task | Rev 1.7 Tables 10 and 11, Section 7.9 |
| R713 | RES | 1 kΩ 1 % 0402 | PHYRSTB pull down | catalog task | power_tree.md 7, Calculation 4 |
| R714, R715 | RES | 510 Ω 1 % 0402 | Green and yellow LED series resistors | catalog task | Rev 1.7 Section 7.9 Figure 5 |
| R716 to R721 | RES | 22 Ω 1 % 0402 | Series resistors on RXC, RXCTL and RXD0 to RXD3 at U701 | catalog task | Decision of Dec 21 2026, value from ROCK64 and NanoPi R5S, rechecked after layout |
| R722 | RES | 0 Ω 0402 | Series position between U701 XTAL_OUT and Y701 | catalog task | Decision of Dec 21 2026, Calculation 2 |
| R723 to R728 | RES | 49.9 Ω 1 % 0402 | Series resistors on TXC, TX_CTL and TXD0 to TXD3 at U301 | UNI-ROYAL 0402WGF499JTCE, C25120 in passives.csv | Simulation of Dec 22 2026, Calculation 9 |

47 parts in all. No new non-passive part was chosen on this sheet. The four non-passives come from parts.csv with the JLCPCB stock recorded there (RTL8211F-CG 55,820 on Dec 20, HR911130A 29,127 on Dec 20, L327S250L11L 2,640 on Dec 21, XGL4030-222MEC 3,784 on Dec 20, five needed board wide).

## Connections and values

### Supplies

| Pin | Net | Decoupling | Source and reasoning |
|---|---|---|---|
| AVDD33 11, 40 | +3V3 | 100 nF at each pin | Rev 1.7 Table 9. The datasheet gives no per pin value. ROCK64 and Digilent fit 100 nF per pin |
| DVDD33 29 | +3V3 | 4.7 µF and 100 nF within 200 mil | Rev 1.1 Section 9.1.1 and Figure 10, power_tree.md 5A |
| DVDD_RG 28 | +3V3 | 4.7 µF (C715) and 100 nF (C703) | Rev 1.7 Table 9 says DVDD_RG takes the external pad supply when CFG_EXT is pulled high. Realtek gives no capacitor value. Digilent Arty Z7, ROCK64, ROCK 3A and ROCK 4D fit 4.7 µF and 100 nF or more on this rail, NanoPi R5S fits 1 µF and 100 nF |
| REG_OUT 30 | PHY_REG_OUT | L701 2.2 µH, then 4.7 µF and 100 nF X5R or X7R within 200 mil of L701 | Rev 1.7 Table 8 (2.2 or 4.7 µH) and Section 9.1 (X5R or X7R output capacitor, REG_OUT feeds only DVDD10 and AVDD10). Rev 1.1 Figure 10 and Table 50 (at least 600 mA) |
| AVDD10 3, 8, 38 and DVDD10 21 | +1V0_PHY | 100 nF at each pin | Rev 1.7 Table 9. ROCK64 and Digilent fit 100 nF per pin |
| GND 41 (exposed pad) | GND | | Rev 1.7 Table 9 |

+1V0_PHY is drawn as a power port so the four 1.0 V pins read clearly. It is a sheet only name and appears nowhere else on the board.

No ferrite bead was put in front of AVDD33. Realtek does not ask for one and power_tree.md has none. Digilent adds one on the Arty Z7.

### RGMII pad voltage, CFG_EXT and CFG_LDO

U301 bank 14 runs at 3.3 V (architecture doc, bank plan). Rev 1.7 Section 7.16 names 3.3 V as the standard RGMII I/O voltage, and Table 11 (PDF page 24) selects it with CFG_EXT = 1 and CFG_LDO[1:0] = 00, where CFG_EXT = 1 means the pads take the external DVDD_RG supply. So DVDD_RG goes to +3V3, LED0/CFG_EXT gets 4.7 kΩ to +3V3 (R705), and LED1/CFG_LDO0 and LED2/CFG_LDO1 get 4.7 kΩ to GND (R711, R712). CFG_LDO0 has an internal pull up (Table 6), so R711 is essential. DVDD_RG on the same rail as DVDD33 meets the Rt6 window of 0 to 5 ms and Note 5 of Table 53 (PDF page 60), because the two rise together.

### Other straps

The strap pins are type LI, which Rev 1.7 defines as latched during power up or reset (Section 6, PDF page 14). Realtek specifies 4.7 kΩ to DVDD_RG or GND (Table 11, Section 7.9) and says an external resistor is required (Section 7.8).

| Pin | Strap | Value | Resistor | Reasoning |
|---|---|---|---|---|
| RXD3 22 | PHYAD0 | 1 | R702 up | PHY address 1. Address 0 is the broadcast address and Table 11 lists 0x01 to 0x07 as valid |
| RXC 27 | PHYAD1 | 0 | R708 down | |
| RXCTL 26 | PHYAD2 | 0 | R709 down | |
| RXD2 23 | PLLOFF | 0 | R710 down | The PLL keeps running in ALDPS mode, which is also the internal default. The 30 mW the PLL off mode saves at 1.8 V RGMII (Table 6) does not matter on this board |
| RXD1 24 | TXDLY | 1 | R703 up | See the RGMII timing section |
| RXD0 25 | RXDLY | 1 | R704 up | See the RGMII timing section |

Rev 1.7 documents no register that changes TXDLY or RXDLY after reset (Table 45, MIICR, PDF page 55, has only the in-band CRS bit). The Linux Realtek driver does change both on the RTL8211F. It writes page 0xd08 register 0x11 bit 8 for the TX delay and page 0xd08 register 0x15 bit 3 for the RX delay, and its messages name the RXD1 and RXD0 straps as the source of the starting value. Realtek marks bit 3 of register 0x15 as reserved, so this is undocumented and serves only as an escape at bring up. The straps set the intended values.

The RX straps sit on the U701 side of the 22 Ω resistors, on nets PHY_RXC, PHY_RX_CTL and PHY_RXD0 to PHY_RXD3. The datasheet does not say at which instant of power up or reset they latch, so the levels must be right the whole time. PUDC_B is tied high to +3V3 on the FPGA sheet, which disables the FPGA's pull ups on every SelectIO pin after power up and during configuration (UG470 Table 2-4, page 22). U301 therefore adds only leakage before configuration ends (Calculation 5). After that the FPGA design must keep the six RGMII RX pins as inputs with no PULLUP or PULLDOWN constraint. Vivado's default pulldown on unused pins (UG908, BITSTREAM.CONFIG.UNUSEDPIN) draws 68 to 330 µA (DS181 Table 3) and could change the straps in a test bitstream without these ports, so the project's constraint file sets it to PULLNONE.

### RGMII series resistors

R716 to R721 put 22 Ω in series with the six outputs U701 drives, RXC, RXCTL and RXD0 to RXD3, right at the PHY pins. Realtek asks for no series resistors and gives no output impedance, so the value comes from Pine64 ROCK64, which fits 22 Ω on all six lines at the PHY, and FriendlyElec NanoPi R5S, which fits 22 Ω on RXD lines there. The aim is that the driver's own impedance plus the resistor comes near the 50 Ω trace. A web search on December 22, 2026 found no public model of the PHY outputs, so the value cannot be simulated and is checked on the first board.

R723 to R728 put 49.9 Ω in series with the six lines U301 drives, right at the FPGA. The first plan was to do without them and set only the drive strength in the XDC. The simulation of the finished layout showed that no drive setting works on its own (Calculation 9). RGMII_x is the net between U301 and the resistor, and PHY_x is the net between the resistor and U701.

### RGMII timing, TXDLY and RXDLY

Artix 7 packages have only HR I/O banks (UG475 v1.20 Table 1-8, PDF page 16), and UG471 (page 134) titles its ODELAYE2 section as not available in HR banks. DS181 Table 25 (page 26) likewise lists only IDELAY for Artix 7. U301 therefore cannot shift TXC against TXD with a delay line. U301 sends TXC edge aligned with the data from ODDR flip flops in the same bank, and TXDLY = 1 makes U701 add 2 ns to TXC internally (Table 11). The other way to get the TX delay would be a 90 degree MMCM clock for TXC, which ties up clocking resources and still needs the same skew budget, so the strap is the simpler choice.

For the receive direction RXDLY = 1 makes U701 delay RXC by 2 ns, so its outputs give at least 1.2 ns setup and 1.2 ns hold at the PHY pins (Table 60, TsetupT and TholdT, PDF page 67). That is not enough hold for U301 on its own. A -1 part with BUFIO needs 1.76 ns (DS181 Table 47, page 47), so the FPGA design must delay the five data and control lines with IDELAYE2, which every I/O block has (UG471 page 115). Calculation 7 gives the range. RXDLY = 1 is also the internal default of RXD0 (pull up).

### Management, interrupt and reset

| Pin | Connection | Source |
|---|---|---|
| MDC 13 | PHY_MDC port, no parts | Rev 1.7 Table 4. MDC period at least 80 ns (Table 59, PDF page 64) |
| MDIO 14 | PHY_MDIO port with 1.5 kΩ to +3V3 (R706) | Rev 1.7 Section 7.11.2 asks for 1.5 kΩ, Table 4 asks for a pull up to the I/O voltage |
| INTB/PMEB 31 | PHY_INT_N port with 4.7 kΩ to +3V3 (R707) | Open drain (Table 4). Section 7.4 asks for 4.7 kΩ to 3.3 V on PMEB, and Table 4 says both functions support a 3.3 V pull up |
| PHYRSTB 12 | PHY_RST_N port with 1 kΩ to GND (R713) | power_tree.md 7 and Calculation 4 |

PHYRSTB has an internal pull up and must be low for at least 10 ms for a full reset (Table 5, Section 7.17 and Figure 9, PDF page 37). U301 bank 14 floats until configuration ends because PUDC_B is tied high, so R713 is there to keep U701 in reset from power up until U301 drives the pin. The FPGA design then holds PHY_RST_N low for at least 10 ms more before releasing it, so the requirement does not depend on how long configuration takes.

After release the firmware waits for PHY_INT_N to go low before the first MDIO access. U701 pulls INTB low with its PHY register accessible interrupt at the point T2 (Figure 10, PDF page 59). That interrupt is enabled by default (Table 36, INER bit 5, PDF page 50), and reading INSR bit 5 clears it (Table 40, PDF page 53). A fixed wait of 72 ms is too short. The footnote of Section 7.17 (PDF page 37) says the 72 ms leaves out the 1.0 V rise time, and Figure 9 shows the 1.0 V rail collapsing during reset and rising again afterwards. Table 53 Note 6 then places full register access at T2, after the Rt5 window of up to 100 ms. If the interrupt cannot be used, the firmware waits for the 1.0 V rise, then 72 ms, then 100 ms. Realtek gives no figure for the 1.0 V rise.

The +3V3 ramp of 1.65 ms (power_tree.md 7) is inside the 0.5 to 100 ms Rt1 window of Table 53.

Power cycling has its own rule. Rt2 in Table 53 asks for at least 100 ms of 3.3 V off time, and Note 2 (PDF page 60) asks that both the 3.3 V supply and the 1.0 V output reach 0 V, with more than 100 ms between off and on. The Power sheet adds a bleed resistor on +3V3 for this. The 100 ms counts from the point where the rails are down, so the discharge time comes on top.

### LEDs

Section 7.9 and Figure 5 (PDF page 24) tie each LED's active level to its strap. A pin strapped high drives its LED active low (LED from 3.3 V through 510 Ω into the pin), and a pin strapped low drives it active high (LED from the pin through 510 Ω to GND). The 3.3 V pad setting forces CFG_EXT = 1 and CFG_LDO = 00, so LED0 is active low and LED1 and LED2 are active high.

J701 has two LEDs, so the two active high pins drive them and LED0 keeps only its strap resistor, which Section 7.9 allows ("the components of the LED path (LED+510Ω) can be removed"). Both LEDs then use the same circuit.

| LED | Driven by | Default function (Table 15, PDF page 34) | Circuit |
|---|---|---|---|
| Green, J701 pins 11 and 12 | LED2 pin 34 | 1000M link, blinks on traffic | Pin 34 to anode 11, cathode 12 through R714 510 Ω to GND |
| Yellow, J701 pins 14 and 13 | LED1 pin 33 | 100M link, blinks on traffic | Pin 33 to anode 14, cathode 13 through R715 510 Ω to GND |

U301 can give both LEDs other functions through Page 0xd04 Register 16 (Tables 16 to 18), for example link at any speed on one and activity on the other.

### Reference resistor

RSET pin 39 goes to GND through R701, 2.49 kΩ 1 %. Realtek's own documents give no value. Rev 1.1, Rev 1.4 and Rev 1.7 all describe the pin in Table 8 only as the external resistor reference. The Rev 1.4 page (PDF page 17) matches Rev 1.7 word for word apart from the revision number, and its application diagram (Figure 1, PDF page 10) is a block diagram without component values. The value comes from reference designs. Digilent Arty Z7 and Zybo Z7, Pine64 ROCK64, Radxa ROCK 3A and ROCK 4D, and FriendlyElec NanoPi R5S all use 2.49 kΩ. It stays open question 1.

### Crystal

Y701 pin 1 (Lucki's input terminal) goes to XTAL_IN pin 36 and pin 3 to XTAL_OUT pin 37 through R722. Each crystal terminal has an 18 pF C0G capacitor to GND (Calculation 1). R722 is a 0 Ω position. If the drive level turns out too high at bring up, a real value goes there, as FriendlyElec does with 100 Ω. C713 stays on the crystal side of R722 so that a fitted value limits what the pin can push into the crystal. ROCK 3A fits 22 Ω in the same place. Pins 2 and 4 go to GND. Against Table 56 (PDF page 62), the Lucki sheet states fundamental mode, ±10 ppm, ±20 ppm over temperature and ±2 ppm per year, ±32 ppm in all against ±50 ppm. It prints ESR 20 Ω without the word maximum, against the 50 Ω limit. It does not state AT cut, which Table 56 asks for, and it does not fix the drive level rating (Calculation 2). So Y701 is not shown to meet every line of Table 56 (open question 4). CLKOUT pin 35 stays open, as Table 2 asks when the MAC does not use it. U301 runs on its own 100 MHz clock and RGMII carries its own clocks, so CLKOUT has no use here.

### MDI and J701

The four MDI pairs run straight from U701 to J701 with no series parts, because the PHY has internal termination (Section 7.7, PDF page 22). The pairs map as HR911130A_pins.csv records (MDIP0/MDIN0 to pins 2 and 3, MDIP1/MDIN1 to 4 and 7, MDIP2/MDIN2 to 5 and 6, MDIP3/MDIN3 to 8 and 9).

J701 pin 1 joins the four chip side centre taps inside the jack (HanRun Rev A p.1). Rev 1.7 says nothing about centre taps and HanRun gives no application circuit. The references disagree. Radxa ROCK 3A puts 100 nF to GND on its HR911130C centre taps, Pine64 ROCK64 puts 10 nF on the HY911130A pin 1, and Digilent leaves the centre tap of its Pulse jack open. A capacitor to GND gives the chip side windings a common mode return, and leaving C714 unfitted gives the Digilent case, so the sheet fits 100 nF (confirmed Dec 21, 2026).

J701 pin 10 is the far side of the jack's internal 1000 pF 2 kV capacitor, whose other side collects the four 75 Ω Bob Smith resistors (HanRun Rev A p.1). Pin 10 and both shield legs go to GND. The board has no chassis net, and sheet 01 already ties the USB C shell to GND for the same reason. The 1000 pF 2 kV capacitor inside the jack stays in the cable side path, so the jack's isolation is not bypassed. Neither HanRun nor Realtek says how to connect pin 10 or the shield, so this is the board's own choice (confirmed Dec 21, 2026). Digilent instead joins its shield to GND through 1 MΩ in parallel with 1 nF 250 V, and Pine64 ties pin 10 to a chassis net that meets GND through a ferrite bead in parallel with 100 nF. A chassis net with one of those links would be the change to make if the board ever goes into an earthed enclosure.

## Calculations

### 1. Crystal load capacitors

With equal capacitors C on both pins and a parasitic capacitance Cpar on each pin (PHY pin plus pad and trace), the crystal sees

CL = (C + Cpar) / 2, so C = 2 × CL − Cpar.

CL is 12 pF (Lucki sheet). Rev 1.7 and Rev 1.1 give no XTAL pin capacitance, so Cpar cannot come from Realtek. It can be backed out of reference designs that state both the crystal's CL and the capacitors fitted.

| Reference | Crystal CL | Capacitors | Cpar = 2 × CL − C |
|---|---|---|---|
| Digilent Arty Z7 Rev D.0 sheet 3, fitted | ABMM-25.000MHz-B2-T. The ABMM sheet gives 18 pF as standard when the part number carries no CL, and B2 decodes as −20 to +70 °C and ±20 ppm | 27 pF (C209, C210) | 9.0 pF |
| Radxa ROCK 4D V1.11 page 17, crystal option not fitted | 9 pF (Y3 "NC/25MHz_9PF_10ppm") | 8.2 pF (C98, C101) | 9.8 pF |
| FriendlyElec NanoPi R5S page 22, fitted | 8 pF ("25MHz/15PPM/8pF"), with 100 Ω in series at XTAL_OUT | 15 pF (C9568, C9569) | 1.0 pF |

Radxa ROCK 3A fits the same 8.2 pF as the ROCK 4D, but its schematic does not state the crystal's CL, so it is left out. ROCK64 fits 12 pF without a stated CL.

The references imply 1.0 to 9.8 pF per pin. The first two agree on about 9.4 pF, which alone would lead to 15 pF, but the ROCK 4D reading is weak because that crystal is not fitted. The NanoPi reading alone would lead to 22 pF. So the capacitor is chosen for the whole range.

| C712 and C713 | CL at Cpar = 1.0 pF | CL at Cpar = 9.8 pF | Largest error against 12 pF |
|---|---|---|---|
| 15 pF | 8.0 pF | 12.4 pF | 4.0 pF low |
| 18 pF | 9.5 pF | 13.9 pF | 2.5 pF low |

The sheet uses 18 pF (changed from 15 pF on Dec 21, 2026). It stays within 2.5 pF of the 12 pF either way, and the low side matters more because the pulling per pF grows as the load falls. Open question 2 carries the check at bring up.

Frequency budget. Table 56 allows ±50 ppm including first year aging, the load capacitors and layout (Note 3). Y701 uses ±10 ppm at 25 °C, ±20 ppm over temperature and ±2 ppm in the first year, so ±32 ppm, which leaves 18 ppm for the capacitor and layout error. Lucki gives no motional capacitance, so the pulling per pF cannot be computed. The first board should be checked at CLKOUT pin 35, which runs by default (PHYCR2 bit 0 = 1, Page 0xa43 Register 25, PDF page 52), with a frequency counter before U301 turns it off. The pin has no trace or test pad, so the probe has to touch the pin itself.

### 2. Crystal drive level estimate

The current through the crystal is the current that the XTAL_IN pin voltage drives through the capacitance on that pin, because the pin itself takes almost none. That capacitance is C712 plus Cpar. With the 9.4 pF of the first two references, near the top of the range, it is 18 + 9.4 = 27.4 pF (Calculation 1). The first draft used C0 + CL, about half of this, and came out too low.

I = 2π × 25 MHz × 27.4 pF × Vrms = 4.30 mA per volt rms, and DL = ESR × I².

Table 56 gives the crystal output levels as at least 1.4 V high and at most 0.4 V low, so the swing is at least 1.0 Vpp. Realtek gives no maximum, and 3.3 Vpp is taken as the ceiling. Both ends assume the same swing on XTAL_IN and XTAL_OUT.

| Swing | Vrms | Current | DL at 20 Ω | DL if 20 Ω is the motional resistance and C0 is 2 pF |
|---|---|---|---|---|
| 1.0 Vpp | 0.354 V | 1.52 mA | 46 µW | 61 µW |
| 3.3 Vpp | 1.167 V | 5.02 mA | 504 µW | 662 µW |

The last column multiplies by (1 + C0 / CL)² = (1 + 2 / 13.7)² = 1.31, since the shunt capacitance raises the current in the quartz itself. Lucki does not say which resistance its 20 Ω is, and 2 pF is its maximum for C0.

Lucki offers 10, 100 or 300 µW without saying which applies to L327S250L11L. The upper end exceeds all three. Table 56 also lists 0.5 mW under the heading Crystal Requirements, which can be read as the most the PHY delivers or as the level the crystal must tolerate. Under the second reading none of Lucki's listed ratings would be enough.

The change to 18 pF is a trade. It raises the estimated drive by 26 percent, and the upper end now passes the 0.5 mW of Table 56, just barely at 504 µW and by about a third at 662 µW. With 15 pF the figure with shunt capacitance was already above it at 540 µW, and the crystal load could fall 4 pF low, which risked the frequency limit. Both estimates assume the full 3.3 V swing at the pin, which Realtek does not state. R722 is there to cut the drive after a measurement on the first board.

R722 is the place to lower the drive. ROCK 3A fits 22 Ω there and NanoPi R5S 100 Ω. The capacitance of the C713 node has a reactance of 232 Ω at 25 MHz, so values that small may change the drive only a little. The final value has to come from a measurement (open question 3).

### 3. Supply capacitance

+3V3 gets two 4.7 µF and four 100 nF here, 9.8 µF in all. C715 adds 4.7 µF to what power_tree.md 2 counted for the PHY in its estimate of about 170 µF for the rail, so the rail stays near 175 µF, inside the 200 µF limit.

+1V0_PHY gets C706 4.7 µF, C707 100 nF and four 100 nF at the pins, 5.2 µF nominal. Rev 1.1 Table 50 (PDF page 54) characterizes the regulator with 4.7 µF and with 10 µF output capacitors, so 5.2 µF lies inside the tested range. At 1.0 V the DC bias loss of a 16 V X5R part is small.

L701 is rated 3.1 A at 10 percent drop with 15 mΩ DCR (power_tree.md 2), above the 600 mA Rev 1.1 Table 50 Note 2 asks for and far below the 0.8 Ω of Note 3.

### 4. PHYRSTB pull down

PHYRSTB must stay below the 0.8 V VIL of a 3.3 V input (Rev 1.7 Table 58, PDF page 63) while U301 is not yet configured. With PUDC_B high the FPGA's pull up is disabled (UG470 Table 2-4, page 22), so U301 adds at most its 15 µA leakage (DS181 Table 3, page 3). The other current comes from U701's internal pull up (Table 5, type I/PU). No Realtek revision on file gives its value, so the check solves for the smallest value that still works.

Inputs are the +3V3 worst case of 3.456 V (power_tree.md 2, power save counted) and R713 at plus 1 percent, 1.01 kΩ.

- Leakage alone gives 15 µA × 1.01 kΩ = 0.015 V.
- At 0.8 V the resistor sinks 792 µA. Less 15 µA of leakage, 777 µA is left for the internal pull up, which then has 2.656 V across it. The limit is 2.656 V / 777 µA = 3.4 kΩ.

So 1 kΩ keeps the pin low for any internal pull up above 3.4 kΩ, far below what an integrated pull up would be. 4.7 kΩ would need the pull up to be above 17 kΩ, and Realtek publishes no value, so I kept 1 kΩ on December 21, 2026. PHY_RST_N is still measured on the first board with U301 unconfigured.

When U301 drives the pin high, R713 draws at most 3.5 mA, so the XDC sets at least 4 mA drive on PHY_RST_N (DS181 Table 8).

### 5. Strap levels

U301's input leakage is at most 15 µA (DS181 Table 3). Through 4.7 kΩ that moves a strapped line by 0.07 V, far inside the 0.8 V VIL and 2.0 V VIH of Table 58. This holds before configuration too, since PUDC_B is high. The 22 Ω resistors do not change it, because the straps sit on the U701 side. Each RX line also sees 8 pF of FPGA pad capacitance (DS181 Table 3), which adds nothing at the DC strap level.

### 6. LED current

The active high pins drive 3.3 V logic (Table 58 note, all pins not listed run at 3.3 V). HanRun rates the LEDs at 1.8 V min and 2.8 V max forward voltage at 20 mA. Through 510 Ω the current is (3.3 V − VF) / 510 Ω, about 1.0 mA at 2.8 V and 2.9 mA at 1.8 V. At these low currents the forward voltage sits below the 20 mA figure, so the current stays above about 1 mA. Realtek gives no LED pin drive current, so 510 Ω is used as Figure 5 shows rather than a lower value. Table 58 guarantees only 2.4 V for a high output, which would leave 1.2 mA for a 1.8 V LED and less for a higher forward voltage, so the brightness is to be looked at on the first board.

### 7. RGMII timing budget

Table 60 asks for data to clock skew within ±0.5 ns at a transmitter without internal delay (TskewT). With TXDLY = 1 that applies to U301's TX outputs including the board, so TXC, TX_CTL and TXD0 to TXD3 should come from ODDR in one bank and be length matched.

In the receive direction U701 guarantees at least 1.2 ns setup and 1.2 ns hold at its pins (TsetupT, TholdT). DS181 Table 47 (page 47) asks for −0.38 ns setup and 1.76 ns hold at the pins of a -1 part that captures with BUFIO. The hold is short by 0.56 ns, so an input delay d on RX_CTL and RXD0 to RXD3 is required.

- Hold needs 1.2 ns + d to be at least 1.76 ns, so d is at least 0.56 ns.
- Setup needs 1.2 ns − d to be at least −0.38 ns, so d is at most 1.58 ns.
- The centre is 1.07 ns, with 0.51 ns to either side for trace mismatch, tap error and jitter.

One IDELAYE2 tap is 1 / (32 × 2 × 200 MHz) = 78 ps with a 200 MHz reference (DS181 Table 25, page 26). The range is 8 to 20 taps and the centre is about 14 taps. Table 47 is specified for SSTL15 and these pins are LVCMOS33, so the final value comes from the Vivado timing report and a tap sweep on the first board. A capture clock on BUFG or an MMCM would need its own numbers.

### 8. MDC

Table 59 gives a 80 ns minimum MDC period with 32 ns minimum high and low times, so MDC may run at up to 12.5 MHz.

### 9. Transmit lines and R723 to R728

The simulation uses the driver model Vivado exports for the exact part and the traces of the finished board. tools/si/README.md describes it. The PHY accepts −0.3 to 3.6 V at its inputs, reads below 0.8 V as low and above 2.0 V as high, and wants 1.0 ns of setup and hold with its own 2 ns clock delay (Tables 11 and 60). Its input threshold can lie anywhere between 0.8 and 2.0 V, so the margins below hold for the worst threshold. The timing covers a PHY pin of 3, 5 and 8 pF, because Realtek gives no value. The table holds the worst of the three model corners.

| Output setting | Series resistor | Voltage at the PHY | Setup left | Hold left |
|---|---|---|---|---|
| 16 mA fast | none | −1.86 to 5.07 V | −1206 ps | −1024 ps |
| 12 mA fast | none | −1.38 to 4.28 V | −846 ps | 46 ps |
| 8 mA fast | none | −0.28 to 3.65 V | −466 ps | −462 ps |
| 4 mA fast | none | −0.25 to 3.58 V | −1540 ps | −1478 ps |
| 12 mA slow | none | −0.70 to 3.77 V | −688 ps | −690 ps |
| 16 mA fast | 43 Ω | −0.38 to 3.71 V | 86 ps | 70 ps |
| **16 mA fast** | **49.9 Ω** | **−0.25 to 3.59 V** | **46 ps** | **26 ps** |
| 16 mA fast | 56 Ω | −0.16 to 3.53 V | 0 ps | −16 ps |
| 12 mA fast | 49.9 Ω | −0.18 to 3.50 V | −70 ps | −92 ps |

Strong outputs ring past the input limits when nothing slows them, and weak ones are too slow at the threshold. 49.9 Ω with 16 mA is the only row that meets both limits. The typical corner has 216 ps of setup and 208 ps of hold left, and with a threshold at 1.4 V more than 550 ps are left in every corner. The skew between the outputs of U301 and the tolerance of the 2 ns delay inside U701 still come off these margins.

TXC rises in 354 to 708 ps when the PHY pin has 3 or 5 pF, and the PHY wants at most 750 ps. A pin of 8 pF gives 692 to 946 ps, which passes the limit in the typical and the slow corner, so the clock edge is on the list for the first board. Each resistor turns about 12 mW into heat at 125 MHz, estimated from 9 pF charged to 3.3 V, and is rated for 62.5 mW.

## Interface

| Port | Direction from this sheet | Pin |
|---|---|---|
| RGMII_TXC | input | R723, then U701 20 |
| RGMII_TX_CTL | input | R724, then U701 19 |
| RGMII_TXD0 to RGMII_TXD3 | input | R725 to R728, then U701 18, 17, 16, 15 |
| RGMII_RXC | output | R716, then U701 27 (PHYAD1 strap) |
| RGMII_RX_CTL | output | R717, then U701 26 (PHYAD2 strap) |
| RGMII_RXD0 to RGMII_RXD3 | output | R718 to R721, then U701 25, 24, 23, 22 (RXDLY, TXDLY, PLLOFF, PHYAD0 straps) |
| PHY_MDC | input | U701 13 |
| PHY_MDIO | bidirectional | U701 14 |
| PHY_INT_N | output | U701 31 |
| PHY_RST_N | input | U701 12 |

The names and directions match interface.py exactly and every port reaches a U701 pin, the six receive outputs through their 22 Ω resistors and the six transmit inputs through their 49.9 Ω resistors. No change to interface.py is proposed. The FPGA sheet should know that RGMII_RXC needs a clock capable pin (architecture doc), that the six RX pins must have no pull constraint, that PUDC_B must be tied high for the PHY_RST_N and strap levels to hold, that PHY_RST_N carries a 1 kΩ pull down and needs at least 4 mA drive, that IDELAYE2 is required on the five RX data and control lines (Calculation 7), and that PHY_INT_N signals when MDIO may start.

## Layout notes for later

- DVDD33 trace wider than 40 mil, REG_OUT trace wider than 60 mil, no vias in either (Rev 1.1 Section 9.1.1). At the pins the copper has to narrow, to 0.6 mm at pins 28 and 29 together and to 0.4 mm at pin 30, because the pins are 0.4 mm apart.
- L701 within 200 mil of pin 30 and on the U701 side. C706 and C707 within 200 mil of L701. C701 and C702 within 200 mil of pin 29, C701 on the U701 side (Rev 1.1 Section 9.1.1). C715 and C703 at pin 28. Rev 1.1 warns that breaking these rules can damage the IC.
- Each 100 nF at its own pin with a short via to the GND plane. The exposed pad gets the 3 by 3 paste windowpane from Phase 3 and a via array to GND.
- Y701, C712, C713 and R722 close to pins 36 and 37 with no other signals under them.
- MDI pairs as 100 Ω differential pairs from U701 to J701 on L1, except pair 2. The pads of pair 2 sit between those of pair 1 at the jack, so pair 2 changes to L6 with one via per line. Keep the cable side area of J701 and pin 10 clear of other copper, since Phase 3 found only 1.04 mm from pin 10 to pad 8.
- RGMII as 50 Ω lines kept short and length matched inside the TX group and inside the RX group. R716 to R721 right at the U701 pins, with the strap resistors between the pin and the 22 Ω part on the shortest possible stubs. R723 to R728 go beside U301, as close to its balls as the breakout allows, and TXC must not arrive later than any data line.
- R714 and R715 may sit near J701 or near U701, wherever the LED traces are shortest.

## Bring up notes

- Power cycling. Let +3V3 and +1V0_PHY both fall to 0 V and stay there for at least 100 ms before power returns (Table 53 Rt2 and Note 2, PDF page 60). The bleed resistor on the Power sheet acts on +3V3 only, so check that +1V0_PHY also reaches 0 V.
- PHY_RST_N. Measure it with U301 unconfigured. It must be below 0.8 V. R713 at 1 kΩ gives that for any internal pull up above 3.4 kΩ (Calculation 4).
- First MDIO access. Wait for PHY_INT_N to go low after reset.
- RX capture. Sweep the IDELAYE2 taps around 14 and set the middle of the working range.
- Transmit lines. Set all six outputs to LVCMOS33 with SLEW FAST and DRIVE 16, as the constraint file does. Look at TXC and TXD3 at the U701 pins. The voltage must stay between −0.3 and 3.6 V and TXC must rise within 750 ps from 20 to 80 percent.
- Crystal. Measure the frequency at CLKOUT pin 35 and the drive level at Y701.
- RGMII delays. The undocumented page 0xd08 bits can change TXDLY and RXDLY if a strap value turns out wrong.

## Open questions

1. **RSET value.** Rev 1.1, Rev 1.4 and Rev 1.7 name pin 39 but give no value anywhere, including their application diagrams. Six reference boards use 2.49 kΩ, and the sheet uses 2.49 kΩ 1 %. It should be confirmed against Realtek's own reference schematic, which is not on disk.
2. **Crystal frequency.** C712 and C713 are 18 pF since December 21, 2026. The references imply 1.0 to 9.8 pF of parasitic capacitance per pin, so the crystal sees 9.5 to 13.9 pF against its 12 pF (Calculation 1). Only 18 ppm of the 50 ppm budget is left, so the frequency has to be measured on the first board.
3. **Crystal drive level.** Calculation 2 puts the drive between about 46 and 504 µW, and up to about 662 µW with the shunt capacitance counted, so the upper end passes 0.5 mW. Lucki lists 10, 100 or 300 µW without saying which applies, and Table 56 can be read as asking for a crystal that tolerates 0.5 mW. Ask Lucki for the rating, measure the drive on the first board, then set R722.
4. **Lucki sheet gaps.** The sheet does not state AT cut and does not call the 20 Ω a maximum. A related Lucki sheet (L327S250V11L, noted in F_xtal25.json) lists 20 Ω as the maximum, but it is another part number. Ask Lucki together with question 3.
5. **RGMII receive resistors.** The layout is done, but without a model of the PHY outputs the 22 Ω of R716 to R721 cannot be simulated. Measure the ringing at U301 on the first board and change the value if needed.

## Settled on December 21, 2026

I made these decisions after the first draft of this sheet.

- 22 Ω series resistors on the six receive outputs, none on the transmit lines. The simulation of December 22, 2026 changed the second half. R723 to R728 now sit in the transmit lines.
- A 0 Ω position in series with XTAL_OUT.
- PUDC_B tied high to +3V3 on the FPGA sheet. R713 stays at 1 kΩ (see Calculation 4).
- C715, 4.7 µF at DVDD_RG, added after the independent review.
- C714 stays at 100 nF, and J701 pin 10 and the shield go to GND.
- C712 and C713 go from 15 pF to 18 pF, which centers the crystal load better over the range of parasitic capacitance (Calculation 1).

AVDD33 has no ferrite bead. Digilent fits one, but Realtek does not ask for it.

Reference designs that disagree with the datasheet, reported as found. Digilent uses a 3.3 µH regulator inductor where Rev 1.7 Table 8 allows 2.2 or 4.7 µH, 390 Ω LED resistors where Figure 5 shows 510 Ω, and 1.2 kΩ strap pull downs where Table 11 names 4.7 kΩ. FriendlyElec pulls INTB up with 10 kΩ where Section 7.4 names 4.7 kΩ. Radxa pulls MDIO up with 1.8 kΩ where Section 7.11.2 names 1.5 kΩ. The sheet follows the datasheet in each case.
