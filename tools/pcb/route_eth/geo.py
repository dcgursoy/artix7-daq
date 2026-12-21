"""Pads, courtyards and shapes of the board for the Ethernet block, with moved parts applied. Reads board.psv once."""
import collections, json, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))
from shapely.geometry import Polygon, Point, LineString, box
from shapely.affinity import rotate, translate
from shapely.ops import unary_union
import boardlib as B

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DUMP = B.DUMP
BIG = {"U301", "U701", "U203", "J701", "Y701", "U107", "U501", "U401", "J301"}
P = collections.namedtuple("P", "ref name net layer x y w h rot hole shape geom")
arc_pts = B.arc_pts


def rows():
    for line in open(DUMP, encoding="utf-8", errors="replace"):
        r = line.rstrip("\r\n").split("|")
        if len(r) == 15:
            yield r


def load(moves=None):
    """moves: ref -> (x, y, rot)"""
    moves, comps, pads, cy = moves or {}, {}, [], collections.defaultdict(list)
    for r in rows():
        if r[0] == "comp":
            comps[r[3]] = (float(r[5]), float(r[6]), float(r[11] or 0), r[1])
    def tf(ref, x, y):
        if ref not in moves:
            return x, y, 0.0
        cx, cy_, cr, _ = comps[ref]
        nx, ny, nr = moves[ref]
        a = math.radians(nr - cr)
        dx, dy = x - cx, y - cy_
        return nx + dx * math.cos(a) - dy * math.sin(a), ny + dx * math.sin(a) + dy * math.cos(a), nr - cr
    for r in rows():
        if r[0] == "pad" and r[1] in ("L1", "L6", "ALL"):
            x, y, dr = tf(r[3], float(r[5]), float(r[6]))
            w, h, rot = float(r[9]), float(r[10]), float(r[11] or 0) + dr
            pads.append(P(r[3], r[4], r[2], r[1], round(x, 5), round(y, 5), w, h, rot, float(r[12] or 0), int(r[13]), B.pad_shape(x, y, w, h, rot, int(r[13]))))
        elif r[0] == "track" and r[1] == "Mechanical Layer 15" and r[3]:
            p, q = tf(r[3], float(r[5]), float(r[6]))[:2], tf(r[3], float(r[7]), float(r[8]))[:2]
            cy[r[3]] += [p, q]
    court = {}
    for ref, c in cy.items():
        xs, ys = [p[0] for p in c], [p[1] for p in c]
        court[ref] = dict(geom=box(min(xs), min(ys), max(xs), max(ys)), layer=comps[ref][3])
    return dict(comps=comps, pads=pads, courtyards=court)


def l4_shapes():
    d = json.load(open(ROOT / "docs" / "layout" / "l4_regions.json"))["regions"]
    return [(k, [[tuple(p) for p in v]]) for k, v in d.items()]


def read_psv(f):
    for line in open(f, encoding="utf-8"):
        r = line.rstrip("\r\n").split("|")
        if len(r) == 15 and r[0] in ("track", "arc", "via", "poly", "cutout", "move"):
            yield r


def moves_of(files):
    m = {}
    for f in files:
        for r in read_psv(f):
            if r[0] == "move":
                m[r[3]] = (float(r[5]), float(r[6]), float(r[11] or 0))
    return m
