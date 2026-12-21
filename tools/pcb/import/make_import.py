"""Stage 7.3 by script: joins the compiled schematic with the floorplan into the files import_netlist.pas reads.

Input   C:/Users/Public/altium_mcp/artix7/eco/src_comps.txt and src_pins.txt, written by dump_source.pas
        docs/layout/floorplan_placed.csv, positions of all parts
Output  imp_comps.txt (ref|uid path|footprint|comment|x|y|rot|side|sheet path|library ref|description), imp_nets.txt, imp_pins.txt
A net with one pin is a no connect and gets no net, as Altium's own import does with the project's options.
"""
import collections, csv, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; E = Path(r"C:\Users\Public\altium_mcp\artix7\eco")
sys.path.insert(0, str(ROOT / "tools/schgen"))
from interface import SHEETS  # noqa: E402
sheet = {f: n for _, n, f in SHEETS}
rd = lambda f: [l.split("|") for l in (E / f).read_text(encoding="utf-8", errors="replace").splitlines() if l]
comps, pins = rd("src_comps.txt"), rd("src_pins.txt")
pos = {r["ref"]: r for r in csv.DictReader(l for l in (ROOT / "docs/layout/floorplan_placed.csv").open(encoding="utf-8") if not l.startswith("#"))}
count = collections.Counter(p[2] for p in pins)
out = []
for ref, uid, fp, comment, lib, doc, desc in ((c[0], c[1], c[2], c[3], c[4], c[5], "|".join(c[6:]).replace("|", " ")) for c in comps):
    p = pos[ref]
    out.append("|".join([ref, uid, fp, comment, p["x_mm"], p["y_mm"], p["rotation_deg"], p["side"], "Artix7_DAQ\\" + sheet[doc], lib, desc]))
nets = sorted(n for n, k in count.items() if n and k > 1)
bad = [n for n, k in count.items() if k == 1 and not n.startswith("Net")]
assert not bad, bad
(E / "imp_comps.txt").write_text("\n".join(out) + "\n", encoding="cp1252", errors="replace")
(E / "imp_nets.txt").write_text("\n".join(nets) + "\n", encoding="cp1252")
(E / "imp_pins.txt").write_text("\n".join("|".join(p) for p in pins if count[p[2]] > 1) + "\n", encoding="cp1252")
print(len(out), "parts,", len(nets), "nets,", sum(count[p[2]] > 1 for p in pins), "connected pins,", sum(l.split("|")[7] == "bottom" for l in out), "on the bottom")
