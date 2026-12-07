"""Shared fixtures: the real game BOS @ DET, 2026-10-20 (0022600001), DET won 121-113."""

import gzip
import json
from pathlib import Path

import pytest

from forecaster.ingest import parse
from forecaster.ingest.db import connect
from forecaster.ingest.games import write_game

FIX = Path(__file__).parent / "fixtures"
GID = "0022600001"


def load_fixture(name):
    with gzip.open(FIX / name, "rt", encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture(scope="session")
def raw_game():
    return {"box": load_fixture(f"{GID}_box.json.gz"), "summary": load_fixture(f"{GID}_sum.json.gz"),
            "pbp": load_fixture(f"{GID}_pbp.json.gz")}


@pytest.fixture
def game_db(tmp_path, raw_game):
    """Temp DuckDB with game 0022600001 fully loaded."""
    con = connect(tmp_path / "game.duckdb")
    games = parse.parse_gamelog(load_fixture("gamelog_2026-27_head.json.gz"), "2026-27")
    g = next(g for g in games if g["game_id"] == GID)
    cols = list(g.keys())
    con.execute(f"INSERT INTO games ({', '.join(cols)}) VALUES ({', '.join('?' for _ in cols)})",
                [g[c] for c in cols])
    write_game(con, GID, ["player_box", "team_box", "game_meta", "pbp"], raw_game)
    yield con
    con.close()
