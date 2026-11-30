"""Certify an exact winner from bounded catalog SELECTs on an immutable snapshot."""
from rankfence import PartitionFence
from .sqlite_interrupt import sqlite_shard_pages


async def catalog_probe(path, queries, archive_rankers, *, depth=8):
    """Return a certified top-one ID or None to run the caller's full coordinator.

    Every ranker has unit weight, c=60, stable unique string IDs and ascending
    ID tie order. The archive owns disjoint documents. Pass complete SELECTs
    with a deterministic ORDER BY and no trailing semicolon or LIMIT.
    """
    queries = tuple(queries)
    if not queries or type(archive_rankers) is not int or archive_rankers < 1:
        raise ValueError("supply catalog queries and a positive archive ranker count")
    if type(depth) is not int or depth < 1:
        raise ValueError("depth must be a positive integer")
    # Without an archive ID floor a score tie with an unseen ID cannot settle.
    if archive_rankers >= len(queries):
        return None
    fence = PartitionFence(["catalog"] * len(queries) + ["archive"] * archive_rankers, k=1)
    limited = [(sql + f" LIMIT {depth}", params) for sql, params in queries]
    async with sqlite_shard_pages(path, limited, width=depth, progress_ops=4096) as pages:
        for i, reader in enumerate(pages):
            page = await anext(reader)
            # A full limited result may have an unseen suffix in the original query.
            fence.push(i, page.ids, done=len(page.ids) < depth)
    answer = fence.ordered()
    return answer[0] if answer else None
