"""Measure warm single-query latency for eager, restarted and resumed SQLite cursors."""
import asyncio
from contextlib import closing
import csv
from pathlib import Path
import random
import re
import sqlite3
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from benchmarks.scifact_defer_v1 import SQL, SQL_ALT, STOP, exhaustive, load, seal
from benchmarks.scifact_range_v1 import range_paths
from examples.range_top1 import sqlite_first, certified_first, probe_catalog, probe_possible


async def measure(archive, root):
    hashed, claims = load(archive, root)
    layouts = {"hash": hashed, "range": range_paths(archive, root)}
    floors = {}
    for name, paths in layouts.items():
        values = []
        for path in paths:
            with closing(sqlite3.connect(path)) as db:
                values.append(db.execute("SELECT min(id COLLATE BINARY) FROM docs").fetchone()[0])
        floors[name] = values
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    writer.writerow(["layout", "claim", "order", "method", "ms", "skipped", "winner"])
    cases = [(name, claim) for name in layouts for claim in claims]
    rng = random.Random(1128)
    rng.shuffle(cases)
    for name, claim in cases:
        paths = layouts[name]
        catalog_min, archive_min = floors[name]
        tokens = set(re.findall("[a-z0-9]{3,}", claim["claim"].lower())) - STOP
        term = " OR ".join(f'"{token}"' for token in sorted(tokens))
        queries = [(sql, (term,)) for sql in (SQL, SQL_ALT)]
        specs = [(path, sql) for path in paths for sql, _ in queries]
        expected = exhaustive(specs, term)
        methods = ["eager", "restart", "resume", "seal", "seal_probe"]
        rng.shuffle(methods)
        for order, method in enumerate(methods):
            start = perf_counter_ns()
            skipped = False
            if method.startswith("seal"):
                first = None
                if method == "seal_probe" and probe_possible(catalog_min, archive_min):
                    heads = await probe_catalog(paths[0], queries)
                    first = certified_first([(doc, 1) for doc in heads], [(len(heads), archive_min)])
                if first is None:
                    ids, _ = await seal(specs, term)
                else:
                    ids, skipped = [first], True
            else:
                ids, skipped = await sqlite_first(paths, queries, catalog_floor=catalog_min,
                                                  archive_floor=archive_min, probe=method != "eager",
                                                  reuse_catalog=method == "resume")
            elapsed = (perf_counter_ns() - start) / 1e6
            if ids != expected:
                raise AssertionError((name, claim["id"], method, ids, expected))
            writer.writerow([name, claim["id"], order, method, round(elapsed, 5), int(skipped),
                             ids[0] if ids else ""])


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        asyncio.run(measure(Path(sys.argv[1]), Path(tmp)))
