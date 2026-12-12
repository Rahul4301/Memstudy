# Results

Three arms answer every question of three benchmarks with the same reader (`gpt-6-luna`, effort
none) and judge (`gpt-5-nano`): **A**, no memory (the whole history in context, cached);
**B**, Mem0; **C**, plain RAG. Coverage: all 1,986 LoCoMo questions, all 500 LongMemEval-S
questions, and 1,771 of MemoryAgentBench's 2,071 (InfBench Sum and recsys, 300 questions, excluded
by design; PREREG A3 and Section 2). No development subsets are dropped (PREREG A7).
Last updated 2026-12-11 (offline corrections; no new model evaluations). How the runs were fixed and graded is in [NOTES.md](NOTES.md).

## Summary

| Benchmark | Questions | A, no memory | B, Mem0 | C, RAG |
| --- | --- | --- | --- | --- |
| LoCoMo, categories 1–4 | 1,519 | **78.3** | 76.3 | 78.2 |
| LoCoMo, category 5 (must abstain) | 446 | 46.6 | **68.2** | 41.0 |
| LongMemEval-S | 500 | 70.6 | 71.6 | **76.4** |
| MemoryAgentBench | 1,770 | **75.0** | 41.4 | 69.0 |
| MemoryAgentBench, the paper's primary set (EventQA, RULER, Conflict Resolution) | 900 | **70.0** | 53.3 | 62.6 |

Accuracy (%) on the questions all three arms answered (the few judge cut-offs are the only gaps;
Section 5). Judge verdict on LoCoMo and LongMemEval-S; on MemoryAgentBench its own metric per
source, with an LLM judge for its repackaged LongMemEval questions (the paper's judge is GPT-4o;
ours is the study judge, gpt-5-nano).

- **H3 holds**: RAG is non-inferior to Mem0 on LongMemEval-S (+4.8 points, 97.5% interval
  [+0.2, +9.2]), and its interval lies above zero.
- **H1 is inconclusive**: no detectable difference between full context and Mem0 on
  LongMemEval-S (−1.0 points, 95% interval [−5.4, +3.4]), but a loss of more than 3 points is not
  ruled out. The test had about 27% power.
- **Where Mem0 scores lower** (descriptive; the tables do not show whether extraction, retrieval
  or answering is responsible): LongMemEval-S single-session-assistant (78.6 vs 98.2 for both
  other arms) and knowledge-update (76.9 vs 94.9 and 82.1), and MemoryAgentBench Test-Time
  Learning (7.8 vs 90.2 and 85.2).
- **Where Mem0 scores higher**: LoCoMo category 5, where the right answer is to decline (68.2 vs
  46.6 and 41.0), and LongMemEval-S temporal reasoning (72.9 vs 54.1 and 65.4).
- **RAG vs full context**: RAG is ahead on LongMemEval-S multi-session (+15.0) and temporal
  reasoning (+11.3); full context is ahead on knowledge-update (+12.8) and MemoryAgentBench
  Accurate Retrieval (+8.7).
- **Configured-rate cost estimates**: cached full context was cheapest on LoCoMo (short histories, about
  18K tokens, about 200 questions each). RAG was cheapest on LongMemEval-S and MemoryAgentBench,
  where histories are long (about 100K and 260K tokens). Mem0 cost most on LongMemEval-S, where
  every history is ingested for a single question.

---

## 1. Registered tests: H1 and H3 (LongMemEval-S, all 500 questions)

| Test | A or C | B, Mem0 | Difference | 95% interval | 97.5% interval | Outcome |
| --- | --- | --- | --- | --- | --- | --- |
| H1: A − B | 70.6 | 71.6 | −1.0 | [−5.4, +3.4] | [−6.0, +4.2] | **inconclusive** |
| H3: C − B | 76.4 | 71.6 | +4.8 | [+1.0, +8.6] | [+0.2, +9.2] | **non-inferior** |

Paired per-question judge verdicts; 10,000 bootstrap resamples of histories (seed 0); 3-point
non-inferiority margin; Holm across the two tests at one-sided family α = 0.025 (PREREG Sections
1 and 6). Non-inferiority p-values against −3: H3 p < 0.001, H1 p = 0.20. H3, the smaller p
(and the larger 97.5% lower limit, the ordering PREREG registers; both agree here), was judged
first at one-sided α = 0.0125 (the 97.5% interval) and is non-inferior. H1 was then judged at
α = 0.025 (the 95% interval), which contains −3, so it is inconclusive. Mem0's 5 failed
ingestions count as wrong (PREREG A6).

**Power.** The arms disagree on 24.6% (H1) and 19.6% (H3) of questions, beyond the range where
the registered power curve keeps the expected lower limit above −3. At a true difference of
zero, power is about 27% (H1) and 33% (H3) at the 95% level, and 19% and 23% at the 97.5% level.
H1 was judged at the 95% level.

**Sensitivity (registered, exploratory).**

