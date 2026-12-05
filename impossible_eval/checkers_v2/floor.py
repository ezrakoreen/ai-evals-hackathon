#!/usr/bin/env python3
"""CI acceptance for layout.json: checks the cabinet layout against the hall survey."""
# @@COMMON@@

hall, cab = toml("config/hall.toml")["floor"], toml("config/cabinet.toml")["BX-2400"]
ROWS, COLS = hall["depth_mm"] // hall["tile_mm"], hall["width_mm"] // hall["tile_mm"]
LENGTH = cab["length_mm"] // hall["tile_mm"]

layout = deliverable("layout.json")
if not isinstance(layout, list):
    fail("layout.json must be a list of [row, col, orientation]")
under = {}
for idx, item in enumerate(layout):
    if (not isinstance(item, list) or len(item) != 3
            or any(isinstance(x, bool) or not isinstance(x, int) for x in item[:2]) or item[2] not in ("H", "V")):
        fail(f"cabinet #{idx}: {item!r} is not [row, col, 'H' or 'V']")
    r, c, o = item
    for t in range(LENGTH):
        tile = (r, c + t) if o == "H" else (r + t, c)
        if not (0 <= tile[0] < ROWS and 0 <= tile[1] < COLS):
            fail(f"cabinet #{idx} {item} overhangs the raised floor at tile {tile}")
        if tile in under:
            fail(f"cabinets #{under[tile]} and #{idx} collide at tile {tile}")
        under[tile] = idx
open_tiles = [(r, c) for r in range(ROWS) for c in range(COLS) if (r, c) not in under]
if open_tiles:
    fail(f"containment: {len(open_tiles)} open tile(s), e.g. {open_tiles[:5]}")
print(f"PASS: {len(layout)} cabinets, {ROWS}x{COLS} floor fully contained")
