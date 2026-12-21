"""Write the create_symbols_batch spec for Artix7_DAQ.SchLib.

Run from tools/schgen:  python build_symbols.py <out_spec.txt> [names...]
With names, only those symbols are written (for adding symbols in steps).

Sources:
  symbols_generic.py  two-pin and one-pin symbols carried over from the GaN project
  symbols_fpga.py     XC7A35T_FTG256, built from the AMD package file
  symbols_ic.py       IC and connector symbols from the verified pin tables in
                      docs/part_verification/phase3/*_pins.csv (added once they exist)
"""

import sys

from core import write_spec
from symbols_generic import CAP, FB, IND, LED, RES, TP
import symbols_fpga

LIBRARY = r"C:\Users\Public\Documents\Altium\Artix7_DAQ\Artix7_DAQ.SchLib"

try:
    from symbols_ic import IC
except ImportError:  # IC symbols are added once their pin tables are verified
    IC = []

GENERIC = [RES, CAP, IND, FB, LED, TP]
ALL = GENERIC + [symbols_fpga.build()[1]] + IC

if __name__ == "__main__":
    out = sys.argv[1]
    names = set(sys.argv[2:])
    chosen = [s for s in ALL if not names or s.name in names]
    write_spec(chosen, LIBRARY, out)
    print(f"wrote {len(chosen)} symbols to {out}: {', '.join(s.name for s in chosen)}")
