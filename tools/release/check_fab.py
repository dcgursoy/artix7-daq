"""Compares the Gerber and drill files with the board.

  uv run --no-project --with numpy --with shapely python tools/release/check_fab.py [fab folder] [board.psv]

board.psv comes from tools/pcb/checks/dump_board.pas, so the board side does not pass through Altium's Gerber writer.
  copper    each layer is rebuilt from its Gerber and from the board. A difference that is wider than 2 x THIN is a failure.
            On an inner layer the job leaves out a land that nothing touches, so such lands are left out of the board side too
  mask      each pad has an opening, each opening has a pad, no via is open
  paste     openings sit on SMD pads, and never on a test point or a part without solder
  silk      nothing on a mask opening, nothing outside the board
  drill     every hole of the board is in the files once, with its size and plating, and nothing else is
  outline   the line on GM1 is the board shape
Exit code 1 when a line fails."""
import concurrent.futures as cf, math, re, sys
from pathlib import Path
import shapely
from shapely.affinity import rotate, translate
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "pcb" / "checks"))
import boardlib as B

FAB = ROOT / "Project Outputs for Artix7_DAQ" / "Outputs" / "Fab"
STEM = "Artix7_DAQ"
COPPER = {"GTL": "L1", "G1": "L2", "G2": "L3", "G3": "L4", "G4": "L5", "GBL": "L6"}
IN = 25.4
THIN = 0.02        # mm. Rounded pad corners, arcs drawn as chords and inch rounding all stay below this
CUT = 0.02         # mm, a mask opening may reach this far into a via hole. The fab places the mask no better than that
HIT = 0.004        # mm, two positions closer than this are the same


# ---------------------------------------------------------------- Gerber
def arc(x0, y0, x1, y1, cx, cy, ccw):
    r = math.hypot(x0 - cx, y0 - cy)
    a0, a1 = math.atan2(y0 - cy, x0 - cx), math.atan2(y1 - cy, x1 - cx)
    if ccw and a1 <= a0 + 1e-9:
        a1 += 2 * math.pi
    if not ccw and a1 >= a0 - 1e-9:
        a1 -= 2 * math.pi
    n = max(2, math.ceil(abs(a1 - a0) / math.radians(3)))
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cy + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(1, n)] + [(x1, y1)]


def macro(prims, u):
    parts = []
    for p in prims:
        f = [float(v) for v in p.split(",")]
        if f[0] == 21:
            w, h, cx, cy = (v * u for v in f[2:6])
            parts.append(rotate(box(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), f[6], origin=(0, 0)))
        elif f[0] == 1:
            parts.append(Point(f[3] * u, f[4] * u).buffer(f[2] * u / 2, 16))
        elif f[0] == 4:
            n = int(f[2])
            parts.append(rotate(Polygon([(f[3 + 2 * i] * u, f[4 + 2 * i] * u) for i in range(n + 1)]), f[5 + 2 * n], origin=(0, 0)))
        else:
            sys.exit(f"macro primitive {f[0]} not known")
    return unary_union(parts)


def aperture(kind, v, macros, u):
    if kind in macros:
        return macro(macros[kind], u)
    v = [x * u for x in v]
    if kind == "C":
        return Point(0, 0).buffer(v[0] / 2, 32)
    if kind == "R":
        return box(-v[0] / 2, -v[1] / 2, v[0] / 2, v[1] / 2)
    if kind == "O":
        return B.pad_shape(0, 0, v[0], v[1], 0, 1)
    sys.exit(f"aperture {kind} not known")


