# Results (2026-12-15 18:03, model `llama3`, judge `llama3`, cache on, commit 4954039)

Accuracy = mean LLM-judge score (CORRECT=1, PARTIAL=0.5). num_recall = share of gold numbers in the answer.
Latency = retrieval + answer generation per question (seconds, uncached timing). Cost per question in summary.json (local model = $0).

| split / type | baseline acc | baseline num_recall | baseline latency s | baseline prompt tok | graph_v2 acc | graph_v2 num_recall | graph_v2 latency s | graph_v2 prompt tok | graph_v3 acc | graph_v3 num_recall | graph_v3 latency s | graph_v3 prompt tok | n |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| test/all | 0.658 | 0.591 | 9.18 | 2780 | 0.71 | 0.631 | 9.52 | 2809 | 0.718 | 0.628 | 15.85 | 2796 | 193 |
| test/all, added2 companies | 0.736 | 0.647 | 9.51 | 2747 | 0.764 | 0.732 | 10.14 | 2748 | 0.755 | 0.738 | 10.11 | 2749 | 53 |
| test/all, first2 companies | 0.789 | 0.674 | 9.07 | 2729 | 0.868 | 0.845 | 9.16 | 2748 | 0.895 | 0.823 | 9.55 | 2754 | 19 |
| test/all, fresh2 companies | 0.583 | 0.507 | 9.43 | 2693 | 0.595 | 0.484 | 9.54 | 2741 | 0.619 | 0.452 | 9.17 | 2726 | 42 |
| test/all, holdout2 companies | 0.614 | 0.591 | 8.85 | 2861 | 0.696 | 0.615 | 9.18 | 2901 | 0.703 | 0.628 | 24.76 | 2876 | 79 |
| test/all, v1's 72 (first2+added2) | 0.75 | 0.654 | 9.39 | 2742 | 0.792 | 0.762 | 9.89 | 2748 | 0.792 | 0.761 | 9.96 | 2750 | 72 |
| test/multi-time query | 0.603 | 0.574 | 8.87 | 2805 | 0.726 | 0.649 | 9.4 | 2824 | 0.685 | 0.7 | 21.41 | 2827 | 73 |
| test/relative-time query | 0.703 | 0.554 | 9.36 | 2798 | 0.739 | 0.622 | 9.69 | 2853 | 0.761 | 0.557 | 13.17 | 2813 | 69 |
| test/single-time query / multi-companies | 0.75 | 0.5 | 9.13 | 2752 | 0.375 | 0.333 | 8.85 | 2752 | 0.75 | 0.5 | 37.4 | 2752 | 4 |
| test/single-time query / multi-keywords | 0.67 | 0.636 | 9.4 | 2718 | 0.67 | 0.644 | 9.53 | 2726 | 0.702 | 0.632 | 9.3 | 2727 | 47 |

Indexing: text index (BM25 + embeddings) 11.5s over 3246 passages, $0.
Graph index (SelfGraph -> HydraDB): 78.9s, 4026 observations, LLM tokens 0, $0.
