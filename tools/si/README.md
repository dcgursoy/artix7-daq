# Signal simulation

These scripts simulate the DDR3L lines and the Ethernet transmit lines on the traces of the finished board.

| File | Purpose |
|---|---|
| `ibis_export.tcl` | Vivado writes the driver models of the exact part into `board.ibs` |
| `ibis.py` | Reads that file and turns a model into a driver |
| `line_sim.py` | Simulates lossless lines, resistors, capacitors and one nonlinear driver |
| `test_si.py` | Checks the simulator against cases with known answers |
| `run_si.py` | Checks voltage, eye and edges for write, read, address and transmit lines |
| `tx_timing.py` | Works out setup and hold at the PHY for any driver and series resistor |

## How to run them

1. Run `vivado -mode batch -source ibis_export.tcl` in `C:/Users/Public/altium_mcp/artix7`.
2. Paste `tools/pcb/checks/dump_board.pas` into Altium's script runner. It writes `board.psv` into the same folder.
3. Run `uv run --no-project --with numpy --with scipy --with shapely python tools/si/test_si.py C:/Users/Public/altium_mcp/artix7/board.ibs`.
4. Run `run_si.py` the same way with `write`, `read`, `address` or `tx`.
5. Run `tx_timing.py`. Without arguments it checks the fitted parts. `tx_timing.py F_12:0 F_16:43` compares 12 mA without a resistor and 16 mA with 43 ohm.

## What the results leave out

- The lines have no loss, so the ringing is a little worse than on the real board.
- There is no crosstalk between lines and no noise on the supplies.
- A web search on December 22, 2026 found no public IBIS model for the memory or the PHY. The memory uses the limits and resistances of the Micron data sheet, and the PHY input is a plain capacitor of 3 to 8 pF without its protection diodes.
- The values of the via barrel, the memory package and the PHY input are my own. They are marked OWN in `run_si.py`.
- The Ethernet receive lines are not simulated, because there is no model of the PHY outputs.
