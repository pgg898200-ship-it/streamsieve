# Should a retrieval coordinator keep its catalog cursors open?

November 28, 2026. On 300 SciFact queries, keeping SQLite cursors open saved repeat catalog SELECTs on the 100 queries that needed the archive. Opening full catalog queries also made the 200 successful shortcuts slower. The existing LIMIT 1 probe remains the default. This experiment gives callers an opt-in alternative and publishes the per-query cost of both policies.

## Query latency

Each layout contains the same 5,183 documents, split into a 670-document catalog and a 4,513-document archive. Each shard evaluates the same two BM25 rankers. The range layout assigns the lexicographically smallest IDs to the catalog. The hash layout uses CRC32 placement. Shard-local statistics and hence the retrieval task can differ between layouts. Compare methods within each layout.

| Method | Range median | Range p95 | Range archives skipped | Hash median | Hash p95 | Hash archives skipped |
|---|---:|---:|---:|---:|---:|---:|
| RankFence eager | 9.10 ms | 17.33 ms | 0/300 | 9.69 ms | 19.76 ms | 0/300 |
| RankFence LIMIT 1, restart on fallback | 1.87 ms | 17.50 ms | 200/300 | 9.97 ms | 18.81 ms | 0/300 |
| RankFence first page, resume on fallback | 2.95 ms | 18.19 ms | 200/300 | 9.94 ms | 19.15 ms | 0/300 |
| RankSeal shard-local merge | 9.42 ms | 16.51 ms | 0/300 | 9.12 ms | 16.61 ms | 0/300 |
| RankSeal with the same LIMIT 1 probe | 1.85 ms | 15.64 ms | 200/300 | 9.17 ms | 15.95 ms | 0/300 |

For the 100 inconclusive range probes, resuming reduced median latency from 13.60 to 13.05 ms and p95 from 21.12 to 20.49 ms. For the 200 successful probes, median latency rose from 1.57 to 2.44 ms. The overall range p95 difference (resume minus restart) was +0.69 ms. A 4,000-sample paired bootstrap over claims gave a 95% percentile interval of −0.72 to +1.67 ms. This interval captures query sampling on the measured host. It cannot measure host-to-host variation. The identical hash metadata check bypassed probing on every query. Differences between equivalent hash paths show run variation.

All 3,000 timed winners matched exhaustive rational RRF, with ties resolved by ascending document ID. The oracle ran before each layout/query case, warming the local cache. One client issued 300 distinct queries once per method and layout. Case order and method order were shuffled with seed 1128. Timing includes worker and connection startup, SQL, coordination and cleanup. Index construction, metadata collection, oracle evaluation and TSV output are outside the timer. The RankFence worker uses 16-ID pages and checks cancellation every 4,096 SQLite VM instructions. RankSeal uses its shard-local exact-score merge and gets the same index bounds. Median is the middle-pair mean and p95 the 285th sorted observation. These are first-party measurements on x86-64, Python 3.12.14 and SQLite 3.53.1. Production network and queueing latency remain unmeasured.

## Use and reproduce

The [SQLite adapter](../examples/range_top1.py) accepts the released Python interface. Set the flag when retaining a reader is desirable. On an inconclusive probe the coordinator consumes the entire buffered page and continues from that cursor. On a conclusive probe it closes the catalog readers and never opens the archive.

```python
ids, archive_skipped = await sqlite_first(
    [catalog_db, archive_db], queries,
    catalog_floor=catalog_min_id, archive_floor=archive_min_id,
    reuse_catalog=True,
)
```

This top-one shortcut requires stable, disjoint ownership, duplicate-free ranked inputs and trusted ID bounds for the exact snapshot being queried. The shortcut returns a winner and skip flag. For changing rankings processed with RankPatch, refresh the rankings and bounds together after each generation change. RankSeal can apply the same proof to its flat weighted inputs. The benchmark uses equal weights. [Proof and adapter contract](scifact-range-v1.md)

Run from this checkout with Python 3.10+ and SQLite FTS5. The runner checks the SciFact archive SHA-256. The comparison checks every winner and skip decision against the published run before printing local latency.

```sh
curl -fL https://scifact.s3-us-west-2.amazonaws.com/release/latest/data.tar.gz -o scifact.tar.gz
python benchmarks/scifact_resume_v1.py scifact.tar.gz > local.tsv
python benchmarks/compare_resume_runs.py local.tsv
python -m unittest discover -q
```

