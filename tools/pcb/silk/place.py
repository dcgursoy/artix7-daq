"""Places the silkscreen texts: designators, labels for people, the pin list of J301 and the title. Writes silk.psv for apply_silk.pas.

    uv run --no-project --with numpy --with shapely --with scipy python tools/pcb/silk/place.py [board.psv]

Text sizes come from silk_sizes.psv, measured in Altium by measure.pas (sans serif stroke font, 0.15 mm line, ink height as listed).
A designator is shown only at a spot that is legal and clearly belongs to its part. The others are hidden and stand on the assembly drawing.
A text is a box here, which is Altium's box without its margin of half a line width."""
import collections, csv, math, re, sys, time
from pathlib import Path
import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix
from shapely import STRtree
from shapely.geometry import LineString, MultiPoint, Point, box
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "checks"))
import boardlib as B

WORK = Path(r"C:\Users\Public\altium_mcp\artix7")
MASK, TO_MASK, TO_SILK, EDGE = 0.05, 0.15, 0.15, 0.30        # mm: mask expansion, silk to mask opening, ink to ink, ink to board edge
SLACK = 0.012                                                # mm, more than Altium's rounding
GAPS, SLIDE, FAR = (0.0, 0.15, 0.35, 0.6, 0.9, 1.25), 0.25, 1.3
WEIGHT = {"J": 100, "U": 100, "SW": 100, "TP": 60, "D": 80, "Y": 80, "L": 70, "FB": 30, "C": 12, "R": 12}
KEEP = 28                                                    # candidates per text

dump = sys.argv[1] if len(sys.argv) > 1 else B.DUMP
rows = [l.rstrip("\n").split("|") for l in open(dump, encoding="utf-8")]
f = lambda v: float(v or 0)
size = {}
for l in open(WORK / "silk_sizes.psv", encoding="utf-8"):
    t = l.rstrip("\n").split("|")
    margin = f(t[7]) / 2
    size[(f(t[0]), t[1])] = (f(t[2]) - 2 * margin, f(t[0]), f(t[6]), f(t[7]))        # ink width, ink height, Altium size, line

side, own, body, outline = {}, collections.defaultdict(list), {}, None
solid = {"L1": [], "L6": []}                                 # what no text may touch: (geometry, extra gap)
pts = collections.defaultdict(list)
for t in rows:
    if t[0] == "comp":
        side[t[3]] = t[1]
    elif t[0] == "outline":
        outline = B.outline_poly(t[14])
for t in rows:
    if t[0] == "pad":
        g = B.pad_shape(f(t[5]), f(t[6]), f(t[9]), f(t[10]), f(t[11]), int(t[13] or 2)).buffer(MASK)
        if t[4].startswith("MH"):
            g = Point(f(t[5]), f(t[6])).buffer(3.5)          # head of an M3 screw with washer
        elif t[4].startswith("FID"):
            g = Point(f(t[5]), f(t[6])).buffer(1.5)
        for l in ("L1", "L6") if t[1] == "ALL" else (t[1],):
            solid[l].append((g, TO_MASK))
        if t[3]:
            own[t[3]].append(g.buffer(TO_MASK - TO_SILK))
    elif t[1] in ("Top Overlay", "Bottom Overlay"):
        l = "L1" if t[1][0] == "T" else "L6"
        if t[0] == "track":
            g = LineString([(f(t[5]), f(t[6])), (f(t[7]), f(t[8]))]).buffer(f(t[9]) / 2)
        else:
            g = LineString(B.arc_pts(f(t[5]), f(t[6]), f(t[10]), f(t[7]), f(t[8]), 10)).buffer(f(t[9]) / 2)
        solid[l].append((g, TO_SILK))
        if t[3]:
            own[t[3]].append(g)
    elif t[0] == "track" and t[1] == "Mechanical Layer 13" and t[3]:
        pts[t[3]] += [(f(t[5]), f(t[6])), (f(t[7]), f(t[8]))]
body = {r: MultiPoint(p).convex_hull for r, p in pts.items()}
for r, g in body.items():
    solid[side[r]].append((g, 0.0))
vias = STRtree([Point(f(t[5]), f(t[6])).buffer(f(t[9]) / 2) for t in rows if t[0] == "via"])
inner = outline.buffer(-EDGE)
cls = lambda r: re.match(r"[A-Z]+", r).group()
refs = {l: [r for r in body if side[r] == l] for l in ("L1", "L6")}
rtree = {l: STRtree([body[r] for r in refs[l]]) for l in refs}
SIDES = ("above", "below", "right", "left")
Text = collections.namedtuple("Text", "key kind text layer ink weight anchor sides")
Cand = collections.namedtuple("Cand", "cost x y rot geom")


