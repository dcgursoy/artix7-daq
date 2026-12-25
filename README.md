# Artix-7 DAQ, Rev A

A two channel data acquisition board built around an Artix-7 FPGA. It samples both inputs at
125 MSPS with 14 bits, keeps the capture in DDR3L memory and sends it to a computer over gigabit
Ethernet. I designed it in Altium Designer, from the part choice to a release that a fab and an
assembler can order from.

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

The Rev A design is finished. It has not been built or measured yet, so every performance figure
here is a design target, a calculation or a simulation. There is no FPGA code yet.

- The full design rule check in Altium reports 0 violations, and the schematic and the board match.
- AMD's memory generator accepts the DDR3L pinout, and all 132 user pins place in Vivado.
- I simulated the memory and Ethernet transmit lines on the finished layout with the driver models
  that Vivado exports for this FPGA. Every memory line passes. The Ethernet lines overshot at first,
  so I added a 49.9 Ω resistor to each of the six lines.
- The thinnest margin is the Ethernet timing. The slowest case leaves 46 ps of setup time and 26 ps
  of hold time, before the skew between the FPGA's outputs is taken off.

The release files are in [`release/RevA`](release/RevA/README.md). Its README lists what still has to
be checked before an order.

![Ethernet transmit lines without and with the 49.9 Ω resistors, simulated](docs/figures/ethernet_simulation.webp)

## Where things are

| Path | What |
|---|---|
| `Artix7_DAQ.PrjPcb` with the `.SchDoc`, `.PcbDoc` and library files | The Altium project |
| [`docs/Artix7_DAQ_Architecture.md`](docs/Artix7_DAQ_Architecture.md) | The architecture, the main parts and the pin and bank plan |
| [`docs/design_log.md`](docs/design_log.md) | Every decision with its reason and the datasheet section behind it |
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

Some scripts read `docs/ref/xc7a35tftg256pkg.txt`. That is AMD's own package file, so it is not in
this repository. It can be downloaded from
[AMD](https://www.xilinx.com/content/dam/xilinx/support/packagefiles/a7packages/xc7a35tftg256pkg.txt).
The datasheets named in the documents and Murata's simulation models are not included either.

The scripts exchange files with Altium through a fixed working folder, `C:\Users\Public\altium_mcp\artix7`.
