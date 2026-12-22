"""Puts the copper files on the board without Altium and pours the polygons, so that every checker can run before anything is drawn.

  uv run --with numpy --with shapely python tools/pcb/checks/merge.py [file.psv ...] [-b board.psv] [-o merged.psv]

Files default to all of tools/pcb/copper/*.psv (format in the README there), the board to artix7\\board.psv and the output to
artix7\\merged.psv. Give your own -o when several people work at once. The result is dump format 2, so delays.py, planes.py, vias.py,
pairs.py and clear.py read it. clear.py can also merge by itself (--copper).

What happens: the loose copper of the board is dropped, move rows shift and turn the pads of their part, tracks, arcs and vias are
added, and every poly row is poured in the order of its priority (1 first, equal numbers in file order). A pour is its outline less
the board edge, the cutouts and keep outs, and all other nets with the clearance that rules.txt gives for each of them. That is 0.20, 0.30
to 50, 90 and 100 ohm lines, 0.10 to what lies in the rooms of U301 and U401, and more for VREF, analog and ADC clock copper.
As apply_copper.pas sets it, strips under 0.15 mm, pieces under 0.5 mm2 and pieces without a pad or via of their net are removed.
Not modelled: thermal relief spokes, every pad of the same net counts as joined solid. Silkscreen and courtyards are left out.
Rows that cannot be used are named and skipped, and the exit code is then 1. The file an object comes from stands in the name field of a
track, arc or via, in x2 of a moved pad, in the owner field of a poly and in the extra field of a pour."""
import argparse, sys
from pathlib import Path
import boardlib as B, gaps
from boardlib import collections, math, np, shapely, unary_union

COPPER = B.ROOT / "tools" / "pcb" / "copper"
OUT = str(Path(B.DUMP).with_name("merged.psv"))
NECK, ISLAND = 0.15, 0.5         # mm and mm2, the settings of tools/pcb/copper/apply_copper.pas
MARGIN = 0.0005                   # mm more than the rule, against rounding


def fields(line):
    r = line.rstrip("\r\n").split("|")
    return r + [""] * (15 - len(r))


def num(s):
    return f"{s:.5f}".rstrip("0").rstrip(".")


def copper_rows(files):
    for f in files:
        f = Path(f)
        for n, line in enumerate(f.read_text(encoding="utf-8-sig").splitlines(), 1):
            if line.strip() and not line.startswith(("#", "kind|", "info|", "end|", "net|")):
                yield f.stem, n, fields(line)


