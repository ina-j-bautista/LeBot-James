"""DuckDB connection and schema."""

from __future__ import annotations

import duckdb

from forecaster.config import db_path

SCHEMA = """
CREATE TABLE IF NOT EXISTS games (
    game_id VARCHAR PRIMARY KEY,
    game_date DATE NOT NULL,
    season VARCHAR NOT NULL,
    home_team_id BIGINT NOT NULL,
    away_team_id BIGINT NOT NULL,
    home_tricode VARCHAR,
    away_tricode VARCHAR,
    home_pts INTEGER,
    away_pts INTEGER,
    n_ot INTEGER,
    home_rest_days INTEGER,   -- days off before this game (0 = back-to-back); NULL = first game
    away_rest_days INTEGER,
    home_b2b BOOLEAN,
    away_b2b BOOLEAN,
    home_tov INTEGER,         -- LeagueGameLog TOV (incl. team turnovers); cross-check/fallback
    away_tov INTEGER
);
ALTER TABLE games ADD COLUMN IF NOT EXISTS home_tov INTEGER;
ALTER TABLE games ADD COLUMN IF NOT EXISTS away_tov INTEGER;

CREATE TABLE IF NOT EXISTS player_box (
    game_id VARCHAR NOT NULL,
    team_id BIGINT NOT NULL,
    player_id BIGINT NOT NULL,
    player_name VARCHAR,
    starter BOOLEAN NOT NULL,
    position VARCHAR,
    dnp BOOLEAN NOT NULL,     -- did not play (0 minutes)
    comment VARCHAR,
    minutes DOUBLE,
    pts INTEGER, reb INTEGER, oreb INTEGER, dreb INTEGER, ast INTEGER,
    stl INTEGER, blk INTEGER, tov INTEGER, pf INTEGER,
    fgm INTEGER, fga INTEGER, fg3m INTEGER, fg3a INTEGER, ftm INTEGER, fta INTEGER,
    plus_minus DOUBLE,
    PRIMARY KEY (game_id, player_id)
);

CREATE TABLE IF NOT EXISTS team_box (
    game_id VARCHAR NOT NULL,
    team_id BIGINT NOT NULL,
    is_home BOOLEAN NOT NULL,
    pts INTEGER,
    tov INTEGER,              -- total turnovers incl. team turnovers
    tov_team INTEGER,         -- team (non-player) turnovers
    pf INTEGER,
    fga INTEGER, fta INTEGER, oreb INTEGER,
    q1_pts INTEGER, q2_pts INTEGER, q3_pts INTEGER, q4_pts INTEGER,
    ot_pts INTEGER,           -- all OT periods combined (per-period in period_scores)
    starter_pts INTEGER,
    bench_pts INTEGER,
    PRIMARY KEY (game_id, team_id)
);

CREATE TABLE IF NOT EXISTS period_scores (
    game_id VARCHAR NOT NULL,
    team_id BIGINT NOT NULL,
    period INTEGER NOT NULL,  -- 1-4 regulation, 5+ overtime
    pts INTEGER NOT NULL,
    PRIMARY KEY (game_id, team_id, period)
);

CREATE TABLE IF NOT EXISTS game_meta (
    game_id VARCHAR PRIMARY KEY,
    attendance INTEGER,
    lead_changes INTEGER,
    times_tied INTEGER,
    duration VARCHAR,
    arena VARCHAR
);

CREATE TABLE IF NOT EXISTS game_officials (
    game_id VARCHAR NOT NULL,
    official_id BIGINT NOT NULL,
    name VARCHAR,
    jersey_num VARCHAR,
    PRIMARY KEY (game_id, official_id)
);

CREATE TABLE IF NOT EXISTS game_inactives (
    game_id VARCHAR NOT NULL,
    team_id BIGINT NOT NULL,
    player_id BIGINT NOT NULL,
    name VARCHAR,
    PRIMARY KEY (game_id, player_id)
);

CREATE TABLE IF NOT EXISTS pbp (
    game_id VARCHAR NOT NULL,
    action_id INTEGER NOT NULL,     -- sequential, unique within game (action_number is not)
    action_number INTEGER,
    period INTEGER NOT NULL,
    clock_seconds DOUBLE,     -- seconds remaining in the period
    team_id BIGINT,
    person_id BIGINT,
    action_type VARCHAR,
    sub_type VARCHAR,
    description VARCHAR,
    score_home INTEGER,       -- running score, forward-filled
    score_away INTEGER,
    PRIMARY KEY (game_id, action_id)
);

CREATE TABLE IF NOT EXISTS quarter_states (
    game_id VARCHAR NOT NULL,
    period INTEGER NOT NULL,
    home_start INTEGER, away_start INTEGER,
    home_end INTEGER, away_end INTEGER,
    home_led BOOLEAN,         -- home strictly ahead at any point in the period (incl. its start)
    away_led BOOLEAN,
    home_max_lead INTEGER,    -- 0 if never led
    away_max_lead INTEGER,
    PRIMARY KEY (game_id, period)
);

CREATE TABLE IF NOT EXISTS ingest_log (
    game_id VARCHAR NOT NULL,
    table_group VARCHAR NOT NULL,  -- 'player_box' | 'team_box' | 'game_meta' | 'pbp'
    loaded_at TIMESTAMP DEFAULT current_timestamp,
    PRIMARY KEY (game_id, table_group)
);
"""


def connect(path=None) -> duckdb.DuckDBPyConnection:
    p = path or db_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(p))
    con.execute(SCHEMA)
    return con


def replace_rows(con, table: str, game_id: str, rows: list[dict]) -> None:
    """Delete this game's rows from `table` and insert `rows` (idempotent)."""
    con.execute(f"DELETE FROM {table} WHERE game_id = ?", [game_id])
    if not rows:
        return
    cols = list(rows[0].keys())
    placeholders = ", ".join("?" for _ in cols)
    con.executemany(
        f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({placeholders})",
        [[r[c] for c in cols] for r in rows],
    )
