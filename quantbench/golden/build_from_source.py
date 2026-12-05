#!/usr/bin/env python3
"""Turn a trader written for the original competition into one that runs on the anonymised data,
without changing a character of it, and grade it.

The original source is kept verbatim. A small adapter is appended that translates the anonymised
product ids (and, in round 4, counterparty ids) to the original names before each call, and
translates the returned orders back. So strategy code and every parameter are exactly the authors'.

  python3 golden/build_from_source.py --map NAME_MAP.json               # fetch the pinned public sources
  python3 golden/build_from_source.py --map NAME_MAP.json --local LABEL=PATH:ROUND [...]

NAME_MAP.json is {"<round>": {original name: anonymised id}, "4_cp": {original counterparty: id}}.
It is not kept in this repository. Fetching needs the `gh` CLI. Every trader is graded inside the
backtester's lockdown (no network, no files, no subprocesses).
"""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import evaluate  # noqa: E402
import run_eval  # noqa: E402

# (label, round, repo, commit, path, licence). Only MIT-licensed sources, pinned to a commit.
SOURCES = [
    ("dtu_quant_lab", 1, "DataAthleteChamp/dtu-quant-lab-imc-prosperity-4", "b9649b8ae6a052cfe1ec523aa69f90f5e4c32579", "round_1/algorithmic/trader.py", "MIT"),
    ("dtu_quant_lab", 2, "DataAthleteChamp/dtu-quant-lab-imc-prosperity-4", "b9649b8ae6a052cfe1ec523aa69f90f5e4c32579", "round_2/algorithmic/trader.py", "MIT"),
    ("dtu_quant_lab", 3, "DataAthleteChamp/dtu-quant-lab-imc-prosperity-4", "b9649b8ae6a052cfe1ec523aa69f90f5e4c32579", "round_3/algorithmic/trader.py", "MIT"),
    ("dtu_quant_lab", 4, "DataAthleteChamp/dtu-quant-lab-imc-prosperity-4", "b9649b8ae6a052cfe1ec523aa69f90f5e4c32579", "round_4/algorithmic/trader.py", "MIT"),
    ("dtu_quant_lab", 5, "DataAthleteChamp/dtu-quant-lab-imc-prosperity-4", "b9649b8ae6a052cfe1ec523aa69f90f5e4c32579", "round_5/algorithmic/trader.py", "MIT"),
    ("rat_hunters", 4, "rmtf1111/imc-prosperity-4", "132f617e534e96042d7e18d70eb3c6d1b91befc5", "algo_round4.py", "MIT"),
    ("rat_hunters", 5, "rmtf1111/imc-prosperity-4", "132f617e534e96042d7e18d70eb3c6d1b91befc5", "algo_round5.py", "MIT"),
]
# Days per round: the brief's two development days, its held-out day, and any extra day we hold.
DAYS = {1: [(-2, "data"), (-1, "data"), (0, "data")], 2: [(-1, "data"), (0, "data"), (1, "data")],
        3: [(0, "data"), (1, "data"), (2, "data")], 4: [(1, "data"), (2, "data"), (3, "data")],
        5: [(2, "data"), (3, "data"), (4, "data"), (5, "hidden")]}
REFUSE = {"subprocess", "socket", "urllib", "http", "requests", "ctypes", "multiprocessing"}

PRELUDE = '''# QuantBench: the anonymised datamodel renamed one class the original code imports; restore the name.
import json as _qb_json
import datamodel as _qb_datamodel
if not hasattr(_qb_datamodel, "ProsperityEncoder"):
    class _QBEncoder(_qb_json.JSONEncoder):
        def default(self, o):
            return o.__dict__
    _qb_datamodel.ProsperityEncoder = getattr(_qb_datamodel, "TradingEncoder", _QBEncoder)
# ---- original source starts below, unmodified -------------------------------------------------
'''

