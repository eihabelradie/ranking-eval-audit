import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "pyterrier"


class PyTerrierExampleTest(unittest.TestCase):
    def test_only_the_tie_order_changes(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            for run, ranks in [("baseline", ["1", "2"]), ("challenger", ["2", "1"])]:
                with (EXAMPLE / f"{run}.csv").open("rb") as source:
                    data = subprocess.check_output(
                        [sys.executable, EXAMPLE / "convert.py"], stdin=source
                    )
                (work / f"{run}.csv").write_bytes(data)
                rows = list(csv.DictReader(data.decode("utf-8").splitlines()))
                self.assertEqual([row["score"] for row in rows], ["4.50", "4.50"])
                self.assertEqual([row["serving_rank"] for row in rows], ranks)

            report = json.loads(subprocess.check_output([
                sys.executable, ROOT / "ranking_eval_audit.py",
                EXAMPLE / "queries.csv", work / "challenger.csv",
                "--baseline", work / "baseline.csv",
                "--judgments", EXAMPLE / "judgments.csv", "--k", "1",
            ]))
            for run, recall in [("baseline", 0.0), ("challenger", 1.0)]:
                self.assertEqual(report[run]["mean_candidate_recall"], 1.0)
                self.assertEqual(report[run]["metrics"]["1"]["recall"], recall)
            delta = report["paired_challenger_minus_baseline"]["1"]["recall"]
            self.assertEqual(delta["mean_delta"], 1.0)
