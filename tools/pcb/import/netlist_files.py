"""Writes docs/layout/netlist.txt and components.txt from the dump of dump_source.pas and lists what changed.

  python tools/pcb/import/netlist_files.py

Pins keep the order of parts as Altium lists them, sorted by designator. The detail column of a new part comes from a part with the
same MPN that is already in the file, so a new MPN stops the script."""
import collections, re
from pathlib import Path
R = Path(__file__).resolve().parents[3]; E = Path(r"C:\Users\Public\altium_mcp\artix7\eco"); L = R / "docs/layout"
key = lambda s: [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", s)]
rd = lambda f: [l.split("|") for l in (E / f).read_text(encoding="utf-8", errors="replace").splitlines() if l]
old = dict(l.split(": ", 1) for l in (L / "netlist.txt").read_text(encoding="utf-8").splitlines() if l)
nets = collections.defaultdict(list)
for ref, pin, net in rd("src_pins.txt"):
    if net:
        nets[net].append(f"{ref}.{pin}")
new = {}
for n, p in nets.items():
    same = n in old and set(old[n].split()) == set(p)
    new[n] = old[n] if same else " ".join(sorted(p, key=key))
order = [n for n in old if n in new]
for n in sorted(set(new) - set(old), key=key):                      # next to the net that sorts before it
    k = max((i for i, m in enumerate(order) if m < n), default=-1); order.insert(k + 1, n)
(L / "netlist.txt").write_bytes(("\n".join(f"{n}: {new[n]}" for n in order) + "\n").encode())
print("nets gone", sorted(set(old) - set(new)), "\nnets new", {n: new[n] for n in new if n not in old}, "\nnets changed", {n: (old[n], new[n]) for n in new if n in old and new[n] != old[n]})
rows = (L / "components.txt").read_text(encoding="utf-8").splitlines(); head, rows = rows[0], [r.split(" | ") for r in rows[1:]]
have, comps = {r[0]: r for r in rows}, {c[0]: c for c in rd("src_comps.txt")}
for ref, c in comps.items():
    if ref not in have:
        like = next(r for r in rows if r[1] == c[3] and r[6] == c[2])
        have[ref] = [ref, *like[1:7], c[5]]; print("part new", have[ref])
for ref in set(have) - set(comps):
    print("part gone", have.pop(ref))
bad = [r for r, c in comps.items() if have[r][1] != c[3] or have[r][6] != c[2] or have[r][7] != c[5]]
print("parts whose value, footprint or sheet differs from the file:", bad)
(L / "components.txt").write_bytes((head + "\n" + "\n".join(" | ".join(have[r]) for r in sorted(have, key=key)) + "\n").encode())
