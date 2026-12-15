# Results (2026-12-15 11:46, model `llama3`, cache on)

Accuracy = mean LLM-judge score (CORRECT=1, PARTIAL=0.5). num_recall = share of gold numbers in the answer.
Latency = retrieval + answer generation per question (seconds, uncached timing). Cost per question in summary.json (local model = $0).

| split / type | baseline acc | baseline num_recall | baseline latency s | baseline prompt tok | n |
|---|---|---|---|---|---|
| test/all | 0.763 | 0.674 | 9.19 | 2733 | 19 |
| test/multi-time query | 0.692 | 0.583 | 10.23 | 2768 | 13 |
| test/relative-time query | 0.875 | 0.75 | 7.34 | 2712 | 4 |
| test/single-time query|multi-keywords | 1.0 | 1.0 | 6.11 | 2544 | 2 |
| tune/all | 0.55 | 0.75 | 8.63 | 2526 | 10 |
| tune/multi-time query | 0.5 | 0.667 | 9.94 | 2710 | 4 |
| tune/relative-time query | 0.0 | 0.667 | 10.29 | 2442 | 1 |
| tune/single-time query|multi-keywords | 0.7 | 0.817 | 7.25 | 2397 | 5 |

Indexing: text index (BM25 + embeddings) 26.4s over 827 passages, $0.