class Gerber:
    """items holds (dark, geometry) in file order, flashes holds (x, y, geometry), draws the line work"""
    def __init__(s, path):
        s.items, s.flashes, s.draws = [], [], []
        u, dec, macros, aps, cur, x, y, mode, region, dark, ring = 1.0, 5, {}, {}, None, 0.0, 0.0, 1, False, True, []
        for tok in re.findall(r"%[^%]*%|[^%*]+\*", Path(path).read_text(), re.S):
            tok = tok.strip()
            if tok[0] == "%":
                b = tok.strip("%")
                if b.startswith("FS"):
                    dec = int(re.match(r"FSLAX\d(\d)Y", b)[1])
                elif b.startswith("MO"):
                    u = IN if b.startswith("MOIN") else 1.0
                elif b.startswith("LP"):
                    dark = b[2] == "D"
                elif b.startswith("AM"):
                    n, *p = [q.strip() for q in b[2:].split("*")]
                    macros[n] = [q for q in p if q]
                elif b.startswith("AD"):
                    m = re.match(r"ADD(\d+)([A-Za-z_]\w*),?([^*]*)\*", b)
                    v = [float(q) for q in m[3].split("X")] if m[3] else []
                    aps[m[1]] = (aperture(m[2], v, macros, u), v[0] * u if m[2] == "C" else None)
                continue
            w = tok.rstrip("*")
            if w.startswith("G04") or not w or w in ("G70", "G75", "M02"):
                continue
            if w in ("G36", "G37") or (w.endswith("D02") and region):
                if len(ring) > 3:
                    s.items.append((dark, Polygon(ring).buffer(0)))
                ring = []
                if w[0] == "G":
                    region = w == "G36"
                    continue
            m = re.fullmatch(r"D(\d\d+)", w)
            if m and int(m[1]) >= 10:
                cur = m[1]
                continue
            m = re.fullmatch(r"(?:G0?([123]))?(?:X(-?\d+))?(?:Y(-?\d+))?(?:I(-?\d+))?(?:J(-?\d+))?(?:D0?([123]))?", w)
            if not m:
                sys.exit(f"{path}: {w} not known")
            if m[1]:
                mode = int(m[1])
            if not m[6]:
                if m[2] or m[3]:
                    sys.exit(f"{path}: {w} has no D code")
                continue
            c = lambda t, old: int(t) / 10 ** dec * u if t else old
            nx, ny = c(m[2], x), c(m[3], y)
            if m[6] == "3":
                g = translate(aps[cur][0], nx, ny)
                s.flashes.append((nx, ny, g))
                s.items.append((dark, g))
            elif m[6] == "1":
                pts = [(nx, ny)] if mode == 1 else arc(x, y, nx, ny, x + c(m[4], 0.0), y + c(m[5], 0.0), mode == 3)
                if region:
                    ring = (ring or [(x, y)]) + pts
                else:
                    if aps[cur][1] is None:
                        sys.exit(f"{path}: a line is drawn with a shape that is not round")
                    l = LineString([(x, y)] + pts)
                    s.draws.append((l, aps[cur][1]))
                    s.items.append((dark, l.buffer(aps[cur][1] / 2, 8) if l.length else Point(x, y).buffer(aps[cur][1] / 2, 8)))
            x, y = nx, ny

    def image(s):
        out, run, was = Polygon(), [], True
        for dark, g in s.items + [(None, None)]:
            if dark is not was:
                if run:
                    k = unary_union(run)
                    out = out.union(k) if was else out.difference(k)
                run, was = [], dark
            run.append(g)
        return out


# ---------------------------------------------------------------- one job per layer
def pieces(g):
    return [p for p in getattr(g, "geoms", [g]) if not p.is_empty]


def copper(a):
    ext, layer, fab, dump = a
    bd = B.Board(dump)
    gb = Gerber(Path(fab) / f"{STEM}.{ext}").image()
    lands = [(p.net, p.geom) for p in bd.pads if layer in p.layers] + [(v.net, Point(v.x, v.y).buffer(v.d / 2, 16)) for v in bd.vias if layer in B.layers_of(v)]
    wires = [(t.net, t.line.buffer(t.w / 2, 8)) for t in bd.tracks if t.layer == layer] + [(r.net, r.geom) for r in bd.areas if r.layer == layer]
    loose = 0
    if layer in ("L2", "L3", "L4", "L5"):        # the job leaves out the pads and via lands that nothing on an inner layer touches
        tree, keep = shapely.STRtree([g for _, g in wires]), []
        for net, g in lands:
            if net and any(wires[i][0] == net for i in tree.query(g, predicate="intersects")):
                keep.append((net, g))
        loose, lands = len(lands) - len(keep), keep
    own = unary_union([g for _, g in lands + wires])
    out = []
    for name, d in (("only in the Gerber", gb.difference(own)), ("only on the board", own.difference(gb))):
        for p in pieces(d.buffer(-THIN)):
            c = p.representative_point()
            out.append((p.area, f"{name} at {c.x:.3f},{c.y:.3f}, core {p.area:.4f} mm2"))
    if ext in ("GTL", "GBL"):                    # the mask may show pads and nothing else, above all in the rings of the fiducials
        mask = Gerber(Path(fab) / f"{STEM}.{ext[:2]}S").image()
        bare = gb.intersection(mask).difference(unary_union([p.geom for p in bd.pads if layer in p.layers]).buffer(0.06))
        out += [(p.area, f"open copper without a pad at {p.centroid.x:.3f},{p.centroid.y:.3f}, {p.area:.4f} mm2") for p in pieces(bare.buffer(-THIN))]
    return ext, layer, gb.area, own.area, loose, sorted(out, reverse=True)


