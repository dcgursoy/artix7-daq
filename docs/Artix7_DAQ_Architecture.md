# Artix7_DAQ Architecture

Rev 4, December 21, 2026. Part selection (Phase 1) is approved and recorded in docs/parts.csv and docs/design_log.md. The schematic is finished and reviewed (Phase 6), and the board follows docs/layout_plan.md.

## Goal

A two channel, 14 bit, 125 MSPS acquisition board built around an Artix-7 FPGA. Samples are captured over DDR LVDS and buffered in DDR3L so both channels can be recorded at full rate for about a second. Captures are processed in the FPGA and sent to a host computer over Gigabit Ethernet. The board is fabricated and assembled at JLCPCB on 6 layers.

## Key decisions

| Area | Decision |
|---|---|
| FPGA | XC7A35T-1FTG256C, 1.0 mm pitch BGA |
| ADC | TI ADS4245, dual 14 bit 125 MSPS, DDR LVDS outputs, single 1.8 V supply. The board routes all 15 LVDS pairs so the pin compatible 12 bit ADS4225 also fits as a fallback |
| Capture memory | One Micron MT41K256M16TW-107 DDR3L, 4 Gb x16 (512 MB), through the AMD MIG controller |
| Host link | Gigabit Ethernet through an RTL8211F-CG PHY on RGMII |
| Programming | FT2232H with channel A as JTAG and channel B as UART, plus a 2 mm JTAG header as backup |
| Configuration | Master SPI from a QSPI flash |
| Power input | USB-C at 5 V. The board needs a source that advertises 5 V at 3 A, which the silkscreen and docs state |
| Stackup | 6 layers at JLCPCB with controlled impedance |

## Block diagram

```
 SMA CH1 ─ 50R term ─ FDA ─ anti alias LPF ─┐
                                             ├─ ADS4245 ══ 15 LVDS pairs ══ bank 15 ╗
 SMA CH2 ─ 50R term ─ FDA ─ anti alias LPF ─┘      ▲                                ║
                               125 MHz low jitter XO┘                                ║
                                                                                     ║
 DDR3L x16 512 MB ═════════════════════════════════════ banks 34 and 35 ══ XC7A35T ╝
 100 MHz LVDS XO ─ AC coupled ─ bank 35 clock pair, MIG and system clock
                                                                              │   │
 USB-C ─┬─ FT2232H ── JTAG and UART ──────────────────────────────────────────┘   │
        │                   QSPI flash, RGMII ─ RTL8211F ─ RJ45 ───────────── bank 14
        └─ 5 V ─ bucks and LDOs ─ 1.0, 1.35, 1.8, 2.5, 3.3 V, VTT, clean analog rails
```

## Main parts

| Function | Part | LCSC | Notes |
|---|---|---|---|
| FPGA | XC7A35T-1FTG256C | C1521698 | 227 in stock at JLCPCB on Dec 20, 2026 |
| ADC | ADS4245IRGCR | C2670792 | VQFN 64, 9 x 9 mm. Only 3 in stock at JLCPCB on Dec 20, 2026. The ADS4225IRGCT (C2862966) fits the same footprint and is the fallback |
| DDR3L | MT41K256M16TW-107:P | C253882 | FBGA 96, 8 x 14 mm, 1,809 in stock at JLCPCB on Dec 20, 2026 |
| Ethernet PHY | RTL8211F-CG | C187932 | WQFN 40, RGMII I/O at 3.3, 2.5, 1.8 or 1.5 V |
| USB bridge | FT2232HL-REEL | C27882 | LQFP 64, with a 93LC56BT-I/OT EEPROM (C190271) so Vivado can program it as a cable |
| Config flash | W25Q128JVSIQ | C97521 | 128 Mb, listed in UG908 2025.2 as w25q128jvq |
| ADC clock | YXC OB3225125MLDB6SI-00 | C5173622 | 125 MHz LVDS, 0.1 ps typical jitter from 12 kHz to 20 MHz |
| System clock | YXC OB2EL89CLIB112YLC-100M | C27636948 | 100 MHz LVDS into a bank 35 clock pair, same series and footprint as the ADC clock |
| Driver amp | THS4541QRGTRQ1, one per channel | C2868716 | Runs from a 3.3 V analog rail and a minus 0.232 V rail from an LM7705MM/NOPB (C129980) per channel |
| DDR VTT | TPS51200DRCR | C34771 | Supplies 0.675 V VTT and buffered VREF |

