# What happens when four SciFact queries arrive together?

November 29, 2026. RankFence can avoid opening an archive shard when all catalog rankers agree and a trusted ID lower bound settles the possible score tie. Yesterday's single-client test found a faster median and no reliable p95 improvement. In two runs with four simultaneous queries, the shortcut reduced observed range-layout p95. RankSeal with the same metadata finished faster in both runs.

| Placement and method | First run median | First run p95 | Repeat p95 | Burst throughput, first / repeat |
|---|---:|---:|---:|---:|
| Range, eager RankFence | 20.66 ms | 31.17 ms | 30.64 ms | 156 / 156 queries/s |
| Range, LIMIT 1 and restart | 4.45 ms | 27.50 ms | 25.53 ms | 234 / 239 |
| Range, first page and resume | 6.90 ms | 25.93 ms | 25.60 ms | 227 / 227 |
| Range, shard-local RankSeal with LIMIT 1 | 4.05 ms | 18.75 ms | 21.71 ms | 289 / 280 |
| Hash, eager RankFence | 23.41 ms | 36.26 ms | 38.01 ms | 139 / 136 |
| Hash, LIMIT 1 policy | 22.98 ms | 38.20 ms | 36.35 ms | 139 / 135 |
| Hash, resume policy | 24.50 ms | 37.60 ms | 37.26 ms | 129 / 132 |
| Hash, shard-local RankSeal | 15.19 ms | 23.77 ms | 25.59 ms | 198 / 190 |

The shortcut skipped the archive on 200 of 300 range queries each run. All hash queries needed both shards. The ID bounds rule out probing on hash placement, so the three RankFence policies on that layout execute effectively the same retrieval. Treat their spread as a measure of timing variation. Restart and resume exchanged p95 order between runs. The resuming policy's range p95 difference from eager was −5.24 ms in the first run (paired 95% bootstrap interval −7.08 to −3.09 ms) and −5.04 ms in the repeat (−7.01 to −0.33 ms). For restart the first interval included zero. These are within-host query-sampling intervals. Both runs are first-party.

## Measurement and replay

Each method served the same 75 bursts of four distinct queries on each layout. The clock started once per burst before scheduling the four tasks. Each response was timed separately through its worker cleanup. Burst throughput divides 300 by the sum of 75 last-response times in seconds. This measures synchronized arrivals, without an open-loop arrival process, service network or long queue. Both executions used seed 1129 to keep the same case groupings and shuffled method order. The oracle warmed the local filesystem cache before the timed methods. Each of 4,800 timed answers matched exhaustive rational RRF. The comparison also checked the published single-client winners and skip decisions. Bootstrap sampling resamples whole four-query bursts with replacement 2,000 times. p95 uses the nearest rank.

The immutable SQLite FTS5 indexes hold 670 catalog and 4,513 archive documents, with two BM25 rankers per shard. Benchmarks compare methods within each layout because moving documents changes local scoring. RankSeal runs a shard-local flat-fusion merge on fallback. Each coordinator gets the same ID floors and an opportunity to certify the same winner. In a RankPatch deployment, replacing a ranking or changing ownership requires fresh snapshot bounds before using this shortcut. [Certificate contract](scifact-range-v1.md) · [Single-client benchmark](scifact-resume-v1.md)

From the benchmark checkout with Git, curl, POSIX sh and Python 3.10+ with SQLite FTS5:

```sh
sh integrations/burst-replication/run.sh ../my-burst-results
```

