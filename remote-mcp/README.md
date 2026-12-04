# RankFence for hybrid search

How many ranked results does your search service need to read before the top result is certain? RankFence answers that question for reciprocal rank fusion (RRF). Give it complete, stable lists of document IDs from your retrievers. It replays those lists one page at a time, reports the first round that certifies the winners, and checks them against exhaustive fusion.

[Run two public examples](https://rankfence-tools-pgg.tancurl3.chatgpt.site/) to see both stopping points. One query settles after 2 of 8 IDs. The other needs all 6. Each button calls the public MCP service with the displayed inputs.

## Run the example advertised by the MCP server

A Streamable HTTP client can discover the five input fields of `rankfence_analyze` and run the example in its JSON Schema. To try that round trip with the Python MCP SDK, run this in an empty directory with Python 3.10 or newer:

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install 'mcp==1.29.0'
```

If your environment routes HTTP through a SOCKS proxy, install the optional transport with `python -m pip install "httpx[socks]"`. Then run the discovered example:

```sh
python - <<'PY'
import asyncio
import json

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


async def main():
    endpoint = "https://rankfence-tools-pgg.tancurl3.chatgpt.site/rpc"
    async with streamable_http_client(endpoint) as (reader, writer, _):
        async with ClientSession(reader, writer) as session:
            await session.initialize()
            catalogue = await session.list_tools()
            tool = next(tool for tool in catalogue.tools if tool.name == "rankfence_analyze")
            example = tool.inputSchema["examples"][0]
            result = await session.call_tool(tool.name, example)
            if result.isError:
                raise RuntimeError(result.content)
            print(json.dumps(result.structuredContent))


asyncio.run(main())
PY
```

The hosted example supplies `[["a", "b"], ["a", "c"]]` and requests one winner with a page size of one. Both lists rank `a` first. The replay can certify it after reading the first ID from each list. Expected result:

```json
{"ids":["a"],"ids_read_in_replay":2,"ids_in_full_query":4,"ids_saved_in_replay":2,"matches_exhaustive":true}
```

Use `tool.inputSchema["properties"]` to inspect the server’s descriptions of the rankings, top-k limit, page size, fusion constant and optional source groups. The replay sends all four entries to the service and counts the two a paged consumer would read.

## Replay one search with and without a shard map

Connect a Streamable HTTP MCP client to `https://rankfence-tools-pgg.tancurl3.chatgpt.site/rpc` and call `rankfence_analyze` with the JSON below. You can also paste it into the [browser workbench](https://pgg-engineering-rankfence.static.hf.space/workbench.html).

A billing index and a documentation index each return a keyword ranking and a vector ranking. The two indexes own different documents. The source groups tell RankFence which lists can contain the same ID.

```json
{
  "rankings": [
    ["invoice", "receipt"],
    ["invoice", "receipt"],
    ["guide", "manual"],
    ["manual", "guide"]
  ],
  "source_groups": ["billing", "billing", "docs", "docs"],
  "k": 1,
  "page_size": 1
}
```

Run it once as shown, then remove `source_groups` and run it again. Both calls receive all eight entries. They report how far a consumer of paged results would have to read.

| Input | Winning ID | Ranked IDs read in replay | Matches exhaustive RRF |
| --- | --- | ---: | --- |
| With the shard map | `invoice` | 4 of 8 | Yes |
| Same rankings, no map | `invoice` | 8 of 8 | Yes |

Both billing retrievers rank `invoice` first. Once the first page of each list arrives, the map rules out any additional billing points for `guide` and `manual`. Without that guarantee, either could still appear on the billing lists. Omit the map whenever document ownership is uncertain.

The hosted tool accepts up to 32 lists, 512 IDs per list, and 2,048 ID occurrences in total. Use the browser workbench or local stdio server to keep document IDs on your machine.

| What you need | Where to find it |
|---|---|
| Hosted replay implementation | [Version 0.1.0 source](https://github.com/pgg898200-ship-it/streamsieve/tree/rankfence-mcp-0.1.0/remote-mcp) · [Protocol and exactness tests](https://github.com/pgg898200-ship-it/streamsieve/blob/05e1c34faeb120c962b535e7b264d1dd063ef3c2/remote-mcp/test.mjs) · [Official MCP Registry record](https://registry.modelcontextprotocol.io/v0.1/servers/site.chatgpt.tancurl3.rankfence-tools-pgg%2Frankfence/versions/0.1.0) |
| Local stdio replay and receipt verification | [Python package and MCP client configuration](https://github.com/pgg898200-ship-it/streamsieve/tree/rankfence-v0.1.0#let-an-agent-measure-its-own-workload) |
| Test your retrieval fixtures in CI | [Three Promptfoo cases for early stopping, ties and disjoint shards](https://github.com/pgg898200-ship-it/streamsieve/tree/1777904a2120c9d089f2fe5f382cd44dac533f31/integrations/promptfoo) |
| Live retrieval | [Progressive file-search example](https://github.com/pgg898200-ship-it/streamsieve/blob/c7e35ccb5563ca7b115b4f34da74c8b4019be6bd/examples/progressive_file_search.py) · [Async cursor adapter](https://github.com/pgg898200-ship-it/streamsieve/tree/rankfence-v0.1.0#use-live-retrieval-cursors) |
| SQLite worker configuration | [Tested adapter and concurrent retrieval timings](https://github.com/pgg898200-ship-it/streamsieve/blob/69341dea6a11066facf5823da43608bdc7c283d6/results/scifact-workers-v1.md) for one or four simultaneous queries |
| Decide whether to open an ID-range shard | [Test the top-one shortcut and reproduce the RankSeal comparison](https://github.com/pgg898200-ship-it/streamsieve/blob/2b7af7ce917a995b976ebf49e13e02235c88e8b0/results/scifact-range-v1.md) · [Compare restarting and resuming SQLite cursors](https://github.com/pgg898200-ship-it/streamsieve/blob/1777904a2120c9d089f2fe5f382cd44dac533f31/results/scifact-resume-v1.md) |
| Search two catalog rankings before opening a single archive ranker | [SQLite prefix adapter, RankSeal fallback and full latency comparison](https://github.com/pgg898200-ship-it/streamsieve/blob/70ef29515f1fd8bf0bb870a13b8a34083e709a16/results/scifact-prefix-v1.md) |
| Measure relevance alongside shard latency | [NFCorpus head-to-head, top-one TREC export and empty-result handling](https://github.com/pgg898200-ship-it/streamsieve/blob/6b61fca5c57ba2fcdcaa7d3ba55f7a2730878f64/results/nfcorpus-prefix-v1.md) |
| Reproduce latency under concurrent load | [Four simultaneous SciFact queries, RankFence and RankSeal, with a one-command replication kit](https://github.com/pgg898200-ship-it/streamsieve/blob/c94b457ca3e1075715fc527a0650c117284ab69b/results/scifact-burst-v1.md) |

For live queries, run the Python coordinator beside your retrievers. It can close unfinished cursors once it proves the requested result. That saves backend work when a producer fetches lazily or honors cancellation. The hosted replay measures simulated reads on the lists you supply.

[Compare SQLite FTS5 query latency and reproduce the measurements](https://github.com/pgg898200-ship-it/streamsieve/blob/1957c64233a949027e28a08105d59758cdadc2f8/results/sqlite-tail-v1.md). The benchmark times RankFence, shard-local RankSeal and exhaustive fusion through cursor cleanup, including queries where early stopping costs more time.

[Connect cancellable SQLite shard cursors](https://github.com/pgg898200-ship-it/streamsieve/blob/5d0d61157c7047aac41598f8337ed1ad3da5da51/results/sqlite-interrupt-v1.md) with the Python adapter. The paired benchmark includes interruption of a running FTS5 query, a required archive read and an empty result.

[Try deferred shard startup in the Python 0.2.0a1 preview](https://github.com/pgg898200-ship-it/streamsieve/tree/dcf5a22e9c00870a5edd255757df7d3571061f58). The SciFact reproduction includes 300 queries, a shard-local RankSeal comparison, and cited-paper hit counts for both ranking layouts.

## Score the published NFCorpus runs

To check retrieval quality before changing how many archive rankers you query, score the published top results using NIST’s `trec_eval`. The input contains all 323 judged NFCorpus test queries. Both configurations returned a document on 297. Use `-c` to keep the 26 empty results in the denominator. Omitting it raises the one-ranker P@1 from 0.2724 to 0.2963 by dropping those queries.

From an empty directory with Python 3.10+, curl, unzip and [trec_eval](https://github.com/usnistgov/trec_eval/tree/635f790e7caa3fbf441b3239acd0bb659977c966) on your path:

```sh
src=https://raw.githubusercontent.com/pgg898200-ship-it/streamsieve/0184c91b998d014abc9cb136c79746e478b5c62a
curl -fsSL "$src/integrations/trec_eval/export_run.py" -o export_run.py
curl -fsSL "$src/results/nfcorpus-prefix-v1.tsv" -o observations.tsv
curl -fsSL https://public.ukp.informatik.tu-darmstadt.de/thakur/BEIR/datasets/nfcorpus.zip -o nfcorpus.zip
unzip -p nfcorpus.zip nfcorpus/qrels/test.tsv > test.tsv
for n in 1 2; do
  python3 export_run.py observations.tsv test.tsv "run-$n" --archive-rankers "$n"
  trec_eval -c -m num_q -m P.1 -m ndcg_cut.1 "run-$n/qrels.txt" "run-$n/run.txt"
done
```

| Archive rankers | Judged relevant first results | P@1 | nDCG@1 | Archive queries skipped by the eight-row probe |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 88/323 | 0.2724 | 0.2632 | 256/323 |
| 2 | 109/323 | 0.3375 | 0.3266 | 0/323 |

Adding the second archive ranker gained a relevant first result on 30 queries and lost one on 9. The comparison measures top-one quality on this split. To measure runtime on your own machine, [rebuild the SQLite indexes and replay the benchmark](https://github.com/pgg898200-ship-it/streamsieve/blob/0184c91b998d014abc9cb136c79746e478b5c62a/results/nfcorpus-prefix-v1.md#reproduce-the-benchmark-and-score-retrieval-relevance).
