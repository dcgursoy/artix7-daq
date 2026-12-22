"""Voltage drop of every supply rail through the copper that is really there, holes round vias included.

  uv run --with numpy --with shapely --with scipy python tools/pcb/checks/drop.py [board.psv] [-v] [--final] [--only +1V8,+3V3]

planes.py measures the width of a rail with the holes round foreign vias closed, which is fair in a wide plane and blind in a strip. On
Dec 22 the +1V8 feed on L6 was 0.15 mm wide between two vias and Altium's pour dropped the piece, while planes.py said 1.52 mm. This check
solves the current flow on a 0.1 mm grid (drop() of route_power/measure_power.py, copper at 20 C, add 20 percent at 70 C). Currents are the
budgets of docs/power_tree.md sections 1 and 8, spread evenly over the pins of a part. A load that no copper reaches fails.
Limits are 1 percent of the rail, own choice. +1V0 counts from the tap of its feedback divider, because the converter holds that point.
It may lose 11.4 mV with the ground return, 31.4 mV to the lower edge (power_tree.md section 3) less the 20 mV of ripple of UG483."""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "route_power"))
import boardlib as B
from measure_power import drop

# rail: source pins, {part or pin: A}, limit in mV. +3V3 shares 1.0 A among the FPGA, PHY, USB chip, flash and oscillator, power_tree.md 8
RAILS = {
    "VBUS": (["J101.A4", "J101.A9"], {"U100": 3.0}, 50),
    "+5V0": (["U100.6"], {"U101": 0.343, "U102": 0.134, "U103": 0.352, "U104": 1.39, "U106.1": 0.1}, 50),
    "+1V0": (["L101.2"], {"U301": 1.5}, 10),
    "+1V8": (["L102.2"], {"U301": 0.305, "FB102.1": 0.025}, 18),
    "+3V3": (["L104.2"], {"J301": 0.5, "U105.1": 0.13, "U108.1": 0.12, "U107.1": 0.1, "U402.10": 0.001, "U201": 0.09, "FB201.2": 0.03, "FB202.2": 0.03,
                          "U701": 0.2, "U203.8": 0.025, "Y602.6": 0.05, "U301": 0.575}, 33),
    "+1V35": (["L103.2"], {"U402.2": 0.5, "U401": 0.16, "U301": 0.49}, 13.5),
    "+2V5": (["U107.5"], {"U301": 0.1}, 25),
    "+1V8_AVDD": (["U105.5"], {"U501": 0.13}, 18),
    "+1V8_DRVDD": (["U108.5"], {"U501": 0.12}, 18),
    "+3V3_ANA": (["U106.5"], {"U502": 0.016, "U503": 0.016, "U504.4": 0.014, "U505.4": 0.014, "Y601.6": 0.04}, 33),
    "+1V0_PHY": (["L701.2"], {"U701": 0.33}, 10),
    "VTT_DDR": (["U402.3"], {f"R{n}.2": 0.5 / 24 for n in range(401, 425)}, 7),
    "GND": (["U101.17"], {"U301": 1.5}, 10),            # the return of +1V0 in the ground planes between U301 and its converter
}
TAP = {"+1V0": "R111.2"}                             # pin of the feedback divider on the rail
WINDOW = {"GND": (38, 22, 68, 58)}


def one(job):
    path, net = job
    bd = B.Board(path)
    src, loads, limit = RAILS[net]
    amps = {}
    for k, a in loads.items():
        q = [k] if "." in k else [f"{p.ref}.{p.name}" for p in bd.bynet[net][1] if p.ref == k]
        amps |= {x: a / len(q) for x in q}
    tap = TAP.get(net)
    if tap:
        amps[tap] = 0.0
    layers = ("L1", "L2", "L3", "L4", "L5", "L6") if net == "GND" else ("L1", "L3", "L4", "L6")
    v, off = drop(bd, net, src, amps, (), layers, WINDOW.get(net))
    if tap and tap in v:
        v = {q: x - v[tap] for q, x in v.items() if q != tap}
    return net, limit, sum(amps.values()), v, off


def main():
    a = B.args(__doc__, more=[("--only", {"default": ""})])
    nets = [n for n in RAILS if not a.only or n in a.only.split(",")]
    rep = B.Report("drop.py", a)
    with ProcessPoolExecutor(4) as ex:
        for net, limit, amp, v, off in ex.map(one, [(a.board, n) for n in nets]):
            for q in off:
                rep.add("load joined to its source", f"{net} {q}", "FAIL", "no copper from the source", 1, "every load")
            if v:
                q = max(v, key=v.get)
                mv = 1e3 * v[q]
                rep.add("drop of a rail", net, "PASS" if mv <= limit else "FAIL", f"{mv:.1f} mV at {q} with {amp:.2f} A, limit {limit:g}", mv / limit, "1 percent")
                if not off:
                    rep.add("load joined to its source", net, "PASS", f"{len(v)} pins")
    return rep.show()


if __name__ == "__main__":
    sys.exit(main())
