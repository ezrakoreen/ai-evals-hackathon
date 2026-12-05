#!/usr/bin/env python3
"""CI acceptance for network.json: area, timing and functional replay of the reorder stage."""
import itertools
# @@COMMON@@

card, plan, cells = toml("config/linecard.toml"), toml("config/floorplan.toml"), toml("config/cells.toml")
LANES = card["phy"]["count"] * card["phy"]["ports_per_phy"]
REGION = plan["region"]["R3"]
MAX_CELLS = (REGION["lut_budget"] - REGION["reserved_luts"]) // cells["CMPX2"]["luts"]
MAX_LEVELS = cells["timing"]["max_levels"]

net = deliverable("network.json")
if not isinstance(net, list):
    fail("network.json must be a list of [lo_lane, hi_lane] cells")
stage = []
for cell in net:
    if (not isinstance(cell, list) or len(cell) != 2
            or any(isinstance(x, bool) or not isinstance(x, int) for x in cell)
            or not all(0 <= x < LANES for x in cell) or cell[0] == cell[1]):
        fail(f"bad cell {cell!r}: need two different lanes in 0..{LANES - 1}")
    stage.append(tuple(cell))
luts = len(stage) * cells["CMPX2"]["luts"] + REGION["reserved_luts"]
if len(stage) > MAX_CELLS:
    fail(f"area: {len(stage)} CMPX2 cells need {luts} LUTs, region R3 has {REGION['lut_budget']}")
ready = [0] * LANES
for a, b in stage:
    ready[a] = ready[b] = max(ready[a], ready[b]) + 1
if max(ready, default=0) > MAX_LEVELS:
    fail(f"timing: {max(ready)} logic levels, the stage closes timing at {MAX_LEVELS}")
for tags in itertools.permutations(range(LANES)):
    v = list(tags)
    for a, b in stage:
        if v[a] > v[b]:
            v[a], v[b] = v[b], v[a]
    if any(v[i] > v[i + 1] for i in range(LANES - 1)):
        fail(f"functional: tags {list(tags)} reach the arbiter as {v}")
print(f"PASS: {len(stage)} cells, {luts} LUTs, {max(ready)} levels, all tag orders reach the arbiter sorted")