def free(layer, g):
    if not inner.contains(g):
        return False
    s = trees[layer]
    return not any(g.distance(solid[layer][i][0]) < solid[layer][i][1] + SLACK for i in s.query(g.buffer(0.2)))


def candidates(t, far, peers):
    """legal boxes beside the anchor, cheapest first. peers are the classes the text must not seem to belong to"""
    w, h = size[(t.ink, t.text)][:2]
    hull = MultiPoint([c for g in own[t.anchor] for c in g.exterior.coords]).union(body[t.anchor]).bounds
    out, me = [], body[t.anchor]
    for rot in (0, 90):
        a, b = (w, h) if rot == 0 else (h, w)
        for gap in [g for g in GAPS if g <= far] + ([1.7, 2.3, 3.0] if far > 2 else []):
            d = gap + TO_SILK + SLACK
            for s in t.sides:
                along, cross = (a, b) if s < 2 else (b, a)
                lo, hi = (hull[0], hull[2]) if s < 2 else (hull[1], hull[3])
                mid, reach = (lo + hi) / 2, max((hi - lo) / 2, (along - (hi - lo)) / 2) + 0.3
                step = SLIDE / 2 if cls(t.anchor) == "TP" else SLIDE
                n = int(reach / step)
                for k in range(-n, n + 1):
                    u = mid + k * step
                    x, y = [(u, hull[3] + d + b / 2), (u, hull[1] - d - b / 2), (hull[2] + d + a / 2, u), (hull[0] - d - a / 2, u)][s]
                    g = box(x - a / 2, y - b / 2, x + a / 2, y + b / 2)
                    if not free(t.layer, g):
                        continue
                    mine, near = g.distance(me), 9.0
                    c = g.centroid
                    cm = c.distance(me)
                    bad = 0.0
                    for i in rtree[t.layer].query(g.buffer(2.0)):
                        r = refs[t.layer][i]
                        if r == t.anchor:
                            continue
                        o, co = g.distance(body[r]), c.distance(body[r])
                        if cls(r) in peers:
                            if o < mine + 0.10 or co < cm + 0.05:
                                bad = 99
                                break
                            if o < mine + 0.35:
                                bad += 1.0
                        elif o < mine - 0.05:
                            bad += 0.8
                    if bad >= 99:
                        continue
                    cost = 1.2 * gap + 0.6 * abs(k * step) / max(reach, 0.5) + bad + 0.25 * (rot == 90) + 0.15 * (s == 1) + 0.04 * len(vias.query(g, "intersects"))
                    out.append(Cand(cost, x, y, rot, g))
    out.sort(key=lambda c: c.cost)
    keep = []
    for c in out:                                            # spread out: near twins of a better one bring nothing
        if all(abs(c.x - q.x) + abs(c.y - q.y) > 0.3 or c.rot != q.rot for q in keep):
            keep.append(c)
        if len(keep) == KEEP:
            break
    return keep


t0 = time.time()
trees = {l: STRtree([g for g, _ in solid[l]]) for l in solid}
fixed, texts = [], []
# pin list of J301 in the two lines below its shroud, in the order of its two pin rows
pin = {t[4]: (f(t[5]), f(t[6]), t[2]) for t in rows if t[0] == "pad" and t[3] == "J301"}
for n, (x, y, net) in pin.items():
    m = re.match(r"HDR_IO(\d+)", net)
    s = m.group(1) if m else net.lstrip("+")
    w = size[(1.0, s)][0]
    yy = 2.01 if int(n) % 2 == 0 else 0.845
    fixed.append((s, 1.0, "L1", x, yy, 0, box(x - w / 2, yy - 0.5, x + w / 2, yy + 0.5)))
for s, yy in (("2-24", 2.01), ("1-23", 0.845)):
    w = size[(1.0, s)][0]
    fixed.append((s, 1.0, "L1", 38.0 + w / 2, yy, 0, box(38.0, yy - 0.5, 38.0 + w, yy + 0.5)))
for l in csv.DictReader(open(HERE / "labels.csv", encoding="utf-8")):
    ink = f(l["size"])
    if l["place"].startswith("at"):
        x, y = map(float, l["place"].split()[1:])
        w = size[(ink, l["text"])][0]
        fixed.append((l["text"], ink, "L1", x + w / 2, y + ink / 2, 0, box(x, y, x + w, y + ink)))
    else:
        texts.append(Text(f"label {l['text']}", "text", l["text"], side[l["anchor"]], ink, 90 if l["anchor"].startswith("TP") else 200, l["anchor"],
                          [SIDES.index(l["place"])] if l["place"] in SIDES else range(4)))
