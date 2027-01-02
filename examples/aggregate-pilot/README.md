# Share a six-number pilot summary

A team wants to discuss two ranking runs without circulating the queries.
Run this standard-library example from the repository root:

```sh
python3 examples/aggregate-pilot/summary.py
```

[`summary.py`](summary.py) reads the bundled [graded example](../graded/) locally.
It builds a new object from six named numeric fields. It does not copy report
sections or write a per-query CSV. Here is the entire output, rounded to six
decimal places:

```json
{
  "metric_queries": 3,
  "baseline_mean_candidate_recall": 0.666667,
  "challenger_mean_candidate_recall": 0.666667,
  "baseline_judged_fraction_at_2": 0.666667,
  "challenger_judged_fraction_at_2": 0.5,
  "mean_paired_ndcg_delta_at_2": 0.278213
}
```

Three queries have at least one positive judgment. Both runs have the same
mean candidate recall across their **entire** candidate pools. At K=2 the
baseline has judgments for 2 of 3 returned positions, the challenger for 2 of 4.
The last value is the mean of the paired nDCG@2 differences (challenger minus
baseline).

There are no input paths, query IDs or per-query records in this output.
Small or sensitive cohorts can still reveal information about individual
queries through aggregate values. Review the cohort and the intended audience
before sharing, and withhold the summary if needed.
