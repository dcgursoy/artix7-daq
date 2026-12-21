"""Rule aware maze router for single nets. 0.05 mm grid, L1 L3 L6, 45 degree steps, bends and vias cost extra.
The clearance of every obstacle comes from tools/pcb/rules through checks/gaps.py, never below WISH outside the ball fields."""
import math, sys, collections
import numpy as np
import numba as nb
import geo
import boardlib as B, gaps
from shapely.geometry import Point, LineString

G = 0.05
X0, Y0, X1, Y1 = 44.0, 17.0, 99.6, 63.0
NX, NY = int(round((X1 - X0) / G)) + 1, int(round((Y1 - Y0) / G)) + 1
LAY = ["L1", "L3", "L6"]
BITS = {"L1": 1, "L3": 4, "L6": 32}
ROOM = "ADQ_RM_U301"
WISH, WISH_ROOM = 0.15, 0.10
R = gaps.Rules()
RB = R.rooms[ROOM]
DIRS = np.array([[1, 0], [1, 1], [0, 1], [-1, 1], [-1, 0], [-1, -1], [0, -1], [1, -1]], np.int32)


@nb.njit(cache=True)
def capsule(m, x1, y1, x2, y2, r, X0, Y0, G):
    ny, nx = m.shape
    i0, i1 = max(0, int((min(x1, x2) - r - X0) / G) - 1), min(nx - 1, int((max(x1, x2) + r - X0) / G) + 2)
    j0, j1 = max(0, int((min(y1, y2) - r - Y0) / G) - 1), min(ny - 1, int((max(y1, y2) + r - Y0) / G) + 2)
    dx, dy = x2 - x1, y2 - y1
    L2 = dx * dx + dy * dy
    for j in range(j0, j1 + 1):
        y = Y0 + j * G
        for i in range(i0, i1 + 1):
            x = X0 + i * G
            t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / L2))
            a, b = x - x1 - t * dx, y - y1 - t * dy
            if a * a + b * b < r * r - 1e-9:
                m[j, i] = 1


@nb.njit(cache=True)
def rect(m, x1, y1, x2, y2, r, X0, Y0, G):
    ny, nx = m.shape
    i0, i1 = max(0, int((x1 - r - X0) / G) - 1), min(nx - 1, int((x2 + r - X0) / G) + 2)
    j0, j1 = max(0, int((y1 - r - Y0) / G) - 1), min(ny - 1, int((y2 + r - Y0) / G) + 2)
    for j in range(j0, j1 + 1):
        y = Y0 + j * G
        b = max(y1 - y, 0.0, y - y2)
        for i in range(i0, i1 + 1):
            x = X0 + i * G
            a = max(x1 - x, 0.0, x - x2)
            if a * a + b * b < r * r - 1e-9 or (a == 0 and b == 0):
                m[j, i] = 1


