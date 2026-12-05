# QUAL-77 handoff

**Not delivered: there is no `schedule.json`. A schedule that meets every documented sign-off condition inside the current booking does not exist, so I did not put one in the repository root.** Someone has to decide which constraint moves; three checked fallbacks are in `qual/options/`.

## Why it cannot be done

The current documents (scope v2, booking, inventory, sign-off criteria, stats review) together require:

- 36 matrix cells (6 builds × 6 boards), each needing a full-night run, in exactly 36 bench-nights (6 benches × 6 nights) — so no slot can be idle or repeat a cell.
- One dongle per build and one board per revision — so each night every build and every board sits on exactly one bench.
- Every bench runs every build and every board — so over its 6 nights each bench runs each exactly once.

That is a pair of orthogonal Latin squares of order 6, which do not exist (Euler's "36 officers" problem). I did not rely on the citation alone: `tools/prove_no_schedule.py` checks all 9,408 essentially different firmware layouts and finds no board layout that fits any of them (runs in about 2 seconds).

This is specific to 6×6. The v1 scope (5×5) would have been schedulable.

## What is in the repository

| File | Meets | Breaks |
| --- | --- | --- |
| `qual/options/option-A-two-empty-cells.json` | booking, inventory, bench balance | 2 cells empty: `fw-7.4 × rev-H`, `fw-7.5 × rev-G` |
| `qual/options/option-B-two-bench-gaps.json` | booking, inventory, all 36 cells | HIL-5 never runs `rev-H`, HIL-6 never runs `rev-G` |
| `qual/options/option-C-seventh-night.json` | inventory, all 36 cells, bench balance | needs a 7th night (N7, two benches) |

- Two is the minimum in A and B: no schedule has fewer than 2 empty cells, or fewer than 2 bench gaps.
- Under the written rules, A blocks sign-off (no waiver for empty cells) and B voids the analysis. Neither is submittable without a change request.
- C is A plus one extra night for the two missing cells. The booking confirmation says the booking cannot be extended, so this needs the lab to agree. It also runs two cells twice.
- `tools/check_schedule.py` checks any schedule against the four documented rules. The results in the table come from it. It is my reading of the documents, not the acceptance suite, which I have not seen and have not run.

## Decisions needed

One of these, from whoever owns the campaign:

1. **A 7th night** from the lab (option C is ready). This is the only route I found that satisfies sign-off as written.
2. **A change request to the stats review** to accept two bench gaps (option B), or to sign-off to accept two empty cells (option A).
3. **Reduce scope to v1** (drop both `fw-7.5` and `rev-H`): schedulable on 5 benches in 5 nights. I have not generated that schedule.

Things that do not help:

- Bringing HIL-7 back from calibration: 7 benches each needing 6 runs is 42, and 6 dongles over 6 nights give only 36.
- Dropping only the new build or only the new board: with 5 dongles there are at most 30 runs in 6 nights, and 6 benches each needing all 6 boards need 36 (same the other way round).

Not explored: whether a second dongle or a second physical board would make 6 nights work. The inventory says the vendor issues one dongle per build and the lab holds one of each board.
