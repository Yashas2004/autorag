#### Paired bootstrap (graph_v2 - baseline), 10,000 resamples, seed 0

| split | metric | n | mean diff | 95% CI |
|---|---|---|---|---|
| test | judge | 114 | +0.035 | [-0.039, +0.105] |
| test | num_recall | 72 | +0.051 | [-0.018, +0.123] |
| test (v1's 72 companies) | judge | 72 | +0.049 | [-0.021, +0.125] |
| test (v1's 72 companies) | num_recall | 41 | +0.108 | [+0.024, +0.202] |
| test (first2 companies) | judge | 19 | +0.105 | [-0.053, +0.263] |
| test (first2 companies) | num_recall | 11 | +0.171 | [-0.023, +0.408] |
| test (added2 companies) | judge | 53 | +0.028 | [-0.057, +0.113] |
| test (added2 companies) | num_recall | 30 | +0.085 | [-0.001, +0.182] |
| test (fresh2 companies) | judge | 42 | +0.012 | [-0.143, +0.155] |
| test (fresh2 companies) | num_recall | 31 | -0.024 | [-0.137, +0.089] |
| tune | judge | 10 | +0.150 | [-0.100, +0.400] |
| tune | num_recall | 9 | -0.065 | [-0.157, +0.000] |
