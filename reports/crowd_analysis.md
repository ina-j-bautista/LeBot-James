# Crowd analysis

Generated 2026-12-15 00:01 from 340 settled markets.

crowd Brier = the crowd's average Brier, recovered from RBP (my Brier + RBP / (100 x multiplier)); crowd-mean Brier = Brier of the crowd's average probability (always lower: averaging cancels noise). 
crowd bias = crowd mean - actual yes rate (positive: the crowd says Yes too often). crowd slope = regression of the outcome on the crowd's forecast: below 1 the crowd is overconfident (its extremes are too extreme), above 1 underconfident. Slopes need ~30+ markets to mean much.

| entry | Q | n | avg RBP | my Brier | crowd Brier | est pts/game | crowd-mean Brier | crowd mean | yes rate | crowd bias | crowd slope |
|---|---|---|---|---|---|---|---|---|---|---|---|
| LeBot James | Q1 | 34 | 0.513 | 0.246 | 0.251 | 0.513 | 0.244 | 0.476 | 0.441 | 0.035 | 0.578 |
| LeBot James | Q2 | 34 | 3.035 | 0.224 | 0.255 | 3.035 | 0.246 | 0.499 | 0.471 | 0.029 | 0.821 |
| LeBot James | Q3 | 34 | 1.957 | 0.196 | 0.216 | 1.957 | 0.205 | 0.496 | 0.471 | 0.025 | 2.221 |
| LeBot James | Q4 | 34 | 1.450 | 0.206 | 0.221 | 1.450 | 0.215 | 0.483 | 0.529 | -0.047 | 2.192 |
| LeBot James | Q5 | 34 | 1.300 | 0.222 | 0.235 | 1.300 | 0.231 | 0.462 | 0.647 | -0.185 | 2.066 |
| LeBot James | Q6 | 34 | 0.549 | 0.239 | 0.244 | 0.549 | 0.239 | 0.330 | 0.353 | -0.023 | -4.808 |
| LeBot James | Q7 | 34 | 1.325 | 0.234 | 0.247 | 1.325 | 0.241 | 0.518 | 0.412 | 0.106 | 2.149 |
| LeBot James | Q8 | 34 | -1.494 | 0.269 | 0.254 | -1.494 | 0.244 | 0.532 | 0.559 | -0.027 | 0.852 |
| LeBot James | Q9 | 34 | 0.271 | 0.225 | 0.227 | 0.271 | 0.221 | 0.575 | 0.706 | -0.131 | 1.980 |
| LeBot James | Q10 | 34 | 0.218 | 0.249 | 0.252 | 0.218 | 0.244 | 0.525 | 0.471 | 0.054 | 2.308 |
