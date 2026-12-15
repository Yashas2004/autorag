# Results (2026-12-15 16:53, model `llama3`, judge `llama3`, cache on, commit 4954039)

Accuracy = mean LLM-judge score (CORRECT=1, PARTIAL=0.5). num_recall = share of gold numbers in the answer.
Latency = retrieval + answer generation per question (seconds, uncached timing). Cost per question in summary.json (local model = $0).

| split / type | baseline acc | baseline num_recall | baseline latency s | baseline prompt tok | graph_v3 acc | graph_v3 num_recall | graph_v3 latency s | graph_v3 prompt tok | n |
|---|---|---|---|---|---|---|---|---|---|
| tune/all | 0.55 | 0.75 | 9.98 | 2535 | 0.7 | 0.722 | 11.62 | 2559 | 10 |
| tune/multi-time query | 0.5 | 0.667 | 13.12 | 2730 | 0.625 | 0.667 | 11.3 | 2791 | 4 |
| tune/relative-time query | 0.0 | 0.667 | 10.77 | 2442 | 0.0 | 0.667 | 10.8 | 2442 | 1 |
| tune/single-time query / multi-keywords | 0.7 | 0.817 | 7.31 | 2397 | 0.9 | 0.767 | 12.05 | 2397 | 5 |

Indexing: text index (BM25 + embeddings) 10.1s over 3246 passages, $0.
Graph index (SelfGraph -> HydraDB): 78.9s, 4026 observations, LLM tokens 0, $0.