The command creates a new output directory, downloads and checks the SciFact archive, records the revision and runtime, and writes the raw observations and summary. Pass a local archive as the second argument to reuse it. This run used Python 3.12.14, SQLite 3.53.1 and x86-64. An operator can publish the three output files with their own repository URL, CPU and workload conditions and link them from the [field reports](https://github.com/pgg898200-ship-it/streamsieve/issues/5). A separately owned execution with attributable evidence is required for independent replication.

[Runner](../benchmarks/scifact_burst_v1.py) · [Comparison and intervals](../benchmarks/compare_burst_runs.py) · [Run one](scifact-burst-v1.tsv) · [Run two](scifact-burst-v1-repeat.tsv) · [Reproduction command](../integrations/burst-replication/run.sh)

## Adoption and distribution checked November 29, 2026

| Owner / evidence source | Finding and verification |
|---|---|
| [GitHub repository search](https://api.github.com/search/repositories?q=rankfence), [external commits](https://api.github.com/search/commits?q=rankfence+-user:pgg898200-ship-it), [PGG field reports](https://github.com/pgg898200-ship-it/streamsieve/issues/5), [PGG PRs](https://github.com/pgg898200-ship-it/streamsieve/pulls?q=is%3Apr+RankFence) | No independent owner found. No forks or field-report comments, zero external commit matches. Both relevant PRs (#8 and #11) were opened by PGG. |
| [grep.app code search](https://grep.app/api/search?q=rankfence), [PyPI](https://pypi.org/pypi/rankfence/json), [FileForce request](https://github.com/FileForce/files/issues/4), [Crossref](https://api.crossref.org/works?query.bibliographic=RankFence%20reciprocal%20rank%20fusion&rows=5) | Only the unrelated rudzen/ChessLib identifier matched. No tool-name hit or exact-name PyPI project. Anonymous GitHub code search returned 401. No FileForce comments. Five Crossref candidates described other work. No attributable dependency, citation, integration request or replication verified. Coverage is partial. |
| [MCPub](https://mcpub.dev/mcp), [official registry](https://registry.modelcontextprotocol.io/v0.1/servers/site.chatgpt.tancurl3.rankfence-tools-pgg%2Frankfence/versions/latest), [server manifest](https://rankfence-tools-pgg.tancurl3.chatgpt.site/.well-known/mcp.json) | MCPub search returned one archive record and search_live returned zero. The manifest and active registry record agreed on the endpoint. A first-party tool call returned the exact winner after 2 of 6 IDs in replay. |
| [ProtocolProbe](https://protocolprobe.com/mcp/changes/2026-11-23), [LightNow](https://lightnow.ai/servers/site.chatgpt.tancurl3.rankfence-tools-pgg/rankfence), [AI Models Info](https://ai.tn/mcp/site-chatgpt-tancurl3-rankfence-tools-pgg--rankfence), [The World of AI](https://theworldofai.org/mcp/site-chatgpt-tancurl3-rankfence-tools-pgg-rankfence/) | Verified the exact registry identity in ProtocolProbe's November 23 changelog. Other mirror records surfaced in indexed search. These establish directory visibility only. |
| [MCP Bridge, stormlive-ai](https://github.com/stormlive-ai/mcp-bridge-docs/issues), [mcp.tc](https://mcp.tc/s/IcqHr6iuDFW5EY1D), [AgentNDX search](https://agentndx-production.up.railway.app/api/services?q=RankFence) | Zero relevant entries in 28 Bridge items, mcp.tc pending human review, zero AgentNDX search matches. No repeat submissions. |
| [PGG Hugging Face Space](https://huggingface.co/spaces/pgg-engineering/rankfence/tree/main) | RUNNING at f5313a063ce1a90e2f1286eb1ad05bafc15c37e7. Public demo served, wheels and workbench listed, zero discussions. No authorized free write route found. |
| [Launch MCP intake](https://launchmcp.co/llms-developers.txt), [Promptfoo](https://www.promptfoo.dev/docs/contributing/) | Launch MCP's repo check found no pending or published record and keyword search returned zero. Its submission schema requires a maintainer contact email. No designated RankFence address was available. No submission sent. The upstream Promptfoo fork still did not exist under PGG, and the GitHub CLI had no authorized session. The previously tested example remains in the PGG project. |

Verified downstream repositories **0/158**, change **0**. Independent replication and a defensible performance advantage remain unverified.
