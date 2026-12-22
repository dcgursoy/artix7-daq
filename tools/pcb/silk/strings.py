"""Writes silk_strings.txt, the list of texts that measure.pas measures in Altium. One line is ink height|text."""
import csv
from pathlib import Path
HERE, W = Path(__file__).resolve().parent, Path(r"C:\Users\Public\altium_mcp\artix7")
rows = {("1.0", l.split("|")[3]) for l in open(W / "board.psv", encoding="utf-8") if l.startswith("comp|")}
rows |= {(l["size"], l["text"]) for l in csv.DictReader(open(HERE / "labels.csv", encoding="utf-8"))}
rows |= {("1.0", s) for s in "3V3 GND 2-24 1-23".split() + [str(i) for i in range(16)]}
(W / "silk_strings.txt").write_text("".join(f"{a}|{b}\n" for a, b in sorted(rows)), encoding="utf-8")
print(len(rows), "strings")
