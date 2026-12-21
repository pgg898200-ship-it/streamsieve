"""Check full and single-member withdrawal scores on complete and partial GEFS cycles."""

import argparse
import csv
from collections import Counter
from itertools import groupby
from math import isclose
from pathlib import Path

from recastcrps import Ensemble
from extract_lee import MEMBERS


def cdf_score(members, observed):
    """Integrate the squared empirical CDF error over intervals of wind speed."""
    mass = Counter()
    for wind, weight in members:
        mass[wind] += weight
    total = sum(mass.values())
    cumulative = numerator = 0
    boundaries = sorted(mass.keys() | {observed})
    for left, right in zip(boundaries, boundaries[1:]):
        cumulative += mass[left]
        gap = cumulative - (total if observed <= left else 0)
        numerator += (right - left) * gap**2
    return numerator / total**2


def error(score, members, observed):
    expected = cdf_score(members, observed)
    if not isclose(score, expected, rel_tol=0, abs_tol=1e-10):
        raise AssertionError(f"score {score} differs from CDF reference {expected}")
    return abs(score - expected)


def replay(storm, control_weight, *, directory=Path(__file__).parent):
    rows = []
    for suffix in ("", "_partial"):
        path = directory / f"{storm}_gefs{suffix}.csv"
        with path.open(newline="") as source:
            rows.extend(csv.DictReader(source))
    rows.sort(key=lambda row: (row["target_utc"], row["init_utc"]))
    checked = Counter()
    absent = 0
    max_error = 0.0
    for _, cycles in groupby(rows, key=lambda row: row["target_utc"]):
        panel = Ensemble(range(256), slots=len(MEMBERS))
        previous = set()
        for row in cycles:
            observed = int(row["observed_kt"])
            active = {slot: (int(row[name]), control_weight if name == "AC00" else 1)
                      for slot, name in enumerate(MEMBERS) if row[name]}
            for slot in previous - active.keys():
                panel.erase(slot)
            for slot, (wind, weight) in active.items():
                panel.set(slot, wind, weight=weight)
            previous = set(active)
            kind = "complete" if len(active) == len(MEMBERS) else "partial"
            max_error = max(max_error, error(panel.score(observed), active.values(), observed))
            checked[kind] += 1
            for slot, score in enumerate(panel.leave_one_out(observed)):
                if slot not in active or len(active) == 1:
                    if score is not None:
                        raise AssertionError(f"expected None after withdrawing {MEMBERS[slot]}")
                    absent += int(slot not in active)
                    continue
                survivors = (member for i, member in active.items() if i != slot)
                max_error = max(max_error, error(score, survivors, observed))
                checked[kind] += 1
    print(f"{storm}: {len(rows)} cycles, {checked['complete']} complete-panel scores, "
          f"{checked['partial']} partial-panel scores, {absent} absent slots, "
          f"max error {max_error:.3g} kn")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--control-weight", type=int, default=2,
                        help="positive integer mass for AC00 (default: 2); all other masses are 1")
    parser.add_argument("storms", nargs="*", default=["lee", "milton", "beryl"],
                        help="storm filename prefixes (default: lee milton beryl)")
    parser.add_argument("--replay-dir", type=Path, default=Path(__file__).parent,
                        help="directory containing <storm>_gefs.csv and <storm>_gefs_partial.csv")
    args = parser.parse_args()
    if not 1 <= args.control_weight <= 2**31 - len(MEMBERS):
        parser.error("AC00 mass must be positive and total mass must fit a signed 32-bit integer")
    print(f"AC00 mass {args.control_weight}, other members mass 1")
    for storm in args.storms:
        replay(storm, args.control_weight, directory=args.replay_dir)
