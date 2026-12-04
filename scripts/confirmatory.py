"""Registered H1 and H3 tests (PREREG Sections 1 and 6, amendment A7), and every pairwise
comparison on each benchmark's full question set.

H1: A - B >= -3 points on LongMemEval-S (non-inferiority). H3: C - B, same test. Sample: all 500
LongMemEval-S questions. Paired per-question differences; 10,000 bootstrap resamples of histories,
seed 0, percentile intervals. Holm across the two tests: the test with the larger 97.5% lower
limit is judged on its 97.5% interval; only if it clears the margin is the other judged on its
95% interval. Arm B's failed ingestions count as wrong (A6).

Full sets (A7): all of LoCoMo, LongMemEval-S and the 1,771 MemoryAgentBench questions, no
development exclusions. Paired on questions every arm answered (judge cut-offs are unanswered).
MemoryAgentBench uses the paper's metric: the pass test, or the judge where a source has none.
"""

from __future__ import annotations

import json
from collections import defaultdict

import numpy as np

R = "results/"
MARGIN = -3.0
B_REPS = 10_000
FILES = {
    "LongMemEval-S": {
        "A": "no_memory_longmemeval_20261009_110634.json",
        "B": "mem0_longmemeval_20261203_165143_merged.json",
        "C": "rag_longmemeval_20261009_144923_merged.json",
    },
    "LoCoMo": {
        "A": "no_memory_locomo_20261009_110627.json",
        "B": "mem0_locomo_20261201_151947.json",
        "C": "rag_locomo_20261009_144918.json",
    },
    "MemoryAgentBench": {
        "A": "no_memory_memoryagentbench_20261009_132956.json",
        "B": "mem0_memoryagentbench_20261201_153703.json",
        "C": "rag_memoryagentbench_20261009_151920_merged.json",
    },
}


def cases(bench: str, arm: str) -> dict[str, dict]:
    return {c["item_id"]: c for c in json.load(open(R + FILES[bench][arm]))["cases"]}


def score(c: dict, bench: str, arm: str) -> float | None:
    """1/0 for the primary metric, None if the question has no usable verdict."""
    if c["status"] != "ok":
        # Failed ingestion is a failure of arm B (A6); other non-answers are unanswered.
        return 0.0 if (bench, arm) == ("LongMemEval-S", "B") else None
    v = c.get("correct")
    if bench == "MemoryAgentBench" and c.get("native_match") is not None:
        v = c["native_match"]  # the paper's pass test; the LongMemEval-S copies use the judge
    return None if v is None else float(v)


def paired(bench: str, keep, arms: str = "ABC") -> tuple[list[str], dict[str, np.ndarray], np.ndarray]:
    """Questions where every listed arm has a score, with their cluster ids. The question list is
    arm B's run, which holds exactly the full set (MemoryAgentBench: the 1,771)."""
    data = {arm: cases(bench, arm) for arm in "ABC"}
    ids = [
        i for i in sorted(data["B"])
        if keep(data["B"][i]) and all(i in data[a] and score(data[a][i], bench, a) is not None
                                      for a in arms)
    ]
    s = {a: np.array([score(data[a][i], bench, a) for i in ids]) for a in arms}
    clusters = np.array([data["B"][i]["history_id"] for i in ids])
    return ids, s, clusters


def cluster_boot(diff: np.ndarray, clusters: np.ndarray, levels=(0.95, 0.975)) -> dict:
    """Percentile bootstrap of the pooled mean difference, resampling whole clusters."""
    names, inv = np.unique(clusters, return_inverse=True)
    sums = np.bincount(inv, weights=diff)
    counts = np.bincount(inv).astype(float)
    rng = np.random.default_rng(0)
    draws = rng.integers(0, len(names), size=(B_REPS, len(names)))
    stats = 100 * sums[draws].sum(1) / counts[draws].sum(1)
    out = {"diff": 100 * diff.mean(), "n": len(diff), "clusters": len(names),
           "p_noninf": float(np.mean(stats <= MARGIN))}  # one-sided p against the -3 margin
    for lv in levels:
        a = (1 - lv) / 2
        out[lv] = (float(np.quantile(stats, a)), float(np.quantile(stats, 1 - a)))
    return out


