"""Check the paired-run handoff without using paid models."""
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import evaluate
import run_eval


class ContinuationTest(unittest.TestCase):
    def test_both_pairs_use_exact_predecessor_and_only_public_results(self):
        for pair, (first, second) in run_eval.PAIRS.items():
            with self.subTest(pair=pair), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                seen = []
                source = 'class Trader:\n    def run(self, state):\n        return {}, 0, ""\n'
                history = {"trader": "trader.py", "results": [{"pnl": 123}]}

                def agent(ws, settings, raw, kickoff, model, *args):
                    self.assertEqual(args[-2], 900)
                    self.assertIn("after 15 minutes of wall-clock time", (ws / "TASK.md").read_text())
                    seen.append(ws)
                    if len(seen) == 1:
                        (ws / "trader.py").write_text(source)
                        (ws / "REPORT.md").write_text("earlier research")
                        (ws / "expected.json").write_text('{"expected_pnl": 25, "expected_sharpe": 1}')
                        (ws / "development_evaluations.jsonl").write_text(json.dumps(history) + "\n")
                    else:
                        prior = ws / "previous_round"
                        self.assertEqual((ws / "trader.py").read_text(), source)
                        self.assertEqual((prior / "trader.py").read_text(), source)
                        self.assertEqual((prior / "REPORT.md").read_text(), "earlier research")
                        self.assertEqual(json.loads((prior / "development_evaluations.jsonl").read_text()), history)
                        metrics = json.loads((prior / "submitted_strategy_evaluation.json").read_text())
                        self.assertEqual(metrics["development_days"], run_eval.TASKS[first]["public_days"])
                        self.assertEqual([x["pnl"] for x in metrics["results"]], [123] * 3)
                        self.assertNotIn("DO_NOT_SHARE", "\n".join(p.read_text() for p in prior.iterdir()))
                        self.assertFalse((ws / "REPORT.md").exists())
                        self.assertFalse((ws / "expected.json").exists())
                        (ws / "trader.py").write_text(source + "# refined\n")
                        (ws / "REPORT.md").write_text("new research")
                    events = [
                        {"type": "assistant", "message": {"model": model, "content": [{"type": "text", "text": "done"}]}},
                        {"type": "result", "subtype": "success", "result": "done"},
                    ]
                    raw.write_text("\n".join(map(json.dumps, events)))
                    return 0, "", False, 1

                def grade(task, trader):
                    return {"hidden": {"day": task["hidden_day"], "pnl": "DO_NOT_SHARE"},
                            "reference_score": "DO_NOT_SHARE",
                            "public": [{"day": day, "status": "ok", "pnl": 123,
                                        "pnl_by_product": {"test": 123}}
                                       for day in task["public_days"]]}

                with patch.object(run_eval, "WS_ROOT", root / "workspaces"), \
                     patch.object(run_eval, "check_runtime", return_value="test"), \
                     patch.object(run_eval, "run_agent", side_effect=agent), \
                     patch.object(run_eval, "grade_trader", side_effect=grade), \
                     patch.object(run_eval, "concept_score", return_value={"status": "ok", "reason": "DO_NOT_SHARE"}), \
                     patch.object(run_eval, "describe", return_value="test"), \
                     patch.object(sys, "argv", ["run_eval.py", "--pair", pair, "--out", str(root / "out")]):
                    self.assertEqual(run_eval.main(), 0)

                self.assertEqual(len(seen), 2)
                first_dir = root / "out" / first / "baseline"
                first_row = json.loads((first_dir / "results.jsonl").read_text())
                second_row = json.loads((root / "out" / second / "baseline/results.jsonl").read_text())
                self.assertEqual(first_row["meta"]["timeout_s"], 900)
                self.assertEqual(second_row["meta"]["timeout_s"], 900)
                self.assertEqual(second_row["meta"]["previous_run_key"], first_row["run_key"])
                artifacts = first_dir / "artifacts" / first_row["run_key"]
                self.assertEqual((artifacts / "trader.py").read_text(), source)
                with self.assertRaises(ValueError):
                    run_eval.load_previous_run(artifacts, second, "different-model", "medium", 0)
                with self.assertRaises(ValueError):
                    run_eval.load_previous_run(artifacts, second, first_row["model"], "medium", 1)

    def test_evaluate_records_daily_metrics_even_with_json_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            trader = root / "trader.py"
            trader.write_text("# test\n")
            log = root / "evaluations.jsonl"
            args = ["evaluate", str(trader), "--dataset", str(root), "--day=-1", "--json"]
            result = {"day": -1, "status": "ok", "pnl": 123, "pnl_by_product": {"a": 123}}
            with patch.object(sys, "argv", args), \
                 patch.dict(os.environ, {"QUANTBENCH_EVALUATION_LOG": str(log)}), \
                 patch.object(evaluate, "run_day", return_value=result):
                self.assertEqual(evaluate.main(), 0)
            entry = json.loads(log.read_text())
            self.assertEqual(entry["results"], [result])
            self.assertEqual(entry["trader_sha256"], hashlib.sha256(trader.read_bytes()).hexdigest())


if __name__ == "__main__":
    unittest.main()
