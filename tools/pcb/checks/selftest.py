"""Proves the tools on made up boards with known answers (make_test_board.py, make_test_copper.py). Run it after every change of a tool.

  uv run --with numpy --with shapely python tools/pcb/checks/selftest.py

1. On the good board every rule passes, and the delay and length of every net agree with the numbers worked out on paper.
2. Each planted fault is found by the rule that is meant for it, at the right net, and no rule fails that has nothing to do with it.
   merge.py and clear.py get a small legal board of their own, with two copper files. clear.py also has to judge the copper of
   rules/coupon.txt as Altium's DRC did on December 21, 2026, rule by rule.
3. The programs return 0 on the good board, 1 on a fault, and refuse a dump that was cut short."""
import argparse, collections, json, math, os, subprocess, sys, tempfile, time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
import boardlib as B, clear, delays, gaps, make_test_board as M, make_test_copper as MC, merge, pairs, planes, vias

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


# fault of make_test_copper.py -> (rule, start of the text of the finding, part of its value)
COPPER = {
    "short": ("short", "CCLK track L1", "BTN_USER_N"), "clearance": ("clearance", "CCLK track L1", "0.095"), "edge_of_room": ("track width", "QSPI_DQ0", "0.100"),
    "power_gap": ("clearance", "RGMII_TXD0", "ADQ_Clr_Power"), "vref_gap": ("clearance", "VREF_DDR", "ADQ_Clr_VREF"), "clock_gap": ("clearance", "ADC_CLK_P", "ADQ_Clr_ADC_CLK"),
    "analog_gap": ("clearance", "CH1_SJP", "ADQ_Clr_Analog"), "quiet_gap": ("clearance", "FB_1V0", "ADQ_Clr_Quiet"), "reg_out_gap": ("clearance", "PHY_REG_OUT", "ADQ_Clr_REG_OUT"),
    "board_edge": ("copper to board edge", "HDR_IO0", "0.175"), "hole_to_hole": ("hole to hole", "BTN_USER_N", "0.200"), "small_ring": ("annular ring", "HDR_IO0", "0.100"),
    "via_in_pad": ("via in an SMD pad", "GND via", "hole in the pad"), "via_small": ("via size", "GND via", "ADQ_Via_Power"), "wide_track": ("track width", "CCLK", "0.250"),
    "wrong_layer": ("layer of a track", "CCLK", "L3"), "open_net": ("net in one piece", "DDR_DQ0", "U401.E3"), "pad_off_pour": ("net in one piece", "GND", "U501.65"),
    "signal_in_plane": ("layer of a track", "+3V3 pour L5", ""), "bad_net": ("copper files are readable", "block_a", "NO_SUCH_NET"),
    "bad_side": ("copper files are readable", "block_b", "C701"), "unknown_part": ("copper files are readable", "block_b", "C999"), "move_far": ("copper files are readable", "block_b", "8.2 mm"),
}
COPPER_ALSO = {"small_ring": {"via size"}, "bad_side": {"net in one piece"}, "move_far": {"net in one piece"}}


def arg(**k):
    return argparse.Namespace(**{**dict(verbose=False, final=False, quiet=True, where=False, csv=None, layers="L3,L1,L6", only=None, nets=None, area=None), **k})


def copper(folder, fault=None, **k):
    """merge and clear on the small board"""
    b, files = MC.write(Path(folder) / (fault or "legal"), fault)
    rows, bad = merge.merge(str(b), files)
    bd = B.Board(rows)
    return (bd, *clear.run(bd, arg(**k), bad))


