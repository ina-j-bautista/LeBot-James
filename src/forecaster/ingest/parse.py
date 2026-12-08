"""Pure functions turning raw nba_api JSON into table rows. No I/O here."""

from __future__ import annotations

import re
from typing import Any

REGULATION_MINUTES = 240  # team minutes (5 players x 48)
OT_TEAM_MINUTES = 25      # 5 players x 5


# ---------- small helpers ----------

def parse_minutes(value: Any) -> float:
    """'33:15' or 'PT33M15.00S' -> 33.25. Blank/None -> 0.0."""
    if value in (None, ""):
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)
    s = str(value)
    m = re.fullmatch(r"PT(\d+)M([\d.]+)S", s)
    if m:
        return int(m.group(1)) + float(m.group(2)) / 60
    if ":" in s:
        mins, secs = s.split(":", 1)
        return int(mins) + float(secs) / 60
    return float(s)


def parse_clock(value: str) -> float | None:
    """'PT11M32.00S' -> 692.0 seconds remaining in the period."""
    m = re.fullmatch(r"PT(\d+)M([\d.]+)S", value or "")
    return int(m.group(1)) * 60 + float(m.group(2)) if m else None


def season_from_game_id(game_id: str) -> str:
    """'0022600001' -> '2026-27'."""
    start = 2000 + int(game_id[3:5])
    return f"{start}-{str(start + 1)[-2:]}"


# ---------- schedule / games ----------

