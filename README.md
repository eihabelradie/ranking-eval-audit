# Ranking Evaluation Audit

Measure single-target retrieval and ranking on a fixed evaluation cohort, and flag feature timestamps that come after each prediction. Use the output to see how many relevant items retrieval missed, how the ranker did when it had a chance to surface the target, and where feature timing needs review.

Requires Python 3.9 or later. There are no third-party dependencies.

```sh
python3 ranking_eval_audit.py examples/queries.csv examples/candidates.csv \
  --features examples/features.csv --k 1 2 5
```

Install the CLI from the tagged release in a virtual environment:

```sh
python3 -m pip install 'git+https://github.com/eihabelradie/ranking-eval-audit.git@v0.1.0'
ranking-eval-audit --help
```

The synthetic example has four labeled queries. The target appears among the candidates for two of them, so candidate coverage is 50%. Recall@2 is 50% across the full cohort and 100% among the two queries whose targets were retrieved. One query has a nonempty candidate set without its target. Another has no candidates. The feature report flags a cart snapshot that arrived after the decision and a receipt that was created and arrived after the decision.

## Input files

Use UTF-8 CSV with these headers. Extra named columns are ignored.

| File | Required columns | Meaning |
| --- | --- | --- |
| Queries | `query_id,decision_at,relevant_item_id` | Exactly one known relevant item for each query in the fixed evaluation cohort. |
| Candidates | `query_id,item_id,score` (optional `serving_rank`) | Scored candidates for each query. A query may have no candidates. |
| Features (optional) | `query_id,feature,event_at,available_at` | For each audited feature observation, when the source event occurred and when its data was available to the scoring system. |

Match candidate and label IDs into the same item namespace before running the audit. Use ISO 8601 timestamps with timezone offsets. An event or availability exactly at the decision counts as on time. Rank by descending score, breaking exact ties by ascending `serving_rank` when that column is present (positive integers, unique per query) or by ascending item ID otherwise.

## Reading the report

- **Candidate coverage** is the fraction of labeled queries whose targets were retrieved.
- **All queries** counts missing targets as zero for Recall@K, MRR@K, and nDCG@K.
- **Retrievable queries only** uses the same metrics on the subset whose targets were retrieved. This section is null when that subset is empty. Use it to diagnose ranking separately from retrieval.
- **Feature timing** checks only the feature observations supplied. Coverage of those observations appears alongside the findings.

Labels in this tool have binary relevance and one target per query. A row with an unknown label belongs upstream in the cohort assembly report. A known label absent from its candidates stays in the cohort. Timing checks depend on correct timestamp lineage, and valid timestamps alone cannot detect a feature that contains the target label. The JSON output includes query IDs for investigation, so share it with the same care as the input IDs.

Trying the audit on a ranking system? Share what you found or what was missing in [Discussions](https://github.com/eihabelradie/ranking-eval-audit/discussions). See the [contribution guide](CONTRIBUTING.md) for reporting a reproducible bug or proposing a change.

```sh
python3 -m unittest discover -s tests -v
```

[MIT license](LICENSE)
