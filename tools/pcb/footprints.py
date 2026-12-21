"""Footprints as data -> a create_footprints_batch spec for Altium.

Inputs:
  docs/part_verification/phase3/*.json  land patterns read from manufacturer documents
                                         (one list of footprint objects per file; format in
                                         the Phase 4 brief, kept in the design log)
  LOCAL below                            footprints that have no datasheet (test pad,
                                         mounting hole): engineering choices, D-024
Output:
  tools/pcb/footprints_spec.txt          one record per line, coordinates in mils
  tools/pcb/footprints_heights.tsv       footprint <TAB> max height in mm, for set_heights.pas

What this script adds to the manufacturer's copper (the same for every footprint):
  * silkscreen: the body outline on Top Overlay, 0.15 mm wide, clipped so it stays
    SILK_CLR (0.3 mm) from any pad copper: with the 0.05 mm mask expansion and half the
    line width that leaves 0.175 mm to the mask opening, above the 0.15 mm silk-to-mask rule;
  * a pin-1 dot (0.3 mm) on Top Overlay beside pad "1" (cathode on diodes and LEDs, "+" on
    the polarised capacitor), outside the body, also kept clear of pads;
  * the body outline on Mechanical 13 (assembly) and a courtyard on Mechanical 15:
    the union of pads and body, plus 0.25 mm, grown to hold the pin-1 dot and any region;
    the 0.05 mm line lies inside that boundary (courtyard_box, GaN design log D-028, carried over);
  * manufacturer stencil apertures, when given, as regions on Top Paste; the pad's own
    paste opening is then removed (manual paste expansion of -PASTE_KILL).

Run from the project folder:  uv run tools/pcb/footprints.py
"""

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "docs" / "part_verification" / "phase3"
OUT = Path(__file__).with_name("footprints_spec.txt")
HEIGHTS = Path(__file__).with_name("footprints_heights.tsv")
LIB = ROOT / "Artix7_DAQ.PcbLib"

MIL = 1 / 0.0254          # mils per mm
# Layer names as create_footprints_batch reads them (tested 2026-12-06): "Multi Layer",
# "Keep Out Layer", "Mechanical Layer 13". The displayed names ("Multi-Layer",
# "Keep-Out Layer", "Mechanical 13") silently land on No Layer.
SILK_W = 0.15             # mm, JLCPCB legend line minimum
SILK_CLR = 0.30           # mm, silk line centre to pad copper
COURTYARD = 0.25          # mm beyond pads and body
CY_LINE = 0.05            # mm, courtyard line width (drawn inside the courtyard boundary)
DOT_R = 0.15              # mm, pin-1 dot outer radius (0.075 mm arc, 0.15 mm line)
DOT_MARGIN = 0.05         # mm, courtyard beyond the pin-1 dot
PASTE_KILL = 4.0          # mm of negative paste expansion: removes the pad's own opening
MASK_KILL = 4.0           # mm of negative mask expansion: copper under mask (no opening)
SHAPE = {"round": 1, "oval": 1, "rect": 2, "roundrect": 9}
NO_PIN1 = {"RES", "CAP", "FB", "NTC", "IND", "TVS_BIDIR"}   # non-polarised two-pin parts: no dot

# Footprints with no part datasheet (engineering choices carried over from the GaN project)
LOCAL = [
    {"footprint": "TP_SMD_1R0", "parts": ["test pad"], "symbol": "TP",
     "land_pattern_status": "ENGINEERING CHOICE",
     "source": {"doc": "Carried over from the GaN project (its D-024): 1.0 mm round SMD test pad"},
     "pads": [{"name": "1", "x": 0, "y": 0, "w": 1.0, "h": 1.0, "shape": "round", "layer": "top"}],
     "body": {"x": 1.0, "y": 1.0, "h_max": 0.0}, "no_silk": True},
]


def mils(v):
    return f"{v * MIL:.3f}"


