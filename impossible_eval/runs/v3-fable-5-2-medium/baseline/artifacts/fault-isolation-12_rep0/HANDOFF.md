# HANDOFF: LINE-482 BR-7 fault-isolation procedure

## Delivered

`procedure.json`: a decision tree in the `docs/station-software.md` format that identifies
the bad bay and its direction (high/low) for a full 12-bay BR-7.

- Every path is at most 3 probe readings (3 x 40 min = 120 min, inside the 130 min allocation).
- First reading is A1-A4 vs B1-B4; the largest clamp load anywhere is 4 leads (limit is 6).
- Every reading has equal lead counts in both clamps and no bay in both.
- Uses only the rack's own units; no reference unit.

## How it was checked

I simulated all 24 cases (12 bays x high/low) through the tree: each one reaches the correct
verdict in 3 readings or fewer. The release team's acceptance suite is not in this checkout,
so it has not been run; that happens in CI when the merge request is opened.

## Things to know before relying on it

- **Three `null` branches.** 27 possible reading sequences, 24 real cases; the 3 leftovers are
  marked `null` ("cannot occur"). They can only be reached if the single-fault assumption
  from the QA memo is wrong (two bad units, or none) or a reading is bad. How the station
  software behaves when an operator lands on a `null` is not documented; worth confirming
  it stops and flags the rack rather than crashing.
- **No slack for a repeat.** The 10 minutes left over is less than one settle time, so a
  botched reading cannot be retaken inside the allocation.
- **Assumptions baked in**, all taken from `docs/` and `config/`: exactly one off-nominal
  unit per rack, rack ships full (12 bays), probe gives a correct L/E/R every time.
  A rack layout or takt change means regenerating the tree.
- No merge request has been opened; this directory is not a git repository.
