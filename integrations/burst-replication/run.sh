#!/bin/sh
# Capture the run on the operator's machine. Pass an optional local SciFact archive.
set -eu
out=${1:?usage: sh run.sh NEW_OUTPUT_DIRECTORY [SCIFACT_ARCHIVE]}
mkdir "$out"
out=$(cd "$out" && pwd)
archive=${2:-"$out/scifact.tar.gz"}
if [ "$#" -lt 2 ]; then
    curl -fsSL https://scifact.s3-us-west-2.amazonaws.com/release/latest/data.tar.gz -o "$archive"
fi
archive=$(cd "$(dirname "$archive")" && pwd)/$(basename "$archive")
cd "$(dirname "$0")/../.."
{
    git rev-parse HEAD
    git status --porcelain --untracked-files=no
    python3 -c 'import platform,sqlite3,os; print(platform.platform(),platform.python_version(),sqlite3.sqlite_version,os.cpu_count())'
    date -u '+%Y-%m-%dT%H:%M:%SZ'
} > "$out/environment.txt"
python3 benchmarks/scifact_burst_v1.py "$archive" > "$out/observations.tsv"
python3 benchmarks/compare_burst_runs.py "$out/observations.tsv" > "$out/summary.txt"
cat "$out/summary.txt"
