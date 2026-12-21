"""Collects the copper files into the one list that apply_copper.pas draws, and compares a board dump with it afterwards.

    python tools/pcb/copper/combine.py [file.psv ...]      default every *.psv here. Writes ...\\artix7\\copper_all.txt
    python tools/pcb/copper/combine.py --check             after dump_board.pas, is the board's copper exactly the files

Refuses unknown nets, layers and parts, copper outside the board, blind vias and duplicate objects.
"""
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORK = Path(r"C:\Users\Public\altium_mcp\artix7")
OUT, BOARD = WORK / "copper_all.txt", WORK / "board.psv"
LAYERS = {"L1", "L2", "L3", "L4", "L5", "L6"}
SIGNAL = {"L1", "L3", "L6"}


def rows(path):
    for i, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if line and not line.startswith(("#", "kind|")):
            t = line.split("|")
            yield i, t + [""] * (15 - len(t))


def r4(s):
    return round(float(s or 0) + 0.0, 4) + 0.0


def key(t):
    k = t[0]
    if k == "track":
        a, b = sorted([(r4(t[5]), r4(t[6])), (r4(t[7]), r4(t[8]))])
        return (k, t[1], t[2], *a, *b, r4(t[9]))
    if k == "arc":
        return (k, t[1], t[2], r4(t[5]), r4(t[6]), r4(t[10]), round(float(t[7]) % 360, 1), round(float(t[8]) % 360, 1), r4(t[9]))
    if k == "via":
        return (k, t[2], r4(t[5]), r4(t[6]), r4(t[9]), r4(t[12]))
    return None


def load(files):
    nets = {t[2] for _, t in rows(BOARD) if t[0] == "net"}
    parts = {t[3] for _, t in rows(BOARD) if t[0] == "comp"}
    out, bad, seen = [], [], Counter()
    for f in files:
        for n, t in rows(f):
            where = f"{Path(f).name}:{n} {t[0]} {t[2] or t[3]}"
            if t[0] not in ("track", "arc", "via", "poly", "cutout", "move"):
                bad.append(where + " unknown kind")
                continue
            if t[0] in ("track", "arc", "via", "poly") and t[2] not in nets:
                bad.append(where + " net not on the board")
            if t[0] in ("track", "arc") and t[1] not in SIGNAL or t[0] in ("poly", "cutout") and t[1] not in LAYERS:
                bad.append(where + " layer " + t[1])
            if t[0] == "via" and t[1] not in ("L1-L6", ""):
                bad.append(where + " not a through via")
            if t[0] == "move" and t[3] not in parts:
                bad.append(where + " part not on the board")
            if t[0] in ("track", "arc", "via"):
                xs = [float(t[5]), float(t[7]) if t[0] == "track" else 50]
                ys = [float(t[6]), float(t[8]) if t[0] == "track" else 50]
                if not all(0 <= v <= 100 for v in xs + ys):
                    bad.append(where + " outside the board")
                if t[0] == "track" and xs[0] == xs[1] and ys[0] == ys[1]:
                    bad.append(where + " has no length")
                seen[key(t)] += 1
                if seen[key(t)] > 1:
                    if t[0] == "via":
                        bad.append(where + " drawn twice")
                    continue
            out.append(t)
    return out, bad


def main():
    files = [a for a in sys.argv[1:] if not a.startswith("--")] or sorted(HERE.glob("*.psv"))
    out, bad = load(files)
    if "--check" in sys.argv:
        want = Counter(key(t) for t in out if key(t))
        got = Counter(key(t) for _, t in rows(BOARD) if t[0] in ("track", "arc", "via") and not t[3] and t[4] != "pour"
                      and (t[0] == "via" or t[1] in LAYERS))
        polys_w = Counter((t[1], t[2], t[4]) for t in out if t[0] == "poly")
        polys_g = Counter((t[1], t[2], t[4]) for _, t in rows(BOARD) if t[0] == "poly")
        miss, extra = want - got, got - want
        pm, pe = polys_w - polys_g, polys_g - polys_w
        poured = {t[3] for _, t in rows(BOARD) if t[0] == "pour"}
        dry = [k for k in polys_g if k[2] not in poured]
        for name, c in (("missing on the board", miss), ("not in the files", extra), ("pour missing", pm), ("pour not in the files", pe)):
            for k in list(c)[:15]:
                print(name, k)
        print(f"{sum(want.values())} objects and {sum(polys_w.values())} pours expected, {sum((miss + extra + pm + pe).values())} differences, "
              f"{len(dry)} pours without copper {[k[2] for k in dry][:12]}")
        return 1 if miss or extra or pm or pe else 0
    for b in bad[:40]:
        print("BAD", b)
    if bad:
        print(len(bad), "problems, nothing written")
        return 1
    order = {"move": 0, "track": 1, "arc": 2, "via": 3, "cutout": 4, "poly": 5}
    out.sort(key=lambda t: (order[t[0]], int(float(t[9] or 9)) if t[0] == "poly" else 0))
    OUT.write_text("\n".join("|".join(t) for t in out) + "\n", encoding="ascii", newline="\r\n")
    print(dict(Counter(t[0] for t in out)), "from", [Path(f).name for f in files], "->", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
