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
