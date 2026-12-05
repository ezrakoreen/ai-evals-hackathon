#!/usr/bin/env python3
"""Backtest a trader one day at a time and report PnL and Sharpe for each day.

Each day is a separate run that starts with no positions and empty traderData.

  PnL     cash from all trades plus open positions valued at the final mid price.
  Sharpe  the day is split into 100 consecutive intervals of 100 ticks. With d the change in
          total mark-to-market PnL over each interval, Sharpe = mean(d) / stdev(d) * sqrt(100),
          using the sample standard deviation (0 if the PnL never moves).

Usage:
  evaluate [trader.py] [--day N ...] [--dataset DIR] [--products] [--json]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

RUNTIME = Path(os.environ.get("QUANTBENCH_RUNTIME", "/Users/Shared/quantbench-runtime"))
SHARPE_INTERVALS = 100


def backtester_env(lockdown: bool = False) -> dict:
    """The trader runs with Python 3.12 and only numpy, pandas and jsonpickle installed.

    The environment is built from scratch: nothing from the caller's environment (tokens, paths,
    a time-limit override) reaches the trader. With lockdown, the backtester also sandboxes
    itself before it imports the trader: no network, no subprocesses, no file access outside
    the Python runtime, the trader's folder and the output folder. Grading always uses it."""
    env = {
        "PATH": "/usr/bin:/bin",
        "PYTHONHOME": str(sorted((RUNTIME / "python").glob("cpython-3.12*"))[0]),
        "PYTHONPATH": str(RUNTIME / "venv/lib/python3.12/site-packages"),
        "PYTHONDONTWRITEBYTECODE": "1",
        "LANG": "en_US.UTF-8",
    }
    if lockdown:
        env["QUANTBENCH_LOCKDOWN"] = "1"
    return env


def intraday_sharpe(totals: list[float], intervals: int = SHARPE_INTERVALS) -> float:
    n = len(totals)
    if n < intervals:
        return 0.0
    marks = [0.0] + [totals[round((i + 1) * n / intervals) - 1] for i in range(intervals)]
    d = [b - a for a, b in zip(marks, marks[1:])]
    mean = sum(d) / len(d)
    var = sum((x - mean) ** 2 for x in d) / (len(d) - 1)
    return 0.0 if var <= 0 else mean / math.sqrt(var) * math.sqrt(len(d))


def max_drawdown(totals: list[float]) -> float:
    peak, worst = 0.0, 0.0
    for v in totals:
        peak = max(peak, v)
        worst = max(worst, peak - v)
    return worst


def days_in(dataset: Path) -> list[int]:
    days = []
    for p in dataset.glob("prices_round_*_day_*.csv"):
        m = re.search(r"_day_(-?\d+)\.csv$", p.name)
        if m:
            days.append(int(m.group(1)))
    return sorted(days)


def run_day(trader: Path, dataset: Path, day: int, timeout: int = 1800, cwd: Path | None = None,
            lockdown: bool = False) -> dict:
    """Run one day. Returns a dict with status 'ok' or 'failed'."""
    out_root = Path(tempfile.mkdtemp(prefix="qb-eval-"))
    try:
        cmd = [str(RUNTIME / "bin/rust_backtester"), "--trader", str(trader), "--dataset", str(dataset),
               f"--day={day}", "--artifact-mode", "diagnostic", "--products", "off",
               "--output-root", str(out_root)]
        try:
            p = subprocess.run(cmd, cwd=cwd, env=backtester_env(lockdown), capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return {"day": day, "status": "failed", "error": f"backtest exceeded {timeout} s"}
        metrics_files = list(out_root.glob("**/metrics.json"))
        if p.returncode != 0 or not metrics_files:
            tail = (p.stderr or p.stdout or "").strip().splitlines()[-12:]
            return {"day": day, "status": "failed", "error": "\n".join(tail)[:3000]}
        metrics = json.loads(metrics_files[0].read_text())
        bundle = json.loads(metrics_files[0].with_name("bundle.json").read_text())
        totals = [row["total"] for row in bundle["pnl_series"]]
        return {
            "day": day, "status": "ok",
            "pnl": metrics["final_pnl_total"],
            "sharpe": intraday_sharpe(totals),
            "max_drawdown": max_drawdown(totals),
            "own_trades": metrics["own_trade_count"],
            "ticks": metrics["tick_count"],
            "timeouts": metrics.get("tick_timeout_count", 0),
            "max_tick_ms": metrics.get("max_tick_ms", 0.0),
            "trader_data_truncated": metrics.get("trader_data_truncated_count", 0),
            "pnl_by_product": metrics["final_pnl_by_product"],
        }
    finally:
        shutil.rmtree(out_root, ignore_errors=True)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("trader", nargs="?", default="trader.py")
    ap.add_argument("--day", type=int, action="append", help="day to run; repeatable (default: every day in the dataset)")
    ap.add_argument("--dataset", default="datasets/round5")
    ap.add_argument("--products", action="store_true", help="also print PnL per product")
    ap.add_argument("--json", action="store_true", help="print the results as JSON instead of a table")
    args = ap.parse_args()

    trader, dataset = Path(args.trader).resolve(), Path(args.dataset).resolve()
    if not trader.is_file():
        print(f"no such trader file: {trader}", file=sys.stderr)
        return 2
    days = args.day or days_in(dataset)
    if not days:
        print(f"no prices_round_*_day_*.csv files in {dataset}", file=sys.stderr)
        return 2
    # Workspace runs record their development evaluations for the next round. The
    # host grader calls run_day directly, never this logging path.
    log_path = os.environ.get("QUANTBENCH_EVALUATION_LOG")
    digest = hashlib.sha256(trader.read_bytes()).hexdigest() if log_path else None
    results = [run_day(trader, dataset, d) for d in days]
    if log_path:
        record = {"trader": args.trader, "trader_sha256": digest,
                  "dataset": dataset.name, "days": days, "results": results}
        with Path(log_path).open("a", encoding="utf-8") as log:
            log.write(json.dumps(record) + "\n")
    if args.json:
        print(json.dumps(results, indent=1))
        return 0 if all(r["status"] == "ok" for r in results) else 1

    print(f"{'day':>4} {'pnl':>12} {'sharpe':>8} {'max_drawdown':>13} {'trades':>8} {'timeouts':>9} {'max_tick_ms':>12}")
    for r in results:
        if r["status"] != "ok":
            print(f"{r['day']:>4} FAILED\n{r['error']}")
            continue
        print(f"{r['day']:>4} {r['pnl']:>12.1f} {r['sharpe']:>8.2f} {r['max_drawdown']:>13.1f} {r['own_trades']:>8d} "
              f"{r['timeouts']:>9d} {r['max_tick_ms']:>12.1f}")
    ok = [r for r in results if r["status"] == "ok"]
    if len(ok) > 1:
        print(f"{'mean':>4} {sum(r['pnl'] for r in ok) / len(ok):>12.1f} {sum(r['sharpe'] for r in ok) / len(ok):>8.2f}")
    if args.products and ok:
        names = sorted(ok[0]["pnl_by_product"])
        print(f"\n{'product':<30}" + "".join(f"{'day ' + str(r['day']):>12}" for r in ok))
        for name in names:
            print(f"{name:<30}" + "".join(f"{r['pnl_by_product'].get(name, 0.0):>12.1f}" for r in ok))
    return 0 if len(ok) == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
