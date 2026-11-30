# An eight-row probe before opening a disjoint search shard

November 30, 2026. Two catalog rankers and one archive ranker searched hash-partitioned SciFact documents with SQLite FTS5. Reading up to eight rows from each catalog ranking certified the exact top result on **300 of 300 claims**. A one-row probe settled 191. The existing deferred-start coordinator also avoided all archive reads, with a higher observed p95. With two archive rankers, the new adapter bypassed its probe on every claim.

## Use the probe

The [adapter](../examples/prefix_probe.py) uses the released RankFence 0.1.0 PartitionFence. Copy it and [sqlite_interrupt.py](../examples/sqlite_interrupt.py) into the same package. The archive can be a separate service. It receives no request until the caller runs its fallback.

```python
from examples.prefix_probe import catalog_probe

first = await catalog_probe(catalog_db, [(title_sql, (term,)), (body_sql, (term,))],
                            archive_rankers=1, depth=8)
if first is not None:
    return [first]
return await run_full_query()  # Your RankFence or RankSeal coordinator
```

Each catalog SELECT returns unique string IDs in deterministic rank order, accepts an appended LIMIT, and shares an immutable snapshot with the fallback. All rankers contribute unit weight with RRF constant 60, ties sort by ascending ID, and catalog and archive IDs are disjoint. Use the actual number of active archive rankers. If weights differ, this helper's contract does not apply. In a RankPatch pipeline pin the generation or restart the whole query when rankings change. An error or timeout propagates. Only a short result proves exhaustion. A full eight-row page leaves all possible remaining ranks in the proof.

The archive's unseen winner can score at most its number of rankers divided by 61. PartitionFence checks this bound and every unfinished catalog competitor. For example, catalog prefixes [a,b] and [b,a] can settle their tie by ID even though their first results differ. The adapter uses no archive ID floor. If the archive has at least as many rankers as the catalog, the catalog cannot strictly exceed that initial archive bound, so the adapter bypasses the SQL probe. A caller with trusted ID bounds has a [separate option for equal-mass shards](scifact-range-v1.md).

## Results

Each cell gives median / p95 response time in milliseconds. Both layouts have the same 670 catalog and 4,513 archive documents. Adding a second archive ranker changes the ranking objective. Compare latency within a column.

| Coordinator and catalog read | Two catalog + one archive | Archive skips | Two catalog + two archive | Archive skips |
|---|---:|---:|---:|---:|
| RankFence eager | 3.61 / 6.17 | 0 | 10.00 / 20.58 | 0 |
| RankFence deferred, full SQL cursors | 2.59 / 3.99 | 300 | 11.81 / 21.98 | 0 |
| RankFence, LIMIT 1 | 2.03 / 7.00 | 191 | 9.99 / 20.68 | 0 |
| RankFence, LIMIT 8 | 1.76 / 2.74 | 300 | 10.32 / 20.92 | 0 |
| Shard-local RankSeal | 2.34 / 4.38 | 0 | 9.22 / 16.64 | 0 |
| RankSeal fallback, shared LIMIT 1 probe | 1.99 / 5.68 | 191 | 9.05 / 17.61 | 0 |
| RankSeal fallback, shared LIMIT 8 probe | 1.76 / 2.67 | 300 | 9.22 / 17.31 | 0 |

All 4,200 answers matched exhaustive rational RRF. In the one-archive-ranker layout, the LIMIT 8 path ran identical code with either coordinator because it never reached fallback. The measured p95 difference versus deferred RankFence was −1.25 ms (95% paired percentile bootstrap interval −1.70 to −0.92 ms, 3,000 resamples of 300 claims, random seed 1130). The improvement here comes from running bounded SQL while using the existing proof. It establishes no exclusive coordinator advantage. LIMIT 1 made tail latency worse than eager fusion. The equal-ranker layout gave no skip opportunity, and shard-local RankSeal had the lowest p95 there.

Run from this checkout with Python 3.10+ and SQLite FTS5. The [runner](../benchmarks/scifact_prefix_v1.py) checks the archive hash. It measures SQL execution, worker and connection startup, any restart, fusion and cleanup. Each shuffled case runs the exhaustive reference first, warming the filesystem cache, then each of seven methods once in random order. The client issues one query at a time. Results are first-party, on x86-64, Python 3.12.14 and SQLite 3.53.1. The p95 is the 285th of 300 ordered response times. Generalization to cold caches, vectors, networked backends and a new dataset remains open.

