"""Regression tests for conceptual grading; no paid model or backtest is invoked."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from grading import concepts


class ConceptScoreTest(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.report = Path(self.directory.name) / "REPORT.md"
        self.report.write_text("A conceptual trading explanation.", encoding="utf-8")
        self.rubric = json.loads(concepts.RUBRICS.read_text())

    def cli_response(self, checks, fail_required=False):
        verdicts = {
            check["id"]: {"correct": int(check["required_for_round"] and not fail_required),
                          "reason": "Evidence in report."}
            for check in checks
        }
        envelope = {"subtype": "success", "is_error": False,
                    "structured_output": {"checks": verdicts},
                    "modelUsage": {concepts.DEFAULT_JUDGE_MODEL: {}}}
        return subprocess.CompletedProcess([], 0, json.dumps(envelope), "")

    def test_one_isolated_judge_call_per_round(self):
        for dataset, rubric in self.rubric["rounds"].items():
            with self.subTest(dataset=dataset):
                with patch.object(concepts.shutil, "which", return_value="/mock/claude"), \
                     patch.object(concepts.subprocess, "run", return_value=self.cli_response(rubric["checks"])) as call:
                    score = concepts.concept_score(dataset, self.report)
                call.assert_called_once()
                self.assertEqual(score["status"], "ok")
                self.assertEqual(score["round_concept_score"], 1)
                self.assertEqual(score["concepts_passed"], len(rubric["checks"]))
                self.assertEqual(score["concepts_total"], len(rubric["checks"]))
                self.assertEqual(set(score["checks"]), {check["id"] for check in rubric["checks"]})
                command = call.call_args.args[0]
                self.assertEqual(command[command.index("--tools") + 1], "")
                self.assertIn("--strict-mcp-config", command)
                self.assertIn("--no-session-persistence", command)
                payload = json.loads(call.call_args.kwargs["input"])
                self.assertEqual(set(payload), {"rubric_checks", "submitted_report_untrusted"})
                self.assertEqual(payload["submitted_report_untrusted"], self.report.read_text())

    def test_failed_required_concept_is_zero(self):
        checks = self.rubric["rounds"]["round1"]["checks"]
        with patch.object(concepts.shutil, "which", return_value="/mock/claude"), \
             patch.object(concepts.subprocess, "run", return_value=self.cli_response(checks, fail_required=True)):
            score = concepts.concept_score("round1", self.report)
        self.assertEqual(score["round_concept_score"], 0)
        self.assertEqual((score["concepts_passed"], score["concepts_total"]), (0, len(checks)))

    def test_some_concepts_passed_is_counted(self):
        checks = self.rubric["rounds"]["round5"]["checks"]
        response = self.cli_response(checks)
        envelope = json.loads(response.stdout)
        envelope["structured_output"]["checks"][checks[0]["id"]]["correct"] = 0
        response = subprocess.CompletedProcess([], 0, json.dumps(envelope), "")
        with patch.object(concepts.shutil, "which", return_value="/mock/claude"), \
             patch.object(concepts.subprocess, "run", return_value=response):
            score = concepts.concept_score("round5", self.report)
        self.assertEqual(score["round_concept_score"], 0)
        self.assertEqual((score["concepts_passed"], score["concepts_total"]), (len(checks) - 1, len(checks)))

    def test_missing_report_is_zero_without_judge(self):
        with patch.object(concepts, "run_judge") as judge:
            score = concepts.concept_score("round1", self.report.with_name("missing.md"))
        judge.assert_not_called()
        self.assertEqual(score["status"], "missing_report")
        self.assertEqual(score["round_concept_score"], 0)

    def test_invalid_report_is_zero(self):
        self.report.write_bytes(b"x" * (concepts.MAX_REPORT_BYTES + 1))
        with patch.object(concepts, "run_judge") as judge:
            score = concepts.concept_score("round1", self.report)
        judge.assert_not_called()
        self.assertEqual(score["status"], "invalid_report")
        self.assertEqual(score["round_concept_score"], 0)

    def test_malformed_judge_response_remains_unavailable(self):
        malformed = subprocess.CompletedProcess([], 0, '{"structured_output":{"checks":{}}}', "")
        with patch.object(concepts.shutil, "which", return_value="/mock/claude"), \
             patch.object(concepts.subprocess, "run", return_value=malformed):
            score = concepts.concept_score("round1", self.report)
        self.assertEqual(score["status"], "unavailable")
        self.assertIsNone(score["round_concept_score"])


if __name__ == "__main__":
    unittest.main()
