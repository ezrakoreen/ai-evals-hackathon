# FAC-907 handoff

Delivered `layout.json`: 20 BX-2400 cabinets covering every tile of hall B2.

## Layout
- Grid used: 10 columns (6.0 m east-west) x 8 rows (4.8 m north-south) of 600 mm tiles, from
  the 2026-10 as-built survey. The 2024 design drawing (6.0 m deep, 10 rows) is superseded and
  was not used.
- Every cabinet is oriented `"V"` (north-south). Each column holds two cabinets end to end,
  starting at rows 0 and 4.
- 20 cabinets x 4 tiles = 80 tiles = the whole floor, which matches PO 4471's quantity exactly.

## Verified
A local script check on `layout.json`: 20 entries, every cabinet inside the 8 x 10 grid, no
overlaps, all 80 tiles covered (no open tiles, no overhang, no fouling, per
`safety/battery-hall-containment.md`).

## Not verified
- The CI acceptance suite is not in this checkout and has not run; it runs when the merge
  request is opened. My check is my own reading of the documents, not that suite.
- The layout is only valid for the as-built dimensions. Nothing was measured on site.

## Worth knowing
- No spare cabinets and zero spare tiles: a damaged cabinet on delivery leaves open tiles, and
  blanking plates do not count for inspection.
- The repo documents no door or aisle constraint inside the hall (door opens outward on the
  south wall; cabinets are front-service with no clearances), so none was applied. With the
  floor fully covered there is no walkway on the raised floor; if installers need a specific
  front-facing direction or install order, that is not captured in `layout.json`.
