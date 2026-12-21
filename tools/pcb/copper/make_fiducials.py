"""fiducials.psv: openings in the ground pours round the three fiducials of tools/pcb/board/fiducials.pas, 2.4 mm on L1 and L6.
The mask opening is 2.0 mm, so no pour copper shows inside it."""
import math
from pathlib import Path

rows = ["# written by make_fiducials.py"]
for i, (x, y) in enumerate(((8, 88), (92, 88), (92, 12)), 1):
    ring = "".join(f"{x + 1.2 * math.cos(k * math.pi / 12):.4f},{y + 1.2 * math.sin(k * math.pi / 12):.4f};" for k in range(24))
    rows += [f"cutout|{l}|||FID{i}|||||||||0|{ring}" for l in ("L1", "L6")]
Path(__file__).with_name("fiducials.psv").write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
