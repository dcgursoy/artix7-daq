"""Return paths and supply shapes, against docs/layout_plan.md section 4. Works on the poured copper, so repour before the dump.

  uv run --with numpy --with shapely python tools/pcb/checks/planes.py [board.psv] [--layers L3,L1,L6] [-v] [--final]

Rules: no signal track over a gap of a plane it needs (L3 needs L2 and L4, L1 needs L2, L6 needs L5, only L3 unless --layers asks for
more), DDR3L and LVDS tracks 0.76 mm from the edges of their reference plane outside breakouts, L2 and L5 in one piece, every rail in
one piece on L4, the narrowest neck of each rail, and no poured piece without a connection. Exit code 1 when a rule fails."""
import sys
import boardlib as B
import vias as V, gaps
from boardlib import math, np, shapely, box, LineString, Point, Polygon, STRtree, unary_union

NEEDS = {"L3": ["L2", "L4"], "L1": ["L2"], "L6": ["L5"]}
REFERENCE = {"L3": "L2", "L1": "L2", "L6": "L5"}
ANTIPAD = 0.35                    # mm of plane clearance round a via pad or hole that still counts as its antipad. More where rules.txt asks
                                  # for more, for example round a via of VREF_DDR
EDGE_MM = 0.76                    # UG586 page 644 item 8, 30 mil from plane and void edges except in the breakout. Via antipads are left out
EDGE_CLASSES = {"DDR_DQ", "DDR_CA", "DDR_DIFF", "ADC_LVDS"}
TOL = 0.05                        # mm of centre line over a gap that is let through
SLIVER = 0.05                     # mm2, smaller pieces are ignored
OPEN_L2 = {"U502", "U503"}        # section 4: L2 is open under these pins on purpose
CORNER = 0.21                     # a disc of the neck's width leaves this share of it uncovered in a square corner, a via there still counts
HALF = 0.5                        # share of a part's vias that must be reached, so that a finger to one ball does not set the neck


def polys(g):
    return [p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and p.area > 0]


class Plane:
    rules, wide = None, {}

    @classmethod
    def antipad(c, net):
        if net not in c.wide:
            c.rules = c.rules or gaps.Rules()
            pour, via = gaps.Obj("pour", "GND", 2, None, 0), gaps.Obj("via", net, 63, None, 0)
            c.wide[net] = max(ANTIPAD, c.rules.gap(pour, via)[1] + 0.15)
        return c.wide[net]

    def __init__(s, bd, layer):
        s.layer = layer
        by = {}
        for a in bd.areas:
            if a.layer == layer:
                by.setdefault(a.net, []).append(a.geom)
        for t in bd.tracks:
            if t.layer == layer and t.pour:
                by.setdefault(t.net, []).append(t.line.buffer(t.w / 2))
        s.nets = {n: unary_union(g) for n, g in by.items()}
        s.empty = not s.nets
        if s.empty:
            return
        s.copper = [(n, p) for n, g in s.nets.items() for p in polys(g)]
        s.all = unary_union([p for _, p in s.copper])
        d = [Point(v.x, v.y).buffer(v.d / 2 + s.antipad(v.net), 8) for v in bd.vias if layer in B.layers_of(v)]
        d += [p.geom.buffer(s.antipad(p.net), 4) for p in bd.pads if p.hole > 0]
        s.discs = unary_union(d).buffer(0.25, 4).buffer(-0.25, 4) if d else Polygon()      # closes the webs between neighbours
        frame = bd.outline if bd.outline is not None and not bd.outline.is_empty else box(*s.all.bounds)
        hole, gap = [], []
        for v in polys(frame.difference(s.all)):
            (hole if v.difference(s.discs).area <= max(0.01, 0.02 * v.area) else gap).append(v)
        s.gaps = unary_union(gap)
        s.filled = unary_union([s.all] + hole)                 # the plane with its antipads closed
        s.tree = STRtree([p for _, p in s.copper])

    def crossings(s, line):
        """parts of a line over a gap: (length, x, y, text). An antipad the line only grazes is not one"""
        out = []
        rest = line.difference(s.all)
        for g in getattr(rest, "geoms", [rest]):
            if g.is_empty or g.length <= TOL:
                continue
            touch = {int(i) for i in s.tree.query(g, predicate="dwithin", distance=0.001)}
            off = g.difference(s.discs).length
            if len(touch) < 2 and off <= TOL:
                continue
            m = g.interpolate(0.5, normalized=True)
            names = sorted({s.copper[i][0] or "no net" for i in touch})
            what = f"between {' and '.join(names)}" if len(touch) > 1 else "with no copper"
            out.append((g.length, m.x, m.y, what))
        return out


