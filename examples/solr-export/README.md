# Compare saved Solr results at a score tie

A search for "camera" returns the same two documents in both runs. Both score
1.5, but the relevant document Z moves from second to first. Did retrieval
improve, or did only the ordering change?

These synthetic responses follow the [Solr Query Screen](https://solr.apache.org/guide/solr/latest/query-guide/query-screen.html).
The example uses the existing audit CLI and needs no Solr server.

## Read the saved page

For q1, compare [baseline.json](baseline.json) and [challenger.json](challenger.json).
Both requests use `start=0`, `rows=2`, `sort=score desc` and `fl=id,score`.
Each document in `response.docs` produces one row in [baseline.csv](baseline.csv)
or [challenger.csv](challenger.csv). Copy `id` to `item_id` and `score` to
`score`. Count positions from 1 in returned order for `serving_rank`.
Without that column the audit breaks ties by item ID, hiding the change.

For q2, both requests at the same depth return this complete empty page:

```json
{
  "responseHeader": {"status": 0},
  "response": {"numFound": 0, "start": 0, "docs": []}
}
```

Keep q2 in [queries.csv](queries.csv) and its known positive Y in
[judgments.csv](judgments.csv), with no candidate rows in either run.
The missing positive counts as a miss.

Check the header **before** treating an empty page as a miss. For example,
a query that exhausts its [timeAllowed](https://solr.apache.org/guide/solr/latest/query-guide/common-query-parameters.html)
can return this response:

```json
{
  "responseHeader": {"status": 0, "partialResults": true},
  "response": {"numFound": 0, "start": 0, "docs": []}
}
```

The count may be incomplete even though the status is zero. Stop and rerun
the query before building the paired CSVs. The audit only sees the CSVs
and cannot check the Solr header for you.

## Run from the repository root

```sh
python3 ranking_eval_audit.py examples/solr-export/queries.csv \
  examples/solr-export/challenger.csv --judgments examples/solr-export/judgments.csv \
  --baseline examples/solr-export/baseline.csv --k 1 2 --per-query-csv solr-pairs.csv
```

| Metric across both queries | Baseline | Challenger |
| --- | ---: | ---: |
| Mean candidate recall | 0.5 | 0.5 |
| Recall@1 | 0.0 | 0.5 |
| Recall@2 | 0.5 | 0.5 |

In `solr-pairs.csv`, q1 gains 1 at K=1 and q2 gains 0. Both runs retrieved
one of the two known positives. The entire gain comes from tie ordering.
Two synthetic queries illustrate the calculation but cannot establish a
general ranking improvement.
