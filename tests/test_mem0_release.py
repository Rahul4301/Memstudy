"""Releasing Mem0 stores: each store is freed once its key's last history is answered."""

from types import SimpleNamespace as NS

from conftest import make_history, make_item
from test_runner import FakeMemoryArm, build

from memstudy.arms.mem0_arm import Mem0Arm, Store
from memstudy.budget import Budget
from memstudy.metering import CostSink, Meter
from memstudy.runner import run_chat
from memstudy.store import ResultStore


class Closable:
    def __init__(self) -> None:
        self.closed = False

    def close(self) -> None:
        self.closed = True


class ClosableMemory(Closable):
    def __init__(self) -> None:
        super().__init__()
        self.vector_store = NS(client=Closable())


def test_release_closes_and_drops_the_store_and_a_later_use_rebuilds_it(cfg, prices, tmp_path):
    meter = Meter(Budget(tmp_path / "l.jsonl"), prices, "pilot", CostSink(), {})
    built: list[ClosableMemory] = []

    def factory(key: str) -> Store:
        built.append(ClosableMemory())
        return Store(built[-1], meter)

    arm = Mem0Arm(cfg["arms"]["B"], cfg["retrieval"], meter, None, store_factory=factory)
    first = arm.store("a")
    arm._stored_text["a"] = "cached"
    arm.release("a")
    assert built[0].vector_store.client.closed and built[0].closed
    assert "a" not in arm._stores and "a" not in arm._stored_text
    assert arm.store("a") is not first and len(built) == 2
    arm.release("never-built")  # no store: nothing to do


class ReleasingArm(FakeMemoryArm):
    concurrent_prepare = True

    def __init__(self) -> None:
        super().__init__()
        self.events: list[tuple[str, str]] = []

    def prepare(self, history):
        self.events.append(("prepare", history.history_id))
        return super().prepare(history)

    def context(self, item, history):
        self.events.append(("context", item.item_id))
        return super().context(item, history)

    def release(self, key: str) -> None:
        self.events.append(("release", key))


def _histories():
    # h1 and h2 share a store key (as-of checkpoints); h3 has its own.
    h1, h2, h3 = make_history("h1"), make_history("h2"), make_history("h3")
    h2.store_id = "h1"
    return {"h1": h1, "h2": h2, "h3": h3}


def _run(prices, budget, cfg, tmp_path, ingest_workers):
    _, reader, judge = build(prices, budget, cfg)
    arm = ReleasingArm()
    hs = _histories()
    run_chat(
        arm=arm, items=[make_item(h, n) for h in hs for n in range(2)], histories=hs,
        reader=reader, judge=judge, store=ResultStore(tmp_path / "res"), stage="pilot",
        run_id="r", ingest_workers=ingest_workers,
    )
    return arm.events, hs


def test_serial_run_releases_each_key_once_after_its_last_history(prices, budget, cfg, tmp_path):
    events, hs = _run(prices, budget, cfg, tmp_path, ingest_workers=1)
    releases = [e for e in events if e[0] == "release"]
    assert sorted(k for _, k in releases) == sorted({h.store_key for h in hs.values()})
    i = events.index(("release", hs["h1"].store_key))
    work = [e for e in events if e[0] != "release"]
    assert all(e in events[:i] for e in work if e[1].startswith(("h1", "h2")))  # both checkpoints done first
    assert ("prepare", "h2") in events[:i]


def test_concurrent_run_releases_each_key_once_after_its_chain(prices, budget, cfg, tmp_path):
    events, hs = _run(prices, budget, cfg, tmp_path, ingest_workers=2)
    for key, ids in ((hs["h1"].store_key, ("h1", "h2")), (hs["h3"].store_key, ("h3",))):
        assert events.count(("release", key)) == 1
        i = events.index(("release", key))
        assert not any(e[0] != "release" and e[1].startswith(ids) for e in events[i + 1 :])
