# Brief: setting up The Odds API for an NBA forecasting bot

I'm building a bot that forecasts 10 yes/no questions for every NBA game (a forecasting contest scored with the Brier score). The model is a Monte Carlo simulator. I want to add sportsbook prices as a second opinion. My coding agent (Claude Code) will write the code. **I need your help working out which API plan, endpoints and market keys to use, and what it costs.** Please check every detail against the current official docs at the-odds-api.com, because things I list below may be out of date.

## The 10 questions and the market that would help each one

| # | Question (every question counts overtime unless noted) | Useful market |
|---|---|---|
| Q1 | Home team wins | moneyline (`h2h`), spread |
| Q2 | 2+ players record a double-double (both teams) | player double-double props |
| Q3 | Home bench outscores away bench (tie = No) | none expected |
| Q4 | Home team commits more turnovers (tie = No) | none expected (team turnover props?) |
| Q5 | Home team commits more fouls (tie = No) | none expected |
| Q6 | Both teams lead at some point in the 4th quarter (OT excluded) | spread and total (indirect) |
| Q7 | Both teams score 25+ in the 1st quarter | 1st-quarter totals / team totals, 1st-quarter spread |
| Q8 | Any player scores 30+ | player points props, alternate lines (30+) |
| Q9 | Any player makes 5+ threes | player threes props, alternate lines (5+) |
| Q10 | A player on the losing team scores 25+ | player points (25+) plus moneyline |

For Q2/Q8/Q9 the plan is to remove the bookmaker margin from each player's price and combine the players: P(any) = 1 − Π(1 − p_i). Alternate lines matter because the standard line (say 27.5 points) doesn't answer "30+".

## Questions I need answered

1. **Plans and credits:** what does the free tier give per month, and what do the paid tiers cost? How exactly are credits charged for (a) the main `/v4/sports/basketball_nba/odds` endpoint and (b) the per-event `/v4/sports/basketball_nba/events/{eventId}/odds` endpoint, per market and per region? Does an empty result still cost credits?
2. **Market keys for NBA** (exact spelling): moneyline, spreads, totals; 1st-quarter totals, team totals and spread; player points, player points alternate, player threes, player threes alternate, player double-double (and triple-double, if it exists). Which of these are main-endpoint markets and which are per-event only?
3. **Bookmakers and regions:** which region (`us`, `us2`, ...) and which books actually carry NBA player props and alternate lines through this API? Which books are reliable for 1st-quarter markets? Is there a "sharp" book worth using as the reference (e.g. Pinnacle via the `eu` region)?
4. **Timing:** how early on game day do props get posted, and how often do they update? I submit about 1 hour before tip-off (games are 7–10 pm ET).
5. **Historical data:** does the historical endpoint include player props and 1st-quarter markets, how far back does it go, and what does it cost per call? A full NBA season is about 1,230 games.
6. **Cheaper historical alternative:** I only need **closing spread, total and home moneyline** for the 2023-24 to 2025-26 regular seasons (to learn how much the market adds on top of my model). Is there a reputable free or cheap downloadable dataset (CSV) with these? Please name it and tell me which columns and date range it covers.
7. **Budget:** about 4–10 NBA games per day, one pull per game about 1 hour before tip. What's the cheapest set of markets and calls that covers Q1, Q2, Q7, Q8, Q9 and Q10, and roughly how many credits a month would that use? Which plan does that need?

## What to give back

Please end with a block I can paste straight to Claude Code:

```
PLAN: <tier, monthly credits, price>
REGIONS / BOOKMAKERS: <...>
MAIN ENDPOINT MARKETS: <key list>
PER-EVENT MARKETS: <key list>
CREDIT COST: main = <formula>; per-event = <formula>
DAILY USAGE ESTIMATE: <credits per game> x <games> = <per day>, <per month>
HISTORICAL: <endpoint yes/no, cost, coverage> | ALTERNATIVE DATASET: <name, link, columns, seasons>
GOTCHAS: <anything surprising: rate limits, name formats, alternate-line quirks>
```

Note: the API key goes into the project's `.env` file as `ODDS_API_KEY=...`. Never paste the key into this chat.
