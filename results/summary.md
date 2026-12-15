# Results (2026-12-15 12:00, model `llama3`, cache on)

Accuracy = mean LLM-judge score (CORRECT=1, PARTIAL=0.5). num_recall = share of gold numbers in the answer.
Latency = retrieval + answer generation per question (seconds, uncached timing). Cost per question in summary.json (local model = $0).

| split / type | baseline acc | baseline num_recall | baseline latency s | baseline prompt tok | graph acc | graph num_recall | graph latency s | graph prompt tok | n |
|---|---|---|---|---|---|---|---|---|---|
| tune/all | 0.55 | 0.75 | 8.56 | 2526 | 0.8 | 0.667 | 7.43 | 2574 | 10 |
| tune/multi-time query | 0.5 | 0.667 | 9.85 | 2710 | 0.75 | 0.556 | 8.04 | 2809 | 4 |
| tune/relative-time query | 0.0 | 0.667 | 10.18 | 2442 | 1.0 | 0.667 | 7.83 | 2473 | 1 |
| tune/single-time query|multi-keywords | 0.7 | 0.817 | 7.21 | 2397 | 0.8 | 0.733 | 6.86 | 2406 | 5 |

Indexing: text index (BM25 + embeddings) 14.2s over 827 passages, $0.
Graph index (SelfGraph -> HydraDB): 559.8s, 1281 observations, LLM tokens 0, $0.
