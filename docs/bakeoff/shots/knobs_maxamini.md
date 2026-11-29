| variant | kept | pool | precision | recall | recall(>=90) | pool recall | cost |
|---|---|---|---|---|---|---|---|
| loose | 7 | 15 | 0.57 | 0.13 | 0.27 | 0.39 | $0.059 |
| k_b | 15 | 27 | 0.53 | 0.35 | 0.18 | 0.61 | $0.061 |
| k_c | 20 | 28 | 0.70 | 0.52 | 0.55 | 0.71 | $0.062 |
| k_d | 20 | 29 | 0.75 | 0.58 | 0.45 | 0.71 | $0.051 |
| k_e | 15 | 27 | 0.67 | 0.42 | 0.27 | 0.68 | $0.049 |

Opus clips cover 1202s of 1980s (61%); so the random baseline below matters.

| n windows (45 s, non-overlapping random) | precision | recall | recall(>=90) |
|---|---|---|---|
| 7 | 0.68 | 0.18 | 0.21 |
| 15 | 0.67 | 0.38 | 0.43 |
| 20 | 0.67 | 0.51 | 0.55 |

Do our scores rank clips like Opus's virality score? (Spearman over our clips that overlap an Opus pick; 0 = unrelated)

| variant | n | Spearman | mean Opus score of our top-5 | of our bottom-5 |
|---|---|---|---|---|
| loose | 11 | 0.40 | 90.4 | 83.6 |
| k_b | 15 | -0.11 | 84.2 | 88.0 |
| k_c | 18 | -0.22 | 86.0 | 87.8 |
| k_d | 19 | 0.36 | 94.4 | 86.6 |
| k_e | 16 | 0.01 | 88.4 | 88.8 |
