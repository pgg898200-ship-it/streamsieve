# Test a retrieval replay with Promptfoo

This config uses Promptfoo's standalone MCP provider to call the local RankFence Python server directly. The fixtures cover agreement after a short read, a score tie requiring full reads, and a query over disjoint document namespaces. Each fixture checks the ordered winner, replay depth, total input size, exhaustive agreement and receipt validation. The server receives complete lists; the read count measures simulated paging.

From this directory, with Python 3.10+ and a Node.js version supported by Promptfoo 0.126.0:

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install https://raw.githubusercontent.com/pgg898200-ship-it/streamsieve/9107326cf0993e842c281d412cb276e83eb1c6a4/releases/rankfence-0.1.0-py3-none-any.whl
npx --yes promptfoo@0.126.0 eval --no-cache --no-write --max-concurrency 1
```

The expected result is three passes. RankFence starts as a local stdio child process. The assertions are deterministic JavaScript, and the evaluation needs no model, API key or paid service. Package installation requires network access. To check a failure, change the expected read count in one fixture and run again. Add your own case by supplying the JSON tool call and expected winner, read count and full list length. Supply shard groups only if those owners have disjoint ID spaces.

[Standalone MCP provider documentation](https://www.promptfoo.dev/docs/providers/mcp/) · [RankFence 0.1.0 release](https://github.com/pgg898200-ship-it/streamsieve/tree/rankfence-v0.1.0)