def drill(path):
    tools, cur, x, y, slot, start = {}, None, 0.0, 0.0, False, None
    for l in Path(path).read_text().splitlines():
        m = re.match(r"T(\d+)F00S00C([\d.]+)", l)
        if m:
            tools[m[1]] = (float(m[2]) * IN, [], [])
            continue
        m = re.fullmatch(r"T(\d+)", l)
        if m:
            cur = m[1]
            continue
        m = re.fullmatch(r"(G0[01])?(?:X(-?\d+))?(?:Y(-?\d+))?", l)
        if not m or not (m[2] or m[3]):
            continue
        val = lambda t, old: old if t is None else (-1 if t[0] == "-" else 1) * int(t.lstrip("-").ljust(7, "0")) / 1e5 * IN
        nx, ny = val(m[2], x), val(m[3], y)
        if m[1] == "G01":
            tools[cur][2].append((x, y, nx, ny))
        elif not m[1]:
            tools[cur][1].append((nx, ny))
        x, y = nx, ny
    return tools


def main():
    fab = Path(sys.argv[1]) if len(sys.argv) > 1 else FAB
    dump = sys.argv[2] if len(sys.argv) > 2 else B.DUMP
    bd, bad = B.Board(dump), 0

    def line(what, text, faults=()):
        nonlocal bad
        bad += len(faults)
        print(f"  {'FAIL' if faults else 'PASS'}  {what:14} {text}")
        for f in list(faults)[:12]:
            print(f"          {f}")
        if len(faults) > 12:
            print(f"          and {len(faults) - 12} more")

    print("check_fab.py")
    with cf.ProcessPoolExecutor(6) as ex:
        jobs = ex.map(copper, [(e, l, str(fab), dump) for e, l in COPPER.items()])
        gs = {e: Gerber(fab / f"{STEM}.{e}") for e in ("GTS", "GBS", "GTP", "GBP", "GTO", "GBO", "GM1")}
        line("polarity", "only the copper files erase", [f"{e} erases a shape" for e, g in gs.items() if not all(d for d, _ in g.items)])
        for ext, layer, a, b, n, d in jobs:
            line(f"copper {ext}", f"{layer}, {a:.1f} mm2 in the Gerber, {b:.1f} mm2 on the board" + (f", {n} lands without a connection left out" if n else ""), [t for _, t in d])

    # holes
    want = [(v.x, v.y, v.hole, True, 0.0) for v in bd.vias]
    for p in bd.pads:
        if p.hole:
            want.append((p.x, p.y, p.hole, p.plated, max(0.0, p.slot - p.hole)))
    got = []
    for f, plated in (("RoundHoles-Plated", True), ("RoundHoles-NonPlated", False), ("SlotHoles-Plated", True), ("SlotHoles-NonPlated", False)):
        q = fab / f"{STEM}-{f}.TXT"
        if q.exists():
            for d, hits, slots in drill(q).values():
                got += [(x, y, d, plated, 0.0) for x, y in hits] + [((a + c) / 2, (b + e) / 2, d, plated, math.dist((a, b), (c, e))) for a, b, c, e in slots]
    faults = []
    grid = {}
    for i, g in enumerate(got):
        grid.setdefault((round(g[0] * 10), round(g[1] * 10)), []).append(i)
    used = set()
    for w in want:
        k = (round(w[0] * 10), round(w[1] * 10))
        near = [i for a in (-1, 0, 1) for b in (-1, 0, 1) for i in grid.get((k[0] + a, k[1] + b), []) if i not in used
                and math.dist(got[i][:2], w[:2]) < HIT and abs(got[i][2] - w[2]) < HIT and got[i][3] == w[3] and abs(got[i][4] - w[4]) < 0.01]
        if near:
            used.add(near[0])
        else:
            faults.append(f"hole {w[2]:.2f} mm at {w[0]:.3f},{w[1]:.3f} {'plated' if w[3] else 'not plated'} is not in the files")
    faults += [f"hole {g[2]:.2f} mm at {g[0]:.3f},{g[1]:.3f} is in the files only" for i, g in enumerate(got) if i not in used]
    line("drill", f"{len(got)} holes in the files, {len(want)} on the board, {len(bd.vias)} vias", faults)

    # mask, paste, silk
    ol = bd.outline
    land = {}        # a pin can be drawn as more than one pad, and its paste then covers them together
    for p in bd.pads:
        land.setdefault((p.ref, p.name), []).append(p.geom)
    land = {k: unary_union(v).buffer(0.01) for k, v in land.items()}
    for side, mask, paste, silk, layer in (("top", "GTS", "GTP", "GTO", "L1"), ("bottom", "GBS", "GBP", "GBO", "L6")):
        pads = [p for p in bd.pads if layer in p.layers]
        op = [g for _, g in gs[mask].items]
        tree = shapely.STRtree(op)
        f = [f"{p.ref}.{p.name} has no opening" for p in pads if not any(op[i].buffer(0.003).covers(p.geom) or op[i].covers(p.geom.buffer(-0.05))
                                                                         for i in tree.query(p.geom))]
        ptree = shapely.STRtree([p.geom for p in pads])
        f += [f"opening at {g.centroid.x:.3f},{g.centroid.y:.3f} without a pad" for g in op if not any(g.contains(pads[i].geom.centroid) for i in ptree.query(g))]
        inside = [v for v in bd.vias if any(op[i].contains(Point(v.x, v.y)) for i in tree.query(Point(v.x, v.y)))]
        touch = [v for v in bd.vias if v not in inside and any(op[i].distance(Point(v.x, v.y)) < v.hole / 2 - CUT for i in tree.query(Point(v.x, v.y).buffer(v.hole / 2)))]
        f += [f"via at {v.x:.3f},{v.y:.3f} is partly open" for v in touch]
        where = sorted({pads[i].ref for v in inside for i in ptree.query(Point(v.x, v.y)) if pads[i].geom.contains(Point(v.x, v.y))})
        line(f"mask {side}", f"{len(op)} openings for {len(pads)} pads, {len(inside)} vias inside openings ({' '.join(where)})", f)

        pa = [g for _, g in gs[paste].items]
        f = []
        smd = [p for p in pads if not p.hole]
        st = shapely.STRtree([p.geom for p in smd])
        hit = set()
        for g in pa:
            own = [i for i in st.query(g) if land[smd[i].ref, smd[i].name].covers(g)]
            if not own:
                f.append(f"paste at {g.centroid.x:.3f},{g.centroid.y:.3f} is not on one SMD pad")
            hit.update(int(i) for i in own)
        f += [f"paste on {smd[i].ref}.{smd[i].name}" for i in hit if smd[i].ref.startswith("TP")]
        dry = sorted({smd[i].ref for i in range(len(smd)) if i not in hit and not smd[i].ref.startswith("TP")})
        line(f"paste {side}", f"{len(pa)} openings, SMD parts with a pad without paste: {' '.join(dry) or 'none'}", f)

        si = unary_union([g for _, g in gs[silk].items])
        over, out = si.intersection(unary_union(op)), si.difference(ol)
        thin = min((w for _, w in gs[silk].draws), default=0)
        line(f"silk {side}", f"thinnest line {thin:.3f} mm, {out.area:.2f} mm2 outside the board", [f"on a mask opening at {p.centroid.x:.2f},{p.centroid.y:.2f}" for p in pieces(over)])

    ed = unary_union([l for l, _ in gs["GM1"].draws])
    far = max(Point(c).distance(ol.exterior) for l, _ in gs["GM1"].draws for c in l.coords)
    x0, y0, x1, y1 = ed.bounds
    line("outline", f"{x1 - x0:.3f} x {y1 - y0:.3f} mm, line {ed.length:.3f} mm, board edge {ol.exterior.length:.3f} mm",
         ["the line leaves the board shape"] if far > 0.01 or abs(ed.length - ol.exterior.length) > 0.05 else [])
    print(f"  {'FAIL' if bad else 'PASS'}  {bad} failures")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
