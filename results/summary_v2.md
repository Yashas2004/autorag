# Results (2026-12-15 13:25, model `llama3`, cache on)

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
