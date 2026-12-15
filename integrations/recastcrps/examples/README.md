# Working with forecast-verification tools

## xarray

From the RecastCRPS source directory, run `python -m pip install . pandas xarray` followed by `python examples/xarray_revisions.py`. The script reads the bundled NOAA extract into an xarray DataArray with forecast-cycle and member dimensions. For each of 12 forecast cycles before the same verifying time, it retains the native ensemble between updates and asks which single withdrawal gives the lowest and highest CRPS. It verifies both extremes by omitting each member and evaluating the pairwise definition. This example uses complete panels, equal member weights and integer knots.

The `member` dimension follows [xskillscore's ensemble interface](https://xskillscore.readthedocs.io/en/latest/api/xskillscore.crps_ensemble.html). Houtekamer et al. measured the contribution of each member by leaving it out of the Canadian ensemble Kalman filter and aggregating CRPS over many observations. The example here reports a single-target sensitivity per forecast cycle. Finding the best withdrawal after aggregating across targets requires computing contributions for each stable member across those targets. [Houtekamer et al., Monthly Weather Review (2021)](https://doi.org/10.1175/MWR-D-20-0238.1)

## Compare member withdrawals with xskillscore

Run from the RecastCRPS source directory in a CPython 3.12 virtual environment. On compatible x86-64 and ARM64 Linux systems, [install the prebuilt wheel](../README.md#try-it), then run the commands below. For a source build, first install RecastCRPS with `python -m pip install .` using a C++17 compiler and Python headers.

```sh
python -m pip install 'xskillscore==0.0.29'
python examples/xskillscore_withdrawals.py
```

The [example](xskillscore_withdrawals.py) reads the bundled Lee, Milton and Beryl forecast cycles. RecastCRPS keeps one ensemble per verifying time and replaces its 31 member forecasts in initialization order. xskillscore scores the completed panels in a batch, then drops each named member in turn and scores the remaining 30. Passing `dim=[]` preserves each cycle. By default, both paths use equally weighted empirical CRPS and compare scores in knots.

| Storm | Complete cycles | Full and withdrawal scores checked | Largest absolute difference |
| --- | ---: | ---: | ---: |
| Lee | 124 | 3,968 | 2.84 × 10⁻¹⁴ kn |
| Milton | 61 | 1,952 | 2.84 × 10⁻¹⁴ kn |
| Beryl | 144 | 4,608 | 3.20 × 10⁻¹⁴ kn |

The November 26 check used xskillscore 0.0.29, xarray 2026.9.0, properscoring 0.1, pandas 3.1.1 and NumPy 2.3.5. The script raises an assertion if any absolute difference exceeds 10⁻¹⁰ knots. These complete-panel checks cover integer wind speeds, equal weights and a common observation for each target. [xskillscore ensemble CRPS](https://xskillscore.readthedocs.io/en/stable/api/xskillscore.crps_ensemble.html) · [NOAA inputs and exact withdrawal reference](../replay/README.md)

### Give the control member double weight

Run `python examples/xskillscore_withdrawals.py --control-weight 2` to give AC00 mass two and each of the other 30 members mass one. The winds and verifying observations come from NOAA. The weights in this example are illustrative. On withdrawal, the example drops the member and its mass together, then checks the score of the renormalized distribution against xskillscore.

The command prints the change in full-panel CRPS (weighted minus equal) for the cycle with the largest absolute change. It counts each complete cycle once, treating differences within 10⁻¹⁰ knots as ties. At mass two it reports:

```text
AC00 mass 2 versus 1, 329 complete cycles: 135 lower, 194 higher, 0 tied (within 1e-10 kn)
Largest absolute change: beryl, init 2024062912 UTC, valid 2024070112 UTC, AC00 82 kn, observed 115 kn
Equal 45.939646 kn, weighted 45.143555 kn, change -0.796092 kn
```

## StreamSieve

Run the following from the RecastCRPS source directory with StreamSieve and its native library installed. The same 31 NOAA forecasts feed a scalar fusion decision and an empirical forecast distribution. Once the historical outcome becomes available, the decision is resolved and the empirical distribution can be verified.

```python
import csv
from recastcrps import Ensemble
from streamsieve import TrustCalibrator

with open("replay/lee_gefs.csv", newline="") as data:
    row = next(r for r in csv.DictReader(data) if r["init_utc"] == "2023090806"
               and r["target_utc"] == "2023090812")
winds = [int(row[key]) for key in row if key.startswith(("AC", "AP"))]
panel = Ensemble(range(256), slots=len(winds))
for slot, wind in enumerate(winds):
    panel.set(slot, wind)

with TrustCalibrator(n_agents=len(winds)) as trust:
    decision = trust.predict_scalar(row["target_utc"], winds)
    observed = int(row["observed_kt"])
    trust.resolve(row["target_utc"], observed)
    print(round(decision.fused_point, 3), round(panel.score(observed), 3))
```

The example prints `63.387 69.461`. Both outputs are in knots. The first is the fused point prediction. The second is the score of the equally weighted forecast distribution against the eventual best-track estimate.

## Score forecasts with missing members in xskillscore

When a forecast cycle is ready, some GEFS members may have no wind estimate. Keep each named member's slot in RecastCRPS and erase it if its value is absent in the new cycle. Pass only the reported winds to `xskillscore.crps_ensemble` for that cycle. For a withdrawal, remove the selected member and score the remaining winds with equal weights.

From `integrations/recastcrps`, run these commands in a CPython 3.12 virtual environment on x86-64 or ARM64 Linux with glibc 2.24 or newer. Other platforms can use the [source installation](../README.md#try-it) before installing xskillscore.

```sh
python -m pip install -r https://raw.githubusercontent.com/pgg898200-ship-it/streamsieve/a7d9cd5a77f8cb995b8106eb0c671f949d7c108f/integrations/recastcrps/wheels/requirements-linux-cp312.txt
python -m pip install 'xskillscore==0.0.29'
python replay/xskillscore_partial.py
```

The [replay](../replay/xskillscore_partial.py) reads the complete and partial snapshots in initialization order for each verifying time. It checks the full score on every cycle. On partial cycles it also checks every returned withdrawal score against xskillscore to an absolute tolerance of 10⁻¹⁰ knots and checks that each absent member's slot returns `None`.

| Storm | Partial cycles | Full scores on partial cycles | Active-member withdrawal scores | Absent slots |
| --- | ---: | ---: | ---: | ---: |
| Lee | 8 | 8 | 204 | 44 |
| Milton | 2 | 2 | 58 | 4 |
| Beryl | 14 | 14 | 410 | 24 |

![Lee at 18 UTC on September 3, 2023. The 13 current winds score 17.615385 knots. Carrying eight earlier winds forward scores 19.916100 knots across 21 members.](partial-members.svg)

The CSVs record snapshots with at least one reported wind, in integer knots. A blank cell carries no arrival timestamp. For another storm in this format, supply the directory containing both `NAME_gefs.csv` and `NAME_gefs_partial.csv`. Select a single bundled storm with `python replay/xskillscore_partial.py beryl`, or use `--replay-dir` for a local dataset.
