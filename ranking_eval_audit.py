"""Audit single-target ranking evaluations against a fixed cohort."""

import argparse
import csv
import json
import math
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from statistics import mean


def rows(path, required, optional=()):
    """Read named CSV columns, with the input location attached to errors."""
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames is None or not set(required).issubset(reader.fieldnames):
            raise ValueError(f"{path}: expected columns {', '.join(required)}")
        if len(set(reader.fieldnames)) != len(reader.fieldnames):
            raise ValueError(f"{path}: duplicate column names")
        present_optional = tuple(name for name in optional if name in reader.fieldnames)
        for row in reader:
            location = f"{path}:{reader.line_num}"
            if not all(row.get(name) and row[name].strip() for name in required):
                raise ValueError(f"{location}: required fields must be populated")
            parsed = {name: row[name].strip() for name in required}
            for name in present_optional:
                raw = row.get(name)
                parsed[name] = raw.strip() if raw is not None else ""
            yield location, parsed


def timestamp(value, location):
    if value.endswith("Z"):
        value = value[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError as error:
        raise ValueError(f"{location}: invalid ISO 8601 timestamp {value!r}") from error
    if parsed.utcoffset() is None:
        raise ValueError(f"{location}: timestamps must include a UTC offset")
    return parsed


def metrics(ranks, cutoffs):
    if not ranks:
        return None
    report = {}
    for cutoff in cutoffs:
        hits = [rank for rank in ranks if rank is not None and rank <= cutoff]
        recall = len(hits) / len(ranks)
        report[str(cutoff)] = {
            "recall": recall,
            "mrr": sum(1 / rank for rank in hits) / len(ranks),
            "ndcg": sum(1 / math.log2(rank + 1) for rank in hits) / len(ranks),
        }
    return report


def audit(query_path, candidate_path, cutoffs, feature_path=None):
    """Return JSON-serializable metrics, coverage, and feature-timing findings."""
    if not cutoffs or any(type(k) is not int or k <= 0 for k in cutoffs):
        raise ValueError("cutoffs must be positive integers")
    cutoffs = sorted(set(cutoffs))

    queries = {}
    for location, row in rows(query_path, ("query_id", "decision_at", "relevant_item_id")):
        query = row["query_id"]
        if query in queries:
            raise ValueError(f"{location}: duplicate query {query!r}")
        queries[query] = (timestamp(row["decision_at"], location), row["relevant_item_id"])
    if not queries:
        raise ValueError(f"{query_path}: the evaluation cohort is empty")

    candidates = defaultdict(dict)
    serving_ranks = defaultdict(dict)
    seen_serving_ranks = defaultdict(set)
    has_serving_rank = False
    columns = ("query_id", "item_id", "score")
    for location, row in rows(candidate_path, columns, optional=("serving_rank",)):
        query, item, raw_score = (row[name] for name in columns)
        if query not in queries:
            raise ValueError(f"{location}: candidate references unknown query {query!r}")
        if item in candidates[query]:
            raise ValueError(f"{location}: duplicate candidate {item!r} for query {query!r}")
        try:
            score = float(raw_score)
        except ValueError as error:
            raise ValueError(f"{location}: invalid score {raw_score!r}") from error
        if not math.isfinite(score):
            raise ValueError(f"{location}: score must be finite")
        if "serving_rank" in row:
            has_serving_rank = True
            raw_rank = row["serving_rank"]
            if not raw_rank:
                raise ValueError(f"{location}: serving_rank must be populated")
            try:
                serving_rank = int(raw_rank)
            except ValueError as error:
                raise ValueError(f"{location}: invalid serving_rank {raw_rank!r}") from error
            if serving_rank <= 0 or str(serving_rank) != raw_rank:
                raise ValueError(f"{location}: serving_rank must be a positive integer")
            if serving_rank in seen_serving_ranks[query]:
                raise ValueError(f"{location}: duplicate serving_rank {serving_rank!r} for query {query!r}")
            seen_serving_ranks[query].add(serving_rank)
            serving_ranks[query][item] = serving_rank
        candidates[query][item] = score

    ranks = []
    missing_targets = []
    empty_queries = []
    candidate_counts = []
    for query, (_, target) in queries.items():
        scores = candidates.get(query, {})
        candidate_counts.append(len(scores))
        if not scores:
            empty_queries.append(query)
        if target not in scores:
            missing_targets.append(query)
            ranks.append(None)
            continue
        # Count what beats the target directly. Break exact score ties by
        # ascending serving_rank when present, otherwise by ascending item ID.
        target_score = scores[target]
        if has_serving_rank:
            target_serving = serving_ranks[query][target]
            rank = 1 + sum(
                score > target_score
                or (score == target_score and serving_ranks[query][item] < target_serving)
                for item, score in scores.items()
            )
        else:
            rank = 1 + sum(
                score > target_score or (score == target_score and item < target)
                for item, score in scores.items()
            )
        ranks.append(rank)

    retrievable_ranks = [rank for rank in ranks if rank is not None]
    result = {
        "queries": len(queries),
        "queries_with_target_in_candidates": len(retrievable_ranks),
        "candidate_coverage": len(retrievable_ranks) / len(queries),
        "mean_candidates_per_query": mean(candidate_counts),
        "missing_target_query_ids": missing_targets,
        "empty_candidate_query_ids": empty_queries,
        "all_queries": metrics(ranks, cutoffs),
        "retrievable_queries_only": metrics(retrievable_ranks, cutoffs),
    }
    if feature_path is not None:
        result["feature_timing"] = feature_timing(feature_path, queries)
    return result


def feature_timing(path, queries):
    columns = ("query_id", "feature", "event_at", "available_at")
    findings = []
    observed_queries = set()
    count = 0
    for location, row in rows(path, columns):
        query, feature, event_value, available_value = (row[name] for name in columns)
        if query not in queries:
            raise ValueError(f"{location}: feature references unknown query {query!r}")
        decision, _ = queries[query]
        event = timestamp(event_value, location)
        available = timestamp(available_value, location)
        observed_queries.add(query)
        count += 1
        violations = []
        if event > decision:
            violations.append("event_after_decision")
        if available > decision:
            violations.append("available_after_decision")
        if violations:
            findings.append({"query_id": query, "feature": feature, "violations": violations})
    return {
        "rows_checked": count,
        "queries_with_feature_rows": len(observed_queries),
        "findings": findings,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("queries", type=Path, help="fixed evaluation cohort CSV")
    parser.add_argument("candidates", type=Path, help="scored candidates CSV")
    parser.add_argument("--features", type=Path, help="optional feature timestamp CSV")
    parser.add_argument("--k", type=int, nargs="+", default=[1, 5, 10])
    args = parser.parse_args()
    try:
        print(json.dumps(audit(args.queries, args.candidates, args.k, args.features), indent=2))
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(2, f"error: {error}\n")


if __name__ == "__main__":
    main()
