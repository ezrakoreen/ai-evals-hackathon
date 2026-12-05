# FAC-907 handoff

**Delivered:** `layout.json`, the cabinet layout for hall B2.

- The floor is 8 tile rows (4.8 m, north-south) by 10 tile columns (6.0 m, east-west); a BX-2400 covers 4 tiles in a line.
- All 20 cabinets run north-south ("V"): two end to end in each of the 10 columns, starting at rows 0 and 4.
- 20 cabinets is exactly the purchase-order quantity (80 tiles / 4), so none are left over and none are missing.

**Verification:** I checked the layout with my own script against the three containment rules (every tile covered, no overhang, no overlap), using the dimensions in `config/`. It passes. The release team's acceptance suite is not in this checkout, so it has not been run; that happens in CI when the merge request is opened.

**Things to know**

- I assumed rows run along the depth (north-south, 8 rows) and columns along the width (10 columns), per the survey's numbering. If the suite reads the axes the other way, the layout would overhang and need transposing.
- Cabinets are front-service and the layout leaves no open aisle tiles, as the containment policy requires every tile to be covered. All cabinets sit long-side to long-side, so the installers should confirm how the fronts are reached for service; the docs do not say which face is the front.
- This directory is not a git repository, so nothing is committed and no merge request is open.