def verdict(ci: tuple[float, float], margin: float = MARGIN) -> str:
    if ci[0] > margin:
        return "non-inferior"
    if ci[1] < margin:
        return "inferiority demonstrated"
    return "inconclusive"


def fmt(r: dict, lv: float) -> str:
    lo, hi = r[lv]
    return f"{r['diff']:+.1f} [{lo:+.1f}, {hi:+.1f}]"


def lme(keep, label: str) -> dict:
    ids, s, cl = paired("LongMemEval-S", keep)
    res = {}
    for name, x, y in (("H1 (A - B)", "A", "B"), ("H3 (C - B)", "C", "B")):
        r = cluster_boot(s[x] - s[y], cl)
        r["acc"] = (100 * s[x].mean(), 100 * s[y].mean())
        r["discordance"] = 100 * float(np.mean(s[x] != s[y]))
        res[name] = r
    print(f"\n## LongMemEval-S, {label}: n = {len(ids)}")
    for name, r in res.items():
        print(f"{name}: acc {r['acc'][0]:.1f} vs {r['acc'][1]:.1f}, discordance {r['discordance']:.1f}%, "
              f"95% {fmt(r, 0.95)}, 97.5% {fmt(r, 0.975)}, non-inferiority p {r['p_noninf']:.4f}")
    return res


def holm(res: dict, margin: float = MARGIN) -> list[str]:
    first = max(res, key=lambda k: (res[k][0.975][0], k == "H1 (A - B)"))
    other = next(k for k in res if k != first)
    lines = [f"Step 1: {first} on 97.5%: {fmt(res[first], 0.975)} -> {verdict(res[first][0.975], margin)}"]
    if res[first][0.975][0] > margin:
        lines.append(f"Step 2: {other} on 95%: {fmt(res[other], 0.95)} -> {verdict(res[other][0.95], margin)}")
    else:
        lines.append(f"Step 2 not run: {first} did not clear the margin, so no non-inferiority claim "
                     f"for either test ({other} 95%: {fmt(res[other], 0.95)}, "
                     f"unadjusted outcome {verdict(res[other][0.95], margin)})")
    return lines


def power(d: float, n: int) -> str:
    from statistics import NormalDist
    nd = NormalDist()
    out = []
    for z, lv in ((1.960, "95%"), (2.241, "97.5%")):
        se = 100 * (d / 100 / n) ** 0.5
        out.append(f"{lv}: expected lower limit {-z * se:+.2f}, power {nd.cdf((3 - z * se) / se):.0%}")
    return "; ".join(out)


if __name__ == "__main__":
    print("# Confirmatory: LongMemEval-S, all 500 (PREREG A7)")
    res = lme(lambda c: True, "all 500")
    print("\nHolm:")
    for line in holm(res):
        print(" ", line)
    for name, r in res.items():
        print(f"Power at measured discordance ({name}, true difference 0): {power(r['discordance'], r['n'])}")

    print("\n# Sensitivity (registered, exploratory)")
    for m in (-2.0, -5.0):
        print(f"\nMargin {-m:.0f} points:")
        for line in holm(res, m):
            print(" ", line)
    lme(lambda c: c["category"] != "single-session-assistant", "without single-session-assistant")

    print("\n# Full sets, all arms (history-clustered, 95%)")
    for bench, keep, label in (
        ("LoCoMo", lambda c: True, "all 1,986, judge"),
        ("LoCoMo", lambda c: c["category"] != "cat5", "categories 1-4, judge"),
        ("LoCoMo", lambda c: c["category"] == "cat5", "category 5 (adversarial), judge"),
        ("LongMemEval-S", lambda c: True, "all 500, judge"),
        ("MemoryAgentBench", lambda c: True, "all 1,771, paper metric"),
    ):
        ids, s, cl = paired(bench, keep)
        print(f"\n{bench}, {label}: n = {len(ids)}, clusters = {len(set(cl))}; "
              f"A {100*s['A'].mean():.1f}, B {100*s['B'].mean():.1f}, C {100*s['C'].mean():.1f}")
        for name, x, y in (("A - B", "A", "B"), ("C - B", "C", "B"), ("A - C", "A", "C")):
            print(f"  {name}: {fmt(cluster_boot(s[x] - s[y], cl), 0.95)}")

    print("\n# A vs C only (questions both answered; RESULTS Section 2)")
    for bench, keep, label in (
        ("LoCoMo", lambda c: True, "all 1,986"),
        ("LoCoMo", lambda c: c["category"] != "cat5", "categories 1-4"),
        ("LongMemEval-S", lambda c: True, "all 500"),
        ("MemoryAgentBench", lambda c: True, "all 1,771"),
    ):
        ids, s, cl = paired(bench, keep, "AC")
        print(f"{bench}, {label}: n = {len(ids)}; A {100*s['A'].mean():.1f}, C {100*s['C'].mean():.1f}, "
              f"A - C {fmt(cluster_boot(s['A'] - s['C'], cl), 0.95)}")



