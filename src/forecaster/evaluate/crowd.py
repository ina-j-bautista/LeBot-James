"""Phase 8: settled contest results -> results table -> reports/crowd_analysis.md.

Expected CSV columns (case-insensitive; spaces/underscores ignored), one row per settled market:
  date, game, question (Q1..Q10 or the question text), my_probability (1-99 or 0-1),
  crowd_value (1-99 or 0-1), result (Yes/No or 1/0), rbp, multiplier
Optional: entry (e.g. bot / hand), match_id, question_number (1-10; preferred over the question text,
which names the teams), brier_score (my Brier, 0-1).

Crowd Brier: the contest's RBP = (crowd mean Brier - my Brier) x 100 x multiplier, so the crowd's average
Brier is recovered exactly as crowd_brier = my_brier + rbp / (100 x multiplier). That is the right
benchmark: the Brier of the crowd's MEAN probability (crowd_value) is lower than the crowd's mean Brier
(Jensen), so it overstates the crowd. It is kept only as a fallback when rbp is missing.
"""

from __future__ import annotations

import datetime as dt
import re
from pathlib import Path

import numpy as np
import pandas as pd

from forecaster.config import ROOT
from forecaster.evaluate.base_rates import md_table
from forecaster.labels.questions import QUESTION_TEXT

ALIASES = {
    "date": ["date", "usdate", "gamedate", "matchdate"],
    "game": ["game", "match", "matchname"],
    "question": ["question", "market", "marketquestion"],
    "my_prob": ["myprobability", "myprob", "probability", "myprediction", "prediction"],
    "crowd": ["crowdvalue", "crowd", "crowdmean", "crowdprobability"],
    "result": ["result", "outcome", "resolved"],
    "rbp": ["rbp", "points"],
    "multiplier": ["multiplier", "matchmultiplier"],
    "entry": ["entry", "account"],
    "qnum": ["questionnumber", "qnumber", "qnum"],
    "brier": ["brierscore", "brier", "mybrier"],
}
OPTIONAL = ("entry", "multiplier", "rbp", "qnum", "brier")
TEXT_TO_Q = {v.lower().rstrip("?"): k.upper() for k, v in QUESTION_TEXT.items()}

TABLE_SQL = """
CREATE TABLE IF NOT EXISTS results (
    date DATE, game VARCHAR, question VARCHAR, entry VARCHAR, my_prob DOUBLE, crowd DOUBLE,
    result INTEGER, rbp DOUBLE, multiplier DOUBLE, source VARCHAR,
    PRIMARY KEY (date, game, question, entry)
);
ALTER TABLE results ADD COLUMN IF NOT EXISTS brier DOUBLE;
ALTER TABLE results ADD COLUMN IF NOT EXISTS crowd_brier DOUBLE;  -- crowd's average Brier, from RBP
"""


def _key(c: str) -> str:
    return re.sub(r"[^a-z]", "", c.lower())


def team_abbr() -> dict[str, str]:
    from nba_api.stats.static import teams

    out = {t["full_name"]: t["abbreviation"] for t in teams.get_teams()}
    out["LA Clippers"] = "LAC"
    return out


def derive_game_keys(raw: pd.DataFrame) -> pd.DataFrame:
    """Contest export with tip_utc + home + away (full team names): add `date` (US date) and `game`
    ("AWY @ HOM", the predictions-file key). Matches rows to our games by tip date + home/away team.
    AMBIGUITY: the US date is the tip time in America/New_York (a 00:00 UTC tip is the previous evening),
    which is the date our predictions files use; tip_date_utc is ignored."""
    cols = {_key(c): c for c in raw.columns}
    if not {"tiputc", "home", "away"} <= set(cols):
        return raw
    abbr = team_abbr()
    home, away = raw[cols["home"]].map(abbr), raw[cols["away"]].map(abbr)
    bad = sorted(set(raw.loc[home.isna(), cols["home"]]) | set(raw.loc[away.isna(), cols["away"]]))
    if bad:
        raise ValueError(f"unknown team names: {bad}")
    tip = pd.to_datetime(raw[cols["tiputc"]], utc=True).dt.tz_convert("America/New_York")
    drop = [c for c in raw.columns if _key(c) in ("game", "date", "tipdateutc")]
    return raw.drop(columns=drop).assign(date=tip.dt.date, game=away + " @ " + home)