[Runner](../benchmarks/scifact_resume_v1.py) · [All 3,000 observations](scifact-resume-v1.tsv) · [Comparison script](../benchmarks/compare_resume_runs.py) · [Cursor and cancellation tests](../tests/test_resume_catalog.py) · [SciFact](https://github.com/allenai/scifact). Raw TSV SHA-256 is `f5a1edf9eb532407988372a143a337683cdb13f40a785f8808a2b9c46da34d72`. An independent reproduction can be recorded with its operator, revision, host, raw observations and losing cases in the [field-report thread](https://github.com/pgg898200-ship-it/streamsieve/issues/5).

## Integration and adoption evidence, November 28, 2026

| Owner and source | Evidence observed | Attribution |
|---|---|---|
| PGG and [Promptfoo](https://www.promptfoo.dev/docs/providers/mcp/) | The [standalone stdio example](../integrations/promptfoo) passed three replay fixtures in Promptfoo 0.126.0 using the published 0.1.0 wheel and zero model tokens. Deliberately changing one expected read count produced one failed and two passing fixtures. Promptfoo welcomes examples via fork and PR. No existing RankFence PR or issue surfaced there. The available GitHub connector offered no fork action, and the CLI and browser required sign-in to create the fork. | Tested PGG-authored integration. No upstream submission or maintainer endorsement. [Contribution route](https://www.promptfoo.dev/docs/contributing/) |
| [GitHub](https://github.com/search?q=%22rankfence%22&type=issues), [PGG forks](https://github.com/pgg898200-ship-it/streamsieve/forks), [field reports](https://github.com/pgg898200-ship-it/streamsieve/issues/5) | Zero forks and field-report comments. RankFence PRs 8 and 11 were opened by pgg898200-ship-it. Repository, issue and commit queries identified no independent downstream owner. | No verified downstream repository or independent PR |
| [grep.app](https://grep.app/api/search?q=rankfence), [FileForce/files](https://github.com/FileForce/files/issues/4), [Crossref](https://api.crossref.org/works?query.bibliographic=RankFence%20reciprocal%20rank%20fusion&rows=5) | Only unrelated rudzen/ChessLib code matched the name. The tool identifier returned no code matches. Public GitHub code search required authentication. FileForce had zero thread comments. The five bibliographic candidates concerned other RRF work. | Coverage is partial. No attributable dependency, material integration request, research citation or independently published replication found. |
| [Hugging Face, pgg-engineering](https://huggingface.co/spaces/pgg-engineering/rankfence/tree/main) | Space reported RUNNING at f5313a063ce1a90e2f1286eb1ad05bafc15c37e7, demo served, zero discussions. Hub search returned only the PGG Space. No free authorized upload action was available. | First-party deployment |
| [MCPub](https://mcpub.dev/mcp), [official registry](https://registry.modelcontextprotocol.io/v0.1/servers/site.chatgpt.tancurl3.rankfence-tools-pgg%2Frankfence/versions/latest), [PGG manifest](https://rankfence-tools-pgg.tancurl3.chatgpt.site/.well-known/mcp.json) | MCPub search returned one archive record and search_live returned zero. The registered RPC tool matched the full-read tie example, returning a after four of four IDs. | Public listing and first-party trial |
| [Glama](https://glama.ai/mcp/connectors/site.chatgpt.tancurl3.rankfence-tools-pgg/rankfence), [LightNow](https://lightnow.ai/servers/site.chatgpt.tancurl3.rankfence-tools-pgg/rankfence), [AI Models Info](https://ai.tn/mcp/site-chatgpt-tancurl3-rankfence-tools-pgg--rankfence), [The World of AI](https://theworldofai.org/mcp/site-chatgpt-tancurl3-rankfence-tools-pgg-rankfence/) | Glama served a connector page. The remaining registry mirrors appeared in public search. | Directory visibility only |
| [mcp.tc](https://mcp.tc/s/IcqHr6iuDFW5EY1D), [MCP Bridge, stormlive-ai](https://github.com/stormlive-ai/mcp-bridge-docs/issues), [AgentNDX](https://agentndx.ai/submit/), [MCPServer.cc](https://mcpserver.cc/sitemap/sitemap_servers_1.xml) | mcp.tc remained pending human review with zero live search matches. No match among 28 returned MCP Bridge items. AgentNDX submission 573 had no live search match. The inspected MCPServer.cc sitemap had no RankFence match. | Pending or unverified placement. No repeat submissions. |

Verified independent downstream repositories **0/158**, change **0**. No independent target-workload replication or defensibility evidence identified. The best measured p95 in the range layout came from RankSeal with the same shard information.
