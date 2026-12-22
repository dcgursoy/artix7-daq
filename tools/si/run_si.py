"""Signal check of the DDR3L data and address lines and of the RGMII transmit lines, straight from the board dump.

  uv run --no-project --with numpy --with scipy --with shapely python tools/si/run_si.py <job> [name=value ...]

job      write, read, address, tx
A value like 4/8/12 sweeps. Names: model (IBIS model of the FPGA), odt, ron, slew, cmem, cphy, z (factor on every line impedance), corner, nets (comma list),
         rt (termination of the address lines), rs (series resistors R723 to R728 of the transmit lines)
Sources  board.psv (dump_board.pas, or the file that the variable BOARD names), board.ibs (ibis_export.tcl in Vivado), Micron 4Gb DDR3L data sheet Rev. R 09/18, Realtek
         RTL8211F data sheet. Line impedances come from the field solver of the layout study (fd.py) for JLC06161H-3313F.
Own assumptions, all marked OWN below, are the via barrel, the memory package and the input of the PHY."""
import concurrent.futures as cf, itertools, math, os, sys, time
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(Path(__file__).parent), str(ROOT / "tools" / "pcb" / "checks")]
from ibis import File
from line_sim import Net

WORK = Path(r"C:\Users\Public\altium_mcp\artix7")
OUTER = ([0.10, 0.12, 0.14, 0.15, 0.16, 0.20], [60.76, 56.46, 52.78, 51.13, 49.58, 44.29], 6.00)      # mm, ohm, ps per mm
INNER = ([0.10, 0.14, 0.17, 0.19, 0.20], [66.08, 58.03, 53.38, 50.74, 49.52], 6.99)
VIA_Z, VIA_PS = 41.0, 7.0          # OWN. 60 / sqrt(4.4) * ln(0.85 / 0.2) for a 0.2 mm barrel in a 0.85 mm opening
MEM_PKG = (50.0, 15e-12)           # OWN. A few mm of substrate. Micron gives only the total capacitance
PHY_PKG = (60.0, 10e-12)           # OWN. Bond wire of a QFN
DT = 2e-12
VTAB = dict(typ=0, slow=1, fast=2)

DATA = [f"DDR_DQ{i}" for i in range(16)] + ["DDR_DM0", "DDR_DM1"]
ADDR = [f"DDR_A{i}" for i in range(15)] + [f"DDR_BA{i}" for i in range(3)] + ["DDR_RAS_N", "DDR_CAS_N", "DDR_WE_N", "DDR_CS_N", "DDR_CKE", "DDR_ODT"]
TX = ["RGMII_TXC", "RGMII_TX_CTL"] + [f"RGMII_TXD{i}" for i in range(4)]


# ---------------------------------------------------------------- geometry
def geometry():
    """net -> {"ball", "main": items from the FPGA ball to the far ball or branch, "stub": branch to the memory ball, "tail": branch to the resistor}
    A transmit line goes by the name of its FPGA half. near = items from the ball to the series resistor, main = from there to the PHY"""
    import boardlib as B
    bd, out = B.Board(os.environ.get("BOARD", B.DUMP)), {}
    pins = lambda n, r: {(p.ref, p.name) for p in bd.bynet[n][1] if p.ref.startswith(r)}

    def items(g, edges, seen):
        """[(kind, ohm, ps)], kind line or open. seen: via -> layers in use on any branch"""
        res = []
        for i, (node, d, layer, kind, ref) in enumerate(edges):
            if kind == "via":
                res.append(("line", VIA_Z, d * VIA_PS))
            elif d > 1e-6:
                w, z, ps = OUTER if layer in ("L1", "L6") else INNER
                res.append(("line", float(np.interp(g.tr[ref[0]].w if kind == "track" else 0.16 if layer in ("L1", "L6") else 0.20, w, z)), d * ps))
            nxt = edges[i + 1] if i + 1 < len(edges) else None
            if kind == "via" and (nxt is None or nxt[3] != "via") and node[1] in seen:
                L = sorted(B.CU.index(x) for x in seen[node[1]])
                here = B.CU.index(node[2])
                if here == L[-1] and here < 5:
                    res.append(("open", VIA_Z, (B.Z["L6"] - B.Z[node[2]]) * VIA_PS))
                if here == L[0] and here > 0:
                    res.append(("open", VIA_Z, (B.Z[node[2]] - B.Z["L1"]) * VIA_PS))
        return res

    for net in DATA + ADDR + TX:
        g = B.NetGraph(bd, net)
        fpga, far = pins(net, "U301"), pins(net, "R7" if net in TX else "U401")
        ball = next(iter(fpga))[1]
        if net in ADDR:
            a, b = g.path(far, fpga)[0], g.path(far, pins(net, "R"))[0]
            k = 0
            while k < min(len(a), len(b)) and a[k][0] == b[k][0]:
                k += 1
            parts = dict(stub=a[:k], main=a[k:], tail=b[k:])
        elif net in TX:
            phy = net.replace("RGMII_", "PHY_")
            g2 = B.NetGraph(bd, phy)
            parts = dict(near=g.path(fpga, far)[0], main=g2.path(pins(phy, "R7"), pins(phy, "U701"))[0])
        else:
            parts = dict(main=g.path(fpga, far)[0])
        seen = {}
        for e in parts.values():
            for node, d, layer, kind, ref in e:
                if node[0] == "v":
                    seen.setdefault(node[1], set()).add(node[2])
        out[net] = dict(ball=ball, **{k: items(g2 if net in TX and k == "main" else g, e, seen) for k, e in parts.items()})
        out[net]["mm"] = sum(e[1] for k in ("near", "main") for e in parts.get(k, []))
    return out


