# Does an eight-row catalog probe transfer to NFCorpus?

December 1, 2026. On all 323 NFCorpus test queries, RankFence's eight-row SQLite probe avoided 256 archive reads when the catalog had two rankers and the archive had one. Its p95 fell from 4.34 ms with eager RankFence to 2.94 ms. Deferred RankFence measured 2.71 ms and eager shard-local RankSeal 2.34 ms. On yesterday's SciFact workload the probe settled every query and beat deferred RankFence. All four figures here measure completed local queries through cleanup.

| Coordinator / catalog probe | Two catalog + one archive median / p95, ms | Archive queries skipped | Two catalog + two archive median / p95, ms | Archive queries skipped |
|---|---:|---:|---:|---:|
| RankFence eager | 2.12 / 4.34 | 0 | 3.35 / 10.97 | 0 |
| RankFence deferred | 1.54 / 2.71 | 256 | 3.76 / 10.77 | 0 |
| RankFence LIMIT 1 | 1.59 / 4.53 | 184 | 3.26 / 10.64 | 0 |
| RankFence LIMIT 8 | 1.36 / 2.94 | 256 | 3.32 / 11.19 | 0 |
| RankSeal eager | 1.05 / 2.34 | 0 | 1.60 / 8.42 | 0 |
| RankSeal with the same LIMIT 1 probe | 1.42 / 3.34 | 184 | 1.86 / 8.61 | 0 |
| RankSeal with the same LIMIT 8 probe | 1.36 / 2.49 | 256 | 1.74 / 8.32 | 0 |

The eight-row probe needed fallback on 67 queries, including 26 with no matching document on either shard. Its p95 difference from eager RankFence was −1.41 ms (95% paired query-bootstrap interval −1.92 to −0.50). Relative to deferred RankFence it was +0.22 ms (−0.46 to +0.79). Relative to eager RankSeal it was +0.59 ms (+0.26 to +1.17). Intervals resample 323 matched query IDs with replacement 2,000 times, using seed 1201 and nearest-rank percentiles. One host and one warmed observation per query and method limit inference about timing variability.

![On the same 323 NFCorpus queries, adding a second archive ranker reduced archive skips from 256 to zero and increased relevant first results from 88 to 109. Thirty queries gained a relevant first result and nine lost one.](nfcorpus-prefix-v1.svg)

## Reproduce the benchmark and score retrieval relevance

The [runner](../benchmarks/nfcorpus_prefix_v1.py) verifies the archive SHA-256 and selects the complete test split by query ID. SQLite FTS5 indexes contain 469 catalog and 3,164 archive documents, assigned by CRC32 of ID modulo eight. Tokenization, BM25 title/body weights, SQL limits, shard ownership assumptions and method shuffling follow the [SciFact experiment](scifact-prefix-v1.md). Each case warms the filesystem cache with exhaustive rational RRF before timing seven methods in shuffled order. p95 is the 307th sorted response time. The one-client timer includes query startup, SQL, proof, fallback and worker cleanup. Index creation and network time are excluded. Python 3.12.16, SQLite 3.53.1, x86-64.

All 4,522 timed answers agreed with exhaustive fusion. This measures exactness for a specified ranking objective. It also matters whether that objective returns relevant documents. With two catalog and one archive ranker, **88/323** first results were judged relevant. Adding the second archive ranker raised this to **109/323** and removed the opportunity to skip the archive using this proof. Both layouts returned no document on 26 queries. This argues against removing an archive ranker solely to enable the shortcut. RankSeal can share the same proof when weights match. Pipelines that use RankPatch to update rankings must pin disjoint ownership and ranks to the same immutable generation for each query.

From the checkout, run the benchmark with Python 3.10+ and SQLite FTS5. The [exporter](../integrations/trec_eval/export_run.py) produces standard TREC run and qrels files for one selected configuration. It rejects missing topics and duplicate observations before writing. A returned winner is assigned rank 1 and a constant submission score. Use trec_eval's -c option so judged queries with empty results count toward the denominator.

```sh
curl -fL https://public.ukp.informatik.tu-darmstadt.de/thakur/BEIR/datasets/nfcorpus.zip -o nfcorpus.zip
python benchmarks/nfcorpus_prefix_v1.py nfcorpus.zip > local.tsv
unzip -p nfcorpus.zip nfcorpus/qrels/test.tsv > test.tsv
python integrations/trec_eval/export_run.py local.tsv test.tsv run-one --archive-rankers 1
python integrations/trec_eval/export_run.py local.tsv test.tsv run-two --archive-rankers 2
trec_eval -c -m num_q -m P.1 -m ndcg_cut.1 run-one/qrels.txt run-one/run.txt
trec_eval -c -m num_q -m P.1 -m ndcg_cut.1 run-two/qrels.txt run-two/run.txt
```

To score deferred RankFence, select `--fallback deferred`. It uses depth zero. For `fence` and `seal`, the default is the eight-row probe. Use `--depth 0` to score either eager coordinator.

