# When Recall@1 stays flat but the winners change

Treat these two synthetic queries as independent draws. Both runs use the
same judgments. Only the order of the two candidates changes for each query.

| Query | Relevant item | Baseline top item | Challenger top item | Recall@1 change |
| --- | --- | --- | --- | --- |
| q1 | a | b | a | +1 |
| q2 | c | c | d | −1 |

From the repository root, run the following in a POSIX shell. The temporary
directory keeps the one-query subset separate from the original files.

```sh
example=examples/paired-offsets
python3 ranking_eval_audit.py "$example/queries.csv" "$example/challenger.csv" \
  --judgments "$example/judgments.csv" --baseline "$example/baseline.csv" --k 1

subset=$(mktemp -d)
for name in queries challenger judgments baseline; do
  awk -F, 'NR == 1 || $1 == "q1"' "$example/$name.csv" > "$subset/$name.csv"
done
python3 ranking_eval_audit.py "$subset/queries.csv" "$subset/challenger.csv" \
  --judgments "$subset/judgments.csv" --baseline "$subset/baseline.csv" --k 1
```

Read `paired_challenger_minus_baseline` → `"1"` → `recall` in each report.

| Queries | mean_delta | improved_queries | regressed_queries | ci95_normal (rounded) |
| --- | ---: | ---: | ---: | --- |
| q1 and q2 | 0 | 1 | 1 | [−1.96, 1.96] |
| q1 only | 1 | 1 | 0 | null |

Both runs have Recall@1 of 0.5 on the full cohort. The gain and loss cancel
in the mean, but their sample standard deviation is √2. Dividing by √2 for
two queries gives a standard error of 1. The approximate normal interval
therefore extends beyond the possible range of a recall difference (−1 to 1).
Two queries are too few to draw a conclusion about which model is better.

With only q1, the CLI can still compute the gain. A single difference cannot
estimate sample variance, so `null` means the interval is unavailable.
