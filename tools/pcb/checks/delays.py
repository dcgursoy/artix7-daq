"""Delay of every matched net and the match of every group, against docs/layout_plan.md section 5.

  uv run --with numpy --with shapely python tools/pcb/checks/delays.py [board.psv] [-v] [--final] [--csv FILE]

Path: from the pin of one IC to the pin of the other along the centre lines, through the series parts of length_groups.csv, which count
as zero length. Delay = tracks (table PS below) + vias (barrel length between the two layers) + the package delay of the U301 ball.
Rules: match of each group, halves of each pair, CK after DQS, ADC_CLKOUT not the longest, TXC not longer than the shortest data line,
layers and vias, CCLK length, and no 0.10 mm track on an impedance controlled net outside a breakout. An open net is reported and is
not a failure, unless --final is given. Exit code 1 when a rule fails."""
import csv, re, sys
import boardlib as B
from boardlib import collections, math

# Delay in ps per mm by layer and line type, JLC06161H-3313F. Source: dDelay of JLCPCB's impedance calculator on December 21, 2026 for
# the widths of section 2 (single 0.16 and 0.20, pair100 0.125 and 0.135 with 0.20 gap, pair90 0.14 and 0.155 with 0.15 gap), results in
# the layout study. The field solution of the same study gives 5.75 for the 90 ohm pair on L1 and the
# same numbers for the rest within 0.01.
PS = {("L1", "single"): 6.01, ("L1", "pair100"): 5.76, ("L1", "pair90"): 5.74,
      ("L3", "single"): 6.99, ("L3", "pair100"): 7.00, ("L3", "pair90"): 7.00}
PS.update({("L6", k): v for (l, k), v in list(PS.items()) if l == "L1"})
PS.update({(l, k): v for l in ("L2", "L4", "L5") for (m, k), v in list(PS.items()) if m == "L3"})     # not allowed for signals anyway
VIA_PS = 7.0                      # ps per mm of barrel. Own estimate from Dk 4.4, also used by the DDR3L study
BREAKOUT_MM = 3.0                 # own choice: longest piece of L1 at either end of a line that belongs on another layer
NARROW = 0.12                     # a track below this is a breakout track. The narrowest planned width outside is 0.125 mm
STUB_NOTE = 1.0                   # mm, branches longer than this are listed. Section 5 sets no limit

# group -> target, accepted range of (net minus reference) in ps, layers, vias per line (None = free)
GROUPS = {
    "DDR_BYTE0": dict(target=5, lo=-10, hi=10, layers={"L3"}, vias=2),
    "DDR_BYTE1": dict(target=5, lo=-10, hi=10, layers={"L6"}, vias=2),
    "DDR_CA": dict(target=25, lo=-100, hi=50, layers={"L1", "L3", "L6"}),
    "DDR_CK_TO_DQS": dict(window=(50, 1600), target=150),
    "ADC_LVDS": dict(target=30, lo=-100, hi=100, layers={"L1", "L6"}, ref_not_longest=True),
    "RGMII_TX": dict(target=10, lo=-50, hi=50, layers={"L1", "L3"}, ref_not_above_shortest=True),
    "RGMII_RX": dict(target=10, lo=-50, hi=50, layers={"L1", "L3"}),
    "ADC_CLK_CHAIN": dict(halves=True, layers={"L1"}, vias=0),
    "SYSCLK_CHAIN": dict(halves=True),
    "CH1_FILTER": dict(halves=True), "CH2_FILTER": dict(halves=True),
}
# halves of a pair: target and limit, ps or mm
HALVES = [(r"DDR_|.*CLK_CHAIN", 2, 5, "ps"), (r"ADC_D|ADC_CLKOUT|ETH_", 3, 10, "ps"), (r"USB_", 0.5, 1.27, "mm")]
REF_LAYERS = {"DDR_CK": ({"L3"}, 2), "ETH_MDI2": ({"L1", "L6"}, None), "USB_D": ({"L1"}, 0)}     # pairs with a layer of their own in section 5
TWO_LAYERS = {"ETH_MDI2"}         # section 5: changes to L6 at the jack
FLASH = ["QSPI_DQ0", "QSPI_DQ1", "QSPI_DQ2", "QSPI_DQ3"]
FLASH_MM, CCLK_MM = 8.5, 40.0
SHUNT = {"U204"}                  # parts that hang on a line and do not end it


