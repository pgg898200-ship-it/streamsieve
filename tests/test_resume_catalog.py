import asyncio
from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from threading import Event
import unittest
from unittest.mock import patch

from examples.range_top1 import sqlite_first


class ResumedCatalog(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.paths = [Path(directory.name) / name for name in ("catalog", "archive")]
        for path in self.paths:
            with closing(sqlite3.connect(path)) as db:
                db.execute("CREATE TABLE hits(id TEXT, a INTEGER, b INTEGER)")
                db.commit()
        self.queries = [(f"SELECT id FROM hits ORDER BY {column}, id", ()) for column in ("a", "b")]

    def insert(self, shard, rows):
        with closing(sqlite3.connect(self.paths[shard])) as db:
            db.executemany("INSERT INTO hits VALUES (?,?,?)", rows)
            db.commit()

    async def test_shortcut_never_connects_to_archive(self):
        self.insert(0, [("b", 1, 1)])
        self.paths[1].unlink()
        self.assertEqual(await sqlite_first(self.paths, self.queries, archive_floor="z",
                                            reuse_catalog=True), (["b"], True))

    async def test_split_heads_reuse_each_query_exactly_once(self):
        # Opposite rankings produce an exact tie between the endpoints.
        self.insert(0, [(f"a{i:02}", i, 39-i) for i in range(40)])
        self.insert(1, [("z", 1, 1), ("zz", 2, 0)])
        trace = []
        connect = sqlite3.connect
        def traced(database, **kwargs):
            db = connect(database, **kwargs)
            db.set_trace_callback(lambda sql: trace.append((database, sql)))
            return db
        with patch("examples.sqlite_interrupt.sqlite3.connect", side_effect=traced):
            result = await sqlite_first(self.paths, self.queries, archive_floor="z", reuse_catalog=True)
        self.assertEqual(result, (["z"], False))
        self.assertEqual(len([sql for uri, sql in trace if "catalog?" in uri]), 2)
        self.assertEqual(len([sql for uri, sql in trace if "archive?" in uri]), 2)
        self.assertEqual(await sqlite_first(self.paths, self.queries, probe=False), result)

    async def test_winner_in_prefetched_page_survives_fallback(self):
        self.insert(0, [("a", 1, 40), ("b", 40, 1), ("x", 2, 2)]
                    + [(f"p{i}", i, i) for i in range(3, 40)])
        result = await sqlite_first(self.paths, self.queries, archive_floor="z", reuse_catalog=True)
        self.assertEqual(result, (["x"], False))

    async def test_empty_prefetched_pages_are_final(self):
        self.insert(1, [("z", 0, 0)])
        self.assertEqual(await sqlite_first(self.paths, self.queries, archive_floor="z",
                                            reuse_catalog=True), (["z"], False))

    async def test_cancellation_during_probe_closes_all_connections(self):
        started = Event()
        closed = []
        class Traced(sqlite3.Connection):
            def close(self):
                super().close()
                closed.append(1)
        connect = sqlite3.connect
        def traced(database, **kwargs):
            db = connect(database, factory=Traced, **kwargs)
            db.set_trace_callback(lambda _: started.set())
            return db
        sql = """WITH RECURSIVE nums(n) AS (VALUES(0) UNION ALL SELECT n+1 FROM nums
                 WHERE n<100000000) SELECT CAST(sum(n) AS TEXT) FROM nums"""
        with patch("examples.sqlite_interrupt.sqlite3.connect", side_effect=traced):
            task = asyncio.create_task(sqlite_first(self.paths, [(sql, ())], archive_floor="z",
                                                     reuse_catalog=True))
            try:
                self.assertTrue(await asyncio.to_thread(started.wait, 2))
            finally:
                task.cancel()
                with self.assertRaises(asyncio.CancelledError):
                    await asyncio.wait_for(task, timeout=2)
        self.assertEqual(closed, [1])
