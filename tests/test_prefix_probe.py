from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest

from examples.prefix_probe import catalog_probe


class PrefixProbe(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "catalog.db"
        self.queries = [("SELECT id FROM ranks WHERE source=? ORDER BY position", (i,))
                        for i in range(2)]

    def build(self, rankings):
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("CREATE TABLE ranks(source INTEGER, position INTEGER, id TEXT)")
            db.executemany("INSERT INTO ranks VALUES (?, ?, ?)",
                           ((i, j, key) for i, ranking in enumerate(rankings)
                            for j, key in enumerate(ranking)))
            db.commit()

    async def test_disagreeing_heads_settle_on_second_row(self):
        self.build([["a", "b", "c"], ["b", "a", "c"]])
        self.assertIsNone(await catalog_probe(self.path, self.queries, 1, depth=1))
        self.assertEqual(await catalog_probe(self.path, self.queries, 1, depth=2), "a")

    async def test_full_limit_keeps_unseen_suffix_open(self):
        self.build([["a", "x", "b"], ["b", "x", "a"]])
        self.assertIsNone(await catalog_probe(self.path, self.queries, 1, depth=2))
        self.assertEqual(await catalog_probe(self.path, self.queries, 1, depth=3), "a")

    async def test_short_source_and_empty_catalog(self):
        self.build([[], []])
        self.assertIsNone(await catalog_probe(self.path, self.queries, 1))

    async def test_bypass_opens_no_database(self):
        self.assertIsNone(await catalog_probe(self.path, self.queries, 2))
        self.assertFalse(self.path.exists())

    async def test_query_failure_propagates(self):
        with self.assertRaises(sqlite3.OperationalError):
            await catalog_probe(self.path, self.queries, 1)
