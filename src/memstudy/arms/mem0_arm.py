"""Arm B: Mem0 (open source, pinned version), one stable user_id per history.

Scoping: every add and every search carries user_id = "<bench>_<history_id>" and nothing else,
so a search under one user_id can only see memories written under that same user_id.
The OSS library does not support the Platform-only timestamp argument, so the session date is
written into each message instead.
"""

from __future__ import annotations

import os
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from memstudy.arms.base import ArmContext, IngestStats, fill_to_budget
from memstudy.chunking import chunk_document
from memstudy.metering import CostSink, Meter
from memstudy.schema import History, Item, Session
from memstudy.tokens import count_tokens

NLP_MODEL = "en_core_web_sm"


def require_nlp() -> None:
    """Mem0 hybrid retrieval needs spaCy. Without it Mem0 silently degrades to semantic-only
    search, which would understate arm B, so the arm refuses to start instead."""
    import spacy

    if not spacy.util.is_package(NLP_MODEL):
        raise RuntimeError(
            f"spaCy model {NLP_MODEL} is not installed; run: python -m spacy download {NLP_MODEL}"
        )


def session_messages(session: Session) -> list[dict[str, str]]:
    """Messages for one session, each carrying the session date. LongMemEval keeps its real
    user/assistant roles. LoCoMo speakers are peers, so every turn is sent as a user message
    prefixed with the speaker's name: Mem0's default extraction prompt only reads user messages
    and would drop everything one of the two speakers said if that speaker were the assistant."""
    stamp = f"[{session.timestamp}] " if session.timestamp else ""
    out: list[dict[str, str]] = []
    for turn in session.turns:
        if turn.speaker in ("user", "assistant"):
            role, content = turn.speaker, turn.text
        else:
            role, content = "user", f"{turn.speaker}: {turn.text}"
        out.append({"role": role, "content": f"{stamp}{content}"})
    return out


def build_memory_config(cfg: dict[str, Any], vector_path: str, history_db: str) -> dict[str, Any]:
    llm: dict[str, Any] = {"model": cfg["extraction_model"]}
    if cfg.get("extraction_reasoning_effort"):
        # Mem0 only recognises its own list of reasoning models. Declaring the model as one makes
        # it send just messages, response_format and reasoning_effort.
        llm |= {"is_reasoning_model": True, "reasoning_effort": cfg["extraction_reasoning_effort"]}
    return {
        "history_db_path": history_db,
        "llm": {"provider": "openai", "config": llm},
        "embedder": {"provider": "openai", "config": {"model": cfg["embedding_model"]}},
        "vector_store": {
            "provider": "qdrant",
            "config": {
                "collection_name": "memstudy",
                "path": vector_path,
                "embedding_model_dims": 1536,
            },
        },
    }


@dataclass
class Store:
    """One Mem0 store: its own Memory (and so its own Qdrant directory and OpenAI clients) and its
    own Meter with its own ingest and query sinks, so concurrent histories never share a cost
    sink or a Qdrant client."""

    memory: Any
    meter: Meter
    ingest_sink: CostSink = field(default_factory=CostSink)
    query_sink: CostSink = field(default_factory=CostSink)


