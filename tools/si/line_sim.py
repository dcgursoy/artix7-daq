"""Time domain simulation of one net: lossless lines (Bergeron), resistors, capacitors to ground and one nonlinear part.

The lines are lossless on purpose. Loss would only soften the reflections, so the ringing shown here is the upper bound."""
import numpy as np


class Net:
    def __init__(s, dt=2e-12):
        s.dt, s.n, s.lines, s.res, s.ser, s.cap, s.dev = dt, 0, [], [], [], [], None

    def node(s):
        s.n += 1
        return s.n - 1

    def line(s, a, b, z, td):
        s.lines.append((a, b, z, max(1, round(td / s.dt))))

    def chain(s, a, pieces, b=None):
        """pieces = [(ohm, seconds)] from node a. Short pieces share time steps so that the total delay stays right"""
        at, done, todo = a, 0, []
        t = 0.0
        for z, td in pieces:
            t += td
            k = round(t / s.dt)
            if k > done:
                todo.append((z, k - done))
                done = k
        if not todo:
            todo = [(pieces[-1][0], 1)]
        for i, (z, k) in enumerate(todo):
            to = b if b is not None and i == len(todo) - 1 else s.node()
            s.lines.append((at, to, z, k))
            at = to
        return at

    def r(s, a, ohm, volt=0.0):
        """resistor to a fixed voltage, or to an array of voltages over time"""
        s.res.append((a, ohm, volt))

    def series(s, a, b, ohm):
        s.ser.append((a, b, ohm))

    def c(s, a, farad):
        s.cap.append((a, farad))

    def driver(s, a, d, ku, kd):
        s.dev = (a, d, ku, kd)
        s.c(a, d.c)

    def receiver(s, a, d):
        s.dev = (a, d, None, None)
        s.c(a, d.c)

    def run(s, steps, probes):
        N, dt, L = s.n, s.dt, len(s.lines)
        G, J0 = np.zeros((N, N)), np.zeros(N)
        A = np.array([l[0] for l in s.lines] + [l[1] for l in s.lines], dtype=int)
        Y = np.array([1 / l[2] for l in s.lines] * 2)
        D = np.array([l[3] for l in s.lines] * 2, dtype=int)
        partner = np.r_[np.arange(L, 2 * L), np.arange(L)]
        M = np.zeros((N, 2 * L))
        for i in range(2 * L):
            G[A[i], A[i]] += Y[i]
            M[A[i], i] = Y[i]
        for a, b, ohm in s.ser:
            for i, j, sign in ((a, a, 1), (b, b, 1), (a, b, -1), (b, a, -1)):
                G[i, j] += sign / ohm
        moving = []
        for a, ohm, volt in s.res:
            G[a, a] += 1 / ohm
            if np.ndim(volt):
                moving.append((a, np.asarray(volt) / ohm))
            else:
                J0[a] += volt / ohm
        cn = np.array([a for a, _ in s.cap], dtype=int)
        cg = np.array([2 * f / dt for _, f in s.cap])
        for a, g in zip(cn, cg):
            G[a, a] += g
        P = np.linalg.inv(G)
        depth = int(D.max(initial=0)) + 1
        W = np.zeros((depth, 2 * L))
        hist = np.zeros(len(cn))                                # current source of each capacitor, trapezoidal rule
        out = np.empty((steps, len(probes)))
        PM, P0 = P @ M, P @ J0
        PC = P[:, cn]
        if s.dev:
            p, dev, ku, kd = s.dev
            z, col = float(P[p, p]), P[:, p]
            fix = dev.fix.tolist()
            v0, k1, top = float(dev.v[0]), 1 / (dev.v[1] - dev.v[0]), len(dev.v) - 2
            if ku is not None:
                up, dn, ku, kd = dev.up.tolist(), dev.dn.tolist(), ku.tolist(), kd.tolist()
            vp = 0.0
        idx = np.arange(2 * L)
        for n in range(steps):
            E = W[(n - D) % depth, partner]
            v = P0 + PM @ E + PC @ hist
            for a, cur in moving:
                v += P[:, a] * cur[n]
            if s.dev:
                base = float(v[p])
                a, b = (ku[n], kd[n]) if ku is not None else (0.0, 0.0)
                for _ in range(30):
                    x = (vp - v0) * k1
                    j = min(max(int(x), 0), top)
                    f = x - j
                    i0, i1 = fix[j], fix[j + 1]
                    if ku is not None:
                        i0 += a * up[j] + b * dn[j]
                        i1 += a * up[j + 1] + b * dn[j + 1]
                    cur, slope = i0 + (i1 - i0) * f, (i1 - i0) * k1
                    new = vp - (vp - base + z * cur) / (1 + z * slope)
                    done = abs(new - vp) < 1e-7
                    vp = new
                    if done:
                        break
                else:
                    raise RuntimeError("no solution at the driver")
                v = v - col * cur                               # the curves give the current into the part
            hist = 2 * cg * v[cn] - hist
            W[n % depth] = 2 * v[A] - E
            out[n] = v[probes]
        return out
