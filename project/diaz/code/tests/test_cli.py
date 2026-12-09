"""Three end-to-end CLI smoke cases with scripted manual input, never a real LLM."""
import csv
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from fixture_adapter import instances, solve

ROOT = Path(__file__).resolve().parents[2]


class Smoke(unittest.TestCase):
    def test_all_methods(self):
        with tempfile.TemporaryDirectory() as tmp:
            for method, transcript in (
                ("llm_direct", '{"status":"SAT","assignment":{"benchmark_a":1,"benchmark_b":2}}'),
                ("hybrid", '{"order":["benchmark_b"]}'), ("ablation", "")
            ):
                with self.subTest(method=method):
                    command = [sys.executable, str(ROOT/"code/bench.py"), "--method", method,
                               "--backend", "manual", "--model", "fixture", "--model-version", "scripted",
                               "--limit", "1", "--seeds", "42", "--cache-dir", tmp+"/cache",
                               "--results", tmp, "--experiment-id", "fixture-smoke"]
                    env = dict(os.environ, CAPSTONE_ADAPTER="fixture_adapter",
                               PYTHONPATH=str(ROOT/"code/tests"))
                    subprocess.run(command, input=transcript+"\n", text=True, env=env,
                                   capture_output=True, check=True, timeout=15)
                    with (Path(tmp)/(method+".csv")).open() as file:
                        row, = csv.DictReader(file)
                    self.assertEqual(row["correct"], "1")
                    if method == "hybrid":
                        self.assertEqual(row["proposals_accepted"], '["benchmark_b"]')
                        self.assertEqual(row["fallback_used"], "0")

    def test_fixture_visits_hint_first(self):
        item, = instances("dev")
        result, _ = solve(item["native"], ("dev_b",), 42, 1)
        self.assertEqual(list(result["assignment"]), ["dev_b", "dev_a"])