```sh
python integrations/trec_eval/export_run.py local.tsv test.tsv run-deferred --fallback deferred
trec_eval -c -m num_q -m P.1 -m ndcg_cut.1 run-deferred/qrels.txt run-deferred/run.txt
```

PGG built and ran [NIST trec_eval at the tested revision](https://github.com/usnistgov/trec_eval/tree/635f790e7caa3fbf441b3239acd0bb659977c966). It scored all 323 topics for each layout. Precision@1 was 0.2724 and 0.3375 respectively, and nDCG@1 was 0.2632 and 0.3266. This top-one interface does not evaluate deeper retrieval. The public dataset and external evaluation software supply independent inputs. PGG operated the experiment. [4,522 observations](nfcorpus-prefix-v1.tsv) · [BEIR dataset](https://huggingface.co/datasets/BeIR/nfcorpus) · [Field reports for independent runs](https://github.com/pgg898200-ship-it/streamsieve/issues/5)

## Adoption evidence checked December 1, 2026

| Owner and public source | Evidence and attribution |
|---|---|
| [GitHub repositories](https://api.github.com/search/repositories?q=rankfence), [external commits](https://api.github.com/search/commits?q=rankfence+-user:pgg898200-ship-it), [PGG field reports](https://github.com/pgg898200-ship-it/streamsieve/issues/5), [PGG PRs](https://github.com/pgg898200-ship-it/streamsieve/pulls?q=is%3Apr+RankFence) | Zero name or external commit matches, zero public forks and field comments. Among 14 project PRs, the two about RankFence were by PGG. No independently owned downstream candidate verified. |
| [grep.app](https://grep.app/api/search?q=rankfence), [GitHub code search](https://github.com/search?q=%22rankfence_analyze%22&type=code), [PyPI](https://pypi.org/pypi/rankfence/json), [FileForce/files](https://github.com/FileForce/files/issues/4), [Crossref](https://api.crossref.org/works?query.bibliographic=RankFence%20reciprocal%20rank%20fusion&rows=5) | GitHub tool-name and Python import queries yielded zero matches. Only an unrelated rudzen/ChessLib identifier appeared on grep.app. No exact-name PyPI project, no FileForce thread comments, and no matching citation among five Crossref candidates. Public index coverage is incomplete. |
| [Agent MCP Directory intake](https://agentmcpdirectory.com/directory/submit/), [directory data](https://agentmcpdirectory.com/data/) | Checked all 1,336 published edition rows for the project name and endpoint, and checked for a prior submission to the editor. Neither check found a match. Sent the project subdomain, documented endpoint, registry identity and expected tool to the directory's designated editor via its requested email route. Delivery to the sending account's Sent folder verified. Editorial receipt, handshake and publication are unconfirmed. |
| [MCPub](https://mcpub.dev/mcp), [official registry](https://registry.modelcontextprotocol.io/v0.1/servers/site.chatgpt.tancurl3.rankfence-tools-pgg%2Frankfence/versions/latest), [public manifest](https://rankfence-tools-pgg.tancurl3.chatgpt.site/.well-known/mcp.json) | Archive search 1, live search 0. Manifest and registry agree on the endpoint. An unauthenticated tools/list request with MCP-Protocol-Version 2025-11-25 returned rankfence_analyze. Requests omitting the version header or using 2025-06-18 returned protocol errors. First-party replay returned a after 2 of 4 IDs. |
| [AI Models Info](https://ai.tn/mcp/site-chatgpt-tancurl3-rankfence-tools-pgg--rankfence), [LightNow](https://lightnow.ai/servers/site.chatgpt.tancurl3.rankfence-tools-pgg/rankfence), [InnerVault](https://innervault.aetherai.pro/library/r/mcp-site-chatgpt-tancurl3-rankfence-tools-pgg-rankfence/), [World of AI](https://theworldofai.org/mcp/site-chatgpt-tancurl3-rankfence-tools-pgg-rankfence/) | Registry listings surfaced again. No attributable installation or workload run found through them. |
| [MCP Bridge, stormlive-ai](https://github.com/stormlive-ai/mcp-bridge-docs/issues), [mcp.tc](https://mcp.tc/s/IcqHr6iuDFW5EY1D), [AgentNDX](https://agentndx-production.up.railway.app/api/services?q=RankFence), [MCP Harbor](https://ai.mcpharbor.dev/) | Zero RankFence matches in 28 Bridge items, mcp.tc pending human review, AgentNDX search zero. MCP Harbor's published tools/list endpoint timed out before intake. No duplicate submissions. |
| [PGG Hugging Face Space](https://huggingface.co/spaces/pgg-engineering/rankfence/tree/main) | RUNNING at f5313a063ce1a90e2f1286eb1ad05bafc15c37e7. Demo served, published wheel and workbench listed, zero discussions. No free authorized upload route found. |

Verified independent downstream repositories **0/158**, delta **0**. Independent performance replication, material integration requests and defensibility evidence remain unverified.
