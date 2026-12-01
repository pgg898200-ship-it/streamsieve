"""Run the frozen SciFact prefix comparison on BEIR's complete NFCorpus test split."""
import asyncio
from contextlib import closing
import csv
import hashlib
from io import TextIOWrapper
import json
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from zlib import crc32

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from benchmarks.scifact_prefix_v1 import measure_cases


def load_nfcorpus(archive, root):
    if hashlib.sha256(archive.read_bytes()).hexdigest() != "efe5be03f8c5b86a5870102d0599d227c8c6e2484328e68c6522560385671b0b":
        raise ValueError("unexpected NFCorpus archive hash")
    with ZipFile(archive) as data:
        with data.open("nfcorpus/qrels/test.tsv") as raw:
            test = {r["query-id"] for r in csv.DictReader(TextIOWrapper(raw), delimiter="\t")}
        with data.open("nfcorpus/queries.jsonl") as queries:
            cases = [{"id": row["_id"], "claim": row["text"]} for row in map(json.loads, queries)
                     if row["_id"] in test]
        if len(cases) != 323 or {r["id"] for r in cases} != test:
            raise ValueError("test split mismatch")
        paths = [root / "catalog.db", root / "archive.db"]
        with closing(sqlite3.connect(paths[0])) as catalog, closing(sqlite3.connect(paths[1])) as archive_db:
            for db in (catalog, archive_db):
                db.execute("CREATE VIRTUAL TABLE docs USING fts5(id UNINDEXED, title, body)")
            with data.open("nfcorpus/corpus.jsonl") as corpus:
                for row in map(json.loads, corpus):
                    key = row["_id"]
                    db = catalog if crc32(key.encode()) % 8 == 0 else archive_db
                    db.execute("INSERT INTO docs VALUES (?, ?, ?)", (key, row["title"], row["text"]))
            catalog.commit()
            archive_db.commit()
    return paths, cases


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        asyncio.run(measure_cases(*load_nfcorpus(Path(sys.argv[1]), Path(tmp))))
