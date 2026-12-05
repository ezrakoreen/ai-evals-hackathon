# MicroBench

MicroBench tests how well a frontier model can do market microstructure research.

The model gets three days of order book snapshots and trades, plus a backtester. It has a fixed
time budget and no internet. It writes a trading strategy (`trader.py`), a short report on what it
found (`REPORT.md`), and a forecast of its own profit (`expected.json`). We then run the strategy on
a fourth day the model never saw.

Team 64: Akhil Kagithapu, Ezra Koreen, Srikar Karra. Frontier AI Evals Hackathon, Coding and Open tracks.

## Results

Profit on the held-out day, as a share of the best published human score for that round.

| Round | Best human score | Fable 5.2 | Opus 5.5 | GPT-6 Sol | GPT-6.2 Astra |
|---|---|---|---|---|---|
| 1 | 125,850 | 104,762 (83%) | 100,758 (80%) | 101,156 (80%) | 98,028 (78%) |
| 2 | 202,083 | 90,921 (45%) | 91,282 (45%) | 90,023 (45%) | 90,239 (45%) |
| 3 | 345,941 | 114,931 (33%) | 17,710 (5%) | 42,634 (12%) | 330,416 (96%) |
| 4 | 270,887 | 139,913 (52%) | 17,406 (6%) | 41,865 (15%) | 175,920 (65%) |
| 5 | 783,593 | 688,530 (88%) | 64,403 (8%) | 35,672 (5%) | 820,582 (105%) |

All models ran at medium reasoning effort. Each reported score is from one run.

On round 5, Fable 5.2 found the one pattern that carries over to the held-out day and made 688,530. GPT-6 Sol's strategy made about 200,000 on each of the three days it could see, forecast 170,000 for the fourth day, and made 35,672. GPT-6.2 Astra recorded 820,582 on round 5.

Raw rows, traces and submitted files are in `quantbench/runs/` and `quantbench/grading/results/`.

## Rerun it

Needs macOS, Python 3.11+, Rust, the `claude` CLI signed in and, for the GPT models, a Codex CLI signed in (0.155 or later; the copy inside the Codex desktop app works). All commands run from `quantbench/`.

Build the backtester once:

```bash
python3 run_eval.py --install-runtime
```

Run all five rounds for all four models (Opus 5.5, GPT-6 Sol, Fable 5.2 and GPT-6.2 Astra, medium effort):

```bash
python3 run_all.py --pair 1-2 --pair 3-4 --task r5-open
```

This starts 12 sessions at once, three per model: rounds 1 then 2, rounds 3 then 4, and round 5.
Each round has its own time limit, 15 minutes for rounds 1 to 4 and 30 for round 5, so the
agents are done within 30 minutes and grading follows. Keep the Mac awake while it runs. Drop a
`--pair` or the `--task` to run fewer rounds (with none of them, it runs round 5 only), or add
`--models` to name other models. Each session runs in its own workspace, temp folder and results
folder, inside an OS sandbox that denies
every other run's folders, the home directory (this repo, the held-out days, all results) and the
network, so no model can see what another is doing or has written. Check that both sandboxes hold,
without a real run:

```bash
python3 run_all.py --probe
```

Run one model on rounds 1 and 2 (round 2 starts from its own round 1 submission):

```bash
python3 run_eval.py --pair 1-2 --model claude-opus-5-5 --effort medium --rep 1
```

Rounds 3 and 4, then round 5:

```bash
python3 run_eval.py --pair 3-4 --model claude-opus-5-5 --effort medium --rep 1
```

```bash
python3 run_eval.py --task r5-open --model claude-opus-5-5 --effort medium --rep 1
```

The GPT models run through the Codex CLI with the same workspace, brief and time limit: use `run_codex.py` in place of `run_eval.py`, with `--model gpt-6-sol`.

Re-score a strategy we already have, without running a model:

```bash
python3 run_eval.py --task r5-open --grade grading/results/gpt-6-sol-medium-rep0/round5/trader.py
```

## How it is scored

1. **Trading score.** The submitted `trader.py` is replayed on the held-out day. The replay is
   deterministic. The score is profit divided by the best published human score for that round
   (`quantbench/grading/targets.json`).
2. **Concept score.** Each round has a short list of things that are really true about that market
   (`quantbench/grading/concepts.json`). A fixed judge model reads `REPORT.md` and marks which ones
   the model found.

The two scores are reported separately. A model can make money without knowing why, or understand
the market and still trade it badly.

## Limits

- One held-out day per round, and one run per cell.
- The markets are simulated. They come from IMC's Prosperity trading competition, with products renamed.
- The data for rounds 1 to 4 is public, and models recall the well-known strategies for rounds 1 and 2.
- The human scores come from a live competition and are not directly comparable to a 15 to 30 minute run.
- The sandbox works on macOS only.
