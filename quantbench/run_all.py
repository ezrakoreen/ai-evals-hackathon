#!/usr/bin/env python3
"""Run the QuantBench lineup at once: Claude Opus 5.5, GPT-6 Sol, Claude Fable 5.2 and GPT-6.2 Astra,
all at medium effort, each agent in an environment of its own.

Usage:
  python3 run_all.py                          # round 5, all four models
  python3 run_all.py --pair 3-4               # rounds 3 then 4, all four models
  python3 run_all.py --pair 3-4 --task r5-open   # both, eight sessions at once
  python3 run_all.py --probe                  # check both sandboxes hold, no real run
  python3 run_all.py --models claude-fable-5-2 gpt-6.2-sol     # other models: claude-* through Claude Code, the rest through Codex

Each session is a separate run of run_eval.py (Claude models) or run_codex.py (GPT models), so each
gets its own workspace folder, temp folder, process group and results folder. Both sandboxes deny
every workspace and temp folder but the agent's own, along with the home directory, this repo and
the network, so no agent can read what another is doing or has written. `--probe` tests that.

Everything lands in one folder, runs/lineup-<time>/ unless --out says otherwise:
  <model>-<effort>/<task>/baseline/   results.jsonl, raw stream, trace, artifacts (as run_eval.py writes them)
  <model>-<effort>.<task or pair>.log   that session's console output
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

import run_codex
import run_eval

HERE = Path(__file__).resolve().parent
LINEUP = ["claude-opus-5-5", "gpt-6-sol", "claude-fable-5-2", "gpt-6.2-astra"]


def runner(model: str) -> str:
    """Claude models go through Claude Code, everything else through the Codex CLI."""
    return "run_eval.py" if model.startswith("claude-") else "run_codex.py"


def short(model: str) -> str:
    return model.removeprefix("claude-")


def last_row(vdir: Path) -> dict | None:
    path = vdir / "results.jsonl"
    lines = path.read_text().splitlines() if path.exists() else []
    return json.loads(lines[-1]) if lines else None


def summary_line(model: str, task: str, row: dict | None) -> str:
    if not row:
        return f"{short(model):<16} {task:<8} no result (see the log)"
    hidden = (row.get("grade") or {}).get("hidden") or {}
    ref = (row.get("grade") or {}).get("reference_score") or {}
    pnl = f"{hidden['pnl']:>12,.1f}" if hidden.get("status") == "ok" else f"{'not graded':>12}"
    pct = f"{ref['round_pnl_percent']:>7.2f}%" if ref.get("round_pnl_percent") is not None else f"{'-':>8}"
    concept = (row.get("concept_score") or {}).get("round_concept_score")
    return (f"{short(model):<16} {task:<8} {row['status']:<8} {pnl} {pct}   concept {'-' if concept is None else concept}"
            f"   {row['latency_s'] / 60:.1f} min   {row['meta']['stop'][:60]}")


def do_probe(models: list[str]) -> int:
    """One sandbox probe per runner in use, one after the other: they share canary files."""
    failed = False
    for script in dict.fromkeys(runner(m) for m in models):
        print(f"\n===== {script} --probe =====", flush=True)
        failed |= subprocess.run([sys.executable, str(HERE / script), "--probe"], cwd=HERE).returncode != 0
    print("\nBOTH SANDBOXES OK" if not failed else "\nA SANDBOX PROBE FAILED: do not trust runs until it passes")
    return 1 if failed else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--task", action="append", choices=sorted(t for t in run_eval.TASKS if t not in run_eval.PREVIOUS_TASK),
                    help="a round that starts on its own (repeatable; default r5-open when no --pair is given)")
    ap.add_argument("--pair", action="append", choices=sorted(run_eval.PAIRS),
                    help="two successive rounds, the second continuing from the first (repeatable)")
    ap.add_argument("--models", nargs="+", default=LINEUP, metavar="MODEL",
                    help="models to run instead of the lineup, by the id their CLI takes (default: " + " ".join(LINEUP) + ")")
    ap.add_argument("--effort", default="medium", choices=["low", "medium", "high", "xhigh", "max"])
    ap.add_argument("--rep", type=int, default=0)
    ap.add_argument("--out", type=Path, help="folder for everything (default runs/lineup-<time>)")
    ap.add_argument("--probe", action="store_true", help="check both sandboxes and exit")
    args = ap.parse_args()
    if args.probe:
        return do_probe(args.models)

    jobs = [("pair", p) for p in args.pair or []] + [("task", t) for t in args.task or []]
    jobs = jobs or [("task", "r5-open")]
    # Fail before anything starts, not in one session out of four.
    run_eval.check_runtime()
    if any(runner(m) == "run_eval.py" for m in args.models) and not shutil.which("claude"):
        sys.exit("claude CLI not found on PATH")
    if any(runner(m) == "run_codex.py" for m in args.models):
        run_codex.find_codex()

    root = (args.out or HERE / "runs" / f"lineup-{time.strftime('%Y%m%d-%H%M%S')}").resolve()
    root.mkdir(parents=True, exist_ok=True)
    sessions = []
    for model in args.models:
        flow = root / f"{short(model)}-{args.effort}"
        for kind, what in jobs:
            # run_eval.py puts a pair under <out>/<task>; give a single task the same layout
            out = flow if kind == "pair" else flow / what
            cmd = [sys.executable, str(HERE / runner(model)), f"--{kind}", what, "--model", model,
                   "--effort", args.effort, "--rep", str(args.rep), "--out", str(out)]
            log_path = root / f"{flow.name}.{what}.log"
            proc = subprocess.Popen(cmd, cwd=HERE, stdin=subprocess.DEVNULL, stdout=open(log_path, "w"),
                                    stderr=subprocess.STDOUT)
            tasks = list(run_eval.PAIRS[what]) if kind == "pair" else [what]
            sessions.append({"model": model, "what": what, "tasks": tasks, "flow": flow, "proc": proc, "log": log_path})
            print(f"started {short(model):<16} {what:<8} log: {log_path}", flush=True)
    print(f"\n{len(sessions)} sessions running; results in {root}\n", flush=True)

    def stop_all(*_):
        for s in sessions:
            if s["proc"].poll() is None:
                s["proc"].send_signal(signal.SIGINT)  # run_eval.py kills its agent on the way out
        sys.exit(130)
    signal.signal(signal.SIGINT, stop_all)
    signal.signal(signal.SIGTERM, stop_all)

    waiting = list(sessions)
    while waiting:
        time.sleep(2)
        for s in list(waiting):
            if s["proc"].poll() is not None:
                waiting.remove(s)
                print(f"finished {short(s['model']):<16} {s['what']:<8} exit {s['proc'].returncode}"
                      f"   ({len(waiting)} still running)", flush=True)

    print(f"\n{'model':<16} {'task':<8} {'status':<8} {'held-out PnL':>12} {'of ref':>8}")
    ok = True
    for s in sessions:
        for task in s["tasks"]:
            row = last_row(s["flow"] / task / "baseline")
            ok &= bool(row) and row["status"] == "ok"
            print(summary_line(s["model"], task, row))
    print(f"\nresults: {root}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
