"""Compares the rules, classes, pairs and rooms on the board with tools/pcb/rules.py. 0 differences when right.

    python tools/pcb/check_rules.py                 reads tools/pcb/rules/board_dump.txt, so run dump_rules.pas first
    python tools/pcb/check_rules.py --signoff       expects the board without the ADQ_Pref_ guidance rules
    uv run --with olefile tools/pcb/check_rules.py --file [board.PcbDoc]
                                                    reads the saved board instead of the dump. A second way to the same
                                                    answer that asks no script interface, for values a dump cannot read

Every rule must exist, be enabled, have its kind, both scopes, all values and its place in the priority order, and no
other ADQ_ rule may exist. Altium's default rules must hold their edited values and stay last. Classes must have
exactly their members. Pairs, and the members of classes, are judged only when the board has nets, since Altium binds
them by name at the import. Exit code 0 means no differences.
"""

import argparse
import importlib.util
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BOARD = HERE.parents[1] / "Artix7_DAQ.PcbDoc"
TOL = 2                                   # internal units of 0.0001 mil, for the 4 decimals of a saved file
FLAGS = {"layers": range(6), "polyconnect": (0, 3), "matched": (1,)}   # values that are switches or counts, compared exactly


def load(name):
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("adq_" + name, HERE / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def units(v):
    return round(v * 393700.787)          # the MM() of the sandbox


def to_units(kind, vals):
    if kind == "layers":
        return list(vals)
    if kind == "polyconnect":
        return [1, 0, 0, 0] if vals[0] == 1 else [0, units(vals[1]), units(vals[2]), vals[3]]
    if kind == "matched":
        return [units(vals[0]), vals[1]]
    return [units(v) for v in vals]


def expected(R, signoff):
    """name -> kind, scopes, values and priority"""
    out, per = {}, {}
    rules = [r for r in R.RULES if not (signoff and R.is_pref(r[0]))]
    for n, k, a, b, v, _ in rules:
        out[n] = {"kind": k, "s1": a, "s2": b or "All", "v": to_units(k, R.flat(k, v))}
        per.setdefault(k, []).append(n)
    for k, names in per.items():
        for i, n in enumerate(names):
            out[n]["prio"] = len(names) - i
    for n, k, v in R.DEFAULTS:
        out[n] = {"kind": k, "s1": None, "s2": None, "v": to_units(k, R.flat(k, v)), "prio": len(per.get(k, [])) + 1}
    for n, r in R.ROOMS.items():
        out[n] = {"kind": "room", "s1": f"InComponent('{r[0]}')", "s2": None, "v": [units(x) for x in r[1:]], "prio": None}
    return out


# ------------------------------------------------------------------------------------------------ the dump
def read_dump(path):
    rules, classes, pairs, nets = {}, {}, {}, 0
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        f = line.split("|")
        if f[0] == "B":
            nets = int(f[3])
        elif f[0] == "R":
            rules.setdefault(f[1], []).append({"kind": f[2], "prio": int(f[3]), "en": f[4] == "1", "s1": f[5], "s2": f[6],
                                               "v": [None if x == "?" else int(x) for x in f[7:]]})
        elif f[0] == "C":
            classes[(f[2], f[1])] = f[3].split()
        elif f[0] == "P":
            pairs[f[1]] = (f[2], f[3])
    return rules, classes, pairs, nets


# ------------------------------------------------------------------------------------------------ the saved file
KINDS = {"Clearance": "clearance", "Width": "width", "RoutingVias": "via", "HoleSize": "hole", "HoleToHoleClearance": "h2h",
         "SolderMaskExpansion": "mask", "PasteMaskExpansion": "paste", "MinimumSolderMaskSliver": "sliver", "SilkToSolderMaskClearance": "silkmask", "SilkToSilkClearance": "silksilk",
         "PolygonConnect": "polyconnect", "DiffPairsRouting": "diffpair", "RoutingLayers": "layers",
         "BoardOutlineClearance": "outline", "MinimumAnnularRing": "annular", "MatchedLengths": "matched",
         "Length": "length", "ComponentClearance": "component", "ConfinementConstraint": "room", "RoomDefinition": "room"}
FILE_LAYERS = ("TOPLAYER", "MIDLAYER1", "MIDLAYER2", "MIDLAYER3", "MIDLAYER4", "BOTTOMLAYER")
FILE_LAYERS_V5 = ("TOP LAYER", "MID LAYER 1", "MID LAYER 2", "MID LAYER 3", "MID LAYER 4", "BOTTOM LAYER")


def records(data, head):
    i = 0
    while i + head + 4 <= len(data):
        n = struct.unpack_from("<I", data, i + head)[0]
        text = data[i + head + 4:i + head + 4 + n].rstrip(b"\0").decode("latin1")
        i += head + 4 + n
        yield dict(p.split("=", 1) for p in text.split("|") if "=" in p)


def mil(rec, *keys):
    """The first key the record holds, in units. A layer that equals the common value is not saved for itself."""
    for k in keys:
        if k in rec:
            return round(float(rec[k].removesuffix("mil")) * 10000)
    return None


def file_values(kind, r, origin):
    if kind == "width":
        return [mil(r, f"{l}_{a}", b) for l in FILE_LAYERS
                for a, b in (("MINWIDTH", "MINLIMIT"), ("PREFWIDTH", "PREFEREDWIDTH"), ("MAXWIDTH", "MAXLIMIT"))]
    if kind == "diffpair":
        v = []
        for l in FILE_LAYERS:
            v += [mil(r, f"{l}_{a}") for a in ("MINWIDTH", "PREFWIDTH", "MAXWIDTH")]
            v += [mil(r, f"{l}_MINGAP", "MINLIMIT"), mil(r, f"{l}_PREFGAP", "MOSTFREQGAP"), mil(r, f"{l}_MAXGAP", "MAXLIMIT")]
        return v + [mil(r, "MAXUNCOUPLEDLENGTH")]
    if kind == "layers":
        return [1 if r.get(f"{l}_V5") == "TRUE" else 0 for l in FILE_LAYERS_V5]
    if kind == "polyconnect":
        if r["CONNECTSTYLE"] == "Direct":
            return [1, 0, 0, 0]
        return [0, mil(r, "RELIEFCONDUCTORWIDTH"), mil(r, "AIRGAPWIDTH"), int(r["RELIEFENTRIES"])]
    if kind == "matched":
        return [mil(r, "TOLERANCE"), 1 if r.get("CHECKNETSINDIFFPAIR") == "TRUE" else 0]
    if kind == "room":
        x = [mil(r, k) for k in r if k.startswith("VX")]     # Altium saves a room by its corners
        y = [mil(r, k) for k in r if k.startswith("VY")]
        if x and y:
            return [min(x) - origin[0], min(y) - origin[1], max(x) - origin[0], max(y) - origin[1]]
        v = [mil(r, k) for k in ("X1", "Y1", "X2", "Y2")]
        if None in v:
            return v
        return [min(v[0], v[2]) - origin[0], min(v[1], v[3]) - origin[1], max(v[0], v[2]) - origin[0], max(v[1], v[3]) - origin[1]]
    keys = {"clearance": ("GAP",), "h2h": ("GAP",), "outline": ("GENERICCLEARANCE",), "mask": ("EXPANSION",), "paste": ("EXPANSION",),
            "via": ("MINHOLEWIDTH", "HOLEWIDTH", "MAXHOLEWIDTH", "MINWIDTH", "WIDTH", "MAXWIDTH"),
            "hole": ("MINLIMIT", "MAXLIMIT"), "length": ("MINLIMIT", "MAXLIMIT"), "sliver": ("MINSOLDERMASKWIDTH",),
            "silkmask": ("MINSILKSCREENTOMASKGAP",), "silksilk": ("SILKTOSILKCLEARANCE",), "annular": ("MINIMUMRING",), "component": ("GAP", "VERTICALGAP")}[kind]
    return [mil(r, k) for k in keys]


def read_file(path):
    import olefile
    ole = olefile.OleFileIO(str(path))

    def stream(name, head):
        return list(records(ole.openstream(name).read(), head)) if ole.exists(name) else []

    board = stream("Board6/Data", 0)[0]
    origin = (mil(board, "ORIGINX") or 0, mil(board, "ORIGINY") or 0)
    rules, classes, pairs = {}, {}, {}
    for r in stream("Rules6/Data", 2):
        kind = KINDS.get(r["RULEKIND"])
        if kind:
            rules.setdefault(r["NAME"], []).append({"kind": kind, "prio": int(r["PRIORITY"]), "en": r["ENABLED"] == "TRUE",
                                                    "s1": r["SCOPE1EXPRESSION"], "s2": r["SCOPE2EXPRESSION"],
                                                    "v": file_values(kind, r, origin)})
    for c in stream("Classes6/Data", 0):
        if c.get("SUPERCLASS") != "TRUE" and c.get("KIND") in ("0", "6"):
            m, i = [], 0
            while f"M{i}" in c:
                m.append(c[f"M{i}"])
                i += 1
            classes[("N" if c["KIND"] == "0" else "P", c["NAME"])] = m
    for p in stream("DifferentialPairs6/Data", 0):
        pairs[p["NAME"]] = (p.get("POSITIVENETNAME"), p.get("NEGATIVENETNAME"))
    return rules, classes, pairs, len(stream("Nets6/Data", 0))


# ------------------------------------------------------------------------------------------------ comparison
def value_diffs(kind, got, want):
    out = []
    for i, (a, b) in enumerate(zip(got, want)):
        flag = i in FLAGS.get(kind, ())
        if a is not None and abs(a - b) > (0 if flag else TOL):
            show = (lambda x: x) if flag else (lambda x: f"{x / 393700.787:.4f} mm")
            out.append(f"value {i + 1} is {show(a)}, expected {show(b)}")
    return out


def compare(R, found, signoff):
    rules, classes, pairs, nets = found
    diffs, notes, unread = [], [], 0
    want = expected(R, signoff)
    for n, e in want.items():
        got = rules.get(n, [])
        if len(got) != 1:
            diffs.append(f"{n}: {'missing on the board' if not got else f'{len(got)} times on the board'}")
            continue
        g = got[0]
        if g["kind"] != e["kind"]:
            diffs.append(f"{n}: kind {g['kind']}, expected {e['kind']}")
            continue
        if not g["en"]:
            diffs.append(f"{n}: disabled")
        for k in ("s1", "s2"):
            if e[k] is not None and g[k] != e[k]:
                diffs.append(f"{n}: scope {k[1]} is {g[k]!r}, expected {e[k]!r}")
        if e["prio"] is not None and g["prio"] != e["prio"]:
            diffs.append(f"{n}: priority {g['prio']}, expected {e['prio']}")
        v = g["v"]
        if None in v or len(v) != len(e["v"]):
            unread += 1
            notes.append(f"{n}: some values could not be read, use --file")
        diffs += [f"{n}: {t}" for t in value_diffs(e["kind"], v, e["v"])]
    diffs += [f"{n}: on the board but not in rules.py" for n in rules if n.startswith("ADQ_") and n not in want]

    for (kind, group) in (("N", R.CLASSES), ("P", R.PAIR_CLASSES)):
        for n, m in group.items():
            if (kind, n) not in classes:
                diffs.append(f"class {n} ({'nets' if kind == 'N' else 'pairs'}): missing on the board")
            elif set(classes[(kind, n)]) != set(m) or len(classes[(kind, n)]) != len(set(m)):
                gone, more = sorted(set(m) - set(classes[(kind, n)])), sorted(set(classes[(kind, n)]) - set(m))
                text = f"class {n}: {len(classes[(kind, n)])} members, expected {len(set(m))}. Missing {gone[:5]}, extra {more[:5]}"
                (diffs if nets else notes).append(text)
    if nets:
        for p in R.PAIRS:
            got = pairs.get(p["pair"])
            if got != (p["positive_net"], p["negative_net"]):
                diffs.append(f"pair {p['pair']}: {got}, expected {(p['positive_net'], p['negative_net'])}")
        diffs += [f"pair {n}: on the board but not in rules.py" for n in pairs if n not in {p["pair"] for p in R.PAIRS}]
    else:
        notes.append("no nets on the board, so pairs and class members are not judged yet")
    return diffs, notes, unread, len(want)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--signoff", action="store_true")
    a.add_argument("--file", nargs="?", const=str(BOARD))
    a.add_argument("--dump", default=str(HERE / "rules" / "board_dump.txt"))
    o = a.parse_args()
    if not Path(o.file or o.dump).exists():
        print(f"{o.file or o.dump} does not exist. Run dump_rules.pas in Altium first")
        return 2
    R = load("rules")
    found = read_file(Path(o.file)) if o.file else read_dump(Path(o.dump))
    diffs, notes, unread, n = compare(R, found, o.signoff)
    for t in notes:
        print("note, " + t)
    for t in diffs:
        print(t)
    print(f"{n} rules expected ({len(R.DEFAULTS)} defaults and {len(R.ROOMS)} rooms among them), "
          f"{sum(x.startswith('ADQ_') for x in found[0])} ADQ_ rules on the board, {len(R.CLASSES) + len(R.PAIR_CLASSES)} classes, "
          f"{unread} rules not fully read, {len(diffs)} differences")
    return 1 if diffs or unread else 0


if __name__ == "__main__":
    sys.exit(main())
