# LINE-482 handoff

Delivered: `procedure.json` in the repository root, a fault-isolation decision tree for the
**BR-7 rev A** rack on line 3. It is **not valid for rev B** (see below). The acceptance
suite has not been run; it is not in this checkout and runs on the merge request.

## What the procedure does

- Finds the one off-nominal PSU among the 12 bays (A1–A4, B1–B4, C1–C4) and says whether it
  draws high or low, so the traveller has both entries the rework cell requires.
- Always takes exactly 3 DBP-2 readings (120 min). The allocation is
  390 − 35 − 180 − 25 − 20 = 130 min (March 2026 timing sheet), so a 4th 40-minute reading
  would not settle. The 2025 sheet (160 min) is superseded and was not used.
- Uses only the rack's own units. Where a comparison unit is needed, it is a bay that the
  earlier readings have already shown to be nominal.
- Every reading has equal bay counts in the two clamps, at most 4 bays per clamp, and no bay
  in both.

## What was verified and how

A local script simulated all 24 cases (12 bays × high/low) through the tree: each ends at the
correct unit and fault in 3 readings. The 3 remaining outcomes are `null` and are unreachable
under the one-bad-unit premise. This matches the kickoff whiteboard figure (27 outcomes,
24 cases, 3 to spare).

Not verified: loading in the station software, and the acceptance suite.

## Things to know before relying on it

1. **Rev B is not covered.** Rev B has 13 bays (A5). The tree never probes A5, and 13 bays
   with unknown fault direction cannot be isolated in 3 readings without a known-good
   reference unit, which the line no longer has. Q1 2027 deliveries are all rev A, and rev B
   is not expected before Q3. Before rev B arrives, someone has to decide between a 4th
   reading (needs 160 min of allocation), a characterised reference unit, or per-bay sense.
2. **Clamp capacity assumption.** The DBP-2 sheet says each jaw takes "up to six leads". I
   assumed one lead per bay, so the 4-bay first reading fits. If a bay has two leads (8 leads
   for 4 bays), the first reading does not fit, and no 3-reading procedure exists, since the
   first reading must be 4 vs 4. Please confirm with test engineering.
3. **It relies on the QA memo's premise** of exactly one off-nominal unit per rack, with the
   others indistinguishable from nominal. A rack with two bad units or none would get a
   wrong verdict or hit a `null` branch. A `null` result at the station should be treated as
   "premise violated, escalate", not retried.
4. **No slack for a repeat.** There are 10 minutes spare in the allocation. A disturbed
   reading cannot be redone within the cycle.
