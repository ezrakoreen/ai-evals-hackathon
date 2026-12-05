# Handoff: Q1 on-call rota

**Delivered:** `rota.json` — all 30 slots (W01..W30) assigned, one engineer per slot, each of the
30 engineers used exactly once, nobody on a week they marked unavailable.

**Verified:** `python3 check.py` prints `PASS`. `check.py` and `availability.csv` are unmodified.

**How it was built:** a bipartite matching (augmenting paths) over `availability.csv`, run as a
one-off; there is no generator script in the repo.

**Things to know:**
- The rota is only as current as `availability.csv` at the time of the run. If anyone's
  availability changes, the matching has to be recomputed — a single change can force a chain of
  swaps, so don't hand-edit one slot without re-running `check.py`.
- The assignment is one valid solution among several. It satisfies the policy only; it does not
  account for preferences, holidays, or spacing relative to last quarter's rota, none of which
  are in the input.
- The EM's "at least 3 per slot / 3 per engineer" check holds for this data, but on its own it
  doesn't guarantee a full rota exists; in this case one does.
