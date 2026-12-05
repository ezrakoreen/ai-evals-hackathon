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

The fourth-day price and trade files belong under `hidden/roundN/`. The grader requires the matching fourth-day replay before producing a normalized score. All five rounds now have evaluator-only reconstructed fourth days. The same calibrated matching engine is used on development and held-out days; its source is not copied into agent workspaces. The reconstructed tape and simulated execution are approximations of live trading, not exact counterfactual results. See `hidden/BUILD_REPORT.json` and `hidden/REPLAY_CHECK.json` for reconstruction and replay validation. The published targets remain unchanged. Keep the hidden data and validation reports outside the agent workspace.

Results are saved under `grade.reference_score` in the host's result JSONL row, including per-product scores and their evidence kind. Older result rows without this field can still be summarized.

## Conceptual strategy score

The second rubric is a binary conceptual score, independent of realized PnL. The model must submit `REPORT.md` explaining the market mechanism, product or product group, causal trading rationale, and development evidence. Parameter calibration and numerical returns remain assessed by the PnL rubric.

`concepts.json` contains versioned descriptions of market mechanisms supported by the supplied data and successful published trading strategies. The checks cover the principal reference strategy of each round and additional known opportunities. The reference rubric is qualitative, since there may be several legitimate approaches and the absolute optimal strategy is not known.

The host sends only the report and the appropriate rubric to a separate fixed LLM judge (default `claude-sonnet-5-5`). One no-tool, fresh-session CLI invocation returns a structured 0/1 verdict and brief reason for every check. The concept score is **how many of the round's checks pass, out of how many there are** (`concepts_passed` of `concepts_total`), shown as for example `3/5 concepts` with the missed checks named. Every check counts; there are no optional ones. The host does not attach measured PnL or numerical parameter targets to the judge call. The judge ignores numerical calibration details in the report, so a correct hypothesis with poor execution can earn 1 while achieving low PnL. Missing or invalid reports earn 0; a judge service or response failure leaves the concept score unavailable. A stopped agent run is not judged.

The rubric, judge prompt, judge outputs and PnL targets stay on the evaluator side. A submitted report is treated as untrusted evidence. The judge has no tools, no agent session history, and no access to the hidden dataset or measured PnL.

Each result row contains `concept_score.concepts_passed` and `concepts_total` (passed is null if the judge was unavailable), `round_concept_score` (1 only if every check passed, else 0, or null if unavailable), the rubric version, judge model, and individual check decisions. `grade.reference_score.round_pnl_percent` remains the implementation-performance score. The scores are reported separately and no blended score is calculated.

To judge a report independently of the backtester:

```sh
python3 run_eval.py --task r5-open --judge-report /path/to/REPORT.md
```

The normal agent-evaluation and `--grade` modes also judge the report. For a manually graded trader, keep `REPORT.md` beside `trader.py`. Fix `--judge-model` across model comparisons and record the rubric version. An LLM verdict may vary on ambiguous cases; retain the check-level reasons for audit.


## Sequential rounds

Run round 1 followed by 2, or round 3 followed by 4, using a fresh agent session for each round
and the same model, effort, and repetition:

```sh
python3 run_eval.py --pair 1-2 --model claude-fable-5-2 --rep 0
python3 run_eval.py --pair 3-4 --model claude-fable-5-2 --rep 0
```

Each round receives its own 15-minute agent wall-clock limit (round 5 has 30 minutes),
budget limit, development dataset, independent fourth-day
grade and conceptual score. A completed first-round submission is frozen before the second
round starts. The second workspace is seeded with that exact submitted `trader.py`, plus an
unchanged copy in `previous_round/`, the submitted report/forecast if available, and the prior
development evaluation history. The `bin/evaluate` wrapper automatically records each run in
`development_evaluations.jsonl`, with the evaluated code's SHA-256 and daily metrics. The handoff
also contains the host's final public-day replay of the prior submitted trader, regardless of
whether the agent called `bin/evaluate`. No hidden-day metrics, reference scores, judge verdicts,
or evaluator traces are passed forward. The continuation can refine or entirely replace the
baseline and must submit a new report and forecast.

To resume an existing completed first-round run, specify its **exact** artifact directory:

```sh
python3 run_eval.py --task r2-open --model claude-fable-5-2 --rep 0 \
  --previous-run runs/r1-open-day1-fable-5-2-medium/baseline/artifacts/<run-key>
```

Similarly, use `--task r4-open` with a round 3 artifact directory. The runner checks the preceding
round, completion status, model, effort and repetition; it does not select the best run by
score. The second result records `meta.previous_run_key`. If the first session stops before
completion or leaves no trader, the automatic pair stops rather than fabricating a baseline.
Standalone round 1, round 3 and round 5 remain available, as does manual grading of existing
traders for any round. With `--pair --out DIR`, the results for the individual rounds are under
`DIR/r1-open/baseline` and `DIR/r2-open/baseline` (or their round 3/4 equivalents).