def pad_box(p, grow=0.0):
    """Axis-aligned box of a pad (rotation 0/90/180/270; other angles use the bounding circle)."""
    w, h = p["w"], p["h"]
    rot = (p.get("rot") or 0) % 180
    if rot == 90:
        w, h = h, w
    elif rot not in (0, 90):
        w = h = math.hypot(w, h)
    return (p["x"] - w / 2 - grow, p["y"] - h / 2 - grow, p["x"] + w / 2 + grow, p["y"] + h / 2 + grow)


def clip_segment(a, b, fixed, horizontal, boxes):
    """Parts of the segment [a, b] (at y=fixed if horizontal, else x=fixed) outside every box."""
    keep = [(min(a, b), max(a, b))]
    for x0, y0, x1, y1 in boxes:
        lo, hi, c0, c1 = (x0, x1, y0, y1) if horizontal else (y0, y1, x0, x1)
        if not (c0 < fixed < c1):
            continue
        nxt = []
        for s, e in keep:
            if hi <= s or lo >= e:
                nxt.append((s, e))
                continue
            if lo > s:
                nxt.append((s, lo))
            if hi < e:
                nxt.append((hi, e))
        keep = nxt
    return [(s, e) for s, e in keep if e - s >= 0.2]


def pad_record(p):
    hole = p.get("hole")
    if p.get("layer") == "multi" or hole:
        layer = "Multi Layer"
    elif p.get("layer") == "bottom":
        layer = "Bottom Layer"            # e.g. the edge SMA's bottom ground legs
    elif p.get("layer") in (None, "top"):
        layer = "Top Layer"
    else:
        raise SystemExit(f"unknown pad layer {p.get('layer')!r} on pad {p.get('name')!r}")
    plated = 1 if (hole is None or hole.get("plated", True)) else 0
    hsize = mils(hole["d"]) if hole else "0"
    htype, hwidth, hrot = "0", "0", "0"          # an empty hole-width field makes the pad fail (tested)
    if hole and hole.get("slot_len"):
        htype, hwidth = "2", mils(hole["slot_len"])
        hrot = "90" if p["h"] > p["w"] else "0"      # at 0 Altium runs a slot along X. J101 was wrong until Dec 21
    shape = SHAPE[p.get("shape", "rect")]
    corner = str(int(round(p.get("corner_pct") or 0))) if shape == 9 else ""
    fields = [p["name"], mils(p["x"]), mils(p["y"]), str(p.get("rot") or 0), layer, str(plated),
              hsize, htype, hwidth, hrot, mils(p["w"]), mils(p["h"]), str(shape), corner]
    paste_kill = p.get("_paste_kill") or p.get("no_paste")
    mask = None
    if p.get("no_mask"):
        mask = -MASK_KILL                 # copper under solder mask: no opening at all
    elif p.get("mask_exp") is not None:
        mask = p["mask_exp"]
    if paste_kill or mask is not None:
        if fields[-1] == "":
            fields[-1] = "0"
        # mode|mid_x|mid_y|mid_shape|bot_x|bot_y|bot_shape|paste_mode|paste_expansion|mask_mode|mask_expansion
        fields += ["", "", "", "", "", "", "",
                   "2" if paste_kill else "1", mils(-PASTE_KILL) if paste_kill else "0",
                   "2" if mask is not None else "1", mils(mask) if mask is not None else "0"]
    return "PAD|" + "|".join(fields)


