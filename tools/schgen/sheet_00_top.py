"""Top sheet: one sheet symbol per child sheet, entries from interface.PORTS.

The FPGA_Banks symbol stands in the middle. Its entries sit at the same height as the
matching entries of its neighbours, so each signal is one straight labelled wire. The
few signals that do not touch the FPGA (USB pair, PG_1V35, ADC_CLK pair) join by net
labels. Supply rails are global power ports, not entries.
"""

from core import Sheet
from interface import PORTS, SHEETS, TOP_FILE

PATH = rf"C:\Users\Public\Documents\Altium\Artix7_DAQ\{TOP_FILE}"
FILES = {mod: (name, file) for mod, name, file in SHEETS}
FPGA = "sheet_03_fpga"
XL, WL = 1200, 2600     # left column symbols
XF, WF = 7000, 3000     # FPGA symbol
XR, WR = 13000, 2600    # right column symbols
TOP = 10300

# module: (column, top y); entries that face the FPGA come first, the others after a gap
COLUMN = {
    "sheet_05_adc": ("L", TOP), "sheet_06_clocking": ("L", 5900),
    "sheet_02_config": ("L", 4800), "sheet_01_power": ("L", 3200),
    "sheet_04_ddr3l": ("R", TOP), "sheet_07_ethernet": ("R", 4500),
}

PORTS_TOP, IO = [], {}


def symbol(s, name, file, x, y, w, h, entries):
    s.extra_ops.append({"op": "sheet_symbol", "name": name, "file": file, "x": x, "y": y, "w": w, "h": h})
    for net, side, dist, io in entries:
        s.extra_ops.append({"op": "sheet_entry", "name": net, "side": side, "dist": dist, "io_type": io})


def wire(s, x1, x2, y, net):
    s.extra_ops.append({"op": "add_wire", "points": [[x1, y], [x2, y]]})
    s.extra_ops.append({"op": "add_net_label", "x": min(x1, x2) + 200, "y": y, "text": net,
                        "orientation": 0, "justification": 0})


def build():
    s = Sheet(PATH, {})
    fpga = PORTS[FPGA]
    fentries, bottom = [], TOP
    for mod, (col, y) in COLUMN.items():
        name, file = FILES[mod]
        nets = PORTS[mod]
        facing = [n for n in nets if n in fpga]
        other = [n for n in nets if n not in fpga]
        rows = [(n, i + 1) for i, n in enumerate(facing)]
        rows += [(n, len(facing) + (2 if facing else 1) + i) for i, n in enumerate(other)]
        h = (max(r for _, r in rows) + 1) * 100
        side = 1 if col == "L" else 0          # child entries face the middle
        x, w = (XL, WL) if col == "L" else (XR, WR)
        symbol(s, name, file, x, y, w, h, [(n, side, r * 100, nets[n]) for n, r in rows])
        for n, r in rows:
            ey = y - r * 100
            if n in fpga:
                fentries.append((n, 0 if col == "L" else 1, TOP - ey, fpga[n]))
                wire(s, XL + WL, XF, ey, n) if col == "L" else wire(s, XF + WF, XR, ey, n)
                bottom = min(bottom, ey)
            else:  # stub and label joining the same name on another symbol
                ex = XL + WL if col == "L" else XR
                tx = ex + 900 if col == "L" else ex - 900
                s.extra_ops.append({"op": "add_wire", "points": [[ex, ey], [tx, ey]]})
                s.extra_ops.append({"op": "add_net_label", "x": tx, "y": ey, "text": n, "orientation": 0,
                                    "justification": 2 if col == "L" else 0})
    name, file = FILES[FPGA]
    symbol(s, name, file, XF, TOP, WF, TOP - bottom + 100, sorted(fentries, key=lambda e: (e[1], e[2])))
    missing = set(fpga) - {e[0] for e in fentries}
    if missing:
        raise SystemExit(f"FPGA ports without a partner: {sorted(missing)}")
    notes = [
        "ARTIX-7 DAQ, REV A, TOP SHEET",
        "Two 125 MSPS 14 bit channels, XC7A35T-1FTG256C, 512 MB DDR3L capture buffer at 650 Mb/s, Gigabit Ethernet, USB C.",
        "Supply rails and GND are global power ports, not sheet entries. Signal names and directions: tools/schgen/interface.py.",
        "Decisions: docs/Artix7_DAQ_Architecture.md. Reasoning and sources: docs/design_log.md and docs/sheet_specs/.",
    ]
    for i, line in enumerate(notes):
        s.text(1200, 2000 - 250 * i, line)
    return s


PORTS_LIST = PORTS_TOP
