"""Build single-part IC symbols from the verified pin tables in
docs/part_verification/phase3/<SYMBOL>_pins.csv.

Pin numbers and names come only from the CSV (each row cites its datasheet
page). The layout given here only says which side and in what order the pins
sit, which is a drafting choice. A symbol is refused unless every CSV pin is
placed exactly once.
"""

from __future__ import annotations

import csv
from pathlib import Path

from core import Symbol
from layout import box

ROOT = Path(__file__).resolve().parents[2]
PINS = ROOT / "docs" / "part_verification" / "phase3"


def etype_of(word: str) -> str:
    w = word.lower()
    if "open" in w and ("drain" in w or "collector" in w):
        return "OpenCollector"
    if "bidir" in w or w in ("io", "i/o") or "input/output" in w or "input or output" in w:
        return "IO"
    if "power" in w or "ground" in w or "supply" in w:
        return "Power"
    if "output" in w:
        return "Output"
    if "input" in w:
        return "Input"
    return "Passive"   # passive, analog, no connect, shield, thermal pad


def read_pins(symbol_name: str) -> dict[str, tuple[str, str]]:
    path = PINS / f"{symbol_name}_pins.csv"
    with path.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    pins = {}
    for r in rows:
        num = r["pin"].strip()
        if num in pins:
            raise SystemExit(f"{path.name}: pin {num} listed twice")
        pins[num] = (r["name"].strip(), etype_of(r["type"]))
    return pins


def from_table(symbol_name, description, designator, left, right, top=(), bottom=(), width=1400,
               csv_name=None, rename=None):
    """left/right/top/bottom: lists of pin numbers (str) or None for a gap.
    rename: optional {pin: shorter display name} for names too long to draw;
    every renamed pin is listed in the symbol description's source note."""
    table = read_pins(csv_name or symbol_name)
    rename = rename or {}
    placed = [p for side in (left, right, top, bottom) for p in side if p]
    missing = set(table) - set(placed)
    extra = [p for p in placed if p not in table]
    dupes = {p for p in placed if placed.count(p) > 1}
    if missing or extra or dupes:
        raise SystemExit(f"{symbol_name}: missing {sorted(missing)} extra {extra} duplicated {sorted(dupes)}")

    def item(p):
        if p is None:
            return None
        name, et = table[p]
        return (p, rename.get(p, name), et)

    pins, graphics = box([item(p) for p in left], [item(p) for p in right],
                         [item(p) for p in top], [item(p) for p in bottom], min_width=width)
    return Symbol(symbol_name, description, designator, pins, graphics)
