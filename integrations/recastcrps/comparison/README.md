# Comparison with scoringrules 0.12.0

This benchmark asks how long a Python caller waits for a new empirical CRPS after replacing one member and changing the observation. Both libraries process the same deterministic revisions. Initial setup, steady-state loops, and complete offline batches are timed separately.

## Reproduce

Run from the project root in a Python 3.12 virtual environment with GCC or Clang and C++17 support.

```sh
python -m pip install .
python -m pip install 'scoringrules[numba]==0.12.0' 'numpy==2.3.5' 'scipy==1.17.0' 'numba==0.68.1' 'llvmlite==0.50.0' 'array-api-compat==1.16.0'
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1 python comparison/scoringrules_bench.py > results.json
```

The recorded run also used Linux `taskset -c 8` to pin the process to one available logical CPU. The script uses the released `scoringrules.crps_ensemble` API with the quantile decomposition estimator (`qd`), unsorted float64 arrays, and either default equal weights or explicit member weights. It warms each NumPy and Numba mode before timing. [scoringrules API](https://scoringrules.readthedocs.io/en/latest/generated/scoringrules.crps_ensemble.html)

## Workload and interpretation

- Forecasts are integer ticks drawn from a predeclared grid of 4,097 values, from −2,048 through 2,048. Observations may lie outside it. A fixed PRNG seed generates the initial ensemble, replacement slot, new value, positive integer weight (one or 1–8), and observation. Each timed online loop scores every replacement immediately.
- For RecastCRPS the setup timer includes grid construction and all initial member insertions. For the online scoringrules paths it includes allocating the necessary arrays from the same input lists. Raw times include Python argument handling and output collection for online scorers. Import, JIT compilation and input generation are excluded.
- The batched baseline scores all revised snapshots at once with one vectorized call. Its score time excludes constructing the snapshot matrix. Its preparation time is recorded separately. A batch of 2,048 snapshots for eight members represents offline bulk scoring. The larger workloads each have 128 snapshots.
- The table reports median wall-clock microseconds per revision across five trials. Each trial executes the five methods in a reproducibly shuffled order. CPU, runtime versions, score differences, setup times, and all five elapsed times in nanoseconds are in [results.json](results.json).

| Members | Weights | Recast online | NumPy online | Numba online | NumPy batch | Numba batch |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 8 | equal | 0.196 | 31.476 | 19.019 | 0.193 | 0.067 |
| 32 | equal | 0.210 | 23.287 | 12.733 | 0.557 | 0.297 |
| 512 | equal | 0.236 | 31.430 | 18.170 | 10.117 | 5.272 |
| 8192 | equal | 0.347 | 367.635 | 288.253 | 363.439 | 274.583 |
| 8 | 1–8 | 0.227 | 61.995 | 55.218 | 0.366 | 0.399 |
| 32 | 1–8 | 0.372 | 77.232 | 69.283 | 2.140 | 1.962 |
| 512 | 1–8 | 0.278 | 73.812 | 64.189 | 18.077 | 12.498 |
| 8192 | 1–8 | 0.361 | 448.351 | 435.144 | 604.270 | 494.638 |

At 8,192 weighted members, RecastCRPS setup took 1.395 ms and online scoringrules with Numba took 0.635 ms to prepare its arrays. A prebuilt offline batch of eight-member equal-weight ensembles scored faster with Numba at 0.067 µs per snapshot.

Across 4,864 revisions, all equal-weight scores agreed with the float64 NumPy batch reference exactly. For weighted ensembles, the largest absolute difference was 1.84 × 10⁻¹⁰ tick, with signed relative differences from −2.20 × 10⁻¹³ to +1.53 × 10⁻¹³. The project tests separately check the pairwise CRPS definition using arbitrary-precision rational arithmetic.

Measurements are warm process timings on one shared Linux host using one logical CPU of an AMD EPYC 9V74. This protocol measures tick-valued forecast revisions on a declared support. Continuous coordinates, fair estimators, weighted scores targeting specific outcomes, GPU workloads, and distributed network latency require separate measurements.

## Tail of individual calls

After 5,000 warm-up edits, a separate trace timed 20,000 individual Python update-and-score calls on 8,192 members with weights 1–8. The timer starts after unpacking the revision and stops when the score returns. A matching empty block measured timer overhead between alternating 500-record blocks. Unadjusted nearest-rank measurements were **211 ns p50, 301 ns p95, and 361 ns p99**. The empty bracket measured 50, 50, and 51 ns respectively. The longest timed call was 45,417 ns.

Run `python comparison/tail.py` with the locally built package. [tail.json](tail.json) records both duration histograms, affinity, source digests, timer resolution, and Python version. These are in-process call latencies on one pinned CPU. The main table reports medians of whole-workload means.


## Score individual GEFS revisions or completed forecasts

PGG replayed the complete 31-member Lee, Milton and Beryl wind forecasts on December 10, 2026. For each of 32 storm and verifying-time pairs, the first complete cycle initializes the ensemble. The 297 subsequent complete cycles supply 9,207 member submissions, including unchanged values. The archive supplies forecast snapshots. Within-cycle member arrival order is simulated using the CSV column order. Partial cycles are excluded from this timing comparison.

| Method | Every member, score loop (µs/update) | Every member, including setup (µs/update) | Completed snapshots, including setup (µs/cycle) |
| --- | ---: | ---: | ---: |
| RecastCRPS | 0.279 | 0.678 | 17.517 |
| scoringrules NumPy, one call per score | 45.494 | 45.506 | 48.399 |
| scoringrules Numba, one call per score | 25.667 | 25.680 | 30.070 |
| scoringrules NumPy, batch | 0.656 | 1.176 | 8.367 |
| scoringrules Numba, batch | 0.273 | 0.697 | 5.380 |

The middle column includes RecastCRPS initialization on the comparison suite’s 4,097-value support, or construction of the intermediate forecast matrices for the batch methods. The final column starts from the same Python lists of complete snapshots for all methods and includes setup, conversions and scoring. Batches contain only cycles for the same verifying time. These are medians of seven whole-replay averages on one pinned Intel Xeon Platinum 8370C core, following one warm-up per method. Disk I/O and compilation are excluded. No individual request percentile is inferred from the averages.

All five methods agreed on every checked score to an absolute tolerance of 10⁻¹⁰ knots. For every-member scoring, RecastCRPS matched the NumPy batch reference exactly on this trace. The [raw times and runtime versions](storm_revisions.json) include each repetition. To repeat on Linux, install the dependencies listed above, then run the following from the RecastCRPS directory.

```sh
cpu=$(python -c 'import os; print(min(os.sched_getaffinity(0)))')
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1 taskset -c "$cpu" python comparison/storm_revisions.py
```

The [ARM64 repetition](../verification/2026-12-11/arm64/README.md) compares the same updates and completed forecasts across two CPU architectures.

## Score an extracted storm

Pass a directory containing complete-panel files named `NAME_gefs.csv` and the storm names to benchmark. For Hurricane Otis, [extract the NOAA cycles](../replay/README.md#replay-hurricane-otis-from-noaa-forecast-files) into `otis-data`, then run from the RecastCRPS directory with the dependencies above.

```sh
cpu=$(python -c 'import os; print(min(os.sched_getaffinity(0)))')
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1 taskset -c "$cpu" python comparison/storm_revisions.py --replay-dir otis-data otis
```

The five verifying times each use their first complete cycle for initialization. The remaining 40 complete cycles yield 1,240 single-member revisions in slot order. Partial cycles are excluded from this timing comparison. On one Xeon Platinum 8573C core, RecastCRPS took 0.709 µs per revision including setup. The fastest scoringrules configuration for the same outputs, a Numba batch built from the edits, took 0.929 µs per revision. When scoring only completed cycles, the Numba batch took 6.23 µs per cycle and RecastCRPS took 17.84 µs. These are medians of seven whole-replay averages after warm-up. [All five methods and raw timings](otis_revisions.json)
