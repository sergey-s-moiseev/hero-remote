import json
import os
import subprocess
import sys
import unittest
from pathlib import Path


class CommandLineTest(unittest.TestCase):
    def test_scenario_report_replays_across_processes(self):
        reports = []
        for hash_seed in ("17", "23"):
            run = subprocess.run(
                [sys.executable, "-m", "hero_remote", "--seed", "42", "--json"],
                cwd=Path(__file__).resolve().parents[1],
                env={**os.environ, "PYTHONHASHSEED": hash_seed},
                capture_output=True,
                text=True,
                check=True,
            )
            reports.append(json.loads(run.stdout))
        self.assertEqual(reports[0], reports[1])
        self.assertEqual(reports[0]["seed"], 42)
        results = reports[0]["results"]
        self.assertEqual(len(results), 12)
        self.assertEqual(len({row["id"] for row in results}), 12)
        self.assertTrue(all(row["passed"] is True for row in results))
