"""Numbers of the power block on a merged board (merge.py): input loop of each buck, switch node area, vias, and the voltage drop of
VBUS, +5V0, +1V0 and +1V8 at the currents of docs/power_tree.md section 8.

    uv run --no-project --with numpy --with shapely --with scipy python tools/pcb/route_power/measure_power.py merged.psv

Drop: every layer of a net is a grid of 0.1 mm squares, joined by the via barrels (20 um plating). Copper at 20 C, 1.72e-8 ohm m, so
add 20 percent at 70 C. A ball of U301 that has no via yet gets one 0.2 mm via beside it, which is an assumption until the fanout is in."""
import heapq
import math
import sys
from pathlib import Path
import numpy as np
import shapely
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))
import boardlib as B

RHO, PLATE, H = 1.72e-8, 20e-6, 0.1
THICK = {l: t * 1e-3 for l, t, _ in B.STACK}


def copper(bd, net, layer):
    tr, pads, vias, areas = bd.bynet[net]
    g = [t.line.buffer(t.w / 2) for t in tr if t.layer == layer] + [a.geom for a in areas if a.layer == layer]
    g += [p.geom for p in pads if layer in p.layers] + [Point(v.x, v.y).buffer(v.d / 2) for v in vias]
    return unary_union(g)


def drop(bd, net, source, loads, extra=(), layers=("L1", "L3", "L4", "L6"), window=None):
    """volts lost to each load. source: pins held at 0 V, loads: {pin: A}, extra: virtual vias (x, y, hole), window: only this box"""
    cu = {l: copper(bd, net, l) for l in layers}
    if window:
        cu = {l: g.intersection(shapely.box(*window)) for l, g in cu.items()}
    for x, y, h in extra:
        for l in layers:
            cu[l] = cu[l].union(Point(x, y).buffer(0.225))
    x0, y0, x1, y1 = unary_union(list(cu.values())).bounds
    nx, ny = int((x1 - x0) / H) + 2, int((y1 - y0) / H) + 2
    X, Y = np.meshgrid(x0 + (np.arange(nx) + 0.5) * H, y0 + (np.arange(ny) + 0.5) * H)
    idx, n = {}, 0
    for l in layers:
        m = shapely.contains_xy(cu[l], X, Y)
        a = np.full(m.shape, -1)
        a[m] = n + np.arange(m.sum())
        n += int(m.sum())
        idx[l] = a
    I, J, G = [], [], []
    for l in layers:
        g, a = THICK[l] / RHO, idx[l]
        for p, q in ((a[:, :-1], a[:, 1:]), (a[:-1], a[1:])):
            ok = (p >= 0) & (q >= 0)
            I.append(p[ok]), J.append(q[ok]), G.append(np.full(ok.sum(), g))
    cells = lambda l, geo: idx[l][shapely.contains_xy(geo, X, Y) & (idx[l] >= 0)]

    def near(l, x, y):
        a = idx[l]
        i, j = int((y - y0) / H), int((x - x0) / H)
        return a[max(i, 0), max(j, 0)]
    vias = [(v.x, v.y, v.hole) for v in bd.bynet[net][2]] + list(extra)
    for x, y, h in vias:                                                   # each barrel is joined to the ring of cells round its hole
        for l, k in zip(layers, layers[1:]):
            r = RHO * abs(B.Z[k] - B.Z[l]) * 1e-3 / (math.pi * h * 1e-3 * PLATE)
            a, b = cells(l, Point(x, y).buffer(h / 2 + 0.05)), cells(k, Point(x, y).buffer(h / 2 + 0.05))
            m = min(len(a), len(b))
            if m:
                I.append(a[:m]), J.append(b[:m]), G.append(np.full(m, 1 / r / m))
    for p in bd.bynet[net][1]:                                             # a plated hole joins its layers
        if p.plated:
            for l, k in zip(layers, layers[1:]):
                a, b = cells(l, p.geom), cells(k, p.geom)
                m = min(len(a), len(b))
                I.append(a[:m]), J.append(b[:m]), G.append(np.full(m, 1e2))
    I, J, G = map(np.concatenate, (I, J, G))
    rhs, fixed = np.zeros(n), np.zeros(n, bool)
    pin = lambda q: np.concatenate([cells(next(iter(p.layers)) if len(p.layers) == 1 else "L1", p.geom) for p in bd.pin[q]])
    for q in source:
        fixed[pin(q)] = True
    lc = {}
    for q, amp in loads.items():
        c = pin(q)
        lc[q] = c
        rhs[c] += amp / len(c)
    # keep what hangs together with the source
    from scipy.sparse.csgraph import connected_components
    _, lab = connected_components(coo_matrix((np.ones(len(I)), (I, J)), (n, n)), directed=False)
    live = np.isin(lab, np.unique(lab[fixed]))
    off = [q for q, c in lc.items() if not live[c].any()]
    rhs[~live] = 0
    D = np.zeros(n)
    np.add.at(D, I, G), np.add.at(D, J, G)
    A = coo_matrix((np.concatenate([-G, -G, D]), (np.concatenate([I, J, np.arange(n)]), np.concatenate([J, I, np.arange(n)]))), (n, n)).tocsr()
    f = live & ~fixed
    v = np.zeros(n)
    v[f] = spsolve(A[f][:, f].tocsc(), rhs[f])
    return {q: float(v[c].mean()) for q, c in lc.items() if q not in off}, off


