# ARM64 repeat · December 4, 2026

A second GitHub-hosted Ubuntu 24.04 ARM64 job ran the December 3 workflow at the same commit. Both jobs reported Neoverse-N2, GCC 13.3.0 and CPython 3.12.16. The source hashes, benchmark options and Python dependency versions matched. Each native median uses seven repetitions pinned to one logical CPU. These two PGG runs measure repeatability on one runner class.

| Workload | December 3 RecastCRPS / comparator (ns) | December 4 RecastCRPS / comparator (ns) | Comparator |
| --- | ---: | ---: | --- |
| Scalar CRPS on each local revision, 4,096 members | 85.92 / 194.53 | 85.98 / 194.29 | Fenwick |
| Scalar CRPS every 4,096 revisions | 39.05 / 5.46 | 39.08 / 4.97 | Histogram |
| Both withdrawal extrema on each revision, 4,096 members | 248.23 / 200.35 | 243.41 / 200.12 | Ordered Fenwick |
| Both withdrawal extrema, static ensemble | 196.86 / 49.24 | 196.84 / 49.74 | Static prefix |
| All withdrawals, large ensemble | 202,306.95 / 14,497.13 | 202,187.74 / 14,486.15 | Rank scan |

The fastest implementation matched in all 17 native scenarios across the two dates. RecastCRPS led eight of nine scalar-revision scenarios. A comparator led each of the four extrema scenarios and each of the four all-member withdrawal scenarios. These comparisons concern compute time for the specified operations. The release's x86-64 dynamic-extrema result had a different ordering.

The second run passed the native oracle tests, nine Python tests, 5,735 historical member updates and the five-method scoringrules comparison across 4,864 revisions. The individual-call Python trace on 8,192 weighted members measured 368 ns p50, 424 ns p95 and 600 ns p99 across 20,000 calls. The eight-member equal-weight Numba batch averaged 71.8 ns per snapshot at the median trial versus 312.7 ns for an immediate RecastCRPS update and score.

[Scalar revisions](revision.csv) · [All withdrawals](attribution.csv) · [Withdrawal extrema](extremes.csv) · [Python comparisons](scoring.json) · [Latency and timer control](tail.json) · [December 3 results](../../2026-12-03/arm64/README.md) · [December 4 job](https://github.com/pgg898200-ship-it/streamsieve/actions/runs/47140206462/job/145159060703)

## Adoption evidence on December 4

| Signal | Verified |
| --- | --- |
| Unique independent integrating repositories | 0 found cumulatively |
| Independent reproductions / citations / integration requests | 0 found in each category |
| PGG-owned activity | Two native ARM64 verification jobs; examples and own checks tracked separately |
| Parent repository stars / forks | 0 / 0 |
| Space likes / discussion threads | 0 / 0 |
| Downloads / bot traffic | No verified counts available |

GitHub repository, commit and issue searches identified owner activity. Requirements and pyproject searches found no external dependency. A new [Hyve code match](https://github.com/ecmwf/hyve/blob/b13a93ca8fe5c77a328b71938fc7d1d3eabec0d6/src/hyve/tools/forecast_crps/config.py) is the substring in Hyve's own ForecastCrpsConfig class. Its corresponding tests import that class from Hyve. The other external code matches were also substrings. Crossref and public web search found no independent reference.
