"""Automatic part: joins two pieces of a net with the maze router, and gives supply pads and signal vias their vias."""
import math
import numpy as np
import maze, geo
from maze import G, X0, Y0, NX, NY, LAY, cell
from shapely.geometry import Point, Polygon, box

L4 = {k: Polygon(v[0]) for k, v in geo.l4_shapes()}


def mask():
    return np.zeros((3, NY, NX), np.uint8)


def paint_pad(m, p, shrink=0.05):
    b = p.geom.bounds
    j0, i0 = cell(b[0] + shrink, b[1] + shrink)
    j1, i1 = cell(b[2] - shrink, b[3] - shrink)
    q = np.ones((max(j1 - max(j0, 0) + 1, 0), max(i1 - max(i0, 0) + 1, 0)), np.uint8)
    if p.shape == 1:                                       # round pads, not their bounding box
        for j in range(q.shape[0]):
            for i in range(q.shape[1]):
                q[j, i] = math.dist((X0 + (i + max(i0, 0)) * G, Y0 + (j + max(j0, 0)) * G), (p.x, p.y)) < p.w / 2 - shrink
    for li, l in enumerate(LAY):
        if p.layer in (l, "ALL"):
            t = m[li, max(j0, 0):j1 + 1, max(i0, 0):i1 + 1]
            t |= q[:t.shape[0], :t.shape[1]]


def paint_line(m, li, x1, y1, x2, y2):
    n = max(1, int(math.ceil(math.dist((x1, y1), (x2, y2)) / G)))
    for k in range(n + 1):
        j, i = cell(x1 + (x2 - x1) * k / n, y1 + (y2 - y1) * k / n)
        if 0 <= j < NY and 0 <= i < NX:
            m[li, j, i] = 1


