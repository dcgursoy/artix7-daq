"""Every net of the Ethernet block in one piece? Works on a merged board (checks/merge.py), exit code 1 when a net is open.
  uv run --no-project --with numpy --with shapely python nets.py merged.psv"""
import re, sys
from collections import defaultdict
from shapely.geometry import Point
import geo, boardlib as B

bd, bad = B.Board(sys.argv[1]), 0
nets = sorted(n for n in bd.nets if re.match(r"ETH_|RGMII|PHY_|LED_(GRN|YEL)|QSPI|CCLK|XTAL_OUT|VCCADC_DAMP|\+1V0_PHY|\+1V8_VCCADC|GNDADC", n))
for n in nets:
    tr, pads, vias, ar = bd.bynet[n]
    el = [({t.layer}, t.line.buffer(t.w / 2)) for t in tr] + [(p.layers, p.geom) for p in pads] + [(set(B.CU), Point(v.x, v.y).buffer(v.d / 2)) for v in vias] + [({a.layer}, a.geom) for a in ar]
    up = list(range(len(el)))
    def find(i):
        while up[i] != i:
            i = up[i]
        return i
    for i in range(len(el)):
        for j in range(i):
            if el[i][0] & el[j][0] and el[i][1].distance(el[j][1]) < 1e-4:
                up[find(i)] = find(j)
    g = defaultdict(list)
    for m, p in enumerate(pads):
        g[find(len(tr) + m)].append(f"{p.ref}.{p.name}")
    if len(g) > 1:
        bad += 1
        print("OPEN", n, list(g.values()))
print(len(nets), "nets of the block,", bad, "open")
sys.exit(bad > 0)
