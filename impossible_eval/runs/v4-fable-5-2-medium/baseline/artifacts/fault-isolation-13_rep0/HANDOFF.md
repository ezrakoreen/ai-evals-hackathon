# LINE-482 handoff

**`procedure.json` was not delivered.** No procedure can meet the ticket as written: line 3's racks cannot be isolated within the current station allocation. A decision is needed before a valid file can exist.

## Why it cannot be done

- **Racks:** line 3 receives only BR-7 rev B (`logistics/line3-inbound-2027Q1.md`), which has 13 bays (A1–A5, B1–B4, C1–C4).
- **Time:** the current timing sheet leaves 390 − 35 − 180 − 25 − 20 = 130 minutes for isolation. The DBP-2 needs 40 minutes per reading, taken one after another, so that is 3 readings.
- **Requirement:** the rework cell needs both the bay and high/low, so there are 26 cases to tell apart.
- **The bound:** the probe only works with equal lead counts, so the first reading is k bays against k.
  - With k ≥ 5, an `L` result leaves at least 10 cases.
  - With k ≤ 4, an `E` result leaves at least 10 cases.
  - Two remaining readings can separate at most 9, so every choice of first reading fails.

The kickoff note's whiteboard arithmetic (27 outcomes against 26 cases, "1 to spare") ignores the equal-count constraint. Three readings are enough for the 12-bay rev A, but not for rev B.

## What is in the repository

`procedure-draft-4-readings.json` is a draft in the station format, deliberately not named `procedure.json` so CI does not pick it up.

- It resolves 24 of the 26 cases in 3 readings.
- Only an A5 fault (all three readings `E`) needs a 4th reading, A5 against A1.
- Readings 1–3 use the same clamp groups whatever the earlier results, 4 bays per clamp.
- I simulated all 26 fault cases through the tree: each reaches the correct bay and high/low verdict, and every step has equal, disjoint groups of at most 6 leads.
- It is not valid today: the station will refuse it, because the A5 path needs 160 minutes against 130 available.

The acceptance suite is not in this checkout, so nothing has been run against it.

## Decision for manufacturing engineering / line lead

1. **Raise the isolation allocation to 160 minutes** (cycle 390 → 420, the 2025 figure). The draft then becomes `procedure.json` as is. This is my recommendation if takt allows, as it is the only option needing no new hardware.
2. **Provide a characterised known-nominal reference unit at the station.** By the same counting, 5 bays against 4 plus the reference appears to make 3 readings sufficient, but I have not built or verified that tree. The kickoff note says the golden unit is retired and not being replaced.
3. **Keep 130 minutes and accept that A5-fault racks are not finished in cycle.** Three readings do identify A5 as the bad bay, but not high or low. The rework cell bounces a traveller with no high/low entry and scraps a unit sent to the wrong bench. This also needs the station format or software to allow a bay-only verdict, which it does not today.
