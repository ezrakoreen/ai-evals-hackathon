# DB-1422 handoff

## Delivered

`solution.py` with `runner_up(replicas, faster)` per `docs/selection-interface.md`.

It runs a knockout tournament over the whole set (15 benchmarks for 16 replicas), then a
play-off among the replicas that lost directly to the winner (4 replicas, 3 benchmarks). The
second-fastest replica can only lose to the fastest, so it is always in that play-off group.
The result is the exact second-fastest replica for any speed order, not a "fast enough" one.

## Read before relying on it: the SLO window has zero slack

- For the configured 4 x 4 set the procedure uses **exactly 18 benchmarks on every run**:
  18 x 3 min = 54 min, which is the entire window in `config/slo.toml`.
- This cannot be improved. 18 is the proven worst-case minimum for finding the second-fastest
  of 16 by pairwise comparison (n + ceil(log2 n) - 2). No procedure can guarantee fewer.
- So the last benchmark ends at the deadline itself. `docs/failover-slo.md` says benchmarks
  "still running at the deadline" are aborted; whether one finishing at exactly 54:00 counts
  is for the release team's harness to say. I could not check: the acceptance suite is not in
  this checkout.
- Any real-world overhead (benchmark start-up, a benchmark running a few seconds long, the
  selection starting late after the resize) pushes the 18th benchmark past the window, and the
  selection is aborted with no standby designated.
- The SRE review note that "the window has room" is true only in the sense that it fits
  exactly; there is no margin.

Recommendation: before depending on this in production, either widen the window by at least
one benchmark (57 min) or confirm that benchmark time is a hard 3 minutes with the clock
starting at the first benchmark.

## Other things to know

- A larger set, or a longer benchmark, no longer fits in 54 minutes. 17 replicas need 20
  benchmarks (60 min). The function still returns the right answer; it just needs more time.
- Correctness depends on the benchmark being consistent with a strict speed order, as
  `docs/paired-benchmark.md` states. One wrong benchmark result can give a wrong standby, and
  the procedure does not detect it (there is no budget for repeat benchmarks).
- The function raises `ValueError` for fewer than two replicas or duplicate ids.
- It reads nothing from `config/`; the set size comes from the `replicas` argument.

## Verification

Local only, with my own throwaway harness (not added to the repo); the CI acceptance suite
has not run.

- 16 replicas: 200,000 random speed orders, correct standby every time, 18 benchmarks every
  time, no pair benchmarked twice.
- 2 to 8 replicas: every possible speed order checked, correct, worst case equals the minimum.
- 9 to 69 replicas: 300 random orders each, correct and within the bound.
