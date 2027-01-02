import csv
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "solr-export"


class SolrExampleTest(unittest.TestCase):
    def test_tied_results_and_empty_query(self):
        for arm in ("baseline", "challenger"):
            response = json.loads((EXAMPLE / f"{arm}.json").read_text(encoding="utf-8"))
            docs = response["response"]["docs"]
            with (EXAMPLE / f"{arm}.csv").open(encoding="utf-8", newline="") as source:
                self.assertEqual(list(csv.DictReader(source)), [
                    {"query_id": "q1", "item_id": doc["id"], "score": str(doc["score"]),
                     "serving_rank": str(rank)}
                    for rank, doc in enumerate(docs, start=1)
                ])

        report = json.loads(subprocess.check_output([
            sys.executable, ROOT / "ranking_eval_audit.py", EXAMPLE / "queries.csv",
            EXAMPLE / "challenger.csv", "--judgments", EXAMPLE / "judgments.csv",
            "--baseline", EXAMPLE / "baseline.csv", "--k", "1", "2",
        ]))
        self.assertEqual(report["cohort"]["metric_queries"], 2)
        for arm, recall in (("baseline", 0.0), ("challenger", 0.5)):
            run = report[arm]
            self.assertEqual(run["empty_candidate_query_ids"], ["q2"])
            self.assertEqual(run["mean_candidate_recall"], 0.5)
            self.assertEqual(run["metrics"]["1"]["recall"], recall)
            self.assertEqual(run["metrics"]["2"]["recall"], 0.5)