def merge_and_clear(tmp):
    err = 0

    def check(name, ok, seen=""):
        nonlocal err
        err += not ok
        print(f"{'ok  ' if ok else 'BAD '} {name:17} {seen}")
    bd, rep, c = copper(tmp)
    n = collections.Counter(i[0] for _, it in rep.rules.values() for i in it if i[0] != "NOTE")
    check("legal copper", set(n) == {"PASS"}, f"{len(c.objs)} objects, every rule passes" if set(n) == {"PASS"} else str(rep.fails()[:3]))
    # merge.py: the moved part, and the pours against numbers worked out on paper
    at = lambda q: next((round(p.x, 4), round(p.y, 4), p.rot, p.src) for p in bd.pads if f"{p.ref}.{p.name}" == q)
    check("moved part", at("C701.1") == (82, 39.5, 90, "block_b") and at("C701.2") == (82, 40.5, 90, "block_b"), f"C701.1 now at {at('C701.1')[:3]}")
    pour = lambda net, lay, b=bd: [a.geom for a in b.areas if a.kind == "pour" and a.net == net and a.layer == lay]
    p33, want = pour("+3V3", "L4"), 20 * 15 - math.pi * 0.5 ** 2                                 # one ground via of 0.60 with 0.20 round it
    check("rail pour", len(p33) == 1 and abs(p33[0].area - want) < 0.02, f"{sum(p.area for p in p33):.2f} mm2, {want:.2f} on paper")
    d = p33[0].distance(pour("GND", "L4")[0])
    check("priority", 0.2 <= d < 0.205, f"ground on L4 stays {d:.4f} from the +3V3 pour that is poured first")
    g1 = pour("GND", "L1")
    line = B.unary_union([t.line for t in bd.tracks if t.net == "QSPI_DQ0" and t.w > 0.12])
    d = min(g.distance(line) for g in g1) - 0.08
    check("50 ohm line", 0.3 <= d < 0.305, f"pour {d:.4f} from QSPI_DQ0 outside the rooms")
    check("dead piece", len(g1) == 1 and g1[0].bounds[3] < 54, f"{len(g1)} piece on L1, the part north of CCLK has no via and is gone")
    l2, l5 = pour("GND", "L2")[0], pour("GND", "L5")[0]
    d = [l2.distance(B.Point(x, y)) - 0.225 for x, y in ((46.3, 42), (60, 25.8))]
    check("room", 0.099 <= d[0] < 0.104 and 0.2 <= d[1] < 0.205, f"antipad {d[0]:.4f} in the room of U301, {d[1]:.4f} outside")
    check("cutout", l2.distance(B.Point(30, 80)) > 1.999 and l5.covers(B.Point(30, 80)), "open on L2 only")
    d = bd.outline.exterior.distance(l5)
    check("pour to the edge", 0.3 <= d < 0.302, f"{d:.4f} mm")
    bd2, _, _ = copper(tmp, "later_pour")
    check("file order", abs(sum(p.area for p in pour("+3V3", "L4", bd2)) - want) < 0.02, "a rail that stands last in the file is still poured first")
    bd2, _, _ = copper(tmp, "dead_piece")
    check("lost outline", not [a for a in bd2.areas if a.owner == "L1_FAR"], "a polygon without a pad or via gives no copper")
    small = lambda f: sum(a.owner == "L6_BIT" for a in copper(tmp, f)[0].areas)
    check("small island", (small("small_island"), small("neck")) == (0, 1), "0.64 by 0.64 mm with a via is under 0.5 mm2 and removed, 0.8 by 0.8 mm stays")
    tail = [a.geom.bounds for a in copper(tmp, "neck")[0].areas if a.owner == "L6_BIT"][0]
    check("narrow neck", tail[2] < 85.45, f"a strip of 0.14 mm beside it is not poured, copper ends at x = {tail[2]:.2f}")
    # clear.py: faults
    assert set(COPPER) | MC.OK == set(MC.FAULTS), set(COPPER) ^ set(MC.FAULTS) ^ MC.OK
    for f in MC.FAULTS:
        _, rep, c = copper(tmp, f)
        seen = [(r, i[2], i[3]) for r, (_, it) in rep.rules.items() for i in it if i[0] in ("FAIL", "OPEN")]
        if f in MC.OK:
            check(f, not seen, "nothing found, as it should" if not seen else str(seen[0]))
            continue
        rule, item, value = COPPER[f]
        hit = [s for s in seen if s[0] == rule and s[1].startswith(item) and value in s[1] + s[2]]
        stray = [s for s in seen if s[0] != rule and s[0] not in COPPER_ALSO.get(f, ())]
        check(f, bool(hit) and not stray, "; ".join(map(" ".join, hit[:1] + stray[:2]))[:170] or "missed")
    # filters
    count = lambda **k: len(copper(tmp, "quiet_gap", **k)[1].fails())
    got = [count(only="block_a"), count(only="block_b"), count(nets="FB_1V0"), count(nets="CCLK"), count(area="15,58,22,62"), count(area="40,40,50,50")]
    check("filters", got == [1, 0, 1, 0, 1, 0], f"--only, --nets and --area let through {got}")
    n = copper(tmp, "open_net")[2].nets["DDR_DQ0"]
    check("islands", n["islands"] == 2 and n["not_joined"] == ["U401.E3"], str({k: n[k] for k in ("islands", "not_joined")}))
    err += coupon(tmp)
    # speed on a full sized board
    rows, _ = M.build(None)
    t = time.time()
    c = clear.run(B.Board(rows), arg())[1]
    t = time.time() - t
    check("speed", t < 10, f"{t:.1f} s for {sum(o.kind in ('track', 'arc') for o in c.objs)} tracks and {len(c.objs)} objects")
    return err


