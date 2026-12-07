"""Load games from DuckDB into GameData and write the labels table."""

from __future__ import annotations

from typing import Iterator

from forecaster.labels.questions import LABELS, GameData, count_double_doubles, label_game

LABELS_DDL = """
CREATE TABLE IF NOT EXISTS labels (
    game_id VARCHAR PRIMARY KEY,
    season VARCHAR,
    game_date DATE,
    n_double_doubles INTEGER,
    {cols}
)
""".format(cols=",\n    ".join(f"{q} INTEGER" for q in LABELS))

# Only games with box score + team totals loaded can be labeled.
COMPLETE_GAMES = """
    SELECT g.* FROM games g
    WHERE g.game_id IN (SELECT game_id FROM ingest_log WHERE table_group = 'player_box')
      AND g.game_id IN (SELECT game_id FROM ingest_log WHERE table_group = 'team_box')
"""


def _records(con, sql: str, params=None) -> list[dict]:
    df = con.execute(sql, params or []).fetchdf()
    return df.astype(object).where(df.notna(), None).to_dict("records")


def _group(rows: list[dict]) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for r in rows:
        out.setdefault(r["game_id"], []).append(r)
    return out


def iter_games(con, game_ids: list[str] | None = None) -> Iterator[GameData]:
    """Yield GameData for every fully loaded game (or the given ids), loading tables in bulk."""
    games = _records(con, COMPLETE_GAMES + " ORDER BY game_date, game_id")
    if game_ids is not None:
        wanted = set(game_ids)
        games = [g for g in games if g["game_id"] in wanted]
    teams = _group(_records(con, "SELECT * FROM team_box"))
    players = _group(_records(con, "SELECT * FROM player_box"))
    q4 = {r["game_id"]: r for r in _records(con, "SELECT * FROM quarter_states WHERE period = 4")}
    for g in games:
        gid = g["game_id"]
        t = {r["is_home"]: r for r in teams.get(gid, [])}
        if True not in t or False not in t:
            continue
        yield GameData(game=g, home=t[True], away=t[False], players=players.get(gid, []), q4=q4.get(gid))


def load_game(con, game_id: str) -> GameData:
    found = list(iter_games(con, [game_id]))
    if not found:
        raise KeyError(f"{game_id} is not fully loaded")
    return found[0]


def build_labels(con) -> int:
    """(Re)build the labels table for every fully loaded game. Returns rows written."""
    rows = []
    for g in iter_games(con):
        rows.append({"game_id": g.game["game_id"], "season": g.game["season"],
                     "game_date": g.game["game_date"], "n_double_doubles": count_double_doubles(g),
                     **label_game(g)})
    con.execute("DROP TABLE IF EXISTS labels")
    con.execute(LABELS_DDL)
    if rows:
        cols = list(rows[0].keys())
        con.executemany(f"INSERT INTO labels ({', '.join(cols)}) VALUES ({', '.join('?' for _ in cols)})",
                        [[r[c] for c in cols] for r in rows])
    return len(rows)