def footprint_records(fp):
    out = [f"FOOTPRINT|{fp['footprint']}|{describe(fp)}"]
    pads = [dict(p) for p in fp["pads"]]
    openings = fp.get("mask_openings") or []
    if openings:                          # solder-mask-defined land pattern (e.g. EPC): the pads
        masked = {o["pad"] for o in openings}   # are copper only, openings drawn explicitly
        for p in pads:
            if p["name"] in masked:
                p["no_mask"] = True
    # paste: manufacturer stencil apertures. An empty or missing list means the manufacturer
    # gives none, so every SMD pad keeps its own 1:1 paste opening. A pad that must have no
    # paste says so itself with "no_paste": true. (The GaN version read an empty list as
    # "no paste at all"; this board's data uses the meaning above.)
    paste = fp.get("paste") or []
    # an aperture identical to its pad adds nothing: drop it so the pad keeps its own
    # paste opening with the pad's shape (rounded corners stay rounded)
    def same(a, p):
        return (abs(a["x"] - p["x"]) < 1e-3 and abs(a["y"] - p["y"]) < 1e-3 and
                {round(a["w"], 3), round(a["h"], 3)} == {round(p["w"], 3), round(p["h"], 3)})
    paste = [a for a in paste if not any(same(a, p) for p in pads if not p.get("hole"))]
    if paste:
        for p in pads:
            if any(inside(a, p) for a in paste):
                p["_paste_kill"] = True
    for p in pads:
        out.append(pad_record(p))
    for a in paste:
        x0, y0 = a["x"] - a["w"] / 2, a["y"] - a["h"] / 2
        x1, y1 = a["x"] + a["w"] / 2, a["y"] + a["h"] / 2
        out.append("REGION|Top Paste|0|" + "|".join(mils(v) for v in (x0, y0, x1, y0, x1, y1, x0, y1)))
    for o in openings:
        x0, y0, x1, y1 = o["x"] - o["w"] / 2, o["y"] - o["h"] / 2, o["x"] + o["w"] / 2, o["y"] + o["h"] / 2
        out.append("REGION|Top Solder Mask|0|" + "|".join(mils(v) for v in (x0, y0, x1, y0, x1, y1, x0, y1)))
    for layer, kind, (x0, y0, x1, y1) in fp.get("regions", []):
        out.append(f"REGION|{layer}|{kind}|" + "|".join(mils(v) for v in (x0, y0, x1, y0, x1, y1, x0, y1)))
    bx, by = fp["body"]["x"] / 2, fp["body"]["y"] / 2
    boxes = [pad_box(p, SILK_CLR) for p in pads]
    # silkscreen body outline, clipped around pads
    if not fp.get("no_silk"):
        for (a, b, f, horiz) in ((-bx, bx, by, True), (-bx, bx, -by, True),
                                 (-by, by, -bx, False), (-by, by, bx, False)):
            for s, e in clip_segment(a, b, f, horiz, boxes):
                pts = (s, f, e, f) if horiz else (f, s, f, e)
                out.append("TRACK|" + "|".join(mils(v) for v in pts) + f"|{mils(SILK_W)}|Top Overlay")
        dot = pin1_for(fp)
        if dot:
            out.append(f"ARC|{mils(dot[0])}|{mils(dot[1])}|{mils(0.075)}|0|360|{mils(0.15)}|Top Overlay")
    # assembly outline (Mechanical 13)
    for pts in ((-bx, by, bx, by), (bx, by, bx, -by), (bx, -by, -bx, -by), (-bx, -by, -bx, by)):
        out.append("TRACK|" + "|".join(mils(v) for v in pts) + f"|{mils(0.1)}|Mechanical Layer 13")
    if fp.get("keepout_d"):
        # copper keep-out on every layer under the screw head (32-gon, outside the circle)
        k = fp["keepout_d"] / 2 / math.cos(math.pi / 32)
        ring = []
        for i in range(32):
            t = 2 * math.pi * i / 32
            ring += [k * math.cos(t), k * math.sin(t)]
        out.append("REGION|Keep Out Layer|0|" + "|".join(mils(v) for v in ring))
    # courtyard (Mechanical 15): the line is drawn inside the boundary, so its outer edge is
    # the courtyard and two courtyards that touch do not overlap by the line width
    cx0, cy0, cx1, cy1 = courtyard_box(fp)
    h = CY_LINE / 2
    cx0, cy0, cx1, cy1 = cx0 + h, cy0 + h, cx1 - h, cy1 - h
    for pts in ((cx0, cy1, cx1, cy1), (cx1, cy1, cx1, cy0), (cx1, cy0, cx0, cy0), (cx0, cy0, cx0, cy1)):
        out.append("TRACK|" + "|".join(mils(v) for v in pts) + f"|{mils(CY_LINE)}|Mechanical Layer 15")
    return out