def coupon(tmp):
    """rules/coupon.txt was drawn in Altium and its batch DRC found the FLAG cases. clear.py has to find the same ones by the same rule"""
    text = (gaps.RULES / "coupon.txt").read_text(encoding="utf-8").splitlines()
    case, cases, rows, nets = None, {}, [], set()
    for l in text:
        f = l.split("|")
        if l.startswith("# case"):
            w = l.split()
            case = int(w[2])
            cases[case] = (w[3], w[4], set())
        elif f[0] == "T":
            rows.append(f"track|{f[2]}|{f[1]}||x|{'|'.join(f[3:7])}|{f[7]}|||||")
        elif f[0] == "V":
            rows.append(f"via|L1-L6|{f[1]}||x|{f[2]}|{f[3]}|||{f[4]}|||{f[5]}||")
        if f[0] in "TV":
            nets.add(f[1])
            cases[case][2].add(tuple(round(float(v), 3) for v in f[3:5] if f[0] == "T") or tuple(round(float(v), 3) for v in f[2:4]))
    base = MC.build()[0][:3] + [f"net||{n}" + "|" * 12 for n in sorted(nets)]
    base.append(f"end||||{len(base)}||||||||||")
    b, c = Path(tmp) / "coupon_board.psv", Path(tmp) / "coupon.psv"
    b.write_text("\n".join(base) + "\n", encoding="utf-8")
    c.write_text("\n".join(rows) + "\n", encoding="utf-8")
    _, k = clear.run(B.Board(merge.merge(str(b), [c])[0]), arg())
    kinds = {"ADQ_Edge": "copper to board edge", "HoleToHoleClearance": "hole to hole"}
    found = {d["text"].split(", ")[-1] or "HoleToHoleClearance" for d in k.found if d["status"] == "FAIL"}
    want = {r for s, r, _ in cases.values() if s == "FLAG" and not r.startswith(("ADQ_Pref", "ADQ_Len", "ADQ_DP"))}
    ok = found == want
    print(f"{'ok  ' if ok else 'BAD '} {'coupon':17} {len(found)} rules bite, the same as in Altium's DRC" if ok else f"BAD  coupon: too many {found - want}, missed {want - found}")
    return not ok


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
        err += merge_and_clear(tmp)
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
        b, files = MC.write(Path(tmp) / "cli")
        s, bads = MC.write(Path(tmp) / "cli_bad", "short")
        out = Path(tmp) / "cli.psv"
        codes = [run("merge", files[0], files[1], "-b", str(b), "-o", str(out)).returncode, run("clear", out, "--summary").returncode, run("planes", out).returncode,
                 run("clear", s, "--copper", *map(str, bads), "--json", str(Path(tmp) / "x.json")).returncode, run("clear", s, "--copper", *map(str, bads), "--only", "block_b").returncode]
        n = len(json.loads((Path(tmp) / "x.json").read_text(encoding="utf-8"))["findings"])
        ok = codes == [0, 0, 0, 1, 0] and n == 2
        err += not ok
        print(f"{'ok  ' if ok else 'BAD '} merge.py and clear.py exit codes: merge, clear and planes on legal copper {codes[:3]}, short {codes[3]}, short with --only the other file {codes[4]}, {n} findings in the json")
    print("SELF TEST", "FAILED, %d problems" % err if err else "PASSED")
    return 1 if err else 0


if __name__ == "__main__":
    sys.exit(main())
