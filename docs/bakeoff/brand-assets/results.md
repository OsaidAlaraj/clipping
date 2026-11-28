# Brand assets: green-screen proof (synthetic sample)

Sample: a moving orange logo on a flat #00FF00 background, edges blurred so the green bleeds into them like a real keyed file. Rendered at 540x960 for TikTok inside the one encode (`encodes = 1` in every run).

| Run | Green dominance of the logo's edge pixels (0 = clean) | Leftover green-screen pixels |
|---|---|---|
| Plain chroma key | 3.67 | 0 |
| Key + despill (the system) | 0.08 | 0 |

Edge pixels are a 3 px ring either side of the logo outline in the finished frame at 1.0 s; green dominance is G minus the larger of R and B, never below 0.

Placement: the logo is inside the TikTok safe box, the hook title shows below it while it is on screen, and the captions sit in the middle band, so nothing overlaps (see `contact-sheet.png`: columns are before / plain key / key + despill / PNG with alpha, rows are 1.0 s, 2.2 s, 4.0 s).