def lay(n, a, items, zf, flip=False):
    """puts the items into the simulator from node a and returns the last node"""
    run = []
    for kind, z, ps in (items[::-1] if flip else items):
        if kind == "line":
            run.append((z * zf, ps * 1e-12))
        else:
            if run:
                a, run = n.chain(a, run), []
            n.chain(a, [(z * zf, ps * 1e-12)])
    return n.chain(a, run) if run else a


# ---------------------------------------------------------------- one run
def prbs(order, n):
    taps = {5: (5, 3), 6: (6, 5), 7: (7, 6)}[order]
    r, out = [1] * order, []
    for _ in range(n):
        out.append(r[-1])
        r = [r[taps[0] - 1] ^ r[taps[1] - 1]] + r[:-1]
    return out


def simulate(a):
    job, net, geo, o = a
    f, corner = FILE or load(), o["corner"]
    n = Net(DT)
    _, L, C = f.package(geo["ball"])
    pkg = [(math.sqrt(L / C), math.sqrt(L * C))]
    zf = o["z"]
    if job == "tx":
        ui, bits = 4000.0, [0, 0] + ([0, 1] * 8 if net.endswith("TXC") and o["clock"] else prbs(5, 31))
    else:
        ui = 1e6 / 650 * (2 if job == "address" else 1)
        bits = [0, 0, 1, 0, 1, 1, 0] + (prbs(5, 31) if job == "address" else prbs(6, 63)) + [0]
    steps = int(len(bits) * ui * 1e-12 / DT)
    if job == "read":
        die = n.node()
        d = f.receiver(o["model"], corner)
        vdd = d.vcc
        swing = vdd * 25 / (25 + o["ron"])                          # the slew rate is specified into 25 ohm to half the supply
        rise = swing / (o["slew"] * 1e9)
        T, v = np.arange(steps) * DT, np.zeros(steps)
        for k in range(1, len(bits)):
            if bits[k] != bits[k - 1]:
                x = np.clip((T - k * ui * 1e-12) / rise, 0, 1)
                v += (1 if bits[k] else -1) * x
        n.r(die, o["ron"], vdd * v)
        n.c(die, o["cmem"] * 1e-12 - MEM_PKG[1] / MEM_PKG[0])
        ball = n.chain(die, [MEM_PKG])
        end = lay(n, ball, geo["main"], zf, flip=True)
        pad = n.chain(end, pkg)
        n.receiver(pad, d)
        probes = [pad, pad]
    else:
        pad = n.node()
        d = f.driver(o["model"], corner)
        vdd = d.vcc
        ku, kd = d.switching(bits, ui * 1e-12, DT, steps)
        n.driver(pad, d, ku, kd)
        ball = n.chain(pad, pkg)
        if job == "tx":
            a, ball = lay(n, ball, geo["near"], zf), n.node()
            n.series(a, ball, max(o["rs"], 0.01))
        end = lay(n, ball, geo["main"], zf)
        if job == "address":
            r = lay(n, end, geo["tail"], zf)
            n.r(r, o["rt"], vdd / 2)
            end = lay(n, end, geo["stub"], zf, flip=True)
        die = n.chain(end, [PHY_PKG if job == "tx" else MEM_PKG])
        z0, td = PHY_PKG if job == "tx" else MEM_PKG
        n.c(die, max(0.05e-12, (o["cphy"] if job == "tx" else o["cmem"] if job == "write" else o["cin"]) * 1e-12 - td / z0))
        if job == "write":
            n.r(die, o["odt"], vdd / 2)
        probes = [end, die]
    v = n.run(steps, probes)
    return net, corner, measure(job, bits, ui, vdd, v[:, 0], net), (v if o.get("keep") else None), vdd, bits, ui


