"""Concurrent Mem0 ingestion: per-history stores keep cost attribution and data separate."""

import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace as NS

from conftest import make_history, make_item

from memstudy.arms.mem0_arm import Mem0Arm, Store
from memstudy.budget import Budget
from memstudy.metering import CostSink, Meter
from memstudy.schema import Usage

MODEL = "text-embedding-3-small"


class MeteredMemory:
    """Mem0 stand-in whose add makes one slow metered call per message, sized per history, so
    threads overlap and every call's cost is known in advance."""

    def __init__(self, meter: Meter, tokens: int) -> None:
        self.meter, self.tokens = meter, tokens
        self.rows: dict[str, list[str]] = {}
        self.llm = NS(client=None)
        self.embedding_model = NS(client=None)

    def _call(self) -> None:
        def fn():
            time.sleep(0.01)
            return NS(usage=NS(prompt_tokens=self.tokens))

        self.meter._run(MODEL, self.tokens, 0, fn, lambda u: Usage(input_tokens=u.prompt_tokens), "embed")

    def add(self, messages, user_id, metadata=None, infer=True):
        for m in messages:
            self._call()
            self.rows.setdefault(user_id, []).append(m["content"])

    def get_all(self, filters, top_k):
        return {"results": [{"memory": t} for t in self.rows.get(filters["user_id"], [])]}

    def search(self, query, filters, top_k, threshold, rerank):
        self._call()  # a query-side metered call
        return {"results": [{"id": str(i), "memory": t} for i, t in enumerate(self.rows.get(filters["user_id"], []))]}


def test_concurrent_histories_keep_their_own_ingest_and_query_costs(cfg, prices, tmp_path):
    budget = Budget(tmp_path / "l.jsonl")
    template = Meter(budget, prices, "pilot", CostSink(), {})
    sizes = {f"h{i}": 1000 * (i + 1) for i in range(4)}  # tokens per call, distinct per history

    def build(store_key: str) -> Store:
        meter = Meter(budget, prices, "pilot", CostSink(), {})
        return Store(MeteredMemory(meter, sizes[store_key.split("_", 1)[1]]), meter)

    arm = Mem0Arm(cfg["arms"]["B"], cfg["retrieval"], template, None, infer=False, store_factory=build)
    assert arm.concurrent_prepare
    histories = {hid: make_history(hid) for hid in sizes}
    stats: dict[str, object] = {}
    ctxs: dict[str, object] = {}
    barrier = threading.Barrier(4)

    def run(hid: str) -> None:
        barrier.wait()
        stats[hid] = arm.prepare(histories[hid])
        ctxs[hid] = arm.context(make_item(hid), histories[hid])

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(run, sizes))

    price = prices[MODEL].input / 1e6
    for hid, tokens in sizes.items():
        st, ctx = stats[hid], ctxs[hid]
        assert st.cost.calls == 3 and abs(st.cost.usd - 3 * tokens * price) < 1e-12  # 3 messages
        assert ctx.retrieval_cost.calls == 1 and abs(ctx.retrieval_cost.usd - tokens * price) < 1e-12
        assert st.stored_units == 3
        assert all(history_marker in ctx.stored_text for history_marker in ("alpha",))
    ledger_total = sum(json.loads(line)["usd"] for line in (tmp_path / "l.jsonl").read_text().splitlines())
    ingest_total = sum(s.cost.usd for s in stats.values()) + sum(c.retrieval_cost.usd for c in ctxs.values())
    assert abs(ledger_total - ingest_total) < 1e-12


def test_one_store_per_key_is_reused_and_distinct_keys_are_separate(cfg, prices, tmp_path):
    built: list[str] = []
    meter = Meter(Budget(tmp_path / "l.jsonl"), prices, "pilot", CostSink(), {})

    def build(key: str) -> Store:
        built.append(key)
        return Store(MeteredMemory(meter, 10), meter)

    arm = Mem0Arm(cfg["arms"]["B"], cfg["retrieval"], meter, None, store_factory=build)
    assert arm.store("a") is arm.store("a") and arm.store("a") is not arm.store("b")
    assert built == ["a", "b"]
