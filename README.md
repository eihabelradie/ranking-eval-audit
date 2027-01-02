# Ranking Evaluation Audit

Audit search and recommendation runs on a fixed, independently labeled cohort. Measure what retrieval missed, how each run ranked what it found, and whether the feature data was available at scoring time. Compare two candidate sets against the same judgments before drawing conclusions from an offline win.

## Try it in under a minute

Run the bundled synthetic audit with Python 3.9 or later. The example needs no packages or credentials.

```sh
git clone --depth 1 --branch v0.4.0 https://github.com/eihabelradie/ranking-eval-audit.git
cd ranking-eval-audit
python3 ranking_eval_audit.py examples/queries.csv examples/candidates.csv \
  --features examples/features.csv --k 1 2 5
```

If you hit a setup problem or try it on a search or recommendation workflow, [share what you found](https://github.com/eihabelradie/ranking-eval-audit/discussions/2).

Install the CLI from the tagged release in a virtual environment:

```sh
python3 -m pip install 'git+https://github.com/eihabelradie/ranking-eval-audit.git@v0.4.0'
ranking-eval-audit --help
```

The synthetic example has four labeled queries. The target appears among the candidates for two of them, so candidate coverage is 50%. Recall@2 is 50% across the full cohort and 100% among the two queries whose targets were retrieved. One query has a nonempty candidate set without its target. Another has no candidates. The feature report flags a cart snapshot that arrived after the decision and a receipt that was created and arrived after the decision.

For more cases, see the [worked examples](#worked-examples). To contribute, browse the [open starter issues](https://github.com/eihabelradie/ranking-eval-audit/issues?q=is%3Aissue%20is%3Aopen%20label%3A%22good%20first%20issue%22).

## Single-target audit

Use UTF-8 CSV with these headers. Extra named columns are ignored.

| File | Required columns | Meaning |
| --- | --- | --- |
| Queries | `query_id,decision_at,relevant_item_id` | Exactly one known relevant item for each query in the fixed evaluation cohort. |
| Candidates | `query_id,item_id,score` | Scored candidates for each query. A query may have no candidates. Optional column `serving_rank`: the positive integer serving position of the item within its query. |
| Features (optional) | `query_id,feature,event_at,available_at` | For each audited feature observation, when the source event occurred and when its data was available to the scoring system. |

Match candidate and label IDs into the same item namespace before running the audit. Use ISO 8601 timestamps with timezone offsets. An event or availability exactly at the decision counts as on time. Rank by descending score. When a candidates file has a `serving_rank` column, exact score ties go to the lower serving rank. Each row needs a positive integer rank that is unique within its query. A missing, invalid, or duplicate rank stops the audit with the row's location. Without the column, exact ties go to the lower item ID.

### Reading the single-target report

- **Candidate coverage** is the fraction of labeled queries whose targets were retrieved.
- **All queries** counts missing targets as zero for Recall@K, MRR@K, and nDCG@K.
- **Retrievable queries only** uses the same metrics on the subset whose targets were retrieved. This section is null when that subset is empty. Use it to diagnose ranking separately from retrieval.
- **Feature timing** checks only the feature observations supplied. Coverage of those observations appears alongside the findings.

Single-target mode uses binary relevance and one target per query. A row with an unknown label belongs upstream in the cohort assembly report. A known label absent from its candidates stays in the cohort. Timing checks depend on correct timestamp lineage, and valid timestamps alone cannot detect a feature that contains the target label. The JSON output includes query IDs for investigation, so share it with the same care as the input IDs.

## Compare two ranked runs with graded judgments

Supply a query cohort, scored candidates for each run, and a separate set of relevance judgments. The cohort file needs `query_id,decision_at`. The judgment file needs `query_id,item_id,relevance`. A relevance of 0 is an explicit negative judgment. Positive grades are ordinal integers up to 30, with larger grades indicating stronger relevance.

```sh
python3 ranking_eval_audit.py examples/graded/queries.csv examples/graded/challenger.csv \
  --judgments examples/graded/judgments.csv --baseline examples/graded/baseline.csv --k 1 2 5
```

| Report field | Interpretation |
| --- | --- |
| Metric queries | The common subset with at least one known positive judgment. Queries with no judgments and queries with only grade-0 judgments are reported separately. |
| Candidate hit rate | Fraction of metric queries with at least one known relevant candidate in the supplied pool. |
| Mean candidate recall | For each metric query, the fraction of its known positives in the entire candidate pool, averaged across queries. |
| Recall@K, MRR@K, nDCG@K | Query-weighted means on the same cohort for both runs. A missing relevant item contributes zero gain. Recall divides by all known positives, MRR uses the first positive, and nDCG uses `(2^relevance - 1) / log2(rank + 1)` normalized against the best ordering of all known positives, including those missing from the candidate pool. |
| Judged fraction@K | Fraction of returned positions with an explicit judgment, pooled over metric queries. Unjudged items contribute zero gain and keep their positions. The count of returned positions may be smaller than K times the query count. |
| Paired change | Mean of challenger-minus-baseline differences for each metric. Approximate 95% intervals use `mean ± 1.96 × sample_sd / sqrt(n)` on query-level differences and are unavailable with fewer than two metric queries. |

In the example, each model finds at least one relevant candidate on two of three scored queries, but they miss **different** queries. Recall@1 rises from 0.333 to 0.500. The interval for this change crosses zero, and the data is too small for an inference about model quality.

To find the queries behind a change, add `--per-query-csv per-query.csv`. The JSON report stays the same, and the CSV gets one row per metric query and cutoff, in cohort order and then ascending K:

| Columns | Written |
| --- | --- |
| `query_id`, `k`, `challenger_recall`, `challenger_mrr`, `challenger_ndcg` | Always |
| `baseline_recall`, `baseline_mrr`, `baseline_ndcg`, `delta_recall`, `delta_mrr`, `delta_ndcg` | With `--baseline`. Deltas are challenger minus baseline. |

A metric query with no relevant candidate keeps its rows with zero scores. Queries without a positive judgment are left out, as they are from the means. Choose a new output path for each export to protect input files and previous results.

For a synthetic qrels/scored-run conversion and hand-calculated metrics, see the [TREC-style example](examples/trec/README.md).

### Keep CI retries in separate output directories

The audit exits with status 2 if the per-query CSV already exists. It leaves that file intact and writes no JSON to stdout. The example below demonstrates the refusal and retries successfully with a fresh output directory. Run it from the repository root.

```sh
(
  set -eu
  audit() {
    "${PYTHON:-python3}" ranking_eval_audit.py \
      examples/graded/queries.csv examples/graded/challenger.csv \
      --judgments examples/graded/judgments.csv --baseline examples/graded/baseline.csv \
      --k 1 2 5 --per-query-csv "$1"
  }

  mkdir -p artifacts
  first=$(mktemp -d artifacts/graded.XXXXXX)
  audit "$first/per-query.csv" > "$first/report.json"
  cp "$first/per-query.csv" "$first/per-query.before.csv"

  if audit "$first/per-query.csv" > "$first/retry.stdout"; then
    echo "Expected the existing CSV to be refused" >&2
    exit 1
  else
    test "$?" -eq 2
  fi
  test ! -s "$first/retry.stdout"
  cmp "$first/per-query.before.csv" "$first/per-query.csv"

  retry=$(mktemp -d artifacts/graded.XXXXXX)
  audit "$retry/per-query.csv" > "$retry/report.json"
  printf 'First result: %s\nRetry result: %s\n' "$first" "$retry"
)
```

Keep `report.json` and `per-query.csv` together when collecting CI artifacts. Include a run or attempt identifier and a configuration name in the directory or artifact name so results for different comparisons stay distinct.

### Assumptions and interpretation

- Use a held-out cohort and judgments collected independently of the system being scored. Include labeled queries with no exported candidates. Check that candidate exports have comparable depth and use the same item-ID namespace.
- Sparse or exposure-biased judgments can make a novel system look worse because a new result can be relevant yet unjudged. Inspect judged fraction for both runs before making a decision. The scores describe the supplied judgments. See the [worked sparse-judgment example](examples/sparse-judgments/README.md).
- Paired intervals assume independent queries and work best with a reasonably large cohort. Repeated users or clustered traffic require uncertainty estimates at the assignment or sampling unit. The tool does not correct for multiple comparisons or estimate online effects.
- The same tie rule applies to single-target, graded, and baseline results. Each candidates file can supply its own `serving_rank` column. Feature timing covers only the supplied observations.

## Worked examples

The release checkout includes these examples, with commands to reproduce the results.

- [Run a live OpenSearch benchmark](examples/opensearch-benchmark/README.md) on 300 judged SciFact queries and inspect the per-query CSV.
- [Find a query-slice regression](examples/slice-regression/README.md) that an aggregate win hides.
- [Share a six-number pilot summary](examples/aggregate-pilot/README.md) without including query IDs, input paths or per-query records.

- [Resample sessions when several queries share one](examples/session-paired-evaluation/README.md) and compare per-query with per-session change.
- [Separate retrieval gains from reranking gains](examples/retrieval-vs-rerank/README.md) with three runs on one judged cohort.
- [Diagnose an item-ID namespace mismatch](examples/id-namespace/README.md) without changing scores or ranks.
- [Diagnose a duplicate candidate](examples/duplicate-candidates/README.md) and recover the ranking from the list actually served.
- [See how mismatched export depth inflates candidate recall](examples/mismatched-export-depth/README.md) without changing the top-ranked hits.
- [See how sparse judgments reverse a ranking comparison](examples/sparse-judgments/README.md) while both rankings stay fixed.
- [See how the preferred ranking changes with the cutoff](examples/cutoff/README.md) when two surfaces show different numbers of results.
- [Explain which queries enter graded ranking metrics](examples/graded-cohort/README.md), separating retrieval misses from queries without positive judgments.
- [Break down judged coverage by provider group](examples/provider-group-coverage/README.md) when pooled coverage hides group-level shifts.
- [Compare judged coverage denominators](examples/unequal-judged-coverage/README.md) when the same cutoff yields unequal numbers of hits.
- [Convert TREC-style judgments and runs](examples/trec/README.md) and check Recall@K and nDCG by hand.
- [Compare two saved PyTerrier rankings](examples/pyterrier/README.md) where only the order of tied documents changes.
- [Audit saved Vespa results](examples/vespa-export/README.md), preserving score-tie serving order and refusing incomplete responses.
- [Audit late features and missing observations](examples/point-in-time/README.md) with a feature manifest.
- [Test retrieval and ranking thresholds in CI](examples/ci-gate/README.md) with passing and failing examples.

Share what you found or what was missing in [Discussions](https://github.com/eihabelradie/ranking-eval-audit/discussions). See the [contribution guide](CONTRIBUTING.md) for reporting a reproducible bug or proposing a change.

```sh
python3 -m unittest discover -s tests -v
```

[MIT license](LICENSE)