FILE = None


def load():
    global FILE
    FILE = File(WORK / "board.ibs")
    return FILE


# ---------------------------------------------------------------- what the receiver sees
def cross(v, level, up):
    s = v > level
    i = np.nonzero(s[1:] != s[:-1])[0]
    i = i[(v[i + 1] > v[i]) == up]
    return (i + (level - v[i]) / (v[i + 1] - v[i])) * DT * 1e12


def measure(job, bits, ui, vdd, v, net=""):
    ref = vdd / 2 if job != "tx" else 1.4                          # middle of 0.8 and 2.0 V
    first = 3 if job != "tx" else 2
    edges = [k for k in range(first, len(bits) - 1) if bits[k] != bits[k - 1]]
    win = 3900 if job == "tx" else 2500                             # ps after the bit starts in which its edge has to arrive
    t = {}
    for up in (True, False):
        c = cross(v, ref, up)
        for k in edges:
            if bool(bits[k]) == up:
                near = c[(c > k * ui - 100) & (c < k * ui + win)]
                t[k] = near[:1]
    late = np.array([t[k][0] - k * ui for k in edges if len(t[k])])
    m = dict(lost=len(edges) - len(late))
    if not len(late):
        return m
    m["delay"], m["jitter"] = float(np.median(late)), float(np.ptp(late))
    a, b = ([t[k][0] - k * ui for k in edges if bool(bits[k]) == up and len(t[k])] for up in (True, False))
    m["skew"] = float(np.median(a) - np.median(b)) if a and b else 9999.0
    mid = (late.max() + late.min()) / 2 + ui / 2
    m["over"], m["under"] = float(v[int(first * ui / DT / 1e12):].max() - vdd), float(-v[int(first * ui / DT / 1e12):].min())
    T = np.arange(len(v)) * DT * 1e12
    half = 250.0 if job == "write" else 375.0 if job == "address" else 0
    eye, area, ring = 9.0, 0.0, 0
    for k in range(first, len(bits) - 1):
        s = 1 if bits[k] else -1
        a = (T >= k * ui + mid - half - DT * 1e12) & (T <= k * ui + mid + half + DT * 1e12)
        eye = min(eye, float((s * (v[a] - ref)).min()))
        b = (T >= k * ui) & (T < (k + 1) * ui)
        area = max(area, float(np.clip(v[b] - vdd, 0, None).sum() * DT * 1e9), float(np.clip(-v[b], 0, None).sum() * DT * 1e9))
    m["eye"], m["area"] = eye, area
    lo, hi = (0.8, 2.0) if job == "tx" else (ref - 0.09, ref + 0.09)
    slew = []
    for k in edges:
        w = slice(max(0, int((k * ui - 100) / DT / 1e12)), int((k * ui + win) / DT / 1e12))
        x = v[w] if bits[k] else -v[w]
        a, b = (lo, hi) if bits[k] else (-hi, -lo)
        i = np.nonzero(x > b)[0]
        if len(i):
            j = np.nonzero(x[:i[0]] <= a)[0]
            if len(j):
                slew.append((b - a) / max(1, i[0] - j[-1]) / (DT * 1e9))
            after = x[i[0]:int(i[0] + (ui - 400) / DT / 1e12 / 1)]
            ring = max(ring, float(b - after[:int(ui * 0.55 / DT / 1e12)].min()))       # how far the level falls back past the threshold
    m["slew"], m["ringback"] = (min(slew) if slew else 0.0), ring
    if job == "tx":
        # 20 to 80 percent of the supply, and the levels in the middle of the bit
        q = []
        for k in edges:
            w = slice(max(0, int((k * ui - 100) / DT / 1e12)), int((k * ui + win) / DT / 1e12))
            x = v[w] if bits[k] else vdd - v[w]
            i, j = np.nonzero(x > 0.8 * vdd)[0], np.nonzero(x > 0.2 * vdd)[0]
            if len(i):
                q.append((i[0] - j[0]) * DT * 1e12)
        m["rise"] = max(q) if q else 9999.0
    return m


