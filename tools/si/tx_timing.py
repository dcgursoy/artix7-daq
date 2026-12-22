"""Setup and hold left for the RGMII transmit lines at the PHY, from the simulated edges.

  uv run --no-project --with numpy --with scipy --with shapely python tools/si/tx_timing.py [model:rs ...] [corners=slow,fast]

One PHY has one input threshold for all its pins. It can lie anywhere between 0.8 and 2.0 V, so the margins are worked out for seven
thresholds and the worst one counts. The FPGA sends clock and data edge aligned and the PHY delays the clock by 2 ns (TXDLY = 1), then
it wants 1.0 ns before and after the edge (RTL8211F Table 60, TsetupR and TholdR). A bit lasts 4 ns, so

  setup left = first clock crossing + 2 ns - last data crossing - 1 ns
  hold left  = 4 ns + first data crossing of the next bit - last clock crossing - 2 ns - 1 ns

taken over rising and falling clock edges. The output skew of the FPGA and the tolerance of the 2 ns come off the result."""
import sys
import numpy as np
import run_si as R

CORNERS = ([a[8:].split(",") for a in sys.argv[1:] if a.startswith("corners=")] or [["typ", "slow", "fast"]])[0]
CASES = [a.split(":") for a in sys.argv[1:] if ":" in a] or [("F_16", 49.9)]
LEVELS = np.arange(0.8, 2.01, 0.2)


def spread(v, bits, ui, level):
    """(first crossing, last crossing) in ps after the start of the bit, over all edges. A line that rings back crosses again"""
    first, last = [], []
    for k in range(3, len(bits) - 1):
        if bits[k] != bits[k - 1]:
            a, b = int(k * ui / R.DT / 1e12), int((k + 1) * ui / R.DT / 1e12)
            x = (v[a:b] > level) == bool(bits[k])
            first.append(np.argmax(x) if x.any() else len(x))
            wrong = np.nonzero(~x)[0]
            last.append(wrong[-1] + 1)
    return min(first) * R.DT * 1e12, max(last) * R.DT * 1e12


if __name__ == "__main__":
    geo, jobs = R.geometry(), []
    for m, rs in CASES:
        for c in CORNERS:
            for p in (3.0, 5.0, 8.0):
                for n in R.TX:
                    jobs.append(("tx", n, geo[n], dict(R.DEFAULT["tx"], z=1.0, model=f"LVCMOS33_{m}_HR", rs=float(rs), corner=c, cphy=p, clock=1, keep=1)))
    res = R.batch(jobs)
    print("model  series  corner  setup left ps  hold left ps  at 1.4 V  clock rise ps at 3, 5, 8 pF  lowest V  highest V")
    group = 3 * len(R.TX)
    for g in range(0, len(jobs), group):
        rows = []
        for i in range(g, g + group, len(R.TX)):
            part, left = res[i:i + len(R.TX)], []
            for level in LEVELS:
                s = {r[0]: spread(r[3][:, 0], r[5], r[6], level) for r in part}
                ck = s.pop("RGMII_TXC")
                last, first = max(x[1] for x in s.values()), min(x[0] for x in s.values())
                left.append((1000 + ck[0] - last, 1000 + first - ck[1]))
            rows.append((min(x[0] for x in left), min(x[1] for x in left), min(left[3]), [r[2]["rise"] for r in part if r[0] == "RGMII_TXC"][0], min(r[3][500:].min() for r in part), max(r[3][500:].max() for r in part)))
        o = jobs[g][3]
        w = [f(r[k] for r in rows) for k, f in enumerate((min, min, min, max, min, max))]
        print(f"{o['model'][9:-3]:6}{o['rs']:7.1f}  {o['corner']:6}{w[0]:14.0f}{w[1]:14.0f}{w[2]:10.0f}{', '.join(f'{r[3]:.0f}' for r in rows):>30}{w[4]:10.2f}{w[5]:11.2f}")
