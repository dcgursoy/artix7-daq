"""Switches on the batch checks that a new board leaves off, and raises the violation limit from 500 to 5000.

    uv run --no-project --with olefile tools/pcb/rules/drc_options.py [board.PcbDoc] [--check]

The batch DRC of a new board skips Routing Layers (9), Routing Via Style (11), Component Clearance (24) and Differential
Pairs Routing (51). The coupon test found that, because its wrong layer, wrong via and wide pair cases were not reported.
Altium offers no script access to these options, so this edits their text record in the saved file, at the same length.
Save the board first, and reload it in Altium straight afterwards. Nothing is written when the record looks different.
"""
import re
import struct
import sys
from pathlib import Path

import olefile

ADD = [9, 11, 24, 51]
STREAM = "Design Rule Checker Options6/Data"
args = [a for a in sys.argv[1:] if not a.startswith("--")]
path = Path(args[0]) if args else Path(__file__).resolve().parents[3] / "Artix7_DAQ.PcbDoc"

with olefile.OleFileIO(str(path), write_mode="--check" not in sys.argv) as ole:
    raw = ole.openstream(STREAM).read()
    n = struct.unpack_from("<I", raw)[0]
    text = raw[4:4 + n].rstrip(b"\0").decode("latin1")
    now = [int(x) for x in re.search(r"\|RULESETTOCHECK=([\d,]*)", text)[1].split(",")]
    limit = int(re.search(r"\|MAXVIOLATIONCOUNT=(\d+)", text)[1])
    missing = sorted(set(ADD) - set(now))
    print(path.name, "checks", len(now), "missing", missing, "limit", limit)
    if "--check" in sys.argv or (not missing and limit >= 5000):
        sys.exit(1 if missing else 0)
    new = text.replace("|RULESETTOCHECK=" + ",".join(map(str, now)),
                       "|RULESETTOCHECK=" + ",".join(map(str, sorted(set(now) | set(ADD)))))
    new = re.sub(r"\|MAXVIOLATIONCOUNT=\d+", "|MAXVIOLATIONCOUNT=5000", new)
    new = new.replace("|REPORTFILENAME=|", "|")                 # empty, its removal makes the room
    gap = len(text) - len(new)
    assert gap >= 0 and re.search(r"DEADCOPPERMINAREA=\d+\.\d+", new), "record looks different, nothing written"
    new = re.sub(r"(DEADCOPPERMINAREA=\d+\.\d+)", lambda m: m[1] + "0" * gap, new)   # same number, same record length
    assert len(new) == len(text)
    out = raw[:4] + new.encode("latin1") + raw[4 + len(text):]
    assert len(out) == len(raw)
    ole.write_stream(STREAM, out)
    print("written, reload the board in Altium now")
