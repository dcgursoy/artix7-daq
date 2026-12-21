"""Every placed part on the saved sheets must carry all the pins its library symbol has.

Altium's Replicate sometimes copies a symbol without its pins, and the ERC does not say
so. Compares each component's pins in the .SchDoc files with the generator's symbols.
Run:  uv run --with olefile python tools/schgen/check_pins.py
"""
import importlib
import re
import struct
import sys
from pathlib import Path

import olefile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from interface import SHEETS  # noqa: E402

bad = 0
for mod, _, file in SHEETS:
    d = olefile.OleFileIO(str(ROOT / file)).openstream("FileHeader").read()
    recs, i = [], 0
    while i + 4 <= len(d):
        n = struct.unpack("<I", d[i:i + 4])[0]
        recs.append((n >> 24, d[i + 4:i + 4 + (n & 0xFFFFFF)]))
        i += 4 + (n & 0xFFFFFF)
    recs = recs[1:]  # drop the file header so list positions match OwnerIndex
    comps, pins, names = {}, {}, {}
    for idx, (binary, r) in enumerate(recs):
        if binary:  # pins are stored as binary records: 4 byte type, then owner index and part
            owner = struct.unpack("<i", r[1:5])[0] if len(r) > 5 else -1
            continue
        t = r.decode("latin1")
        rec = re.search(r"RECORD=(\d+)", t)
        if not rec:
            continue
        own = re.search(r"OwnerIndex=(\d+)", t, re.I)
        own = int(own.group(1)) if own else 0
        if rec.group(1) == "1":
            comps[idx] = 0
        elif rec.group(1) == "2":
            pins[own] = pins.get(own, 0) + 1
        elif rec.group(1) == "34":
            names[own] = re.search(r"\|Text=([^|\0]*)", t, re.I).group(1)
    want = {}
    for p in importlib.import_module(mod).build().parts:
        want.setdefault(p.ref, []).append(len(p.sym.pins))
    for idx in comps:
        ref = names.get(idx, "?")
        have, need = pins.get(idx, 0), want.get(ref, [None])[0]
        if have != need:
            bad += 1
            print(f"{file}: {ref} has {have} pins, its symbol has {need}")
    missing = set(want) - set(names.values())
    if missing:
        bad += 1
        print(f"{file}: not placed {sorted(missing)}")
print("ALL PINS PRESENT" if not bad else f"{bad} problems")
