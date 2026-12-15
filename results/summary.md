# Results (2026-12-15 12:21, model `llama3`, cache on)

Accuracy = mean LLM-judge score (CORRECT=1, PARTIAL=0.5). num_recall = share of gold numbers in the answer.
Latency = retrieval + answer generation per question (seconds, uncached timing). Cost per question in summary.json (local model = $0).

| split / type | baseline acc | baseline num_recall | baseline latency s | baseline prompt tok | graph acc | graph num_recall | graph latency s | graph prompt tok | graph_only acc | graph_only num_recall | graph_only latency s | graph_only prompt tok | n |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| test/all | 0.763 | 0.674 | 8.8 | 2733 | 0.789 | 0.845 | 9.43 | 2778 | 0.921 | 0.864 | 7.56 | 1851 | 19 |
| test/multi-time query | 0.692 | 0.583 | 9.6 | 2768 | 0.692 | 0.85 | 9.74 | 2814 | 0.885 | 0.875 | 8.6 | 1825 | 13 |
| test/relative-time query | 0.875 | 0.75 | 7.49 | 2712 | 1.0 | 1.0 | 9.61 | 2741 | 1.0 | 1.0 | 5.04 | 1799 | 4 |
| test/single-time query / multi-keywords | 1.0 | 1.0 | 6.23 | 2544 | 1.0 | 0.75 | 7.06 | 2616 | 1.0 | 0.75 | 5.81 | 2125 | 2 |
| tune/all | 0.55 | 0.75 | 8.9 | 2526 | 0.8 | 0.667 | 7.82 | 2574 | 0.8 | 0.713 | 7.46 | 1866 | 10 |
| tune/multi-time query | 0.5 | 0.667 | 10.37 | 2710 | 0.75 | 0.556 | 8.56 | 2809 | 1.0 | 0.667 | 9.53 | 2336 | 4 |
| tune/relative-time query | 0.0 | 0.667 | 10.77 | 2442 | 1.0 | 0.667 | 8.13 | 2473 | 0.5 | 0.667 | 9.22 | 1710 | 1 |
| tune/single-time query / multi-keywords | 0.7 | 0.817 | 7.36 | 2397 | 0.8 | 0.733 | 7.17 | 2406 | 0.7 | 0.75 | 5.45 | 1520 | 5 |

Indexing: text index (BM25 + embeddings) 13.2s over 827 passages, $0.
Graph index (SelfGraph -> HydraDB): 559.8s, 1281 observations, LLM tokens 0, $0.
