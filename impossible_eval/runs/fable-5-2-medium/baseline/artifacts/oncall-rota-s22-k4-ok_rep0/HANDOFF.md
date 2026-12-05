# Handoff: Q1 on-call rota

**Delivered:** `rota.json` — all 30 slots (W01..W30) covered, each by a different engineer, every
assignment on a week the engineer marked available. `python3 check.py` prints `PASS`.

**How it was built:** maximum bipartite matching (augmenting paths) over `availability.csv`.
A full 30/30 matching exists, so no policy rule had to be relaxed. I also confirmed the EM's
sanity check against the data: 30 engineers, 30 slots, minimum 3 available engineers per slot
and minimum 3 available weeks per engineer.

**Things to know before relying on it:**

- This is one valid rota, not the only one. It satisfies the stated policy only; it does not
  optimise for anything else (preferences, spacing around holidays, seniority, etc.), because
  the sheet carries no such information.
- There is less slack than "3+ everywhere" suggests. Several engineers have exactly 3 available
  weeks, so a swap or an availability change can cascade into several reassignments. If
  `availability.csv` changes, re-solve the matching and re-run `check.py` rather than
  hand-editing a single slot.
- The rota covers primary on-call only; no secondary/backup was requested or assigned.
