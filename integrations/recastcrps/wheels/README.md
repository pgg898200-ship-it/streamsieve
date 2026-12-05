# CPython 3.12 Linux ARM64 wheel

This wheel contains RecastCRPS 0.1.0 built from the published [Space source archive](https://huggingface.co/spaces/pgg-engineering/recastcrps/resolve/8b5a3d11d5fc3671c1d471a014b386570d320eee/recastcrps-0.1.0.tar.gz). The archive SHA-256 is `a0f29d0159932c85d52613770db944708eedd513a63395e5169a78e15130d746`. The [wheel](recastcrps-0.1.0-cp312-cp312-manylinux_2_24_aarch64.manylinux_2_34_aarch64.whl) SHA-256 is `e91f237fce3bc0c0ff511360be7e890b20e0bf66ca67f4decc7db94db7639966`.

The standard GitHub-hosted Ubuntu 24.04 ARM64 job built for Armv8-A and used auditwheel 6.8.2. The wheel advertises manylinux_2_24_aarch64 and manylinux_2_34_aarch64. Runtime testing used Ubuntu 24.04. Install the downloaded wheel in a compatible CPython 3.12 virtual environment with

```sh
python -m pip install --only-binary=:all: ./recastcrps-0.1.0-cp312-cp312-manylinux_2_24_aarch64.manylinux_2_34_aarch64.whl
```

A clean binary-only install with disabled compiler paths passed nine Python tests. For 5,920 full-ensemble and single-withdrawal scores across 185 NOAA cycles, the maximum absolute difference from xskillscore was 2.84 × 10⁻¹⁴ knots. The five-method scoringrules comparison checked 4,864 revisions. Twenty thousand individual weighted update-and-score calls gave 376 ns p50, 424 ns p95 and 608 ns p99. Ordered Fenwick led on dynamic withdrawal extrema and sorted prefix led on static extrema. The Python measurements used this wheel; the three native comparator suites compiled the matching C++ header separately.

[Build workflow](https://github.com/pgg898200-ship-it/streamsieve/blob/4e7fac3e84ceac1ea63e36ceae36b1acf3e98120/.github/workflows/recastcrps-arm64-wheel.yml) · [Build and test log](https://github.com/pgg898200-ship-it/streamsieve/actions/runs/47539192540/job/145733386812) · [All comparator results](verification/)

## Adoption evidence · December 5, 2026

| Signal | Verified |
| --- | --- |
| Unique independent integrating repositories | 0 found cumulatively |
| Third-party reproductions, citations and integration requests | 0 found in each category |
| PGG-owned distribution and verification | Linux ARM64 wheel, two-storm comparison and benchmark runs |
| Parent repository stars / forks | 0 / 0 |
| Space likes / discussion threads | 0 / 0 |
| Downloads and bot traffic | No verified counts available |

Repository, commit and issue searches identified the publishing repository. External code matches were unrelated forecastCRPS identifiers, including Hyve’s ForecastCrpsConfig. Requirements and pyproject searches yielded no external dependency. Crossref and public web searches yielded no independent reference. The project-initiated download and ARM64 checks are recorded as owned activity.