class Mem0Arm:
    name = "B"

    def __init__(
        self,
        cfg: dict[str, Any],
        retrieval: dict[str, Any],
        meter: Meter,
        memory: Any,
        infer: bool = True,
        store_factory: Callable[[str], Store] | None = None,
    ) -> None:
        """With a store_factory, every store key gets its own Store (built on first use), and
        histories with different keys may be prepared concurrently. Without one, the single
        injected memory and meter serve every key and preparation is not concurrent."""
        self.cfg = cfg
        self.retrieval = retrieval
        self.meter = meter
        self.memory = memory
        self.infer = infer
        self._factory = store_factory
        self._default = Store(memory, meter)
        self._stores: dict[str, Store] = {}
        self._stores_lock = threading.Lock()
        self.concurrent_prepare = store_factory is not None
        self._ingested: set[str] = set()
        # Sessions already written per store, so as-of checkpoints add only the new sessions.
        self._sessions_done: dict[str, set[str]] = {}
        self._documents_done: set[str] = set()
        self._stored_text: dict[str, str] = {}

    @classmethod
    def create(
        cls, cfg: dict[str, Any], retrieval: dict[str, Any], meter: Meter, store_dir: str
    ) -> Mem0Arm:
        # Mem0 reads these at import: no telemetry, and no files under the home directory.
        os.environ["MEM0_TELEMETRY"] = "False"
        os.environ["MEM0_DIR"] = store_dir
        from mem0 import Memory
        from mem0.configs.base import MemoryConfig

        require_nlp()

        def build(store_key: str) -> Store:
            # A directory per store key; the key is already filesystem-safe (schema.safe_name).
            base = f"{store_dir}/{store_key}"
            config = build_memory_config(cfg, f"{base}/qdrant", f"{base}/history.db")
            memory = Memory(MemoryConfig(**config))
            own = Meter(meter.budget, meter.prices, meter.stage, CostSink(), meter.tag)
            own.wrap(memory.llm.client)
            own.wrap(memory.embedding_model.client)
            return Store(memory, own)

        return cls(cfg, retrieval, meter, None, store_factory=build)

    def store(self, store_key: str) -> Store:
        if self._factory is None:
            return self._default
        with self._stores_lock:  # also serializes Memory construction
            if store_key not in self._stores:
                self._stores[store_key] = self._factory(store_key)
            return self._stores[store_key]

    def release(self, store_key: str) -> None:
        """Free one store's memory once every history under that key is answered: close its Qdrant
        client and history database and drop the cached store and text. Without this every store
        stays loaded for the whole run (about 10 MB per LongMemEval history). The data stays on
        disk, so a later store(key) reopens it unchanged."""
        self._stored_text.pop(store_key, None)
        if self._factory is None:
            return
        with self._stores_lock:
            store = self._stores.pop(store_key, None)
        if store is None:
            return
        client = getattr(getattr(store.memory, "vector_store", None), "client", None)
        if client is not None and hasattr(client, "close"):
            client.close()
        if hasattr(store.memory, "close"):
            store.memory.close()

    def stored_memories(self, user_id: str) -> list[str]:
        found = self.store(user_id).memory.get_all(filters={"user_id": user_id}, top_k=100_000)
        return [str(r["memory"]) for r in found["results"]]

    def stored_count(self, user_id: str) -> int:
        return len(self.stored_memories(user_id))

    def stored_text(self, user_id: str) -> str:
        """All stored facts for one store, cached until the next write to that store."""
        if user_id not in self._stored_text:
            self._stored_text[user_id] = "\n".join(self.stored_memories(user_id))
        return self._stored_text[user_id]

    def _batch_size(self, n_messages: int) -> int:
        """Messages per add call: one turn, ten turns (the library-style default), or a whole
        session. The pre-registered default is ten."""
        granularity = self.cfg.get("write_granularity", "ten")
        if granularity == "turn":
            return 1
        if granularity == "session":
            return max(1, n_messages)
        return int(self.cfg["turns_per_add"])

    def prepare(self, history: History) -> IngestStats | None:
        if history.history_id in self._ingested:
            return None
        user_id = history.store_key
        store = self.store(user_id)
        before = store.ingest_sink.snapshot()
        start = time.perf_counter()
        done = self._sessions_done.setdefault(user_id, set())
        with store.meter.use_sink(store.ingest_sink):
            if history.document is not None and user_id not in self._documents_done:
                # A verbatim document (MemoryAgentBench): one fixed-size chunk per add call.
                size = int(self.cfg["document_chunk_tokens"])
                chunks = [c for c in chunk_document(history.document, size) if c.strip()]  # no blank chunks
                for n, chunk in enumerate(chunks):
                    store.memory.add(
                        [{"role": "user", "content": chunk}],
                        user_id=user_id,
                        metadata={"chunk": n},
                        infer=self.infer,
                    )
                self._documents_done.add(user_id)
            batches = [
                (session, messages[i : i + self._batch_size(len(messages))])
                for session in history.sessions
                if session.session_id not in done
                for messages in [session_messages(session)]
                for i in range(0, len(messages), self._batch_size(len(messages)))
            ]
            for n, (session, batch) in enumerate(batches, start=1):
                store.memory.add(
                    batch,
                    user_id=user_id,
                    metadata={"session_id": session.session_id},
                    infer=self.infer,
                )
                if n % 5 == 0 or n == len(batches):
                    # Each add is a model call and takes seconds; say so rather than look hung.
                    print(
                        f"  ingesting {history.history_id}: {n}/{len(batches)} adds, "
                        f"{time.perf_counter() - start:.0f}s",
                        flush=True,
                    )
            done.update(s.session_id for s in history.sessions)
        self._stored_text.pop(user_id, None)
        self._ingested.add(history.history_id)
        return IngestStats(
            seconds=time.perf_counter() - start,
            cost=store.ingest_sink.since(before),
            stored_units=self.stored_count(user_id),
        )

    def search(self, query: str, user_id: str) -> list[dict[str, Any]]:
        found = self.store(user_id).memory.search(
            query,
            filters={"user_id": user_id},
            top_k=int(self.retrieval["candidate_pool"]),
            threshold=float(self.cfg["threshold"]),
            rerank=bool(self.cfg["rerank"]),
        )
        return list(found["results"])

    def context(self, item: Item, history: History) -> ArmContext:
        if history.history_id not in self._ingested:
            raise RuntimeError(f"history {history.history_id} was not ingested before querying")
        store = self.store(history.store_key)
        before = store.query_sink.snapshot()
        start = time.perf_counter()
        with store.meter.use_sink(store.query_sink):
            results = self.search(item.question, history.store_key)
        seconds = time.perf_counter() - start
        kept = fill_to_budget([r["memory"] for r in results], int(self.retrieval["token_budget"]))
        text = "\n".join(f"- {m}" for m in kept)
        return ArmContext(
            text=text,
            context_tokens=count_tokens(text),
            cache_prefix=False,
            retrieved=[str(r.get("id", "")) for r in results[: len(kept)]],
            candidates=len(results),
            retrieval_seconds=seconds,
            retrieval_cost=store.query_sink.since(before),
            stored_text=self.stored_text(history.store_key),
        )
