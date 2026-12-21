"""XC7A35T-1FTG256C pin table and multi-part symbol, built only from the AMD
package file docs/ref/xc7a35tftg256pkg.txt (Device/Package xc7a35tftg256
10/4/2013), which is the only source for FPGA pin names and
ball numbers.

Ball numbers and pin names are copied from the file unchanged. Electrical
types and the side each pin sits on are drafting choices: I/O banks put byte
groups T0 and T1 on the left and T2 and T3 on the right, VCCO pins on top.

Parts: 1 configuration (bank 0), 2 bank 14, 3 bank 15, 4 bank 34,
5 bank 35, 6 core supplies (VCCINT, VCCBRAM, VCCAUX), 7 ground.

Run from the project folder:
    python -I tools/schgen/symbols_fpga.py
writes docs/part_verification/phase3/XC7A35T_FTG256_pins.csv and prints a summary.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

from core import GRID, Pin, Symbol
from layout import box

ROOT = Path(__file__).resolve().parents[2]
PKG = ROOT / "docs" / "ref" / "xc7a35tftg256pkg.txt"
CSV_OUT = ROOT / "docs" / "part_verification" / "phase3" / "XC7A35T_FTG256_pins.csv"
SOURCE = "AMD package file xc7a35tftg256pkg.txt (Device/Package xc7a35tftg256 10/4/2013 09:35:44)"

# Configuration and analog pins of bank 0: electrical type (drafting choice)
CONFIG_TYPE = {
    "CCLK_0": "IO", "CFGBVS_0": "Input", "DONE_0": "IO", "INIT_B_0": "IO",
    "M0_0": "Input", "M1_0": "Input", "M2_0": "Input", "PROGRAM_B_0": "Input",
    "TCK_0": "Input", "TDI_0": "Input", "TMS_0": "Input", "TDO_0": "Output",
    "DXP_0": "Passive", "DXN_0": "Passive", "VP_0": "Input", "VN_0": "Input",
    "VREFP_0": "Passive", "VREFN_0": "Passive",
    "VCCADC_0": "Power", "GNDADC_0": "Power", "VCCBATT_0": "Power", "VCCO_0": "Power",
}
TYPE_WORD = {"IO": "bidirectional", "Input": "input", "Output": "output",
             "Passive": "passive", "Power": "power"}


def read_package():
    rows = []
    for line in PKG.read_text(encoding="utf-8").splitlines():
        f = line.split()
        if len(f) >= 8 and re.fullmatch(r"[A-Z][0-9]{1,2}", f[0]):
            rows.append({"pin": f[0], "name": f[1], "byte_group": f[2], "bank": f[3],
                         "io_type": f[6]})
    if len(rows) != 256:
        raise SystemExit(f"expected 256 balls, read {len(rows)}")
    return rows


def etype(r):
    n = r["name"]
    if n.startswith("IO_"):
        return "IO"
    if r["bank"] == "0":
        return CONFIG_TYPE[n]
    return "Power"   # VCCO_x, VCCINT, VCCAUX, VCCBRAM, GND


def io_key(name):
    """Sort key for bank I/O: byte group, pair number, P before N."""
    m = re.match(r"IO_L(\d+)([PN])_T(\d)", name)
    if m:
        return (int(m.group(3)), int(m.group(1)), m.group(2) == "N")
    m = re.match(r"IO_(\d+)_", name)
    return (-1 if int(m.group(1)) == 0 else 9, int(m.group(1)), False)


def part_pins(part, left, right, top=(), width=0):
    return box(left, right, top, (), part=part, min_width=width)


def with_gaps(items, key):
    """Insert a gap between groups that differ in key."""
    out, last = [], object()
    for it in items:
        k = key(it)
        if out and k != last:
            out.append(None)
        out.append(it)
        last = k
    return out


def build():
    rows = read_package()
    pins, graphics = [], []
    t = lambda r: (r["pin"], r["name"], etype(r))

    # Part 1: configuration and analog pins of bank 0
    cfg = [r for r in rows if r["bank"] == "0"]
    left_names = ["PROGRAM_B_0", "INIT_B_0", "DONE_0", "CCLK_0", None, "M0_0", "M1_0", "M2_0",
                  None, "CFGBVS_0", "VCCBATT_0"]
    right_names = ["TCK_0", "TMS_0", "TDI_0", "TDO_0", None, "VP_0", "VN_0", "VREFP_0", "VREFN_0",
                   None, "DXP_0", "DXN_0", None, "VCCADC_0", "GNDADC_0"]
    by_name = {r["name"]: r for r in cfg}
    left = [t(by_name[n]) if n else None for n in left_names]
    right = [t(by_name[n]) if n else None for n in right_names]
    top = [t(by_name["VCCO_0"])]
    used = {n for n in left_names + right_names if n} | {"VCCO_0"}
    missing = set(by_name) - used
    if missing:
        raise SystemExit(f"bank 0 pins not placed: {missing}")
    p, g = part_pins(1, left, right, top)
    pins += p
    graphics += g

    # Parts 2 to 5: I/O banks with their VCCO pins on top
    for part, bank in ((2, "14"), (3, "15"), (4, "34"), (5, "35")):
        io = sorted((r for r in rows if r["bank"] == bank and r["name"].startswith("IO_")),
                    key=lambda r: io_key(r["name"]))
        vcco = sorted((r for r in rows if r["bank"] == bank and r["name"].startswith("VCCO")),
                      key=lambda r: r["pin"])
        groups = [io_key(r["name"])[0] for r in io]
        left_rows = [r for r, gk in zip(io, groups) if gk in (-1, 0, 1)]
        right_rows = [r for r, gk in zip(io, groups) if gk not in (-1, 0, 1)]
        if bank == "34":   # only byte groups 0 and 1 are bonded out: split by count
            half = (len(io) + 1) // 2
            left_rows, right_rows = io[:half], io[half:]
        left = [t(r) if r else None for r in with_gaps(left_rows, lambda r: io_key(r["name"])[0])]
        right = [t(r) if r else None for r in with_gaps(right_rows, lambda r: io_key(r["name"])[0])]
        p, g = part_pins(part, left, right, [t(r) for r in vcco])
        pins += p
        graphics += g

    # Part 6: core supplies
    def named(prefix):
        return sorted((r for r in rows if r["name"] == prefix), key=lambda r: r["pin"])
    left = [t(r) for r in named("VCCINT")] + [None] + [t(r) for r in named("VCCBRAM")]
    right = [t(r) for r in named("VCCAUX")]
    p, g = part_pins(6, left, right)
    pins += p
    graphics += g

    # Part 7: ground
    gnd = [t(r) for r in named("GND")]
    half = (len(gnd) + 1) // 2
    p, g = part_pins(7, gnd[:half], gnd[half:])
    pins += p
    graphics += g

    placed = sorted(p.number for p in pins)
    if placed != sorted(r["pin"] for r in rows) or len(set(placed)) != 256:
        raise SystemExit("symbol does not place every ball exactly once")
    sym = Symbol("XC7A35T_FTG256",
                 "AMD Artix-7 XC7A35T FTG256 FPGA, 7 parts: config, banks 14, 15, 34, 35, supplies, ground",
                 "U?", pins, graphics, part_count=7)
    return rows, sym


def write_csv(rows):
    CSV_OUT.parent.mkdir(parents=True, exist_ok=True)
    with CSV_OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["pin", "name", "type", "active_low", "strap", "description", "source"])
        for r in sorted(rows, key=lambda r: (r["pin"][0], int(r["pin"][1:]))):
            n = r["name"]
            low = "yes" if n in ("PROGRAM_B_0", "INIT_B_0") else "-"
            desc = (f"bank {r['bank']}, byte group {r['byte_group']}, I/O type {r['io_type']}; "
                    "electrical type is a drafting choice")
            w.writerow([r["pin"], n, TYPE_WORD[etype(r)], low, "-", desc, SOURCE])


if __name__ == "__main__":
    rows, sym = build()
    write_csv(rows)
    per_part = {}
    for p in sym.pins:
        per_part[p.part] = per_part.get(p.part, 0) + 1
    print(f"{len(rows)} balls -> {CSV_OUT.name}; symbol pins per part {dict(sorted(per_part.items()))}")