Stock at JLCPCB changes daily, so each part gets rechecked right before ordering. The regulators are listed in the power tree section and in docs/parts.csv.

## Data rate and capture memory

Both channels at full rate produce 2 × 125 MSPS × 14 bits, which is 3.5 Gb/s, or 4.0 Gb/s if each sample is stored in 16 bits. Gigabit Ethernet carries roughly 0.95 Gb/s of payload, so the board captures into DDR3L at full rate and then reads the capture out over Ethernet more slowly.

The -1 speed grade Artix-7 runs DDR3L at up to 667 MT/s with the 4:1 MIG controller (DS181 Table 16). The 100 MHz system clock reaches 650 MT/s, because UG586 limits the MIG PLL multiplier to 16 and 100 MHz × 13 / 4 gives a 325 MHz memory clock. A x16 bus at 650 MT/s peaks at about 10.4 Gb/s, so the 4.0 Gb/s write stream leaves good margin even after refresh and controller overhead. At 500 MB/s, 512 MB holds about 1.07 seconds of both channels.

FPGA processing such as an FFT or a digital downconverter can still run on top of this to stream reduced data continuously.

## Clocking

The ADC sample clock comes from a dedicated low jitter 125 MHz oscillator. At a 50 MHz input and about 73 dB SNR, the jitter that would cost 3 dB of SNR is 1 / (2π × 50 MHz × 10^(73/20)), or about 0.7 ps rms. A target below 0.5 ps keeps the clock from limiting the ADC, and the chosen oscillator is 0.1 ps typical. The ADC output clock goes to a clock capable pin pair in bank 15 so the capture is source synchronous.

A 100 MHz LVDS oscillator drives the MIG system clock and the FPGA system logic. UG586 requires the MIG clock on a clock capable pin in the memory's I/O column, and UG475 Figure 1-6 shows banks 34 and 35 form that column in FTG256. Bank 34 has no clock capable pins bonded out, so the clock enters one of bank 35's four clock pairs. It is AC coupled and biased to half of VCCO as UG586 Figure 65 shows for an LVDS source in a bank at another voltage. The MIG pinout tool confirms which pair. The 200 MHz IDELAYCTRL reference is generated inside the FPGA from an MMCM. The PHY uses its own 25 MHz crystal.

## Analog front end

Each channel goes from an SMA connector into a 50 Ω termination, then into a DC coupled fully differential amplifier that converts single ended to differential. A third order low pass filter around 50 MHz handles anti aliasing below the 62.5 MHz Nyquist frequency. A small RC network at the ADC inputs absorbs sampling kickback. The amplifier's output common mode comes from the ADC's VCM pin. The ADC full scale is about 2 Vpp differential, so with the amplifier gain of 2 each input takes 1 Vpp (+4 dBm) at full scale. A BAV99 dual diode clamps each input as TI's THS4541 circuit shows. (Range and clamps decided Dec 21, 2026.)

## FPGA bank plan (proposed)

The FTG256 package has an uneven bank layout. Banks 14 and 15 sit in the left I/O column and banks 34 and 35 in the right one (UG475 Figure 1-6). Banks 14, 15 and 35 each have 50 user I/O with four byte groups and eight clock capable pins. Bank 34 has only 20 user I/O, only two byte groups and no clock capable pins. Bank 14 also carries the configuration pins.

