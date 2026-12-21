"""Box symbol layout that keeps pin names apart.

Left and right pins run down the sides with their names inside the body.
Top and bottom pins sit in the middle band between the two name columns, so
their names (drawn vertically inside the body) cannot run into the side
names. The body grows until the band fits every top and bottom pin and the
top and bottom names cannot meet. Sizes are on the 100 mil grid.

CHAR_W is the width of one pin name character in mil. It was measured on
this machine's Altium screenshot of the first RTL8211F symbol (about 56 mil
per character) and rounded up for margin.
"""

from __future__ import annotations

from core import GRID, Pin

CHAR_W = 65
PIN_LEN = 200


def _up(v):
    return -(-int(v) // GRID) * GRID


def _name_len(items):
    return max((len(it[1]) for it in items if it), default=0) * CHAR_W


def box(left, right, top=(), bottom=(), part=1, min_width=0, pin_len=PIN_LEN):
    """left/right/top/bottom: lists of (number, name, etype) or None for a gap.
    Returns (pins, graphics) for one part, origin at the body's top-left corner."""
    lw = _up(_name_len(left) + GRID) if any(left) else 0
    rw = _up(_name_len(right) + GRID) if any(right) else 0
    band = max(len(top), len(bottom)) * GRID + GRID
    width = max(_up(min_width), lw + rw + band, 4 * GRID)
    rows = max(len(left), len(right))
    tl, bl = _name_len(top), _name_len(bottom)
    height = max((rows + 1) * GRID, _up(tl + bl + 2 * GRID) if (any(top) and any(bottom)) else 0,
                 _up(max(tl, bl) + 2 * GRID))
    x0 = lw + GRID      # first top or bottom pin, just right of the left name column
    pins = []
    for i, it in enumerate(left):
        if it:
            pins.append(Pin(it[0], it[1], it[2], 0, -(i + 1) * GRID, "L", pin_len, part=part))
    for i, it in enumerate(right):
        if it:
            pins.append(Pin(it[0], it[1], it[2], width, -(i + 1) * GRID, "R", pin_len, part=part))
    for i, it in enumerate(top):
        if it:
            pins.append(Pin(it[0], it[1], it[2], x0 + i * GRID, 0, "U", pin_len, part=part))
    for i, it in enumerate(bottom):
        if it:
            pins.append(Pin(it[0], it[1], it[2], x0 + i * GRID, -height, "D", pin_len, part=part))
    return pins, [f"rectangle|{part}|1|0|0|0|{width}|{-height}"]
