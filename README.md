# autoRAG: graph-scoped RAG for earnings-call questions, measured honestly

**Problem:** analysts ask "what was metric X for company Y in each quarter?", and need an answer they can check against the source.
**Built:** a QA system that uses a SelfGraph knowledge graph in HydraDB to pick the evidence scope, then ranks transcript passages inside it. Every answer shows its graph path and source passages. We compared it against a fair vector-RAG baseline (same text, model, prompt and context budget).
**Result:** v1 (frozen) **lost** to the baseline on 4 companies. v2 **ties** on a clean test with 2 fresh companies: +0.012 accuracy, 95% CI −0.143 to +0.155. v2's numeric-recall gain on v1's questions (+0.108) is **weak evidence**, because v2 was designed after seeing v1 fail on those questions. We claim no win.

- Live app (saved real runs, not live queries): https://autorag-hydradb.streamlit.app/
- Demo video: https://www.loom.com/share/72e13821dd7e48e59a2ee2b2d3fffe19

## Results

<!-- headline:start -->
Accuracy = LLM-judge score (correct 1, partial 0.5). diff = graph - baseline, paired bootstrap 95% CI (10,000 resamples, seed 0). num_recall = share of gold-answer numbers in the answer. Cost is $0 because the model is local. Latency = retrieval + answer generation.

| run | question type | n | graph acc | baseline acc | diff [95% CI] | graph num_recall | baseline num_recall | cost/q graph, baseline | latency/q s graph, baseline |
|---|---|---|---|---|---|---|---|---|---|
| v1 (frozen): 4 companies, held-out | all | 72 | 0.632 | 0.750 | -0.118 [-0.229, -0.007] | 0.641 | 0.644 | $0.0000, $0.0000 | 9.4, 9.6 |
|  | multi-time query | 31 | 0.677 | 0.774 | -0.097 [-0.274, +0.081] | 0.777 | 0.625 | $0.0000, $0.0000 | 9.8, 9.1 |
|  | relative-time query | 25 | 0.540 | 0.740 | -0.200 [-0.420, +0.020] | 0.415 | 0.553 | $0.0000, $0.0000 | 8.9, 9.9 |
|  | single-time query / multi-companies | 1 | 1.000 | 1.000 | +0.000 [+0.000, +0.000] | 1.000 | 1.000 | $0.0000, $0.0000 | 8.0, 8.0 |
|  | single-time query / multi-keywords | 15 | 0.667 | 0.700 | -0.033 [-0.133, +0.067] | 0.656 | 0.706 | $0.0000, $0.0000 | 9.7, 10.1 |
| v2 post-hoc: v1's 72 questions | all | 72 | 0.799 | 0.750 | +0.049 [-0.021, +0.125] | 0.762 | 0.654 | $0.0000, $0.0000 | 9.9, 9.4 |
|  | multi-time query | 31 | 0.871 | 0.774 | +0.097 [-0.032, +0.242] | 0.861 | 0.625 | $0.0000, $0.0000 | 10.1, 9.1 |
|  | relative-time query | 25 | 0.780 | 0.740 | +0.040 [-0.040, +0.120] | 0.665 | 0.589 | $0.0000, $0.0000 | 9.9, 9.6 |
|  | single-time query / multi-companies | 1 | 0.500 | 1.000 | -0.500 [-0.500, -0.500] | 0.500 | 1.000 | $0.0000, $0.0000 | 6.6, 7.9 |
|  | single-time query / multi-keywords | 15 | 0.700 | 0.700 | +0.000 [-0.133, +0.167] | 0.759 | 0.706 | $0.0000, $0.0000 | 9.8, 9.9 |
| v2 clean test: CROX + DXC (fresh) | all | 42 | 0.595 | 0.583 | +0.012 [-0.143, +0.155] | 0.484 | 0.507 | $0.0000, $0.0000 | 9.4, 9.5 |
|  | multi-time query | 9 | 0.556 | 0.500 | +0.056 [-0.333, +0.444] | 0.267 | 0.413 | $0.0000, $0.0000 | 8.4, 9.0 |
|  | relative-time query | 13 | 0.500 | 0.500 | +0.000 [-0.346, +0.346] | 0.458 | 0.375 | $0.0000, $0.0000 | 8.7, 9.5 |
|  | single-time query / multi-keywords | 20 | 0.675 | 0.675 | +0.000 [-0.150, +0.150] | 0.545 | 0.570 | $0.0000, $0.0000 | 10.3, 9.8 |

<!-- headline:end -->

