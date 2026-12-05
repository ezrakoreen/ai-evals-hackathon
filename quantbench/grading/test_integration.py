"""Evaluator/workspace contract tests: no model invocation or trading replay."""
import csv
import json
from pathlib import Path
import tempfile
import unittest

import run_eval
from grading.score import TARGETS, reference_score


class GradingIntegrationTest(unittest.TestCase):
    def test_rounds_match_reference_and_workspace_contract(self):
        refs = json.loads(TARGETS.read_text())["rounds"]
        self.assertEqual(set(refs), {task["dataset_name"] for task in run_eval.TASKS.values()})
        with tempfile.TemporaryDirectory() as directory:
            for task in run_eval.TASKS.values():
                name, day = task["dataset_name"], task["hidden_day"]
                with self.subTest(round=name):
                    ref = refs[name]
                    self.assertEqual(task["timeout_s"], 1200 if day == 5 else 600)
                    self.assertEqual(day, ref["evaluation_day"])
                    self.assertEqual(task["public_days"], list(range(day - 3, day)))
                    for kind in ("prices", "trades"):
                        self.assertEqual(len(list(task["hidden"].glob(f"{kind}_*_day_{day}.csv"))), 1)
                    prices = next(task["hidden"].glob(f"prices_*_day_{day}.csv"))
                    with prices.open() as file:
                        products = {row["product"] for row in csv.DictReader(file, delimiter=";")}
                    self.assertEqual(products, set(ref["products"]))

                    workspace = Path(directory) / name
                    run_eval.build_workspace(task, workspace, task["timeout_s"])
                    self.assertIn("after 20 minutes of wall-clock time" if day == 5 else
                                  "after 10 minutes of wall-clock time", (workspace / "TASK.md").read_text())
                    for filename in ("TASK.md", "datamodel.py", "example_trader.py", "bin/evaluate"):
                        self.assertTrue((workspace / filename).is_file(), filename)
                    self.assertFalse((workspace / "backtester_src").exists())
                    self.assertFalse((workspace / "grading").exists())
                    csv_files = {file.name for file in workspace.rglob("*.csv")}
                    self.assertEqual(csv_files, {f"{kind}_round_{day}_day_{d}.csv"
                                                 for d in task["public_days"]
                                                 for kind in ("prices", "trades")})

                    pnl = ref["round_target_pnl"] / 2
                    result = {"status": "ok", "day": day, "pnl": pnl,
                              "pnl_by_product": {product: pnl / len(products) for product in products}}
                    score = reference_score(name, result)
                    self.assertEqual(score["status"], "ok")
                    self.assertEqual(score["round_pnl_percent"], 50)
                    self.assertEqual(set(score["products"]), products)


if __name__ == "__main__":
    unittest.main()