def pin1_for(fp):
    """Centre of the footprint's pin-1 dot, or None (no silkscreen, a non-polarised part, or a
    single pad such as the wire pads)."""
    if fp.get("no_silk") or fp.get("symbol") in NO_PIN1:
        return None
    if len({p["name"] for p in fp["pads"] if p["name"]}) < 2:
        return None
    if fp.get("pin1_xy"):
        x, y = fp["pin1_xy"]
        if any(b[0] - 0.1 < x < b[2] + 0.1 and b[1] - 0.1 < y < b[3] + 0.1
               for b in (pad_box(p, SILK_CLR) for p in fp["pads"])):
            raise SystemExit(f"{fp['footprint']}: pin-1 dot at {fp['pin1_xy']} is too close to a pad")
        return (x, y)
    bx, by = fp["body"]["x"] / 2, fp["body"]["y"] / 2
    return pin1_dot(fp["pads"], bx, by, [pad_box(p, SILK_CLR) for p in fp["pads"]])


def courtyard_box(fp):
    """The courtyard boundary (outer edge of its line), footprint coordinates in mm: pads and
    body plus COURTYARD, grown to hold the pin-1 dot (plus DOT_MARGIN) and every region of the
    footprint. Placement keeps courtyards apart, so no neighbour can sit on any of this part's
    copper, silkscreen or keep-out (Altium's component clearance without 3D bodies measures
    the box of all of a footprint's primitives, GaN design log D-028, carried over)."""
    if fp.get("keepout_d"):
        r = fp["keepout_d"] / 2
        return (-r, -r, r, r)
    bx, by = fp["body"]["x"] / 2, fp["body"]["y"] / 2
    xs0, ys0, xs1, ys1 = zip(*[pad_box(p) for p in fp["pads"]])
    cx0 = min(min(xs0), -bx) - COURTYARD
    cy0 = min(min(ys0), -by) - COURTYARD
    cx1 = max(max(xs1), bx) + COURTYARD
    cy1 = max(max(ys1), by) + COURTYARD
    dot = pin1_for(fp)
    if dot:
        g = DOT_R + DOT_MARGIN
        cx0, cy0 = min(cx0, dot[0] - g), min(cy0, dot[1] - g)
        cx1, cy1 = max(cx1, dot[0] + g), max(cy1, dot[1] + g)
    for _layer, _kind, (x0, y0, x1, y1) in fp.get("regions", []):
        cx0, cy0, cx1, cy1 = min(cx0, x0), min(cy0, y0), max(cx1, x1), max(cy1, y1)
    return (cx0, cy0, cx1, cy1)


def inside(a, p):
    x0, y0, x1, y1 = pad_box(p)
    return x0 - 1e-6 <= a["x"] <= x1 + 1e-6 and y0 - 1e-6 <= a["y"] <= y1 + 1e-6


def pin1_dot(pads, bx, by, boxes):
    """A dot just outside the body, next to pad '1', clear of every pad."""
    one = next((p for p in pads if p["name"] == "1"), None)
    if one is None:
        return None
    px, py = one["x"], one["y"]
    # push outward from the body centre along the dominant axis of pad 1, then try the
    # nearest body corner; each candidate steps outward until it clears every pad
    # (EPC2367: the copper overhangs the body on all sides, so 0.35 mm is not enough)
    if abs(px) / max(bx, 1e-3) >= abs(py) / max(by, 1e-3):
        dirs = [((math.copysign(max(bx, abs(px) + one["w"] / 2), px), py), (math.copysign(1, px), 0))]
    else:
        dirs = [((px, math.copysign(max(by, abs(py) + one["h"] / 2), py)), (0, math.copysign(1, py)))]
    sx, sy = math.copysign(1, px or -1), math.copysign(1, py or 1)
    dirs.append(((sx * bx, sy * by), (sx * 0.7071, sy * 0.7071)))
    for (x0, y0), (dx, dy) in dirs:
        for k in range(12):
            d = 0.35 + 0.1 * k
            x, y = x0 + dx * d, y0 + dy * d
            if all(not (b[0] - 0.1 < x < b[2] + 0.1 and b[1] - 0.1 < y < b[3] + 0.1) for b in boxes):
                return (x, y)
    return None