```sh
curl -fL https://scifact.s3-us-west-2.amazonaws.com/release/latest/data.tar.gz -o scifact.tar.gz
python benchmarks/scifact_prefix_v1.py scifact.tar.gz > local.tsv
python -m unittest discover -q
```

[Raw per-query observations](scifact-prefix-v1.tsv) · [Adapter tests](../tests/test_prefix_probe.py) · [SciFact dataset](https://github.com/allenai/scifact) · [Report an independently owned reproduction, including losses](https://github.com/pgg898200-ship-it/streamsieve/issues/5)

## Adoption evidence checked November 30, 2026

| Owner and public source | Observation and attribution |
|---|---|
| [GitHub repository search](https://api.github.com/search/repositories?q=rankfence), [external commits](https://api.github.com/search/commits?q=rankfence+-user:pgg898200-ship-it), [field reports](https://github.com/pgg898200-ship-it/streamsieve/issues/5), [PR #8](https://github.com/pgg898200-ship-it/streamsieve/pull/8) | Zero repository-name or external-commit matches, zero public forks or field-report comments. Both relevant PRs (#8 and #11) were by PGG. PR #8 was merged into the v0.1.0 branch. Its change since yesterday affected README and the progressive file-search example. The release files matched the previous commit. |
| [GitHub code](https://github.com/search?q=%22rankfence_analyze%22&type=code), [grep.app](https://grep.app/api/search?q=rankfence), [PyPI](https://pypi.org/pypi/rankfence/json), [FileForce/files](https://github.com/FileForce/files/issues/4), [Crossref](https://api.crossref.org/works?query.bibliographic=RankFence%20reciprocal%20rank%20fusion&rows=5) | Connected GitHub default-branch code queries for the MCP tool and Python import returned no results. grep.app matched only an unrelated rudzen/ChessLib identifier. PyPI returned 404. The FileForce thread had zero comments. The five Crossref candidates concerned other work. No independently attributable dependency, research citation, replication or integration request verified. Public indexing is incomplete. |
| [InnerVault](https://innervault.aetherai.pro/library/r/mcp-site-chatgpt-tancurl3-rankfence-tools-pgg-rankfence/), [LightNow](https://lightnow.ai/servers/site.chatgpt.tancurl3.rankfence-tools-pgg/rankfence), [AI Models Info](https://ai.tn/mcp/site-chatgpt-tancurl3-rankfence-tools-pgg--rankfence), [The World of AI](https://theworldofai.org/mcp/site-chatgpt-tancurl3-rankfence-tools-pgg-rankfence/) | Verified the InnerVault detail page, endpoint and explicit official-registry attribution. InnerVault says it has not reviewed the product. The other listings surfaced in search. All are directory evidence. |
| [MCPub](https://mcpub.dev/mcp), [official registry](https://registry.modelcontextprotocol.io/v0.1/servers/site.chatgpt.tancurl3.rankfence-tools-pgg%2Frankfence/versions/latest), [manifest](https://rankfence-tools-pgg.tancurl3.chatgpt.site/.well-known/mcp.json) | Archive search 1, live search 0. Registry and manifest agreed on Streamable HTTP and the RPC URL. A first-party tie replay returned a after reading 4/4, matching exhaustive fusion. |
| [MCP Bridge, stormlive-ai](https://github.com/stormlive-ai/mcp-bridge-docs/issues), [mcp.tc](https://mcp.tc/s/IcqHr6iuDFW5EY1D), [AgentNDX](https://agentndx-production.up.railway.app/api/services?q=RankFence), [MCP.Directory](https://mcp.directory/submit), [MCP Harbor](https://ai.mcpharbor.dev/submit) | Zero RankFence matches among 28 Bridge items. mcp.tc pending human review. AgentNDX search zero. MCP.Directory documents GitHub-repo-level intake and automatic metadata extraction. The shared repository root describes other software and direct form access returned 403. MCP Harbor timed out before intake. No duplicate submissions or external PRs sent. |
| [Hugging Face, pgg-engineering](https://huggingface.co/spaces/pgg-engineering/rankfence/tree/main) | RUNNING at f5313a063ce1a90e2f1286eb1ad05bafc15c37e7, demo served, zero discussions. Checked the published wheel and workbench file listing. No authorized free upload route available. |

Verified independent downstream repositories **0/158**, change **0**. Independent target-workload replication and defensibility remain unverified.
