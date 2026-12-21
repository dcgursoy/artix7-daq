"""Proves the four tools on made up boards with known answers (make_test_board.py). Run it after every change of a tool.

  uv run --with numpy --with shapely python tools/pcb/checks/selftest.py

1. On the good board every rule passes, and the delay and length of every net agree with the numbers worked out on paper.
2. Each planted fault is found by the rule that is meant for it, at the right net, and no rule fails that has nothing to do with it.
3. The programs return 0 on the good board, 1 on a fault, and refuse a dump that was cut short."""
import argparse, collections, os, subprocess, sys, tempfile
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
import boardlib as B, delays, make_test_board as M, pairs, planes, vias

HERE = Path(__file__).resolve().parent
R = lambda tool, rule, *items: (tool, rule, items)
# fault -> (rules that must fail, with the net named), then rules that may fail as a true consequence
CASES = {
    "dq_late": ([R("delays", "match DDR_BYTE0", "DDR_DQ4")], []),
    "dq_wrong_layer": ([R("delays", "layers of section 5", "DDR_DQ6")], []),
    "dq_three_vias": ([R("delays", "vias per line", "DDR_DM1"), R("delays", "layers of section 5", "DDR_DM1")], ["match DDR_BYTE1"]),
    "ck_early": ([R("delays", "match DDR_CK_TO_DQS", "DDR_DQS0")], []),
    "ca_late": ([R("delays", "match DDR_CA", "DDR_A7")], []),
    "clkout_longest": ([R("delays", "ADC_CLKOUT not the longest", "")], []),
    "txc_long": ([R("delays", "TXC not above the shortest data", "")], []),
    "dqs_halves": ([R("delays", "halves of a pair", "DDR_DQS0"), R("pairs", "halves of a pair", "DDR_DQS0")], ["uncoupled length"]),
    "adc_halves": ([R("delays", "halves of a pair", "ADC_DB6"), R("pairs", "halves of a pair", "ADC_DB6")], ["uncoupled length"]),
    "usb_halves": ([R("delays", "halves of a pair", "USB_D"), R("pairs", "halves of a pair", "USB_D")], []),
    "cclk_long": ([R("delays", "CCLK length", "CCLK")], []),
    "flash_long": ([R("delays", "flash data to CCLK", "QSPI_DQ2")], []),
    "adc_clk_via": ([R("delays", "vias per line", "ADC_CLK_OSC_P > ADC_CLK_P"), R("delays", "layers of section 5", "ADC_CLK_OSC_P > ADC_CLK_P")], ["both halves on one layer"]),
    "narrow_track": ([R("delays", "no 0.10 mm track outside breakouts", "DDR_A9")], []),
    "pair_two_layers": ([R("delays", "both halves on one layer", "ADC_DA6"), R("pairs", "uncoupled length", "ADC_DA6"), R("pairs", "same number of vias", "ADC_DA6")], ["halves of a pair"]),
    "wrong_stack": ([R("delays", "stack is 3313F", ""), R("planes", "stack is 3313F", "")], []),
    "gap_l4": ([R("planes", "L3 tracks over gaps of L4", "DDR_DQS0_P", "DDR_DQ0", "DDR_CK_N")], []),
    "gap_l2_slot": ([R("planes", "L1 tracks over gaps of L2", "ADC_DA0_P", "ADC_DA12_N")], ["DDR3L and LVDS to plane edge"]),
    "l6_over_slot": ([R("planes", "L6 tracks over gaps of L5", "DDR_DQ11", "DDR_DM1")], ["DDR3L and LVDS to plane edge"]),
    "edge_near": ([R("planes", "DDR3L and LVDS to plane edge", "DDR_DQ0")], []),
    "rail_split": ([R("planes", "rail in one piece on L4", "+2V5"), R("planes", "neck of a rail", "+2V5 to U301")], []),
    "rail_neck": ([R("planes", "neck of a rail", "+1V0 to U301")], []),
    "feed_neck": ([R("planes", "neck of a rail", "+1V8 feed on L6")], []),
    "rail_l1_help": ([], []),                                   # not a fault: 5 mm on L4 and 3.5 mm on L1 together carry VBUS
    "island_l2": ([R("planes", "no unconnected copper", "GND")], []),
    "island_l4": ([R("planes", "no unconnected copper", "+3V3")], []),
    "plane_split": ([R("planes", "L2 and L5 ground in one piece", "L5")], []),
    "gnd_via_far": ([R("vias", "ground via at a layer change", "DDR_DQ9 at 99.30")], []),
    "rail_vias": ([R("vias", "vias at the source of a rail", "+3V3")], []),
    "thermal_few": ([R("vias", "vias in a thermal pad", "U503.17")], []),
    "cap_shared": ([R("vias", "own via for each capacitor pad", "C30")], []),
    "cap_shared_sides": ([R("vias", "own via for each capacitor pad", "C30")], []),
    "pair_gap": ([R("pairs", "gap and width along the pair", "ADC_DA12")], ["uncoupled length"]),
    "pair_wide": ([R("pairs", "gap and width along the pair", "ADC_DA12")], []),
    "pair_apart": ([R("pairs", "uncoupled length", "ADC_DA12")], []),
    "pair_close": ([R("pairs", "smallest gap", "ADC_DA12"), R("pairs", "gap and width along the pair", "ADC_DA12")], []),
    "leg_via": ([R("pairs", "same number of vias", "ADC_DA6")], ["halves of a pair", "both halves on one layer"]),
    "dq_open": ([], []),                                        # an open net is reported and is not a failure
}


