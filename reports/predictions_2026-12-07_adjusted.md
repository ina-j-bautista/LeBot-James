# NBA predictions for 2026-12-07 (US date): final, adjusted for Giannis

Injury report: 2026-12-07 6:30 PM ET. Probabilities are integers 1–99, and each one is the chance the answer is YES.

Questions: Q1 home team wins · Q2 2+ players record a double-double · Q3 home bench outscores away bench (tie = No) · Q4 home team commits more turnovers (tie = No) · Q5 home team commits more fouls (tie = No) · Q6 both teams lead at some point in Q4 · Q7 both teams score 25+ in Q1 · Q8 any player scores 30+ · Q9 any player makes 5+ threes · Q10 a player on the losing team scores 25+

| game (away @ home) | tip (Manila) | tip (ET) | game id |
|---|---|---|---|
| MIA @ IND | 8:00 AM | 7:00 PM | 0022601212 |
| CHA @ TOR | 8:30 AM | 7:30 PM | 0022601213 |
| BKN @ CHI | 9:00 AM | 8:00 PM | 0022601214 |
| GSW @ NOP | 9:00 AM | 8:00 PM | 0022601215 |

## Entry 1: bot (calibrated)

| game | Q1 | Q2 | Q3 | Q4 | Q5 | Q6 | Q7 | Q8 | Q9 | Q10 |
|---|---|---|---|---|---|---|---|---|---|---|
| MIA @ IND | 58 | 56 | 71 | 46 | 43 | 31 | 62 | 25 | 64 | 36 |
| CHA @ TOR | 73 | 39 | 53 | 17 | 52 | 31 | 40 | 50 | 61 | 54 |
| BKN @ CHI | 71 | 35 | 76 | 38 | 37 | 31 | 58 | 47 | 60 | 54 |
| GSW @ NOP | 54 | 35 | 51 | 41 | 41 | 31 | 53 | 43 | 61 | 54 |

## Entry 2: hand (hedged, keeps 50% of the bot's distance from the base rate)

| game | Q1 | Q2 | Q3 | Q4 | Q5 | Q6 | Q7 | Q8 | Q9 | Q10 |
|---|---|---|---|---|---|---|---|---|---|---|
| MIA @ IND | 57 | 53 | 61 | 46 | 43 | 31 | 61 | 41 | 63 | 45 |
| CHA @ TOR | 64 | 45 | 52 | 31 | 48 | 31 | 50 | 53 | 61 | 54 |
| BKN @ CHI | 63 | 43 | 63 | 42 | 40 | 31 | 59 | 51 | 61 | 54 |
| GSW @ NOP | 55 | 43 | 51 | 43 | 42 | 31 | 56 | 50 | 61 | 54 |

## MIA @ IND: Giannis Antetokounmpo OUT, manual adjustment

The model's team stats assume Giannis plays. This season he has averaged 28.4 points and 32 minutes, scored 30+ in 9 of his 20 games, scored 25+ in 15 and had a double-double in 15. Without him, the rest of MIA has had a 30-point scorer in only 2 of 21 games.

| Q | model | adjusted | reason |
|---|---|---|---|
| Q1 | 43 | 58 | Losing Giannis is worth about 5 points of margin to IND, applied to the model's implied spread |
| Q2 | 73 | 56 | Takes out his ~75% double-double rate from the expected double-double count |
| Q3 | 68 | 71 | One of MIA's bench players moves into the starting lineup, so MIA's bench gets weaker |
| Q7 | 66 | 62 | MIA scores less, so it's less likely to reach 25 in Q1 |
| Q8 | 50 | 25 | He was the main source of 30-point games. Now it's IND (14%) plus the rest of MIA (~12%) |
| Q10 | 54 | 36 | MIA is now more likely to lose, and has no reliable 25-point scorer |

These were adjusted by hand from this season's box scores. They are not model output.

## Other injury flags (no adjustment made)

| game | player | status | effect if the flagged outcome happens |
|---|---|---|---|
| GSW @ NOP | Stephen Curry (GSW) | Questionable, out since Nov 11 | if he plays: Q1 down, Q8/Q9/Q10 up |
| BKN @ CHI | Josh Giddey (CHI) | Questionable | if he sits: Q1 and Q2 down a little |
| CHA @ TOR | Coby White (CHA) | Questionable | if he sits: Q1 up a little |
| MIA @ IND | Quenton Jackson (IND) | Out | small. Q1 and Q3 slightly lower than shown |
