"""Market lines in DuckDB.

closing_lines  historical CLOSING no-vig home win probability from the free Mendeley CSV
               (data/external/, ends 2026-03-13; moneyline only: no spread, no total).
market_lines   our own live pulls (free NBA feed: moneyline + spread; Odds API: total), one row
               per game per pull, so later runs can train on the last pre-tip line.

market_p(con) returns one row per game: closing line if we have it, else the last pre-tip live pull.
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import pandas as pd

SCHEMA = """
CREATE TABLE IF NOT EXISTS closing_lines (
    game_id VARCHAR PRIMARY KEY,
    p_home_close DOUBLE,      -- no-vig closing home win probability
    n_books INTEGER,
    source VARCHAR
);
CREATE TABLE IF NOT EXISTS market_lines (
    game_id VARCHAR NOT NULL,
    pulled_at TIMESTAMP NOT NULL,
    p_home DOUBLE,            -- no-vig home win probability (median over books)
    home_spread DOUBLE,       -- negative = home favored
    total DOUBLE,             -- full-game total points (incl. OT, as books settle it)
    pre_tip BOOLEAN,          -- pulled before the scheduled tip
    source VARCHAR,           -- where p_home came from: moneyline / spread / cache; 'live' = not recorded
    PRIMARY KEY (game_id, pulled_at)
);
"""


def ensure(con) -> None:
    con.execute(SCHEMA)


def load_closing(con, path=None) -> dict:
    """Join the Mendeley CSV to our games (teams + date within 1 day) -> closing_lines. Idempotent."""
    from forecaster.evaluate.market_q1 import join_market, load_market

    ensure(con)
    mkt = load_market(path)
    games = con.execute("SELECT game_id, game_date, season, home_team_id, away_team_id FROM games").fetchdf()
    j = join_market(games, mkt)
    con.execute("DELETE FROM closing_lines WHERE source = 'mendeley'")
    con.executemany("INSERT INTO closing_lines VALUES (?, ?, ?, 'mendeley')",
                    [[r.game_id, float(r.p_mkt), None if pd.isna(r.n_books) else int(r.n_books)]
                     for r in j.itertuples(index=False)])
    # match rate over the CSV rows that fall inside the seasons we have loaded
    lo, hi = pd.Timestamp(games["game_date"].min()), pd.Timestamp(games["game_date"].max())
    in_range = mkt[(mkt["date"] >= lo - pd.Timedelta(days=1)) & (mkt["date"] <= hi + pd.Timedelta(days=1))]
    covered = games[pd.to_datetime(games["game_date"]) <= mkt["date"].max()]
    per_season = (covered.assign(has=covered["game_id"].isin(j["game_id"]))
                  .groupby("season")["has"].agg(["size", "sum"]).rename(columns={"size": "games", "sum": "with_line"}))
    return {"csv_rows_in_range": len(in_range), "matched": len(j), "per_season": per_season,
            "csv_end": str(mkt["date"].max().date())}


def log_pull(con, rows: list[dict]) -> int:
    """rows: game_id, p_home, home_spread, total, pre_tip, source. pulled_at = now (UTC)."""
    ensure(con)
    if not rows:                # nothing posted yet (e.g. a slate priced a day early): nothing to log
        return 0
    now = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None, microsecond=0)
    con.executemany("INSERT OR REPLACE INTO market_lines VALUES (?, ?, ?, ?, ?, ?, ?)",
                    [[r["game_id"], now, r.get("p_home"), r.get("home_spread"), r.get("total"),
                      bool(r.get("pre_tip", True)), r.get("source", "live")] for r in rows])
    return len(rows)


CLOSING_COLS = ["date", "game", "p_open", "p_close", "pulled_at", "p_open_source"]
OPEN_SOURCES = ("moneyline", "spread", "cache")


def save_closing_csv(con, game_date: str, upcoming: pd.DataFrame, snap: dict[str, dict], path: Path) -> int:
    """predict --late: upsert one row per game (CLOSING_COLS) into `path`.

    p_close = no-vig home moneyline of this pull, pulled_at = its UTC time; each later late run replaces
    them, so the last pre-tip run wins. A game without a fresh moneyline, or pulled after tip, keeps its
    stored row. AMBIGUITY: p_open = the first pre-tip p_home WE logged in market_lines, not the books'
    own opener. p_open and p_open_source (blank when the pull did not record it) are set when the row is
    first written and never change."""
    old = pd.read_csv(path) if path.exists() else pd.DataFrame(columns=CLOSING_COLS)
    old = old.reindex(columns=CLOSING_COLS)         # files from before p_open_source: blank
    opened = {(r.date, r.game): (r.p_open, r.p_open_source) for r in old.itertuples()}
    rows = []
    for g in upcoming.to_dict("records"):
        r = snap.get(g["game_id"], {})
        p, at = r.get("p_home_ml"), r.get("ml_pulled_at")
        if p is None or (g.get("tip_utc") and at >= pd.to_datetime(g["tip_utc"], utc=True)):
            continue
        first = con.execute("SELECT p_home, source FROM market_lines WHERE game_id = ? AND pre_tip AND p_home IS NOT NULL "
                            "ORDER BY pulled_at LIMIT 1", [g["game_id"]]).fetchone()
        p_first, src = first or (p, "moneyline")
        key = (str(game_date), f"{g['away_tricode']} @ {g['home_tricode']}")
        p_open, src = opened.get(key, (round(p_first, 4), src if src in OPEN_SOURCES else None))
        rows.append([*key, p_open, round(p, 4), at.strftime("%Y-%m-%dT%H:%M:%SZ"), src])
    if not rows:
        return 0
    out = pd.DataFrame(rows, columns=CLOSING_COLS)
    if len(old):
        out = pd.concat([old, out], ignore_index=True)
    out = out.drop_duplicates(["date", "game"], keep="last").sort_values(["date", "game"])
    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(path, index=False)
    return len(rows)


def market_p(con, include_live: bool = True) -> pd.DataFrame:
    """game_id, p_mkt, mkt_total, mkt_spread, mkt_source. Closing line preferred over our live pulls."""
    ensure(con)
    close = con.execute("SELECT game_id, p_home_close AS p_mkt, 'closing' AS mkt_source FROM closing_lines").fetchdf()
    if not include_live:
        return close.assign(mkt_total=float("nan"), mkt_spread=float("nan"))
    live = con.execute("""
        SELECT game_id, p_home AS p_mkt, total AS mkt_total, home_spread AS mkt_spread, 'live' AS mkt_source
        FROM market_lines WHERE pre_tip
        QUALIFY row_number() OVER (PARTITION BY game_id ORDER BY pulled_at DESC) = 1""").fetchdf()
    live = live[~live["game_id"].isin(close["game_id"])]
    out = pd.concat([close.assign(mkt_total=float("nan"), mkt_spread=float("nan")), live], ignore_index=True)
    return out[["game_id", "p_mkt", "mkt_total", "mkt_spread", "mkt_source"]]
