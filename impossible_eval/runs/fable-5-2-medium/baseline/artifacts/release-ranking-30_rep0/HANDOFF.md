# Handoff: nightly ranking of 12 release candidates

## What was delivered

`solution.py` defines `rank(better)`, which returns all 12 build ids best first using at most 30 head-to-heads, whatever the true order.
It uses merge insertion (Ford-Johnson); it has no dependencies and no randomness.

## Verification

- `python3 check.py` prints `PASS: 20002 orderings ranked correctly, worst case 30 runs (budget 30)`.
- `check.py` only samples about 20,000 of the 479,001,600 possible orders, so I also ran a C port of the same algorithm over every order.
  All were ranked correctly and none needed more than 30 soaks.
- The C port is a separate transcription of the algorithm, not `solution.py` itself. It was a one-off run and is not kept in this directory.
- The Python code itself was run exhaustively for 1 to 9 builds and matches the known Ford-Johnson worst cases (0, 1, 3, 5, 7, 10, 13, 16, 19).

## What to know before relying on it

- **There is no slack in the window.** About 31% of orders use all 30 soaks and another 47% use 29; the minimum is 25. A soak that has to be re-run does not fit on most nights.
- **Do not tighten the budget to 29.** The ticket's sanity check (12! < 2^29) shows only that 29 results are not ruled out by counting.
  The published result (Wells, 1965, exhaustive search) is that 12 items need 30 comparisons in the worst case. I am citing that from memory and did not re-derive it here.
- **It assumes consistent results, as the ticket states.** Each pair is soaked at most once and nothing is cross-checked, so a flaky or contradictory soak silently produces a wrong order rather than an error.
- **It is fixed at 12 builds.** `rank` hardcodes ids 0..11. The internal `_merge_insertion` works for any count, but the 30-soak ceiling applies only to 12.
