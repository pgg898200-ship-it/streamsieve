# RecastCRPS on Linux ARM64 · December 3, 2026

A standard Ubuntu 24.04 ARM64 GitHub-hosted runner reported four Neoverse-N2 CPUs. The measurements used logical CPU 0, GCC 13.3.0, CPython 3.12.16 and the project's published benchmark drivers. The C++ kernel, Python extension and drivers matched the 0.1.0 release. The Python module was built from source on the runner.

All nine Python tests and the native correctness suite passed. The Lee and Milton replays checked 3,844 and 1,891 member updates against direct CRPS. The scoringrules comparison covered 4,864 revisions across four ensemble sizes and two weight regimes.

## Native medians

Times are nanoseconds per operation, rounded from the median of seven run averages. Each row gives the fastest measured alternative for the same operation.

| Operation and trace | RecastCRPS | Fastest alternative |
| --- | ---: | --- |
| Scalar score after each local revision, 4,096 members | 85.92 | Fenwick 194.53 |
| Scalar score after each global revision, 4,096 members | 89.03 | Fenwick 196.79 |
| Scalar score every 4,096 revisions | 39.05 | Histogram 5.46 |
| Minimum and maximum withdrawal after a revision, 4,096 members | 248.23 | Ordered Fenwick 200.35 |
| Minimum and maximum withdrawal on a static ensemble | 196.86 | Static prefix 49.24 |
| Minimum and maximum withdrawal on the tie-heavy dynamic trace | 151.96 | Ordered Fenwick 56.42 |
| All withdrawals, large ensemble | 202,306.95 | Rank scan 14,497.13 |

RecastCRPS led eight of the nine scalar revision scenarios. An alternative led each of the four withdrawal-extremes and four all-withdrawal scenarios. In particular, the 4,096-member dynamic extremes result reversed the ordering of the seven-run [November 23 x86-64 comparison](../../2026-11-23/extremes7.csv). The two runs differ in processor, toolchain and host, so they establish workload-specific outcomes without isolating the cause.

## Python latency and offline scoring

For 20,000 individual weighted update-and-score calls on 8,192 members, p50 was 368 ns, p95 was 448 ns and p99 was 624 ns. The empty timer bracket measured 64 ns at p50. On the prebuilt batch of eight equal-weight members, Numba scored each snapshot in 73.4 ns versus 326.3 ns for a Python RecastCRPS update and immediate score. Batch preparation and online setup are recorded separately.

[All scalar revision measurements](revision.csv) · [All-member withdrawal measurements](attribution.csv) · [Withdrawal-extremes measurements](extremes.csv) · [Python baselines](scoring.json) · [Latency and control distributions](tail.json) · [Workflow and job log](https://github.com/pgg898200-ship-it/streamsieve/actions/runs/47140206462/job/144373299569)

This is one PGG-run replication on a second architecture. Independent downstream reproductions and sustained performance across hosts remain open.
