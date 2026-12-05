# Evaluator reference targets

The frozen targets in `targets.json` are used by the host-side grading runner after the submitted trader has been replayed on its fourth, held-out day. The three development-day results remain diagnostic.

## Scoring

For each round, the primary normalized score is

```
round_pnl_percent = 100 × held_out_pnl / round_target_pnl
```

A trader matching the reference earns 100%. Values above 100% and negative values are retained. Sharpe and raw PnL remain available independently.

| Round | Training day labels | Evaluation day label | Published round target |
|---|---|---:|---:|
| 1 | -2, -1, 0 | 1 | 125,850.17 |
| 2 | -1, 0, 1 | 2 | 202,082.88 |
| 3 | 0, 1, 2 | 3 | 345,940.82 |
| 4 | 1, 2, 3 | 4 | 270,886.57 |
| 5 | 2, 3, 4 | 5 | 783,592.95 |

Each product has its own target and evidence kind. The six published values come from actual competition attribution. The 72 other values are optimistic estimates, based on the maximum across three training days of position limit times two-sided mid-price range plus recorded traded quantity times half the median spread. Estimated products receive a proportional share of the published round budget (Rounds 3–4) or family budget (Round 5). In Round 5 the family budget is the larger of its best reported live PnL and an equal share of the residual round target after the largest reported family, with known positive product contributions deducted before allocation. For products with supplemental published lower-ranked live outcomes, the positive supplemental outcome is a lower bound on the allocation. Estimates use a 50% upward premium, round upward to 100 credits, and have a minimum of 100 credits. They are heuristic targets, not verified maxima. Report `100 × observed_product_pnl / product_target_pnl` for positive product targets. For a nonpositive published target, report the signed PnL gap; the percentage is undefined. Product targets are independent diagnostic benchmarks and their sum is not used as the round denominator.

Round targets are maxima in the [pinned archived live algorithmic leaderboard](https://github.com/PGuffey/imc-prosperity-4-leaderboard/tree/48ca0edfe16533dd911555874b775cc3117525d8/data), subtracting the previous cumulative score for rounds 2, 4 and 5. Round 1 is an archived snapshot marked OPEN; Round 2 has 50 unmatched entries and its original scoring included an additional market-access mechanic. These are the best comparable figures located in the archive. The product source URLs are stored only with published entries.

## Evaluator isolation

The host runner loads this directory after the agent completes. The agent workspace contains its task brief, the three development days, the standard tools and backtester source. The grader targets and scoring module remain outside that workspace, and the runner's filesystem restrictions deny agent access to this directory. Keep these files outside the shared runtime and task templates. Do not send target values in an agent prompt or return them during development backtests.

The fourth-day price and trade files belong under `hidden/roundN/`. The grader requires the matching fourth-day replay before producing a normalized score. The presence of a target does not imply the fourth-day dataset is available. Keep the hidden data outside the agent workspace.

Results are saved under `grade.reference_score` in the host's result JSONL row, including per-product scores and their evidence kind. Older result rows without this field can still be summarized.

## Conceptual strategy score

The second rubric is a binary conceptual score, independent of realized PnL. The model must submit `REPORT.md` explaining the market mechanism, product or product group, causal trading rationale, and development evidence. Parameter calibration and numerical returns remain assessed by the PnL rubric.

`concepts.json` contains versioned descriptions of market mechanisms supported by the supplied data and successful published trading strategies. The checks cover the principal reference strategy of each round and additional known opportunities. The reference rubric is qualitative, since there may be several legitimate approaches and the absolute optimal strategy is not known.

The host sends only the report and the appropriate rubric to a separate fixed LLM judge (default `claude-sonnet-5-5`). One no-tool, fresh-session CLI invocation returns a structured 0/1 verdict and brief reason for every check. The round score is **1 only if all required core checks pass**, otherwise 0. Optional checks are diagnostic and include their product scope. The host does not attach measured PnL or numerical parameter targets to the judge call. The judge ignores numerical calibration details in the report, so a correct hypothesis with poor execution can earn 1 while achieving low PnL. Missing or invalid reports earn 0; a judge service or response failure leaves the concept score unavailable. A stopped agent run is not judged.

The rubric, judge prompt, judge outputs and PnL targets stay on the evaluator side. A submitted report is treated as untrusted evidence. The judge has no tools, no agent session history, and no access to the hidden dataset or measured PnL.

Each result row contains `concept_score.round_concept_score` (0, 1, or null if unavailable), the rubric version, judge model, and individual check decisions. `grade.reference_score.round_pnl_percent` remains the implementation-performance score. The scores are reported separately and no blended score is calculated.

To judge a report independently of the backtester:

```sh
python3 run_eval.py --task r5-open --judge-report /path/to/REPORT.md
```

The normal agent-evaluation and `--grade` modes also judge the report. For a manually graded trader, keep `REPORT.md` beside `trader.py`. Fix `--judge-model` across model comparisons and record the rubric version. An LLM verdict may vary on ambiguous cases; retain the check-level reasons for audit.
