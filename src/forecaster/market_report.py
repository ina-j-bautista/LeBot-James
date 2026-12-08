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


def run(con, game_date: str, n_sims: int = 20000, client: odds.OddsClient | None = None,
        alt_check: bool = False) -> tuple[Path, pd.DataFrame]:
    from forecaster.ingest.schedule import games_on
    from forecaster.market_live import snapshot
    from forecaster.models.game import simulate

    client = client or odds.OddsClient()
    upcoming = games_on(game_date)
    snap, notes = snapshot(con, game_date, upcoming, client, alt_check=alt_check)
    rows = []
    for _, g in upcoming.iterrows():
        name = f"{g['away_tricode']} @ {g['home_tricode']}"
        m = snap.get(g["game_id"], {})
        mk = {"q1": m.get("p_home"), "q8": m.get("props_q8"), "q9": m.get("props_q9"), "q10": m.get("props_q10")}
        sim = simulate(con, int(g["home_team_id"]), int(g["away_team_id"]), game_date, n=n_sims)
        for q in interim.QS:
            alt = m.get(f"alt_{q}")
            rows.append({"game": name, "question": q.upper(), "simulator": round(100 * sim[q]),
                         "market": None if mk.get(q) is None else round(100 * mk[q]),
                         "alt_check": None if alt is None else round(100 * alt),
                         "total": m.get("total"), "spread": m.get("home_spread")})
    df = pd.DataFrame(rows)
    usage = odds.load_usage()
    out = ROOT / "reports" / f"market_{game_date}.md"
    text = [f"# Market vs simulator, {game_date}", "",
            f"Generated {dt.datetime.now():%Y-%m-%d %H:%M}. Odds API credits this run: {client.credits_used}; "
            f"month to date: {usage['used']} used, {usage['remaining']} remaining "
            f"(guard stops at {odds.BUDGET_LIMIT}).",
            "Q1 from the free NBA live odds feed; Q8/Q9/Q10 from the standard two-sided player_points/player_threes "
            "lines (de-vigged; NB for points, Poisson for threes); alt_check = alternate lines with a flat "
            f"{market.ONE_SIDED_MARGIN:.0%} vig. Uncalibrated simulator.", ""]
    text += [f"- {n}" for n in notes] + ([""] if notes else [])
    for game, g in df.groupby("game", sort=False):
        first = g.iloc[0]
        text += [f"## {game} (total {first['total']}, home spread {first['spread']})", "",
                 md_table(g.set_index("question")[["simulator", "market", "alt_check"]], fmt="{:.0f}"), ""]
    out.write_text("\n".join(text), encoding="utf-8")
    return out, df
