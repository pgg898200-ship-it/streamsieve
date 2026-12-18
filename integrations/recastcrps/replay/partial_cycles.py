"""Replay complete and partial NOAA GEFS cycles, omitting unavailable members."""

import argparse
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


def check_omissions(panel, reported, observed, reference=pairwise_score):
    omissions = panel.leave_one_out(observed)
    for slot, member in enumerate(MEMBERS):
        score = omissions[slot]
        if slot not in reported or len(reported) == 1:
            if score is not None:
                raise AssertionError((member, score, "expected None"))
        else:
            survivors = [wind for i, wind in reported.items() if i != slot]
            expected = reference(survivors, observed)
            if not isclose(score, expected, rel_tol=0, abs_tol=1e-10):
                raise AssertionError((member, score, expected))


def replay(storm, *, directory=Path(__file__).parent, reference=pairwise_score):
    cycles = []
    for suffix in ("", "_partial"):
        path = directory / f"{storm}_gefs{suffix}.csv"
        with path.open(newline="") as data:
            cycles.extend(csv.DictReader(data))
    cycles.sort(key=lambda row: (row["target_utc"], row["init_utc"]))
    partial = withdrawals = affected = held_out = inactive = 0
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
            expected = reference(list(reported.values()), observed)
            if not isclose(score, expected, rel_tol=0, abs_tol=1e-10):
                raise AssertionError((storm, row["target_utc"], row["init_utc"], score, expected))
            if len(reported) < len(MEMBERS):
                partial += 1
                check_omissions(panel, reported, observed, reference)
                if len(reported) > 1:
                    held_out += len(reported)
                inactive += len(MEMBERS) - len(reported)
            withdrawals += len(removed)
            last_seen.update(reported)
            if len(last_seen) > len(reported):
                affected += 1
                stale_score = pairwise_score(list(last_seen.values()), observed)
                largest_change = max(largest_change, abs(score - stale_score))
    print(f"{storm}: {held_out} active withdrawals and {inactive} inactive slots checked on partial cycles")
    print(f"{storm}: {len(cycles)} cycles, {partial} partial, {withdrawals} slot removals; "
          f"carry-forward adds stale members in {affected} cycles, "
          f"max absolute CRPS difference {largest_change:.6f} kn")
    return partial, partial + held_out, inactive


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__,
                                     epilog="For unequal masses, see weighted_withdrawals.py.")
    parser.add_argument("storms", nargs="*", default=["lee", "milton", "beryl"],
                        help="storm filename prefixes (default: lee milton beryl)")
    parser.add_argument("--replay-dir", type=Path, default=Path(__file__).parent,
                        help="directory containing <storm>_gefs.csv and <storm>_gefs_partial.csv")
    args = parser.parse_args()
    for storm in args.storms:
        replay(storm, directory=args.replay_dir)
