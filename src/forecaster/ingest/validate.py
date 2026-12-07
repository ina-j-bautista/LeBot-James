"""Consistency checks across the ingested tables. Each check returns failing game_ids."""

from __future__ import annotations

CHECKS: dict[str, str] = {
    # team PTS = sum of player PTS
    "team_pts_eq_player_sum": """
        SELECT t.game_id, t.team_id, t.pts AS team_pts, sum(p.pts) AS player_pts
        FROM team_box t JOIN player_box p USING (game_id, team_id)
        GROUP BY ALL HAVING t.pts <> sum(p.pts)
    """,
    # quarter (+OT) points sum to the final score in games
    "periods_sum_to_final": """
        SELECT g.game_id, ps.team_id, sum(ps.pts) AS period_sum,
               CASE WHEN ps.team_id = g.home_team_id THEN g.home_pts ELSE g.away_pts END AS final
        FROM games g JOIN period_scores ps USING (game_id)
        GROUP BY ALL HAVING sum(ps.pts) <> final
    """,
    # team_box points match games final
    "team_box_eq_final": """
        SELECT g.game_id, t.team_id, t.pts,
               CASE WHEN t.is_home THEN g.home_pts ELSE g.away_pts END AS final
        FROM games g JOIN team_box t USING (game_id)
        WHERE t.pts <> final
    """,
    # last play-by-play score matches the final
    "pbp_last_eq_final": """
        SELECT g.game_id, l.score_home, l.score_away, g.home_pts, g.away_pts
        FROM games g
        JOIN (SELECT game_id, arg_max(score_home, action_id) AS score_home,
                     arg_max(score_away, action_id) AS score_away
              FROM pbp GROUP BY game_id) l USING (game_id)
        WHERE l.score_home <> g.home_pts OR l.score_away <> g.away_pts
    """,
    # OT count from the schedule matches the number of periods in the box score
    "n_ot_matches_periods": """
        SELECT g.game_id, g.n_ot, max(ps.period) AS last_period
        FROM games g JOIN period_scores ps USING (game_id)
        GROUP BY ALL HAVING max(ps.period) <> 4 + g.n_ot
    """,
    # team TOV = player turnovers + team turnovers
    "team_tov_eq_players_plus_team": """
        SELECT t.game_id, t.team_id, t.tov, t.tov_team, sum(p.tov) AS player_tov
        FROM team_box t JOIN player_box p USING (game_id, team_id)
        GROUP BY ALL HAVING t.tov <> t.tov_team + sum(p.tov)
    """,
    # team TOV agrees with the LeagueGameLog TOV (independent source, incl. team turnovers)
    "team_tov_eq_gamelog": """
        SELECT t.game_id, t.team_id, t.tov,
               CASE WHEN t.is_home THEN g.home_tov ELSE g.away_tov END AS gamelog_tov
        FROM team_box t JOIN games g USING (game_id)
        WHERE gamelog_tov IS NOT NULL AND t.tov <> gamelog_tov
    """,
    # exactly 5 starters per team
    "five_starters": """
        SELECT game_id, team_id, count(*) FILTER (WHERE starter) AS starters
        FROM player_box GROUP BY ALL HAVING starters <> 5
    """,
    # quarter_states Q4 end matches regulation score from period_scores
    "q4_state_eq_regulation": """
        SELECT q.game_id, q.home_end, q.away_end, r.home_reg, r.away_reg
        FROM quarter_states q
        JOIN (SELECT ps.game_id,
                     sum(ps.pts) FILTER (WHERE ps.team_id = g.home_team_id AND ps.period <= 4) AS home_reg,
                     sum(ps.pts) FILTER (WHERE ps.team_id = g.away_team_id AND ps.period <= 4) AS away_reg
              FROM period_scores ps JOIN games g USING (game_id) GROUP BY ps.game_id) r USING (game_id)
        WHERE q.period = 4 AND (q.home_end <> r.home_reg OR q.away_end <> r.away_reg)
    """,
}

COMPLETENESS = """
    SELECT g.season, count(*) AS games,
           count(*) FILTER (WHERE g.game_id IN (SELECT game_id FROM ingest_log WHERE table_group = 'player_box')) AS player_box,
           count(*) FILTER (WHERE g.game_id IN (SELECT game_id FROM ingest_log WHERE table_group = 'team_box')) AS team_box,
           count(*) FILTER (WHERE g.game_id IN (SELECT game_id FROM ingest_log WHERE table_group = 'game_meta')) AS game_meta,
           count(*) FILTER (WHERE g.game_id IN (SELECT game_id FROM ingest_log WHERE table_group = 'pbp')) AS pbp
    FROM games g GROUP BY g.season ORDER BY g.season DESC
"""


# Errors in the NBA's own data, confirmed by re-fetching. Excluded from check failures and
# handled downstream (reported separately by `forecaster validate`).
KNOWN_ISSUES = {
    "0022500232": "NBA pbp has no running score after halftime (re-fetched 2026-12-07); "
                  "quarter_states Q3/Q4 wrong, Q6 label is NULL",
}


def run_checks(con, season: str | None = None) -> dict[str, list[tuple]]:
    """Run every check; returns {check_name: failing rows} (empty list = pass)."""
    out = {}
    for name, sql in CHECKS.items():
        rows = [r for r in con.execute(sql).fetchall() if r[0] not in KNOWN_ISSUES]
        if season:
            season_ids = {r[0] for r in con.execute("SELECT game_id FROM games WHERE season = ?", [season]).fetchall()}
            rows = [r for r in rows if r[0] in season_ids]
        out[name] = rows
    return out


def completeness(con):
    return con.execute(COMPLETENESS).fetchdf()


def row_counts(con):
    tables = ["games", "player_box", "team_box", "period_scores", "game_meta", "game_officials",
              "game_inactives", "pbp", "quarter_states"]
    return {t: con.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in tables}
