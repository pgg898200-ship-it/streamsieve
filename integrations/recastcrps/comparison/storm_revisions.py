"""Measure complete GEFS cycles replayed as individual member revisions."""
import argparse
import csv
import json
import os
import random
import statistics
from importlib.metadata import version
from itertools import groupby
from pathlib import Path
from time import perf_counter_ns

import numpy as np
import scoringrules as sr

from recastcrps import Ensemble
from scoringrules_bench import SUPPORT, cpu_name, run_batch, run_online


def traces(replay, storms):
    for storm in storms:
        with (replay / f"{storm}_gefs.csv").open() as source:
            reader = csv.DictReader(source)
            members = reader.fieldnames[3:]
            for target, rows in groupby(reader, key=lambda row: row["target_utc"]):
                first = next(rows)
                initial = [int(first[name]) for name in members]
                edits = [(slot, int(row[name]), 1, int(row["observed_kt"]))
                         for row in rows for slot, name in enumerate(members)]
                if edits:
                    yield (storm, target), (initial, [1] * len(members), edits, False)


def completed_cycles(panels, expected):
    # One score per complete snapshot. Every method receives the same list of rows.
    records = []
    for key, (initial, _, edits, _) in panels.items():
        width = len(initial)
        rows = [[edit[1] for edit in edits[i:i + width]] for i in range(0, len(edits), width)]
        observations = [edits[i][3] for i in range(0, len(edits), width)]
        records.append((initial, rows, observations, expected[key][width - 1::width]))
    methods = ["recast", "numpy_online", "numba_online", "numpy_batch", "numba_batch"]
    times = {name: [] for name in methods}
    rng = random.Random(95723)
    for trial in range(8):
        rng.shuffle(methods)
        for name in methods:
            sr.set_config(numba=name.startswith("numba"))
            total = 0
            for initial, rows, observations, reference in records:
                start = perf_counter_ns()
                if name == "recast":
                    ensemble = Ensemble(SUPPORT, len(initial))
                    for slot, wind in enumerate(initial):
                        ensemble.set(slot, wind)
                    scores = []
                    for row, y in zip(rows, observations):
                        for slot, wind in enumerate(row):
                            ensemble.set(slot, wind)
                        scores.append(ensemble.score(y))
                elif name.endswith("batch"):
                    scores = sr.crps_ensemble(np.asarray(observations, dtype=float),
                                              np.asarray(rows, dtype=float), estimator="qd")
                else:
                    scores = [sr.crps_ensemble(y, np.asarray(row, dtype=float), estimator="qd")
                              for row, y in zip(rows, observations)]
                total += perf_counter_ns() - start
                np.testing.assert_allclose(scores, reference, rtol=0, atol=1e-10)
            if trial:
                times[name].append(total)
    cycles = sum(len(rows) for _, rows, _, _ in records)
    return {"cycles": cycles, "elapsed_ns": times,
            "median_ns_per_cycle": {name: statistics.median(t) / cycles for name, t in times.items()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay-dir", type=Path,
                        default=Path(__file__).resolve().parents[1] / "replay",
                        help="directory containing NAME_gefs.csv complete-panel files")
    parser.add_argument("storms", nargs="*", default=["lee", "milton", "beryl"],
                        help="storm names (default: lee milton beryl)")
    args = parser.parse_args()
    panels = dict(traces(args.replay_dir, args.storms))
    if not panels:
        parser.error("at least one verifying time needs two complete forecast cycles")
    sr.set_config(numba=False)
    expected = {key: run_batch(*data)[2] for key, data in panels.items()}
    methods = ["recast", "numpy_online", "numba_online", "numpy_batch", "numba_batch"]
    results = {name: [] for name in methods}
    maximum_error = {name: 0.0 for name in methods}
    rng = random.Random(95722)
    for trial in range(8):
        rng.shuffle(methods)
        for name in methods:
            sr.set_config(numba=name.startswith("numba"))
            preparation = scoring = 0
            for key, data in panels.items():
                if name.endswith("batch"):
                    setup, elapsed, scores = run_batch(*data)
                else:
                    setup, elapsed, scores = run_online(*data, recast=name == "recast")
                np.testing.assert_allclose(scores, expected[key], rtol=0, atol=1e-10)
                delta = float(np.max(np.abs(scores - expected[key])))
                maximum_error[name] = max(maximum_error[name], delta)
                preparation += setup
                scoring += elapsed
            if trial:
                results[name].append([preparation, scoring])
    edits = sum(len(data[2]) for data in panels.values())
    print(json.dumps({
        "cpu": cpu_name(), "affinity": sorted(os.sched_getaffinity(0)),
        "versions": {p: version(p) for p in ("recastcrps", "numpy", "numba", "scoringrules")},
        "completed_cycle_comparison": completed_cycles(panels, expected),
        "panels": len(panels), "revisions": edits,
        "revisions_by_storm": {s: sum(len(d[2]) for (storm, _), d in panels.items() if storm == s)
                               for s in args.storms},
        "max_abs_error_kn": maximum_error, "setup_and_score_ns": results,
        "median_ns_per_revision": {
            name: {"score": statistics.median(s for _, s in runs) / edits,
                   "including_setup": statistics.median(p + s for p, s in runs) / edits}
            for name, runs in results.items()},
    }, indent=2))


if __name__ == "__main__":
    main()