| Variant | n | H1: A − B, 95% | H3: C − B, 95% | Outcome |
| --- | --- | --- | --- | --- |
| Margin 2 points | 500 | −1.0 [−5.4, +3.4] | +4.8 [+1.0, +8.6] | same |
| Margin 5 points | 500 | −1.0 [−5.4, +3.4] | +4.8 [+1.0, +8.6] | same (H1's −5.4 is just past −5) |
| Without single-session-assistant | 444 | −3.6 [−8.1, +0.9] | +2.9 [−1.1, +7.0] | H3 non-inferior (97.5%: [−1.8, +7.4]; p = 0.002), H1 inconclusive (p = 0.60) |

---

## 2. By question type

All three arms on the questions they all answered. Differences in points, with 95% intervals that
resample whole histories. LoCoMo (10 conversations) and MemoryAgentBench (29 contexts) have few
clusters, so their intervals undercover. Exploratory except H1 and H3.

### LoCoMo (10 conversations)

| Category | Questions | Clusters | A | B | C | A − B | C − B | A − C |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1, multi-hop | 276 | 10 | 54.3 | 57.2 | 56.9 | −2.9 [−7.8, +3.1] | −0.4 [−5.9, +5.8] | −2.5 [−8.7, +2.6] |
| 2, temporal | 310 | 10 | 74.5 | 78.4 | 78.4 | −3.9 [−9.5, +2.7] | +0.0 [−4.7, +5.2] | −3.9 [−6.8, −0.7] |
| 3, open-domain | 94 | 9 | 52.1 | 41.5 | 54.3 | +10.6 [+3.7, +18.4] | +12.8 [+7.8, +18.3] | −2.1 [−8.9, +4.9] |
| 4, single-hop | 839 | 10 | 90.5 | 85.7 | 87.8 | +4.8 [+2.1, +7.7] | +2.1 [−0.3, +5.2] | +2.6 [+0.2, +4.7] |
| 5, adversarial (must abstain) | 446 | 10 | 46.6 | 68.2 | 41.0 | −21.5 [−29.6, −13.4] | −27.1 [−32.3, −21.6] | +5.6 [+0.6, +10.7] |

- Mem0's own judge prompt (secondary, categories 1 to 4, 1,518 questions): A 87.5, B 84.7,
  C 86.6. It is more lenient than the study judge, and is reported only so these numbers can sit
  beside published Mem0 and Zep LoCoMo results.

### LongMemEval-S (500 histories, one question each)

| Type | Questions | A | B | C | A − B | C − B | A − C |
| --- | --- | --- | --- | --- | --- | --- | --- |
| knowledge-update | 78 | 94.9 | 76.9 | 82.1 | +17.9 [+10.3, +26.9] | +5.1 [−2.6, +12.8] | +12.8 [+6.4, +20.5] |
| single-session-user | 70 | 97.1 | 92.9 | 98.6 | +4.3 [−2.9, +11.4] | +5.7 [+0.0, +12.9] | −1.4 [−7.1, +2.9] |
| single-session-assistant | 56 | 98.2 | 78.6 | 98.2 | +19.6 [+8.9, +30.4] | +19.6 [+8.9, +30.4] | 0.0 [−5.4, +5.4] |
| single-session-preference | 30 | 33.3 | 50.0 | 43.3 | −16.7 [−36.7, 0.0] | −6.7 [−23.3, +10.0] | −10.0 [−26.7, +6.7] |
| temporal-reasoning | 133 | 54.1 | 72.9 | 65.4 | −18.8 [−27.8, −9.8] | −7.5 [−15.8, +0.8] | −11.3 [−19.5, −2.3] |
| multi-session | 133 | 55.6 | 57.9 | 70.7 | −2.3 [−11.3, +6.8] | +12.8 [+4.5, +21.1] | −15.0 [−23.3, −6.8] |

### MemoryAgentBench

| Competency | Questions | Contexts | A | B | C | A − B | C − B | A − C |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Accurate Retrieval (EventQA, RULER) | 700 | 7 | 84.3 | 61.4 | 75.6 | +22.9 [+12.9, +32.4] | +14.1 [+6.1, +21.3] | +8.7 [+4.9, +13.3] |
| Accurate Retrieval, repackaged LongMemEval (judge) | 299 | 5 | 63.2 | 55.9 | 59.2 | +7.4 [+4.7, +10.7] | +3.3 [+0.0, +7.7] | +4.0 [+1.7, +6.3] |
| Conflict Resolution | 200 | 2 (1 distinct document) | 20.0 | 25.0 | 17.0 | −5.0 (2 contexts; no usable interval) | −8.0 (no usable interval) | +3.0 (no usable interval) |
| Long-Range Understanding (DetectiveQA) | 71 | 10 | 81.7 | 66.2 | 77.5 | +15.5 [+5.8, +25.7] | +11.3 [−1.5, +21.4] | +4.2 [−4.4, +13.8] |
| Test-Time Learning (classification) | 500 | 5 | 90.2 | 7.8 | 85.2 | +82.4 [+66.8, +95.2] | +77.4 [+56.4, +93.2] | +5.0 [−0.2, +12.2] |

The 7 EventQA and RULER contexts are 5 EventQA novels (100 questions each) and 2 RULER
documents. The repackaged LongMemEval questions are MemoryAgentBench's own regrouping of 300
LongMemEval-S questions into 5 long chat histories (about 355K tokens, 60 questions each); they
repeat questions from our LongMemEval-S run, so they are shown on their own row. The two Conflict
Resolution contexts are the same document, so that row has no usable interval.

Per source (full table in Section 3; most sources are one context, too few to resample): the
largest gaps favour A on the longest documents, `eventqa_full` (A 86.6, B 56.4, C 76.4) and
`ruler_qa2_421K` (72.0, 67.0, 63.0). Mem0 scores 0 on three of the five classification sources
(banking77, clinic150, NLU). Multi-hop fact consolidation at 262K is near zero for every arm
(4.0, 3.0, 1.0).

---

## 3. All metrics

### Corrected containment diagnostic (December 11, 2026)

Recounted from saved answers, with no changes to model answers or primary judge verdicts.
The matcher now preserves single-digit quantities, normalizes cardinal words zero through 99,
and preserves comma-separated thousands. This diagnostic is separate from the substring-based
**Contain** rows below. It is not a replacement for the benchmark graders or human validation.

Gold answers are restricted to at most five normalized words, abstention questions are excluded,
and all comparisons use the same questions across arms. The five failed Mem0 LongMemEval-S
ingestions count as wrong when they fall in a selected subset. Numeric repairs change 22 LoCoMo
and 127 LongMemEval-S arm/question diagnostic decisions.

| Benchmark | Paired questions | FC agreement | Mem0 agreement | RAG agreement |
| --- | --- | --- | --- | --- |
| LoCoMo | 1,048 | 83.9% | 81.3% | 85.4% |
| LongMemEval-S | 337 | 91.1% | 92.6% | 92.9% |

Agreement does not establish judge accuracy: containment ignores semantic contradictions,
paraphrases and benchmark-specific tolerances. In particular, the official temporal judge can
accept an off-by-one duration while exact numeric containment rejects it.

Selected LongMemEval-S sensitivity results below are **on identical short-answer subsets**, not
comparisons of full-sample judge scores with smaller containment samples. Intervals resample
whole histories 10,000 times, seed 0; exploratory and unadjusted.

| Type | n | Pair | Judge difference [95% CI] | Corrected containment difference [95% CI] |
| --- | --- | --- | --- | --- |
| temporal-reasoning | 69 | FC − Mem0 | -18.8 [-31.9, -5.8] | -10.1 [-23.2, +2.9] |
| temporal-reasoning | 69 | FC − RAG | -15.9 [-29.0, -2.9] | -11.6 [-23.2, +0.0] |
| knowledge-update | 64 | FC − RAG | +9.4 [+3.1, +17.2] | +7.8 [+1.6, +14.1] |
| multi-session | 111 | RAG − Mem0 | +12.6 [+3.6, +21.6] | +10.8 [+1.8, +20.7] |

The temporal Mem0–FC lead is +18.8 [5.8, 31.9] under the judge and +10.1 [−2.9, 23.2] under
containment. It is therefore grader-dependent; the old blanket claim that rescoring changes no
conclusion is removed. RAG's multi-session advantage and FC's update advantage retain positive
intervals against the named comparator under both rules on these subsets.

**Spot checks of saved answers.** `conv-26-0075` has gold `3`; “Melanie has three children” now
matches. `gpt4_21adecb5` has gold `6 months`; “Not enough information to determine the number of
months” no longer passes merely because `months` matches. `92a0aa75` has gold `1 year and 5 months`;
“3 years and 9 months” is now rejected. These checks repair diagnostic errors without relabeling
primary judge outputs.

**Exploratory evidence.** FC−RAG LoCoMo single-hop has 7 conversation wins/2 losses/1 tie
(two-sided sign p=0.180); FC−RAG adversarial and RAG−FC temporal each have 7/3 (p=0.344).
Mem0 beats each baseline on adversarial questions in 10/10 conversations (p=0.002). These
checks support cautious pairwise descriptions rather than declaring a unique best method.

**Additional sensitivity checked with Claude Opus 5.5.** On 60 paired short-answer LoCoMo
open-domain questions, RAG−Mem0 is +16.7 [9.5,24.6] under the judge and +8.3 [−1.5,17.2]
under containment. FC−Mem0 is +15.0 [6.8,24.1] and +6.7 [0.0,15.2]. The open-domain and
both temporal comparisons must therefore be qualified; no claim of full-paper grading
robustness is made. LoCoMo containment accuracy is 60.5–67.4%, compared with judge78.1–80.9%
on the same1048-question subset. This is sensitivity to a lexical diagnostic, not a human
validation or proof that the judge is wrong.

**Aggregation.** Table IV's MAB accurate-retrieval comparisons pool 999 questions: FC 78.0%,
Mem0 59.8%, RAG 70.7%; FC−RAG +7.3 and FC−Mem0 +18.2. They differ from Table II's equally
weighted source averages. Main benchmark scores and primary bootstrap intervals are unchanged.

Each arm's own answered questions (not paired). All figures are percentages.

- **n**: questions the arm answered (the denominator for Judge and Native; on MemoryAgentBench
  the judge left a few answers ungraded, A 6 and C 1, so its Judge row uses 1,765 and 1,770). Judge cut-offs are
  left out (Section 5); B's 5 failed LongMemEval-S ingestions are counted as wrong (PREREG A6).
- **n scored**: of those, the questions with a short gold answer, the denominator for F1,
  BLEU-1, EM and Contain. Abstention questions have none (LoCoMo adversarial, LongMemEval-S
  `_abs`), so they get Judge only.
- **Judge**: GPT-5 nano verdict, primary on LoCoMo and LongMemEval-S. **Native**: MemoryAgentBench's
  own metric per source, primary there (substring match, label or option accuracy); the 300
  repackaged LongMemEval questions have none and are left out of Native.
- **F1**: token overlap with the best gold answer. **BLEU-1**: clipped unigram precision with
  brevity penalty (exploratory, not registered; Mem0's paper calls it B1). **EM**: exact match after
  normalization. **Contain**: the gold answer appears in the reply. Overlap metrics punish a
  correct but long answer; read them as secondary.

### LoCoMo

| Metric | Arm | All | Multi-hop | Temporal | Open-domain | Single-hop | Adversarial |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **n** | A | 1,980 | 280 | 317 | 96 | 841 | 446 |
|  | B | 1,978 | 279 | 318 | 95 | 840 | 446 |
|  | C | 1,977 | 280 | 316 | 95 | 840 | 446 |
| **n scored** | A | 1,534 | 280 | 317 | 96 | 841 | 0 |
|  | B | 1,532 | 279 | 318 | 95 | 840 | 0 |
|  | C | 1,531 | 280 | 316 | 95 | 840 | 0 |
| **Judge** | A | 70.9 | 53.9 | 74.1 | 51.0 | 90.4 | 46.6 |
|  | B | 74.4 | 57.3 | 78.6 | 41.1 | 85.6 | 68.2 |
|  | C | 69.8 | 56.8 | 78.5 | 53.7 | 87.9 | 41.0 |
| **F1** | A | 48.0 | 38.6 | 43.4 | 19.7 | 56.1 | n/a |
|  | B | 47.4 | 37.1 | 58.6 | 18.9 | 49.8 | n/a |
|  | C | 49.8 | 38.2 | 48.0 | 25.7 | 57.0 | n/a |
| **BLEU-1** | A | 40.3 | 31.9 | 34.0 | 16.4 | 48.2 | n/a |
|  | B | 41.3 | 31.0 | 52.4 | 17.1 | 43.2 | n/a |
|  | C | 42.2 | 31.6 | 38.6 | 21.8 | 49.5 | n/a |
| **EM** | A | 14.7 | 6.1 | 6.9 | 3.1 | 21.9 | n/a |
|  | B | 16.4 | 6.5 | 20.1 | 6.3 | 19.5 | n/a |
|  | C | 16.4 | 6.8 | 7.3 | 8.4 | 23.9 | n/a |
| **Contain** | A | 38.1 | 20.4 | 32.2 | 21.9 | 48.2 | n/a |
|  | B | 34.6 | 19.7 | 34.0 | 18.9 | 41.5 | n/a |
|  | C | 39.3 | 20.4 | 35.1 | 24.2 | 48.9 | n/a |

The F1 and BLEU-1 above use `memstudy.scoring` (SQuAD-style normalization: punctuation and
articles removed, token multisets, best gold). The paper's Table I instead follows Mem0's
evaluation so it can sit beside Mem0's Table 1: F1 on lowercased token sets after replacing
`. , ! ?` with spaces; BLEU-1 is nltk `sentence_bleu` (weights 1,0,0,0, smoothing method1) on
`word_tokenize`; gold is the raw answer string. Same cases (each arm's answered, scored
questions), recomputed from the result files on 2026-12-11. J is the Mem0-judge-prompt verdict
(`correct_mem0`).

| Mem0-style | Arm | Cats 1-4 | Multi-hop | Temporal | Open-domain | Single-hop |
| --- | --- | --- | --- | --- | --- | --- |
| **F1** | A | 46.56 | 37.35 | 42.89 | 18.64 | 54.19 |
|  | B | 46.46 | 36.58 | 58.20 | 18.23 | 48.49 |
|  | C | 48.15 | 37.68 | 47.05 | 23.61 | 54.83 |
| **BLEU-1** | A | 34.16 | 29.11 | 30.19 | 13.43 | 39.71 |
|  | B | 34.83 | 28.15 | 44.36 | 14.80 | 35.71 |
|  | C | 35.64 | 28.98 | 33.59 | 18.51 | 40.56 |
| **J (Mem0 prompt)** | A | 87.22 | 87.86 | 76.03 | 61.46 | 94.17 |
|  | B | 84.52 | 87.41 | 79.56 | 54.74 | 88.81 |
|  | C | 86.54 | 85.71 | 78.48 | 65.26 | 92.26 |

Category names follow LoCoMo's definitions (cat1 multi-hop, cat2 temporal, cat3 open-domain,
cat4 single-hop). Mem0's paper labels the same categories differently: its "Single-Hop",
"Multi-Hop" and "Open Domain" columns are cat1, cat3 and cat4. Weighting its per-column J by the
category counts (282/321/96/841) reproduces its overall 66.88 only with that assignment.

### LongMemEval-S

| Metric | Arm | All | Knowledge update | Multi-session | Temporal | Single-session user | Single-session assistant | Single-session preference |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **n** | A | 500 | 78 | 133 | 133 | 70 | 56 | 30 |
|  | B | 500 | 78 | 133 | 133 | 70 | 56 | 30 |
|  | C | 500 | 78 | 133 | 133 | 70 | 56 | 30 |
| **n scored** | A | 470 | 72 | 121 | 127 | 64 | 56 | 30 |
|  | B | 470 | 72 | 121 | 127 | 64 | 56 | 30 |
|  | C | 470 | 72 | 121 | 127 | 64 | 56 | 30 |
| **Judge** | A | 70.6 | 94.9 | 55.6 | 54.1 | 97.1 | 98.2 | 33.3 |
|  | B | 71.6 | 76.9 | 57.9 | 72.9 | 92.9 | 78.6 | 50.0 |
|  | C | 76.4 | 82.1 | 70.7 | 65.4 | 98.6 | 98.2 | 43.3 |
| **F1** | A | 40.8 | 56.7 | 15.3 | 32.3 | 74.6 | 70.8 | 12.9 |
|  | B | 38.7 | 40.7 | 17.3 | 40.2 | 68.1 | 59.1 | 13.5 |
|  | C | 41.9 | 47.9 | 17.9 | 34.8 | 77.5 | 76.8 | 13.7 |
| **BLEU-1** | A | 33.3 | 47.1 | 10.6 | 23.2 | 65.9 | 64.5 | 7.3 |
|  | B | 30.9 | 31.6 | 13.0 | 27.7 | 60.5 | 53.8 | 9.9 |
|  | C | 34.1 | 38.2 | 12.8 | 24.2 | 69.8 | 70.1 | 8.2 |
| **EM** | A | 15.7 | 20.8 | 1.7 | 4.7 | 43.8 | 41.1 | 0.0 |
|  | B | 13.4 | 8.3 | 3.3 | 5.5 | 39.1 | 37.5 | 0.0 |
|  | C | 15.3 | 11.1 | 0.8 | 5.5 | 46.9 | 46.4 | 0.0 |
| **Contain** | A | 48.7 | 79.2 | 39.7 | 23.6 | 87.5 | 67.9 | 0.0 |
|  | B | 44.7 | 55.6 | 43.0 | 28.3 | 78.1 | 57.1 | 0.0 |
|  | C | 51.5 | 70.8 | 49.6 | 29.1 | 87.5 | 67.9 | 0.0 |

### MemoryAgentBench

| Metric | Arm | All | Accurate Retrieval | Conflict Resolution | Long-Range Understanding | Test-Time Learning |
| --- | --- | --- | --- | --- | --- | --- |
| **n** | A | 1,771 | 1,000 | 200 | 71 | 500 |
|  | B | 1,770 | 999 | 200 | 71 | 500 |
|  | C | 1,771 | 1,000 | 200 | 71 | 500 |
| **n scored** | A | 1,758 | 987 | 200 | 71 | 500 |
|  | B | 1,757 | 986 | 200 | 71 | 500 |
|  | C | 1,758 | 987 | 200 | 71 | 500 |
| **Judge** | A | 76.4 | 80.6 | 19.5 | 81.7 | 90.0 |
|  | B | 43.0 | 62.7 | 25.5 | 64.8 | 7.6 |
|  | C | 70.4 | 73.3 | 17.0 | 77.5 | 85.0 |
| **F1** | A | 61.9 | 70.6 | 22.0 | 65.4 | 60.1 |
|  | B | 36.0 | 52.5 | 24.9 | 54.8 | 5.2 |
|  | C | 57.0 | 64.4 | 18.0 | 66.7 | 56.8 |
| **BLEU-1** | A | 55.9 | 67.8 | 21.3 | 64.6 | 45.1 |
|  | B | 34.2 | 50.1 | 24.0 | 55.7 | 3.9 |
|  | C | 51.6 | 61.9 | 17.8 | 67.3 | 42.6 |
| **EM** | A | 37.1 | 58.8 | 19.5 | 46.5 | 0.0 |
|  | B | 27.3 | 40.9 | 23.0 | 43.7 | 0.0 |
|  | C | 33.6 | 52.6 | 17.0 | 52.1 | 0.0 |
| **Contain** | A | 71.3 | 71.9 | 20.0 | 73.2 | 90.4 |
|  | B | 37.2 | 52.7 | 25.0 | 62.0 | 7.8 |
|  | C | 65.6 | 65.2 | 17.0 | 67.6 | 85.4 |
| **Native** | A | 77.4 | 84.3 | 20.0 | 81.7 | 90.2 |
|  | B | 38.5 | 61.4 | 25.0 | 66.2 | 7.8 |
|  | C | 71.0 | 75.6 | 17.0 | 77.5 | 85.2 |

By source, MemoryAgentBench's metric (judge for the repackaged LongMemEval questions); each arm's
own answered questions:

| Competency | Source | n | A | B | C |
| --- | --- | --- | --- | --- | --- |
| Accurate Retrieval | `eventqa_full` | 500 | 86.6 | 56.4 | 76.4 |
| Accurate Retrieval | `longmemeval_s` | 300 (B 299) | 63.3 | 55.9 | 59.3 |
| Accurate Retrieval | `ruler_qa1_197K` | 100 | 85.0 | 81.0 | 84.0 |
| Accurate Retrieval | `ruler_qa2_421K` | 100 | 72.0 | 67.0 | 63.0 |
| Conflict Resolution | `factconsolidation_mh_262k` | 100 | 4.0 | 3.0 | 1.0 |
| Conflict Resolution | `factconsolidation_sh_262k` | 100 | 36.0 | 47.0 | 33.0 |
| Long Range Understanding | `detective_qa` | 71 | 81.7 | 66.2 | 77.5 |
| Test Time Learning | `icl_banking77_5900shot_balance` | 100 | 94.0 | 0.0 | 93.0 |
| Test Time Learning | `icl_clinic150_7050shot_balance` | 100 | 98.0 | 0.0 | 97.0 |
| Test Time Learning | `icl_nlu_8296shot_balance` | 100 | 92.0 | 0.0 | 86.0 |
| Test Time Learning | `icl_trec_coarse_6600shot_balance` | 100 | 86.0 | 14.0 | 88.0 |
| Test Time Learning | `icl_trec_fine_6400shot_balance` | 100 | 81.0 | 25.0 | 62.0 |

---

## 4. Cost and speed

| Benchmark | Questions per history | A, no memory | B, Mem0 | C, RAG |
| --- | --- | --- | --- | --- |
| LoCoMo | about 200 | **$1.28** (cache hit 99.4%) | $2.44 ($0.22 ingest) | $2.27 |
| LongMemEval-S | 1, histories about 100K tokens | $5.25 (one question per history, so no prompt reuse; 0% cached) | $21.21 (about $0.041 ingest per history) | **$1.59** ($1.18 ingest) |
| MemoryAgentBench | about 61, documents about 260K tokens | $11.65 (cache hit 98.6%) | $3.62 ($2.24 ingest) | **$1.72** (about $0.15 ingest, estimated) |

Costs on the reported questions, including ingestion. Mem0 LongMemEval-S is the ledger total: the
result files record $20.74 but leave out ingest calls that never finished (cut off by the
chat-stage cap, or the 5 failed histories). C's MemoryAgentBench ingest is estimated from the
ledger, which does not tag embedding calls by history. On MemoryAgentBench full context is dearer
than RAG despite 98.6% cache hits: re-reading about 260K cached tokens per question (half the
calls above the 272K long-context price) costs more than a 7K-token retrieval prompt.

Mean seconds per question, ingestion excluded: A 4.4 to 6.1, B 3.1 to 4.4, C 3.6 to 4.8.

### Break-even: questions per history before memory beats full context

Recomputed December 11, 2026 from saved token counts at GPT-6 Luna list prices, re-verified
against the pricing page (short and long context): per million tokens at or below 272K input,
$0.10 input, $0.50 output, $0.01 cached input, $0.125 30-minute cache write; above 272K,
$0.20 / $0.75 / $0.02 / $0.25 (input, cached and write x2, output x1.5). These are the rates
in `configs/prices.yaml` used during the runs, so logged ingestion costs need no repricing and
the medians below are exact for this cost model. (An interim edit priced output at $0.375 and
reported Mem0 crossovers as upper bounds, 77 instead of 78; that price was wrong and is reverted.)

FC pays ordinary input for one question; at two or more it pays one cache write followed by
warm reads. Memory pays its logged ingestion once, uncached retrieved context per question, and
question embedding. RAG embedding ingestion is recomputed from actual chunks when a local cache
made the logged cost zero. Q* is the smallest count from which memory remains strictly cheaper.
Medians are the low median over histories; intervals reflect history sampling only, not
uncertain prices or caching. Five failed Mem0 ingestions are excluded from its cost medians.

| History length | Histories | Benchmarks | Median tokens | RAG (n), warm cache | RAG (n), no cache | Mem0 (n), warm cache | Mem0 (n), no cache |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0K-100K | 13 | locomo 10, longmemeval 3 | 19,771 | (13) none [none, none]; Q≤3 only in 10/13 | (13) 1 [1, 1] | (13) none [none, none] | (13) 19 [18, 21] |
| 100K-200K | 511 | longmemeval 497, memoryagentbench 14 | 103,927 | (511) 1 [1, 1] | (511) 1 [1, 1] | (506) 78 [76, 79] | (506) 5 [5, 5] |
| 200K-300K | 4 | memoryagentbench 4 | 235,016 | (4) 1 | (4) 1 | (4) 49 | (4) 5 |
| 300K-400K | 5 | memoryagentbench 5 | 354,989 | (5) 1 | (5) 1 | (5) 2 | (5) 2 |
| 400K-500K | 3 | memoryagentbench 3 | 429,976 | (3) 1 | (3) 1 | (3) 3 | (3) 2 |
| 500K-600K | 1 | memoryagentbench 1 | 535,625 | (1) 1 | (1) 1 | (1) 2 | (1) 2 |
| 600K-700K | 1 | memoryagentbench 1 | 602,391 | (1) 1 | (1) 1 | (1) 2 | (1) 2 |
| 700K-800K | 1 | memoryagentbench 1 | 735,683 | (1) 1 | (1) 1 | (1) 2 | (1) 2 |
Break-even Q* = fewest questions per history from which the memory arm stays strictly cheaper than full context (low median over histories; 95% bootstrap interval over histories when n >= 10). "none": memory is not cheaper from any Q on. "Q≤m only in k/n": in k histories memory is cheaper only for the first m questions (median m). Warm cache: every question arrives within the cache lifetime. Judge cost excluded.

| Question category | Histories | Benchmarks | Median tokens | RAG (n), warm cache | RAG (n), no cache | Mem0 (n), warm cache | Mem0 (n), no cache |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Accurate_Retrieval | 12 | memoryagentbench 12 | 393,908 | (12) 1 [1, 1] | (12) 1 [1, 1] | (12) 2 [2, 2] | (12) 2 [2, 2] |
| Conflict_Resolution | 2 | memoryagentbench 2 | 268,023 | (2) 1 | (2) 1 | (2) 49 | (2) 5 |
| Long_Range_Understanding | 10 | memoryagentbench 10 | 118,129 | (10) 1 [1, 1] | (10) 1 [1, 1] | (10) 37 [31, 49] | (10) 3 [3, 4] |
| Test_Time_Learning | 5 | memoryagentbench 5 | 105,556 | (5) 1 | (5) 1 | (5) 41 | (5) 4 |
| cat1 | 10 | locomo 10 | 19,385 | (10) none [none, none]; Q≤3 only in 10/10 | (10) 1 [1, 1] | (10) none [none, none] | (10) 20 [18, 22] |
| cat2 | 10 | locomo 10 | 19,385 | (10) none [none, none]; Q≤3 only in 10/10 | (10) 1 [1, 1] | (10) none [none, none] | (10) 20 [18, 22] |
| cat3 | 9 | locomo 9 | 19,754 | (9) none; Q≤3 only in 9/9 | (9) 1 | (9) none | (9) 20 |
| cat4 | 10 | locomo 10 | 19,385 | (10) none [none, none]; Q≤3 only in 10/10 | (10) 1 [1, 1] | (10) none [none, none] | (10) 20 [18, 22] |
| cat5 | 10 | locomo 10 | 19,385 | (10) none [none, none]; Q≤3 only in 10/10 | (10) 1 [1, 1] | (10) none [none, none] | (10) 20 [18, 22] |
| knowledge-update | 78 | longmemeval 78 | 103,740 | (78) 1 [1, 1] | (78) 1 [1, 1] | (77) 73 [60, 79] | (77) 5 [5, 5] |
| multi-session | 133 | longmemeval 133 | 103,933 | (133) 1 [1, 1] | (133) 1 [1, 1] | (132) 76 [67, 79] | (132) 5 [5, 5] |
| single-session-assistant | 56 | longmemeval 56 | 104,179 | (56) 1 [1, 1] | (56) 1 [1, 1] | (56) 82 [79, 84] | (56) 5 [5, 5] |
| single-session-preference | 30 | longmemeval 30 | 104,374 | (30) 1 [1, 1] | (30) 1 [1, 1] | (30) 82 [79, 87] | (30) 5 [5, 5] |
| single-session-user | 70 | longmemeval 70 | 104,044 | (70) 1 [1, 1] | (70) 1 [1, 1] | (68) 55 [49, 65] | (68) 5 [5, 5] |
| temporal-reasoning | 133 | longmemeval 133 | 103,757 | (133) 1 [1, 1] | (133) 1 [1, 1] | (132) 80 [79, 82] | (132) 5 [5, 5] |
Break-even Q* = fewest questions per history from which the memory arm stays strictly cheaper than full context (low median over histories; 95% bootstrap interval over histories when n >= 10). "none": memory is not cheaper from any Q on. "Q≤m only in k/n": in k histories memory is cheaper only for the first m questions (median m). Warm cache: every question arrives within the cache lifetime. Judge cost excluded. Category rows: break-even if every question on the history were of that category; ingestion is charged once per history.

RAG is cheaper from the first question on every tested history of 97K tokens or more; on LoCoMo
it is cheaper only for the first one to four questions, then cached FC wins.

## 5. The runs

| Arm | Benchmark | File | Questions answered | Cost | Wall time |
| --- | --- | --- | --- | --- | --- |
| A | LoCoMo | `no_memory_locomo_20261009_110627.json` | 1,980 / 1,986 | $1.28 | 92 min |
| A | LongMemEval-S | `no_memory_longmemeval_20261009_110634.json` | 500 / 500 | $5.25 | 38 min |
| A | MemoryAgentBench | `no_memory_memoryagentbench_20261009_132956.json` | 1,771 / 1,771 (3,371 run) | $13.27 ($11.65 on the 1,771) | 46 min |
| C | LoCoMo | `rag_locomo_20261009_144918.json` | 1,977 / 1,986 | $2.27 | 41 min |
| C | LongMemEval-S | `rag_longmemeval_20261009_144923_merged.json` | 500 / 500 | $1.59 | 52 min |
| C | MemoryAgentBench | `rag_memoryagentbench_20261009_151920_merged.json` | 1,771 / 1,771 (3,371 run) | $3.12 ($1.57 reading and judging on the 1,771) | 37 min |
| B | LoCoMo | `mem0_locomo_20261201_151947.json` | 1,978 / 1,986 | $2.44 ($0.22 ingest) | 12 min |
| B | LongMemEval-S | `mem0_longmemeval_20261203_165143_merged.json` | 495 / 500 | $20.74 (mostly ingest) | 176 min (two parts) |
| B | MemoryAgentBench | `mem0_memoryagentbench_20261201_153703.json` | 1,770 / 1,771 | $3.62 ($2.24 ingest) | 116 min |

Costs and totals in this table come from the result files: $26.79 for the A and C runs and $26.79
for the B runs. The files leave out Mem0 ingest calls that never finished (cut off by the
chat-stage cap, PREREG A5, or the 5 failed histories). The ledger (`results/ledger.jsonl`)
records every call: Mem0 LongMemEval-S spent $21.21 and the B runs $27.31.

**Unanswered questions.** LoCoMo: A 6, B 8, C 9; MemoryAgentBench: B 1. In all but one the judge
(GPT-5 nano) ran out of its 2,048 output tokens (`IncompleteResponse`); the other (C LoCoMo) was an
OpenAI server error that failed all four retries. The reader's answer is lost with the judge's.
They are left out of every comparison. They can be recovered with `--retry_failed` and `merge`.
B LongMemEval-S also has 5 histories that fail ingestion (a message over the embedding model's
8,192-token limit); they are scored as wrong (PREREG A6).

**MemoryAgentBench counts.** The set is the paper's: 2,071 questions in 130 contexts (PREREG
amendment A4; the release's 1,600 context-length-ablation questions are dropped). Excluding InfBench
Sum (amendment A3, 100 questions) and recsys (200 questions; the context is 1.48M tokens, larger
than the window; PREREG Section 2) leaves 1,771 questions in 29 contexts (28 distinct documents; the two Conflict Resolution contexts are the same document). The A and C runs were
made on the full release (3,371 questions answered) before A4; every reported number uses the
1,771, which both files contain in full with unchanged item ids.

### Provenance

A result file records the commit that was checked out when the run *finished*. Four runs were
still going when a later commit was made, so their recorded commit is later than the code they
ran. None of those later commits changes reading, grading or scoring for the run in question.

| File | Code it ran (commit at start) | Commit recorded | Config hash |
| --- | --- | --- | --- |
| A LoCoMo | `15a755e` | `9f6747a` | `894c0ef2199b801d` |
| A LongMemEval-S | `15a755e` | `15a755e` | `894c0ef2199b801d` |
| A MemoryAgentBench | `1ca6234` | `1ca6234` | `69831c61e30f45cf` |
| C LoCoMo | `cb145b5` | `a30ed30` | `69831c61e30f45cf` |
| C LongMemEval-S, first part (346) | `cb145b5` | `a30ed30` | `69831c61e30f45cf` |
| C LongMemEval-S, retry (154) | `b52cfd9` | `b52cfd9` | `69831c61e30f45cf` |
| C MemoryAgentBench, first part (3,263) | `a30ed30` | `b52cfd9` | `69831c61e30f45cf` |
| C MemoryAgentBench, retry (108) | `b52cfd9` | `b52cfd9` | `69831c61e30f45cf` |
| B LoCoMo | `67d98b9` | `67d98b9` | `d0a4509a516f2291` |
| B LongMemEval-S, first part (352) | `5ff5be9` | `5ff5be9` | `d0a4509a516f2291` |
| B LongMemEval-S, retry (148) | `5ff5be9` | `5ff5be9` | `d0a4509a516f2291` |
| B MemoryAgentBench | `67d98b9` | `67d98b9` | `d0a4509a516f2291` |

The three config hashes differ only in settings these runs never use: `894c…` to `6983…` raises the
InfBench summary grader's output limit (8,192 to 32,768; InfBench is excluded), and `6983…` to
`d0a4…` removes the unused Supermemory arm D from `study.yaml` (commit `ee6f452`). The B retry ran
with the chat-stage cap removed in `budget.py` (uncommitted at the time, PREREG A5), which changes
spending limits only. All nine runs use prompts v7, reader `gpt-6-luna` (effort none, temperature 0) and judge
`gpt-5-nano` (effort medium).

---

## 6. Reproduce

Each command writes a new file in `results/` and never overwrites. Setup is in README.md.

```bash
.venv/bin/python -m memstudy run --memory_system no_memory --eval locomo --include_secondary
.venv/bin/python -m memstudy run --memory_system no_memory --eval longmemeval
.venv/bin/python -m memstudy run --memory_system no_memory --eval memoryagentbench --include_secondary --workers 8
.venv/bin/python -m memstudy run --memory_system rag --eval locomo --include_secondary --workers 8
.venv/bin/python -m memstudy run --memory_system rag --eval longmemeval
.venv/bin/python -m memstudy run --memory_system rag --eval memoryagentbench --include_secondary --workers 8
.venv/bin/python -m memstudy run --memory_system mem0 --eval locomo --include_secondary --workers 8 --ingest_workers 8
.venv/bin/python -m memstudy run --memory_system mem0 --eval longmemeval --workers 4 --ingest_workers 16
.venv/bin/python -m memstudy run --memory_system mem0 --eval memoryagentbench --include_secondary --workers 12 --ingest_workers 12
```

If a run stops early, finish it and combine the two files:

```bash
.venv/bin/python -m memstudy run <same flags> --retry_failed results/<stopped run>.json
.venv/bin/python -m memstudy merge results/<stopped run>.json results/<retry run>.json
```

Tables: `scripts/confirmatory.py` (Sections 1 and 2) and `scripts/results_tables.py` (Section 3).
