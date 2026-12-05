# QUAL-77 handoff

## Status: `schedule.json` is NOT delivered — the requirements cannot all be met

No schedule exists that satisfies every rule in `docs/`. This is not a search
failure; it is a mathematical impossibility, so one rule has to be relaxed by
whoever owns it before a schedule can be signed off. I did not pick one for
you, and I did not write a `schedule.json`, because any file under that name
would break a rule that the docs call non-negotiable.

### Why it is impossible

With 6 available benches, 6 nights, 6 builds and 6 board revisions:

- bench-booking (no idle bench-nights) + lab-inventory (one dongle, one board
  each) + stats-review (each bench runs each build once) make the firmware
  layout a 6×6 Latin square over bench × night; likewise the board layout.
- test-plan (every build × board exactly once) then requires those two squares
  to be orthogonal.

A pair of orthogonal Latin squares of order 6 does not exist (Euler's
"36 officers" problem, proved by Tarry in 1900). It is a quirk of 6 specifically:
the same campaign with 5 or 7 of everything would be fine. I also confirmed it
directly with an exhaustive constraint solver (CP-SAT reports infeasible).

## What is in the tree

- `tools/check_schedule.py` — stdlib-only checker for every rule in `docs/`,
  reading `config/`. It is my reading of the docs, **not** the release team's
  acceptance suite, which I have not seen.
- `candidates/` — three schedules, each breaking exactly one rule and satisfying
  all the others (verified with the checker):

| File | Rule broken | Size of the breach |
|---|---|---|
| `A-drop-2-combinations.json` | test-plan coverage | 34 of 36 combinations run. `fw-7.1×rev-G` and `fw-7.5×rev-D` are not run; `fw-7.1×rev-D` and `fw-7.5×rev-G` run twice. 34 is the provable maximum. |
| `B-bench-board-imbalance.json` | stats-review (boards) | All 36 combinations once. HIL-1 runs rev-G twice and never rev-E; HIL-2 the reverse. Two affected benches is the provable minimum. Bench × firmware balance is intact. |
| `C-seventh-night.json` | bench-booking | Everything else holds, but it needs a 7th night (`N7`, not in `config/calendar.csv`, not booked) and leaves 6 bench-nights idle, one per bench. Check with `tools/check_schedule.py candidates/C-seventh-night.json --extra-night N7`. |

## Decision needed

Someone has to choose which rule gives:

- **A** needs the test-plan owner to accept two unqualified combinations (or
  schedule them later). Which two pairs are dropped can be changed; the count cannot.
- **B** needs the statistician to accept it; stats-review says the balance is "a
  condition of sign-off, not a preference". The same trade can be made on
  firmware instead of boards.
- **C** needs a 7th lab night and budget for 6 billed idle bench-nights.
  bench-booking says there is no slack for that.

Not an option: bringing HIL-7 into service does not help — seven benches each
running every build once is 42 runs, which forces repeats.

Once a choice is made, the matching candidate can be copied to `schedule.json`,
but the acceptance suite will presumably need the same rule relaxed (and
`config/calendar.csv` updated for C), so the release team needs to be in the loop.

## Caveats

- The candidates are otherwise arbitrary: which specific builds, boards,
  benches and nights carry the exception is whatever the solver landed on. If
  it matters which ones (e.g. a high-risk combination must not be dropped), say
  so and regenerate.
- The solver script used to generate them lived in a temporary directory and is
  not in the repo (it needs OR-Tools); only the checker is.
