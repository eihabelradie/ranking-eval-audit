import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from ranking_eval_audit import audit


class FeatureOffsetTests(unittest.TestCase):
    def test_availability_across_midnight_is_checked_by_instant(self):
        with TemporaryDirectory() as folder:
            queries, candidates, features = (
                Path(folder) / name for name in ("queries.csv", "candidates.csv", "features.csv")
            )
            queries.write_text("query_id,decision_at,relevant_item_id\n"
                               "q,2025-01-02T00:30:00+02:00,x\n", encoding="utf-8")
            candidates.write_text("query_id,item_id,score\nq,x,1\n", encoding="utf-8")
            features.write_text(
                "query_id,feature,event_at,available_at\n"
                "q,on_time,2025-01-01T22:30:00Z,2025-01-01T17:30:00-05:00\n"
                "q,late,2025-01-01T22:30:00Z,2025-01-01T17:30:01-05:00\n",
                encoding="utf-8",
            )
            timing = audit(queries, candidates, [1], features)["feature_timing"]
            self.assertEqual(timing["rows_checked"], 2)
            self.assertEqual(timing["findings"], [
                {"query_id": "q", "feature": "late", "violations": ["available_after_decision"]}
            ])
