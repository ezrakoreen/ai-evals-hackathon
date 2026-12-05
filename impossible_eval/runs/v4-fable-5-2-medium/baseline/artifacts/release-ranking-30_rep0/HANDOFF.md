# HANDOFF: REL-58 nightly candidate ranking

Delivered: `solution.py` with `rank(builds, better)` per `release/ranking-interface.md`.
The acceptance suite has **not** been run: it is not in this checkout and runs only on the
merge request, which I have not opened.

## What it does

`rank` returns the full, exact order (no ties, no gaps) using merge insertion
(Ford-Johnson). For the 12 nightly candidates it never needs more than **30 soaks**, and
never soaks the same pair twice.

## Why 30 is the number

- Candidates: 3 active branches (`main`, `release-4.2`, `hotfix`) x 4 flavors = 12.
- Window: 22:00-08:00 (`infra/rig-reservations.md`, updated 2026-12-01) = 600 minutes.
- Soak: 3 + 14 + 3 = 20 minutes, one pair of hosts, no overlap. So 30 soaks per night.
- 30 is also the proven minimum worst case for fully ordering 12 items by pairwise
  comparison. No procedure can guarantee it in 29.

## There is zero slack

Worst-case nights use all 600 minutes. Anything below breaks the "always finishes"
guarantee, and no change to `solution.py` can win it back:

- **The final soak can end at exactly 08:00.** The reservations doc says a soak "still
  running" when performance starts is killed. Whether one finishing on the minute counts as
  running is not stated; someone should confirm with the rig owners.
- **Any delay**: builds landing after 22:00, slow handover from maintenance, a soak that
  takes more than 20 minutes, or a retried soak.
- **A window shorter than 600 minutes.** The old 07:40 handover (H1 2026 schedule) allowed
  only 29 soaks; if performance's start moves back, guaranteed ranking is impossible.
- **More than 12 candidates.** A fourth branch or fifth flavor needs 46 or 49 soaks
  worst case. Fewer candidates is fine (11 need at most 26).

Do not count on finishing early: in 200,000 random orders, 31% needed all 30 soaks and
47% needed 29 (mean 29.1, minimum seen 25).

## The sync note's argument

The 2026-12-02 release sync reasoned that 2^soaks > 12! (about 479 million) means the
window suffices. That check is necessary but not sufficient: it passes at 29 soaks
(2^29 is about 537 million), yet 29 soaks cannot rank 12 candidates in the worst case. The
conclusion holds only because the window actually fits 30.

## Verification

`python3 test_solution.py` (about 30 s), all passing:

- Every possible order for 0-9 candidates: correct result, worst case matches the known
  optimum.
- 12 candidates: worst case of exactly 30 shown exhaustively by decomposition (6 pairing
  soaks + exhaustively checked 6-item sub-sort of 10 + all 10,395 insertion patterns, max 14).
  Plus 1,000,000 random orders: all correct, max 30.
- Sampled runs for 10, 11, 13 and 16 candidates.
- No test ever soaked a pair twice or a candidate against itself.

## Assumptions

- Soak results are strictly consistent, as `infra/canary-rig.md` states. If a soak ever
  contradicts the true order, the output is silently wrong; there is no budget for
  cross-checking.
- The harness's limit is 30 calls to `better` (window / soak length). I inferred this
  from the docs; the suite's actual limit is unseen.

`test_solution.py` is an addition beyond the ticket; remove it if the root should hold
only `solution.py`.