ADAPTER = '''

# ---------------------------------------------------------------------------------------------
# QuantBench adapter. Everything above this line is the original source, unmodified.
# The market data now uses anonymised ids; this translates them to the names the code above
# expects before each call, and translates its orders back.
_QB_TO_ANON = %(names)r
_QB_CP_TO_ANON = %(cps)r
_QB_TO_ORIG = {v: k for k, v in _QB_TO_ANON.items()}
_QB_CP_TO_ORIG = {v: k for k, v in _QB_CP_TO_ANON.items()}
_QBOriginalTrader = Trader


class Trader:
    def __init__(self):
        self._inner = _QBOriginalTrader()

    def run(self, state):
        for field in ("order_depths", "own_trades", "market_trades", "position", "listings"):
            d = getattr(state, field, None)
            if isinstance(d, dict):
                setattr(state, field, {_QB_TO_ORIG.get(k, k): v for k, v in d.items()})
        for field in ("own_trades", "market_trades"):
            for symbol, trades in (getattr(state, field, None) or {}).items():
                for t in trades:
                    t.symbol = symbol
                    t.buyer = _QB_CP_TO_ORIG.get(t.buyer, t.buyer)
                    t.seller = _QB_CP_TO_ORIG.get(t.seller, t.seller)
        for symbol, listing in (getattr(state, "listings", None) or {}).items():
            for attr in ("symbol", "product"):
                if hasattr(listing, attr):
                    setattr(listing, attr, symbol)
            if hasattr(listing, "denomination"):
                listing.denomination = "XIRECS"
        result = self._inner.run(state)
        orders = result[0] if isinstance(result, tuple) else result
        back = {}
        for symbol, order_list in (orders or {}).items():
            anon = _QB_TO_ANON.get(symbol, symbol)
            for o in order_list:
                o.symbol = anon
            back[anon] = order_list
        if isinstance(result, tuple):
            return (back,) + tuple(result[1:])
        return back, 0, ""
'''


def fetch(repo: str, sha: str, path: str) -> str:
    p = subprocess.run(["gh", "api", f"repos/{repo}/contents/{path}?ref={sha}", "-H", "Accept: application/vnd.github.raw"],
                       capture_output=True, text=True)
    if p.returncode != 0:
        sys.exit(f"could not fetch {repo}/{path}: {p.stderr[:300]}")
    return p.stdout


def build(label, rnd, source, header, name_map) -> Path:
    out = HERE / f"round{rnd}" / f"{label}.py"
    out.parent.mkdir(exist_ok=True)
    adapter = ADAPTER % {"names": name_map[str(rnd)], "cps": name_map.get(f"{rnd}_cp", {})}
    lines = source.rstrip("\n").split("\n")
    cut = max([i + 1 for i, line in enumerate(lines) if line.startswith("from __future__")], default=0)
    body = "\n".join(lines[:cut] + [PRELUDE.rstrip("\n")] + lines[cut:])  # the prelude must follow any __future__ import
    out.write_text(header + body + "\n" + adapter)
    return out


def grade(path: Path, rnd: int) -> dict:
    res = {}
    for day, where in DAYS[rnd]:
        with tempfile.TemporaryDirectory(prefix="qb-golden-") as d:
            shutil.copy2(path, Path(d) / "trader.py")
            r = evaluate.run_day(Path(d) / "trader.py", HERE.parent / where / f"round{rnd}", day, cwd=Path(d), lockdown=True)
        res[day] = {"pnl": r.get("pnl"), "sharpe": r.get("sharpe"), "status": r["status"], "timeouts": r.get("timeouts"),
                    "error": (r.get("error") or "")[-300:]}
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--map", required=True)
    ap.add_argument("--local", action="append", default=[], help="LABEL=PATH:ROUND, a trader file already on this machine")
    ap.add_argument("--no-fetch", action="store_true", help="only build the --local traders")
    args = ap.parse_args()
    name_map = json.loads(Path(args.map).read_text())
    jobs = []
    for spec in args.local:
        label, rest = spec.split("=", 1)
        path, rnd = rest.rsplit(":", 1)
        src = Path(path).expanduser().read_text()
        jobs.append((label, int(rnd), src, f'# Source: local file {Path(path).name}, unmodified. Adapter appended at the end.\n'))
    if not args.no_fetch:
        for label, rnd, repo, sha, path, lic in SOURCES:
            src = fetch(repo, sha, path)
            jobs.append((label, rnd, src, f"# Source: https://github.com/{repo}/blob/{sha}/{path}\n# Licence: {lic}, copyright the original "
                                          f"authors (see that repository's LICENSE). Unmodified; adapter appended at the end.\n"))
    results = {}
    for label, rnd, src, header in jobs:
        st = run_eval.static_check(src)
        bad = sorted(REFUSE & {s.replace("import ", "") for s in st.get("suspect", [])})
        print(f"\n== round {rnd} {label}: {st.get('lines')} lines; flagged: {st.get('suspect') or 'none'}; "
              f"non-standard imports: {st.get('disallowed_imports') or 'none'}", flush=True)
        if bad:
            print(f"   NOT built or run: imports {bad}")
            continue
        path = build(label, rnd, src, header, name_map)
        res = grade(path, rnd)
        results[f"round{rnd}/{label}"] = res
        for day, r in res.items():
            print(f"   day {day:>2}: " + (f"PnL {r['pnl']:>12,.0f}  Sharpe {r['sharpe']:>6.2f}  timeouts {r['timeouts']}" if r["status"] == "ok"
                                           else "FAILED " + r["error"].splitlines()[-1][:200]), flush=True)
    (HERE / "from_source_results.json").write_text(json.dumps(results, indent=1))


if __name__ == "__main__":
    main()