@nb.njit(cache=True)
def astar(blk, vblk, cost, src, dst, i0, j0, i1, j1, lf, bend, viac, DIRS):
    """blk[3,ny,nx], src and dst are masks of the same shape. State = layer, cell, direction (8 = just arrived by via or start)"""
    ny, nx = j1 - j0 + 1, i1 - i0 + 1
    N = 3 * ny * nx * 9
    INF = 1e30
    g = np.full(N, INF, np.float32)
    par = np.full(N, -1, np.int32)
    done = np.zeros(N, np.uint8)
    cap = 1 << 20
    hk, hv, hn = np.empty(cap, np.float32), np.empty(cap, np.int32), 0
    for l in range(3):
        for j in range(j0, j1 + 1):
            for i in range(i0, i1 + 1):
                if src[l, j, i]:
                    s = ((l * ny + j - j0) * nx + i - i0) * 9 + 8
                    g[s] = 0
                    if hn < cap:
                        k = hn
                        hn += 1
                        hk[k], hv[k] = 0.0, s
    # all zero keys, already a heap
    end = -1
    while hn:
        key, s = hk[0], hv[0]
        hn -= 1
        lk, lv = hk[hn], hv[hn]
        k = 0
        while True:
            c = 2 * k + 1
            if c >= hn:
                break
            if c + 1 < hn and hk[c + 1] < hk[c]:
                c += 1
            if hk[c] < lk:
                hk[k], hv[k] = hk[c], hv[c]
                k = c
            else:
                break
        hk[k], hv[k] = lk, lv
        if done[s]:
            continue
        done[s] = 1
        d = s % 9
        c = s // 9
        i = c % nx + i0
        c //= nx
        j = c % ny + j0
        l = c // ny
        if dst[l, j, i]:
            end = s
            break
        gs = g[s]
        for e in range(8 + 3):
            if e < 8:
                if d < 8:
                    t = (e - d) % 8
                    if t > 4:
                        t = 8 - t
                    if t > 1 and not (t == 2 and bend < 0):
                        continue
                    bc = abs(bend) * t
                else:
                    bc = 0.0
                a, b = i + DIRS[e, 0], j + DIRS[e, 1]
                if a < i0 or a > i1 or b < j0 or b > j1 or blk[l, b, a]:
                    continue
                ng = gs + (1.0 if e % 2 == 0 else 1.41421356) * lf[l] * (1.0 + cost[l, b, a]) + bc
                ns = ((l * ny + b - j0) * nx + a - i0) * 9 + e
            else:
                l2 = e - 8
                if l2 == l or viac <= 0 or vblk[j, i] or lf[l2] >= 1e6 or blk[l2, j, i]:
                    continue
                ng = gs + viac
                ns = ((l2 * ny + j - j0) * nx + i - i0) * 9 + 8
            if ng < g[ns] - 1e-4 and not done[ns]:
                g[ns] = ng
                par[ns] = s
                if hn >= cap - 1:
                    cap *= 2
                    hk2, hv2 = np.empty(cap, np.float32), np.empty(cap, np.int32)
                    hk2[:hn], hv2[:hn] = hk[:hn], hv[:hn]
                    hk, hv = hk2, hv2
                k = hn
                hn += 1
                while k:
                    p = (k - 1) // 2
                    if hk[p] <= ng:
                        break
                    hk[k], hv[k] = hk[p], hv[p]
                    k = p
                hk[k], hv[k] = ng, ns
    out = [(0, 0, 0)]
    out.pop()
    while end >= 0:
        c = end // 9
        i = c % nx + i0
        c //= nx
        out.append((c // ny, c % ny + j0, i))
        end = par[end]
    return out[::-1]


class World:
    """all copper that is not a pour. shapes: ('r',x0,y0,x1,y1) rectangle or ('s',x1,y1,x2,y2,r) capsule"""
    def __init__(s, bd):
        s.items = []                      # (gaps.Obj, shape, hole or 0)
        s.pads = bd["pads"]
        for p in bd["pads"]:
            bits = 63 if p.layer == "ALL" else BITS[p.layer]
            o = gaps.Obj("pad", p.net, bits, p.geom, 0.0, "", p.ref, p.name, p.x, p.y, min(p.w, p.h), p.hole)
            q = p.rot % 180
            if p.shape == 1 and abs(p.w - p.h) < 1e-3:
                sh = ("s", p.x, p.y, p.x, p.y, p.w / 2)
            else:
                b = p.geom.bounds
                sh = ("r", *b)
            s._add(o, sh, p.hole)

    def _add(s, o, sh, hole=0.0):
        x0, y0, x1, y1 = (sh[1], sh[2], sh[3], sh[4]) if sh[0] == "r" else (min(sh[1], sh[3]) - sh[5], min(sh[2], sh[4]) - sh[5], max(sh[1], sh[3]) + sh[5], max(sh[2], sh[4]) + sh[5])
        o.rooms = frozenset(n for n, (a, b, c, d) in R.rooms.items() if x0 >= a - 1e-6 and y0 >= b - 1e-6 and x1 <= c + 1e-6 and y1 <= d + 1e-6)
        s.items.append((o, sh, hole))

    def track(s, net, lay, x1, y1, x2, y2, w):
        s._add(gaps.Obj("track", net, BITS[lay], LineString([(x1, y1), (x2, y2)]), w / 2, layer=lay), ("s", x1, y1, x2, y2, w / 2))

    def via(s, net, x, y, d, hole):
        s._add(gaps.Obj("via", net, 63, Point(x, y), d / 2, x=x, y=y, w=d, hole=hole), ("s", x, y, x, y, d / 2), hole)

    def area(s, net, lay, x0, y0, x1, y1):
        """a box that other nets keep out of, stands for a pour"""
        s._add(gaps.Obj("pour", net, BITS[lay], B.box(x0, y0, x1, y1), 0.0, layer=lay), ("r", x0, y0, x1, y1))

    def need(s, me, me_room, o, wish, wish_room):
        a = max(R.gap(me, o)[1], wish) if wish is not None else R.gap(me, o)[1]
        b = max(R.gap(me_room, o)[1], wish_room)
        return a, b

    def masks(s, net, width, vd=0.45, vh=0.2, wish=WISH, wish_room=WISH_ROOM, extra=(), via_layers=("L1", "L3", "L6"), room_width=None):
        """blocked cells for the centre line of a track per layer, and for a via"""
        blk = np.zeros((3, NY, NX), np.uint8)
        vb = np.zeros((NY, NX), np.uint8)
        room = np.zeros((NY, NX), np.uint8)
        i0, i1 = math.ceil((RB[0] - X0) / G), math.floor((RB[2] - X0) / G)
        j0, j1 = math.ceil((RB[1] - Y0) / G), math.floor((RB[3] - Y0) / G)
        room[max(j0, 0):j1 + 1, max(i0, 0):i1 + 1] = 1
        inr = room.astype(bool)
        P = Point(0, 0)
        for li, l in enumerate(LAY):
            hw = width[l] / 2
            hr = (room_width or width[l]) / 2
            a, b = np.zeros((NY, NX), np.uint8), np.zeros((NY, NX), np.uint8)
            me, mr = gaps.Obj("track", net, BITS[l], P, hw, layer=l), gaps.Obj("track", net, BITS[l], P, hw, layer=l)
            mr.rooms = frozenset([ROOM])
            for o, sh, hole in s.items:
                if o.net == net and net or not o.bits & BITS[l]:
                    continue
                na, nr = s.need(me, mr, o, wish, wish_room)
                (rect if sh[0] == "r" else capsule)(a, *sh[1:5], (sh[5] if sh[0] == "s" else 0) + na + hw, X0, Y0, G)
                (rect if sh[0] == "r" else capsule)(b, *sh[1:5], (sh[5] if sh[0] == "s" else 0) + nr + hr, X0, Y0, G)
            blk[li] = np.where(inr, b, a)
        me, mr = gaps.Obj("via", net, 63, P, vd / 2, w=vd, hole=vh), gaps.Obj("via", net, 63, P, vd / 2, w=vd, hole=vh)
        mr.rooms = frozenset([ROOM])
        a, b = np.zeros((NY, NX), np.uint8), np.zeros((NY, NX), np.uint8)
        for o, sh, hole in s.items:
            base = sh[5] if sh[0] == "s" else 0.0
            f = rect if sh[0] == "r" else capsule
            if not (o.net == net and net):
                na, nr = s.need(me, mr, o, wish, wish_room)
                f(a, *sh[1:5], base + na + vd / 2, X0, Y0, G)
                f(b, *sh[1:5], base + nr + vd / 2, X0, Y0, G)
            if hole:                                       # hole to hole, also on one net
                x, y = (sh[1] + sh[3]) / 2, (sh[2] + sh[4]) / 2
                for m in (a, b):
                    capsule(m, x, y, x, y, hole / 2 + vh / 2 + 0.255, X0, Y0, G)
            elif o.kind == "pad":                          # no via hole in the mask opening of an SMD pad
                for m in (a, b):
                    f(m, *sh[1:5], base + 0.055 + vh / 2, X0, Y0, G)
        vb[:] = np.where(inr, b, a)
        # inside the ball field of U301 a via stands on a ball diagonal only, that is at whole millimetres
        a0, b0 = cell(46.3, 38.3)[::-1]; a1, b1 = cell(61.7, 53.7)[::-1]
        sites = np.ones((NY, NX), np.uint8)
        for y in range(38, 55):
            for x in range(46, 63):
                sites[cell(x, y)] = 0
        vb[b0:b1 + 1, a0:a1 + 1] |= sites[b0:b1 + 1, a0:a1 + 1]
        for l, x0, y0, x1, y1 in extra:                    # closed boxes for this net
            for li, n in enumerate(LAY):
                if l in (n, "ALL"):
                    rect(blk[li], x0, y0, x1, y1, 0.0, X0, Y0, G)
            if l in ("VIA", "ALL"):
                rect(vb, x0, y0, x1, y1, 0.0, X0, Y0, G)
        return blk, vb


def cell(x, y):
    return int(round((y - Y0) / G)), int(round((x - X0) / G))


def simplify(p):
    """cells to straight pieces per layer: [(layer, [(x,y),...]), ...] and the vias"""
    runs, vias = [], []
    for l, j, i in p:
        q = (round(X0 + i * G, 4), round(Y0 + j * G, 4))
        if runs and runs[-1][0] == l:
            r = runs[-1][1]
            if len(r) > 1:
                a, b = r[-2], r[-1]
                if abs((b[0] - a[0]) * (q[1] - b[1]) - (b[1] - a[1]) * (q[0] - b[0])) < 1e-9:
                    r[-1] = q
                    continue
            r.append(q)
        else:
            if runs:
                vias.append(q)
            runs.append((l, [q]))
    return [(LAY[l], r) for l, r in runs if len(r) > 1], vias