def parse_gamelog(gamelog: dict, season: str) -> list[dict]:
    """LeagueGameLog (team rows) -> one dict per regular-season game.

    Rest days are filled later from the full schedule (see derive.py).
    """
    rs = gamelog["resultSets"][0]
    idx = {h: i for i, h in enumerate(rs["headers"])}
    by_game: dict[str, dict] = {}
    for row in rs["rowSet"]:
        gid = row[idx["GAME_ID"]]
        if not gid.startswith("002"):  # regular season only (excludes e.g. NBA Cup final)
            continue
        g = by_game.setdefault(gid, {"game_id": gid, "game_date": row[idx["GAME_DATE"]][:10],
                                     "season": season})
        side = "home" if " vs. " in row[idx["MATCHUP"]] else "away"
        g[f"{side}_team_id"] = row[idx["TEAM_ID"]]
        g[f"{side}_tricode"] = row[idx["TEAM_ABBREVIATION"]]
        g[f"{side}_pts"] = row[idx["PTS"]]
        g[f"{side}_tov"] = row[idx["TOV"]]  # includes team turnovers
        g["n_ot"] = max(0, (int(row[idx["MIN"]]) - REGULATION_MINUTES) // OT_TEAM_MINUTES)
    games = [g for g in by_game.values() if "home_team_id" in g and "away_team_id" in g]
    for g in games:
        g.update(home_rest_days=None, away_rest_days=None, home_b2b=None, away_b2b=None)
    return sorted(games, key=lambda g: (g["game_date"], g["game_id"]))


# ---------- box score (traditional v3) ----------

def _player_row(game_id: str, team_id: int, p: dict) -> dict:
    s = p["statistics"]
    minutes = parse_minutes(s.get("minutes"))
    return {
        "game_id": game_id,
        "team_id": team_id,
        "player_id": p["personId"],
        "player_name": f"{p.get('firstName', '')} {p.get('familyName', '')}".strip(),
        "starter": bool(p.get("position")),  # START_POSITION not blank
        "position": p.get("position") or None,
        "dnp": minutes == 0,
        "comment": (p.get("comment") or "").strip() or None,
        "minutes": round(minutes, 4),
        "pts": s["points"], "reb": s["reboundsTotal"], "oreb": s["reboundsOffensive"],
        "dreb": s["reboundsDefensive"], "ast": s["assists"], "stl": s["steals"],
        "blk": s["blocks"], "tov": s["turnovers"], "pf": s["foulsPersonal"],
        "fgm": s["fieldGoalsMade"], "fga": s["fieldGoalsAttempted"],
        "fg3m": s["threePointersMade"], "fg3a": s["threePointersAttempted"],
        "ftm": s["freeThrowsMade"], "fta": s["freeThrowsAttempted"],
        "plus_minus": s.get("plusMinusPoints"),
    }


def parse_player_box(box: dict) -> list[dict]:
    b = box["boxScoreTraditional"]
    rows = []
    for side in ("homeTeam", "awayTeam"):
        t = b[side]
        rows += [_player_row(b["gameId"], t["teamId"], p) for p in t["players"]]
    return rows


# ---------- summary (v3) ----------

def _postgame_stats(summary: dict, side: str) -> dict:
    s = summary["boxScoreSummary"].get("postgameCharts") or {}
    return (s.get(side) or {}).get("statistics") or {}


def parse_period_scores(summary: dict) -> list[dict]:
    s = summary["boxScoreSummary"]
    return [
        {"game_id": s["gameId"], "team_id": s[side]["teamId"], "period": p["period"], "pts": p["score"]}
        for side in ("homeTeam", "awayTeam")
        for p in s[side]["periods"]
    ]


def summary_is_empty(summary: dict) -> bool:
    """The summary endpoint returns an all-null shell for a few games (e.g. 0022500259)."""
    s = summary.get("boxScoreSummary") or {}
    return not s.get("gameId") or not s.get("homeTeam") or not s.get("awayTeam")


def period_scores_from_pbp(pbp_rows: list[dict], home_id: int, away_id: int) -> list[dict]:
    """Fallback when the summary is empty: points per period from the pbp running score."""
    return [
        row
        for q in quarter_states(pbp_rows)
        for row in (
            {"game_id": q["game_id"], "team_id": home_id, "period": q["period"],
             "pts": q["home_end"] - q["home_start"]},
            {"game_id": q["game_id"], "team_id": away_id, "period": q["period"],
             "pts": q["away_end"] - q["away_start"]},
        )
    ]


def parse_team_box(box: dict, summary: dict, players: list[dict],
                   pbp_rows: list[dict] | None = None,
                   tov_fallback: dict[int, int] | None = None) -> list[dict]:
    """Team totals from the box score + summary; starter/bench split from player rows.

    If the summary is empty, period scores come from `pbp_rows` and total turnovers from
    `tov_fallback` (team_id -> LeagueGameLog TOV). Neither the pbp nor the box score team
    line contains team turnovers, but the game log does (matched the summary in 3,016/3,016
    team-games checked).
    """
    b = box["boxScoreTraditional"]
    empty = summary_is_empty(summary)
    if empty and (pbp_rows is None or not tov_fallback):
        raise ValueError(f"{b['gameId']}: summary is empty; need pbp_rows and tov_fallback")
    periods = (period_scores_from_pbp(pbp_rows, b["homeTeamId"], b["awayTeamId"]) if empty
               else parse_period_scores(summary))
    rows = []
    for side in ("homeTeam", "awayTeam"):
        t = b[side]
        st = t["statistics"]
        pg = {} if empty else _postgame_stats(summary, side)
        team_pl = [p for p in players if p["team_id"] == t["teamId"]]
        q = {p["period"]: p["pts"] for p in periods if p["team_id"] == t["teamId"]}
        # AMBIGUITY: Q4 says "team TOV in box score". We store total turnovers incl. team
        # turnovers (shot-clock etc.), as the official box score's TOV line does. Prefer the
        # summary's turnoversTotal; fall back to the game log's TOV, then player turnovers.
        player_tov = sum(p["tov"] for p in team_pl)
        if pg.get("turnoversTotal") is not None:
            tov = int(pg["turnoversTotal"])
        elif tov_fallback and tov_fallback.get(t["teamId"]) is not None:
            tov = int(tov_fallback[t["teamId"]])
        else:
            tov = player_tov + int(pg.get("turnoversTeam") or 0)
        tov_team = tov - player_tov
        rows.append({
            "game_id": b["gameId"],
            "team_id": t["teamId"],
            "is_home": side == "homeTeam",
            "pts": st["points"],
            "tov": tov,
            "tov_team": tov_team,
            "pf": st["foulsPersonal"],
            "fga": st["fieldGoalsAttempted"],
            "fta": st["freeThrowsAttempted"],
            "oreb": st["reboundsOffensive"],
            "q1_pts": q.get(1), "q2_pts": q.get(2), "q3_pts": q.get(3), "q4_pts": q.get(4),
            "ot_pts": sum(v for k, v in q.items() if k > 4),
            "starter_pts": sum(p["pts"] for p in team_pl if p["starter"]),
            "bench_pts": sum(p["pts"] for p in team_pl if not p["starter"]),
        })
    return rows


def parse_game_meta(summary: dict) -> dict:
    s = summary["boxScoreSummary"]
    pg = _postgame_stats(summary, "homeTeam")  # lead changes / times tied are game-level
    lc, tt = pg.get("leadChanges"), pg.get("timesTied")
    return {
        "game_id": s["gameId"],
        "attendance": s.get("attendance"),
        "lead_changes": int(lc) if lc is not None else None,
        "times_tied": int(tt) if tt is not None else None,
        "duration": s.get("duration"),
        "arena": (s.get("arena") or {}).get("arenaName"),
    }


def parse_officials(summary: dict) -> list[dict]:
    s = summary["boxScoreSummary"]
    return [
        {"game_id": s["gameId"], "official_id": o["personId"], "name": o.get("name"),
         "jersey_num": (o.get("jerseyNum") or "").strip() or None}
        for o in s.get("officials") or []
    ]


def parse_inactives(summary: dict) -> list[dict]:
    s = summary["boxScoreSummary"]
    rows = {}
    for side in ("homeTeam", "awayTeam"):
        for p in s[side].get("inactives") or []:
            rows[p["personId"]] = {
                "game_id": s["gameId"], "team_id": s[side]["teamId"], "player_id": p["personId"],
                "name": f"{p.get('firstName', '')} {p.get('familyName', '')}".strip(),
            }
    return list(rows.values())


# ---------- play-by-play (v3) ----------

def _int_or_none(v: Any) -> int | None:
    return int(v) if v not in (None, "") else None


SCORING_ACTIONS = {"Made Shot", "Free Throw"}


def parse_pbp(pbp: dict) -> list[dict]:
    """Actions with the running score forward-filled (blank on non-scoring events).

    A non-scoring event that reports a LOWER score than the running one is stale and ignored:
    e.g. 0022301202 logs a buzzer-beater three after "End of 4th Period", then an instant-replay
    event still carrying the old score. Made shots and free throws are always taken, so a
    genuinely overturned basket still corrects the score.
    """
    g = pbp["game"]
    home = away = 0
    rows = []
    for a in sorted(g["actions"], key=lambda a: a["actionId"]):
        h, w = _int_or_none(a.get("scoreHome")), _int_or_none(a.get("scoreAway"))
        scoring = a.get("actionType") in SCORING_ACTIONS
        if h is not None and w is not None and (scoring or (h >= home and w >= away)):
            home, away = h, w
        rows.append({
            "game_id": g["gameId"],
            "action_id": a["actionId"],
            "action_number": a["actionNumber"],
            "period": a["period"],
            "clock_seconds": parse_clock(a.get("clock")),
            "team_id": a.get("teamId") or None,
            "person_id": a.get("personId") or None,
            "action_type": a.get("actionType") or None,
            "sub_type": a.get("subType") or None,
            "description": a.get("description") or None,
            "score_home": home,
            "score_away": away,
        })
    return rows


def quarter_states(pbp_rows: list[dict]) -> list[dict]:
    """Per period: start/end score, whether each team led, and each team's max lead.

    AMBIGUITY: Q6 "lead at some point in the 4th quarter". We count the score at the start
    of the period (end of the previous one) as a state within the period, since a team
    ahead at the opening tip of Q4 is leading during Q4. A tie is not a lead.
    """
    if not pbp_rows:
        return []
    game_id = pbp_rows[0]["game_id"]
    out = []
    prev_end = (0, 0)
    for period in sorted({r["period"] for r in pbp_rows}):
        states = [prev_end] + [(r["score_home"], r["score_away"]) for r in pbp_rows if r["period"] == period]
        margins = [h - a for h, a in states]
        out.append({
            "game_id": game_id,
            "period": period,
            "home_start": prev_end[0], "away_start": prev_end[1],
            "home_end": states[-1][0], "away_end": states[-1][1],
            "home_led": max(margins) > 0,
            "away_led": min(margins) < 0,
            "home_max_lead": max(0, max(margins)),
            "away_max_lead": max(0, -min(margins)),
        })
        prev_end = states[-1]
    return out
