#!/usr/bin/env python3
"""Check the rebuilt hidden days: replay each downloaded team's final submission on its round's
hidden day and compare the result with the profit the team really made (from its final-run log).

Round 2 strategies are replayed on their own team's day (hidden/round2_views/<team>), because in
round 2 every team had its own book and its own timing of bot orders. A team that saw the full
round 2 book (build_hidden_days.ROUND2_FULL_ACCESS) has no such day and is skipped.

The hidden days use the neutral names of the distributed data, and the strategies were written
for the original ones, so each strategy is wrapped: the wrapper renames products and traders in
the state it is handed and renames the products in its orders back (SHIM below).

Fills on a side the bots left empty come from the backtester's own model of those arrivals, not
from the tape, so for a team that quoted empty sides (rounds 1 and 2) the replay matches the real
day in how often and how far it is filled, not fill for fill.

The strategies are other people's code. They are copied to a temporary folder and run under
sandbox-exec with no network, no access to the home folder and no writes outside that folder.

Usage: replay_final_submissions.py [--own-r5 DIR] [--runtime DIR]
  --own-r5 DIR    DIR holds <id>.py and <id>.log of an extra round 5 run
  --runtime DIR   the runtime whose bin/rust_backtester is used (default: evaluate.py's)
Writes hidden/REPLAY_CHECK.json.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

QB = Path(__file__).resolve().parent.parent
HIDDEN, RAW = QB / "hidden", QB / "hidden" / "raw"
sys.path.insert(0, str(QB / "scripts"))
import build_hidden_days as B  # noqa: E402

PROFILE = """(version 1)
(allow default)
(deny network*)
(deny file-write* (subpath "/Users") (subpath "/Volumes"))
(deny file-read* (subpath "{home}") (subpath "/Volumes"))
"""

WORKER = '''
import json, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import evaluate
jobs = json.loads((HERE / "jobs.json").read_text())
def run(job):
    r = evaluate.run_day(HERE / job["trader"], HERE / job["data"], job["round"], cwd=HERE / "cwd")
    r.update(round=job["round"], team=job["team"])
    return r
with ThreadPoolExecutor(5) as ex:
    out = list(ex.map(run, jobs))
(HERE / "results.json").write_text(json.dumps(out))
'''


SHIM = '''

# ---- added by replay_final_submissions.py: the data uses neutral names, this strategy the original ones
_OriginalTrader = Trader
_TO_ORIGINAL = __PRODUCTS__
_TO_NEUTRAL = {name: neutral for neutral, name in _TO_ORIGINAL.items()}
_BOT_ORIGINAL = __BOTS__


def _original(symbol):
    return _TO_ORIGINAL.get(symbol, symbol)


def _rekey(mapping):
    return {_original(key): value for key, value in mapping.items()}


class Trader:
    def __init__(self):
        self._inner = _OriginalTrader()

    def __getattr__(self, name):
        return getattr(self._inner, name)

    def run(self, state):
        for listing in state.listings.values():
            listing.symbol, listing.product = _original(listing.symbol), _original(listing.product)
        for book in (state.own_trades, state.market_trades):
            for trades in book.values():
                for trade in trades:
                    trade.symbol = _original(trade.symbol)
                    trade.buyer = _BOT_ORIGINAL.get(trade.buyer, trade.buyer)
                    trade.seller = _BOT_ORIGINAL.get(trade.seller, trade.seller)
        for field in ("listings", "order_depths", "own_trades", "market_trades", "position"):
            setattr(state, field, _rekey(getattr(state, field)))
        for field in ("plainValueObservations", "conversionObservations"):
            values = getattr(state.observations, field, None)
            if isinstance(values, dict):
                setattr(state.observations, field, _rekey(values))
        result = self._inner.run(state)
        orders = result[0] if isinstance(result, tuple) else result
        renamed = {}
        for symbol, product_orders in (orders or {}).items():
            for order in product_orders:
                order.symbol = _TO_NEUTRAL.get(order.symbol, order.symbol)
            renamed[_TO_NEUTRAL.get(symbol, symbol)] = product_orders
        return (renamed, *result[1:]) if isinstance(result, tuple) else renamed
'''


def wrap_source(source: str, original_products: set[str]) -> str:
    """The strategy's source followed by a Trader that translates between the two sets of names."""
    products = {B.product_id(name): name for name in sorted(original_products)}
    bots = {neutral: name for name, neutral in B.BOT_ID.items()}
    return source + SHIM.replace("__PRODUCTS__", repr(products)).replace("__BOTS__", repr(bots))


