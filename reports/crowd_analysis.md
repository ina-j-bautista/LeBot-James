# Crowd analysis

Generated 2026-12-08 13:42 from 40 settled markets.

crowd Brier = the crowd's average Brier, recovered from RBP (my Brier + RBP / (100 x multiplier)); crowd-mean Brier = Brier of the crowd's average probability (always lower: averaging cancels noise). 
crowd bias = crowd mean - actual yes rate (positive: the crowd says Yes too often). crowd slope = regression of the outcome on the crowd's forecast: below 1 the crowd is overconfident (its extremes are too extreme), above 1 underconfident. Slopes need ~30+ markets to mean much.

| entry | Q | n | avg RBP | my Brier | crowd Brier | est pts/game | crowd-mean Brier | crowd mean | yes rate | crowd bias | crowd slope |
|---|---|---|---|---|---|---|---|---|---|---|---|
| LeBot James | Q1 | 4 | -4.425 | 0.261 | 0.217 | -4.425 | 0.211 | 0.545 | 0.500 | 0.045 |  |
| LeBot James | Q2 | 4 | 2.198 | 0.308 | 0.330 | 2.198 | 0.320 | 0.472 | 0.500 | -0.028 |  |
| LeBot James | Q3 | 4 | 1.587 | 0.256 | 0.272 | 1.588 | 0.262 | 0.555 | 0.750 | -0.195 |  |
| LeBot James | Q4 | 4 | 3.258 | 0.158 | 0.191 | 3.257 | 0.186 | 0.415 | 0.250 | 0.165 |  |
| LeBot James | Q5 | 4 | 0.210 | 0.290 | 0.292 | 0.210 | 0.289 | 0.442 | 0.750 | -0.308 |  |
| LeBot James | Q6 | 4 | -0.097 | 0.286 | 0.285 | -0.097 | 0.278 | 0.342 | 0.500 | -0.158 |  |
| LeBot James | Q7 | 4 | 1.837 | 0.190 | 0.209 | 1.838 | 0.201 | 0.542 | 0.500 | 0.042 |  |
| LeBot James | Q8 | 4 | -8.227 | 0.340 | 0.257 | -8.227 | 0.245 | 0.495 | 0.750 | -0.255 |  |
| LeBot James | Q9 | 4 | 1.032 | 0.203 | 0.214 | 1.033 | 0.205 | 0.587 | 0.750 | -0.163 |  |
| LeBot James | Q10 | 4 | 2.688 | 0.231 | 0.258 | 2.687 | 0.250 | 0.515 | 0.250 | 0.265 |  |