def merge(board, files):
    """rows of the virtual board and the problems found. board is a path"""
    bad, keep, base, held = [], [], [], set()
    with open(board, encoding="utf-8", errors="replace") as f:
        base = [fields(l) for l in f if l.strip()]
    if base[-1][0] != "end":
        sys.exit(f"{board} is not complete, run dump_board.pas again")
    nets, comps = {r[2] for r in base if r[0] == "net"}, {r[3]: r for r in base if r[0] == "comp"}
    for r in base:
        r[1] = B.OLD.get(r[1], r[1])
        k, cu = r[0], r[1] in B.CU or r[1] == "ALL"
        if k in ("info", "stack", "outline", "net", "comp", "pad", "kind") or (k in ("track", "arc", "fill") and cu and r[3]):
            keep.append(r)
        elif k == "region" and (r[12] == "1" or (cu and r[3] and r[13] == "0")):       # keep outs, and copper drawn in a footprint
            keep.append(r)
            held.add(r[4])
        elif k == "contour" and r[4] in held:
            keep.append(r)
    owner = {r[4]: r[3] for r in keep if r[0] == "region"}
    new, polys, cuts, moved = [], [], [], {}
    for src, n, r in copper_rows(files):
        k, lay, net = r[:3]
        where = f"{src}:{n} {k} {net or r[3]}"
        try:
            if k in ("track", "arc", "via", "poly") and net not in nets:
                raise ValueError(f"net {net!r} is not on the board")
            if k in ("track", "arc", "poly") and lay not in B.CU or k == "cutout" and lay not in B.CU + ["ALL"]:
                raise ValueError(f"layer {lay!r}")
            if k in ("track", "arc"):
                v = [float(x) for x in r[5:10 if k == "track" else 11]]
                if v[4] <= 0:
                    raise ValueError("no width")
                new.append(r[:4] + [src] + r[5:])
            elif k == "via":
                if lay not in ("L1-L6", ""):
                    raise ValueError(f"only L1-L6 vias exist, not {lay}")
                if not 0 < float(r[12]) < float(r[9]) or not (float(r[5]) or 1) or not (float(r[6]) or 1):
                    raise ValueError("pad and hole size")
                new.append(["via", "L1-L6", net, "", src] + r[5:])
            elif k in ("poly", "cutout"):
                pts = next(x for x in reversed(r) if "," in x) if any("," in x for x in r) else ""
                g = B.Polygon(B._pts(pts)) if pts.count(",") > 2 else None
                if g is None:
                    raise ValueError("no outline")
                if not g.is_valid:
                    bad.append(f"{where} {r[4]}: the outline crosses itself, it was repaired")
                (polys if k == "poly" else cuts).append((float(r[9] or 1) if k == "poly" else lay, len(polys), src, r, g.buffer(0), pts))
            elif k == "move":
                ref = r[3] or r[4]
                if ref not in comps:
                    raise ValueError(f"part {ref!r} is not on the board")
                c = comps[ref]
                side = {"top": "L1", "bottom": "L6"}.get(lay.lower(), lay)
                if side != c[1]:
                    raise ValueError(f"{ref} would change its side, which merge.py cannot do")
                if ref in moved:
                    raise ValueError(f"{ref} was already moved by {moved[ref][3]}")
                moved[ref] = (float(r[5]), float(r[6]), float(r[11] or 0) - float(c[11] or 0), src)
                if math.dist(moved[ref][:2], (float(c[5]), float(c[6]))) > 5:
                    bad.append(f"{where}: {ref} moves {math.dist(moved[ref][:2], (float(c[5]), float(c[6]))):.1f} mm, the README asks for a few mm")
            else:
                raise ValueError("unknown kind")
        except (ValueError, StopIteration, IndexError) as e:
            bad.append(f"{where}: {e}. Row skipped")
    # moved parts
    for r in keep:
        ref = owner.get(r[4], "") if r[0] == "contour" else r[3]
        if ref not in moved or r[0] == "region":
            continue
        x, y, d, src = moved[ref]
        ox, oy = float(comps[ref][5]), float(comps[ref][6])
        if r is comps[ref]:
            continue
        cs, sn = round(math.cos(math.radians(d)), 12), round(math.sin(math.radians(d)), 12)
        turn = lambda a, b: (x + (a - ox) * cs - (b - oy) * sn, y + (a - ox) * sn + (b - oy) * cs)
        if r[0] == "contour":
            r[14] = "".join(f"{a:.5f},{b:.5f};" for a, b in (turn(*p) for p in B._pts(r[14])))
            continue
        r[5], r[6] = map(num, turn(float(r[5]), float(r[6])))
        if r[0] == "track":
            r[7], r[8] = map(num, turn(float(r[7]), float(r[8])))
        elif r[0] == "arc":
            r[7], r[8] = num(float(r[7]) + d), num(float(r[8]) + d)
        else:
            r[11] = num((float(r[11] or 0) + d) % 360)
        if r[0] == "pad":
            r[7] = src
    for ref, (x, y, d, src) in moved.items():
        c = comps[ref]
        c[5], c[6], c[11] = num(x), num(y), num((float(c[11] or 0) + d) % 360)
    rows = ["|".join(r) for r in keep + new]
    ids = max([int(r[4]) for r in keep if r[0] == "region" and r[4].isdigit()] or [0])
    rows += pour(rows, sorted(polys, key=lambda p: p[:2]), cuts, ids)
    rows.append(f"end||||{len(rows)}||||||||||")
    return rows, bad