def real_result(log: dict) -> tuple[float, int]:
    own = sum(1 for t in log["trades"] if "SUBMISSION" in (t["buyer"], t["seller"]))
    return log["profit"], own


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--own-r5", default=None)
    ap.add_argument("--runtime", default=None)
    args = ap.parse_args()

    work = Path(tempfile.mkdtemp(prefix="qb-replay-", dir="/private/tmp"))
    try:
        entries = [(int(d.parent.name[5:]), d.name, next(d.glob("*.py")), next(d.glob("*.log")))
                   for d in sorted(RAW.glob("round*/*")) if d.is_dir()]
        if args.own_r5:
            d = Path(args.own_r5).expanduser()
            entries.append((5, "own", next(d.glob("*.py")), next(d.glob("*.log"))))
        jobs, real = [], {}
        for rnd, team, trader, log_path in entries:
            if rnd == 2 and team in B.ROUND2_FULL_ACCESS:
                print(f"round 2 {team}: saw the full book, no day to replay it on; skipped")
                continue
            log = B.load_log(log_path)
            dest = work / "traders" / f"round{rnd}" / team
            dest.mkdir(parents=True)
            (dest / "trader.py").write_text(wrap_source(trader.read_text(), {r[2] for r in log["rows"]}))
            jobs.append({"round": rnd, "team": team, "trader": f"traders/round{rnd}/{team}/trader.py",
                         "data": f"data/round2_views/{team}" if rnd == 2 else f"data/round{rnd}"})
            real[(rnd, team)] = real_result(log)
        env = {"PATH": "/usr/bin:/bin", "TMPDIR": str(work / "tmp")}
        if args.runtime:
            env["QUANTBENCH_RUNTIME"] = str(Path(args.runtime).expanduser().resolve())
        for name in ["round1", "round2_views", "round3", "round4", "round5"]:
            shutil.copytree(HIDDEN / name, work / "data" / name)
        shutil.copy(QB / "evaluate.py", work / "evaluate.py")
        (work / "cwd").mkdir()
        (work / "tmp").mkdir()
        (work / "jobs.json").write_text(json.dumps(jobs))
        (work / "worker.py").write_text(WORKER)
        (work / "profile.sb").write_text(PROFILE.format(home=Path.home()))
        p = subprocess.run(["sandbox-exec", "-f", str(work / "profile.sb"), "/usr/bin/python3", "-I", str(work / "worker.py")],
                           cwd=work, env=env, capture_output=True, text=True)
        if p.returncode != 0:
            print(p.stderr[-2000:], file=sys.stderr)
            return 1
        rows = []
        print(f"{'round':>5} {'team':<10} {'real':>10} {'replay':>10} {'diff':>7} {'trades real/replay':>19}")
        for r in json.loads((work / "results.json").read_text()):
            profit, trades = real[(r["round"], r["team"])]
            if r["status"] != "ok":
                print(f"{r['round']:>5} {r['team']:<10} FAILED {r['error'][:200]}")
                rows.append({"round": r["round"], "team": r["team"], "status": "failed", "error": r["error"]})
                continue
            diff = (r["pnl"] - profit) / abs(profit) * 100
            print(f"{r['round']:>5} {r['team']:<10} {profit:>10.0f} {r['pnl']:>10.0f} {diff:>+6.1f}% {trades:>9} / {r['own_trades']:<7}")
            rows.append({"round": r["round"], "team": r["team"], "status": "ok", "real_profit": round(profit, 1),
                         "replay_profit": round(r["pnl"], 1), "diff_pct": round(diff, 2), "real_trades": trades,
                         "replay_trades": r["own_trades"], "replay_sharpe": round(r["sharpe"], 2)})
        (HIDDEN / "REPLAY_CHECK.json").write_text(json.dumps(rows, indent=1) + "\n")
        return 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
