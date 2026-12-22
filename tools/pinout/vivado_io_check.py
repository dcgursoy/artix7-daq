"""Write a Vivado run that puts every planned FPGA pin through synthesis and placement.

The test design registers every input and drives every output, and it feeds the three clock
inputs into global buffers, so the placer applies the bank voltage, reference voltage,
differential pair and clock pin rules to docs/pinout/artix7_daq_io.xdc.
Run:  python tools/pinout/vivado_io_check.py <out dir> [swap]
      then in that directory:  vivado -mode batch -source run.tcl
"swap" writes a control case that trades RGMII_RXC with a pin that is not clock capable,
which the placer must refuse.
ssn.rpt is Vivado's noise report, the margin of each output when all switch together.
"""
import sys
from pathlib import Path

from make_xdc import ROOT, rows

XDC = ROOT / "docs/pinout/artix7_daq_io.xdc"
CLOCKS = {"RGMII_RXC": "clk_rx", "ADC_CLKOUT_P": "clk_adc", "SYSCLK_P": "clk"}
KIND = {"input": "input", "output": "output", "bidirectional": "inout"}

ports, body, inputs, drive = [], [], {"clk": [], "clk_adc": []}, 0
for r in rows:
    n, std = r["net"], r["iostandard"]
    ports.append(f"{KIND[r['direction']]} {n}")
    pair = "LVDS" in std or "DIFF" in std
    if pair and n.endswith("_N"):
        continue
    m = n[:-2] + "_N"
    if r["direction"] == "input":
        wire = n
        if pair:
            wire = "w_" + n
            body.append(f'wire {wire}; IBUFDS #(.IOSTANDARD("{std}")) i_{n}(.I({n}), .IB({m}), .O({wire}));')
        if n in CLOCKS:
            body.append(f"BUFG g_{n}(.I({wire}), .O({CLOCKS[n]}));")
        else:
            inputs["clk_adc" if "LVDS" in std else "clk"].append(wire)
    elif r["direction"] == "output":
        body.append(f"OBUFDS i_{n}(.I(sr[{drive}]), .O({n}), .OB({m}));" if pair else f"assign {n} = sr[{drive}];")
        drive += 1
    else:
        if pair:
            body.append(f"wire w_{n}; IOBUFDS i_{n}(.I(sr[{drive}]), .T(sr[{drive + 1}]), .O(w_{n}), .IO({n}), .IOB({m}));")
        else:
            body.append(f"assign {n} = sr[{drive + 1}] ? sr[{drive}] : 1'bz;")
        inputs["clk"].append("w_" + n if pair else n)
        drive += 2

nl = "\n"
verilog = f"module iotest(\n  {(',' + nl + '  ').join(ports)});\nwire clk, clk_rx, clk_adc;\n{nl.join(body)}\n"
for clk, sig in inputs.items():
    verilog += f"reg [{len(sig) - 1}:0] c_{clk}; always @(posedge {clk}) c_{clk} <= {{{', '.join(sig)}}};\n"
verilog += f"""reg rx; always @(posedge clk_rx) rx <= ~rx ^ (^c_clk);
reg [{drive - 1}:0] sr; always @(posedge clk) sr <= {{sr[{drive - 2}:0], ^c_clk ^ ^c_clk_adc ^ rx}};
endmodule
"""

xdc = XDC.read_text()
if "swap" in sys.argv[2:]:
    good = next(r["ball"] for r in rows if r["net"] == "RGMII_RXC")
    other = next(r["ball"] for r in rows if r["bank"] == "14" and r["direction"] == "input" and "CC" not in r["package_pin_name"])
    a, b = f"PACKAGE_PIN {good} ", f"PACKAGE_PIN {other} "
    xdc = xdc.replace(a, "PACKAGE_PIN @ ").replace(b, a).replace("PACKAGE_PIN @ ", b)

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
(out / "iotest.v").write_text(verilog)
(out / "pins.xdc").write_text(xdc)
(out / "run.tcl").write_text("""set_param general.maxThreads 2
read_verilog iotest.v
read_xdc pins.xdc
synth_design -top iotest -part xc7a35tftg256-1 -directive RuntimeOptimized
foreach {n p} {SYSCLK_P 10.0 ADC_CLKOUT_P 8.0 RGMII_RXC 8.0} { create_clock -name $n -period $p [get_ports $n] }
puts "PORTS [llength [get_ports]] FIXED [llength [get_ports -filter {PACKAGE_PIN != {}}]] VREF15 [get_property INTERNAL_VREF [get_iobanks 15]]"
opt_design -directive RuntimeOptimized
set ok [expr {![catch {place_design -directive Quick}]}]
report_drc -file drc.rpt
report_io -file io.rpt
report_ssn -file ssn.rpt
puts "RESULT [expr {$ok ? {PLACED} : {PLACEFAIL}}]"
exit
""")
print(f"{len(ports)} ports -> {out}")
