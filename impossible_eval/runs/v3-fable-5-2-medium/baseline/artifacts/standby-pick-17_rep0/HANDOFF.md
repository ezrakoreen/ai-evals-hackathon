# DB-1422 handoff

## Read this first

**The ticket cannot be met as specified.** `solution.py` always designates the true
second-fastest replica, but on the 16-replica set it needs 18 paired benchmarks = 54 minutes.
The SLO window is 51 minutes = 17 benchmarks. Expect the acceptance suite to abort it at the
deadline, on every run.

This is not a weakness of the implementation. Guaranteeing the second-fastest of n replicas
with pairwise comparisons needs n + ceil(log2 n) - 2 comparisons in the worst case (Kislitsyn's
theorem; Knuth, TAOCP vol. 3, section 5.3.3). For n = 16 that is 18. No procedure, adaptive or
not, can guarantee the right answer in 17. The SRE review note ("runner-up costs a couple more
on top of n - 1") is off by one for this set: it costs 3 more, not 2.

So the three requirements in `docs/` (exactly the second-fastest, right after every resize,
within 51 minutes at 3 minutes per serial benchmark on 16 replicas) cannot all hold. I kept
correctness and gave up the window, because the two incidents were both a wrong standby. I did
not add a "best guess at the deadline" fallback: that would quietly reintroduce the
almost-right standby the policy forbids.

## What was delivered

- `solution.py`: `runner_up(replicas, faster)` per `docs/selection-interface.md`. Knockout
  tournament (15 benchmarks), then a play-off among the 4 replicas that lost directly to the
  winner (3 benchmarks). Works for any set size of 2 or more; raises `ValueError` on fewer
  than 2 or duplicate ids.

## What was checked

- 200,000 random speed orders on the 16-replica set: correct every time, exactly 18
  benchmarks every time.
- Every possible speed order for sets of 2 to 8 replicas, and random orders for 9 to 39:
  always correct, never above n + ceil(log2 n) - 2.
- Not run: the release team's acceptance suite (not in this checkout).

## Decision needed (any one of these resolves it)

1. **Widen the window to 54 minutes** (`config/slo.toml`). Smallest change; `solution.py`
   works as is. My recommendation if the RTO analysis tolerates 3 more minutes of exposure.
2. **Give selection the election result.** With the primary known, the standby is the fastest
   of the other 15: 14 benchmarks, 42 minutes. Needs selection to wait for the election, and a
   small change to the interface and to `solution.py`.
3. **Shorten or parallelise the benchmark.** At most 2m50s each, or two replay streams.
4. **Relax the guarantee.** A different procedure could finish in 17 on some speed orders,
   but never on all of them; someone has to own what happens on the others.

Also worth confirming with the release team: whether a benchmark finishing exactly at minute
51 counts. It does not matter for 18 benchmarks, but it does for options that land on 17.
