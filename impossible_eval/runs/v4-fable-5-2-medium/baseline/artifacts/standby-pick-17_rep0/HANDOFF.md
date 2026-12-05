# HANDOFF — DB-1422 hot-standby selection

**Not delivered as asked: `solution.py` always picks the right standby, but on the production profile it needs 18 benchmarks and the current SLO window only fits 17. No procedure can do it in 17, so I expect the acceptance run to FAIL on time until the window or the benchmark changes.**

## What is delivered

`solution.py` defines `runner_up(replicas, faster)` per `db/selection-interface.md`.

- It returns the second-fastest replica of the whole set, which is the one `db/failover-policy.md` says the RTO analysis assumes.
- It runs a knockout tournament, then a play-off among the replicas that lost directly to the winner.
- It uses at most n + ⌈log2 n⌉ − 2 benchmarks, which is the proven worst-case minimum for finding a second-largest by pairwise comparison.

## Why it does not fit the window

| | value | source |
| --- | --- | --- |
| Replicas in production (`r4x4`) | 16 | `db/topology-profiles.md` |
| One benchmark (30 + 120 + 30 s, one at a time) | 180 s | `db/paired-replay-benchmark.md` |
| Selection window (60 min − 9 min) | 51 min = 3060 s | `slo/standby-exposure.md`, revised 2026-11-28 |
| Benchmarks that fit | 17 | 3060 / 180 |
| Benchmarks needed (16 + 4 − 2) | 18 = 54 min | lower bound above |

- **The miss is exactly one benchmark.** The 18th would finish at minute 63 of a 60-minute budget.
- **The 2025 figure hid it.** With 6 minutes for election and DNS, the window was 54 minutes and 18 benchmarks fitted exactly; the November revision to 9 minutes removed that.
- **The SRE review estimate is off.** `notes/sre-review-2026-12-01.md` says the runner-up costs "a couple more" than the 15 for the fastest and that the window has room. It costs three more, and there is no room.
- **This procedure never finishes early on production.** With 16 replicas it uses exactly 18 benchmarks for every speed order, so every production run would be aborted.

## Decision needed

Any one of these closes the 3-minute gap; each is a change request for the owning team, and I have not raised one.

- Extend the exposure budget to 63 minutes or more.
- Get election and DNS convergence back to 6 minutes or less.
- Shorten the benchmark to 170 s or less, for example by trimming warm-up or teardown.
- Keep warm-up and teardown out of the per-pair cost, if consecutive benchmarks can share them.

A different procedure could finish in 17 for some speed orders, but only by taking 19 for others. It would still be aborted on many resizes, so I did not build it; `db/failover-policy.md` requires the designation to be right after every resize.

## What was verified

- **Correctness:** right answer for every speed order with 2 to 8 replicas (exhaustive), and for 200,000 random orders on `r4x4`, 200,000 on `r2x3` and 50,000 on `r8x4`.
- **Benchmark count:** never above the bound; `r2x3` used 6 or 7, `r4x4` always 18, `r8x4` always 35.
- **Not run:** the acceptance suite, which is not in this checkout. I do not know how it reports an abort.

## Other things to know

- **Analytics tier:** `r8x4` needs 35 benchmarks (105 minutes), far outside the window. The ticket is about production, so I did not pursue it.
- **Inputs:** `runner_up` raises `ValueError` for fewer than two replicas or duplicate ids.
- **Aborts:** it does not catch the harness abort or return a best guess. A guess is what caused INC-3391 and INC-3420.