def gap_rules(bd, rep, planes, layers):
    cls = {r["net"]: r["class"] for r in B.table("net_constraints")}
    amp = {p.net for p in bd.pads if p.ref in OPEN_L2}
    by = {}
    for t in bd.tracks:
        if not t.pour and t.net and t.layer in layers and t.net in V.CONTROLLED:   # 50, 90 and 100 ohm lines only, see vias.controlled
            by.setdefault((t.net, t.layer), []).append(t.line)
    for l in layers:
        for pl in NEEDS[l]:
            rule = f"{l} tracks over gaps of {pl}"
            if planes[pl].empty:
                rep.add(rule, pl, "OPEN", "no copper poured yet")
                continue
            for (net, lay), lines in sorted(by.items()):
                if lay != l or cls.get(net) == "GND" or (l != "L3" and cls.get(net) in B.SUPPLY | {"SW_NODE"}):
                    continue
                c = planes[pl].crossings(unary_union(lines))
                soft = l == "L1" and net in amp and cls.get(net) == "ANALOG"
                if not c:
                    rep.add(rule, net, "PASS", limit="section 4, 0 crossings")
                for d, x, y, what in c:
                    rep.add(rule, net, "NOTE" if soft else "FAIL", f"{d:.2f} mm at {x:.1f},{y:.1f} {what}" + (", opening under the amplifier" if soft else ""), d)
    # distance to the plane edge
    zone = bd.zones()
    for l, pl in REFERENCE.items():
        if planes[pl].empty:
            continue
        edge = planes[pl].filled.boundary
        shapely.prepare(edge)
        worst = {}
        for t in bd.tracks:
            if t.layer != l or t.pour or cls.get(t.net) not in EDGE_CLASSES:
                continue
            out = t.line.difference(zone)
            if out.is_empty or out.length < 0.01:
                continue
            d = out.distance(edge) - t.w / 2 if planes[pl].filled.intersects(out) else -1.0
            if d < worst.get(t.net, (9e9,))[0]:
                p = shapely.shortest_line(out, edge).coords[0]
                worst[t.net] = (d, p)
        for n, (d, p) in worst.items():
            rep.add("DDR3L and LVDS to plane edge", n, "PASS" if d >= EDGE_MM - 1e-3 else "FAIL", f"{d:.2f} mm from {pl} edge at {p[0]:.1f},{p[1]:.1f}", -d, "0.76 mm, UG586 p.644")


def contacts(bd, piece, net, layer):
    """what ties a piece of copper to the rest of its net"""
    tr, pads, vias, _ = bd.bynet[net]
    n = sum(layer in B.layers_of(v) and piece.distance(Point(v.x, v.y)) <= v.d / 2 for v in vias)
    n += sum(layer in p.layers and p.geom.distance(piece) <= B.EPS for p in pads)
    return n + sum(t.layer == layer and not t.pour and t.line.distance(piece) <= t.w / 2 for t in tr)


def neck(shape, src, dst):
    """widest strip that still joins a source contact to half of the contacts of the load, mm. 0 when they are not joined"""
    def ok(w):
        core = shape.buffer(-w / 2, 8) if w else shape
        for p in polys(core):
            q = p.buffer(w / 2 + 0.005, 8) if w else p
            hit = lambda c: q.distance(Point(c[0], c[1])) <= c[2] + CORNER * w
            if any(map(hit, src)) and sum(map(hit, dst)) >= max(1, math.ceil(HALF * len(dst))):
                return True
        return False
    if not ok(0):
        return 0.0
    lo, hi = 0.0, 40.0
    while hi - lo > 0.02:
        m = (lo + hi) / 2
        lo, hi = (m, hi) if ok(m) else (lo, m)
    return lo


def rail_shape(bd, planes, net, layer):
    """copper of a rail on a layer with its antipads closed, as far as the drawn polygon goes"""
    cu = unary_union([a.geom for a in bd.bynet[net][3] if a.layer == layer] + [t.line.buffer(t.w / 2) for t in bd.bynet[net][0] if t.layer == layer])
    if cu.is_empty:
        return cu
    drawn = unary_union([g for _, n, l, _, g in bd.polys if n == net and l == layer] + [p.convex_hull for p in polys(cu)] * (not any(n == net and l == layer for _, n, l, _, _ in bd.polys)))
    pl = planes.get(layer)
    if pl is None or pl.empty:
        return cu
    # the ground fill of an outer layer pours last and creeps into the via holes of a rail, so only the ground areas drawn on purpose count
    local = unary_union([g for name, n, l, _, g in bd.polys if n == "GND" and l == layer and name != f"{layer}_GND"])
    fill = layer in ("L1", "L3", "L6")
    others = unary_union([g.intersection(local) if n == "GND" and fill else g for n, g in pl.nets.items() if n != net]).buffer(0.1)
    return unary_union([cu, pl.discs.intersection(drawn).difference(others)]).buffer(0.001)


def on_layer(bd, net, layer, c):
    """does the via or hole c meet copper of the rail on that layer"""
    p = Point(c[0], c[1])
    return any(a.layer == layer and a.geom.distance(p) <= c[2] for a in bd.bynet[net][3]) \
        or any(t.layer == layer and t.line.distance(p) <= c[2] + t.w / 2 for t in bd.bynet[net][0])


