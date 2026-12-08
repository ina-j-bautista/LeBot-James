"""Market-implied probabilities next to the simulator for one date -> reports/market_<date>.md."""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import pandas as pd

from forecaster.config import ROOT
from forecaster.evaluate.base_rates import md_table
from forecaster.ingest import odds
from forecaster.models import interim, market

MARKET_QS = ["q1", "q2", "q7", "q8", "q9", "q10"]


def roster_sides(con, game_date: str, home_id: int, away_id: int, season: str) -> dict[str, str]:
    """Player name -> 'home'/'away' from current-season appearances (for Q10)."""
    from forecaster.models import players

    pg = players.load_player_games(con, game_date, season)
    team = players.current_team(pg, season)
    names = pg.drop_duplicates("player_id").set_index("player_id")["player_name"]
    side = {int(home_id): "home", int(away_id): "away"}
    return {names[pid]: side[t] for pid, t in team.items() if t in side and pid in names.index}


def run(con, game_date: str, n_sims: int = 20000, client: odds.OddsClient | None = None) -> tuple[Path, pd.DataFrame]:
    from forecaster.ingest.schedule import games_on
    from forecaster.models.game import simulate

    from nba_api.stats.static import teams

    full = {t["id"]: t["full_name"] for t in teams.get_teams()}
    client = client or odds.OddsClient()
    upcoming = games_on(game_date)
    nba_lines = odds.nba_live_lines(game_date)          # free: h2h + spreads keyed by NBA game id
    notes, ev_of = [], {}
    try:
        events = client.events(game_date)               # free endpoint; also refreshes the usage reading
        ev_of = odds.match_events(events, upcoming)
    except odds.MissingKey as err:
        notes.append(f"No props: {err}")
    rows, cov = [], []
    for _, g in upcoming.iterrows():
        home, away = full[int(g["home_team_id"])], full[int(g["away_team_id"])]
        game = nba_lines.get(g["game_id"], odds.nba_lines_frame({"homeTeamId": 0, "awayTeamId": 0}))
        props = odds.outcomes_frame({})
        eid = ev_of.get(g["game_id"])
        if eid is not None:
            try:
                props = odds.outcomes_frame(client.event_odds(game_date, eid))
            except odds.BudgetExhausted as err:
                notes.append(str(err))
                ev_of = {}                               # no further credit-costing calls this run
        name = f"{g['away_tricode']} @ {g['home_tricode']}"
        cov.append(odds.coverage(pd.concat([game, props], ignore_index=True)).assign(game=name))
        sides = roster_sides(con, game_date, g["home_team_id"], g["away_team_id"], g["season"])
        mk = market.market_probs(game, props, home, away, sides)
        sim = simulate(con, int(g["home_team_id"]), int(g["away_team_id"]), game_date, n=n_sims)
        for q in interim.QS:
            rows.append({"game": name, "question": q.upper(), "simulator": round(100 * sim[q]),
                         "market": None if mk.get(q) is None else round(100 * mk[q])})
    df = pd.DataFrame(rows)
    usage = odds.load_usage()
    out = ROOT / "reports" / f"market_{game_date}.md"
    text = [f"# Market vs simulator, {game_date}", "",
            f"Generated {dt.datetime.now():%Y-%m-%d %H:%M}. Odds API credits this run: {client.credits_used}; "
            f"month to date: {usage['used']} used, {usage['remaining']} remaining "
            f"(guard stops at {odds.BUDGET_LIMIT}).",
            "Q1 from the free NBA live odds feed; Q8/Q9/Q10 from Odds API alternate lines (flat "
            f"{market.ONE_SIDED_MARGIN:.0%} vig removed). Market = median across books; blank = no market. "
            "Uncalibrated simulator.", ""]
    text += [f"- {n}" for n in dict.fromkeys(notes)] + ([""] if notes else [])
    for game, g in df.groupby("game", sort=False):
        text += [f"## {game}", "", md_table(g.set_index("question")[["simulator", "market"]], fmt="{:.0f}"), ""]
    if cov:
        c = pd.concat(cov, ignore_index=True)
        if len(c):
            text += ["## Coverage (books returning each market)", "",
                     md_table(c.set_index("game")[["market", "books", "rows"]]), ""]
    out.write_text("\n".join(text), encoding="utf-8")
    return out, df
