"""Footprint and sourcing for every placed part.

footprint(part): the library footprint, from docs/part_verification/phase3/library_map.csv
for parts with one footprint, by body size for generic R and C, by part number for L and FB.
enrich(sheet): adds the Footprint to every part and, for generic resistors and capacitors,
the Manufacturer, Manufacturer Part Number and LCSC number from docs/sheet_specs/passives.csv.
A passive is matched on value, size and tolerance; a capacitor also needs the dielectric and
at least the voltage its Description asks for. Returns the parts it could not match.
"""

import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PHASE3 = ROOT / "docs" / "part_verification" / "phase3"
PASSIVES = ROOT / "docs" / "sheet_specs" / "passives.csv"
SIZE = re.compile(r"\b(0402|0603|0805|1206|1210)\b")
MULT = {"p": 1e-12, "n": 1e-9, "u": 1e-6, "m": 1e-3, "": 1.0, "k": 1e3, "M": 1e6}

BY_MPN = {"XGL4030-222MEC": "COILCRAFT_XGL4030_SMD4040", "LQW18ANR10J00D": "MURATA_LQW18A_0603",
          "BLM18PG121SN1D": "FB0603_BLM18", "GZ1608D601TF": "SUNLORD_GZ1608_0603"}
BY_SYMBOL = {"LED": "LED0603_WE", "TP": "TP_SMD_1R0", "BAV99_SOT23": "NEXPERIA_SOT23",
             "B5819W_SOD123": "JSCJ_SOD123"}


def _library_map():
    out = {}
    for r in csv.DictReader(open(PHASE3 / "library_map.csv", encoding="utf-8")):
        if r["refs"].startswith("none"):
            continue
        for sym in re.findall(r"[A-Z0-9][\w-]+", re.sub(r"\(.*?\)", "", r["symbol"])):
            out.setdefault(sym, set()).add(r["footprint"])
    return {k: next(iter(v)) for k, v in out.items() if len(v) == 1}


LIBRARY_MAP = _library_map()


def value(text, unit):
    """'4.7k', '100nF', '49.9R', '0.56R', '1 kohm', '0 ohm (jumper)' -> number in ohm or farad."""
    t = text.replace("ohm", "").replace("(jumper)", "").replace("F", "").replace("Ω", "").replace("R", "").strip()
    m = re.fullmatch(r"([\d.]+)\s*([pnumkM]?)", t)
    if not m:
        raise ValueError(f"cannot read {unit} value {text!r}")
    return float(m.group(1)) * MULT[m.group(2)]


def _catalog():
    rows = []
    for r in csv.DictReader(open(PASSIVES, encoding="utf-8")):
        r["num"] = value(r["value"], r["kind"])
        r["volts"] = float(re.match(r"[\d.]+", r["voltage"]).group(0)) if r["voltage"] else 0.0
        r["pct"] = float(re.match(r"[\d.]+", r["tolerance"]).group(0)) if r["tolerance"] else 99.0
        rows.append(r)
    return rows


CATALOG = _catalog()


def footprint(pt):
    name = pt.sym.name
    if name in ("RES", "CAP"):
        m = SIZE.search(pt.params.get("Description", ""))
        return (("R" if name == "RES" else "C") + m.group(1)) if m else None
    if name in ("IND", "FB"):
        return BY_MPN.get(pt.params.get("Manufacturer Part Number", ""))
    return BY_SYMBOL.get(name) or LIBRARY_MAP.get(name)


def find_passive(pt):
    desc = pt.params.get("Description", "")
    size = SIZE.search(desc)
    words = desc.replace(",", " ").split()
    if len(words) < 2 or not size:
        return None
    kind = "resistor" if pt.sym.name == "RES" else "capacitor"
    num = value(words[1], kind)
    tol = re.search(r"([\d.]+)\s*%", desc)
    volts = re.search(r"\b([\d.]+)\s*V\b", desc)
    diel = re.search(r"\b(C0G|NP0|X7R|X5R|X7S|X6S)\b", desc)
    best = []
    for r in CATALOG:
        if r["kind"] != kind or r["package"] != size.group(1) or abs(r["num"] - num) > 1e-6 * max(num, 1e-15):
            continue
        if kind == "resistor" and tol and r["pct"] > float(tol.group(1)) + 1e-9:
            continue
        if kind == "capacitor":
            if volts and r["volts"] < float(volts.group(1)) - 1e-9:
                continue
            want = diel.group(1).replace("NP0", "C0G") if diel else None
            have = r["dielectric_or_power"].split()[0].rstrip(";")
            if want == "C0G" and have != "C0G":
                continue
            if want in ("X7R", "X5R") and have not in ("C0G", "X7R", "X5R", "X7S", "X6S"):
                continue
            if want == "X7R" and have == "X5R":
                continue
        best.append(r)
    # among equal library types take the tolerance asked for, not a tighter and dearer part
    want_pct = float(tol.group(1)) if kind == "resistor" and tol else 0.0
    best.sort(key=lambda r: ({"Basic": 0, "Preferred": 1}.get(r["jlc_library_type"], 2), abs(r["pct"] - want_pct)))
    return best[0] if best else None


def enrich(sheet):
    missing = []
    for pt in sheet.parts:
        fp = footprint(pt)
        if fp:
            pt.params["Footprint"] = fp
        else:
            missing.append(f"{pt.ref} footprint ({pt.sym.name})")
        if pt.sym.name in ("RES", "CAP") and "Manufacturer Part Number" not in pt.params:
            r = find_passive(pt)
            if r:
                pt.params.update({"Manufacturer": r["manufacturer"], "Manufacturer Part Number": r["mpn"],
                                  "LCSC": r["lcsc"]})
            else:
                missing.append(f"{pt.ref} {pt.params.get('Description', '')[:45]}")
    return missing