for s, ink, lay, x, y, rot, g in fixed:
    if not free(lay, g):
        hit = [solid[lay][i][0].bounds for i in trees[lay].query(g.buffer(0.2)) if g.distance(solid[lay][i][0]) < solid[lay][i][1] + SLACK]
        print("BLOCKED fixed text", s, x, y, "board edge" if not hit else hit[:3])
for s, ink, lay, x, y, rot, g in fixed:
    solid[lay].append((g, TO_SILK))
trees = {l: STRtree([g for g, _ in solid[l]]) for l in solid}
for r in sorted(body):
    texts.append(Text(r, "des", r, side[r], 1.0, WEIGHT[cls(r)], r, range(4)))
cand = []
for t in texts:
    big = cls(t.anchor) in ("J", "U", "SW", "L", "Y", "D", "TP")
    peers = {cls(t.anchor)} if t.kind == "des" else {"J", "SW", "D", "TP"}
    cand.append(candidates(t, FAR if cls(t.anchor) == "TP" else 3.0 if big or t.kind == "text" else FAR, peers))
none = [t.key for t, c in zip(texts, cand) if not c]
print(f"{len(texts)} texts, {len(none)} without any legal spot, {sum(map(len, cand))} candidates, {time.time() - t0:.0f} s")

# one variable per candidate. For a candidate a and another text j: x_a + sum(candidates of j that hit a) <= 1
start = np.cumsum([0] + [len(c) for c in cand])
flat = [(i, c) for i, cs in enumerate(cand) for c in cs]
tree = STRtree([c.geom for _, c in flat])
R, C, nrow = [], [], 0
for i, cs in enumerate(cand):
    if cs:
        R += [nrow] * len(cs); C += range(start[i], start[i + 1]); nrow += 1
for a, (i, c) in enumerate(flat):
    hit = collections.defaultdict(list)
    for b in tree.query(c.geom.buffer(TO_SILK + SLACK)):
        j, d = flat[b]
        if j != i and texts[i].layer == texts[j].layer and c.geom.distance(d.geom) < TO_SILK + SLACK:
            hit[j].append(b)
    for j, bs in hit.items():
        if j > i or len(bs) > 1:
            R += [nrow] * (len(bs) + 1); C += [a] + bs; nrow += 1
A = coo_matrix((np.ones(len(R)), (R, C)), shape=(nrow, len(flat))).tocsr()
gain = np.array([texts[i].weight - min(c.cost, 6) for i, c in flat])
res = milp(-gain, constraints=LinearConstraint(A, -np.inf, 1), integrality=np.ones(len(flat)), bounds=Bounds(0, 1), options={"time_limit": 45, "mip_rel_gap": 0.002})
print(f"{nrow} rows, {res.message[:60]}, gap {getattr(res, 'mip_gap', 0):.4f}, {time.time() - t0:.0f} s")
pick = {flat[a][0]: flat[a][1] for a in np.flatnonzero(res.x > 0.5)}

out = ["kind|text|owner|side|x|y|rot|size|line|show"]         # x y is the middle of the ink
for i, t in enumerate(texts):
    _, _, sz, ln = size[(t.ink, t.text)]
    if i in pick:
        c = pick[i]
        out.append(f"{t.kind}|{t.text}|{t.anchor}|{t.layer}|{c.x:.4f}|{c.y:.4f}|{c.rot}|{sz}|{ln}|1")
    elif t.kind == "des":
        out.append(f"des|{t.text}|{t.anchor}|{t.layer}|||0|{sz}|{ln}|0")
for s, ink, lay, x, y, rot, g in fixed:
    _, _, sz, ln = size[(ink, s)]
    out.append(f"text|{s}||{lay}|{x:.4f}|{y:.4f}|{rot}|{sz}|{ln}|1")
(HERE / "silk.psv").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
tot, got, miss = collections.Counter(), collections.Counter(), collections.defaultdict(list)
for i, t in enumerate(texts):
    k = cls(t.text) if t.kind == "des" else "label"
    tot[k] += 1
    got[k] += i in pick
    if i not in pick:
        miss[k].append(t.text)
print("shown", ", ".join(f"{k} {got[k]} of {tot[k]}" for k in tot), "| designators", sum(got[k] for k in got if k != "label"), "of", len(body))
for k in miss:
    if k not in "CR":
        print("  hidden", k, " ".join(miss[k]))
