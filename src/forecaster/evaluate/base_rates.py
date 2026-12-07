"""reports/base_rates.md: historical yes-rates and structure for Q1-Q10 (needs the labels table)."""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import pandas as pd

from forecaster.config import ROOT
from forecaster.labels.questions import LABELS, QUESTION_TEXT

QS = list(LABELS)


# ---------- formatting ----------

def md_table(df: pd.DataFrame, fmt: str = "{:.3f}", index: bool = True) -> str:
    """DataFrame -> GitHub markdown table (no tabulate dependency)."""
    d = df.reset_index() if index else df
    def cell(v):
        if isinstance(v, float):
            return "" if pd.isna(v) else fmt.format(v)
        return str(v)
    head = "| " + " | ".join(str(c) for c in d.columns) + " |"
    sep = "|" + "|".join("---" for _ in d.columns) + "|"
    body = ["| " + " | ".join(cell(v) for v in row) + " |" for row in d.itertuples(index=False)]
    return "\n".join([head, sep, *body])


def _pct(df: pd.DataFrame) -> pd.DataFrame:
    return df.map(lambda v: f"{100 * v:.1f}%" if isinstance(v, float) and not pd.isna(v) else v)


# ---------- data ----------

def load_frame(con) -> pd.DataFrame:
    """One row per labeled game with the inputs the report needs."""
    return con.execute("""
        SELECT l.*, g.n_ot, g.home_pts, g.away_pts, g.home_tricode, g.away_tricode,
               h.bench_pts AS h_bench, a.bench_pts AS a_bench, h.tov AS h_tov, a.tov AS a_tov,
               h.pf AS h_pf, a.pf AS a_pf, h.q1_pts AS h_q1, a.q1_pts AS a_q1,
               q.home_start AS q4_home_start, q.away_start AS q4_away_start
        FROM labels l
        JOIN games g USING (game_id)
        JOIN team_box h ON h.game_id = l.game_id AND h.is_home
        JOIN team_box a ON a.game_id = l.game_id AND NOT a.is_home
        LEFT JOIN quarter_states q ON q.game_id = l.game_id AND q.period = 4
    """).fetchdf()


# ---------- sections ----------

def yes_rates(df: pd.DataFrame) -> pd.DataFrame:
    by = df.groupby("season")[QS].mean().sort_index(ascending=False)
    by.loc["all"] = df[QS].mean()
    by.insert(0, "games", df.groupby("season").size().reindex(by.index[:-1]).tolist() + [len(df)])
    return by


