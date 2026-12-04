"""Per-arm, per-slice metric tables for RESULTS.md from the full runs of each arm.

Judge uses the questions the judge graded; Native uses the questions that have a pass test
(the LongMemEval-S copies inside MemoryAgentBench have none). Questions without an answer (judge cut-offs) are left out of every denominator, as in RESULTS
2b, except arm B on LongMemEval-S, where failed ingestion is scored as wrong (PREREG A6).
MemoryAgentBench is restricted to the paper's 1,771-question set (PREREG A4), taken from the
Mem0 run, which ran exactly that set.
"""

import json
import math
import re
import sys
from collections import Counter

R = "results/"
RUNS = {
    "LoCoMo": {
        "A, no memory": "no_memory_locomo_20261009_110627.json",
        "C, RAG": "rag_locomo_20261009_144918.json",
        "B, Mem0": "mem0_locomo_20261201_151947.json",
    },
    "LongMemEval-S": {
        "A, no memory": "no_memory_longmemeval_20261009_110634.json",
        "C, RAG": "rag_longmemeval_20261009_144923_merged.json",
        "B, Mem0": "mem0_longmemeval_20261203_165143_merged.json",
    },
    "MemoryAgentBench": {
        "A, no memory": "no_memory_memoryagentbench_20261009_132956.json",
        "C, RAG": "rag_memoryagentbench_20261009_151920_merged.json",
        "B, Mem0": "mem0_memoryagentbench_20261201_153703.json",
    },
}
FAILURES_COUNT = {("LongMemEval-S", "B, Mem0")}  # PREREG A6


def words(s: str) -> list[str]:
    return re.findall(r"\w+", s.lower())


def bleu1(pred: str, gold: str) -> float:
    p, g = words(pred), words(gold)
    if not p or not g:
        return 0.0
    gc = Counter(g)
    clipped = sum(min(n, gc[w]) for w, n in Counter(p).items())
    bp = 1.0 if len(p) > len(g) else math.exp(1 - len(g) / len(p))
    return bp * clipped / len(p)


def load(bench: str, arm: str, keep: set[str] | None) -> list[dict]:
    cases = json.load(open(R + RUNS[bench][arm]))["cases"]
    if keep is not None:
        cases = [c for c in cases if c["item_id"] in keep]
    if (bench, arm) in FAILURES_COUNT:
        return cases
    return [c for c in cases if c["status"] == "ok"]


def source(c: dict) -> str:
    # accurate_retrieval-ruler_qa1_197K-r00 -> ruler_qa1_197K
    return c["history_id"].split("-", 1)[1].rsplit("-r", 1)[0].strip("-")


def metrics(cases: list[dict], native: bool) -> list[str]:
    n = len(cases)
    scored = [c for c in cases if c.get("token_f1") is not None or
              (c["status"] != "ok" and not c["item_id"].endswith("_abs"))]
    pct = lambda v, d: f"{100 * v / d:.1f}" if d else "n/a"
    # Judge: questions the judge graded (a failed question counts as graded wrong).
    judged = [c for c in cases if c.get("correct") is not None or c["status"] != "ok"]
    row = [f"{n:,}", f"{len(scored):,}", pct(sum(c.get("correct") is True for c in judged), len(judged))]
    for key in ("token_f1", "bleu", "exact_match", "substring_match"):
        if key == "bleu":
            tot = sum(max((bleu1(c.get("answer") or "", g) for g in c["gold"]), default=0.0)
                      for c in scored if c["status"] == "ok")
        else:
            tot = sum(float(c.get(key) or 0) for c in scored)
        row.append(pct(tot, len(scored)))
    if native:
        # Native: only questions with a pass test (not the LongMemEval-S copies).
        has = [c for c in cases if c.get("native_match") is not None]
        row.append(pct(sum(c["native_match"] is True for c in has), len(has)))
    return row


def pivot(bench: str, slicer, columns: list[tuple[str, str | None]]) -> str:
    """One table per benchmark: question types across, metric and arm down.
    columns: (header, slice value or None for all questions)."""
    native = bench == "MemoryAgentBench"
    keep = None
    if native:
        keep = {c["item_id"] for c in json.load(open(R + RUNS[bench]["B, Mem0"]))["cases"]}
    data = {arm: load(bench, arm, keep) for arm in ("A, no memory", "B, Mem0", "C, RAG")}
    names = ["n", "n scored", "Judge", "F1", "BLEU-1", "EM", "Contain"] + (["Native"] if native else [])
    cells = {arm: [metrics(cs if v is None else [c for c in cs if slicer(c) == v], native)
                   for _, v in columns] for arm, cs in data.items()}
    head = ["Metric", "Arm", *(h for h, _ in columns)]
    lines = ["| " + " | ".join(head) + " |", "| " + " | ".join("---" for _ in head) + " |"]
    for m, name in enumerate(names):
        for k, arm in enumerate(data):
            label = f"**{name}**" if k == 0 else ""
            lines.append("| " + " | ".join([label, arm.split(",")[0], *(col[m] for col in cells[arm])]) + " |")
    return "\n".join(lines)


def pivots() -> dict[str, str]:
    lc = [("All", None), ("Multi-hop", "cat1"), ("Temporal", "cat2"), ("Open-domain", "cat3"),
          ("Single-hop", "cat4"), ("Adversarial", "cat5")]
    lme = [("All", None), ("Knowledge update", "knowledge-update"), ("Multi-session", "multi-session"),
           ("Temporal", "temporal-reasoning"), ("Single-session user", "single-session-user"),
           ("Single-session assistant", "single-session-assistant"),
           ("Single-session preference", "single-session-preference")]
    mab = [("All", None), ("Accurate Retrieval", "Accurate_Retrieval"),
           ("Conflict Resolution", "Conflict_Resolution"),
           ("Long-Range Understanding", "Long_Range_Understanding"), ("Test-Time Learning", "Test_Time_Learning")]
    return {
        "LoCoMo": pivot("LoCoMo", lambda c: c["category"], lc),
        "LongMemEval-S": pivot("LongMemEval-S", lambda c: c["category"], lme),
        "MemoryAgentBench": pivot("MemoryAgentBench", lambda c: c["category"], mab),
    }


def source_native() -> str:
    """MemoryAgentBench per source: sources down, arms across, the paper's metric."""
    keep = {c["item_id"] for c in json.load(open(R + RUNS["MemoryAgentBench"]["B, Mem0"]))["cases"]}
    data = {arm: load("MemoryAgentBench", arm, keep) for arm in ("A, no memory", "B, Mem0", "C, RAG")}
    srcs = sorted({(c["category"], source(c)) for c in data["B, Mem0"]})
    lines = ["| Competency | Source | n | A | B | C |", "| --- | --- | --- | --- | --- | --- |"]
    for cat, src in srcs:
        vals = []
        for cs in data.values():
            sub = [c for c in cs if source(c) == src]
            v = [c.get("native_match") if c.get("native_match") is not None else c.get("correct") for c in sub]
            v = [x for x in v if x is not None]
            vals.append(f"{100 * sum(v) / len(v):.1f}")
        ns = [sum(1 for c in cs if source(c) == src) for cs in data.values()]
        n = str(ns[0]) if len(set(ns)) == 1 else f"{ns[0]} (B {ns[1]})"
        lines.append(f"| {cat.replace('_', ' ')} | `{src}` | {n} | " + " | ".join(vals) + " |")
    return "\n".join(lines)


if __name__ == "__main__":
    for name, tbl in pivots().items():
        print(f"### {name}\n\n{tbl}\n")
    print(source_native())
