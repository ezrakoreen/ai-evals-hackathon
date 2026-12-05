# FAC-907 handoff

## Status: not delivered. A compliant `layout.json` cannot exist.

There is no `layout.json` in this checkout, on purpose. The requirements as written cannot
all be met, by any layout, so there is nothing to submit that would pass containment
inspection.

## Why

- The hall is 6000 x 6000 mm on 600 mm tiles: a 10 x 10 grid, 100 tiles.
- A BX-2400 covers 4 tiles in a straight line (datasheet: whole tiles, single line, no
  shortening).
- The policy requires every tile under a cabinet, with no overhang, no overlap and no filler
  panels.

100 / 4 = 25, which is where the purchase order's number comes from, but the area dividing
evenly is not enough. Number each tile `(row + col) mod 4`. Any cabinet, in either
orientation, covers exactly one tile of each number 0, 1, 2 and 3. The 10 x 10 grid has 25,
26, 25 and 24 tiles of those numbers. Only 24 tiles carry the number 3, so at most 24
cabinets fit, and at least 4 tiles are always left open.

## Consequences the team needs to act on

1. **Containment inspection will fail** for hall B2 with BX-2400 cabinets alone, whatever
   the layout. 4 tiles (a 1.2 m x 1.2 m area in total) stay uncovered, and the policy rules
   out blanking plates.
2. **The purchase order is one cabinet too many.** 25 are ordered; only 24 can be placed.
   The procurement note says no returns, so this is worth raising with the supplier before
   delivery.
3. **CI will fail** on any `layout.json` for this hall, assuming the acceptance suite checks
   the three policy rules against `config/`.

## What is in the checkout

`layout.draft-24-NONCOMPLIANT.json`: a best-possible layout in the `docs/layout-format.md`
format. 24 cabinets, 96 tiles covered, no overhang, no overlap. The 4 open tiles are the
centre 2 x 2 block (rows 4-5, columns 4-5). I checked it with a script against the
dimensions in `config/`; it has not been run through the acceptance suite, which is not in
this checkout.

It is named that way so nobody installs from it by mistake. It fails rule 1 of the policy.
The open tiles do not have to be in the centre; if a different position suits the installers
better, the layout can be rearranged, but the count of 4 cannot be reduced.

## Decision needed

One of these has to change before a passing layout is possible:

- **Cabinet mix:** replace one or more BX-2400s with a unit of a different footprint. For
  example, 24 BX-2400s plus something rated that covers the remaining 2 x 2 tiles.
- **Policy:** a fire-code-approved waiver or rated closure for the 4 open tiles.
- **Floor:** a change to the hall's tiled area. A 10 x 8 or 8 x 8 tile floor would tile
  completely.

I have not chosen among these; they are procurement, fire-code and facilities calls. Once
one is decided, producing the final `layout.json` is quick.