def normalize(raw: pd.DataFrame, source: str = "") -> pd.DataFrame:
    raw = derive_game_keys(raw)
    cols = {_key(c): c for c in raw.columns}
    out = pd.DataFrame()
    for name, keys in ALIASES.items():
        hit = next((cols[k] for k in keys if k in cols), None)
        if hit is None and name not in OPTIONAL:
            raise ValueError(f"results file has no column for '{name}' (accepted: {keys})")
        out[name] = raw[hit] if hit is not None else None
    out["date"] = pd.to_datetime(out["date"]).dt.date
    out["entry"] = out["entry"].fillna("bot").astype(str)
    q = out["question"].astype(str).str.strip()
    out["question"] = np.where(q.str.match(r"(?i)^q\d+$"), q.str.upper(),
                               q.str.lower().str.rstrip("?").map(TEXT_TO_Q))
    qn = pd.to_numeric(out["qnum"], errors="coerce")
    out["question"] = np.where(qn.between(1, 10), "Q" + qn.fillna(0).astype(int).astype(str), out["question"])
    out["question"] = out["question"].where(out["question"].notna() & (out["question"] != "nan"))
    if out["question"].isna().any():
        raise ValueError(f"unrecognized questions: {sorted(set(q[out['question'].isna()]))[:5]}")
    for c in ("my_prob", "crowd"):
        v = pd.to_numeric(out[c], errors="coerce")
        out[c] = np.where(v > 1, v / 100, v)                 # accept 1-99 or 0-1
    r = out["result"].astype(str).str.strip().str.lower()
    out["result"] = r.map({"yes": 1, "no": 0, "1": 1, "0": 0, "true": 1, "false": 0})
    for c in ("rbp", "multiplier", "brier"):
        out[c] = pd.to_numeric(out[c], errors="coerce")
    out["brier"] = out["brier"].fillna((out["my_prob"] - out["result"]) ** 2)
    out["crowd_brier"] = crowd_brier(out)
    out["source"] = source
    return out.drop(columns=["qnum"])


def crowd_brier(df: pd.DataFrame) -> pd.Series:
    """Crowd's average Brier from RBP; falls back to the Brier of the crowd mean where rbp is missing."""
    mult = pd.to_numeric(df["multiplier"], errors="coerce").fillna(1.0).replace(0, np.nan)
    exact = df["brier"] + pd.to_numeric(df["rbp"], errors="coerce") / (100 * mult)
    return exact.fillna((df["crowd"] - df["result"]) ** 2)


def import_results(con, path: Path, replace: bool = False) -> int:
    """Load a results CSV. replace=True first deletes every stored row of the entries in the file
    (for a full export that supersedes earlier partial ones)."""
    df = normalize(pd.read_csv(path), Path(path).name)
    con.execute(TABLE_SQL)
    if replace:
        for e in df["entry"].unique():
            con.execute("DELETE FROM results WHERE entry = ?", [e])
    con.register("_res", df)
    con.execute("INSERT OR REPLACE INTO results (date, game, question, entry, my_prob, crowd, result, rbp, "
                "multiplier, source, brier, crowd_brier) SELECT date, game, question, entry, my_prob, crowd, result, "
                "rbp, multiplier, source, brier, crowd_brier FROM _res")
    con.unregister("_res")
    return len(df)


def analyze(res: pd.DataFrame) -> pd.DataFrame:
    """Per question (and entry): RBP, my Brier vs crowd Brier, crowd bias and over/under-confidence."""
    rows = []
    for (entry, q), g in res.groupby(["entry", "question"]):
        y = g["result"]
        cb = g["crowd_brier"] if "crowd_brier" in g else pd.Series(np.nan, index=g.index)
        crowd_b = cb.fillna((g["crowd"] - y) ** 2).mean()        # crowd's average Brier (from RBP)
        my_b = ((g["my_prob"] - y) ** 2).mean()
        # slope of outcome on crowd forecast: <1 = crowd overconfident, >1 = underconfident
        slope = np.polyfit(g["crowd"], y, 1)[0] if g["crowd"].nunique() > 2 and len(g) >= 10 else np.nan
        rows.append({"entry": entry, "Q": q, "n": len(g), "avg RBP": g["rbp"].mean(),
                     "my Brier": my_b, "crowd Brier": crowd_b, "est pts/game": 100 * (crowd_b - my_b),
                     "crowd-mean Brier": ((g["crowd"] - y) ** 2).mean(),
                     "crowd mean": g["crowd"].mean(), "yes rate": y.mean(),
                     "crowd bias": g["crowd"].mean() - y.mean(), "crowd slope": slope})
    order = {f"Q{i}": i for i in range(1, 11)}
    return pd.DataFrame(rows).sort_values(["entry", "Q"], key=lambda s: s.map(order) if s.name == "Q" else s)


def render(table: pd.DataFrame, n_rows: int) -> str:
    lines = [f"# Crowd analysis", "", f"Generated {dt.datetime.now():%Y-%m-%d %H:%M} from {n_rows} settled markets.",
             "", "crowd Brier = the crowd's average Brier, recovered from RBP (my Brier + RBP / (100 x multiplier)); "
             "crowd-mean Brier = Brier of the crowd's average probability (always lower: averaging cancels noise). ",
             "crowd bias = crowd mean - actual yes rate (positive: the crowd says Yes too often). "
             "crowd slope = regression of the outcome on the crowd's forecast: below 1 the crowd is overconfident "
             "(its extremes are too extreme), above 1 underconfident. Slopes need ~30+ markets to mean much.", "",
             md_table(table, fmt="{:.3f}", index=False), ""]
    return "\n".join(lines)


def write_report(con) -> Path:
    con.execute(TABLE_SQL)
    res = con.execute("SELECT * FROM results WHERE result IS NOT NULL").fetchdf()
    path = ROOT / "reports" / "crowd_analysis.md"
    path.write_text(render(analyze(res), len(res)) if len(res) else "# Crowd analysis\n\nNo settled results yet.\n",
                    encoding="utf-8")
    return path
