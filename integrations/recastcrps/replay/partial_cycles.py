"""Replay complete and partial NOAA GEFS cycles, omitting unavailable members."""

import csv
from itertools import groupby
from math import isclose
from pathlib import Path

from recastcrps import Ensemble
from extract_lee import MEMBERS


def pairwise_score(winds, observed):
    n = len(winds)
    distances = sum(abs(wind - observed) for wind in winds)
    spread = sum(abs(left - right) for i, left in enumerate(winds) for right in winds[:i])
    return (n * distances - spread) / (n * n)


def replay(storm):
    cycles = []
    for suffix in ("", "_partial"):
        path = Path(__file__).with_name(f"{storm}_gefs{suffix}.csv")
        with path.open(newline="") as data:
            cycles.extend(csv.DictReader(data))
    cycles.sort(key=lambda row: (row["target_utc"], row["init_utc"]))
    partial = withdrawals = affected = 0
    largest_change = 0.0
    for _, rows in groupby(cycles, key=lambda row: row["target_utc"]):
        panel = Ensemble(range(256), slots=len(MEMBERS))
        active = set()
        last_seen = {}
        for row in rows:
            observed = int(row["observed_kt"])
            reported = {slot: int(row[name]) for slot, name in enumerate(MEMBERS) if row[name]}
            removed = active - reported.keys()
            for slot in removed:
                panel.erase(slot)
            for slot, wind in reported.items():
                panel.set(slot, wind)
            active = set(reported)
            score = panel.score(observed)
            expected = pairwise_score(list(reported.values()), observed)
            if not isclose(score, expected, rel_tol=0, abs_tol=1e-10):
                raise AssertionError((storm, row["target_utc"], row["init_utc"], score, expected))
            partial += len(reported) < len(MEMBERS)
            withdrawals += len(removed)
            last_seen.update(reported)
            if len(last_seen) > len(reported):
                affected += 1
                stale_score = pairwise_score(list(last_seen.values()), observed)
                largest_change = max(largest_change, abs(score - stale_score))
    print(f"{storm}: {len(cycles)} cycles, {partial} partial, {withdrawals} slot removals; "
          f"carry-forward adds stale members in {affected} cycles, "
          f"max absolute CRPS difference {largest_change:.6f} kn")


if __name__ == "__main__":
    for name in ("lee", "milton"):
        replay(name)
