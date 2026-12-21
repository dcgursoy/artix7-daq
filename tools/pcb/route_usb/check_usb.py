"""All checks of the USB block in one go: courtyards, clear.py, pairs.py, vias.py and planes.py on the merged copper files.

    uv run --no-project --with numpy --with shapely python tools/pcb/route_usb/check_usb.py [--alone]

--alone merges only usb.psv and planes.psv, otherwise every file of tools/pcb/copper is there. The merged board goes to
artix7\\merged_usb.psv. Only findings with this block on at least one side are listed. The other tools print their USB lines."""
import contextlib, io, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "tools/pcb/checks"), str(Path(__file__).resolve().parent)]
import boardlib as B, clear, merge, pairs, planes, vias, yards

COP = ROOT / "tools/pcb/copper"
MINE = COP / "usb.psv"
OUT = Path(B.DUMP).with_name("merged_usb.psv")
files = [MINE, COP / "planes.psv"] if "--alone" in sys.argv else merge.default_files()
print("files", " ".join(f.stem for f in files))
rows, bad = merge.merge(B.DUMP, files)
OUT.write_text("\n".join(rows) + "\n", encoding="utf-8")
for x in bad:
    print("  PROBLEM", x)
mine = {l.split("|")[2] for l in MINE.read_text(encoding="utf-8").splitlines() if l.split("|")[0] in ("track", "via")} - {"GND", "+3V3"}
sys.argv = sys.argv[:1] + [str(f) for f in files]
yards.main()
clear.main([str(OUT), "--only", "usb", "-v"] if False else [str(OUT), "--only", "usb"])


def lines(mod, more=()):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        mod.main([str(OUT), "-v", *more])
    return buf.getvalue().splitlines()


print("\npairs.py")
for l in lines(pairs):
    if "USB_D" in l or "USB" in l:
        print(l)
xy = {tuple(f"{float(v):.2f}" for v in l.split("|")[5:7]) for l in MINE.read_text(encoding="utf-8").splitlines() if l.startswith("via|")}
refs = {l.split("|")[3] for l in MINE.read_text(encoding="utf-8").splitlines() if l.startswith("move|")} | {"C201", "C202", "C206", "C208", "C209", "C211", "C214"}
print("\nvias.py, failures of this block")
for l in lines(vias):
    if "FAIL" in l and (any(re.search(rf"(?<![\w+]){re.escape(n)}(?!\w)", l) for n in mine) or any(re.search(rf"\b{r}\b", l) for r in refs)):
        print(l)
print("\nplanes.py with L3, L1 and L6, failures of this block")
for l in lines(planes, ["--layers", "L3,L1,L6"]):
    if ("FAIL" in l and any(re.search(rf"(?<![\w+]){re.escape(n)}(?!\w)", l) for n in mine)) or "neck" in l or "one piece" in l:
        print(l)

if True:
    # The places other blocks need: a 0.45 via south west of each other ball near the bundle, and the vias of C332 to C335 above and below it
    bd = B.Board(B.DUMP)
    low = [p.geom for p in bd.pads if p.layers == {"L6"}]
    t = []
    for p in bd.pads:
        if p.ref == "U301" and p.net and p.net not in mine and 48 < p.x < 56 and 38 < p.y < 45 and not p.net.startswith("DDR_"):
            for dx, dy in ((-.5, -.5), (-.5, .5), (.5, -.5), (.5, .5)):
                c = B.Point(p.x + dx, p.y + dy)
                if all(g.distance(c) >= .325 for g in low):
                    t.append((p.net, c.x, c.y, .45, .2, p.name, (dx, dy) == (-.5, -.5)))
    caps = [("+1V35", x, 37.3, .45, .2, r, True) for r, x in (("C332.2", 45.2), ("C333.2", 46.4), ("C334.2", 47.6), ("C335.2", 48.8))]
    caps += [("GND", x, 35.17, .6, .3, r, True) for r, x in (("C332.1", 44.97), ("C333.1", 46.5), ("C334.1", 47.6), ("C335.1", 48.8))]
    import gaps
    R, me = gaps.Rules(), [o for o in gaps.objects(B.Board(str(OUT)), gaps.Rules()) if o.src == "usb" and o.kind != "pad"]
    site = {}
    for net, x, y, d, h, who, first in t + caps:
        o = gaps.Obj("via", net, 63, B.Point(x, y), d / 2, "test", x=x, y=y, w=d, hole=h, slot=B.Point(x, y))
        R.place(o)
        bad = [q for q in me if q.net != net and o.core.distance(q.core) - o.r - q.r < R.gap(o, q)[1] - .0015]
        site.setdefault((who, net), []).append((not bad, first, round(x, 2), round(y, 2)))
    print("\nvia places left for other blocks (free of 4 diagonals, * = the south west one is free)")
    print("  " + "  ".join(f"{w} {n}: {sum(s[0] for s in v)}{'*' if any(s[0] and s[1] for s in v) else ''}" for (w, n), v in site.items()))
    print("  none left for:", [w for (w, n), v in site.items() if not any(s[0] for s in v)] or "nobody")
