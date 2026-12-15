# Results (2026-12-15 12:49, model `llama3`, cache on)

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
