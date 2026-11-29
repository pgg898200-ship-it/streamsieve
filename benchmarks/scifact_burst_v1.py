"""Time four simultaneous queries from shared batch arrival through worker cleanup."""
import asyncio
import csv
from pathlib import Path
import random
import re
import sqlite3
import sys
from contextlib import closing
from tempfile import TemporaryDirectory
from time import perf_counter_ns

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from benchmarks.scifact_defer_v1 import SQL, SQL_ALT, STOP, exhaustive, load, seal
from benchmarks.scifact_range_v1 import range_paths
from examples.range_top1 import certified_first, probe_catalog, probe_possible, sqlite_first


async def query(method, paths, floors, specs, term, arrival):
    queries = [(sql, (term,)) for sql in (SQL, SQL_ALT)]
    skipped = False
    if method == "seal_probe":
        first = None
        if probe_possible(*floors):
            heads = await probe_catalog(paths[0], queries)
            first = certified_first([(doc, 1) for doc in heads], [(len(heads), floors[1])])
        if first is None:
            ids, _ = await seal(specs, term)
        else:
            ids, skipped = [first], True
    else:
        ids, skipped = await sqlite_first(paths, queries, catalog_floor=floors[0],
                                          archive_floor=floors[1], probe=method != "eager",
                                          reuse_catalog=method == "resume")
    return ids, skipped, (perf_counter_ns() - arrival) / 1e6


async def measure(archive, root):
    hashed, claims = load(archive, root)
    layouts = {"hash": hashed, "range": range_paths(archive, root)}
    rng = random.Random(1129)
    rng.shuffle(claims)
    batches = [(name, i) for name in layouts for i in range(0, len(claims), 4)]
    rng.shuffle(batches)
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    writer.writerow(["layout", "batch", "claim", "method", "order", "ms", "skipped", "winner"])
    for layout, i in batches:
        paths = layouts[layout]
        floors = []
        for path in paths:
            with closing(sqlite3.connect(path)) as db:
                floors.append(db.execute("SELECT min(id COLLATE BINARY) FROM docs").fetchone()[0])
        specs = [(path, sql) for path in paths for sql in (SQL, SQL_ALT)]
        jobs = []
        for claim in claims[i:i + 4]:
            words = set(re.findall("[a-z0-9]{3,}", claim["claim"].lower())) - STOP
            term = " OR ".join(f'"{word}"' for word in sorted(words))
            jobs.append((claim["id"], term, exhaustive(specs, term)))
        methods = ["eager", "restart", "resume", "seal_probe"]
        rng.shuffle(methods)
        for order, method in enumerate(methods):
            arrival = perf_counter_ns()
            answers = await asyncio.gather(*(query(method, paths, floors, specs, term, arrival)
                                             for _, term, _ in jobs))
            for (claim_id, _, expected), (ids, skipped, ms) in zip(jobs, answers):
                if ids != expected:
                    raise AssertionError((layout, claim_id, method, ids, expected))
                writer.writerow([layout, i // 4, claim_id, method, order, round(ms, 5),
                                 int(skipped), ids[0] if ids else ""])


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        asyncio.run(measure(Path(sys.argv[1]), Path(tmp)))
