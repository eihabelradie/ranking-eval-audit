"""Convert a saved PyTerrier ranking CSV on stdin to audit candidates on stdout."""

import csv
import sys


def main():
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["query_id", "item_id", "score", "serving_rank"])
    for row in csv.DictReader(sys.stdin):
        writer.writerow([row["qid"], row["docno"], row["score"], int(row["rank"]) + 1])


if __name__ == "__main__":
    main()
