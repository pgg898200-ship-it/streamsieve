"""Check RecastCRPS revisions against batch xskillscore for three NOAA storms."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr
import xskillscore as xs

from recastcrps import Ensemble


def checked_scores(frame, control_weight):
    frame = frame.reset_index(drop=True)
    members = ["AC00", *(f"AP{i:02}" for i in range(1, 31))]
    # Each row is a distinct (target, initialization) pair.
    forecasts = xr.DataArray(frame[members].to_numpy(), dims=("cycle", "member"),
                             coords={"member": members})
    observations = xr.DataArray(frame.observed_kt.to_numpy(), dims="cycle")

    # Integer masses are associated with member IDs, including after a withdrawal.
    member_mass = [control_weight] + [1] * (len(members) - 1)
    mass = xr.DataArray(member_mass,
                        dims="member", coords={"member": members})

    def batch_score(values, weighted):
        # Empty reduction dimensions preserve one empirical CRPS per cycle.
        weights = None
        if weighted:
            weights = mass.sel(member=values.member).broadcast_like(values).astype(float)
        return xs.crps_ensemble(observations, values, member_weights=weights,
                                member_dim="member", dim=[])

    weighted = control_weight != 1
    full = batch_score(forecasts, weighted)
    omitted = xr.concat(
        [batch_score(forecasts.drop_sel(member=name), weighted) for name in members],
        dim=pd.Index(members, name="withdrawn"),
    ).transpose("cycle", "withdrawn")

    errors = []
    for _, group in frame.groupby("target_utc", sort=False):
        panel = Ensemble(range(256), slots=len(members))
        for row in group.sort_values("init_utc").itertuples():
            for slot, name in enumerate(members):
                panel.set(slot, int(getattr(row, name)), weight=member_mass[slot])
            y = int(row.observed_kt)
            online = np.array([panel.score(y), *panel.leave_one_out(y)])
            batch = np.r_[full.values[row.Index], omitted.values[row.Index]]
            np.testing.assert_allclose(online, batch, rtol=0, atol=1e-10)
            errors.append(np.max(np.abs(online - batch)))
    scores = frame[["init_utc", "target_utc", "AC00", "observed_kt"]].copy()
    scores["selected"] = full.values
    if weighted:
        scores["equal"] = batch_score(forecasts, weighted=False).values
    return scores, max(errors)


def compare_cycles(frame, control_weight=1):
    scores, error = checked_scores(frame, control_weight)
    return len(scores), error


def report_weight_change(scores, control_weight):
    change = scores["selected"] - scores["equal"]
    largest = change.abs().idxmax()
    row = scores.loc[largest]
    lower = (change < -1e-10).sum()
    higher = (change > 1e-10).sum()
    tied = len(scores) - lower - higher
    print(f"AC00 mass {control_weight} versus 1, {len(scores)} complete cycles: "
          f"{lower} lower, {higher} higher, {tied} tied (within 1e-10 kn)")
    print(f"Largest absolute change: {row.storm}, init {row.init_utc} UTC, "
          f"valid {row.target_utc} UTC, AC00 {row.AC00} kn, observed {row.observed_kt} kn")
    print(f"Equal {row.equal:.6f} kn, weighted {row.selected:.6f} kn, "
          f"change {change.loc[largest]:+.6f} kn")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--control-weight", type=int, default=1,
                        help="integer mass for AC00; each of the 30 other members has mass one")
    args = parser.parse_args()
    if not 1 <= args.control_weight <= (2**31 - 1) - 30:
        parser.error("AC00 mass must be positive and total mass must fit a signed 32-bit integer")
    replay = Path(__file__).resolve().parents[1] / "replay"
    weighted_scores = []
    for storm in ("lee", "milton", "beryl"):
        frame = pd.read_csv(replay / f"{storm}_gefs.csv")
        scores, error = checked_scores(frame, args.control_weight)
        cycles = len(scores)
        print(f"{storm}: {cycles} cycles, {32 * cycles} scores, max error {error:.3g} kn")
        if args.control_weight != 1:
            weighted_scores.append(scores.assign(storm=storm))
    if weighted_scores:
        report_weight_change(pd.concat(weighted_scores, ignore_index=True), args.control_weight)