def arg(**k):
    return argparse.Namespace(**{**dict(verbose=False, final=False, quiet=True, where=False, csv=None, layers="L3,L1,L6"), **k})


def write(fault, folder):
    rows, exp = M.build(fault)
    p = Path(folder) / f"{fault or 'good'}.psv"
    p.write_text("\n".join(rows) + "\n", encoding="utf-8")
    return p, exp


def reports(path):
    bd = B.Board(path)
    d, of = delays.run(bd, arg())
    return {"delays": d, "planes": planes.run(bd, arg()), "vias": vias.run(bd, arg()), "pairs": pairs.run(bd, arg())[0]}, of


def one(job):
    fault, folder = job
    rep, _ = reports(write(fault, folder)[0])
    fails = [(t, r, i, v) for t, x in rep.items() for r, i, v in x.fails()]
    want, also = CASES[fault]
    bad = [f"{t} {r} missed {i}" for t, r, items in want for i in items if not any(f[0] == t and f[1] == r and f[2].startswith(i) for f in fails)]
    known = {(t, r) for t, r, _ in want}
    bad += [f"{t} {r} fails without a reason: {i} {v}" for t, r, i, v in fails if (t, r) not in known and r not in also]
    if fault == "dq_open" and not any(i[2] == "DDR_DQ7" and i[0] == "OPEN" for i in rep["delays"].rules["match DDR_BYTE0"][1]):
        bad.append("DDR_DQ7 is not reported as open")
    return fault, bad, "; ".join(f"{f[0]}: {f[1]}: {f[2]} {f[3]}".strip() for f in fails[:2]) + (f"; and {len(fails) - 2} more" if len(fails) > 2 else "")


def main():
    err = 0
    # the outline that board/outline.pas draws, 100 x 100 mm with 3 mm corners, as the dump writes it
    seg = "".join(f"{x:.5f},{y:.5f},1,{cx},{cy},3,{a},{a + 90};{x2:.5f},{y2:.5f},0,0,0,0,0,0;" for cx, cy, a, x, y, x2, y2 in
                  ((97, 97, 0, 100, 97, 97, 100), (3, 97, 90, 3, 100, 0, 97), (3, 3, 180, 0, 3, 3, 0), (97, 3, 270, 97, 0, 100, 3)))
    area = B.outline_poly(seg).area
    err += abs(area - 9992.27) > 0.05
    print(f"{'ok  ' if abs(area - 9992.27) <= 0.05 else 'BAD '} board outline with round corners {area:.2f} mm2, 9992.27 on paper")
    with tempfile.TemporaryDirectory() as tmp:
        good, exp = write(None, tmp)
        rep, of = reports(good)
        for t, r in rep.items():
            for x in r.fails():
                err += 1
                print("GOOD BOARD FAILS", t, x)
        worst = collections.defaultdict(lambda: (0.0, ""))
        for net, (ps, mm) in exp.items():
            l = of[net]
            kind = "pair" if l.partner else "single"
            for k, d in ((kind + " ps", abs(l.ps - ps)), (kind + " mm", abs(l.length - mm))):
                worst[k] = max(worst[k], (d, net))
        lim = {"single ps": 0.02, "single mm": 0.003, "pair ps": 0.6, "pair mm": 0.003}      # corners of a pair count as single line, 0.6 ps
        for k, (d, net) in sorted(worst.items()):
            ok = d <= lim[k]
            err += not ok
            print(f"{'ok  ' if ok else 'BAD '} {len([n for n in exp if bool(of[n].partner) == k.startswith('pair')])} nets, largest {k} difference {d:.4f} at {net}, limit {lim[k]}")
        sel = [f for f in M.FAULTS if f != "cut_short"]
        assert set(sel) == set(CASES), set(sel) ^ set(CASES)
        with ProcessPoolExecutor(max(1, min(6, (os.cpu_count() or 2) - 2))) as ex:
            for fault, bad, seen in ex.map(one, [(f, tmp) for f in sel]):
                err += len(bad)
                print(f"{'BAD ' if bad else 'ok  '} {fault:17} {seen[:190] or 'nothing fails, as it should'}")
                for b in bad:
                    print("       ", b)
        run = lambda tool, p, *a: subprocess.run([sys.executable, str(HERE / f"{tool}.py"), str(p), *a], capture_output=True, text=True, encoding="utf-8")
        cut = write("cut_short", tmp)[0]
        todo = (("delays", "dq_late"), ("planes", "gap_l4"), ("vias", "rail_vias"), ("pairs", "pair_gap"))
        with ThreadPoolExecutor(6) as ex:
            jobs = {t: [ex.submit(run, t, *a) for a in ((good,), (Path(tmp) / f"{f}.psv",), (cut,), (good, "--final"))] for t, f in todo}
        for tool, fault in todo:
            codes = [j.result().returncode for j in jobs[tool]]
            ok = codes[0] == 0 and codes[1] == 1 and codes[2] == 1 and codes[3] == (1 if tool in ("delays", "pairs") else 0)
            err += not ok
            print(f"{'ok  ' if ok else 'BAD '} {tool}.py exit codes: good {codes[0]}, {fault} {codes[1]}, dump cut short {codes[2]}, good with --final {codes[3]}")
    print("SELF TEST", "FAILED, %d problems" % err if err else "PASSED")
    return 1 if err else 0


if __name__ == "__main__":
    sys.exit(main())
