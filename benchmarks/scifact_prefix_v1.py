"""Paired SQL-prefix experiment across two shard configurations and 300 queries."""
import asyncio
import csv
import random
import re
import sys
from contextlib import AsyncExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter_ns

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from benchmarks.scifact_defer_v1 import SQL, SQL_ALT, STOP, exhaustive, load, seal
from examples.prefix_probe import catalog_probe
from examples.sqlite_interrupt import sqlite_shard_pages
from rankfence import fuse_partitioned


async def fence(paths, catalog, archive, defer=False):
    async with AsyncExitStack() as stack:
        sources = []
        for path, queries in zip(paths, (catalog, archive)):
            sources.extend(await stack.enter_async_context(
                sqlite_shard_pages(path, queries, progress_ops=4096)))
        groups = ["catalog"] * len(catalog) + ["archive"] * len(archive)
        archive_started = False

        async def observed(reader):
            nonlocal archive_started
            archive_started = True
            async for page in reader:
                yield page

        sources[len(catalog):] = [observed(reader) for reader in sources[len(catalog):]]
        result = await fuse_partitioned(sources, groups, 1, defer_groups=["archive"] if defer else ())
        return list(result.ids), not archive_started


async def measure_cases(paths, claims):
    rng = random.Random(1130)
    cases = [(size, claim) for size in (1, 2) for claim in claims]
    rng.shuffle(cases)
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    writer.writerow(["archive_rankers", "claim", "order", "fallback", "depth", "skipped", "ms", "winner"])
    for size, claim in cases:
        words = set(re.findall("[a-z0-9]{3,}", claim["claim"].lower())) - STOP
        term = " OR ".join(f'"{word}"' for word in sorted(words))
        catalog = [(sql, (term,)) for sql in (SQL, SQL_ALT)]
        archive = catalog[:size]
        specs = [(path, sql) for path, qs in zip(paths, (catalog, archive)) for sql, _ in qs]
        expected = exhaustive(specs, term)
        arms = [(backend, d) for backend in ("fence", "seal") for d in (0, 1, 8)]
        arms.append(("deferred", 0))
        rng.shuffle(arms)
        for order, (backend, depth) in enumerate(arms):
            start = perf_counter_ns()
            first = await catalog_probe(paths[0], catalog, size, depth=depth) if depth else None
            skipped = first is not None
            if skipped:
                ids = [first]
            elif backend == "seal":
                ids, _ = await seal(specs, term)
            else:
                ids, skipped = await fence(paths, catalog, archive, defer=backend == "deferred")
            ms = (perf_counter_ns() - start) / 1e6
            if ids != expected:
                raise AssertionError((size, claim["id"], backend, depth, ids, expected))
            writer.writerow([size, claim["id"], order, backend, depth, int(skipped),
                             round(ms, 5), ids[0] if ids else ""])


async def measure(data, root):
    await measure_cases(*load(data, root))


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        asyncio.run(measure(Path(sys.argv[1]), Path(tmp)))