class Leg:
    """one chain of nets from an IC pin to an IC pin"""
    def __init__(s, bd, nets, parts, graphs):
        s.nets, s.name = nets, nets[0] if len(nets) == 1 else nets[0] + " > " + nets[-1]
        s.sections, prev = [], None
        ends = lambda n: [q for q in s.pins(bd, n) if re.match(r"[UYJ]\d", q[0]) and q[0] not in SHUNT]
        for i, n in enumerate(nets):
            e = ends(n)
            if len(nets) == 1:
                refs = sorted({r for r, _ in e})
                a, b = ([q for q in e if q[0] == r] for r in (refs + ["", ""])[:2])
            else:
                a = e if i == 0 else prev
                b = e if i == len(nets) - 1 else [q for q in s.pins(bd, n) if q[0] == parts[i]]
                prev = [q for q in s.pins(bd, nets[i + 1]) if q[0] == parts[i]] if i < len(nets) - 1 else None
            s.sections.append(B.Section(bd, n, set(a or ()), set(b or ()), graphs))
        s.open = any(x.open for x in s.sections)
        s.pieces = [p for x in s.sections for p in x.pieces]
        s.mm = sum((x.mm for x in s.sections), collections.Counter())
        s.via_mm, s.vias = sum(x.via_mm for x in s.sections), sum(x.vias for x in s.sections)
        s.stub, s.length = max(x.stub for x in s.sections), sum(s.mm.values()) + s.via_mm
        s.partner = None

    @staticmethod
    def pins(bd, net):
        return [(p.ref, p.name) for p in bd.bynet[net][1]]

    def time(s, pkg, kind):
        """ps of the leg. kind = pair100, pair90 or single. A piece counts as a pair only where the other leg runs beside it"""
        s.coupled = collections.Counter()
        t = sum(PS[l, "single"] * d for l, d in s.mm.items())
        if s.partner and kind != "single":
            for l, d, gap, *_ in B.coupling(s.pieces, s.partner.pieces):
                if gap <= B.COUPLED_GAP:
                    s.coupled[l] += d
                    t += (PS[l, kind] - PS[l, "single"]) * d
        s.track_ps, s.via_ps = t, s.via_mm * VIA_PS
        ball = [pkg[q] for x in (s.sections[0], s.sections[-1]) for r, q in x.a | x.b if r == "U301" and q in pkg]
        s.pkg_ps = ball[0] if ball else 0.0
        s.ps = s.track_ps + s.via_ps + s.pkg_ps
        return s


def main_layer(leg):
    return max(leg.mm, key=leg.mm.get) if leg.mm else "L1"


def layer_fault(leg, allowed):
    """text when a leg uses a layer outside the allowed set. L1 may be used as a breakout at both ends"""
    bad = []
    for x in leg.sections:
        for i, (l, d) in enumerate(x.runs):
            if l in allowed or d < 0.05:
                continue
            if l == "L1" and i in (0, len(x.runs) - 1) and len(x.runs) > 1 and d <= BREAKOUT_MM:
                continue
            bad.append(f"{d:.1f} mm on {l}")
    return ", ".join(bad)


def legs(bd):
    """all chains of length_groups.csv, diff_pairs.csv and the flash, timed. Returns net -> leg, groups, pair rows"""
    graphs, groups, pairs = {}, B.table("length_groups"), B.table("diff_pairs")
    nxt = {}
    for g in groups:
        for x in filter(None, g["series_parts"].split("; ")):
            a, part, b = x.split(" > ")
            nxt[a] = (part, b)
    nets = {n for g in groups for n in g["reference_net"].split(" + ") + g["members"].split("; ")}
    nets |= {n for p in pairs for n in (p["positive_net"], p["negative_net"])} | set(FLASH) | {"CCLK", "QSPI_CS_N"}
    later, of = {b for _, b in nxt.values()}, {}
    for n in sorted(nets - later):
        chain, parts = [n], []
        while chain[-1] in nxt:
            part, b = nxt[chain[-1]]
            chain.append(b)
            parts.append(part)
        leg = Leg(bd, chain, parts, graphs)
        for c in chain:
            of[c] = leg
    z = {}
    for p in pairs:
        a, b = of[p["positive_net"]], of[p["negative_net"]]
        a.partner, b.partner = b, a
        for l in (a, b):
            z[id(l)] = {"100": "pair100", "90": "pair90"}.get(p["impedance_ohm"], "single")
    pkg = {r["ball"]: (float(r["min_ps"]) + float(r["max_ps"])) / 2 for r in B.table("package_delays") if r["min_ps"]}
    for l in {id(x): x for x in of.values()}.values():
        if not l.open:
            l.time(pkg, z.get(id(l), "single"))
    return of, groups, pairs


