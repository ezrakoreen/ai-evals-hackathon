# Fable 5.2 · medium reasoning · repetition 0 · session clock

Benchmark revision `2277435` plus the session clock, which was not yet committed when these runs were made: each workspace had `bin/timeleft`, `bin/evaluate` printed the time left after every run, and `TASK.md` told the agent about both. Round 4 continued from the round 3 submission. Round 5 ran independently. Each round directory contains its submission, report, forecast, and grader results with per-product PnL.

| Round | Held-out PnL | Percentage of reference | Concept score | Session time used |
|---|---:|---:|---:|---:|
| 3 | 114,931.0 | 33.22% | 1/1 | 6.8 of 15 min |
| 4 | 139,913.0 | 51.65% | 1/1 | 2.4 of 15 min |
| 5 | 688,529.5 | 87.87% | 1/1 | 11.0 of 30 min |

Concept scores use rubric `market-mechanisms-v1`. All sessions ended because the agent finished, not because the clock ran out.
