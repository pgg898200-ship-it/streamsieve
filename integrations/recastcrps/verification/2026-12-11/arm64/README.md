# GEFS forecast revisions on ARM64

On December 11, 2026, PGG repeated the December 10 x86-64 storm experiment on one pinned Neoverse-N2 core. The published script, three NOAA fixtures, dependency versions and scoring methods were identical across runs. Both used CPython 3.12. Each table entry is a median of seven whole-replay averages after warm-up. Setup is included. [Method and x86-64 results](../../../comparison/README.md#score-individual-gefs-revisions-or-completed-forecasts) · [Free public ARM64 verification job](https://github.com/pgg898200-ship-it/streamsieve/actions/runs/48809628508/job/150069221548)

| Forecast workflow | Method | x86-64 Xeon 8370C | ARM64 Neoverse-N2 |
| --- | --- | ---: | ---: |
| Each of 9,207 submissions, µs per update | RecastCRPS | 0.678 | 0.662 |
| | scoringrules Numba, immediate call | 25.680 | 17.063 |
| | scoringrules Numba, offline batch | 0.697 | 0.843 |
| Each of 297 completed forecasts, µs per cycle | RecastCRPS | 17.52 | 15.41 |
| | scoringrules Numba, immediate call | 30.07 | 19.70 |
| | scoringrules Numba, offline batch | 5.38 | 4.05 |

RecastCRPS handled immediate submissions about 26 times as fast as scoringrules with one Numba call per update on ARM64. When only the completed 31-member forecasts needed scores, the Numba batch was 3.8 times as fast as RecastCRPS. On the archived winds and observations, RecastCRPS matched the NumPy batch reference exactly for all 9,207 intermediate scores. The experiment uses observed forecast values and simulated within-cycle arrival order. [Raw timings for all five methods](storm_revisions.json) · [CPU details](lscpu.txt)

The runner installed the hash-checked 0.1.0 ARM64 wheel in a fresh environment with the compiler disabled during installation. Nine Python tests and the native pairwise oracle passed. Across three storms, xskillscore agreed within 10⁻¹⁰ knots on 10,528 complete-panel comparisons and 696 partial-panel comparisons. All 72 absent member slots returned `None`.

Three repetitions of all 17 native benchmark cases included the full comparator set. The histogram led when scoring once per 4,096 revisions. Rank scan led on large all-member withdrawals. Ordered Fenwick led on the dynamic extrema workloads, and sorted prefix led on static extrema. All eight synthetic Python comparisons completed (4,864 edits). A separate warm 20,000-call latency test of weighted updates and scores measured p50 of 376 ns and p99 of 576 ns. [Revisions](benchmark.csv) · [All-member withdrawals](attribution.csv) · [Extrema](extremes.csv) · [Python comparison](scoringrules_bench.json) · [Latency distribution](tail.json)
