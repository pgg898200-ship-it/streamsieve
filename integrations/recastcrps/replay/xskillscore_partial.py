"""Check GEFS forecasts and single-member withdrawals against xskillscore."""

import argparse
from pathlib import Path

import xarray as xr
import xskillscore as xs

from partial_cycles import replay


def batch_score(winds, observed):
    """Only reported winds contribute probability mass in this snapshot."""
    forecasts = xr.DataArray(winds, dims="member")
    return xs.crps_ensemble(xr.DataArray(observed), forecasts, member_dim="member").item()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("storms", nargs="*", default=["lee", "milton", "beryl"],
                        help="storm names used in the GEFS CSV filenames (default: lee milton beryl)")
    parser.add_argument("--replay-dir", type=Path, default=Path(__file__).parent,
                        help="directory containing <storm>_gefs.csv and <storm>_gefs_partial.csv")
    args = parser.parse_args()
    for storm in args.storms:
        partial, scores, absent = replay(storm, directory=args.replay_dir, reference=batch_score)
        print(f"{storm}: xskillscore matched {scores} full or single-withdrawal scores "
              f"on {partial} partial cycles; {absent} absent slots returned None")
