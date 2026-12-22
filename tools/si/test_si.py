"""Known answers for the simulator.   uv run --no-project --with numpy --with scipy python tools/si/test_si.py board.ibs"""
import sys
import numpy as np
from ibis import File
from line_sim import Net

bad = 0


def check(name, got, want, tol):
    global bad
    ok = abs(got - want) <= tol
    bad += not ok
    print(f"  {'PASS' if ok else 'FAIL'}  {name:62} {got:9.4f}  expected {want:9.4f} +- {tol:g}")


# 1 matched source, open end: the end sees the full step after one delay, the source half and then all
n = Net(1e-12); a = n.node(); b = n.node()
n.r(a, 50, 1.0); n.line(a, b, 50, 200e-12)
v = n.run(1000, [a, b])
check("open line, end before the wave", v[198, 1], 0, 1e-9)
check("open line, end after one delay", v[202, 1], 1, 1e-9)
check("open line, source before the echo", v[300, 0], 0.5, 1e-9)
# 2 mismatch at both ends: lattice diagram. Rs 25, Z 50, load 100
n = Net(1e-12); a = n.node(); b = n.node()
n.r(a, 25, 1.0); n.r(b, 100); n.line(a, b, 50, 100e-12)
v = n.run(6000, [a, b])
rs, rl, first = (25 - 50) / 75, (100 - 50) / 150, 50 / 75
check("lattice, end after 1 delay", v[150, 1], first * (1 + rl), 1e-9)
check("lattice, end after 3 delays", v[350, 1], first * (1 + rl) * (1 + rs * rl), 1e-9)
check("lattice, end after 5 delays", v[550, 1], first * (1 + rl) * (1 + rs * rl + (rs * rl) ** 2), 1e-9)
check("lattice, end at rest", v[-1, 1], 0.8, 1e-9)
# 3 line into a capacitor: 1 - exp(-t / (Z C)) times two halves
n = Net(1e-12); a = n.node(); b = n.node()
n.r(a, 50, 1.0); n.line(a, b, 50, 100e-12); n.c(b, 4e-12)
v = n.run(1500, [b])
for t in (200, 400):
    check(f"capacitor at the end, {t} ps after the wave", v[100 + t, 0], 1 - np.exp(-t / 200), 0.004)
# 4 two lines joined at a node with a third one, as at a stub
n = Net(1e-12); a, m, b, c = (n.node() for _ in range(4))
n.r(a, 50, 1.0); n.line(a, m, 50, 100e-12); n.line(m, b, 50, 300e-12); n.line(m, c, 50, 300e-12)
v = n.run(300, [m])
check("three equal lines at a node", v[200, 0], 0.5 * 2 / 3, 1e-9)
# 4b a series resistor that completes the match: 20 + 30 ohm into 50 ohm, open end
n = Net(1e-12); a, m, b = (n.node() for _ in range(3))
n.r(a, 20, 1.0); n.series(a, m, 30); n.line(m, b, 50, 100e-12)
v = n.run(600, [a, m, b])
check("series resistor, line start before the echo", v[100, 1], 0.5, 1e-9)
check("series resistor, source before the echo", v[100, 0], 0.8, 1e-9)
check("series resistor, no second echo", v[-1, 2], 1, 1e-9)
# 5 pieces keep the total delay
n = Net(2e-12); a = n.node()
n.r(a, 50, 1.0); b = n.chain(a, [(50, 0.7e-12)] * 100)
v = n.run(200, [b])
check("100 pieces of 0.7 ps, arrival in ps", 2 * float(np.argmax(v[:, 0] > 0.5)), 70, 2)

f = File(sys.argv[1])
# 6 every driver in its own fixtures must give back the waveform of the file
for name in ("SSTL135_F_HR", "SSTL135_S_HR", "LVCMOS33_F_12_HR", "LVCMOS33_F_4_HR", "LVCMOS33_S_12_HR"):
    m, worst = f.models[name], 0
    for ci, corner in enumerate(("typ", "slow", "fast")):
        d = f.driver(name, corner)
        for w in m["waves"]:
            n = Net(2e-12); a = n.node()
            t, ku, kd, _ = d.edges[w["rise"]]
            steps = int(min(4e-9, t[-1]) / 2e-12)
            T = np.arange(steps) * 2e-12
            lead = 400                                      # settle first
            n.driver(a, d, np.r_[np.full(lead, ku[0]), np.interp(T, t, ku)], np.r_[np.full(lead, kd[0]), np.interp(T, t, kd)])
            n.r(a, w["r"], w["v"][ci])
            v = n.run(lead + steps, [a])[lead:, 0]
            tab = np.array(w["t"])
            x = tab[:, 0] - d.dead
            keep = (x > 0) & (x < T[-1])
            worst = max(worst, np.abs(np.interp(x[keep], T, v) - tab[keep, 1 + ci]).max())
    check(f"{name}, largest error against its own waveforms, V", worst, 0, 0.012 * m["vcc"][0])
# 7 static drive strength read from the curves
for name in ("SSTL135_F_HR", "LVCMOS33_F_12_HR", "LVCMOS33_F_8_HR", "LVCMOS33_F_4_HR"):
    d = f.driver(name, "typ")
    print(f"        {name:20} pull down {0.2 / d.at(d.dn, 0.2):5.1f} ohm, pull up {-0.2 / d.at(d.up, d.vcc - 0.2):5.1f} ohm near the rails, C {d.c * 1e12:.2f} pF")
d = f.receiver("SSTL135_F_HR_IN50", "typ")
i = d.at(d.fix, np.array([0.475, 0.675, 0.875]))
print(f"        IN_TERM 50 at half supply {0.4 / (i[2] - i[0]):.1f} ohm, idle current {i[1] * 1e3:.2f} mA")
print("package of balls", {b: tuple(float(f"{x:.3g}") for x in f.package(b)) for b in ("L4", "C3", "T14")})
print("PASS" if not bad else f"FAIL {bad}")
sys.exit(bad > 0)