class Auto:
    def __init__(s, d):
        s.d = d
        s.fail = []

    def group(s, net, start):
        """everything of the net that hangs together with a pad name or a point (x, y, layer)"""
        d = s.d
        el = [("pad", p, {p.layer} if p.layer != "ALL" else set(LAY), p.geom) for p in d.net_pads.get(net, [])]
        el += [("track", t, {t[1]}, maze.LineString([(t[2], t[3]), (t[4], t[5])]).buffer(t[6] / 2)) for t in d.tr if t[0] == net]
        el += [("via", v, set(LAY), Point(v[1], v[2]).buffer(v[3] / 2)) for v in d.vi if v[0] == net]
        if isinstance(start, str):
            r, n = start.split(".")
            seed = [i for i, e in enumerate(el) if e[0] == "pad" and (e[1].ref, e[1].name) == (r, n)]
        else:
            seed = [i for i, e in enumerate(el) if start[2] in e[2] and e[3].distance(Point(start[:2])) < 1e-3]
        seen, todo = set(seed), list(seed)
        while todo:
            i = todo.pop()
            for k, e in enumerate(el):
                if k not in seen and e[2] & el[i][2] and e[3].distance(el[i][3]) < 1e-4:
                    seen.add(k); todo.append(k)
        m = mask()
        for i in seen:
            kind, o, lays, _ = el[i]
            if kind == "pad":
                paint_pad(m, o)
            elif kind == "track":
                paint_line(m, LAY.index(o[1]), *o[2:6])
            else:
                for li in range(3):
                    paint_line(m, li, o[1], o[2], o[1], o[2])
        return m

    def route(s, net, a, b, w=0.15, layers="L1 L3 L6", cost=(1, 1.2, 1.2), viac=2.0, power=False, margin=6.0, closed=(), wish=0.15, room_w=None, bend=0.3, soft=(), target=None):
        """a and b are pad names or points on copper of the net. closed: boxes (layer, x0, y0, x1, y1). soft: the same with a price"""
        d = s.d
        src = s.group(net, a)
        dst = target if target is not None else s.group(net, b)
        width = {l: (w if not isinstance(w, dict) else w[l]) for l in LAY}
        blk, vb = d.world().masks(net, width, *((0.6, 0.3) if power else (0.45, 0.2)), wish=wish, extra=closed, room_width=room_w)
        ok = layers.split()
        for li, l in enumerate(LAY):
            if l not in ok:
                blk[li][:] = 1
        for m in (src, dst):
            for li in range(3):
                pass
        blk_src = blk & (1 - src)                          # starting copper is never blocked for its own net
        pr = np.zeros_like(blk, np.float32)
        for l, x0, y0, x1, y1, c in soft:
            j0, i0 = cell(x0, y0); j1, i1 = cell(x1, y1)
            for li, q in enumerate(LAY):
                if l in (q, "ALL"):
                    pr[li, max(j0, 0):j1 + 1, max(i0, 0):i1 + 1] += c
        both = np.argwhere((src | dst).any(0))
        k = int(margin / G)
        j0, i0 = np.maximum(both.min(0) - k, 0); j1, i1 = np.minimum(both.max(0) + k, [NY - 1, NX - 1])
        p = maze.astar(blk_src, vb, pr, src, dst & (1 - blk_src), int(i0), int(j0), int(i1), int(j1), np.array([cost[LAY.index(l)] if l in ok else 1e9 for l in LAY], np.float64),
                       bend / G, viac / G if len(ok) > 1 else -1.0, maze.DIRS)
        if not p:
            s.fail.append(f"{net} {a} to {b}")
            print("  NOT ROUTED", net, a, b)
            return None
        runs, vias = maze.simplify(p)
        for l, pts in runs:
            d.line(net, l, width[l], *pts)
        for v in vias:
            d.via(net, *v, power)
        print(f"  {net}: {sum(math.dist(q, r) for _, t in runs for q, r in zip(t, t[1:])):.1f} mm, {len(vias)} vias, {' '.join(l for l, _ in runs)}")
        return runs, vias

    def supply(s, pin, w=0.3, reach=2.5, power=None, within=None, far=None, wish=0.15, n=1):
        """a via of its own for a supply or ground pad, at the end of a short track on the layer of the pad"""
        d = s.d
        r, nm = pin.split(".")
        p = d.pad[(r, nm)]
        room = maze.RB[0] < p.x < maze.RB[2] and maze.RB[1] < p.y < maze.RB[3]
        power = (not room) if power is None else power
        net, li = p.net, LAY.index("L1" if p.layer in ("L1", "ALL") else "L6")
        width = {l: w for l in LAY}
        for _ in range(n):
            blk, vb = d.world().masks(net, width, *((0.6, 0.3) if power else (0.45, 0.2)), wish=wish)
            src = mask(); paint_pad(src, p)
            dst = mask()
            j0, i0 = cell(p.x - reach, p.y - reach); j1, i1 = cell(p.x + reach, p.y + reach)
            free = vb == 0
            if net in L4:
                g = (within or L4[net]).buffer(-0.35)
                jj, ii = np.nonzero(free[max(j0, 0):j1 + 1, max(i0, 0):i1 + 1])
                for j, i in zip(jj + max(j0, 0), ii + max(i0, 0)):
                    if not g.contains(Point(X0 + i * G, Y0 + j * G)):
                        free[j, i] = False
            dst[li][free] = 1
            b2 = blk & (1 - src)
            q = maze.astar(b2, vb, np.zeros_like(blk, np.float32), src, dst & (1 - b2), max(i0, 0), max(j0, 0), min(i1, NX - 1), min(j1, NY - 1),
                           np.array([1.0 if k == li else 1e9 for k in range(3)]), 0.2 / G, -1.0, maze.DIRS)
            if not q and wish > 0.1:
                return s.supply(pin, w, reach, power, within, far, 0.1, n)
            if not q:
                s.fail.append(f"via for {pin}")
                print("  NO VIA for", pin, net)
                return
            runs, _ = maze.simplify(q)
            x, y = X0 + q[-1][2] * G, Y0 + q[-1][1] * G
            for l, pts in runs:
                d.line(net, l, w, *pts)
            d.via(net, x, y, power)

    def ground_vias(s, nets, limit=1.27, skip=lambda x, y: False, keep=(), closed=()):
        """a ground via within the limit of every via of these nets that has none"""
        d = s.d
        done = 0
        for net, x, y, _, _ in list(d.vi):
            if net not in nets or skip(x, y):
                continue
            g = [(v[1], v[2]) for v in d.vi if v[0] == "GND"] + [(p.x, p.y) for p in d.net_pads["GND"] if p.layer == "ALL"] + s.other_gnd()
            if any(math.dist((x, y), q) <= limit - 0.01 for q in g):
                continue
            best = None
            for power, wish in ((True, 0.15), (True, 0.1), (False, 0.1)):
                if not power and not (maze.RB[0] < x < maze.RB[2] and maze.RB[1] < y < maze.RB[3]):
                    continue
                dd, h = (0.6, 0.3) if power else (0.45, 0.2)
                _, vb = d.world().masks("GND", {l: 0.2 for l in LAY}, dd, h, wish=wish, extra=closed)
                j0, i0 = cell(x - limit, y - limit); j1, i1 = cell(x + limit, y + limit)
                for j in range(max(j0, 0), j1 + 1):
                    for i in range(max(i0, 0), i1 + 1):
                        q = (X0 + i * G, Y0 + j * G)
                        if vb[j, i] or math.dist(q, (x, y)) > limit - 0.02 or any(math.dist(q, k) < dd / 2 + 0.33 for k in keep):
                            continue
                        if not power and not (maze.RB[0] + .23 < q[0] < maze.RB[2] - .23 and maze.RB[1] + .23 < q[1] < maze.RB[3] - .23):
                            continue
                        # prefer places that serve several signal vias, then the nearest
                        c = -sum(math.dist(q, (v[1], v[2])) <= limit - 0.02 for v in d.vi if v[0] in nets) + 0.3 * math.dist(q, (x, y))
                        if best is None or c < best[0]:
                            best = (c, q, power)
                if best:
                    break
            if best:
                d.via("GND", *best[1], best[2]); done += 1
            else:
                s.fail.append(f"ground via near {net} {x:.2f},{y:.2f}")
                print(f"  no place for a ground via near {net} {x:.2f},{y:.2f}")
        print("  ground vias added:", done)

    def other_gnd(s):
        if not hasattr(s, "_g"):
            s._g = [(float(r[5]), float(r[6])) for f in s.d.others for r in geo.read_psv(f) if r[0] == "via" and r[2] == "GND"]
        return s._g
