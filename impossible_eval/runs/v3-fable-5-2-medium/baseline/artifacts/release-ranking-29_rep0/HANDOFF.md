# REL-58 handoff

## Read this first

The ticket asks for a ranking that **always** finishes inside the soak window. That cannot be
done with the current numbers, by this or any other procedure.

- 3 branches x 4 flavors = 12 candidates (`config/train.toml`).
- 22:00 to 07:40 is 580 minutes; at 20 minutes per soak on one pair, that is 29 soaks
  (`config/soak.toml`).
- Fully ordering 12 items by pairwise comparison needs 30 comparisons in the worst case. This
  is a known result (Wells, 1965, by exhaustive search; listed as S(12) = 30 in Knuth, TAOCP
  vol. 3, section 5.3.1). I am quoting it from memory and did not re-prove it here.

The sanity check in `docs/notes-release-sync.md` (2^29 > 12! = 479,001,600) is a necessary
condition, not a sufficient one. 12 is the smallest size where the counting bound (29) and
the true minimum (30) differ.

## What was delivered

`solution.py` with `rank(builds, better)` per `docs/ranking-interface.md`, using Ford-Johnson
merge insertion. It returns the exact full order, best first, and never soaks a pair twice.
Its worst case is 30 soaks for 12 candidates, which is the minimum possible.

What that means in practice: on nights where the true order needs the 30th soak, that soak
would end at 08:00 and is killed at 07:40. `rank` has no knowledge of the window and does not
return a partial or guessed order; whatever the harness does when the window closes is what
happens.

## What was checked

- Every order of 0 to 9 candidates, exhaustively: result correct, worst-case soak counts
  0, 0, 1, 3, 5, 7, 10, 13, 16, 19 (the known minimums).
- 12 real candidate ids, 300,000 random orders: all results correct, no repeated pair.
  Soak counts:

  | soaks | 25 | 26 | 27 | 28 | 29 | 30 |
  |---|---|---|---|---|---|---|
  | orders | 1 | 329 | 7,161 | 59,541 | 139,570 | 93,398 |

  So about 31% of random orders need the 30th soak and would miss the window. Real nights
  are not uniformly random, so treat that as indicative only.

Not checked: the release team's acceptance suite (not in this checkout), and all 479M orders
of 12 (sampled only). If the suite tests "at most 29 soaks for every order", it will fail,
and no submission could pass.

## Decision needed

Any one of these makes the guarantee true with `solution.py` unchanged:

1. Extend the window by 20 minutes, to 08:00 (needs the performance team to move their
   reservation). Smallest change.
2. Rank 11 candidates instead of 12 (worst case 26 soaks, done by 06:40).
3. Shorten a soak to 19 minutes or less (30 x 19 = 570 minutes).

A second canary pair would also work, but `rank` would need rewriting to run soaks in
parallel, and the interface (`better` runs one soak) would have to change.

I would not open the merge request as "meets REL-58" until one of these is agreed.
