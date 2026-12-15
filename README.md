# autoRAG: earnings-call QA for equity analysts (HydraDB "Prove It" hackathon)

Ask a question about a company's earnings calls. You get an answer, the **graph path** that picked the evidence
(Company → Period → Observation(metric = value) → source passage) and the **source passages** themselves.

- Graph database: [HydraDB](https://github.com/hydra-db/hydradb) 0.5.0 (Docker, local node).
- Text-to-graph: [SelfGraph](https://github.com/hydra-db/selfgraph) (`insert.text(..., facts=...)` with a `HydraDBStore`).
- Compared against a fair vector-RAG baseline on the same text, with the same answer model, prompt and context budget.
- **Result: v1 (frozen) lost to the baseline on 4 companies (72 held-out questions). v2 ties the baseline on a clean test with 2 fresh companies (42 questions), and is ahead but not significantly on v1's questions (post-hoc). See Results.**

**Hosted viewer:** `app/streamlit_app.py` shows **saved results of real runs** (question, both answers, gold answer,
graph path, sources). It runs no model, database or key. Deploy it on Streamlit Community Cloud with main file
`app/streamlit_app.py` (it uses `app/requirements.txt`, Streamlit only).

## Data

- Dataset: Hugging Face [`austinmyc/ECT-QA`](https://huggingface.co/datasets/austinmyc/ECT-QA) (MIT). Earnings-call
  transcripts 2020–2024 plus questions.
- **Companies: the first 4 alphabetically by ticker: ADSK (Autodesk), AON (Aon plc), BIDU (Baidu) and CINF
  (Cincinnati Financial).** The first run used only ADSK and AON for time. BIDU and CINF were added afterwards with the
  method, prompts, models and metric lexicon unchanged. That gives 80 transcripts, split into 1,525 passages of about
  150 words each.
- **Questions:** every *specific* (local) question whose evidence comes only from these four companies: **82
  questions** (23 Autodesk, 6 Aon, 15 Baidu, 38 Cincinnati Financial). Questions that also need other companies are
  out of scope.
  The dataset's evidence metadata is used **only to decide which questions are in scope**, never for indexing or
  retrieval.
- **The dataset has no official test split.** We made our own with a fixed seed over the first 29 questions (ADSK and
  AON): **10 tuning questions** (used during development) and 19 held-out. All 53 questions from the added companies
  are held out too, giving **72 held-out test questions**: 19 "first2" and 53 "added2". The method was frozen before
  BIDU and CINF were added, so "added2" is the cleanest test. Results are reported separately for each group.
- The dataset is downloaded by `make data` and is not committed. `results/app_data.json` contains, for the 82
  questions, the question text, the gold answer and 400-character excerpts of the cited passages, so the hosted
  viewer can show sources.

## Method

Both systems share: question parsing (company plus fiscal period range, e.g. "from 2022-Q3 to 2023-Q3",
"before 2021 Q3", "after 2023"), the answer prompt, the answer model, and the context budget (at most 12 passages
and 2,200 words).

**Baseline (vector RAG):** company and quarter filters, then BM25 and dense embeddings (`all-MiniLM-L6-v2`) fused
with reciprocal-rank fusion (top 40), then a cross-encoder reranker (`ms-marco-MiniLM-L-6-v2`), then the top 12
passages.

**Ours (graph-scoped RAG):**
1. *Indexing.* Each passage goes through SelfGraph into HydraDB as a source, with facts under this schema:
   `Company -HAS_PERIOD-> Period -HAS_OBSERVATION{metric, value, guidance, pid}-> Observation -OF_METRIC-> Metric`.
   Facts come from a rule-based extractor (a lexicon of 23 earnings metrics, a value pattern for %, $, bps and
   billions, and a guidance cue such as "expect" or "outlook"), passed to SelfGraph's `insert.text(facts=...)`. No LLM
   is used at indexing time.
2. *The graph picks the scope.* The question's company, periods and metrics are walked in the graph: for each
   (company, period), list `HAS_OBSERVATION` edges and keep those whose metric is asked about. The scope is the set
   of source passages of those observations.
3. *Rank inside the scope* with the same cross-encoder, taking the best passage **for each period first**. Most
   questions ask for a metric across several quarters, so coverage matters. Then fill the remaining budget by score.
4. *Fallbacks:* if no observation matches the metric, use all observations in the company and period scope; if the
   graph finds nothing, use text search with the baseline's filters.

**Scoring:** the same LLM judges each answer against the gold answer (CORRECT = 1, PARTIAL = 0.5, WRONG = 0).
We also report *num_recall*, a deterministic check: the share of the gold answer's numbers that appear in the answer.
Gold answers are used only for scoring.

**Model:** no hosted-LLM key with credit was available (the provided OpenAI key returned `insufficient_quota`), so
all reported runs use **local `llama3` (8B) via Ollama** for answering and judging. API cost is $0. Token counts are
recorded. `LLM_PROVIDER=openai` switches everything to `gpt-4o-mini` (cost computed at $0.15 / $0.60 per 1M tokens).

## Results

There are two versions. **v1 (frozen)** is the original method, evaluated on 4 companies; its numbers are kept
as they were. **v2** makes two generic changes after seeing v1's results and is evaluated on v1's 72 questions
(post-hoc) and on a fresh test with 2 new companies.

### v2

Changes from v1, neither using hand-written, company-specific or question-specific terms:
1. **Metric vocabulary built from the graph.** Open-vocabulary extraction: a metric is the 1–4-word phrase before a
   reporting verb and a value ("subscription revenue grew 22%"). The only hand-written parts are generic English (the
   verbs and function words). Each company's vocabulary is read back from its observations in HydraDB, keeping
   metrics seen at least twice. A question matches a metric when all the metric's words occur in the question.
2. **Fallback:** if a question matches no metric in its company's graph vocabulary, v2 uses the baseline's text
   retrieval restricted to the same company and quarters, instead of v1's "all observations" scope.

Everything else (parser, ranker, per-period coverage, top-up, prompt, llama3, context budget) is unchanged.
v2 was tuned on the 10 tuning questions only (one run, no changes after it), then run once on everything else.
Indexing uses one SelfGraph source per transcript (facts keep the passage id), which takes about a minute instead of
19 minutes.

- **a) Post-hoc (seen after v1):** v1's 72 test questions (`v1's 72` rows). v2 was designed after seeing v1 fail on
  these, so treat this as a post-hoc result, not a clean test.
- **b) Clean test:** the next 2 companies alphabetically, **CROX (Crocs) and DXC (DXC Technology)**, with all 42 of
  their questions (`fresh2` rows), added after v2 was frozen.

The baseline is rerun on the same 6-company corpus. BM25 statistics change with the corpus, so its scores differ
slightly from v1's.

**Bottom line for v2:** on the clean test (CROX and DXC, 42 questions), v2 and the baseline are **tied**: a
difference of +0.012 judge accuracy, 95% CI [−0.143, +0.155]; num_recall −0.024 [−0.137, +0.089]. On v1's 72
questions (post-hoc), v2 no longer loses: +0.049 judge [−0.021, +0.125], and num_recall +0.108 [+0.024, +0.202].
That num_recall interval excludes zero, but it is post-hoc, so it is weak evidence. **No clean evidence that v2 beats
the baseline.** The fallback removed v1's failure mode; the graph-scoped path helps mostly on the first two
companies. Tuning check (10 questions): v2 0.70 vs baseline 0.55.

<!-- summary_v2:start -->
#### Run (2026-12-15 13:25, model `llama3`, cache on)

Accuracy = mean LLM-judge score (CORRECT=1, PARTIAL=0.5). num_recall = share of gold numbers in the answer.
Latency = retrieval + answer generation per question (seconds, uncached timing). Cost per question in summary.json (local model = $0).

| split / type | baseline acc | baseline num_recall | baseline latency s | baseline prompt tok | graph_v2 acc | graph_v2 num_recall | graph_v2 latency s | graph_v2 prompt tok | n |
|---|---|---|---|---|---|---|---|---|---|
| test/all | 0.689 | 0.591 | 9.47 | 2726 | 0.724 | 0.642 | 9.71 | 2745 | 114 |
| test/all, added2 companies | 0.736 | 0.647 | 9.56 | 2747 | 0.764 | 0.732 | 10.18 | 2748 | 53 |
| test/all, first2 companies | 0.789 | 0.674 | 9.09 | 2733 | 0.895 | 0.845 | 9.13 | 2745 | 19 |
| test/all, fresh2 companies | 0.583 | 0.507 | 9.52 | 2696 | 0.595 | 0.484 | 9.38 | 2741 | 42 |
| test/all, v1's 72 (first2+added2) | 0.75 | 0.654 | 9.44 | 2743 | 0.799 | 0.762 | 9.9 | 2747 | 72 |
| test/multi-time query | 0.713 | 0.569 | 9.08 | 2767 | 0.8 | 0.704 | 9.69 | 2779 | 40 |
| test/relative-time query | 0.658 | 0.514 | 9.59 | 2737 | 0.684 | 0.592 | 9.47 | 2769 | 38 |
| test/single-time query / multi-companies | 1.0 | 1.0 | 7.88 | 2573 | 0.5 | 0.5 | 6.61 | 2573 | 1 |
| test/single-time query / multi-keywords | 0.686 | 0.628 | 9.83 | 2670 | 0.686 | 0.637 | 10.08 | 2685 | 35 |
| tune/all | 0.55 | 0.75 | 10.06 | 2535 | 0.7 | 0.685 | 10.92 | 2541 | 10 |
| tune/multi-time query | 0.5 | 0.667 | 13.23 | 2730 | 0.75 | 0.667 | 11.79 | 2749 | 4 |
| tune/relative-time query | 0.0 | 0.667 | 10.79 | 2442 | 0.5 | 0.667 | 8.12 | 2438 | 1 |
| tune/single-time query / multi-keywords | 0.7 | 0.817 | 7.38 | 2397 | 0.7 | 0.7 | 10.79 | 2395 | 5 |

Indexing: text index (BM25 + embeddings) 13.4s over 2398 passages, $0.
Graph index (SelfGraph -> HydraDB): 65.1s, 3021 observations, LLM tokens 0, $0.

<!-- summary_v2:end -->

<!-- bootstrap_v2:start -->
#### Paired bootstrap (graph_v2 - baseline), 10,000 resamples, seed 0

| split | metric | n | mean diff | 95% CI |
|---|---|---|---|---|
| test | judge | 114 | +0.035 | [-0.039, +0.105] |
| test | num_recall | 72 | +0.051 | [-0.018, +0.123] |
| test (v1's 72 companies) | judge | 72 | +0.049 | [-0.021, +0.125] |
| test (v1's 72 companies) | num_recall | 41 | +0.108 | [+0.024, +0.202] |
| test (first2 companies) | judge | 19 | +0.105 | [-0.053, +0.263] |
| test (first2 companies) | num_recall | 11 | +0.171 | [-0.023, +0.408] |
| test (added2 companies) | judge | 53 | +0.028 | [-0.057, +0.113] |
| test (added2 companies) | num_recall | 30 | +0.085 | [-0.001, +0.182] |
| test (fresh2 companies) | judge | 42 | +0.012 | [-0.143, +0.155] |
| test (fresh2 companies) | num_recall | 31 | -0.024 | [-0.137, +0.089] |
| tune | judge | 10 | +0.150 | [-0.100, +0.400] |
| tune | num_recall | 9 | -0.065 | [-0.157, +0.000] |

<!-- bootstrap_v2:end -->

### v1 (frozen)

Saved from commit `6fd1228` (`results/v1/`). To reproduce: `git checkout 6fd1228` then `make eval`.

Generated by `make eval` at commit `6fd1228` and copied here by `scripts/update_readme.py`. Systems:
**baseline** = vector RAG (text only); **graph** = our system (graph scope, ranked by the cross-encoder, best passage
per period first, unused budget topped up by text search in the same company and period scope);
**graph_only** (ablation: graph scope only, no text ranker or top-up) was not rerun on 4 companies for lack of
time. In the 2-company run (commit `5672af1`, 19 test questions) it scored highest of the three. `make ablation`
reruns it.

**Bottom line: on 4 companies, our graph system loses to the baseline.** On all 72 held-out questions its judge
accuracy is lower, and the paired bootstrap 95% interval for the difference lies entirely below zero (table below).
The 2-company result held up only on the 2 companies it was developed on.

How to read it:
- **first2 (ADSK, AON; 19 test questions):** a tie on judge accuracy and higher num_recall for graph, but the
  interval includes zero. (The baseline's score there moved slightly from the 2-company run because BM25 statistics
  now span the larger corpus.)
- **added2 (BIDU, CINF; 53 test questions, the cleanest test because the method was frozen first):** graph is
  clearly worse. Cause: the metric lexicon, written for the first two companies and deliberately not extended,
  matches no metric in 39 of 53 of these questions. The graph scope then falls back to every observation for the
  company and period, which leaves out relevant passages with no extracted observation. 15 of the 16 questions where
  graph scored below the baseline are in that group.
- **What it means:** graph scoping helps when the graph's vocabulary covers the question, and hurts when it doesn't.
  The fallback should go to full text search, not to an arbitrary observation subset, whenever the question names no
  known metric, and the extractor needs an open vocabulary (e.g. SelfGraph LLM extraction). Neither change was made
  here, because the method was frozen for this test.

<!-- summary:start -->
#### Run (2026-12-15 12:49, model `llama3`, cache on)

Accuracy = mean LLM-judge score (CORRECT=1, PARTIAL=0.5). num_recall = share of gold numbers in the answer.
Latency = retrieval + answer generation per question (seconds, uncached timing). Cost per question in summary.json (local model = $0).

| split / type | baseline acc | baseline num_recall | baseline latency s | baseline prompt tok | graph acc | graph num_recall | graph latency s | graph prompt tok | n |
|---|---|---|---|---|---|---|---|---|---|
| test/all | 0.75 | 0.644 | 9.58 | 2742 | 0.632 | 0.641 | 9.44 | 2752 | 72 |
| test/all, added2 companies | 0.736 | 0.633 | 9.8 | 2745 | 0.575 | 0.566 | 9.25 | 2743 | 53 |
| test/all, first2 companies | 0.789 | 0.674 | 8.97 | 2732 | 0.789 | 0.845 | 9.99 | 2779 | 19 |
| test/multi-time query | 0.774 | 0.625 | 9.13 | 2789 | 0.677 | 0.777 | 9.82 | 2778 | 31 |
| test/relative-time query | 0.74 | 0.553 | 9.92 | 2748 | 0.54 | 0.415 | 8.89 | 2773 | 25 |
| test/single-time query / multi-companies | 1.0 | 1.0 | 8.03 | 2573 | 1.0 | 1.0 | 7.96 | 2573 | 1 |
| test/single-time query / multi-keywords | 0.7 | 0.706 | 10.06 | 2644 | 0.667 | 0.656 | 9.7 | 2676 | 15 |
| tune/all | 0.55 | 0.75 | 10.12 | 2535 | 0.8 | 0.667 | 8.08 | 2574 | 10 |
| tune/multi-time query | 0.5 | 0.667 | 13.31 | 2730 | 0.75 | 0.556 | 8.84 | 2809 | 4 |
| tune/relative-time query | 0.0 | 0.667 | 10.86 | 2442 | 1.0 | 0.667 | 8.59 | 2473 | 1 |
| tune/single-time query / multi-keywords | 0.7 | 0.817 | 7.42 | 2397 | 0.8 | 0.733 | 7.36 | 2406 | 5 |

Indexing: text index (BM25 + embeddings) 13.8s over 1525 passages, $0.
Graph index (SelfGraph -> HydraDB): 1142.6s, 1775 observations, LLM tokens 0, $0.

<!-- summary:end -->

<!-- bootstrap:start -->
#### Paired bootstrap (graph - baseline), 10,000 resamples, seed 0

| split | metric | n | mean diff | 95% CI |
|---|---|---|---|---|
| test | judge | 72 | -0.118 | [-0.229, -0.007] |
| test | num_recall | 41 | -0.003 | [-0.101, +0.098] |
| test (first2 companies) | judge | 19 | +0.000 | [-0.184, +0.184] |
| test (first2 companies) | num_recall | 11 | +0.171 | [-0.045, +0.417] |
| test (added2 companies) | judge | 53 | -0.160 | [-0.292, -0.028] |
| test (added2 companies) | num_recall | 30 | -0.067 | [-0.162, +0.024] |
| tune | judge | 10 | +0.250 | [-0.050, +0.550] |
| tune | num_recall | 9 | -0.083 | [-0.222, +0.046] |

<!-- bootstrap:end -->

## Setup (Windows)

Requirements: Python 3.10+, Docker Desktop, Ollama with `llama3` pulled (`ollama pull llama3`), and GNU make
(`choco install make` as admin) or MinGW's `mingw32-make`. From PowerShell, `.\make <target>` uses whichever is
installed.

```powershell
python -m venv .venv; .venv\Scripts\pip install -r requirements.txt
.\make hydradb   # start HydraDB 0.5.0 in Docker (needs Git Bash's bash on PATH)
.\make data      # download ADSK and AON transcripts and questions
.\make index     # build the SelfGraph graph in HydraDB
.\make eval      # all systems, all 82 questions; writes results/
.\make eval-nocache   # same, ignoring the LLM cache
.\make ask Q="What were Autodesk's billings in each quarter from 2023-Q1 to 2024-Q1?"
```

**Reproducibility:** in the 2-company run, a full no-cache run (`make eval-nocache`, saved as
`results/summary_nocache.md`) reproduced
every baseline and graph score. Of 87 answers, 2 came out worded differently, and one score changed (graph_only,
tuning question q001), because local llama3 is not perfectly deterministic even at temperature 0.

`make eval` reruns every reported number: accuracy, latency and tokens per question by question type, and indexing
time and cost. LLM calls are cached in `cache/llm.sqlite`; `eval-nocache` forces fresh calls. To refresh the hosted
viewer, run `python scripts/export_app_data.py` after an eval and commit `results/`.

## Deploy the viewer (Streamlit Community Cloud)

1. Push this repo to a public GitHub repo.
2. On share.streamlit.io: New app, pick the repo and branch `main`, main file `app/streamlit_app.py`.
3. It installs `app/requirements.txt` (Streamlit only) and reads `results/app_data.json`. No secrets are needed.

## Failures

<!-- failures:start -->
Failures from the 2-company run (12:06, commit `5672af1`), each traced to its cause. Question ids are unchanged in
the 4-company run, but rebuilt BM25 statistics can change some answers:

1. **q005 (test), answer-model misread.** "Highest subscription revenue growth, 2021-Q4 to 2022-Q3." The graph put
   `ADSK_US-2021-q4#6` ("subscription revenue growing by 22%") in context, but llama3 picked 2022-Q3 (21%) as the
   highest. Retrieval was right; the 8B model's comparison was wrong.
2. **q007 (test), answer-model misread.** "Total deferred revenue each quarter, 2022 Q3 to 2023 Q2." The 2023-Q1
   passage ("Total deferred revenue grew 12% to $3.7 billion") was in context, yet the answer says "no passage
   available for Q1 2023".
3. **q026 (test), period mis-attribution.** The answer quotes the right passage, labelled 2023-Q4 ("Billings increased
   28% to $2.1 billion"), but names 2024-Q2 as the quarter. Showing the passage labels and the graph path makes this
   visible to the analyst.
4. **q017 (test), qualitative ranges.** Net revenue retention is reported as a range ("110% to 120%", later "100% to
   110%"), not a number. The graph scope held NRR passages, but the model said none mentioned NRR and did not compare
   the ranges.
5. **q011 (test), quarter vs full year.** Asked for Q4 2022 share repurchases ($675M), the answer gives the full-year
   figure ($3.2B), which appears in the same in-scope passage. The schema stores the call's period, not whether a
   figure covers the quarter or the year. A `scope: quarter|full_year` property on observations would fix this.
6. **q027 (tune), unresolvable question.** "During the specified period" has no period, so the parser scopes to all
   quarters and both systems fail.

Pattern (2-company run): the remaining errors were mostly answer-model errors (8B local model) on comparisons across
quarters, not retrieval misses. In the 4-company run, the dominant failure is different: the metric lexicon's
coverage gap (see Results). A stronger answer model is the obvious next test (`LLM_PROVIDER=openai`).
<!-- failures:end -->

## Limits

- 82 questions in total (72 test). Still small; see the confidence intervals.
- The metric lexicon was written for the first two companies' calls and was deliberately not extended for BIDU and
  CINF (method frozen). Insurance metrics such as combined ratio are missing, so CINF questions rely more on the
  fallbacks.
- The judge is the same 8B local model that answers, so it is noisy and may be lenient. num_recall is a stricter,
  deterministic check.
- The rule-based extractor misses metrics outside its lexicon and can attach the wrong value when a sentence has
  several numbers. An LLM extractor (SelfGraph `level="max"`) would likely do better but costs indexing tokens.
- HydraDB 0.5's HTTP Cypher subset is narrow (batched writes take only ids; no `labels()` or untyped edges), so
  traversal goes through SelfGraph's API rather than hand-written Cypher.
- The period parser was sanity-checked against the evidence periods of the first 29 questions (28 of 29 covered).
  When BIDU and CINF were added, the company parser was checked against the evidence companies of all 82 questions
  (all matched). No parser change was made from either check, but both are disclosed here.

## Go-to-market

- **User:** buy-side and sell-side equity analysts, and IR teams, who need "metric X for company Y across quarters"
  with an audit trail.
- **Wedge:** every answer carries its graph path and source passages, so compliance teams can verify it. Vector RAG
  gives similar-looking chunks without saying why they were chosen.
- **Product:** a per-coverage-universe graph (companies × quarters × metrics × guidance), refreshed as each call is
  published, sold as a research-tool seat or an API. Expansion: guidance-vs-actual tracking, and alerts when
  management changes a metric's definition.
