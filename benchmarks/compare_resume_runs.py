"""Compare a SciFact cursor run to the published answers and skip decisions."""
import csv
from math import ceil
from pathlib import Path
from statistics import median
import sys


def read(path):
    rows = {}
    with open(path, newline="") as source:
        for row in csv.DictReader(source, delimiter="\t"):
            key = row["layout"], row["claim"], row["method"]
            if key in rows:
                raise ValueError(f"duplicate observation: {key}")
            rows[key] = row
    return rows


def compare(path):
    reference = read(Path(__file__).resolve().parents[1] / "results/scifact-resume-v1.tsv")
    observed = read(path)
    if len(reference) != 3000 or observed.keys() != reference.keys():
        raise ValueError("expected the same 3,000 claim/layout/method observations")
    for key, row in observed.items():
        for field in ("winner", "skipped"):
            if row[field] != reference[key][field]:
                raise ValueError(f"{key}: unexpected {field}")
    print("layout\tmethod\tqueries\tskipped\tmedian_ms\tp95_ms")
    for layout, method in sorted({(k[0], k[2]) for k in reference}):
        group = [r for (l, _, m), r in observed.items() if (l, m) == (layout, method)]
        times = sorted(float(r["ms"]) for r in group)
        skipped = sum(int(r["skipped"]) for r in group)
        p95 = times[ceil(.95 * len(times)) - 1]
        print(f"{layout}\t{method}\t{len(times)}\t{skipped}\t{median(times):.3f}\t{p95:.3f}")


if __name__ == "__main__":
    compare(sys.argv[1])
