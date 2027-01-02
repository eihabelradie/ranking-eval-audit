"""Print six aggregate values from the bundled graded comparison."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from ranking_eval_audit import audit_graded


def summarize(report):
    """Select individual numbers, never entire sections of the audit."""
    baseline = report["baseline"]
    challenger = report["challenger"]
    paired = report["paired_challenger_minus_baseline"]["2"]
    fields = {
        "metric_queries": report["cohort"]["metric_queries"],
        "baseline_mean_candidate_recall": baseline["mean_candidate_recall"],
        "challenger_mean_candidate_recall": challenger["mean_candidate_recall"],
        "baseline_judged_fraction_at_2": baseline["metrics"]["2"]["judged_fraction"],
        "challenger_judged_fraction_at_2": challenger["metrics"]["2"]["judged_fraction"],
        "mean_paired_ndcg_delta_at_2": paired["ndcg"]["mean_delta"],
    }
    if not all(type(value) in (int, float) for value in fields.values()):
        raise ValueError("The pilot summary requires six numeric values")
    return {key: round(value, 6) for key, value in fields.items()}


if __name__ == "__main__":
    data = ROOT / "examples" / "graded"
    report = audit_graded(
        data / "queries.csv",
        data / "challenger.csv",
        data / "judgments.csv",
        [2],
        baseline_path=data / "baseline.csv",
    )
    print(json.dumps(summarize(report), indent=2, allow_nan=False))
