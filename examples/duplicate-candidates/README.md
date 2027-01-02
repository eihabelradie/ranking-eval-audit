# Diagnose duplicate candidates in an export

Concatenating pages or shard output can put the same item in one query twice.
In this synthetic export, the known target for `q1` appears at positions 1
and 3. Run from the repository root:

```sh
python3 ranking_eval_audit.py examples/duplicate-candidates/queries.csv \
  examples/duplicate-candidates/concatenated.csv --k 1 2
```

The audit exits with status **2** and reports the second occurrence on stderr:

```text
error: examples/duplicate-candidates/concatenated.csv:4: duplicate candidate 'target' for query 'q1'
```

The error identifies the duplicate, not which row to keep. If the source rows
do not identify the final served order, regenerate the export from that list
rather than guessing. Here the actual list served `other` first (0.90) and
`target` second (0.80):

```sh
python3 ranking_eval_audit.py examples/duplicate-candidates/queries.csv \
  examples/duplicate-candidates/served.csv --k 1 2
```

This exits with status **0**. In the JSON report, `candidate_coverage` is
**1.0**, but `all_queries["1"]["recall"]` is **0.0** and
`all_queries["2"]["recall"]` is **1.0**. Keeping the highest source score
for `target` (0.95) would incorrectly move it ahead of `other` and turn a
miss at K=1 into a hit. Finding the target in the pool is not the same as
serving it first.
