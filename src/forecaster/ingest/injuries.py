"""Official NBA injury report (via nbainjuries) and flags for absences the team stats don't reflect yet.

The team-level model only knows each team's recent results, so an injury matters to it in two cases:
  - NEW ABSENCE: a regular (played most of the team's last 10 games) is Out/Doubtful/Questionable.
    The team's stats include him; if he sits, they overstate the team.
  - POSSIBLE RETURN: a significant player who has missed the team's recent games is listed as
    Questionable/Probable/Doubtful. The recent stats exclude him; if he plays, they understate the team.
Long-term absences (missed most of the season or the last 10 games and still Out) are already priced in.
"""

from __future__ import annotations

import datetime as dt
import json
import logging
import re
import unicodedata

import pandas as pd

from forecaster.ingest.http import cache_path

log = logging.getLogger(__name__)

US_EASTERN = dt.timezone(dt.timedelta(hours=-5))
STEP = dt.timedelta(minutes=15)       # reports are published every 15 minutes
LOOKBACK_STEPS = 48                   # search up to 12 hours back

# A player is "significant" if he averages this much (current season).
KEY_MPG, KEY_PPG = 20.0, 12.0
REGULAR_SHARE = 0.5                   # played >= half of the team's last 10 games
SITTING_STATUSES = {"Out", "Doubtful", "Questionable"}
RETURN_STATUSES = {"Questionable", "Probable", "Doubtful"}


# ---------- fetch ----------

FETCH_TIMEOUT = 60.0   # seconds; nbainjuries sets no timeout and can hang forever on a stalled download


def _with_timeout(fn, timeout: float | None = None):
    """Run fn() in a daemon thread; raise TimeoutError if it doesn't finish in time.

    The hung thread is abandoned (daemon, so it can't block interpreter exit)."""
    import threading

    box: dict = {}

    def target():
        try:
            box["value"] = fn()
        except BaseException as err:  # re-raised in the caller
            box["error"] = err

    t = threading.Thread(target=target, daemon=True)
    t.start()
    t.join(FETCH_TIMEOUT if timeout is None else timeout)
    if t.is_alive():
        raise TimeoutError(f"injury report fetch took longer than {timeout or FETCH_TIMEOUT:.0f} s")
    if "error" in box:
        raise box["error"]
    return box["value"]

def _report_rows(ts: dt.datetime) -> list[dict] | None:
    """Rows of the report published at `ts` (naive ET), cached on disk; None if no such report."""
    from nbainjuries import injury

    path = cache_path("injury_report", ts.strftime("%Y-%m-%d_%H%M"))
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    if not _with_timeout(lambda: injury.check_reportvalid(ts)):
        return None
    df = _with_timeout(lambda: injury.get_reportdata(ts, return_df=True))
    rows = df.astype(object).where(df.notna(), None).to_dict("records")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rows, default=str), encoding="utf-8")
    return rows


def latest_report(now: dt.datetime | None = None) -> tuple[dt.datetime, pd.DataFrame]:
    """Most recent published report at or before `now` (default: current US Eastern time)."""
    now = (now or dt.datetime.now(US_EASTERN)).replace(tzinfo=None)
    ts = now.replace(minute=now.minute - now.minute % 15, second=0, microsecond=0)
    for _ in range(LOOKBACK_STEPS):
        try:
            rows = _report_rows(ts)
        except Exception as err:  # malformed PDF, network: try the previous report
            log.warning("injury report %s unreadable (%s)", ts, err)
            rows = None
        if rows is not None:
            return ts, pd.DataFrame(rows)
        ts -= STEP
    raise RuntimeError(f"no injury report found in the {LOOKBACK_STEPS * 15 // 60} h before {now}")


# ---------- matching ----------

def norm_name(name: str) -> str:
    """'Porziņģis, Kristaps' / 'Kristaps Porzingis' -> 'kristaps porzingis'. Drops Jr/Sr/II/III/IV."""
    if not isinstance(name, str):
        return ""
    if "," in name:
        last, first = name.split(",", 1)
        name = f"{first} {last}"
    name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    name = re.sub(r"[^a-z ]", "", name.lower().replace("-", " "))
    return " ".join(t for t in name.split() if t not in {"jr", "sr", "ii", "iii", "iv"})


def team_ids_by_name() -> dict[str, int]:
    from nba_api.stats.static import teams

    return {t["full_name"]: t["id"] for t in teams.get_teams()}


PLAYER_SEASON_SQL = """
WITH tg AS (
    SELECT t.team_id, g.game_id, g.game_date,
           row_number() OVER (PARTITION BY t.team_id ORDER BY g.game_date DESC) AS recency
    FROM team_box t JOIN games g USING (game_id) WHERE g.season = ?
)
SELECT p.team_id, p.player_id, p.player_name,
       COUNT(*) FILTER (WHERE NOT p.dnp) AS gp,
       AVG(p.minutes) FILTER (WHERE NOT p.dnp) AS mpg,
       AVG(p.pts) FILTER (WHERE NOT p.dnp) AS ppg,
       AVG(p.fg3m) FILTER (WHERE NOT p.dnp) AS fg3m_pg,
       AVG(((p.pts >= 10)::INT + (p.reb >= 10)::INT + (p.ast >= 10)::INT + (p.stl >= 10)::INT
            + (p.blk >= 10)::INT >= 2)::INT) FILTER (WHERE NOT p.dnp) AS dd_rate,
       AVG(p.starter::INT) FILTER (WHERE NOT p.dnp) AS start_rate,
       COUNT(*) FILTER (WHERE NOT p.dnp AND tg.recency <= 10) AS gp_last10,
       MAX(tg.game_date) FILTER (WHERE NOT p.dnp) AS last_played
FROM player_box p JOIN tg ON tg.game_id = p.game_id AND tg.team_id = p.team_id
GROUP BY p.team_id, p.player_id, p.player_name
"""


