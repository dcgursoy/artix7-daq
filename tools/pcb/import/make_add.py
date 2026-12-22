"""Finds what the schematic has and the board has not, for add_parts.pas. For a few parts added after the import, as R723 to R728 were.

    python tools/pcb/import/make_add.py     after dump_source.pas (schematic) and dump_board.pas (board)

Writes add_comps.txt (the format of imp_comps.txt, places from docs/layout/floorplan_placed.csv), add_nets.txt and add_pins.txt
(ref|pin|net for every pad whose net differs) in ...\\artix7\\eco. Stops when the board has parts or nets the schematic has not,
because taking things away is not its job."""
import csv
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
WORK = Path(r"C:\Users\Public\altium_mcp\artix7")
E = WORK / "eco"


def main():
    comps = [l.split("|") for l in (E / "src_comps.txt").read_text(encoding="utf-8", errors="replace").splitlines() if l]
    want = {tuple(t[:2]): t[2] for t in (l.split("|") for l in (E / "src_pins.txt").read_text(encoding="utf-8", errors="replace").splitlines() if l)}
    ends = Counter(want.values())
    want = {k: n for k, n in want.items() if not (n.startswith("Net") and ends[n] == 1)}      # Altium gives a pin alone on an unnamed net no net
    board = [l.split("|") for l in (WORK / "board.psv").read_text(encoding="utf-8", errors="replace").splitlines()]
    have = {r[3] for r in board if r[0] == "comp"}
    nets = {r[2] for r in board if r[0] == "net"}
    pads = {(r[3], r[4]): r[2] for r in board if r[0] == "pad" and r[3]}
    gone = sorted(have - {c[0] for c in comps})
    assert not gone, f"on the board only: {gone}"
    place = {r["ref"]: r for r in csv.DictReader(l for l in open(ROOT / "docs/layout/floorplan_placed.csv", encoding="utf-8-sig") if not l.startswith("#"))}
    new, rows = [c for c in comps if c[0] not in have], []
    for ref, uid, foot, val, lib, sheet, desc, *_ in new:
        p = place[ref]
        assert p["side"] == "top", "bottom parts have to be flipped afterwards"
        rows.append("|".join([ref, uid, foot, val, p["x_mm"], p["y_mm"], p["rotation_deg"], "top", "Artix7_DAQ\\" + Path(sheet).stem.split("_", 1)[1], lib, desc]))
    pins = [f"{r}|{p}|{n}" for (r, p), n in want.items() if n and pads.get((r, p)) != n]
    fresh = sorted({n for n in want.values() if n} - nets)
    for name, x in (("add_comps.txt", rows), ("add_nets.txt", fresh), ("add_pins.txt", pins)):
        (E / name).write_text("\n".join(x) + "\n", encoding="utf-8")
    print(len(rows), "parts", [r.split("|")[0] for r in rows]); print(len(fresh), "nets", fresh); print(len(pins), "pads", pins)


if __name__ == "__main__":
    main()
