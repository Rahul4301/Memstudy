# Notes

How the runs reported in [RESULTS.md](RESULTS.md) were checked, fixed and graded, and what is
still open.

## 1. Grader checks

PREREG Section 3 sets three checks on the judge. On these runs:

| Check | Threshold | Result |
| --- | --- | --- |
| Unparseable or cut-off judge output | at most 1% | 0% on LongMemEval-S; 0.30% (A) and 0.45% (C) on LoCoMo (judge cut-offs, counted as unanswered); 0.47% (A) and 0.21% (C) of MemoryAgentBench answers ungraded by the judge (the primary metric there is the pass test, which needs no judge) |
| Flip rate (judge rerun on 100 answers) | at most 5% | **not yet measured** (`memstudy judge-flip` needs the pilot) |
| Agreement with the containment test, short-answer questions | at least 85% | LoCoMo 83.3% (A), 84.6% (C); LongMemEval-S 82.5% (A), 81.9% (C); MemoryAgentBench 89.1% (A), 90.3% (C) (full release, before A4) |

LoCoMo and LongMemEval-S are below 85%, so by the registered rule containment accuracy is
reported beside the judge and a conclusion that differs between them is labelled
judge-dependent. On the same short-answer questions:

| Benchmark | Questions | Judge: A, C, A − C [95% CI] | Containment: A, C, A − C [95% CI] |
| --- | --- | --- | --- |
| LoCoMo, categories 1 to 4 | 1,051 | 80.8, 80.7, +0.1 [−1.7, +2.0] | 66.1, 66.7, −0.6 [−2.7, +1.3] |
| LongMemEval-S | 337 | 71.8, 80.1, −8.3 [−12.8, −3.9] | 63.8, 68.5, −4.7 [−8.3, −1.2] |

Neither conclusion is judge-dependent: LoCoMo is a tie and LongMemEval-S favours RAG under both.
Containment is lower than the judge in absolute terms because it misses paraphrases ("3" vs
"three children").

---

## 2. What changed before these runs, and why

The first full runs (arm A on LoCoMo and MemoryAgentBench, prompts v5, 2026-10-08) exposed
problems in the harness and in how each benchmark was graded. They were fixed in this order.
Every grading change is in PREREG.md as an amendment; the v5 runs are not study results.

### 2.1 Harness fixes from the v5 runs (commit `6822a1a`)

- **Prompt cache keys over 64 characters.** The cache key was `A-memoryagentbench_<history id>`;
  long ids broke OpenAI's 64-character limit and 1,400 MemoryAgentBench questions failed with
  HTTP 400 (not billed). Keys over the limit now keep a prefix plus a 16-character hash.
- **`--retry_failed FILE`** reruns only the questions an earlier result file did not answer,
  into a new file. **`--sources`** runs only some MemoryAgentBench sources. **`--task_prompts`**
  (exploratory, unregistered) wraps questions in MemoryAgentBench's verbatim templates.

### 2.2 Grading per benchmark: amendment A1, prompts v6

v5 used one reader template and one judge rule for every benchmark. Checking each benchmark's own
scorer, Mem0's evaluation code (`mem0ai/mem0` at `d85fcda`) and Zep's (`getzep/zep-papers`)
showed that the published numbers use per-benchmark grading:

- **LongMemEval-S** is now graded with LongMemEval's own judge prompt for each question type,
  copied verbatim from its `evaluate_qa.py` (temporal: off-by-one days allowed; knowledge-update:
  an answer that also gives the old value is correct; preference: the gold is a rubric;
  unanswerable questions: their own prompt). This is the change to a confirmatory measurement;
  it was made before any LongMemEval-S run.
- **LoCoMo** keeps the study judge, and adds Mem0's judge prompt (verbatim; Zep used the same) as
  a secondary grade for categories 1 to 4.
- **MemoryAgentBench** gets one answer-format line per source, adapted from the benchmark's own
  query templates (`prompts.TASK_INSTRUCTIONS`), identical for every arm; and its own pass test
  per source (`scoring.native_match`). The classification test now compares the parsed label: a
  substring test let gold `1` match `label: 17`. Detective QA compares the option letter.

The MemoryAgentBench part was made after the v5 arm A scores had been seen and is labelled so
in the amendment. Effect on arm A, v5 → v7 (amendment history only, not a finding):
classification 17.4% → 90.2%, conflict resolution 17.4% → 26.8%, primary set 66.4% → 70.1%.

All third-party grader text is in `src/memstudy/official_prompts.py`, unedited, and inside the
config hash.

### 2.3 Judge list rule and containment test: amendment A2, prompts v7

- The study judge required every listed gold item even when the question asked for one example
  ("What is a stress reliever for Evan?" against a gold listing five). Now all items are needed
  only when the question asks for all of them. Not used on LongMemEval-S, so descriptive
  measurements only.
