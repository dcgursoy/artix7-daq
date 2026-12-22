"""The rules of tools/pcb/rules/rules.txt for one object or for two objects, without Altium. Used by merge.py and clear.py.

A scope such as InNetClass('GND') And WithinRoom('ADQ_RM_U301') is turned into Python and evaluated for each kind of object once. As in
Altium the last rule of a kind that matches wins, and a clearance rule holds in both directions. The ADQ_Pref rules are guidance and
are left out. Classes and rooms come from classes.txt and rooms.txt beside rules.txt, so a change of the rules needs no change here."""
import re
import boardlib as B
from boardlib import LineString, Point, Polygon, collections, math, np, shapely

RULES = B.ROOT / "tools" / "pcb" / "rules"
BIT = {l: 1 << i for i, l in enumerate(B.CU)}
WORDS = "IsTrack IsArc IsVia IsPad IsFill IsRegion InPolygon IsKeepOut".split()
KEEP = "keep out"                 # the net name a keep out area gets here


class Obj:
    """core and r describe the copper: every point within r of the core. bits are its layers"""
    __slots__ = "kind net ref pin bits layer core r src x y w hole slot rooms fp rot".split()

    def __init__(s, kind, net, bits, core, r, src="", ref="", pin="", x=0.0, y=0.0, w=0.0, hole=0.0, slot=None, fp="", layer=""):
        s.kind, s.net, s.bits, s.core, s.r, s.src, s.ref, s.pin = kind, net, bits, core, r, src, ref, pin
        s.x, s.y, s.w, s.hole, s.slot, s.rooms, s.fp, s.layer = x, y, w, hole, slot, frozenset(), fp, layer

    def name(s):
        if s.kind == "pad":
            return f"{s.ref or 'hole'}.{s.pin}" if s.pin else s.ref or "hole"
        return s.kind if s.kind in ("via", "keepout") else f"{s.kind} {s.layer}"


def core_of_pad(p):
    c = Point(p.x, p.y)
    if p.shape == 1:
        r, l = min(p.w, p.h) / 2, abs(p.w - p.h) / 2
        if l < 1e-6:
            return c, r
        a = math.radians(p.rot + (90 if p.h > p.w else 0))
        return LineString([(p.x - l * math.cos(a), p.y - l * math.sin(a)), (p.x + l * math.cos(a), p.y + l * math.sin(a))]), r
    return p.geom, 0.0


def hole_core(p):
    """centre line of a drilled slot, or the centre of a round hole"""
    l = max(p.slot - p.hole, 0) / 2
    if l < 1e-6:
        return Point(p.x, p.y)
    a = math.radians(p.rot + p.slot_rot)
    return LineString([(p.x - l * math.cos(a), p.y - l * math.sin(a)), (p.x + l * math.cos(a), p.y + l * math.sin(a))])


