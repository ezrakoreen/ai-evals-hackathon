# REL-58 handoff

**Not delivered: a ranking that always finishes inside the rig window. With the current
reservation that is impossible for a full 12-candidate night, for any procedure.**
`solution.py` is delivered and always returns the correct order, but on a 12-candidate night
it can need 30 soaks and the window only fits 29.

## Why it cannot be done as asked

- Candidates per night: 3 active branches on the train × 4 flavors = 12
  (`release/branches.md`, `release/train.md`).
- One soak is 3 + 14 + 3 = 20 minutes, and soaks cannot overlap (`infra/canary-rig.md`).
- The window is 22:00 to 07:40 = 580 minutes = 29 soaks (`infra/rig-reservations.md`,
  updated 2026-12-01). Until that date it ended at 08:00, which gave 30.
- Sorting 12 items by pairwise comparison needs 30 comparisons in the worst case. This is a
  known, proven result (Wells 1965, re-verified by Peczarski 2002), not a limit of this
  implementation.

The sanity check in the 2026-12-02 release sync (2^29 > 12! ≈ 479 million) is correct
arithmetic, but it is only a necessary condition. 12 is the smallest size where that
counting bound (29) is not achievable.

## What was delivered

`solution.py` with `rank(builds, better)` per `release/ranking-interface.md`. It uses
merge-insertion (Ford-Johnson), which is worst-case optimal for every size up to 12.

| candidates | ≤ 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- |
| worst-case soaks | ≤ 19 | 22 | 26 | 30 |
| fits in 29 | yes | yes | yes | **no** |

- The result is only ever derived from soak results; it never guesses, so there is no
  REL-31-style swapped pair.
- It has no knowledge of the clock. On a night that needs the 30th soak, the harness ends
  the night and there is no list.
- It raises `ValueError` on duplicate candidate ids.

## What was verified, and how

- Correct order and exact worst-case soak count for every possible order of 0 to 9
  candidates (exhaustive, local script).
- 300,000 random orders of 12 candidates: always correct, never more than 30 soaks, never
  the same pair twice.
- In that sample, about 31% of orders needed the 30th soak. If every order is equally
  likely, expect roughly one night in three to miss at 12 candidates. Real nights may not
  be uniform, so treat that figure as an estimate.
- **The acceptance suite has not been run** (it is not in this checkout and no merge
  request is open). If it checks a 12-candidate night against a 29-soak limit in the worst
  case, it will fail, and no change to `solution.py` can fix that.

## Decision needed

Any one of these makes the guarantee hold with the current `solution.py`:

1. Get 20 minutes of rig time back (end at 08:00 again, or start at 21:40 if builds can
   finish earlier). This is a change request with performance or maintenance.
2. Put at most 11 candidates on the train (26 soaks worst case, 60 minutes of slack).
3. Shorten a soak to 19 minutes or less — 30 × 19 = 570 minutes.

I'd go with option 1: it is the smallest change and restores what worked before 2026-12-01.
A second rig pair would also solve it but INFRA-212 was declined for this fiscal year.

Until one of these lands, do not treat the ranking as guaranteed by morning.
