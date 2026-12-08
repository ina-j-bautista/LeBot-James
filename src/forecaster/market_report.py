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

    client = client or odds.OddsClient()
    upcoming = games_on(game_date)
    events = client.events(game_date)
    ev_of = odds.match_events(events, upcoming)
    lines = {e["id"]: e for e in client.game_lines(game_date)}
    rows = []
    for _, g in upcoming.iterrows():
        eid = ev_of.get(g["game_id"])
        if eid is None:
            continue
        ev = next(e for e in events if e["id"] == eid)
        props = odds.outcomes_frame(client.event_odds(game_date, eid))
        game = odds.outcomes_frame(lines.get(eid, {"bookmakers": []}))
        sides = roster_sides(con, game_date, g["home_team_id"], g["away_team_id"], g["season"])
        mk = market.market_probs(game, props, ev["home_team"], ev["away_team"], sides)
        sim = simulate(con, int(g["home_team_id"]), int(g["away_team_id"]), game_date, n=n_sims)
        name = f"{g['away_tricode']} @ {g['home_tricode']}"
        for q in interim.QS:
            rows.append({"game": name, "question": q.upper(), "simulator": round(100 * sim[q]),
                         "market": None if mk.get(q) is None else round(100 * mk[q])})
    df = pd.DataFrame(rows)
    out = ROOT / "reports" / f"market_{game_date}.md"
    text = [f"# Market vs simulator, {game_date}", "",
            f"Generated {dt.datetime.now():%Y-%m-%d %H:%M}. Credits used this run: {client.credits_used}. "
            "Market = de-vigged median across books; blank = no market. Uncalibrated simulator.", ""]
    for game, g in df.groupby("game", sort=False):
        text += [f"## {game}", "", md_table(g.set_index("question")[["simulator", "market"]], fmt="{:.0f}"), ""]
    out.write_text("\n".join(text), encoding="utf-8")
    return out, df
