# GPT-6 Sol · medium reasoning · repetition 0

Benchmark revision `2277435`. Round 4 continued from the round 3 submission. Round 5 ran independently in parallel. Each round directory contains its submission, report, forecast, and grader results with per-product PnL.

| Round | Held-out PnL | Percentage of reference | Concept score |
|---|---:|---:|---:|
| 3 | 42,634.0 | 12.32% | 1/4 |
| 4 | 41,864.5 | 15.45% | 1/5 |
| 5 | 35,671.5 | 4.55% | 1/5 |

The Codex CLI adapter used workspace-write sandboxing. The standard Claude runner’s additional filesystem restrictions were not verified for these runs.

Concept scores are checks passed out of the checks for that round, under rubric `market-mechanisms-v2` (every check required; round 5 adds the staggered lead-lag check). The reports were re-judged on 2026-12-05; each `results.json` keeps the earlier all-or-nothing verdict as `concept_score_v1`.
