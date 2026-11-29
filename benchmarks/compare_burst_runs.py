"""Check paired burst coverage against published single-client answers, then summarize."""
import csv
import math
import random
import sys
from collections import defaultdict
from pathlib import Path
from statistics import median


def percentile(values, fraction):
    return sorted(values)[math.ceil(len(values) * fraction) - 1]


def summarize(path):
    ref = Path(__file__).resolve().parents[1] / "results/scifact-resume-v1.tsv"
    with ref.open() as source:
        expected = {(r["layout"], r["claim"], r["method"]): (r["winner"], r["skipped"])
                    for r in csv.DictReader(source, delimiter="\t") if r["method"] != "seal"}
    groups = defaultdict(lambda: defaultdict(dict))
    with open(path) as source:
        for r in csv.DictReader(source, delimiter="\t"):
            layout, claim, method = r["layout"], r["claim"], r["method"]
            if expected.pop((layout, claim, method), None) != (r["winner"], r["skipped"]):
                raise ValueError(f"unexpected or duplicate result: {layout} {claim} {method}")
            ms = float(r["ms"])
            if not math.isfinite(ms) or ms <= 0:
                raise ValueError("expected positive finite latency")
            groups[layout, method][int(r["batch"])][claim] = ms
    if expected:
        raise ValueError("missing results")
    print("layout method median_ms p95_ms burst_queries_per_second")
    for (layout, method), batches in sorted(groups.items()):
        eager = groups[layout, "eager"]
        if set(batches) != set(range(75)) or any(len(v) != 4 or v.keys() != eager[k].keys()
                                                  for k, v in batches.items()):
            raise ValueError("burst membership differs across methods")
        times = [v for batch in batches.values() for v in batch.values()]
        rate = 300000 / sum(max(batch.values()) for batch in batches.values())
        print(layout, method, f"{median(times):.2f} {percentile(times, .95):.2f} {rate:.2f}")
    rng = random.Random(1129)
    for method in ("restart", "resume", "seal_probe"):
        deltas = []
        for _ in range(2000):
            keys = rng.choices(range(75), k=75)
            def tail(m):
                batches = groups["range", m]
                return percentile([t for k in keys for t in batches[k].values()], .95)
            deltas.append(tail(method) - tail("eager"))
        print("range p95 delta vs eager, 95% paired burst bootstrap (ms)", method,
              round(percentile(deltas, .025), 2), round(percentile(deltas, .975), 2))


if __name__ == "__main__":
    summarize(sys.argv[1])