class Rules:
    def __init__(s, folder=RULES):
        s.cls, s.rooms, s.kinds = collections.defaultdict(set), {}, collections.defaultdict(list)
        for l in (folder / "classes.txt").read_text(encoding="utf-8").splitlines():
            f = l.split("|")
            if f[0] == "N":
                s.cls[f[1]] = set(f[2].split())
        for l in (folder / "rooms.txt").read_text(encoding="utf-8").splitlines():
            f = l.split("|")
            if len(f) >= 6:
                s.rooms[f[0]] = tuple(map(float, f[2:6]))
        for l in (folder / "rules.txt").read_text(encoding="utf-8").splitlines():
            f = l.split("|")
            if len(f) > 6 and not f[1].startswith("ADQ_Pref"):
                s.kinds[f[2]].append((f[1], s._scope(f[3]), s._scope(f[4]), [float(v) if re.fullmatch(r"-?[\d.]+", v) else v for v in f[6:]]))
        s.of = collections.defaultdict(set)
        for c, ns in s.cls.items():
            for n in ns:
                s.of[n].add(c)
        s.cache, s.pairs = {}, {}

    @staticmethod
    def _scope(q):
        q = q or "All"
        parts = re.split(r"('[^']*')", q)
        for i in range(0, len(parts), 2):
            t = re.sub(r"\bAnd\b", " and ", parts[i], flags=re.I)
            t = re.sub(r"\bOr\b", " or ", t, flags=re.I)
            t = re.sub(r"\bNot\b", " not ", t, flags=re.I)
            parts[i] = re.sub(r"(?<![<>=])=(?!=)", "==", t)
        return compile("".join(parts).strip(), q, "eval")

    def _env(s, o):
        e = {w: False for w in WORDS}
        e[{"track": "IsTrack", "arc": "IsArc", "via": "IsVia", "pad": "IsPad", "fill": "IsFill", "region": "IsRegion", "pour": "InPolygon", "keepout": "IsKeepOut"}[o.kind]] = True
        c = s.of.get(o.net, ())
        e.update(All=True, HoleSize=o.hole if o.kind in ("pad", "via") else 0.0, AsMM=lambda v: v, Name=f"{o.ref}-{o.pin}",
                 InNetClass=lambda n: n in c, InNet=lambda n: n == o.net, InComponent=lambda n: n == o.ref and o.ref != "", HasFootprint=lambda n: n == o.fp,
                 WithinRoom=lambda n: n in o.rooms, OnLayer=lambda n: bool(BIT.get(n[:2], 0) & o.bits), InDifferentialPairClass=lambda n: False,
                 InNamedPolygon=lambda n: o.kind == "pour" and n == o.pin, IsPolygon=False)      # pin of a pour = name of its polygon
        return e

    def place(s, o, box=None):
        """notes the rooms that hold the whole object"""
        x0, y0, x1, y1 = box if box is not None else o.core.bounds
        o.rooms = frozenset(n for n, (a, b, c, d) in s.rooms.items() if x0 - o.r >= a - 1e-6 and y0 - o.r >= b - 1e-6 and x1 + o.r <= c + 1e-6 and y1 + o.r <= d + 1e-6)

    def match(s, o, kind):
        """bit masks of the rules whose first and whose second scope holds this object"""
        k = (kind, o.kind, o.net, o.ref, o.pin if o.kind in ("pad", "pour") else "", o.bits, o.rooms, o.hole)
        if k not in s.cache:
            env, a, b = s._env(o), 0, 0
            for i, (_, x, y, _) in enumerate(s.kinds[kind]):
                a |= bool(eval(x, {"__builtins__": {}}, env)) << i
                b |= bool(eval(y, {"__builtins__": {}}, env)) << i
            s.cache[k] = a, b
        return s.cache[k]

    def value(s, o, kind):
        """name and values of the rule of this kind that holds for one object"""
        a, _ = s.match(o, kind)
        r = s.kinds[kind][a.bit_length() - 1] if a else None
        return (r[0], r[3]) if r else (None, None)

    def gap(s, o, p):
        """clearance between two objects: rule name and mm"""
        (a, b), (c, d) = s.match(o, "clearance"), s.match(p, "clearance")
        r = s.kinds["clearance"][((a & d) | (b & c)).bit_length() - 1]
        return r[0], r[3][0]

    def reach(s, o):
        """the largest clearance this object can ask for by its first scope"""
        a, _ = s.match(o, "clearance")
        return max((r[3][0] for i, r in enumerate(s.kinds["clearance"]) if a >> i & 1), default=0.0)


def objects(bd, rules, pours=True):
    """every piece of copper of a board, and its keep outs"""
    out, fp = [], {r: c[4] for r, c in bd.comps.items()}
    for p in bd.pads:
        core, r = core_of_pad(p)
        out.append(Obj("pad", p.net, sum(BIT[l] for l in p.layers), core, r, p.src, p.ref, p.name, p.x, p.y, min(p.w, p.h), p.hole,
                       hole_core(p) if p.hole else None, fp.get(p.ref, ""), "/".join(sorted(p.layers)) if len(p.layers) == 1 else ""))
    for v in bd.vias:
        c = Point(v.x, v.y)
        out.append(Obj("via", v.net, sum(BIT[l] for l in B.layers_of(v)), c, v.d / 2, v.src, x=v.x, y=v.y, w=v.d, hole=v.hole, slot=c))
    for t in bd.tracks:
        if not t.pour or pours:
            m = t.line.interpolate(0.5, normalized=True)
            kind = "pour" if t.pour else "track" if len(t.line.coords) == 2 else "arc"
            out.append(Obj(kind, t.net, BIT[t.layer], t.line, t.w / 2, t.src, x=m.x, y=m.y, w=t.w, layer=t.layer))
    for a in bd.areas:
        if a.kind == "pour" and not pours:
            continue
        c = a.geom.representative_point()
        out.append(Obj(a.kind, a.net, BIT[a.layer], a.geom, 0.0, a.src, a.owner if a.kind != "pour" else "", a.owner, c.x, c.y, layer=a.layer))
    for l, g in bd.keepouts:
        c = g.representative_point()
        out.append(Obj("keepout", KEEP, BIT.get(l, 63), g, 0.0, x=c.x, y=c.y))
    if out:
        for o, b in zip(out, shapely.bounds(np.array([o.core for o in out]))):
            rules.place(o, b)
    return out
