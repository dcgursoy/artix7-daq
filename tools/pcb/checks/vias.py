"""Vias, against docs/layout_plan.md sections 4 and 5.

  uv run --with numpy --with shapely python tools/pcb/checks/vias.py [board.psv] [-v] [--final]

Rules: a ground via or plated ground hole within 1.27 mm of every via where a signal changes layer, centre to centre (UG586 page 642),
the vias at the source of each rail, the vias in each thermal pad, and a via of its own for every capacitor pad on a supply or ground.
Exit code 1 when a rule fails."""
import sys
from pathlib import Path
import boardlib as B
from boardlib import collections, math, np, Point, unary_union

GND_MM = 1.27
POWER_HOLE = 0.3                  # section 1: 0.3 mm holes for power
# Vias in the exposed pads, counted as 0.2 mm holes (a 0.3 mm hole counts 1.5, its barrel has 1.5 times the copper).
# Counts are the vias TI draws in the land pattern, which TI calls optional. docs/part_verification/phase3 A_power.md and B_ics.md,
# U402 from SLUS812E Figure 7-12. Realtek gives none for U701, so 9 is an own choice.
THERMAL = {"U101.17": 5, "U102.17": 5, "U103.17": 5, "U104.17": 5, "U402.11": 4, "U501.65": 45, "U502.17": 4, "U503.17": 4, "D101.7": 2, "U701.41": 9}



def controlled():
    """Nets of a 50, 90 or 100 ohm class (rules/classes.txt). Only these need the ground via beside a layer change and
    an unbroken L4 under an L3 track, copper/README.md. Slow and quiet nets have L2, 0.15 mm away, as their reference."""
    out = set()
    for line in (Path(__file__).resolve().parents[1] / "rules" / "classes.txt").read_text(encoding="utf-8").splitlines():
        t = line.split("|")
        if len(t) > 2 and t[1] in ("IMP_SE50", "IMP_P100", "USB_90"):
            out |= set(t[2].split())
    return out


CONTROLLED = controlled()

def signal_vias(bd, rep, cls):
    """a via counts when copper of its net meets it on two layers"""
    g = [(v.x, v.y) for v in bd.vias if v.net == "GND"] + [(p.x, p.y) for p in bd.pads if p.net == "GND" and p.plated]
    g = np.array(g) if g else np.empty((0, 2))
    for v in bd.vias:
        if not v.net or cls.get(v.net) in B.SUPPLY | {"NC"} or v.net not in CONTROLLED:
            continue
        c, tr, pads, _, ar = (Point(v.x, v.y), *bd.bynet[v.net])
        on = {t.layer for t in tr if t.line.distance(c) <= v.d / 2 + t.w / 2} | {a.layer for a in ar if a.geom.distance(c) <= v.d / 2}
        on |= {l for p in pads if p.geom.distance(c) <= v.d / 2 for l in p.layers}
        item = f"{v.net} at {v.x:.2f},{v.y:.2f}"
        if len(on & set(B.layers_of(v))) < 2:
            rep.add("vias that change no layer", item, "NOTE", "copper on " + (" ".join(sorted(on)) or "no layer"))
            continue
        d = float(np.hypot(g[:, 0] - v.x, g[:, 1] - v.y).min()) if len(g) else math.inf
        rep.add("ground via at a layer change", item, "PASS" if d <= GND_MM + 1e-6 else "FAIL", f"{d:.2f} mm", d, "1.27 mm")


def rail_vias(bd, rep):
    pins = B.rail_pins()
    for net, k in B.RAILS.items():
        source, loads = pins[net]
        c = B.near_vias(bd, net, source, loads)
        big = [x for x in c if x[3] >= POWER_HOLE - 0.005]
        n, small = len(big), len(c) - len(big)
        st = "OPEN" if not c else "PASS" if n >= k["vias"] else "FAIL"
        rep.add("vias at the source of a rail", net, st, f"{n} of {k['vias']}" + (f", {small} smaller ones not counted" if small else ""), k["vias"] / max(n, 0.1), "section 4, 0.3 mm holes")


def thermal(bd, rep):
    for pin, need in THERMAL.items():
        pads = bd.pin.get(pin)
        if not pads:
            rep.add("vias in a thermal pad", pin, "OPEN", "not on the board")
            continue
        g = unary_union([p.geom for p in pads])
        v = [x for x in bd.vias if x.net == pads[0].net and g.covers(Point(x.x, x.y))]
        n = sum(x.hole for x in v) / 0.2
        rep.add("vias in a thermal pad", pin, "OPEN" if not v else "PASS" if n >= need - 0.01 else "FAIL", f"{len(v)} vias worth {n:.1f}, need {need}", need / max(n, 0.1), "as 0.2 mm holes")
    f = [p for p in bd.pads if p.ref == "U301" and p.net == "GND"]
    if f:
        x0, y0, x1, y1 = unary_union([p.geom for p in bd.pads if p.ref == "U301"]).bounds
        n = sum(v.net == "GND" and x0 <= v.x <= x1 and y0 <= v.y <= y1 for v in bd.vias)
        rep.add("ground vias under U301", "", "NOTE", f"{n} vias for {len(f)} ground balls")


def own_vias(bd, rep, cls):
    """every capacitor pad that reaches vias over tracks must be able to have one of them alone. Pads that lie in a pour are left out"""
    for net in sorted(n for n in bd.bynet if cls.get(n) in B.SUPPLY or n == "VREF_DDR"):
        tr, pads, vias, areas = bd.bynet[net]
        if not vias or not any(p.ref.startswith("C") for p in pads):
            continue
        reach = {}
        for l in ("L1", "L6"):
            pour = [a.geom for a in areas if a.layer == l]
            for _, ps, vs in B.clusters(bd, net, l, areas=False):
                for p in ps:
                    if p.ref.startswith("C") and vs and not p.plated and not any(g.intersects(p.geom) for g in pour):
                        reach[(p.ref, p.name)] = [(v.x, v.y) for v in vs]
        owner = {}

        def give(c, seen):
            for v in reach[c]:
                if v not in seen:
                    seen.add(v)
                    if v not in owner or give(owner[v], seen):
                        owner[v] = c
                        return True
            return False
        for c in sorted(reach, key=lambda c: len(reach[c])):
            if give(c, set()):
                rep.add("own via for each capacitor pad", "", "PASS", limit="none shared")
            else:
                v = reach[c][0]
                mates = sorted({q[0] for q in reach if v in reach[q]} - {c[0]})
                rep.add("own via for each capacitor pad", f"{c[0]}.{c[1]}", "FAIL", f"{net} via at {v[0]:.2f},{v[1]:.2f} shared with {' '.join(mates[:4])}", 1)


def run(bd, a):
    rep, cls = B.Report("vias.py", a), {r["net"]: r["class"] for r in B.table("net_constraints")}
    signal_vias(bd, rep, cls)
    rail_vias(bd, rep)
    thermal(bd, rep)
    own_vias(bd, rep, cls)
    return rep


def main(argv=None):
    a = B.args(__doc__, argv)
    return run(B.Board(a.board), a).show()


if __name__ == "__main__":
    sys.exit(main())