def geodesic(g, a, b, h=0.05):
    """shortest way inside copper g from a to b"""
    x0, y0, x1, y1 = g.bounds
    nx, ny = int((x1 - x0) / h) + 2, int((y1 - y0) / h) + 2
    X, Y = np.meshgrid(x0 + np.arange(nx) * h, y0 + np.arange(ny) * h)
    m = shapely.contains_xy(g, X, Y)
    s, t = [(int(round((p[1] - y0) / h)), int(round((p[0] - x0) / h))) for p in (a, b)]
    dist, prev, q = {s: 0.0}, {}, [(0.0, s)]
    while q:
        d, u = heapq.heappop(q)
        if u == t:
            break
        if d > dist[u]:
            continue
        for di in range(-2, 3):
            for dj in range(-2, 3):
                v = (u[0] + di, u[1] + dj)
                if (di or dj) and 0 <= v[0] < ny and 0 <= v[1] < nx and m[v]:
                    e = d + h * math.hypot(di, dj)
                    if e < dist.get(v, 1e9):
                        dist[v], prev[v] = e, u
                        heapq.heappush(q, (e, v))
    if t not in dist:
        return None
    out = [t]
    while out[-1] != s:
        out.append(prev[out[-1]])
    return [(x0 + j * h, y0 + i * h) for i, j in out[::-1]]


def main():
    bd = B.Board(sys.argv[1])
    p = lambda q: (bd.pin[q][0].x, bd.pin[q][0].y)
    mid = lambda a, b: ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    print("buck  gap C-PVIN  loop on L1 only  loop with the return in L2  SW copper on L1  5V vias  out vias  GND vias within 5 mm")
    for k, r in ((1, "1V0"), (2, "1V8"), (3, "1V35"), (4, "3V3")):
        u, c = f"U10{k}", f"C1{k}1"
        gap = bd.pin[f"{c}.2"][0].geom.distance(bd.pin[f"{u}.11"][0].geom)
        a, b, d, e = p(f"{c}.2"), mid(p(f"{u}.11"), p(f"{u}.12")), mid(p(f"{u}.15"), p(f"{u}.16")), p(f"{c}.1")
        way = geodesic(copper(bd, "GND", "L1"), p(f"{u}.15"), e)
        area = Polygon([a, b, d, *way]).area if way else math.nan
        direct = Polygon([a, b, d, e]).area
        sw = copper(bd, f"SW_{r}", "L1").area
        near = lambda net, q, rad: sum(math.dist((v.x, v.y), p(q)) <= rad for v in bd.bynet[net][2])
        print(f"{u}  {gap:8.3f}  {area:12.2f} mm2  {direct:18.2f} mm2  {sw:16.2f} mm2  {near('+5V0', c + '.2', 4.6):6d}  {near('+' + r, f'L10{k}.2', 3.4):8d}  {near('GND', u + '.17', 5):8d}")
    r, off = drop(bd, "VBUS", ["J101.A4", "J101.A9"], {"U100.5": 3.0})
    print("VBUS at 3.0 A, J101 to U100", {q: f"{1e3 * v:.1f} mV" for q, v in r.items()}, off or "")
    amp = {"U101.11": 0.343, "U102.11": 0.134, "U103.11": 0.352, "U104.11": 1.39, "U106.1": 0.1}
    r, off = drop(bd, "+5V0", ["U100.6"], amp)
    print(f"+5V0 at {sum(amp.values()):.2f} A, U100 to", {q: f"{1e3 * v:.1f} mV" for q, v in r.items()}, "not joined:" if off else "", *off)
    for net, ref, amps, L in (("+1V0", "L101.2", 1.5, 6), ("+1V8", "L102.2", 0.33, 6)):
        balls = [q for q in bd.bynet[net][1] if q.ref == "U301"]
        extra = []
        for q in balls:
            if not any(math.dist((v.x, v.y), (q.x, q.y)) < 0.9 for v in bd.bynet[net][2]):
                extra.append((q.x, q.y, 0.2))
        for what, lay in (("L4 and L6", ("L1", "L3", "L4", "L6")), ("L4 alone", ("L1", "L3", "L4"))):
            r, off = drop(bd, net, [ref], {f"U301.{q.name}": amps / len(balls) for q in balls}, extra, lay)
            if r:
                print(f"{net} at {amps} A, {what}, {len(extra)} assumed vias: " + ", ".join(f"{q.split('.')[1]} {1e3 * v:.1f}" for q, v in r.items()) + " mV", *off)
            else:
                print(net, what, "not joined")


if __name__ == "__main__":
    main()
