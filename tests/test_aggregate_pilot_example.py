import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "aggregate-pilot" / "summary.py"


class AggregatePilotExampleTests(unittest.TestCase):
    def test_output_contains_only_the_six_graded_aggregates(self):
        output = subprocess.check_output([sys.executable, str(EXAMPLE)])
        # Check the whole object so extra fields, including query IDs, fail the test.
        self.assertEqual(json.loads(output), {
            "metric_queries": 3,
            "baseline_mean_candidate_recall": 0.666667,
            "challenger_mean_candidate_recall": 0.666667,
            "baseline_judged_fraction_at_2": 0.666667,
            "challenger_judged_fraction_at_2": 0.5,
            "mean_paired_ndcg_delta_at_2": 0.278213,
        })
