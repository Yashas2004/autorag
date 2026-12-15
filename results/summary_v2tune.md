# Results (2026-12-15 13:01, model `llama3`, cache on)

Accuracy = mean LLM-judge score (CORRECT=1, PARTIAL=0.5). num_recall = share of gold numbers in the answer.
Latency = retrieval + answer generation per question (seconds, uncached timing). Cost per question in summary.json (local model = $0).

| split / type | baseline acc | baseline num_recall | baseline latency s | baseline prompt tok | graph_v2 acc | graph_v2 num_recall | graph_v2 latency s | graph_v2 prompt tok | n |
|---|---|---|---|---|---|---|---|---|---|
| tune/all | 0.55 | 0.75 | 10.04 | 2535 | 0.7 | 0.685 | 10.85 | 2541 | 10 |
| tune/multi-time query | 0.5 | 0.667 | 13.18 | 2730 | 0.75 | 0.667 | 11.64 | 2749 | 4 |
| tune/relative-time query | 0.0 | 0.667 | 10.74 | 2442 | 0.5 | 0.667 | 8.13 | 2438 | 1 |
| tune/single-time query / multi-keywords | 0.7 | 0.817 | 7.38 | 2397 | 0.7 | 0.7 | 10.76 | 2395 | 5 |

Indexing: text index (BM25 + embeddings) 53.5s over 2398 passages, $0.
Graph index (SelfGraph -> HydraDB): 65.1s, 3021 observations, LLM tokens 0, $0.