def pour(rows, polys, cuts, ids):
    if not polys:
        return []
    R, bd, out = gaps.Rules(), B.Board(rows), []
    objs = gaps.objects(bd, R)
    core, rad = np.array([o.core for o in objs]), np.array([o.r for o in objs])
    bits, tree, frame = np.array([o.bits for o in objs]), shapely.STRtree(core), bd.outline
    edge = R.value(gaps.Obj("pour", "", 1, frame, 0), "outline")[1][0]
    inside, poured = frame.buffer(-edge - MARGIN, 16), collections.defaultdict(list)
    for lay, _, src, r, g, _ in cuts:
        ids += 1
        out += [f"region|{lay}|||{ids}||||||||0|1|", f"contour|{lay}|||{ids}|||||||||s|" + "".join(f"{x},{y};" for x, y in list(g.exterior.coords)[:-1])] if g.geom_type == "Polygon" else []
    for prio, _, src, r, g, pts in polys:
        lay, net, name = r[1], r[2], r[4]
        me = gaps.Obj("pour", net, gaps.BIT[lay], g, 0.0, src, pin=name, layer=lay)
        take, by = [c[4] for c in cuts if c[0] in (lay, "ALL")], collections.defaultdict(list)
        hit = tree.query(g, predicate="dwithin", distance=1.1 + (rad.max() if len(rad) else 0))
        same = []
        for i in hit:
            o = objs[i]
            if not o.bits & me.bits:
                continue
            if o.net == net and net:
                if o.kind in ("pad", "via"):
                    same.append(i)
            else:
                by[round(R.gap(me, o)[1] + o.r + MARGIN, 5)].append(i)
        for d, idx in by.items():                              # 0.5 percent makes up for circles drawn with corners
            take.append(shapely.union_all(shapely.buffer(core[idx], d * 1.005, quad_segs=8)))
        for q, h in poured[lay]:
            if q.net != net:
                take.append(h.buffer((R.gap(me, q)[1] + MARGIN) * 1.005, 8))
        cu = g.intersection(inside).difference(unary_union(take)) if take else g.intersection(inside)
        cu = cu.buffer(-NECK / 2, 4).buffer(NECK / 2 * 1.001, 4).intersection(cu)
        out.append(f"poly|{lay}|{net}|{src}|{name}|||||{num(prio)}||||1|{pts}")
        mine = [h for q, h in poured[lay] if q.net == net]
        for p in getattr(cu, "geoms", [cu]):
            if p.geom_type != "Polygon" or p.area < ISLAND:
                continue
            shapely.prepare(p)
            if not (shapely.dwithin(p, core[same], rad[same]).any() if same else False) and not any(p.intersects(h) for h in mine):
                continue
            ids += 1
            poured[lay].append((me, p))
            ring = lambda c: "".join(f"{x:.5f},{y:.5f};" for x, y in list(c.coords)[:-1])
            out.append(f"pour|{lay}|{net}|{name}|{ids}||||||||||{src}")
            out.append(f"contour|{lay}|{net}||{ids}|||||||||s|" + ring(p.exterior))
            out += [f"contour|{lay}|{net}||{ids}|||||||||h|" + ring(h) for h in p.interiors]
    return out


def default_files():
    return sorted(COPPER.glob("*.psv"))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*", help="copper files, default all in tools/pcb/copper")
    ap.add_argument("-b", "--board", default=B.DUMP)
    ap.add_argument("-o", "--out", default=OUT)
    a = ap.parse_args(argv)
    files = a.files or default_files()
    rows, bad = merge(a.board, files)
    Path(a.out).write_text("\n".join(rows) + "\n", encoding="utf-8")
    c = collections.Counter(r.split("|", 1)[0] for r in rows)
    print(f"{a.out}: {len(files)} files, " + ", ".join(f"{c[k]} {k}" for k in ("pad", "track", "arc", "via", "poly", "pour")))
    for x in bad:
        print("  PROBLEM", x)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