OPEN_STATUSES = {"Questionable", "Doubtful"}


def classify(status: str, gp: int, gp_last10: int, team_last10: int, mpg: float, ppg: float) -> str | None:
    """'new absence' | 'possible return' | None (minor or already reflected in team stats)."""
    significant = (mpg or 0) >= KEY_MPG or (ppg or 0) >= KEY_PPG
    if not significant:
        return None
    regular = team_last10 > 0 and gp_last10 >= REGULAR_SHARE * team_last10
    if regular and status in SITTING_STATUSES:
        return "new absence"
    if not regular and gp >= 5 and status in RETURN_STATUSES:
        return "possible return"
    return None


def affected_questions(r) -> str:
    """Questions whose forecast leans on this player's presence."""
    qs = ["Q1"]
    if (r["dd_rate"] or 0) >= 0.25:
        qs.append("Q2")
    if (r["start_rate"] or 0) < 0.5:
        qs.append("Q3")
    if (r["ppg"] or 0) >= 18:
        qs += ["Q8", "Q10"]
    if (r["fg3m_pg"] or 0) >= 2.5:
        qs.append("Q9")
    return " ".join(qs)


def is_key(mpg, ppg) -> bool:
    """Key player: KEY_MPG+ minutes or KEY_PPG+ points per game this season."""
    return any(pd.notna(v) and v >= lim for v, lim in ((mpg, KEY_MPG), (ppg, KEY_PPG)))


def open_key_players(con, report: pd.DataFrame, upcoming: pd.DataFrame, season: str) -> pd.DataFrame:
    """game_id, player, status for EVERY key player listed Questionable or Doubtful. Wider than injury_flags,
    which skips statuses the team's recent games already reflect (e.g. a long-absent star listed Doubtful)."""
    cols = ["game_id", "player", "status"]
    rep = report[report["Current Status"].isin(OPEN_STATUSES)] if len(report) else report
    if rep.empty:
        return pd.DataFrame(columns=cols)
    game_of = {**dict(zip(upcoming["home_team_id"], upcoming["game_id"])),
               **dict(zip(upcoming["away_team_id"], upcoming["game_id"]))}
    rep = rep.assign(team_id=rep["Team"].map(team_ids_by_name()), key=rep["Player Name"].map(norm_name))
    stats = con.execute(PLAYER_SEASON_SQL, [season]).fetchdf()
    stats["key"] = stats["player_name"].map(norm_name)
    # AMBIGUITY: averages come from the player's season over all teams, so a just-traded player still counts
    by_key = stats.groupby("key")[["mpg", "ppg"]].max()
    rows = [{"game_id": game_of[r.team_id], "player": r.player, "status": r.status}
            for r in rep.rename(columns={"Player Name": "player", "Current Status": "status"}).itertuples()
            if r.team_id in game_of and r.key in by_key.index and is_key(*by_key.loc[r.key, ["mpg", "ppg"]])]
    return pd.DataFrame(rows, columns=cols)


def injury_flags(con, report: pd.DataFrame, upcoming: pd.DataFrame, season: str) -> pd.DataFrame:
    """Flagged players for the upcoming games' teams, one row per player."""
    cols = ["game", "team", "player", "status", "flag", "ppg", "mpg", "gp", "gp_last10", "last_played",
            "questions", "reason"]
    if report.empty:
        return pd.DataFrame(columns=cols)
    name_to_id = team_ids_by_name()
    tri = {**dict(zip(upcoming["home_team_id"], upcoming["home_tricode"])),
           **dict(zip(upcoming["away_team_id"], upcoming["away_tricode"]))}
    game_of = {**{h: f"{a} @ {h}" for h, a in zip(upcoming["home_tricode"], upcoming["away_tricode"])},
               **{a: f"{a} @ {h}" for h, a in zip(upcoming["home_tricode"], upcoming["away_tricode"])}}
    rep = report.assign(team_id=report["Team"].map(name_to_id))
    rep = rep[rep["team_id"].isin(tri)].assign(key=lambda d: d["Player Name"].map(norm_name))

    stats = con.execute(PLAYER_SEASON_SQL, [season]).fetchdf()
    stats["key"] = stats["player_name"].map(norm_name)
    team_last10 = stats.groupby("team_id")["gp_last10"].max().to_dict()  # games in the window (<=10)
    m = rep.merge(stats, on=["team_id", "key"], how="left")

    out = []
    for _, r in m.iterrows():
        if pd.isna(r["gp"]):
            continue  # no games for this team this season (two-way / G League / new signing)
        flag = classify(r["Current Status"], int(r["gp"]), int(r["gp_last10"]),
                        int(team_last10.get(r["team_id"], 0)), r["mpg"], r["ppg"])
        if flag is None:
            continue
        t = tri[r["team_id"]]
        out.append({"game": game_of[t], "team": t, "player": r["player_name"], "status": r["Current Status"],
                    "flag": flag, "ppg": round(r["ppg"], 1), "mpg": round(r["mpg"], 1), "gp": int(r["gp"]),
                    "gp_last10": int(r["gp_last10"]), "last_played": str(pd.Timestamp(r["last_played"]).date()),
                    "questions": affected_questions(r), "reason": r.get("Reason")})
    return pd.DataFrame(out, columns=cols).sort_values(["game", "ppg"], ascending=[True, False])