| Bank | VCCO | Contents |
|---|---|---|
| 0 | 3.3 V | Configuration and JTAG, with CFGBVS tied to VCCO_0 and M[2:0] set to 001 for master SPI |
| 14 | 3.3 V | QSPI flash pins, RGMII to the PHY with RXC on a clock capable pin, MDIO, PHY reset, UART, LEDs, buttons and the expansion header (moved here from bank 34 on Dec 21, 2026) |
| 15 | 2.5 V | ADC LVDS data pairs, ADC output clock on a clock capable pair, ADC SPI and reset. 2.5 V lets the internal 100 Ω DIFF_TERM be used |
| 34 | 1.35 V | DDR3L data byte 1 (DQ8 to DQ15) in byte group T0, which is complete in this package. Its other pins stay unused (decided Dec 21, 2026) |
| 35 | 1.35 V | DDR3L data byte 0 (DQ0 to DQ7), address, command and control, and the 100 MHz system clock on a clock capable pair in a byte group without data |

The DDR3L goes in banks 34 and 35, not 15, because bank 15 holds configuration address pins in BPI mode, and keeping it at 2.5 V avoids any CFGBVS conflict. The ADC SPI and reset lines are driven from the 2.5 V bank, so their input thresholds need to be checked against 2.5 V drive. The whole plan gets checked in the Vivado I/O planner, and the DDR3L pins come from the MIG wizard's pinout for `xc7a35tftg256-1`.

## Power tree

The detailed power tree, with feedback dividers, capacitors, the power good chain and the datasheet sources, is in docs/power_tree.md (Phase 2). This table summarizes it.

| Rail | Loads | Budget | Regulator |
|---|---|---|---|
| 5 V in | USB-C sink, at least 3 A advertised | 15 W available | USB-C CC pulldowns and input protection, see power_tree.md |
| 1.0 V | VCCINT and VCCBRAM | 1.5 A | TPS62130ARGTR buck |
| 1.8 V | VCCAUX, VCCADC through a ferrite filter | 0.33 A | TPS62130ARGTR buck |
| 3.3 V | VCCO banks 0 and 14, PHY, FT2232H, flash, 100 MHz oscillator, the AVDD, DRVDD and 2.5 V LDOs, and up to 0.5 A for accessories on J301 | 1.85 A | TPS62130ARGTR buck |
| 1.35 V | DDR3L VDD and VDDQ, VCCO banks 34 and 35, VTT regulator input | 1.15 A | TPS62130ARGTR buck |
| 0.675 V VTT | DDR3L address and command termination | 0.5 A sink or source | TPS51200DRCR |
| VREF | DDR3L VREFCA and VREFDQ, and the VREF pins of banks 34 and 35 | Microamps | TPS51200 REFOUT from a 0.1 percent divider of 1.35 V |
| 1.8 V analog | ADC AVDD | 0.13 A | TPS7A2018PDBVR low noise LDO from 3.3 V |
| 1.8 V digital for the ADC | ADC DRVDD | 0.12 A | A second TPS7A2018PDBVR from 3.3 V, enabled with the 2.5 V LDO so the ADC never drives an unpowered bank 15 (decided Dec 21, 2026) |
| 2.5 V | VCCO bank 15 | 0.1 A | TLV73325PDBVR LDO from 3.3 V, stable with the bank's 58 µF of decoupling |
| 3.3 V analog | Two THS4541-Q1 drivers, two LM7705, the 125 MHz ADC clock | 0.1 A | TPS7A2033PDBVR low noise LDO from 5 V |
| Minus 0.232 V | Negative supply of each driver | 14 mA each | LM7705MM/NOPB, one per channel |

The bucks deliver about 9.8 W with the 0.5 A for accessories, inside a 5 V 3 A USB-C supply. The power up order is 1.0 V, then 1.8 V, then 3.3 V, then 1.35 V with the four LDOs, then VTT, chained through power good pins. After a restart a TPS3808G01 holds 3.3 V off for at least 0.21 s and two 200 Ω resistors empty the rail in under 0.1 s, so the Ethernet PHY sees the 100 ms off time it needs (added Dec 21, 2026). This follows the DS181 order, Micron's power up Condition A and the RTL8211F rise time limit. The FPGA power estimate gets refined with AMD's Power Estimator once the logic is sketched.

