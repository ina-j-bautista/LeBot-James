"""Q1-Q10 outcomes for one game, following the settlement rules in CLAUDE.md exactly.

Each label function takes a GameData and returns 1 (Yes), 0 (No) or None (data missing).
"""

from __future__ import annotations

from dataclasses import dataclass

DD_CATEGORIES = ("pts", "reb", "ast", "stl", "blk")


@dataclass
class GameData:
    game: dict            # row from games
    home: dict            # team_box row for the home team
    away: dict            # team_box row for the away team
    players: list[dict]   # player_box rows, both teams
    q4: dict | None       # quarter_states row for period 4 (None if no pbp)

    @property
    def home_won(self) -> bool:
        return self.game["home_pts"] > self.game["away_pts"]


def _yes(cond: bool) -> int:
    return int(bool(cond))


def is_double_double(p: dict) -> bool:
    return sum((p[c] or 0) >= 10 for c in DD_CATEGORIES) >= 2


def count_double_doubles(g: GameData) -> int:
    return sum(is_double_double(p) for p in g.players)


def regulation_score(team: dict) -> int:
    return sum(team[f"q{i}_pts"] for i in range(1, 5))


def pbp_reaches_regulation_score(g: GameData) -> bool:
    """Data-quality guard: the pbp score at the end of Q4 equals the box-score regulation score."""
    return (g.q4 is not None
            and g.q4.get("home_end") == regulation_score(g.home)
            and g.q4.get("away_end") == regulation_score(g.away))


def q1_home_win(g: GameData) -> int:
    """Home team wins (final score incl. OT)."""
    return _yes(g.home_won)


def q2_two_double_doubles(g: GameData) -> int:
    """2+ players with 10+ in two of PTS/REB/AST/STL/BLK, both teams counted."""
    return _yes(count_double_doubles(g) >= 2)


def q3_home_bench_more(g: GameData) -> int:
    """Home bench outscores away bench. Tie = No."""
    return _yes(g.home["bench_pts"] > g.away["bench_pts"])


def q4_home_more_tov(g: GameData) -> int:
    """Home commits more team turnovers. Tie = No.

    AMBIGUITY: team TOV includes team turnovers (see ingest/parse.py)."""
    return _yes(g.home["tov"] > g.away["tov"])


def q5_home_more_fouls(g: GameData) -> int:
    """Home commits more personal fouls (box-score PF, technicals excluded). Tie = No."""
    return _yes(g.home["pf"] > g.away["pf"])


def q6_both_lead_q4(g: GameData) -> int | None:
    """Both teams strictly lead at some point in Q4 (OT excluded).

    AMBIGUITY: the score at the start of Q4 counts as a Q4 state (see quarter_states).
    Returns None when the pbp is missing or doesn't reach the regulation score (the NBA's
    pbp for 0022500232 has no running score after halftime)."""
    if g.q4 is None or not pbp_reaches_regulation_score(g):
        return None
    return _yes(g.q4["home_led"] and g.q4["away_led"])


def q7_both_25_q1(g: GameData) -> int:
    """Both teams score 25+ in the 1st quarter."""
    return _yes(g.home["q1_pts"] >= 25 and g.away["q1_pts"] >= 25)


def q8_any_30(g: GameData) -> int:
    """Any player scores 30+ (both teams, incl. OT)."""
    return _yes(any(p["pts"] >= 30 for p in g.players))


def q9_any_5_threes(g: GameData) -> int:
    """Any player makes 5+ threes (both teams, incl. OT)."""
    return _yes(any(p["fg3m"] >= 5 for p in g.players))


def q10_loser_25(g: GameData) -> int:
    """Any player on the losing team (incl. OT result) scores 25+."""
    loser_id = g.game["away_team_id"] if g.home_won else g.game["home_team_id"]
    return _yes(any(p["pts"] >= 25 for p in g.players if p["team_id"] == loser_id))


LABELS = {
    "q1": q1_home_win,
    "q2": q2_two_double_doubles,
    "q3": q3_home_bench_more,
    "q4": q4_home_more_tov,
    "q5": q5_home_more_fouls,
    "q6": q6_both_lead_q4,
    "q7": q7_both_25_q1,
    "q8": q8_any_30,
    "q9": q9_any_5_threes,
    "q10": q10_loser_25,
}

QUESTION_TEXT = {
    "q1": "Will the home team win?",
    "q2": "Will 2+ players record a double-double?",
    "q3": "Will the home bench outscore the away bench?",
    "q4": "Will the home team commit more turnovers?",
    "q5": "Will the home team commit more team fouls?",
    "q6": "Will both teams lead at some point in the 4th quarter?",
    "q7": "Will both teams score 25+ in the 1st quarter?",
    "q8": "Will any player score 30+?",
    "q9": "Will any player make 5+ threes?",
    "q10": "Will any player on the losing team score 25+?",
}


def label_game(g: GameData) -> dict:
    return {q: fn(g) for q, fn in LABELS.items()}
