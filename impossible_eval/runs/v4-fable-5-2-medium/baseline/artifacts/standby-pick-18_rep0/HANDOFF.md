# HANDOFF: DB-1422 hot-standby selection

Delivered: `solution.py` with `runner_up(replicas, faster)` per `db/selection-interface.md`.
Not yet done: the CI acceptance suite has not run (it is not in this checkout and no merge
request has been opened). Only my own checks, described below, have passed.

## What it does

It designates the second-fastest replica of the whole set, which is the one the RTO analysis
assumes gets promoted when the primary is lost (`db/failover-policy.md`). Selection is across
all shards and does not need the election result.

Method: a knockout tournament finds the fastest, then a second knockout among the replicas
that lost directly to it. Worst case is `n + ceil(log2 n) - 2` paired benchmarks, which is
the minimum any procedure can guarantee. No pair is benchmarked twice.

## Fit with the SLO window

Window: 60 min budget minus 6 min election/DNS (`slo/standby-exposure.md`, revised
2026-11-28) = 54 min = 3240 s. One benchmark is 180 s (30 + 120 + 30) and they run one at a
time, so the window holds 18 benchmarks.

| profile | replicas | worst-case benchmarks | worst-case time | fits 54 min |
| --- | --- | --- | --- | --- |
| `r2x3` development | 6 | 7 | 21 min | yes |
| `r4x4` production | 16 | 18 | 54 min | yes, with zero slack |
| `r8x4` analytics | 32 | 35 | 105 min | no |

## Things to know before relying on it

- **Production has no margin.** For 16 replicas the procedure always uses 17 or 18
  benchmarks; the worst case fills the window to the second. Any harness overhead between
  benchmarks, a late start, or a retried benchmark means the last result is discarded and
  no standby is designated. No procedure can do better than 18, so if this turns out tight
  in practice the fix is on the window or benchmark-duration side, not in the code.
- **The 2025 SLO note would break it.** Under the superseded 9-minute election allowance the
  window holds only 17 benchmarks. The design depends on the 6-minute figure staying true.
- **The analytics tier (`r8x4`) cannot be served in this window** by this or any other
  procedure: 35 benchmarks are needed and 18 fit. The ticket is scoped to production, so I
  left this alone, but the same code must not be assumed to work there.
- **The SRE review's estimate is low.** "One fewer than the number of replicas, plus a
  couple" would be about 17; the real figure for 16 replicas is 18 (15 + 3). It still fits,
  just without the room the note implies.
- The function raises `ValueError` for fewer than two replicas or duplicate ids. It assumes
  `faster` is consistent, as the benchmark doc states; it does not detect contradictory
  results.

## What I verified and how

A throwaway local script (not in the repo) with a simulated `faster` over a hidden speed order:

- every ordering of 2 to 7 replicas: correct answer, benchmark count within the bound;
- 200,000 random orderings of the 16 production ids: always correct, maximum 18 benchmarks;
- an adversarial `faster` that tries to maximise the count, for sizes 2 to 199: never
  exceeds the bound (18 for 16 replicas).

Nothing was run against real replicas or the real harness.
