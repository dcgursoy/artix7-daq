"""Every object on the saved sheets must have its own unique ID, on its sheet and across
sheets. The PCB links parts by the component ID, and Altium's live connectivity links
wires to pins by the pin ID, so a shared ID breaks both.

Run:  uv run --with olefile python tools/schgen/check_ids.py
"""
import collections
import re
import struct
from pathlib import Path

import olefile

ROOT = Path(__file__).resolve().parents[2]
KIND = {"1": "component", "2": "pin", "34": "designator", "41": "parameter", "45": "model",
        "27": "wire", "25": "net label", "17": "power port", "18": "port", "29": "junction"}
seen = collections.defaultdict(list)
for f in sorted(ROOT.glob("*.SchDoc")):
    d = olefile.OleFileIO(str(f)).openstream("FileHeader").read()
    i, comps = 0, 0
    while i + 4 <= len(d):
        n = struct.unpack("<I", d[i:i + 4])[0] & 0xFFFFFF
        r = d[i + 4:i + 4 + n].decode("latin1")
        i += 4 + n
        t, u = re.search(r"RECORD=(\d+)", r), re.search(r"UniqueID=([^|\0]*)", r, re.I)
        if u and t:
            comps += t.group(1) == "1"
            seen[u.group(1)].append((f.name, KIND.get(t.group(1), t.group(1))))
    print(f"{f.name}: {comps} components")
dup = {u: v for u, v in seen.items() if len(v) > 1}
print(f"{len(seen)} objects, {len(dup)} shared IDs")
for u, v in list(dup.items())[:10]:
    print("  ", u, v)