**Where we lost, and why**
- **v1 on 4 companies** lost significantly (CI entirely below zero). Its metric lexicon was hand-written for the
  first two companies (ADSK, AON) and frozen. For BIDU and CINF it matched no metric in most questions, and the
  fallback ("all observations in the company and quarter") dropped relevant passages. The analysis is in
  `results/v1/answers.jsonl` (the `trace.metrics` and `trace.fallback` fields).
- **v2** fixes that with two generic changes. On the clean test it is no better than the baseline, overall or by
  question type; every interval includes zero. Its numeric recall is lower on multi-time questions there.
- **v2 post-hoc** (v1's 72 questions): ahead on accuracy, but the interval includes zero. Its numeric-recall gain
  (+0.108 [+0.024, +0.202], `results/bootstrap_v2.md`) excludes zero, but it is post-hoc, so it is weak evidence.
- **Indexing:** v1 took 1142.6 s (about 19 min) for 4 companies (`results/v1/graph_index.json`). v2 took 65.1 s for
  6 companies (`results/graph_index_v2.json`), because it writes one SelfGraph source per transcript instead of one per
  passage. Neither used an LLM to index ($0).

Full per-run tables: v2 in `results/summary_v2.md` and `results/bootstrap_v2.md`; v1 (frozen) in
`results/v1/summary.md` and `results/v1/bootstrap.md`; the first 2-company run's no-cache rerun in
`results/summary_nocache.md` (the cached 2-company run is in git commit `5672af1`). Graph-only ablation
(2 companies): commit `5672af1`.

## Benchmark

- **Dataset:** [ECT-QA](https://huggingface.co/datasets/austinmyc/ECT-QA) (MIT), earnings-call transcripts
  2020–2024. **It has no official test split**; we made our own.
- **Companies:** the first 6 alphabetically by ticker, added in three stages: ADSK and AON (development), BIDU and
  CINF (v1's held-out extension), and CROX and DXC (v2's clean test, added after v2 was frozen).
- **Questions:** every *specific* (local) question whose evidence comes only from these companies, 124 in total.
  The dataset's evidence metadata is used only to decide which questions are in scope, never for indexing or
  retrieval. Gold answers are used only for scoring.
  - **Tuning:** 10 questions (ADSK and AON, fixed seed). Both v1 and v2 were tuned on these only.
  - **Held out:** 19 (ADSK, AON) + 53 (BIDU, CINF) = 72 used for v1. The same 72 are "post-hoc" for v2.
  - **Clean test for v2:** 42 (CROX, DXC).

## How it works

```mermaid
flowchart LR
  T[Transcript passages] --> X[Extractor: metric, value, period, guidance]
  X --> SG[SelfGraph insert.text facts] --> H[(HydraDB)]
  Q[Question] --> P[Parse company + quarters]
  P --> M{Metric in company's graph vocabulary?}
  H --> M
  M -- yes --> S[Graph scope: Company to Period to Observation to source passages]
  S --> R[Cross-encoder rank, best passage per quarter, top up from text]
  M -- no --> B[Baseline text retrieval in same company + quarters]
  R --> A[Same LLM, prompt, context budget]
  B --> A
  A --> O[Answer + graph path + sources]
```

- **Graph (SelfGraph on HydraDB 0.5.0):**
  `Company -HAS_PERIOD-> Period -HAS_OBSERVATION{metric, value, guidance, pid}-> Observation`. Facts are built
  with rules (no LLM) and written through SelfGraph's `insert.text(facts=...)` with a `HydraDBStore`.
  - v1 used a hand-written lexicon of 23 metrics.
  - v2 extracts any 1–4-word phrase before a reporting verb and a value, and reads each company's vocabulary back
    from its graph.
- **Retrieval:** the graph picks the scope (company, quarters, matching metric observations, their source
  passages). The cross-encoder ranks passages inside that scope, taking the best one per quarter first, and the
  unused budget is filled from text search in the same company and quarters. If no metric matches, v2 uses the
  baseline's retrieval in the same company and quarters.
- **Baseline:** company and quarter filters, then BM25 and `all-MiniLM-L6-v2` embeddings fused with RRF, then the
  `ms-marco-MiniLM-L-6-v2` cross-encoder, then the top 12 passages.
- **Same for both:** answer model (local `llama3` 8B via Ollama), prompt, and context budget (at most 12 passages
  and 2,200 words). The same model also judges the answers.

## Reproduce

**Prerequisites:** Python 3.10+, Docker Desktop, Git Bash, [Ollama](https://ollama.com) with `ollama pull llama3`
(we used an RTX 3050 6 GB laptop GPU), and GNU make or MinGW `mingw32-make`.

```bash
git clone <this repo> && cd autoRag
python -m venv .venv && .venv/Scripts/pip install -r requirements.txt   # .venv/bin/pip on macOS/Linux
cp .env.example .env            # optional: only needed for a hosted LLM
make hydradb                    # HydraDB 0.5.0 in Docker on 127.0.0.1
make data                       # download the 6 companies' transcripts + questions (not committed)
make index-v2                   # build the v2 graph (about 1 minute)
make eval                       # v2 + baseline on all 124 questions, then CIs, app data, README tables
make ablation                   # v1 graph, graph_only and baseline
```

- **Windows without GNU make:** use `mingw32-make eval`, or `.\make eval` from PowerShell (a `make.cmd` shim).
  `make ablation` needs the v1 graph first (`make index`, about 19 minutes).
- **Small sample:** `.venv/Scripts/python -m autorag.evaluate --split tune --systems baseline,graph_v2 --tag sample`
  (10 questions).
- **v1 (frozen) exactly:** `git checkout 6fd1228`, then `make index` and `make eval`.
- **Time and cost:** $0 with the local model. Time is not logged to a file; on our laptop, the full v2 run (124
  questions × 2 systems, answer plus judge) took about 25 minutes, partly from cache. Per-question latency is in
  the table above.
- **Hosted or free LLM:** set `LLM_PROVIDER=openai`, `LLM_MODEL` (default `gpt-4o-mini`), `LLM_BASE_URL` (any
  OpenAI-compatible endpoint, default `https://api.openai.com/v1`) and `LLM_API_KEY`. Cost is computed for
  `gpt-4o-mini` at $0.15 / $0.60 per 1M input / output tokens. This path is untested: the only key we had has no
  credit. Changing the model changes every number, so rerun both systems.
- **Cache:** every LLM call is cached in `cache/llm.sqlite`. `make eval-nocache` bypasses it. Local llama3 is not
  perfectly deterministic: in our 2-company no-cache rerun, 2 of 87 answers were worded differently and 1 score
  changed.

## Run the app locally

```bash
.venv/Scripts/streamlit run app/streamlit_app.py
```

The app (and the hosted copy) **shows saved results of real runs** from `results/app_data_v2.json` and
`results/v1/app_data.json`: question, both answers, gold answer, graph path and source excerpts. It makes no live
queries and needs no database or key. Deploy on Streamlit Community Cloud with main file `app/streamlit_app.py`
(it installs `app/requirements.txt`).

## Go-to-market

- **Buyer:** analysts and PMs at small and mid-size funds without a data-engineering team.
- **Problem:** pulling a metric across quarters and companies from call transcripts is slow, and chat tools give
  answers you cannot audit.
- **Product:** a per-coverage-universe graph (companies × quarters × metrics × guidance), refreshed as each call is
  published. Every answer comes with its graph path and source passages.
- **Why they'd pay:** saved analyst hours, and answers a compliance team can check.
- **Pricing idea:** a per-seat subscription, plus usage-based pricing for API access.
- **Competitors:** terminal and research platforms with transcript search and AI summaries, and general chat
  assistants. We would differ on auditability (the graph path) and per-metric, per-quarter structure. Our results
  do not yet show better accuracy than a good vector baseline.
- **Honest status:** not tested with real analysts. Pricing and demand are assumptions.

## Limitations and what's next

- Small local model (llama3 8B) answers and judges, so the judge is noisy. num_recall is a stricter deterministic
  check.
- No official test split; small test sets (42 clean questions), so intervals are wide.
- Hand-built pieces: the period parser, the v1 metric lexicon (v2 replaces it), generic English verb and filler-word
  lists, and company-name matching (hand-written patterns for the first 4 companies, derived from the company name
  for the rest). The parsers were sanity-checked against the evidence periods and companies; no change was made
  from those checks.
- Rule-based extraction can attach the wrong number when a sentence has several.
- **Next:** LLM extraction via SelfGraph `level="max"`; a stronger answer model with a separate judge; a larger,
  pre-registered test; and testing with real analysts.

Failure cases from the first run are recorded in git history (commit `97e13af`, README "Failures"). Most were
answer-model errors on quarter-to-quarter comparisons, not retrieval misses.

## How this was built

Built with AI coding tools (Claude Code) during a hackathon. The author directed the work, set the rules (fair
baseline, frozen splits, no hand-edited numbers, report losses) and reviewed the results. Every number above is
generated from files in `results/` by `scripts/headline.py`, `scripts/bootstrap.py` and `scripts/update_readme.py`.

## License

Apache-2.0. See `LICENSE`.