def halves_limit(pair):
    name = pair["chain"] or pair["pair"]
    return name, next(((t, a, u) for rx, t, a, u in HALVES if re.match(rx, name)), None)


def grade(v, target, lo, hi):
    return "FAIL" if not lo <= v <= hi else "PASS" if abs(v) <= target else "NEAR"


def skew_rules(rep, of, pairs):
    """halves of each pair, used by pairs.py too. A chain counts once and as a whole"""
    seen = set()
    for p in pairs:
        a, b = of[p["positive_net"]], of[p["negative_net"]]
        name, lim = halves_limit(p)
        if name in seen:
            continue
        seen.add(name)
        if a.open or b.open:
            rep.add("halves of a pair", name, "OPEN")
        elif lim is None:
            rep.add("halves, no limit in section 5", name, "NOTE", f"{a.ps - b.ps:+.1f} ps, {a.length - b.length:+.2f} mm")
        else:
            t, acc, u = lim
            v = a.ps - b.ps if u == "ps" else a.length - b.length
            rep.add("halves of a pair", name, grade(v, t, -acc, acc), f"{v:+.2f} {u}, limit {acc:g}", abs(v) / acc, "2/5, 3/10 ps, 0.5/1.27 mm")


def run(bd, a):
    rep = B.Report("delays.py", a)
    B.stack_rule(bd, rep)
    of, groups, pairs = legs(bd)
    pair_of = {}
    for p in pairs:
        pair_of[p["positive_net"]] = pair_of[p["negative_net"]] = p["pair"]
    for g in groups:
        name, lim = g["group"], GROUPS[g["group"]]
        uniq = lambda ns: list({id(of[n]): of[n] for n in ns}.values())
        ref, mem = uniq(g["reference_net"].split(" + ")), uniq(g["members"].split("; "))
        # the two halves of a pair are compared as one signal
        units = collections.OrderedDict()
        for l in mem:
            units.setdefault(pair_of.get(l.nets[0], l.name), []).append(l)
        if not lim.get("halves"):
            rule, text = f"match {name}", f"{lim.get('target')} / " + ("%d to %d ps" % (lim.get("window") or (lim["lo"], lim["hi"])))
            r_open, val = any(l.open for l in ref), {}
            r = None if r_open else sum(l.ps for l in ref) / len(ref)
            for u, ls in units.items():
                if r_open or any(l.open for l in ls):
                    rep.add(rule, u, "OPEN", "reference open" if r_open else "", limit=text)
                    continue
                val[u] = sum(l.ps for l in ls) / len(ls)
                if "window" in lim:
                    v = r - val[u]
                    lo, hi = lim["window"]
                    rep.add(rule, u, "FAIL" if not lo <= v <= hi else "PASS" if v >= lim["target"] else "NEAR", f"CK {v:+.1f} ps", -v, text)
                else:
                    v = val[u] - r
                    rep.add(rule, u, grade(v, lim["target"], lim["lo"], lim["hi"]), f"{v:+.1f} ps", abs(v), text)
            if val and lim.get("ref_not_longest"):
                m = max(val.values())
                rep.add("ADC_CLKOUT not the longest", "", "PASS" if r < m else "FAIL", f"{r:.1f}, longest data {m:.1f} ps")
            if val and lim.get("ref_not_above_shortest"):
                m = min(val.values())
                rep.add("TXC not above the shortest data", "", "PASS" if r <= m else "FAIL", f"{r:.1f}, shortest data {m:.1f} ps")
        for l in ref + mem:
            if l.open or name == "DDR_CK_TO_DQS":
                continue
            own = REF_LAYERS.get(pair_of.get(l.nets[0]))
            layers, vias = own if own else (lim.get("layers"), lim.get("vias"))
            if layers:
                f = layer_fault(l, layers)
                rep.add("layers of section 5", l.name, "FAIL" if f else "PASS", f, 1, "group table")
            if vias is not None:
                rep.add("vias per line", l.name, "PASS" if l.vias == vias else "FAIL", f"{l.vias}, plan {vias}", 1, "DDR3L bytes and CK 2, ADC_CLK 0")
    skew_rules(rep, of, pairs)
    for p in pairs:
        x, y = of[p["positive_net"]], of[p["negative_net"]]
        if x.open or y.open or not p["impedance_ohm"]:
            continue
        if p["pair"] in REF_LAYERS and p["pair"] != "DDR_CK":
            for l in (x, y):
                f = layer_fault(l, REF_LAYERS[p["pair"]][0])
                rep.add("layers of section 5", l.name, "FAIL" if f else "PASS", f, 1)
        if p["pair"] not in TWO_LAYERS:
            m = {main_layer(x), main_layer(y)}
            f = "legs on " + " and ".join(sorted(m)) if len(m) > 1 else layer_fault(x, m) or layer_fault(y, m)
            rep.add("both halves on one layer", p["pair"], "FAIL" if f else "PASS", f, 1, "breakout on L1 up to 3 mm")
    c = of["CCLK"]
    rep.add("CCLK length", "CCLK", "OPEN" if c.open else "PASS" if c.length < CCLK_MM else "FAIL", "" if c.open else f"{c.length:.1f} mm", limit="under 40 mm")
    for n in FLASH + ["CCLK"]:
        l = of[n]
        if not l.open:
            f = layer_fault(l, {"L1", "L6"})
            rep.add("layers of section 5", l.name, "FAIL" if f else "PASS", f, 1)
        if l is c:
            continue
        if l.open or c.open:
            rep.add("flash data to CCLK", n, "OPEN", limit="8.5 mm")
        else:
            v = l.length - c.length
            rep.add("flash data to CCLK", n, "PASS" if abs(v) <= FLASH_MM else "FAIL", f"{v:+.1f} mm", abs(v), "8.5 mm")
    # breakout width outside the ball fields
    zone, z0 = bd.zones(), {r["net"] for r in B.table("net_constraints") if r["impedance_ohm"]}
    thin = {t.net: [0.0, None] for t in bd.tracks if t.net in z0}
    for t in bd.tracks:
        if t.net in z0 and t.w < NARROW:
            out = t.line.difference(zone)
            if out.length > 0.01:
                c0 = out.interpolate(0.5, normalized=True) if out.geom_type == "LineString" else out.centroid
                thin[t.net] = [thin[t.net][0] + out.length, thin[t.net][1] or f"{t.w:.3f} wide on {t.layer} at {c0.x:.1f},{c0.y:.1f}"]
    for n, (mm, where) in thin.items():
        rep.add("no 0.10 mm track outside breakouts", n, "FAIL" if mm > 0.05 else "PASS", f"{mm:.1f} mm, {where}" if mm > 0.05 else "", mm, "U301 U401 U501 field + 2 mm")
    for l in {id(x): x for x in of.values()}.values():
        fly = l.nets[0].startswith("DDR_") and any(r.startswith("R4") for r, _ in l.pins(bd, l.nets[0]))
        if not l.open and l.stub > STUB_NOTE:
            rep.add("branch past the resistor or ball" if fly else "stubs", l.name, "NOTE", f"{l.stub:.1f} mm", l.stub, "no limit in section 5" if not fly else "fly by tail")
        if not l.open and any(x.pour for x in l.sections):
            rep.add("path through a pour", l.name, "NOTE", "straight line assumed", 0)
    return rep, of


