# Replaying Hurricane Lee's intensity forecasts

This fixture follows 31 NOAA Global Ensemble Forecast System members as they revise Hurricane Lee's forecast maximum sustained wind for the same valid time. Each member occupies a stable slot. The reference outcome is the National Hurricane Center's post-storm best-track intensity, in knots. For background see the [NHC storm report](https://www.nhc.noaa.gov/data/tcr/AL132023_Lee.pdf).

From the RecastCRPS directory, run the offline replay with

```sh
c++ -std=c++17 -O2 -Iinclude replay/replay.cpp -o /tmp/recast-replay
/tmp/recast-replay replay/lee_gefs.csv
```

Expected output:

```text
targets=11 cycles=124 members=31 verified_updates=3844 revised_values=3320 unchanged_resubmissions=183
mean_complete_cycle_crps_kt=19.50197207
```

For each of 11 target times, the replay starts an empty ensemble with integer support 0–255 knots. It walks forecast cycles in initialization-time order, inserting or replacing each equally weighted member. It compares every score to a separate evaluation of the empirical CRPS definition that explicitly sums all unordered member pairs. The reported mean weights each complete forecast cycle equally. One storm is sufficient to test the code's output on actual revisions. Estimating forecast skill across storms requires a broader sample.

**Time interpretation.** The archive gives cycle initialization times. It does not record when each member arrived, and the verifying best-track estimate was assigned retrospectively. The replay applies members in a fixed ID order within each cycle. Intermediate scores describe these simulated partial updates. The last score of each cycle describes the archived 31-member ensemble.

**Withdrawal example.** At the September 8, 2023, 06 UTC initialization for 12 UTC that day, the control member forecast 63 knots and the verifying intensity was 135 knots. The complete ensemble scored 66752/961 = 69.46097815 knots. Dropping the control and renormalizing the other 30 equally weighted members gives 10411/150 = 69.40666667 knots, a change of −0.05431148 knots for that outcome.

## Source and transformation

Forecasts come from the [NOAA ATCF a-deck for AL132023](https://ftp.nhc.noaa.gov/atcf/archive/2023/aal132023.dat.gz). Verifying intensities come from the [associated b-deck](https://ftp.nhc.noaa.gov/atcf/archive/2023/bal132023.dat.gz). The [ATCF field definitions](https://science.nrlmry.navy.mil/atcf/docs/database/new/abrdeck.html) and the [NHC technique list](https://ftp.nhc.noaa.gov/atcf/docs/nhc_techlist.dat) document the original columns and member IDs. Credit for the forecast and best-track values belongs to NOAA/NWS/NCEP and NOAA/NWS/NHC. NWS identifies its data as public domain unless specifically annotated. The transformed CSV is a project-generated extract. [NWS terms](https://www.nhc.noaa.gov/disclaimer.shtml)

| CSV field | Source |
| --- | --- |
| `target_utc` | Forecast initialization plus ATCF `TAU` hours, in UTC YYYYMMDDHH format |
| `init_utc` | A-deck forecast initialization `YYYYMMDDHH`, UTC |
| `observed_kt` | B-deck `VMAX` for `BEST`, zero lead and no off-hour minute value, at target UTC |
| `AC00`, `AP01` … `AP30` | A-deck `VMAX` for the GEFS control and 30 perturbed members, in integer knots |

The extraction selects daily 12 UTC verification times from September 6 through September 16, 2023, and leads of 6 to 72 hours in six-hour steps. It keeps cycles with positive wind estimates from every member, dropping 8 of the 132 possible cycles. Repeated wind-radii rows for the same cycle, member and lead must agree on intensity. Rows are sorted by target and initialization. All targets are grouped independently and no forecast value is imputed.

To reproduce the CSV from the upstream archives, run `python3 replay/extract_lee.py`. The extractor checks both uncompressed inputs before writing. It needs only Python's standard library and internet access.

| File | SHA-256 |
| --- | --- |
| Uncompressed NOAA a-deck | `0ed6ffa50154f6055f8a3cba4db475e3b4a42e99e61080c9b811809204556cbe` |
| Uncompressed NOAA b-deck | `ca9ae215e737d32cd13300fbeab900d75ab84c6d915f51f87e236c3cc46ee958` |
| `lee_gefs.csv` | `3314ea7d0e64f5b38ee5d92be288c886ea9bcc4aec99ff0d88712979c5b8ce2a` |

## Repeat the check on Hurricane Milton

The [Milton fixture](milton_gefs.csv) covers seven 12 UTC verification times from October 5 through 11, 2024. It uses the same GEFS member IDs, 6–72 hour leads, positive-wind filter and NHC best-track verification as the Lee replay. Of 84 possible target/initialization pairs, 61 had a complete panel of 31 members. Each cycle contributes equally to the reported mean. The different storm and lead-time mix limits comparisons of forecast skill across the two fixtures.

Run the compiled replay from the RecastCRPS directory. The CSV is bundled for offline use.

```sh
/tmp/recast-replay replay/milton_gefs.csv
```

```text
targets=7 cycles=61 members=31 verified_updates=1891 revised_values=1601 unchanged_resubmissions=73
mean_complete_cycle_crps_kt=42.52561369
```

To rebuild the CSV, run `python3 replay/extract_lee.py --storm milton`. The extractor verifies both source hashes before writing. The resulting CSV has SHA-256 `01c76a4f63a7650e3fcb82fd0e8c55ffb4efb15db0c64d03a9fe1db611984ba2`. [NOAA forecast archive](https://ftp.nhc.noaa.gov/atcf/archive/2024/aal142024.dat.gz) · [NOAA best-track archive](https://ftp.nhc.noaa.gov/atcf/archive/2024/bal142024.dat.gz)

## Check an adapter against exact withdrawal scores

Use [withdrawal_reference.csv](withdrawal_reference.csv) to check how a forecast-verification adapter handles control-member withdrawal, probability renormalization and ties. Join to the corresponding Lee or Milton forecast CSV on `target_utc` and `init_utc`. Each of the 185 complete cycles has 31 equal-weight members and one integer observation in knots.

| Adapter result | Expected value |
| --- | --- |
| `score(observed_kt)` | `full_num / 961` knots |
| `leave_one_out(observed_kt)[0]`, omitting AC00 | `drop_ac00_num / 900` knots |
| Lowest-scoring withdrawal | Forecast value `min_drop_value_kt`, score `min_drop_num / 900` knots |
| Highest-scoring withdrawal | Forecast value `max_drop_value_kt`, score `max_drop_num / 900` knots |

The denominators are the squared member counts before and after removal. For tied scores, the expected forecast value is the smaller value. Several member IDs can share it. For Lee at the September 8, 2023, 06 UTC initialization and 12 UTC valid time, the expected full score is 66752/961. With AC00 withdrawn it is 62466/900. The minimum and maximum withdrawal scores are 62392/900 and 62787/900, obtained by removing a 55-knot and a 70-knot forecast, respectively.

To reproduce the integer numerators, compute `n * sum(abs(x_i - y)) - sum_{i<j} abs(x_i - x_j)` for the full ensemble and each omission. A separate check integrated the squared empirical CDF error over adjacent sorted distinct forecasts and the observation. On each interval it multiplied the interval width by the square of the difference between the count at or below the left endpoint and the observed CDF at that endpoint scaled by n. Both calculations agreed exactly on all 5,920 scores. The fixture stores the full score, the control withdrawal and the two extrema for each cycle.

Withdrawing AC00 lowered empirical CRPS in 66 of 124 Lee cycles and 38 of 61 Milton cycles. Those are retrospective, equally counted cycles from two storms with repeated verifying times. They do not establish that dropping the control improves future forecasts.

## Score cycles with missing members

After installing RecastCRPS, run `python replay/partial_cycles.py` from the RecastCRPS directory. The offline replay scores 353 nonempty cycles across Lee, Milton and Beryl. It joins 329 complete cycles with [eight partial Lee cycles](lee_gefs_partial.csv), [two partial Milton cycles](milton_gefs_partial.csv) and [14 partial Beryl cycles](beryl_gefs_partial.csv).

A blank cell means that the extraction found no positive wind estimate for that member at that initialization, lead and target. The example treats each cycle as a snapshot, clears previously active slots with missing winds, and gives equal weight to the available members. A new verifying time starts a new panel. This policy assumes the cycle is ready to verify. A live feed that delivers members separately needs a way to identify that point. An archive blank alone gives no arrival time or cause of absence.

| Storm | Nonempty cycles | Partial cycles | Previously active slots cleared | Cycles affected by carrying forecasts forward |
| --- | ---: | ---: | ---: | ---: |
| Lee | 132 | 8 | 16 | 6 |
| Milton | 63 | 2 | 0 | 0 |
| Beryl | 158 | 14 | 12 | 9 |

Every resulting CRPS matched a direct pairwise calculation over the members present in the cycle to within 10⁻¹⁰ knots. For Lee’s September 3, 2023, 18 UTC initialization verifying September 6 at 12 UTC, 13 current winds scored 17.615385 knots. Retaining eight winds from the prior initialization gave 21 winds and 19.916100 knots. The 2.300715-knot difference measures the effect of that missing-member policy on one historical cycle.

On the 24 partial cycles, the replay also checks every slot returned by `leave_one_out`. All 672 active-member withdrawals agreed with the direct score for the surviving members within 10⁻¹⁰ knots. The 72 inactive slots returned `None`. An adapter can use the original member index even when the available ensemble shrinks.

To regenerate just the supplemental rows from the pinned NOAA decks, run

```sh
python replay/extract_lee.py --storm lee --partial-only
python replay/extract_lee.py --storm milton --partial-only
python replay/extract_lee.py --storm beryl --partial-only
```

Cycles with no positive member winds have no empirical distribution to score and are excluded. The default extraction still writes only complete cycles.

## Check weighted withdrawals on complete and partial forecasts

From the RecastCRPS directory, run `python replay/weighted_withdrawals.py --control-weight 2` after installing the package. The command gives AC00 an illustrative mass of two and each other reported member a mass of one. An absent member contributes zero mass. Withdrawing a reported member removes its entire mass and renormalizes the remaining distribution. This example verifies historical forecast scores against observations in knots.

To use the [offline GEFS kit](../offline/README.md), download this single script on a connected machine and copy it into the extracted kit’s `recastcrps-gefs/replay/` directory. The following download command assumes the current directory is `recastcrps-gefs`:

```sh
curl -fL https://raw.githubusercontent.com/pgg898200-ship-it/streamsieve/a274b02afcbbdbf5c7cac3277c812952893f65da/integrations/recastcrps/replay/weighted_withdrawals.py -o replay/weighted_withdrawals.py
```

After installing the wheel with the kit’s instructions, run this on the worker from `recastcrps-gefs`:

```sh
env/bin/python replay/weighted_withdrawals.py --control-weight 2
```

The script uses the installed wheel and Python’s standard library. For each of 353 cycles it checks the full score and every reported member’s withdrawal against the integral of the squared difference between the forecast and observed cumulative distributions. For each absent member it checks that the original slot returns `None`. On the tested Linux x86-64 wheel, all 11,224 numeric scores matched the integer reference rounded to binary64. The script requires agreement within 10⁻¹⁰ knots.

| Storm | Cycles | Scores on complete panels | Scores on partial panels | Absent slots |
| --- | ---: | ---: | ---: | ---: |
| Lee | 132 | 3,968 | 212 | 44 |
| Milton | 63 | 1,952 | 60 | 4 |
| Beryl | 158 | 4,608 | 424 | 24 |

## Replay Hurricane Beryl with missing members

The Beryl fixture covers all 14 daily 12 UTC best-track observations from June 28 through July 11, 2024, including the extratropical phase. Of 168 possible initialization and target pairs, 144 had all 31 members, 14 had between 28 and 30, and 10 had no qualifying panel. The complete-cycle replay checked 4,464 member updates against the pairwise CRPS definition.

On nine cycles, carrying a missing member's previous wind forecast forward changed the empirical CRPS. The largest absolute difference from scoring only the reported members was 0.778689 knots. On the partial cycles, all 410 active-member withdrawals matched the direct calculation, and all 24 absent slots returned `None`.

From the RecastCRPS directory, run `python replay/partial_cycles.py` with the installed package to check all three storms offline. For a batch reference on complete Beryl panels, run the [xskillscore example](../examples/README.md#compare-member-withdrawals-with-xskillscore). To rebuild the bundled CSVs from the original [NOAA forecast deck](https://ftp.nhc.noaa.gov/atcf/archive/2024/aal022024.dat.gz) and [best-track deck](https://ftp.nhc.noaa.gov/atcf/archive/2024/bal022024.dat.gz), run

```sh
python replay/extract_lee.py --storm beryl
python replay/extract_lee.py --storm beryl --partial-only
```

The extractor verifies both uncompressed NOAA inputs by SHA-256. The expected CSV digests are `6b1298c9ec9a5aad25e13c193a77665bf6e7deed6edeb624b39795a253591201` for complete cycles and `409d65956b26f8d8bbd2710f9da68d30ff2eb77c72360a5b6b6b6374cd990309` for partial cycles.

## Replay Hurricane Otis from NOAA forecast files

Run these commands from `integrations/recastcrps` with the [released wheel installed](../README.md#try-it). The extractor downloads the eastern Pacific [GEFS forecast deck](https://ftp.nhc.noaa.gov/atcf/archive/2023/aep182023.dat.gz) and [best-track observations](https://ftp.nhc.noaa.gov/atcf/archive/2023/bep182023.dat.gz) and verifies their uncompressed SHA-256 digests. It writes complete and partial cycles to the selected directory.

```sh
python replay/extract_lee.py --storm otis --output-dir otis-data
python replay/extract_lee.py --storm otis --partial-only --output-dir otis-data
```

The files cover five daily 12 UTC verification times from October 21 through 25, 2023, at leads of 6 to 72 hours. Of 60 possible forecast cycles, 45 had all 31 members, 14 were partial and one had no usable member. The resulting CSV digests are `bb9efcec6e2e564e09edcf7e046d76d755576d2479c164ff598c82de6ef8253e` (complete) and `8244a8cb42ec19a56e7888d134f2318a48bdd08ed0a38f2d38aecc282ccea4f2` (partial).

Both checks can run offline once the two CSVs are available.

```sh
python replay/weighted_withdrawals.py --replay-dir otis-data --control-weight 2 otis
python replay/partial_cycles.py --replay-dir otis-data otis
```

With illustrative AC00 mass two, the 0.1.0 Linux x86-64 wheel matched the empirical-CDF calculation on 1,440 complete-panel scores and 429 partial-panel scores. The 19 absent slots returned `None`. In the equal-weight check, carrying a previous wind forward affected ten cycles. The largest absolute difference was 0.362914 knots.

For another extracted storm, replace `otis` with the shared prefix of `NAME_gefs.csv` and `NAME_gefs_partial.csv` in your directory. Both commands expect the same 31 named members, forecast winds on the 0–255 integer-knot grid and a common best-track observation per verifying time.
