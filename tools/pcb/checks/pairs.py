"""Gap, coupling, vias and skew of every differential pair of diff_pairs.csv, against docs/layout_plan.md sections 2 and 5.

  uv run --with numpy --with shapely python tools/pcb/checks/pairs.py [board.psv] [-v] [--final] [--where]

Prints one line per pair: length and vias of each leg, share that runs coupled, smallest gap, length with a wrong gap or width,
uncoupled length and skew. A place is coupled when the gap to the other leg on the same layer is 0.30 mm or less. Pairs without an
impedance (the ADC filters) are measured and not judged. Exit code 1 when a rule fails."""
import sys
import boardlib as B
import delays as D
from boardlib import collections, np, shapely, unary_union, Point

# track and gap of section 2
GEOMETRY = {("100", "L1"): (0.125, 0.20), ("100", "L6"): (0.125, 0.20), ("100", "L3"): (0.135, 0.20),
            ("90", "L1"): (0.14, 0.15), ("90", "L6"): (0.14, 0.15), ("90", "L3"): (0.155, 0.15)}
GAP_MIN = 0.10                    # section 5, JLCPCB's smallest gap
GAP_TOL, WIDTH_TOL = 0.02, 0.01   # own choice, about 3 ohm
RUN_MM = 0.5                      # own choice: a wrong gap or width counts from this length in one stretch, so the corners of a meander do not
OFF_MM = 1.0                      # own choice: total of such stretches that is let through outside breakouts
UNCOUPLED_MM = 5.0                # own choice: per leg and net, both breakouts included. A 0.3 ns edge is about 50 mm long on L1
PIN_MM = 3.0                      # own choice: breakout around the pads of the pair itself (QFN, resistors, connector)


def measure(bd, pair, a, b, zone):
    """a and b are the path sections of the two nets"""
    r = dict(gap=np.inf, off=0.0, uncoupled=0.0, total=0.0, coupled=0.0, spots=[])
    pads = [p for n in (a.net, b.net) for p in bd.bynet[n][1]]
    free = unary_union([zone] + [p.geom.buffer(PIN_MM) for p in pads])
    shapely.prepare(free)
    for me, other in ((a, b), (b, a)):
        s = B.coupling(me.pieces, other.pieces)
        if not s:
            continue
        out = ~shapely.covers(free, shapely.points([x[5] for x in s], [x[6] for x in s]))
        c, run = collections.Counter(), []

        def close():
            if sum(q[0] for q in run) >= RUN_MM:
                c["off"] += sum(q[0] for q in run)
                r["spots"].extend(q[1] for q in run)
            run.clear()
        for (l, d, gap, w, wo, x, y), far in zip(s, out):
            c["total"] += d
            r["gap"] = min(r["gap"], gap)
            if gap <= B.COUPLED_GAP:
                c["coupled"] += d
                g = GEOMETRY.get((pair["impedance_ohm"], l))
                if far and g and (abs(gap - g[1]) > GAP_TOL or abs(w - g[0]) > WIDTH_TOL):
                    run.append((d, (x, y, f"gap {gap:.3f} width {w:.3f} on {l}")))
                else:
                    close()
            else:
                close()
                c["uncoupled"] += d
                if far:
                    r["spots"].append((x, y, "uncoupled"))
        close()
        r["off"], r["uncoupled"] = max(r["off"], c["off"]), max(r["uncoupled"], c["uncoupled"])
        r["total"] += c["total"]
        r["coupled"] += c["coupled"]
    return r


def run(bd, a):
    rep = B.Report("pairs.py", a)
    of, _, pairs = D.legs(bd)
    zone, rows = bd.zones(), []
    for p in pairs:
        P, N = of[p["positive_net"]], of[p["negative_net"]]
        x = next(s for s in P.sections if s.net == p["positive_net"])
        y = next(s for s in N.sections if s.net == p["negative_net"])
        name, judged = p["pair"], bool(p["impedance_ohm"])
        if x.open or y.open:
            rep.add("routed", name, "OPEN", " ".join(s.net for s in (x, y) if s.open))
            rows.append([name, "open"] + [""] * 9)
            continue
        m = measure(bd, p, x, y, zone)
        chain = not (P.open or N.open)
        mm = D.halves_limit(p)[1] and D.halves_limit(p)[1][2] == "mm"
        rows.append([name, "/".join(sorted(set(x.mm) | set(y.mm))), f"{sum(x.mm.values()):.2f}", f"{sum(y.mm.values()):.2f}", str(x.vias), str(y.vias),
                     f"{100 * m['coupled'] / max(m['total'], 1e-9):.0f}%", f"{m['gap']:.3f}" if m["gap"] < 9 else "-", f"{m['off']:.2f}", f"{m['uncoupled']:.2f}",
                     (f"{P.length - N.length:+.2f} mm" if mm else f"{P.ps - N.ps:+.2f} ps") + (" chain" if p["chain"] else "") if chain else "open"])
        if not judged:
            rep.add("no impedance, not judged", name, "NOTE", f"gap {m['gap']:.2f} mm, uncoupled {m['uncoupled']:.1f} mm")
            continue
        rep.add("smallest gap", name, "PASS" if m["gap"] >= GAP_MIN - 0.001 else "FAIL", f"{m['gap']:.3f} mm", -m["gap"], "0.10 mm")
        rep.add("gap and width along the pair", name, "PASS" if m["off"] <= OFF_MM else "FAIL", f"{m['off']:.2f} mm off", m["off"], "section 2, 0.02 and 0.01 mm")
        rep.add("uncoupled length", name, "PASS" if m["uncoupled"] <= UNCOUPLED_MM else "FAIL", f"{m['uncoupled']:.2f} mm", m["uncoupled"], "5 mm per leg")
        rep.add("same number of vias", name, "PASS" if x.vias == y.vias else "FAIL", f"{x.vias} and {y.vias}", abs(x.vias - y.vias), "P = N")
        if a.where:
            last = None
            for X, Y, t in m["spots"]:
                if last is None or t.split()[0] != last[2].split()[0] or abs(X - last[0]) + abs(Y - last[1]) > 0.5:
                    print(f"  {name:12} {t} at {X:.2f},{Y:.2f}")
                last = (X, Y, t)
    D.skew_rules(rep, of, pairs)
    return rep, rows


def main(argv=None):
    a = B.args(__doc__, argv, [("--where", dict(action="store_true", help="print the places with a wrong gap or no coupling"))])
    rep, rows = run(B.Board(a.board), a)
    head = ["pair", "layers", "P_mm", "N_mm", "viasP", "viasN", "coupled", "gap", "off_mm", "uncoup", "P-N"]
    w = [max(len(r[i]) for r in [head] + rows) for i in range(len(head))]
    for r in [head] + rows:
        print("  " + "  ".join(c.ljust(w[i]) if i < 2 else c.rjust(w[i]) for i, c in enumerate(r)))
    return rep.show()


if __name__ == "__main__":
    sys.exit(main())
