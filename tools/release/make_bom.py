"""Parts list and placement file for assembly at JLCPCB.

  python tools/release/make_bom.py

Reads  tools/release/parts.psv     every part of the schematic (tools/release/dump_parts.pas)
       the pick and place file     position, side and rotation from Artix7_DAQ_Assembly.OutJob
       docs/parts.csv, docs/sheet_specs/passives.csv   stock, library type and the date of the check
       board.psv                   the board dump, to check the placement file against the board
Writes Outputs/Assembly/Artix7_DAQ_RevA_BOM_JLCPCB.csv   fitted parts in the columns JLCPCB reads
       Outputs/Assembly/Artix7_DAQ_RevA_CPL_JLCPCB.csv   the same parts with their places
       Outputs/Assembly/Artix7_DAQ_RevA_BOM_full.csv     all parts, also those that are not fitted
Exit code 1 when the schematic, the placement file and the board do not agree."""
import collections, csv, re, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ASM = ROOT / "Project Outputs for Artix7_DAQ" / "Outputs" / "Assembly"
WORK = Path(r"C:\Users\Public\altium_mcp\artix7")
NAME = "Artix7_DAQ_RevA"
HAND = {"J202", "J301", "J701", "J501", "J502"}      # through hole and board edge parts
NOTES = {"C523793": "Leave D101 empty if it is still out of stock (sheet 01, note 3)",
         "C2670792": "Order early. The ADS4225IRGCT C2862966 has the same pins and 12 bits"}


def key(d):
    return re.match(r"[A-Z]+", d)[0], int(re.search(r"\d+", d)[0])


def main():
    new = WORK / "parts.psv"
    if new.exists():
        shutil.copyfile(new, ROOT / "tools" / "release" / "parts.psv")
    parts = {r["designator"]: r for r in csv.DictReader(open(ROOT / "tools" / "release" / "parts.psv", encoding="utf-8"), delimiter="|")}
    place = {}
    for r in csv.reader(open(ASM / "Pick Place for Artix7_DAQ.csv", encoding="latin-1", newline="")):
        if len(r) == 8 and r[4] != "Designator":
            place[r[4]] = dict(x=float(r[0]), y=float(r[1]), fp=r[5], top=r[6] == "TopLayer", rot=float(r[7]))
    board, pads = {}, collections.defaultdict(list)
    for l in open(WORK / "board.psv", encoding="utf-8"):
        f = l.rstrip("\n").split("|")
        if f[0] == "comp":
            board[f[3]] = dict(x=float(f[5]), y=float(f[6]), fp=f[4], top=f[1] == "L1", rot=float(f[11]))
        elif f[0] == "pad" and f[3]:
            pads[f[3]].append((float(f[5]), float(f[6])))
    stock = {}
    for t in ("docs/parts.csv", "docs/sheet_specs/passives.csv"):
        for r in csv.DictReader(open(ROOT / t, encoding="utf-8")):
            stock.setdefault(r["lcsc"], r)

    bad = []
    for a, b, text in ((parts, place, "in the schematic, not in the placement file"), (place, parts, "in the placement file, not in the schematic"), (board, place, "on the board, not in the placement file")):
        bad += [f"{d} {text}" for d in a if d not in b]
    for d in sorted(set(parts) & set(place) & set(board), key=key):
        p, b = place[d], board[d]
        if p["top"] != b["top"] or abs((p["rot"] - b["rot"] + 180) % 360 - 180) > 0.01 or not p["fp"] == b["fp"] == parts[d]["footprint"]:
            bad.append(f"{d} side, rotation or footprint differs")
        xs, ys = zip(*pads[d])
        if not (min(xs) - 0.01 <= p["x"] <= max(xs) + 0.01 and min(ys) - 0.01 <= p["y"] <= max(ys) + 0.01):
            bad.append(f"{d} centre {p['x']},{p['y']} is outside its pads")

    rows = collections.OrderedDict()
    for d in sorted(parts, key=key):
        p = parts[d]
        state = "pad only" if p["footprint"].startswith("TP_SMD") else "not fitted" if p["value"] == "DNP" else "fitted"
        if state == "fitted" and not (p["lcsc"] and p["mpn"] and p["lcsc"] in stock):
            bad.append(f"{d} has no part number or no sourcing row")
        rows.setdefault((p["lcsc"] or p["footprint"], p["footprint"], state, "" if state == "not fitted" else p["value"]), []).append(d)

    ASM.mkdir(parents=True, exist_ok=True)
    out = lambda n: open(ASM / f"{NAME}_{n}.csv", "w", newline="", encoding="utf-8")
    fitted = []
    with out("BOM_full") as f, out("BOM_JLCPCB") as g:
        full, jl = csv.writer(f), csv.writer(g)
        full.writerow(["Line", "Quantity", "Designators", "Value", "Manufacturer", "Part number", "LCSC", "Footprint", "Status", "JLCPCB library", "LCSC stock", "Stock checked", "Note"])
        jl.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "Manufacturer", "MPN", "Quantity"])
        for n, ((lcsc, fp, state, value), ds) in enumerate(rows.items(), 1):
            p = parts[ds[0]]
            s = stock.get(p["lcsc"], {})
            full.writerow([n, len(ds), " ".join(ds), value, p["manufacturer"], p["mpn"], p["lcsc"], fp, state, s.get("jlc_library_type", ""), s.get("stock", ""),
                           s.get("stock_checked", ""), NOTES.get(p["lcsc"], "") + ("Through hole or board edge" if set(ds) & HAND else "")])
            if state == "fitted":
                fitted += ds
                jl.writerow([value, ",".join(ds), fp, p["lcsc"], p["manufacturer"], p["mpn"], len(ds)])
    with out("CPL_JLCPCB") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for d in sorted(fitted, key=key):
            p = place[d]
            w.writerow([d, f"{p['x']:.4f}mm", f"{p['y']:.4f}mm", "Top" if p["top"] else "Bottom", f"{p['rot']:g}"])

    n = collections.Counter(s for (_, _, s, _), ds in rows.items() for _ in ds)
    types = collections.Counter(stock[l]["jlc_library_type"] or "not stated" for l in {parts[d]["lcsc"] for d in fitted})
    low = sorted({(stock[parts[d]["lcsc"]]["stock"], parts[d]["mpn"], sum(parts[e]["lcsc"] == parts[d]["lcsc"] for e in fitted)) for d in fitted
                  if int(stock[parts[d]["lcsc"]]["stock"]) < 20 * sum(parts[e]["lcsc"] == parts[d]["lcsc"] for e in fitted)})
    print(f"{len(parts)} parts. {n['fitted']} fitted, {sum(not place[d]['top'] for d in fitted)} of them on the bottom. {n['not fitted']} not fitted, {n['pad only']} test pads")
    print(f"{sum(k[2] == 'fitted' for k in rows)} lines, {sum(types.values())} part numbers {dict(types)}")
    print("low stock", low)
    for b in bad:
        print("  FAIL ", b)
    print("PASS" if not bad else f"FAIL {len(bad)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