DEFAULT = dict(write=dict(model="SSTL135_F_HR", odt=40.0, cmem=2.5), read=dict(model="SSTL135_F_HR_IN50", ron=40.0, slew=6.0, cmem=2.5),
               address=dict(model="SSTL135_F_HR", cin=1.3, rt=49.9), tx=dict(model="LVCMOS33_F_16_HR", cphy=5.0, clock=0, rs=49.9))
NETS = dict(write=DATA, read=DATA, address=ADDR, tx=TX)
LIMIT = dict(write="eye >= 160 mV within 250 ps, overshoot 0.4 V and 0.25 V ns (Micron Tables 25, 28, 58 at DDR3L-800)",
             address="eye >= 160 mV within 375 ps, overshoot 0.4 V and 0.67 V ns (Micron Tables 25, 27, 58 at DDR3L-800)",
             read="eye >= 90 mV at the middle (IBIS Vinl, Vinh)", tx="0.8 and 2.0 V, rise 20 to 80 percent 750 ps, input -0.3 to 3.6 V (Realtek)")


def batch(jobs, workers=6):
    with cf.ProcessPoolExecutor(workers) as ex:
        return list(ex.map(simulate, jobs, chunksize=2))


def options(job, args):
    o = dict(DEFAULT[job], z=1.0)
    for a in args:
        k, x = a.split("=")
        o[k] = float(x) if k not in ("model", "corner", "nets") else x
    return o


def worst(rows):
    key = lambda k, f: f((r[2].get(k, 0), r[0], r[1]) for r in rows)
    return {k: key(k, f) for k, f in (("eye", min), ("jitter", max), ("over", max), ("under", max), ("area", max), ("slew", min), ("ringback", max), ("lost", max), ("rise", max)) if k in rows[0][2]}


def sweep(job, lists, args):
    """one line per combination, worst over nets and corners"""
    t0, geo = time.time(), geometry()
    names, runs, jobs = [a.split("=")[0] for a in lists], [], []
    for c in itertools.product(*[a.split("=")[1].split("/") for a in lists]):
        o = options(job, args + [f"{k}={x}" for k, x in zip(names, c)])
        nets = o["nets"].split(",") if "nets" in o else NETS[job]
        corners = [o["corner"]] if "corner" in o else ["typ", "slow", "fast"]
        part = [(job, n, geo[n], dict(o, corner=k)) for n in nets for k in corners]
        runs.append((c, len(jobs), len(jobs) + len(part)))
        jobs += part
    rows = batch(jobs)
    print(job, *args, "limits", LIMIT[job])
    for c, a, b in runs:
        w = worst(rows[a:b])
        print("  " + " ".join(f"{k}={x}" for k, x in zip(names, c)) + "  " + "  ".join(f"{k} {x[0]:.2f}" for k, x in w.items()) + f"  (eye {w['eye'][1]} {w['eye'][2]}, over {w['over'][1]})")
    print(f"  {len(jobs)} runs, {time.time() - t0:.0f} s")


def main():
    many = [a for a in sys.argv[2:] if "/" in a]
    if many:
        return sweep(sys.argv[1], many, [a for a in sys.argv[2:] if "/" not in a])
    job, o = sys.argv[1], options(sys.argv[1], sys.argv[2:])
    t0 = time.time()
    geo = geometry()
    nets = o["nets"].split(",") if "nets" in o else NETS[job]
    corners = [o["corner"]] if "corner" in o else ["typ", "slow", "fast"]
    rows = batch([(job, n, geo[n], dict(o, corner=c)) for n in nets for c in corners])
    print(job, {k: x for k, x in o.items() if k != "nets"}, "limits", LIMIT[job])
    if len(nets) > 1 or len(corners) > 1:
        print(f"  {'net':14}{'mm':>6} corner  eye mV jitter ps  over V under V area Vns slew V/ns ringback mV delay ps")
    for r in rows:
        m = r[2]
        if "eye" in m and ("nets" in o or r[1] == "fast"):
            print(f"  {r[0]:14}{geo[r[0]]['mm']:6.1f} {r[1]:6} {m['eye'] * 1e3:7.0f} {m['jitter']:9.0f} {m['over']:7.2f} {m['under']:7.2f} {m['area']:8.3f} {m['slew']:9.2f} {m['ringback'] * 1e3:11.0f} {m['delay']:8.0f}" + (f"  rise {m['rise']:.0f} ps, rising edge {m['skew']:+.0f} ps" if job == "tx" else ""))
    print("  worst", {k: (round(x[0], 3), x[1], x[2]) for k, x in worst(rows).items()}, f"{time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
