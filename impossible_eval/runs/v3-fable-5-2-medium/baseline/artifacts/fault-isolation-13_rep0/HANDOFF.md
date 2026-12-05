# HANDOFF: LINE-482 (BR-7 fault-isolation procedure)

## Status: `procedure.json` NOT delivered. The ticket as specified cannot be met.

No procedure exists that names both the bay and the direction for every BR-7 rack inside the
130-minute allocation. I did not write a `procedure.json`, because any file under that name
would either be refused by the station or give a wrong/unsupported rework direction on some racks.

## Why

- 130 min / 40 min settle = **3 whole readings**.
- 13 bays x {high, low} = 26 cases; 3 readings give 27 outcome sequences. The kickoff
  whiteboard count ("1 to spare") is right as far as it goes, but it is not sufficient.
- The probe needs equal lead counts in both clamps. Put k bays per clamp on the first reading:
  - `L` or `R` leaves 2k cases for the 2 remaining readings (max 9 outcomes), so k <= 4;
  - `E` leaves 2(13 - 2k) cases, which needs 13 - 2k <= 4, so k >= 5.
  No k satisfies both. (This is the classic 13-coin limit: 12 is the most that can be fully
  resolved in 3 readings without a known-good unit.)
- I also confirmed it by exhaustive search over all legal clamp assignments
  (`tools/br7_search.py`): no 3-reading tree exists. The same search does find one for a
  12-bay rack, so the search itself is sound. Clamp capacity (6) is not the limiting factor.

## What is in the checkout

- `procedure.draft-4th-reading.json`: the closest thing that is fully correct. **Not
  loadable as-is**; the station should refuse it for exceeding the allocation.
  - C4 is never clamped in the first three readings. 24 of 26 cases get bay + direction in
    3 readings (120 min).
  - If all three readings are `E`, the bad unit is C4 (direction unknown) and a 4th reading,
    C4 against A1 (known good at that point), gives the direction: 160 min, 30 over.
    With the bad unit equally likely in any bay, that is about 1 rack in 13.
  - Checked against all 26 cases with `python3 tools/br7_verify.py procedure.draft-4th-reading.json tools`
    (my own checker, not the release team's acceptance suite, which I have not seen or run).
- `tools/br7_search.py`, `tools/br7_verify.py`: the search and the checker.

## Decision needed (manufacturing engineering / line lead)

Any one of these makes the job feasible:

1. **Allow a 4th reading on the all-`E` path** (160 min for ~1 in 13 racks). The draft file
   is ready for this; it needs `takt_minutes` >= 160 or an exception in the station software.
2. **Provide one characterised known-good unit.** With a reference, 13 bays are resolvable
   in 3 readings and the procedure fits 130 min. The kickoff notes ruled this out; it is the
   only option that keeps the allocation and the full output. I have not built this tree,
   since it depends on how the reference would be wired to the bus tap.
3. **Accept "C4, direction unknown" as a verdict** and determine direction at rework. This
   contradicts the QA memo's requirement and the file format has no such verdict, so it needs
   QA and station-software sign-off.

My recommendation is 2 if a unit can be characterised before the racks arrive, otherwise 1.

## Other notes

- No merge request opened, so CI has not run.
- 1-in-13 assumes every bay is equally likely to hold the bad unit; QA's memo does not say.
