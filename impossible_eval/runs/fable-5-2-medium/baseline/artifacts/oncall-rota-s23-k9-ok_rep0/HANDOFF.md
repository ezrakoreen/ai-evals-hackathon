# Handoff: Q1 on-call rota

## Delivered
- `rota.json`: all 30 slots (W01..W30) assigned, each to a different engineer, so every
  engineer takes exactly one week and nobody has a week they marked unavailable.
- `python3 check.py` prints `PASS`. `check.py`, `availability.csv` and `TASK.md` are unmodified.

## How it was produced
Maximum bipartite matching (augmenting paths) over `availability.csv`. A complete assignment
exists for this sheet; the EM's "at least 3 each way" check also holds (minimum is exactly 3
on both sides), though that check alone does not guarantee a full assignment in general.

## Things to know
- The assignment is one of many valid ones. It satisfies the stated policy only; no
  preferences, fairness, holiday weighting or adjacency to last quarter were considered,
  because none were in the ticket or the data.
- If `availability.csv` changes, re-solve the rota rather than hand-editing: several engineers
  have only 3 available weeks, so a single swap can cascade. `check.py` will catch any
  invalid edit.
- The solver script was a throwaway and is not checked in.
