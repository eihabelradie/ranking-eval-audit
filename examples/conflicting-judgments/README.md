# Diagnose conflicting relevance judgments

For the same query and item, the graded audit requires exactly one relevance
grade. In this synthetic case, query `q1` asks for a user guide, but two
assessors disagree about whether the pricing page is relevant (grades 0
and 2). Both agree that the user guide is relevant (grade 2).

Run from the repository root:

```sh
output=$(mktemp)
python3 ranking_eval_audit.py examples/conflicting-judgments/queries.csv \
  examples/conflicting-judgments/candidates.csv \
  --judgments examples/conflicting-judgments/judgments-conflicting.csv \
  --k 1 2 > "$output"
status=$?
printf 'exit status: %s\n' "$status"
wc -c < "$output"
rm "$output"
```

The command reports the second judgment on stderr:

```text
error: examples/conflicting-judgments/judgments-conflicting.csv:3: duplicate judgment 'pricing' for query 'q1'
```

The exit status is **2** and stdout contains **0 bytes**: there is no JSON
report to interpret.

## Adjudicate before auditing

For this example, a separate reviewer examines the query intent and both
documents without seeing their scores or served ranks. The pricing page
contains no user-guide content, so the reviewer assigns grade **0**; the
guide retains grade **2**. Keep the conflicting source file for provenance,
and create a separate file with the adjudicated grade for each query/item
pair. In a real audit, record the reviewer, rubric and reason for
adjudication upstream, and use the same resolved judgments for every run.

```sh
python3 ranking_eval_audit.py examples/conflicting-judgments/queries.csv \
  examples/conflicting-judgments/candidates.csv \
  --judgments examples/conflicting-judgments/judgments-adjudicated.csv \
  --k 1 2
```

This exits with status **0**. In the JSON report,
`cohort.metric_queries` is **1**, `challenger.mean_candidate_recall` is
**1.0**, and `challenger.metrics["1"].recall` is **0.0** while
`challenger.metrics["2"].recall` is **1.0**. The relevant guide is in the
pool, but it is not ranked first.

Keeping the maximum grade would incorrectly label the top-ranked pricing
page relevant, raising Recall@1 to 0.5 in this example. Keeping the latest
CSV row would produce the same result here: file order may reflect a
merge, export or processing order, not the quality or authority of a
judgment. Neither rule resolves the underlying disagreement. If it cannot
be resolved, follow a documented, model-independent policy for unsettled
judgments rather than choosing whichever grade improves a run's score.
