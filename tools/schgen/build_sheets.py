"""Generate edit_schematic operations, a netlist and a BOM for each sheet.

Run from tools/schgen:  python build_sheets.py <out_dir> [sheet modules...]
Writes <out_dir>/<sheet>.ops.json and prints a per-net summary so the netlist
can be reviewed before anything is drawn.
"""

import csv
import importlib
import json
import sys
from pathlib import Path

from core import check_wiring
from interface import SHEETS
from sourcing import enrich

LIBRARY = r"C:\Users\Public\Documents\Altium\Artix7_DAQ\Artix7_DAQ.SchLib"
ALL = [m for m, _, _ in SHEETS] + ["sheet_00_top"]


def uncovered(sheet):
    """Pins of each placed part that the sheet neither connects nor marks no-connect."""
    out = []
    for pt in sheet.parts:
        done = set()
        for key in pt.nets:
            done |= {id(p) for p, *_ in pt.pin_ends(key)}
        pins = [p for p in pt.sym.pins if pt.sym.part_count == 1 or p.part == pt.part]
        out += [f"{pt.ref}.{p.number} {p.name}" for p in pins if id(p) not in done]
    return out


def bbox(pt):
    """Sheet-coordinate box of a placed part: its body rectangle(s) and pin ends."""
    from core import rotate
    pts = []
    pins = [p for p in pt.sym.pins if pt.sym.part_count == 1 or p.part == pt.part]
    for p in pins:
        pts += [(p.body_x, p.body_y), p.end]
    for g in pt.sym.graphics:
        f = g.split("|")
        if f[0] == "rectangle" and (pt.sym.part_count == 1 or f[1] == str(pt.part)):
            x1, y1, x2, y2 = map(int, f[-4:])
            pts += [(x1, y1), (x2, y2)]
    pts = [rotate(x, y, pt.rot) for x, y in pts]
    xs = [pt.x + x for x, _ in pts]
    ys = [pt.y + y for _, y in pts]
    return min(xs), min(ys), max(xs), max(ys)


def overlaps(sheet, gap=0):
    """Pairs of parts whose boxes (grown by gap) overlap: symbols drawn over each other."""
    boxes = [(pt.ref + ("" if pt.part == 1 else f"/{pt.part}"), bbox(pt)) for pt in sheet.parts]
    out = []
    for i, (a, A) in enumerate(boxes):
        for b, B in boxes[i + 1:]:
            if A[0] - gap < B[2] and B[0] - gap < A[2] and A[1] - gap < B[3] and B[1] - gap < A[3]:
                out.append(f"{a}x{b}")
    return out


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    mods = sys.argv[2:] or ALL
    bom_rows = []
    for name in mods:
        try:
            mod = importlib.import_module(name)
        except ModuleNotFoundError:
            print(f"skip {name} (not written yet)")
            continue
        sheet = mod.build()
        nosource = enrich(sheet)
        ops = sheet.ops(LIBRARY)
        (out / f"{name}.ops.json").write_text(json.dumps(ops, separators=(",", ":")), encoding="utf-8")
        nets = sheet.nets()
        (out / f"{name}.nets.json").write_text(json.dumps(nets, indent=1), encoding="utf-8")
        refs = [p.ref for p in sheet.parts]
        # the parts of one multi-part symbol (U301) share a designator but not a part number
        keys = [(p.ref, p.part if p.sym.part_count > 1 else 1) for p in sheet.parts]
        dup = {k[0] for k in keys if keys.count(k) > 1}
        single = sorted(n for n, pins in nets.items()
                        if len(pins) == 1 and n not in sheet.power_nets and n not in sheet.port_nets)
        miss = uncovered(sheet)
        probs = check_wiring(sheet, LIBRARY)
        over = overlaps(sheet)
        print(f"{name}: {len(sheet.parts)} parts, {len(ops)} ops, {len(nets)} nets"
              + (f", DUPLICATE refs {sorted(dup)}" if dup else "")
              + (f", single-pin local nets {single}" if single else "")
              + (f", UNCOVERED pins {miss}" if miss else "")
              + (f", WIRING {probs}" if probs else "")
              + (f", OVERLAPS {over}" if over else "")
              + (f", NO SOURCE {nosource}" if nosource else ""))
        for p in sheet.parts:
            bom_rows.append([name, p.ref, p.value, p.params.get("Manufacturer", ""),
                             p.params.get("Manufacturer Part Number", ""), p.params.get("Description", "")])
    with open(out / "bom_draft.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["sheet", "ref", "value", "manufacturer", "mpn", "description"])
        w.writerows(bom_rows)


if __name__ == "__main__":
    main()