def describe(fp):
    src = fp.get("source", {})
    status = fp.get("land_pattern_status", "")
    parts = ", ".join(fp.get("parts", []))
    text = f"{parts}; {status}; {src.get('doc', '')} {src.get('rev', '')} {src.get('land_pattern_page', '')}"
    return text.replace("|", "/").strip()[:250]


def _grid_paste(cx, cy, n, size, pitch):
    off = (n - 1) / 2
    return [{"x": cx + (i - off) * pitch, "y": cy + (j - off) * pitch, "w": size, "h": size}
            for i in range(n) for j in range(n)]


def _keep_existing_paste(fp):
    """Paste regions for every pad that has none in fp['paste'] yet: the pad itself, 1:1."""
    have = fp.get("paste") or []
    out = list(have)
    for p in fp["pads"]:
        if p.get("hole") or p.get("no_paste") or p.get("no_mask"):
            continue
        if not any(inside(a, p) for a in have):
            out.append({"x": p["x"], "y": p["y"], "w": p["w"], "h": p["h"]})
    return out


DERIVED = []     # footprints derived from another, none yet for this board


OVERRIDES = {}   # part-specific changes, none yet for this board


def load():
    fps = list(LOCAL)
    for f in sorted(SRC.glob("*.json")):
        fps += json.loads(f.read_text(encoding="utf-8"))
    fps = [OVERRIDES[fp["footprint"]](fp) if fp["footprint"] in OVERRIDES else fp for fp in fps]
    fps += [make(next(f for f in fps if f["footprint"] == base)) for base, make in DERIVED]
    names = [fp["footprint"] for fp in fps]
    dup = {n for n in names if names.count(n) > 1}
    if dup:
        raise SystemExit(f"duplicate footprint names: {sorted(dup)}")
    return fps


def write_heights_script(fps):
    """set_heights.pas: each footprint's Height = the maximum body height from its document,
    so Altium's height rules (MEC-5) can check placed parts."""
    L = ["// Generated by tools/pcb/footprints.py: sets each footprint's Height (max body height).",
         "var", "    Lib, Comp : IDispatch;", "    Map : TStringList;", "    i, n : Integer;",
         "    Nm : String;",
         f"Lib := PCBServer.GetPCBLibraryByPath('{LIB}');", "Map := TStringList.Create;"]
    L += [f"Map.Add('{fp['footprint']}={float(fp['body'].get('h_max', 0)):.3f}');" for fp in fps]
    L += ["n := 0;", "for i := 0 to Map.Count - 1 do", "begin", "    Nm := Map.Names[i];",
          "    Comp := Lib.GetComponentByName(Nm);", "    if Comp <> nil then", "    begin",
          "        Comp.Height := MM(ParseNum(Map.ValueFromIndex[i]));", "        n := n + 1;",
          "    end", "    else", "        ResultText := ResultText + 'missing ' + Nm + #13#10;", "end;",
          "Map.Free;", f"SaveDoc('{LIB}');", "ResultText := ResultText + IntToStr(n) + ' heights set';"]
    Path(__file__).with_name("set_heights.pas").write_text("\n".join(L) + "\n", encoding="utf-8")


def main(names=()):
    """Write the spec for every footprint, or only the named ones (the heights files
    always cover every footprint)."""
    fps = load()
    chosen = [fp for fp in fps if not names or fp["footprint"] in names]
    unknown = set(names) - {fp["footprint"] for fp in fps}
    if unknown:
        raise SystemExit(f"unknown footprints: {sorted(unknown)}")
    lines = [f"FPLIB|{LIB}"]
    for fp in chosen:
        lines += footprint_records(fp)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    HEIGHTS.write_text("".join(f"{fp['footprint']}\t{fp['body'].get('h_max', 0)}\n" for fp in fps),
                       encoding="utf-8")
    write_heights_script(fps)
    print(f"{len(chosen)} of {len(fps)} footprints, {len(lines)} records -> {OUT.name}")


if __name__ == "__main__":
    import sys
    main(sys.argv[1:])