## Stackup

JLCPCB 6 layer JLC06161H-3313F, 1.55 mm thick, with L1 signal, L2 ground, L3 inner high speed signal, L4 power, L5 ground and L6 signal (chosen Dec 21, 2026). In this stack L3 lies 0.15 mm from the ground on L2. JLCPCB's default stack would put it 0.11 mm from the split power layer instead. Impedance targets are 100 Ω differential for LVDS, the clocks and the Ethernet MDI pairs, 90 Ω differential for USB, and 50 Ω single ended for RGMII, the flash and the analog inputs. DDR3L impedance, length matching within each byte lane and fly by address routing follow the PCB guidelines in UG586. The trace widths are in docs/layout_plan.md and come from JLCPCB's impedance calculator.

## Reference documents

DS181 for Artix-7 electrical limits and power sequencing. UG475 for packaging and pinout. UG471 for SelectIO standards and DIFF_TERM rules. UG470 for configuration. UG483 for 7 Series PCB design and decoupling. UG586 for MIG, DDR3L pinout rules and DDR3L PCB guidelines. The AMD package pinout file `xc7a35tftg256pkg.txt`. The ADS42xx datasheet SBAS533E, which covers both the ADS4245 and the ADS4225, and the MT41K256M16TW, RTL8211F and FT2232H datasheets.

## Open items to verify

1. Closed on Dec 21, 2026. MIG 4.2 accepts the planned pinout for `xc7a35tftg256-1` with DDR3L x16 at 650 Mb/s, data byte 1 in bank 34, external VREF and the system clock on bank 35, and its example design places on those pins.
2. Answered on Dec 20, 2026. VCM is 0.95 V (SBAS533E Table 7.7), AVDD draws 130 mA and DRVDD 120 mA at most in LVDS mode, and the SPI inputs accept 1.8 V and 3.3 V logic with VIH of 1.3 V (Table 7.8). The datasheet's spec tables govern where its text disagrees.
3. Closed on Dec 20, 2026. UG908 2025.2 lists the FT2232H for program_ftdi, and FT2232H Section 7 requires a 16 bit 93LC46, 56 or 66.
4. Closed on Dec 20, 2026 with the W25Q128JVSIQ.
5. Closed on Dec 20, 2026.
6. Closed on Dec 21, 2026. All 132 user pins pass the design rule check and placement in Vivado 2025.2.1. The design log lists the faults used to test the checks.
7. Found on Dec 20, 2026. The MIG system clock cannot come from the 100 MHz oscillator on bank 14. UG475 Figure 1-6 puts banks 34 and 35 in their own column, UG586 requires the MIG clock on a clock capable pin in that column, and bank 34 has no clock capable pins in FTG256. The clock must enter one of bank 35's four clock pairs. UG586 also limits the PLL multiplier to 16, so 100 MHz gives 650 Mb/s rather than 667 Mb/s. Decided on Dec 20, 2026 to use one 100 MHz LVDS oscillator on a bank 35 clock pair and run DDR3L at 650 Mb/s.

8. Decided on Dec 21, 2026. A x16 DDR3L with data mask and chip select, plus the 100 MHz clock pair, needs more than bank 35's 50 pins under UG586's pin rules. One data byte moves to bank 34 byte group T0, so bank 34 runs at 1.35 V and the header and LEDs move to bank 14. Byte 1 takes bank 34, because that order leaves the two byte lanes uncrossed on the way to the memory.
9. Decided on Dec 21, 2026. ADC DRVDD comes from its own TPS7A2018 enabled with the 2.5 V LDO, so the ADC's outputs never drive bank 15 while it is unpowered. Each input takes 1 Vpp at full scale and gets a BAV99 clamp.