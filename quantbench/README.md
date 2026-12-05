# QuantBench

An agent gets three days of order book and trade data for a trading round, writes a `trader.py`, and is scored on a fourth day it never sees. Grading is described in [grading/README.md](grading/README.md), the exchange simulator in [backtester/README.md](backtester/README.md).

## Run all four models

```bash
python3 run_all.py
```

Run it from this folder. It starts Claude Opus 5.5, GPT-6 Sol, Claude Fable 5.2 and GPT-6.2 Astra on round 5 at the same time, all at medium effort, and prints one results table when they finish.

| Command | What runs |
|---|---|
| `python3 run_all.py` | Round 5, all four models |
| `python3 run_all.py --pair 3-4` | Round 3, then round 4 continuing from it, all four models |
| `python3 run_all.py --pair 3-4 --task r5-open` | Both of the above, eight sessions at once |
| `python3 run_all.py --models claude-fable-5-2 gpt-6.2-astra` | Only the models named |
| `python3 run_all.py --probe` | No real run: checks both sandboxes hold (cheap models, about two minutes) |

Results go to `runs/lineup-<time>/`, or the folder given with `--out`: one `<model>-<effort>/<task>/baseline/` folder per session, laid out as `run_eval.py` writes it, and one log per session beside them.

### What keeps the agents apart

Each session is its own run of `run_eval.py` (Claude models, through Claude Code) or `run_codex.py` (GPT models, through the Codex CLI). Each gets its own workspace folder, temp folder, process group and results folder, and runs inside an OS sandbox that:

- denies every workspace and temp folder except the agent's own, so no agent can read or change another's files, during the run or after it;
- denies the home directory, which holds this repo, the hidden day, the grading rubric, every session's results and both CLIs' own session data;
- denies the network to everything the agent runs;
- lets the agent run the backtester but not read it.

`python3 run_all.py --probe` tests each of these from inside both sandboxes. The Codex runner also tests its sandbox, with no model involved, before every run, and does not start the agent if the test fails. Run the probe after changing either runner or updating either CLI.

Two limits to know about. Sessions of the same vendor share that vendor's account and rate limits. And the sandbox rules are specific to macOS.

## First-time setup

```bash
python3 run_eval.py --install-runtime
```

This builds the backtester and installs it, with its Python, in `/Users/Shared/quantbench-runtime`. Repeat it after any change to the backtester. The Claude models need the `claude` CLI signed in; the GPT models need a Codex CLI with permission profiles (0.155 was used) signed in with `codex login`. If `codex` on your `PATH` does not start, `run_codex.py` falls back to the copy inside the Codex or ChatGPT desktop app, or to the binary named in `QUANTBENCH_CODEX`.

## One model at a time

`run_eval.py` and `run_codex.py` take the same options; `python3 run_eval.py --help` lists them.

```bash
python3 run_eval.py --task r5-open --model claude-fable-5-2 --effort medium
```

```bash
python3 run_codex.py --pair 3-4 --model gpt-6-sol --effort medium
```