def tie_rates(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for q, (h, a) in {"q3 bench": ("h_bench", "a_bench"), "q4 tov": ("h_tov", "a_tov"),
                      "q5 pf": ("h_pf", "a_pf")}.items():
        for season, s in [*df.groupby("season"), ("all", df)]:
            rows.append({"question": q, "season": season, "home more (Yes)": (s[h] > s[a]).mean(),
                         "tie (No)": (s[h] == s[a]).mean(), "away more (No)": (s[h] < s[a]).mean()})
    return pd.DataFrame(rows).set_index(["question", "season"])


def ot_rates(df: pd.DataFrame) -> pd.DataFrame:
    groups = sorted(df.groupby("season"), key=lambda kv: kv[0], reverse=True) + [("all", df)]
    return pd.DataFrame([
        {"season": season, "games": str(len(s)), "OT rate": float((s["n_ot"] > 0).mean()),
         "2+ OT rate": float((s["n_ot"] > 1).mean())}
        for season, s in groups
    ]).set_index("season")


def bucket_rate(df: pd.DataFrame, values: pd.Series, bins: list, labels: list, q: str) -> pd.DataFrame:
    b = pd.cut(values, bins=bins, labels=labels, right=True)
    g = df.assign(bucket=b).dropna(subset=[q]).groupby("bucket", observed=False)[q]
    return pd.DataFrame({"games": g.size(), f"{q} yes-rate": g.mean()})


def q6_by_q4_margin(df: pd.DataFrame) -> pd.DataFrame:
    margin = (df["q4_home_start"] - df["q4_away_start"]).abs()
    return bucket_rate(df, margin, [-1, 0, 3, 6, 10, 15, 20, 100],
                       ["tied", "1-3", "4-6", "7-10", "11-15", "16-20", "21+"], "q6")


def q7_by_realized_total(df: pd.DataFrame) -> pd.DataFrame:
    total = df["home_pts"] + df["away_pts"]
    return bucket_rate(df, total, [0, 200, 210, 220, 230, 240, 250, 400],
                       ["<=200", "201-210", "211-220", "221-230", "231-240", "241-250", "251+"], "q7")


def double_double_dist(df: pd.DataFrame) -> pd.DataFrame:
    n = df["n_double_doubles"].clip(upper=5)
    cols = list(range(6))
    out = (pd.crosstab(df["season"], n, normalize="index")
           .reindex(columns=cols, fill_value=0.0).astype(float).sort_index(ascending=False))
    out.loc["all"] = n.value_counts(normalize=True).reindex(cols, fill_value=0.0).values
    out.columns = [("5+" if c == 5 else str(c)) + " DD" for c in out.columns]
    return out


def q10_by_winner(df: pd.DataFrame) -> pd.DataFrame:
    winner = df["q1"].map({1: "home win (away team lost)", 0: "away win (home team lost)"})
    g = df.assign(winner=winner).groupby("winner")["q10"]
    return pd.DataFrame({"games": g.size(), "q10 yes-rate": g.mean()})


def home_away_diffs(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for season, s in [*sorted(df.groupby("season"), key=lambda kv: kv[0], reverse=True), ("all", df)]:
        rows.append({"season": season, "home PF": s["h_pf"].mean(), "away PF": s["a_pf"].mean(),
                     "PF diff (H-A)": (s["h_pf"] - s["a_pf"]).mean(),
                     "home TOV": s["h_tov"].mean(), "away TOV": s["a_tov"].mean(),
                     "TOV diff (H-A)": (s["h_tov"] - s["a_tov"]).mean(),
                     "bench diff (H-A)": (s["h_bench"] - s["a_bench"]).mean()})
    return pd.DataFrame(rows).set_index("season")


def correlations(df: pd.DataFrame) -> pd.DataFrame:
    return df[QS].astype(float).corr()


def team_rankings(con, season: str) -> pd.DataFrame:
    """Per-team averages for the season with ranks (1 = highest)."""
    t = con.execute("""
        SELECT CASE WHEN t.is_home THEN g.home_tricode ELSE g.away_tricode END AS team,
               count(*) AS gp,
               avg(t.bench_pts) AS bench_pts, avg(o.bench_pts) AS opp_bench_pts,
               avg(t.tov) AS tov, avg(o.tov) AS opp_tov,
               avg(t.pf) AS pf, avg(o.pf) AS opp_pf,
               avg(t.q1_pts) AS q1_pts, avg(o.q1_pts) AS opp_q1_pts
        FROM team_box t
        JOIN team_box o ON o.game_id = t.game_id AND o.team_id <> t.team_id
        JOIN games g ON g.game_id = t.game_id
        WHERE g.season = ? AND t.game_id IN (SELECT game_id FROM labels)
        GROUP BY 1 ORDER BY bench_pts DESC
    """, [season]).fetchdf().set_index("team")
    for c in ["bench_pts", "tov", "pf", "q1_pts"]:
        t.insert(t.columns.get_loc(c) + 1, f"{c} rank", t[c].rank(ascending=False, method="min").astype(int))
    return t


# ---------- report ----------

def render(con, season_for_teams: str) -> str:
    df = load_frame(con)
    if df.empty:
        raise RuntimeError("labels table is empty; run `python -m forecaster labels` first")
    seasons = ", ".join(sorted(df["season"].unique(), reverse=True))
    parts = [
        "# Base rates - Q1-Q10",
        f"Generated {dt.date.today().isoformat()} from {len(df):,} regular-season games ({seasons}).",
        "Labels follow the settlement rules in CLAUDE.md (see `src/forecaster/labels/questions.py`).",
        "\n## Questions\n" + "\n".join(f"- **{q.upper()}** {QUESTION_TEXT[q]}" for q in QS),
        "\n## Yes-rate per question per season\n" + md_table(_pct(yes_rates(df))),
        "\n## Tie rates for Q3 / Q4 / Q5 (tie = No)\n" + md_table(_pct(tie_rates(df))),
        "\n## Overtime rate\n" + md_table(_pct(ot_rates(df))),
        "\n## Q6 by margin at the start of Q4\nAbsolute score difference entering Q4.\n\n"
        + md_table(_pct(q6_by_q4_margin(df))),
        "\n_Q6 by closing spread: needs Phase 1b closing lines._",
        "\n## Q7 by total points\n_By closing total: needs Phase 1b. Shown instead by the game's "
        "**actual** final total. This is descriptive only, since the final total isn't known before "
        "the game._\n\n" + md_table(_pct(q7_by_realized_total(df))),
        "\n## Q2: double-doubles per game (share of games)\n" + md_table(_pct(double_double_dist(df))),
        "\n## Q10 by which team won\n" + md_table(_pct(q10_by_winner(df))),
        "\n## Home vs away: fouls, turnovers, bench points (per game)\n"
        + md_table(home_away_diffs(df), fmt="{:.2f}"),
        "\n## Correlation between Q1-Q10 outcomes\n" + md_table(correlations(df), fmt="{:+.2f}"),
        f"\n## {season_for_teams} team rankings\nPer-game averages; rank 1 = most. `opp_` = what "
        "opponents did against the team.\n\n" + md_table(team_rankings(con, season_for_teams), fmt="{:.1f}"),
    ]
    return "\n".join(parts) + "\n"


def write_report(con, season_for_teams: str, path: Path | None = None) -> Path:
    path = path or ROOT / "reports" / "base_rates.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render(con, season_for_teams), encoding="utf-8")
    return path