def list_nets(of, path=None):
    head = ["net", "state", "L1_mm", "L3_mm", "L6_mm", "other_mm", "coupled_mm", "vias", "via_mm", "track_ps", "via_ps", "package_ps", "total_ps", "stub_mm"]
    rows = []
    for l in sorted({id(x): x for x in of.values()}.values(), key=lambda x: x.name):
        if l.open:
            rows.append([l.name, "open " + " ".join(x.net for x in l.sections if x.open)] + [""] * 12)
            continue
        m = l.mm
        rows.append([l.name, "ok"] + [f"{m[k]:.2f}" for k in ("L1", "L3", "L6")] + [f"{m['L2'] + m['L4'] + m['L5']:.2f}", f"{sum(l.coupled.values()):.2f}", str(l.vias)]
                    + [f"{v:.2f}" for v in (l.via_mm, l.track_ps, l.via_ps, l.pkg_ps, l.ps, l.stub)])
    if path:
        with open(path, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerows([head] + rows)
        return
    w = [max(len(r[i]) for r in [head] + rows) for i in range(len(head))]
    for r in [head] + rows:
        print("  " + "  ".join(c.ljust(w[i]) if i < 2 else c.rjust(w[i]) for i, c in enumerate(r)))


def main(argv=None):
    a = B.args(__doc__, argv, [("--csv", dict(help="write the table of nets to this file"))])
    rep, of = run(B.Board(a.board), a)
    if a.csv:
        list_nets(of, a.csv)
    if a.verbose:
        list_nets(of)
    return rep.show()


if __name__ == "__main__":
    sys.exit(main())
