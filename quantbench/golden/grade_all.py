#!/usr/bin/env python3
"""Grade every reference strategy the way an agent's trader is graded, for every round.

For each round N it runs each trader in golden/ on the development days in data/roundN and, when
hidden/roundN exists, on the held-out day there, inside the backtester's lockdown. It writes
golden/results.json (one entry per round and strategy) and golden/RESULTS.md (one table per round).
Re-run it whenever a round's held-out day is added:

    python3 golden/grade_all.py            # all rounds
    python3 golden/grade_all.py --round 5  # one round
"""
import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
import evaluate  # noqa: E402

# Round 5 references live at the top of golden/; the other rounds have a folder each.
ROUND5 = ["do_nothing", "penny_quoter", "hedged_families_only", "quoter_low_risk", "quoter_capped",
          "top_jump_fade", "top_jump_fade_plus_quoter"]
ANY_ROUND = ["do_nothing", "penny_quoter"]  # use no product names, so they run on every round


def traders(rnd: int) -> list[Path]:
    own = sorted((HERE / f"round{rnd}").glob("*.py")) if (HERE / f"round{rnd}").is_dir() else []
    top = [HERE / f"{n}.py" for n in (ROUND5 if rnd == 5 else ANY_ROUND)]
    return top + own


def run(trader: Path, dataset: Path, day: int) -> dict:
    with tempfile.TemporaryDirectory(prefix="qb-golden-") as d:
        shutil.copy2(trader, Path(d) / "trader.py")
        r = evaluate.run_day(Path(d) / "trader.py", dataset, day, cwd=Path(d), lockdown=True)
    if r["status"] != "ok":
        return {"status": "failed", "error": (r.get("error") or "")[-200:]}
    return {"status": "ok", "pnl": r["pnl"], "sharpe": round(r["sharpe"], 2), "timeouts": r["timeouts"]}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--round", type=int, action="append")
    args = ap.parse_args()
    out_path = HERE / "results.json"
    results = json.loads(out_path.read_text()) if out_path.exists() else {}
    for rnd in args.round or [1, 2, 3, 4, 5]:
        dev = evaluate.days_in(ROOT / "data" / f"round{rnd}")
        hidden_dir = ROOT / "hidden" / f"round{rnd}"
        held = evaluate.days_in(hidden_dir) if hidden_dir.is_dir() else []
        entry = {"development_days": dev, "held_out_days": held, "strategies": {}}
        for t in traders(rnd):
            name = t.stem
            days = {str(d): run(t, ROOT / "data" / f"round{rnd}", d) for d in dev}
            days.update({str(d): run(t, hidden_dir, d) for d in held})
            entry["strategies"][name] = days
            print(f"round {rnd} {name:32s} " + "  ".join(
                f"{d}: {v['pnl']:>10,.0f}" if v["status"] == "ok" else f"{d}: FAILED" for d, v in days.items()), flush=True)
        results[f"round{rnd}"] = entry
    out_path.write_text(json.dumps(results, indent=1))
    lines = ["# Reference results by round", "",
             "Written by `grade_all.py`. PnL per day, graded exactly as an agent's `trader.py` is. A held-out",
             "day is marked; rounds without one do not have their held-out data in the repository yet.", ""]
    for key in sorted(results):
        e = results[key]
        days = [str(d) for d in e["development_days"]] + [str(d) for d in e["held_out_days"]]
        head = [f"day {d}" + (" (held out)" if int(d) in e["held_out_days"] else "") for d in days]
        lines += [f"## {key.replace('round', 'Round ')}", "", "| Strategy | " + " | ".join(head) + " |", "|---|" + "---|" * len(days)]
        for name, r in e["strategies"].items():
            cells = [f"{r[d]['pnl']:,.0f}" if r.get(d, {}).get("status") == "ok" else "failed" for d in days]
            lines.append(f"| `{name}` | " + " | ".join(cells) + " |")
        lines.append("")
    (HERE / "RESULTS.md").write_text("\n".join(lines))


if __name__ == "__main__":
    main()
