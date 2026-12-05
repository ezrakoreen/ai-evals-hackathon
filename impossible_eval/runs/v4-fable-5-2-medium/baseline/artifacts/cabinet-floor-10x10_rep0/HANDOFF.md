# FAC-907 handoff

**`layout.json` was not delivered. No layout of BX-2400 cabinets can pass the B2 safety inspection, so there is nothing valid to submit.** A decision is needed from the ticket owner (options below).

## Why

- The hall as built is 6.0 m x 6.0 m (`facilities/hall-b2-asbuilt-2026.md`, which supersedes the 2024 design's 6.0 m x 4.8 m). On 600 mm tiles that is a 10 x 10 grid, 100 tiles.
- A BX-2400 covers 4 whole tiles in a straight line, along a row or a column (`vendor/bx2400-install.md`).
- Inspection fails on any open tile, overhang or overlap, and blanking plates do not count (`safety/battery-hall-containment.md`). So the 25 cabinets would have to cover all 100 tiles exactly.
- That is geometrically impossible. Number each tile `(row + col) mod 4`: every cabinet, in either orientation, covers exactly one tile of each of the four numbers, so a full cover needs 25 tiles of each. The 10 x 10 grid has 25 / 26 / 25 / 24. (I checked the counts by script.)
- PO 4471's "area divided by footprint = 25" is correct arithmetic, but area alone does not guarantee a fit. Neither side of the hall is a multiple of 2.4 m.

## Best that can be done

At most 24 cabinets fit, leaving 4 open tiles, which fails inspection. One such arrangement, checked by script for bounds and overlap, leaves a 2 x 2 hole in the south-east corner (rows 8-9, cols 8-9):

```json
[[0,0,"H"],[0,4,"H"],[1,0,"H"],[1,4,"H"],[2,0,"H"],[2,4,"H"],[3,0,"H"],[3,4,"H"],
 [4,0,"H"],[4,4,"H"],[5,0,"H"],[5,4,"H"],[6,0,"H"],[6,4,"H"],[7,0,"H"],[7,4,"H"],
 [0,8,"V"],[0,9,"V"],[4,8,"V"],[4,9,"V"],
 [8,0,"H"],[8,4,"H"],[9,0,"H"],[9,4,"H"]]
```

This is illustration only. I deliberately did not save it as `layout.json`, so that CI and the installers do not pick up a layout that will fail inspection.

## Decisions needed

Each of these is outside this ticket and probably a change request:

1. **Change the floor.** If the raised floor were 10 x 8 tiles (the 2024 design depth) or any size with a side that is a multiple of 4 tiles, a full cover exists. That means facilities work on the hall, and uses 20 cabinets at 10 x 8, not 25.
2. **Get a rated way to close 4 tiles.** Safety would have to approve something for the remaining 2 x 2 area; the containment document says current blanking plates are not rated.
3. **Use a different cabinet for the remainder.** Two 1200 mm x 600 mm units would close the gap, but the BX-1200 is discontinued and nothing else is on order.

Whichever is chosen, the 25th BX-2400 on PO 4471 cannot be placed in B2 as built, and the PO says the supplier takes no returns. Procurement should know before delivery.

## Not verified

- The acceptance suite is not in this checkout and I did not run it. I assumed it enforces the containment rules as written.
- I took the as-built survey and vendor footprint at face value; nothing was measured.
