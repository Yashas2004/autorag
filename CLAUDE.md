# autoRAG: HydraDB "Prove It" hackathon

**Deadline: 2:00 PM IST, 15 Dec 2026. Feature freeze: 12:30.**
Run `date` before planning and after every step. Cut scope to fit.

## Goal
Earnings-call QA for equity analysts. Every answer shows its graph path and source passages.
Must use HydraDB (github.com/hydra-db/hydradb) as graph DB and
SelfGraph (github.com/hydra-db/selfgraph) for text-to-graph. Read both READMEs first.
Must beat a fair vector RAG baseline on the same text with the same LLM.

## Data
Hugging Face `austinmyc/ECT-QA`. Companies: the first 4 alphabetically.
Use every specific question answerable from those companies alone.
The dataset has no official test split. Say so in the README.

## Steps (commit locally after each)
1. HydraDB running; insert and retrieve one transcript. If over 30 minutes, stop and tell me.
2. Baseline: BM25 + embeddings + reranker + company/quarter filters.
3. Ours: SelfGraph schema (company, metric, value, period, guidance). Graph picks the scope,
   then rank source passages inside it. Fall back to text search if the graph finds nothing.
4. `make eval`, working on Windows: accuracy, cost and latency per question, by question type;
   indexing cost and time reported separately.
5. CLI or small UI: answer, graph path, sources.
6. README: setup, method, results, failures, limits, go-to-market.

## Stretch, only if steps 1-6 are done
- Ablation: graph only, text only, hybrid.
- Bootstrap confidence interval on the accuracy difference.
- Five failure cases with their causes.

## Rules
- Commit locally only. Never run `git push` or create a remote; I push manually.
- Never use gold answers or evidence for indexing or retrieval.
- Tune on 10 questions; report them separately from the rest.
- Same answer model, prompt and context budget for both systems.
- Cache LLM calls; `make eval` must also support a no-cache run.
- Report real results, even if we lose. Never edit numbers by hand.
- API keys go in `.env`. Never commit secrets.
- Do not change git user settings or add co-author or session trailers.