- The containment diagnostic was raw substring matching and failed on format alone
  ("Kickboxing, Taekwondo" vs "kickboxing and taekwondo"). It now splits listed golds, ignores
  word order, stopwords, plurals and text after ";", and separates digits from letters
  (`pilot.gold_contained`). On the v5 LoCoMo run agreement rose from 70% to 84.5%; it was not
  tuned further against that data.

### 2.4 Exclusions: amendment A3 and PREREG Section 2

- **InfBench Sum excluded for every arm** (commit `ac93901`). Its summaries answer no registered
  question (H1 and H3 are on LongMemEval-S; one question per book gives H2 nothing to measure;
  RQ4 needs a short gold string), and they cost about 17M context tokens, three long grading
  calls each, and for Mem0 about $20 and 60 hours of ingestion. Decided after one book had been
  graded and four had hit the grader's output limit (which had been raised from 8,192 to 32,768
  in `9f6747a`). The MemoryAgentBench paper and later work do report InfBench Sum, so this is a
  stated limitation; Long-Range Understanding rests on DetectiveQA's 71 questions.
- **recsys excluded for every arm** (commit `cb145b5`). PREREG Section 2 already excluded the
  1.48M-token context. Arm A recorded it as `does_not_fit`, but RAG never sends the whole
  document and would have answered 200 questions that arm A could not.

Both exclusions are enforced in code (`execute.EXCLUDED_SOURCES`) for every run, retry and merge.

### 2.5 Making the RAG and Mem0 arms run to completion

The RAG runs failed three ways; each fix also applies to Mem0.

1. **Empty chunks** (commit `a30ed30`). The document chunker can emit a chunk of blank lines; the
   embeddings API rejects an empty input and the whole MemoryAgentBench run stopped. Blank chunks
   are now skipped before embedding or adding to Mem0. They carry no text, and the chunker itself
   stays lossless.
2. **One bad history stopped a whole run** (commit `a30ed30`). A failure while storing a history
   was not caught. It is now recorded as `ingest_failed` for each of that history's questions and
   the run moves on; `--retry_failed` picks them up.
3. **No retries on embedding and Mem0 calls** (commit `bfb3e1f`). Reader and judge calls retried
   transient errors; embedding calls and Mem0's internal calls did not, and one dropped
   connection (`SSL: bad record mac`) stopped the LongMemEval-S run. They now retry with the same
   policy (4 attempts, 1/2/4/8 s backoff).

Also:
- A stale RAG embedding cache for `conv-26` from an October 2 smoke test would have made that
  conversation's ingestion look free. Caches from the smoke test and from the crashed runs were
  moved out of `.cache/rag/` before the reported runs, so every history's ingestion cost and time
  is measured.
- **`memstudy merge`** (commit `b52cfd9`) combines a run and its retries into one file: each
  question keeps its first answered version, every case records the file it came from, and the
  run block lists every input's commit and config hash. Two reported files are merges:
  - C LongMemEval-S: 346 histories from the run that stopped on the dropped connection, plus 154
    from its retry.
  - C MemoryAgentBench: 3,263 questions, plus 108 retried (one eventqa document and one
    DetectiveQA document that failed to embed on a connection error before the retry fix, and
    two server errors).

### 2.6 Other corrections in PREREG.md

- The judge table said effort `minimal` and 256 output tokens; the registered config is effort
  `medium` and 2,048 (amendment A1 text).
- Only LongMemEval-S is confirmatory; LoCoMo and MemoryAgentBench are descriptive replications
  (correction in amendment A3).

---

## 3. Open items before the paper

1. **H1 is inconclusive at the registered sample size** (RESULTS Section 1). It is reported as such;
   no further LongMemEval-S data exist to add.
2. **Run the registered judge checks**: `pilot-select`, the pilot, `judge-flip`,
   `judge-diagnostics` (PREREG Section 3). The flip rate has never been measured.
3. **Recover the 15 unanswered LoCoMo questions** (`--retry_failed`, then `merge`), so both arms
   cover all 1,986.
4. **Full sets only** (PREREG A7): every benchmark is reported on all its questions, for all
   three arms, with no development exclusions.
5. **Judge validity** (not registered, recommended): hand-grade a stratified sample of about 200
   answers, and grade a sample with gpt-4o, the judge LongMemEval and MemoryAgentBench used.
6. Close the gates in `configs/approvals.yaml` when no run is going.

---

## 4. Superseded runs

Deleted on 2026-12-03; none was reported. They were:

- the six v5 full runs of 2026-10-08 (arm A, LoCoMo and MemoryAgentBench, including the
  cache-key failure and the `--task_prompts` run);
- the v7 arm A MemoryAgentBench run stopped for the summary-grader limit, its retry and their
  merge, replaced by one clean run;
- the crashed C runs (MemoryAgentBench on the empty chunk, LongMemEval-S on the dropped
  connection) and an empty LongMemEval-S start, with their RAG embedding caches;
- every smoke run (2026-10-02 for A and C; 2026-11 for B) and an aborted B MemoryAgentBench start
  that answered no question.

The two parts of each merged run (C LongMemEval-S, C MemoryAgentBench, B LongMemEval-S) are kept
in `results/` next to the merged file.

---
