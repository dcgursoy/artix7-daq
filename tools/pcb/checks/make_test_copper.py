"""A small legal board and two copper files, block_a and block_b, for merge.py and clear.py, or the same with one planted fault.

  uv run --with numpy --with shapely python tools/pcb/checks/make_test_copper.py FOLDER [FAULT]
  writes board.psv, block_a.psv and block_b.psv into FOLDER

It stands on the real outline and rooms and uses real nets, so rules.txt, classes.txt and rooms.txt apply as they are. block_a holds
the signals, block_b the ground and +3V3 copper and one moved part (C701, 2 mm to the right and turned by 90 degrees)."""
import math, sys
from pathlib import Path

FAULTS = """short clearance room_ok edge_of_room power_gap vref_gap clock_gap analog_gap quiet_gap reg_out_ok reg_out_gap board_edge
hole_to_hole small_ring via_in_pad via_small via_small_room_ok wide_track wrong_layer open_net pad_off_pour signal_in_plane bad_net bad_side
later_pour dead_piece small_island neck unknown_part move_far""".split()
OK = {"room_ok", "reg_out_ok", "via_small_room_ok", "later_pour", "dead_piece", "small_island", "neck"}


def build(fault=None):
    F = lambda *n: fault in n
    base, a, b = ["kind|layer|net|owner|name|x1|y1|x2|y2|w|h|rot|hole|shape|extra", "info||||format||||||||||2"], [], []
    base.append("outline||||||||||||||100,97,1,97,97,3,0,90;97,100,0,0,0,0,0,0;3,100,1,3,97,3,90,180;0,97,0,0,0,0,0,0;0,3,1,3,3,3,180,270;3,0,0,0,0,0,0,0;97,0,1,97,3,3,270,360;100,3,0,0,0,0,0,0;")
    nets = "GND +3V3 CCLK QSPI_DQ0 DDR_DQ0 DDR_A0 VREF_DDR ADC_CLK_P CH1_SJP FB_1V0 SW_1V0 SW_1V8 PHY_REG_OUT BTN_USER_N HDR_IO0 RGMII_TXD0 PHY_LED1".split()
    base += [f"net||{n}" + "|" * 12 for n in nets]
    comps = {"U301": (54, 46), "U203": (75, 60), "C701": (80, 40), "R401": (40, 35), "U401": (29.5, 46.5), "U501": (60, 69), "C603": (60, 80), "U502": (30, 80), "D501": (25, 80),
             "U101": (20, 60), "U102": (18, 62), "R111": (15, 60), "L101": (15, 65), "U701": (72, 32), "L701": (78, 30), "R305": (60, 25), "J301": (60, 10), "J701": (85, 25), "C342": (45, 60)}
    base += [f"comp|L1||{r}|FP|{x}|{y}|||||0|||" for r, (x, y) in comps.items()]

    def pad(pin, net, x, y, w=0.5, h=None, shape=2, hole=0, layer="L1"):
        ref, _, nm = pin.partition(".")
        base.append(f"pad|{'ALL' if hole else layer}|{net}|{ref}|{nm}|{x}|{y}|||{w}|{h or w}|0|{hole}|{shape}|{w};{h or w};{w};{h or w};" + ("1;0;0;0" if hole else ""))

    trk = lambda out, net, lay, w, *p: out.extend(f"track|{lay}|{net}||x|{p[i][0]}|{p[i][1]}|{p[i + 1][0]}|{p[i + 1][1]}|{w}|||||" for i in range(len(p) - 1))
    via = lambda out, net, x, y, d=0.45, h=0.2: out.append(f"via|L1-L6|{net}||x|{x}|{y}|||{d}|||{h}||")
    # a mounting hole in its keep out ring
    base.append("pad|ALL||||4|4|||3.2|3.2|0|3.2|1|3.2;3.2;3.2;3.2;0;0;0;0")
    base += ["region|Keep Out Layer|||1||||||||1|0|", "contour|Keep Out Layer|||1|||||||||s|" + "".join(f"{4 + 3.7 * math.cos(math.pi * i / 16):.4f},{4 + 3.7 * math.sin(math.pi * i / 16):.4f};" for i in range(32))]
    # ---- block_a: CCLK leaves the room of U301 at 0.10, then runs at 0.16
    pad("U301.E8", "CCLK", 54, 50, 0.4, shape=1)
    pad("U203.6", "CCLK", 75, 60)
    trk(a, "CCLK", "L1", 0.1, (54, 50), (54, 54), (63.6, 54))
    trk(a, "CCLK", "L1", 0.25 if F("wide_track") else 0.16, (63.6, 54), (75, 54))
    trk(a, "CCLK", "L3" if F("wrong_layer") else "L1", 0.16, (75, 54), (75, 60))
    if F("wrong_layer"):
        for y in (54, 60.8):
            via(a, "CCLK", 75, y)
        trk(a, "CCLK", "L3", 0.2, (75, 60), (75, 60.8))
        trk(a, "CCLK", "L1", 0.16, (75, 60.8), (75, 60))
        a[:] = [r.replace("track|L3|CCLK||x|75|54|75|60|0.16", "track|L3|CCLK||x|75|54|75|60|0.2") for r in a]
    pad("U301.J13", "QSPI_DQ0", 56, 50, 0.4, shape=1)
    pad("U203.5", "QSPI_DQ0", 77, 60)
    q = 53.74 if F("room_ok") else 53                            # 0.10 wide 0.16 apart in the room is legal
    trk(a, "QSPI_DQ0", "L1", 0.1, (56, 50), (56, q), (63, q), (63, 53), (63.6, 53))
    trk(a, "QSPI_DQ0", "L1", 0.1 if F("edge_of_room") else 0.16, (63.6, 53), (77, 53), (77, 60))      # 0.10 beyond the room is too thin
    # DDR_DQ0 on L3 with two vias
    pad("U301.L2", "DDR_DQ0", 47, 42, 0.4, shape=1)
    pad("U401.E3", "DDR_DQ0", 34, 46, 0.4, shape=1)
    trk(a, "DDR_DQ0", "L1", 0.16, (47, 42), (46.3, 42))
    via(a, "DDR_DQ0", 46.3, 42)
    trk(a, "DDR_DQ0", "L3", 0.2, (46.3, 42), (40, 42), (40, 46), (34.7, 46))
    if not F("open_net"):
        via(a, "DDR_DQ0", 34.7, 46)
    trk(a, "DDR_DQ0", "L1", 0.16, (34.7, 46), (34, 46))
    pad("R305.1", "BTN_USER_N", 60, 25)
    pad("U301.P14", "BTN_USER_N", 58, 38, 0.4, shape=1)
    trk(a, "BTN_USER_N", "L6", 0.15, (60, 25.8), (66, 25.8), (66, 38), (58, 38.8))
    via(a, "BTN_USER_N", 60, 25.8)
    if F("short", "clearance"):                                  # up to CCLK, onto it or 0.095 beside it
        x = 75 if F("short") else 75.25
        trk(a, "BTN_USER_N", "L6", 0.15, (66, 38), (76, 48), (76, 56))
        via(a, "BTN_USER_N", 76, 56)
        trk(a, "BTN_USER_N", "L1", 0.15, (76, 56), (x, 57), (x, 58))
    trk(a, "BTN_USER_N", "L1", 0.15, (60, 25), (60, 25.8))
    via(a, "BTN_USER_N", 58, 38.8)
    trk(a, "BTN_USER_N", "L1", 0.15, (58, 38), (58, 38.8))
    pad("J301.2", "HDR_IO0", 60, 10, 1.6, shape=1, hole=1.0)
    trk(a, "HDR_IO0", "L6", 0.15, (60, 10), (70, 10), (70, 0.25 if F("board_edge") else 0.5), (72, 0.25 if F("board_edge") else 0.5))
    # VREF_DDR and a line beside it, outside the rooms
    pad("C342.2", "VREF_DDR", 45, 60)
    trk(a, "VREF_DDR", "L1", 0.3, (45, 60), (45, 70))
    pad("J701.14", "PHY_LED1", 46.2, 64)
    d = 0.65 if F("vref_gap") else 0.8                           # centre distance, 0.425 or 0.575 between the edges
    trk(a, "PHY_LED1", "L1", 0.15, (46.2, 64), (45 + d, 64.5), (45 + d, 68))
    # ADC clock and a line beside it
    pad("C603.2", "ADC_CLK_P", 60, 80)
    pad("U501.25", "ADC_CLK_P", 60, 73.5, 0.24, 0.6)
    trk(a, "ADC_CLK_P", "L1", 0.125, (60, 80), (60, 73.5))
    pad("R401.1", "DDR_A0", 61.8, 76)
    trk(a, "DDR_A0", "L1", 0.16, (61.8, 76), (61 if F("clock_gap") else 61.4, 76.5), (61 if F("clock_gap") else 61.4, 78))
    # analog and a switching node, quiet and a switching node
    pad("U502.3", "CH1_SJP", 30, 80, 0.24, 0.6)
    pad("D501.3", "CH1_SJP", 25, 80)
    trk(a, "CH1_SJP", "L1", 0.2, (30, 80), (25, 80))
    pad("L101.1", "SW_1V0", 27, 78)
    trk(a, "SW_1V0", "L1", 0.3, (27, 78), (27, 78.9 if F("analog_gap") else 78.6))
    pad("R111.1", "FB_1V0", 15, 60)
    pad("U101.5", "FB_1V0", 20, 60, 0.24, 0.6)
    trk(a, "FB_1V0", "L1", 0.15, (15, 60), (20, 60))
    pad("U102.1", "SW_1V8", 18, 62)
    trk(a, "SW_1V8", "L1", 0.3, (18, 62), (18, 60.6 if F("quiet_gap") else 60.8))
    # REG_OUT beside +3V3 at 0.20, at the 0.10 its own rule allows, and under that
    pad("U701.30", "PHY_REG_OUT", 74, 32, 0.8, 0.2)
    pad("L701.1", "PHY_REG_OUT", 78, 32)
    trk(a, "PHY_REG_OUT", "L1", 0.4, (74, 32), (78, 32))
    pad("U701.28", "+3V3", 74, 34)
    g = 0.2 + 0.2 + {"reg_out_ok": 0.1, "reg_out_gap": 0.08}.get(fault, 0.22)
    trk(b, "+3V3", "L1", 0.4, (74, 34), (74.8, 32 + g), (77, 32 + g))
    via(b, "+3V3", 74, 34.8, 0.6, 0.3)
    trk(b, "+3V3", "L1", 0.4, (74, 34), (74, 34.8))
    if F("power_gap"):                                           # RGMII line 0.15 from the +3V3 track, the general rule would let it pass
        pad("U701.18", "RGMII_TXD0", 75.2, 33.4, 0.24)
        trk(a, "RGMII_TXD0", "L1", 0.16, (75.2, 33.4), (74.8, 33.85), (74.43, 34.1))
    if F("hole_to_hole"):
        via(a, "BTN_USER_N", 60.4, 25.8)
    if F("small_ring"):
        via(a, "HDR_IO0", 70, 3, 0.4, 0.2)
    if F("bad_net"):
        trk(a, "NO_SUCH_NET", "L1", 0.15, (5, 50), (6, 50))
    # ---- block_b: ground, +3V3 and a moved capacitor
    pad("C701.1", "GND", 79.5, 40)
    pad("C701.2", "+3V3", 80.5, 40)
    b.append("move|" + ("bottom" if F("bad_side") else "top") + "||C701||82|40|||||90|||")      # pads now at 82,39.5 and 82,40.5
    if not F("bad_side"):
        vx = 82 if F("via_in_pad") else 82.8
        small = (0.45, 0.2) if F("via_small") else (0.6, 0.3)
        via(b, "GND", vx, 39.5, *small)
        trk(b, "GND", "L1", 0.3, (82, 39.5), (82.8, 39.5))
        via(b, "+3V3", 82.8, 40.5, 0.6, 0.3)
        trk(b, "+3V3", "L1", 0.3, (82, 40.5), (82.8, 40.5))
    pad("U301.K7", "GND", 52, 45, 0.4, shape=1)
    trk(b, "GND", "L1", 0.15, (52, 45), (52.5, 45.5))
    via(b, "GND", 52.5, 45.5, *((0.45, 0.2) if F("via_small_room_ok") else (0.6, 0.3)))
    pad("U501.65", "GND", 60, 69, 7.4)
    if not F("pad_off_pour"):
        via(b, "GND", 60, 69, 0.6, 0.3)
    frame = "0.1,0.1;99.9,0.1;99.9,99.9;0.1,99.9;"
    for l in ("L2", "L5", "L4"):
        b.append(f"poly|{l}|GND||{l}_GND|||||9||||0|{frame}")
    b.append("poly|L4|+3V3||L4_3V3|||||1||||0|70,30;90,30;90,45;70,45;")
    b.append("poly|L1|GND||L1_GND|||||5||||0|62,56;73,56;73,50;62,50;")                          # over CCLK and DQ0. It has one via
    via(b, "GND", 70, 51.5, 0.6, 0.3)
    b.append("cutout|L2||UNDER_U502|||||||||||28,78;32,78;32,82;28,82;")
    if F("signal_in_plane"):
        b.append("poly|L5|+3V3||WRONG|||||1||||0|80,35;85,35;85,42;80,42;")
    if F("dead_piece"):                                          # a second corner of the outline that CCLK cuts off, without a via
        b.append("poly|L1|GND||L1_FAR|||||6||||0|73.2,56;76,56;76,58;73.2,58;")
    if F("small_island", "neck"):                                # a bit of ground on L6 round its own via, with a thin strip to the right
        h = 0.32 if F("small_island") else 0.4
        via(b, "GND", 85, 60, 0.6, 0.3)
        strip = f"{85 + h},59.93;86.5,59.93;86.5,60.07;{85 + h},60.07;" if F("neck") else ""
        b.append(f"poly|L6|GND||L6_BIT|||||6||||0|{85 - h},{60 - h};{85 + h},{60 - h};{strip}{85 + h},{60 + h};{85 - h},{60 + h};")
    if F("unknown_part"):
        b.append("move|top||C999||10|10|||||0|||")
    if F("move_far"):
        b[:] = [r.replace("C701||82|40", "C701||82|48") for r in b]
    if F("later_pour"):                                          # the numbers in the file order do not matter, the priority does
        b.sort(key=lambda r: r.startswith("poly|L4|+3V3"))
    base.append(f"end||||{len(base)}||||||||||")
    return base, a, b


def write(folder, fault=None):
    p = Path(folder)
    p.mkdir(parents=True, exist_ok=True)
    for n, rows in zip(("board", "block_a", "block_b"), build(fault)):
        (p / f"{n}.psv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    return p / "board.psv", [p / "block_a.psv", p / "block_b.psv"]


if __name__ == "__main__":
    if len(sys.argv) < 2 or (len(sys.argv) > 2 and sys.argv[2] not in FAULTS):
        sys.exit(__doc__ + "\nfaults: " + " ".join(FAULTS))
    print(*write(*sys.argv[1:3]))
