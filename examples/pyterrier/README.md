# Compare two saved PyTerrier rankings

Query `007` returns the same two documents in both runs. They tie at
`4.50`. Only `doc-z` is relevant. What happens when it wins the tie?

| Document | Relevance | Baseline rank | Challenger rank |
| --- | ---: | ---: | ---: |
| doc-a | 0 | 0 | 1 |
| doc-z | 1 | 1 | 0 |

[PyTerrier ranks](https://pyterrier.readthedocs.io/en/latest/datamodel.html)
start at zero for each query. The converter copies `qid` to `query_id`,
`docno` to `item_id` and `score` unchanged. It adds one to `rank` to get
`serving_rank`. Both CSVs deliberately list `doc-a` first.

The two synthetic exports share a fixed cohort in `queries.csv` and
judgments in `judgments.csv`. Run the example from the repository root.
It uses only the Python standard library.

```sh
example=examples/pyterrier
work=$(mktemp -d "${TMPDIR:-.}/pyterrier.XXXXXXXX") || exit 1
python3 "$example/convert.py" < "$example/baseline.csv" > "$work/baseline.csv"
python3 "$example/convert.py" < "$example/challenger.csv" > "$work/challenger.csv"
python3 ranking_eval_audit.py "$example/queries.csv" "$work/challenger.csv" \
  --baseline "$work/baseline.csv" --judgments "$example/judgments.csv" \
  --k 1 --per-query-csv "$work/paired.csv" > "$work/report.json"
cat "$work/paired.csv"
```

The last command prints the single comparison row for `007` in `paired.csv`.

```csv
query_id,k,challenger_recall,challenger_mrr,challenger_ndcg,baseline_recall,baseline_mrr,baseline_ndcg,delta_recall,delta_mrr,delta_ndcg
007,1,1.0,1.0,1.0,0.0,0.0,0.0,1.0,1.0,1.0
```

In `report.json`, both runs have `mean_candidate_recall` of `1.0` because
both retrieved `doc-z`. Moving it from second to first raises Recall@1
from `0.0` to `1.0`. Without `serving_rank`, the audit would break both
ties by item ID and put `doc-a` first, hiding the change.

Use runs ranked by descending score. Each `docno` must identify the same
document in both runs and the judgments. The audit uses serving rank only
to break score ties.