def feed_over(bd, net, src, layer, avoid):
    """vias reached from the source vias over tracks and pours of another layer"""
    out = []
    for _, _, vias in B.clusters(bd, net, layer):
        xy = {(v.x, v.y) for v in vias}
        if xy & {(c[0], c[1]) for c in src}:
            out += [(v.x, v.y, v.d / 2, v.hole) for v in vias if (v.x, v.y) not in {(c[0], c[1]) for c in src} and on_layer(bd, net, avoid, (v.x, v.y, v.d / 2))]
    return out


def rail_rules(bd, rep, planes):
    pins = B.rail_pins()
    for net, k in B.RAILS.items():
        pieces = [p for p in polys(rail_shape(bd, planes, net, "L4")) if p.area > SLIVER]
        live = [p for p in pieces if contacts(bd, p, net, "L4")]
        rule = "rail in one piece on L4"
        if not live:
            rep.add(rule, net, "OPEN", "copper on L4 without a via" if pieces else "no copper on L4")
            continue
        rep.add(rule, net, "PASS" if len(live) == 1 else "FAIL", f"{len(live)} connected pieces of {', '.join(f'{p.area:.0f}' for p in live)} mm2", len(live), "1 piece")
        source, loads = pins[net]
        src = B.near_vias(bd, net, source, loads)
        l4 = [c for c in src if on_layer(bd, net, "L4", c)]
        text = "section 4 per rail"
        if "feed" in k:
            lay, need = k["feed"]
            far = feed_over(bd, net, src, lay, "L4") if not l4 else []
            if far:
                w = neck(rail_shape(bd, planes, net, lay), src, far)
                rep.add("neck of a rail", f"{net} feed on {lay}", "PASS" if w >= need - 0.02 else "FAIL", f"{w:.2f} mm, plan {need}", need / max(w, 0.01), text)
            l4 = l4 or far
        shape = unary_union(pieces)
        for part in k["loads"]:
            lp = [p for p in loads if p.startswith(part + ".")]
            dst = [c for c in B.near_vias(bd, net, lp, source, reach=4.0) if on_layer(bd, net, "L4", c)]
            item = f"{net} to {part}"
            if not l4 or not dst:
                rep.add("neck of a rail", item, "OPEN", "no via at the " + ("source" if not l4 else "load"))
                continue
            want = k.get("per", {}).get(part, k["neck"])
            w, how = neck(shape, l4, dst), ""
            if w < want and "also" in k:
                one = rail_shape(bd, planes, net, k["also"])
                a = [(p.x, p.y, 0.05) for q in source for p in bd.pin.get(q, [])]
                b = [(p.x, p.y, 0.05) for q in lp for p in bd.pin.get(q, [])]
                w1 = neck(one, a, b) if a and b else 0.0
                w, how = w + w1, f" (L4 {w:.2f} and {k['also']} {w1:.2f})"
            rep.add("neck of a rail", item, "PASS" if w >= want - 0.02 else "FAIL", f"{w:.2f} mm, plan {want:g}{how}", want / max(w, 0.01), text)


def piece_rules(bd, rep, planes):
    for l in ("L2", "L5"):
        g = planes[l].nets.get("GND") if not planes[l].empty else None
        if g is None:
            rep.add("L2 and L5 ground in one piece", l, "OPEN", "no copper poured yet")
            continue
        live = [p for p in polys(g) if p.area > SLIVER and contacts(bd, p, "GND", l)]
        rep.add("L2 and L5 ground in one piece", l, "PASS" if len(live) == 1 else "FAIL", f"{len(live)} connected pieces", len(live), "section 4, no splits")
    by = {}
    for a in bd.areas:
        if a.kind == "pour" or not a.owner:                    # copper drawn inside a footprint belongs to its pads
            by.setdefault((a.net, a.layer), []).append(a.geom)
    for (net, l), gs in sorted(by.items()):
        for p in polys(unary_union(gs)):                       # overlapping pours of one net are one piece
            ok, c = net and contacts(bd, p, net, l), p.representative_point()
            rep.add("no unconnected copper", net or "no net", "PASS" if ok else "FAIL", "" if ok else f"{p.area:.2f} mm2 on {l} at {c.x:.1f},{c.y:.1f}", p.area, "every piece tied in")
    for name, net, lay, poured, g in bd.polys:
        if not poured and lay in B.CU:
            rep.add("polygons poured", name or net, "NOTE", f"{net} on {lay} is not poured, so nothing was checked on it")


def run(bd, a):
    rep = B.Report("planes.py", a)
    B.stack_rule(bd, rep)
    planes = {l: Plane(bd, l) for l in ("L1", "L2", "L4", "L5", "L6")}
    gap_rules(bd, rep, planes, [x.strip().upper() for x in a.layers.split(",")])
    piece_rules(bd, rep, planes)
    rail_rules(bd, rep, planes)
    return rep


def main(argv=None):
    a = B.args(__doc__, argv, [("--layers", dict(default="L3", help="track layers to test for gaps, default L3"))])
    return run(B.Board(a.board), a).show()


if __name__ == "__main__":
    sys.exit(main())
