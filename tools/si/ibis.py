"""Reads the IBIS file Vivado writes and turns a model into a driver for line_sim.py.

A driver is the pair of static curves (pull up, pull down) times two switching functions Ku(t) and Kd(t). These follow from the two
waveform tables of each edge, which the model gives for two different fixtures (the usual two waveform method)."""
import re
import numpy as np
from scipy.interpolate import PchipInterpolator

SUFFIX = {"p": 1e-12, "n": 1e-9, "u": 1e-6, "m": 1e-3, "k": 1e3, "": 1.0}
CORNER = {"typ": 0, "slow": 1, "fast": 2}
STEP = 1e-3                                              # volt, grid of the static curves


def num(t):
    m = re.fullmatch(r"([-+]?[\d.]+(?:[eE][-+]?\d+)?)([pnumk]?)[a-zA-Z]*", t)
    return float(m[1]) * SUFFIX[m[2]] if m else np.nan


class File:
    def __init__(s, path):
        s.models, s.subs, s.pin, s.mat = {}, {}, {}, {"R": {}, "L": {}, "C": {}}
        cur = key = wave = row = None
        for raw in open(path, encoding="latin-1"):
            l = raw.split("|")[0].rstrip()
            if not l:
                continue
            h = re.match(r"\[([^\]]+)\]\s*(.*)", l)
            if h:
                key, rest = h[1], h[2].strip()
                if key in ("Model", "Submodel"):
                    cur = dict(name=rest, tab={}, waves=[], add=None, c=None, vcc=None)
                    (s.models if key == "Model" else s.subs)[rest] = cur
                elif key in ("Rising Waveform", "Falling Waveform"):
                    wave = dict(rise=key[0] == "R", r=None, v=[None] * 3, t=[])
                    cur["waves"].append(wave)
                elif key == "Voltage Range":
                    cur["vcc"] = [num(x) for x in rest.split()]
                elif key == "Row":
                    row = rest
                elif key.endswith("Matrix"):
                    mat = {"R": "R", "I": "L", "C": "C"}[key[0]]
                continue
            f = l.split()
            if key == "Pin" and len(f) >= 3:
                s.pin[f[0]] = f[1:3]
            elif key == "Model" and f[0] == "C_comp":
                cur["c"] = [num(x) for x in f[1:4]]
            elif key == "Add Submodel":
                cur["add"] = f[0]
            elif key in ("Pulldown", "Pullup", "GND_clamp", "POWER_clamp") and len(f) == 4:
                cur["tab"].setdefault(key, []).append([num(x) for x in f])
            elif key in ("Rising Waveform", "Falling Waveform"):
                m = re.match(r"(\w+)\s*=\s*(\S+)", l)
                if m:
                    if m[1] == "R_fixture":
                        wave["r"] = num(m[2])
                    elif m[1].startswith("V_fixture"):
                        wave["v"][{"V_fixture": 0, "V_fixture_min": 1, "V_fixture_max": 2}[m[1]]] = num(m[2])
                elif len(f) == 4:
                    wave["t"].append([num(x) for x in f])
            elif key == "Row":
                if len(f) == 2 and f[0] == row:
                    s.mat[mat][row] = num(f[1])
                elif len(f) == 1 and row not in s.mat[mat]:             # a banded matrix lists the diagonal first
                    s.mat[mat][row] = num(f[0])

        for m in s.models.values():                      # a fixture at 0 V has one value for all corners
            for w in m["waves"]:
                w["v"] = [w["v"][0] if x is None else x for x in w["v"]]

    def package(s, ball):
        """ohm, henry, farad of one ball"""
        return tuple(s.mat[k][ball] for k in "RLC")

    def driver(s, name, corner):
        return Driver(s.models[name], CORNER[corner])

    def receiver(s, name, corner):
        """static current into the pin of a model that does not drive, with its termination"""
        m, i = s.models[name], CORNER[corner]
        d = Driver(m, i, drive=False)
        sub = s.subs[m["add"]]
        for k, sign in (("GND_clamp", 0), ("POWER_clamp", 1)):
            d.fix = d.fix + d.curve(sub["tab"].get(k), sign)
        return d


class Driver:
    def __init__(s, m, i, drive=True):
        s.name, s.i, s.vcc, s.c, s.tab = m["name"], i, m["vcc"][i], m["c"][i], m["tab"]
        s.v = np.arange(-s.vcc, 2 * s.vcc + STEP / 2, STEP)
        s.fix = s.curve(m["tab"].get("GND_clamp"), 0) + s.curve(m["tab"].get("POWER_clamp"), 1)
        if drive:
            s.up, s.dn = s.curve(m["tab"]["Pullup"], 1), s.curve(m["tab"]["Pulldown"], 0)
            s.edges = {}
            for rise in (True, False):
                w = [x for x in m["waves"] if x["rise"] == rise]
                s.edges[rise] = s.switch(w)
            # both edges lose the same dead time at the start, so their relation stays
            t0 = min(e[3] for e in s.edges.values())
            s.edges = {k: (e[0] - t0, e[1], e[2], e[3] - t0) for k, e in s.edges.items()}
            s.dead = t0

    def curve(s, tab, from_vcc):
        if not tab:
            return np.zeros(len(s.v))
        a = np.array(tab)
        x = s.vcc - s.v if from_vcc else s.v
        return np.interp(x, a[:, 0], a[:, 1 + s.i])

    def at(s, curve, v):
        return np.interp(v, s.v, curve)

    def switch(s, waves):
        """Ku and Kd of one edge from its two fixtures"""
        end = min(w["t"][-1][0] for w in waves)
        t = np.arange(0, end, 5e-12)
        rows = []
        for w in waves:
            a = np.array(w["t"])
            f = PchipInterpolator(a[:, 0], a[:, 1 + s.i])
            v, dv = f(t), f.derivative()(t)
            vf = w["v"][s.i]
            rows.append((s.at(s.up, v), s.at(s.dn, v), (vf - v) / w["r"] - s.at(s.fix, v) - s.c * dv))
        (a, b, e), (c, d, f) = rows
        det = a * d - b * c
        ku, kd = (e * d - b * f) / det, (a * f - e * c) / det
        moved = np.nonzero((np.abs(ku - ku[0]) > 0.01) | (np.abs(kd - kd[0]) > 0.01))[0]
        return t, ku, kd, t[max(0, moved[0] - 1)]

    def switching(s, bits, ui, dt, n):
        """Ku and Kd on the time grid of a run for a bit pattern. The first bit is the state before the run"""
        ku, kd = np.empty(n), np.empty(n)
        T = np.arange(n) * dt
        e = s.edges[bool(bits[0])]
        ku[:], kd[:] = e[1][-1], e[2][-1]
        for k in range(1, len(bits)):
            if bits[k] != bits[k - 1]:
                t, u, d, _ = s.edges[bool(bits[k])]
                m = T >= k * ui
                ku[m], kd[m] = np.interp(T[m] - k * ui, t, u), np.interp(T[m] - k * ui, t, d)
        return ku, kd
