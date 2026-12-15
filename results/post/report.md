# Branch post-hackathon results (run at commit 4954039, 2026-12-15 18:03; answer model `llama3`, judge `llama3`)

Same answer model, prompt, judge and context budget (12 passages / 2,200 words) for every system. Submission numbers are from main's saved run (`results/answers_v2.jsonl`, commit 55745a3, 2026-12-15 13:25). This branch's corpus adds EOG and EPAM, which changes BM25 statistics, so baseline and v2 answers on old questions can differ slightly from main's.

Accuracy = LLM-judge score (CORRECT 1, PARTIAL 0.5). Diffs are paired, with bootstrap 95% CIs.

## v1's 72 (ADSK, AON, BIDU, CINF): post-hoc, seen

| system (run) | n | accuracy | num_recall |
|---|---|---|---|
| baseline (main 55745a3) | 72 | 0.750 | 0.654 |
| v2 (main 55745a3) | 72 | 0.799 | 0.762 |
| baseline (4954039) | 72 | 0.750 | 0.654 |
| v2 (4954039) | 72 | 0.792 | 0.762 |
| v3 (4954039) | 72 | 0.792 | 0.761 |

| comparison | accuracy diff [95% CI] | num_recall diff [95% CI] |
|---|---|---|
| v3 - baseline | +0.042 [-0.042, +0.125] (n=72) | +0.107 [+0.039, +0.183] (n=41) |
| v2 - baseline | +0.042 [-0.028, +0.118] (n=72) | +0.108 [+0.024, +0.202] (n=41) |
| v3 - v2 | +0.000 [-0.069, +0.069] (n=72) | -0.001 [-0.049, +0.048] (n=41) |

v3 retrieval routes: graph path: 39, no metric match in graph: 18, no graph observation for the matched metric in these quarters: 9, graph metric covers too little of the question's phrase: 6. Questions with a missing-quarter note: 14.

## CROX + DXC (42): was the clean test, now seen (q119 drove v3)

| system (run) | n | accuracy | num_recall |
|---|---|---|---|
| baseline (main 55745a3) | 42 | 0.583 | 0.507 |
| v2 (main 55745a3) | 42 | 0.595 | 0.484 |
| baseline (4954039) | 42 | 0.583 | 0.507 |
| v2 (4954039) | 42 | 0.595 | 0.484 |
| v3 (4954039) | 42 | 0.619 | 0.452 |

| comparison | accuracy diff [95% CI] | num_recall diff [95% CI] |
|---|---|---|
| v3 - baseline | +0.036 [-0.083, +0.155] (n=42) | -0.056 [-0.160, +0.040] (n=31) |
| v2 - baseline | +0.012 [-0.143, +0.155] (n=42) | -0.024 [-0.137, +0.089] (n=31) |
| v3 - v2 | +0.024 [-0.083, +0.131] (n=42) | -0.032 [-0.102, +0.042] (n=31) |

v3 retrieval routes: graph path: 39, no graph observation for the matched metric in these quarters: 2, no metric match in graph: 1. Questions with a missing-quarter note: 6.

## EOG + EPAM (79): new held-out test, unseen

| system (run) | n | accuracy | num_recall |
|---|---|---|---|
| baseline (4954039) | 79 | 0.614 | 0.591 |
| v2 (4954039) | 79 | 0.696 | 0.615 |
| v3 (4954039) | 79 | 0.703 | 0.628 |

| comparison | accuracy diff [95% CI] | num_recall diff [95% CI] |
|---|---|---|
| v3 - baseline | +0.089 [+0.006, +0.171] (n=79) | +0.037 [-0.002, +0.078] (n=48) |
| v2 - baseline | +0.082 [+0.006, +0.165] (n=79) | +0.024 [-0.039, +0.088] (n=48) |
| v3 - v2 | +0.006 [-0.082, +0.095] (n=79) | +0.013 [-0.051, +0.075] (n=48) |

v3 retrieval routes: graph path: 40, graph metric covers too little of the question's phrase: 18, no metric match in graph: 16, no graph observation for the matched metric in these quarters: 5. Questions with a missing-quarter note: 20.

By question type (v3 - baseline, accuracy):

| question type | n | v3 | baseline | diff [95% CI] |
|---|---|---|---|---|
| multi-time query | 33 | 0.636 | 0.470 | +0.167 [+0.045, +0.303] |
| relative-time query | 31 | 0.790 | 0.758 | +0.032 [-0.097, +0.161] |
| single-time query / multi-companies | 3 | 0.667 | 0.667 | +0.000 [+0.000, +0.000] |
| single-time query / multi-keywords | 12 | 0.667 | 0.625 | +0.042 [-0.208, +0.292] |

## Cost and latency

Mean latency per question (retrieval + answer, s): baseline 9.2, graph_v2 9.5, graph_v3 15.8. Cost $0 (local model).
v3 graph index (8 companies): 78.9 s, 4026 observations, no LLM calls.