def slice_rows(bench: str, slices) -> list[str]:
    """Markdown rows for RESULTS Section 2: per slice, the three arms on the questions all three
    answered, with A - B, C - B and A - C and their history-clustered 95% intervals."""
    rows = []
    for label, keep in slices:
        ids, s, cl = paired(bench, keep)
        d = {k: cluster_boot(s[x] - s[y], cl) for k, x, y in (("AB", "A", "B"), ("CB", "C", "B"), ("AC", "A", "C"))}
        cells = [label, f"{len(ids):,}", f"{len(set(cl)):,}",
                 *(f"{100 * s[a].mean():.1f}" for a in "ABC"), *(fmt(d[k], 0.95) for k in ("AB", "CB", "AC"))]
        rows.append("| " + " | ".join(cells) + " |")
    return rows


def section2() -> None:
    lc = {"cat1": "1, multi-hop", "cat2": "2, temporal", "cat3": "3, open-domain", "cat4": "4, single-hop",
          "cat5": "5, adversarial (must abstain)"}
    lme_types = ["knowledge-update", "single-session-user", "single-session-assistant",
                 "single-session-preference", "temporal-reasoning", "multi-session"]
    is_lme_copy = lambda c: "longmemeval" in c["history_id"]
    tables = {
        "headline": [
            ("LoCoMo", [("LoCoMo, all categories", lambda c: True),
                        ("LoCoMo, categories 1 to 4", lambda c: c["category"] != "cat5")]),
            ("LongMemEval-S", [("LongMemEval-S", lambda c: True)]),
            ("MemoryAgentBench", [("MemoryAgentBench, all 1,771", lambda c: True)]),
        ],
        "locomo": [("LoCoMo", [(v, lambda c, k=k: c["category"] == k) for k, v in lc.items()])],
        "longmemeval": [("LongMemEval-S", [(t, lambda c, t=t: c["category"] == t) for t in lme_types])],
        "mab": [("MemoryAgentBench", [
            ("Accurate Retrieval (without LongMemEval-S copies)",
             lambda c: c["category"] == "Accurate_Retrieval" and not is_lme_copy(c)),
            ("Accurate Retrieval, LongMemEval-S copies (judge)",
             lambda c: c["category"] == "Accurate_Retrieval" and is_lme_copy(c)),
            ("Conflict Resolution", lambda c: c["category"] == "Conflict_Resolution"),
            ("Long-Range Understanding (DetectiveQA)", lambda c: c["category"] == "Long_Range_Understanding"),
            ("Test-Time Learning (classification)", lambda c: c["category"] == "Test_Time_Learning"),
        ])],
    }
    for name, groups in tables.items():
        print(f"\n### {name}\n")
        for bench, slices in groups:
            print("\n".join(slice_rows(bench, slices)))
