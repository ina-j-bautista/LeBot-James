"""Late-check sheet: one line per game of what to verify by hand before tip (nothing here changes a forecast).

  Q1       the home no-vig probability used, where it came from and when it was pulled
  scorers  each team's top 2 by ppg this season, with any injury-report status that isn't Available
  Q8/Q10   Questionable/Doubtful players averaging DRIVER_PPG+ (same cut as injuries.affected_questions)

Lines are kept in reports/latecheck_<date>.csv so games not re-priced in a run keep their own line.
"""

from __future__ import annotations

import pandas as pd

from forecaster.ingest.injuries import OPEN_STATUSES, norm_name, team_ids_by_name

DRIVER_PPG = 18.0
MIN_GP = 5                  # fewer games than this: ppg is too noisy to call someone a top scorer
COLS = ["game_id", "game", "line"]
SOURCE_TEXT = {"moneyline": "moneyline, free NBA feed", "spread": "from the spread, no moneyline posted",
               "cache": "moneyline, cached Odds API pull"}


def season_scorers(pg: pd.DataFrame, season: str) -> pd.DataFrame:
    """player, key, team_id (latest team), gp, ppg over the whole season (so a traded player keeps his ppg)."""
    from forecaster.models.players import current_team

    cur = pg[(pg["season"] == season) & ~pg["dnp"].astype(bool)]
    out = cur.groupby("player_id").agg(player=("player_name", "last"), gp=("pts", "size"), ppg=("pts", "mean"))
    out["team_id"] = current_team(pg, season)
    out["key"] = out["player"].map(norm_name)
    return out.reset_index(drop=True)


def status_by_player(report: pd.DataFrame | None) -> dict[tuple[int, str], str]:
    """(team_id, normalized name) -> status."""
    if report is None or report.empty:
        return {}
    ids = report["Team"].map(team_ids_by_name())
    return {(int(t), norm_name(n)): s for t, n, s in zip(ids, report["Player Name"], report["Current Status"])
            if pd.notna(t)}


def q1_text(snap: dict) -> str:
    p, at = snap.get("p_home"), snap.get("p_pulled_at")
    if p is None or pd.isna(p):
        return "Q1 no market line (model used)"
    when = f", {pd.Timestamp(at).tz_convert('Asia/Manila'):%a %H:%M} Manila" if at is not None else ", pull time not recorded"
    return f"Q1 home {100 * p:.1f}% ({SOURCE_TEXT.get(snap.get('p_source'), 'source not recorded')}{when})"


def _player(r, status: dict) -> str:
    s = status.get((int(r.team_id), r.key))
    return f"{r.player} {r.ppg:.1f}" + (f" **{s}**" if s and s != "Available" else "")


def game_line(g, snap: dict, scorers: pd.DataFrame, status: dict | None) -> str:
    """status None = no injury report (say so rather than imply everyone is healthy)."""
    st = status or {}
    parts = [q1_text(snap)]
    teams = [(int(g["away_team_id"]), g["away_tricode"]), (int(g["home_team_id"]), g["home_tricode"])]
    for tid, tri in teams:
        top = scorers[(scorers["team_id"] == tid) & (scorers["gp"] >= MIN_GP)].nlargest(2, "ppg")
        parts.append(f"{tri}: " + (", ".join(_player(r, st) for r in top.itertuples()) or "no data"))
    if status is None:
        return "; ".join(parts + ["Q8/Q10 drivers: injury report unavailable"])
    sides = scorers[scorers["team_id"].isin([t for t, _ in teams]) & (scorers["ppg"] >= DRIVER_PPG)]
    tri_of = dict(teams)
    drv = [f"{r.player} ({tri_of[int(r.team_id)]}, {st[(int(r.team_id), r.key)]})"
           for r in sides.sort_values("ppg", ascending=False).itertuples()
           if st.get((int(r.team_id), r.key)) in OPEN_STATUSES]
    return "; ".join(parts + ["Q8/Q10 drivers: " + (", ".join(drv) or "none")])


def build(con, game_date: str, upcoming: pd.DataFrame, snap: dict[str, dict], report: pd.DataFrame | None) -> pd.DataFrame:
    """game_id, game, line for each upcoming game (report None = unavailable)."""
    from forecaster.models.players import load_player_games

    season = str(upcoming["season"].iloc[0])
    scorers = season_scorers(load_player_games(con, game_date, season), season)
    status = None if report is None else status_by_player(report)
    return pd.DataFrame([{"game_id": g["game_id"], "game": f"{g['away_tricode']} @ {g['home_tricode']}",
                          "line": game_line(g, snap.get(g["game_id"], {}), scorers, status)}
                         for g in upcoming.to_dict("records")], columns=COLS)


def merge(old: pd.DataFrame | None, new: pd.DataFrame) -> pd.DataFrame:
    """Games not in `new` (tipped, or outside --game) keep their stored line."""
    return new if old is None else pd.concat([old[~old["game_id"].isin(new["game_id"])], new], ignore_index=True)


def render(sheet: pd.DataFrame | None, games: list[str]) -> list[str]:
    """Markdown section, in the report's game order."""
    if sheet is None or sheet.empty:
        return []
    line = dict(zip(sheet["game"], sheet["line"]))
    return ["## Late-check sheet", "",
            f"Top 2 scorers by ppg. Drivers = Questionable/Doubtful players at {DRIVER_PPG:.0f}+ ppg. They can swing "
            "the Q10 result, but the submitted Q10 is a base rate and won't move with their status.", "",
            *[f"- **{g}**: {line[g]}" for g in games if g in line], ""]
