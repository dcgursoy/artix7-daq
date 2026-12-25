# Artix-7 DAQ, Rev A

This is a two channel data acquisition board I designed around an Artix-7 FPGA. It is meant to
sample both inputs at 125 MSPS with 14 bits, keep the capture in DDR3L memory and send it to a
computer over gigabit Ethernet. I did the whole design in Altium Designer, from picking the parts to
a release that a fab and an assembler can order from.

![Rev A in Altium's 3D view, top side](docs/figures/board_3d.webp)

| | |
|---|---|
| Inputs | 2 SMA channels, 1 Vpp full scale into 50 Ω, THS4541 amplifiers, third order low pass filter at about 50 MHz |
| ADC | ADS4245, 14 bit, 125 MSPS, 15 LVDS pairs into the FPGA. The 12 bit ADS4225 fits the same footprint |
| FPGA | XC7A35T-1FTG256C |
| Memory | 512 MB of DDR3L on a 16 bit bus at 650 Mb/s per pin, about one second of both channels at full rate |
| Host link | Gigabit Ethernet through an RTL8211F, and USB-C for JTAG and a serial port |
| Supply | 5 V at 3 A from USB-C, four buck converters and four LDOs |
| Board | 100 x 100 mm, 6 layers, 1.6 mm, 435 parts, 315 nets, 1,563 vias |

## Status

Rev A is designed but not built, and I have not measured anything yet. The performance figures here
are design targets, calculations or simulation results. I have not written any FPGA code for it
either.

- Altium's full design rule check finds 0 violations, and the board matches the schematic.
- AMD's memory generator accepts the DDR3L pinout, and Vivado places all 132 user pins.
- I simulated the memory and Ethernet transmit lines on the finished layout with the driver models
  that Vivado exports for this FPGA. The memory lines all pass. The Ethernet lines overshot, so I
  added a 49.9 Ω resistor to each of the six.
- Ethernet timing is where the margin is thinnest. The slowest case has 46 ps of setup time and 26 ps
  of hold time left, and the skew between the FPGA's outputs still comes off that.

The files to order from are in [`release/RevA`](release/RevA/README.md). The README there also lists
what I still have to check before an order.

![Ethernet transmit lines without and with the 49.9 Ω resistors, simulated](docs/figures/ethernet_simulation.webp)

## Where things are

| Path | What |
|---|---|
| `Artix7_DAQ.PrjPcb` with the `.SchDoc`, `.PcbDoc` and library files | The Altium project |
| [`docs/Artix7_DAQ_Architecture.md`](docs/Artix7_DAQ_Architecture.md) | The architecture, the main parts and the pin and bank plan |
| [`docs/design_log.md`](docs/design_log.md) | What I decided, why, and the datasheet section behind it |
| [`docs/power_tree.md`](docs/power_tree.md) | Regulators, dividers, limits and the order in which the rails start |
| [`docs/sheet_specs`](docs/sheet_specs) | One record per schematic sheet with the source of every value |
| [`docs/layout_plan.md`](docs/layout_plan.md) | The layout plan, with the stack, the widths and the length limits |
| [`docs/pinout`](docs/pinout) | FPGA pin plan and the constraint files for Vivado |
| [`docs/part_verification`](docs/part_verification) | Pin tables and land patterns with the drawing behind each one |
| [`docs/parts.csv`](docs/parts.csv) | Every chosen part with its stock on the date I checked |
| [`tools`](tools) | Scripts for the schematic, the placement, the routing, the checks, the simulation and the release |
| [`release/RevA`](release/RevA) | Gerber and drill files, ODB++, parts list, placement file, schematics, assembly drawing and STEP |

![Top side drawn from the released Gerber files](docs/layout/gerber_top.png)

## Notes on the scripts

Some of them read `docs/ref/xc7a35tftg256pkg.txt`. That is AMD's own package file, so I left it out.
AMD has it for download
[here](https://www.xilinx.com/content/dam/xilinx/support/packagefiles/a7packages/xc7a35tftg256pkg.txt).
I also left out the datasheets the documents cite and Murata's simulation models.

The scripts swap files with Altium through a fixed folder, `C:\Users\Public\altium_mcp\artix7`.
