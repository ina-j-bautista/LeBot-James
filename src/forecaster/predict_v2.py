"""Daily predictions with model v2 (models/final_v2.json from `backtest-v2`).

predict:        schedule + free lines (moneyline/spread) + daily total + props + injury report
                -> v2 models -> calibration slope -> reports/predictions_<date>.md/.csv
Two entries (user decision 2026-12-10):
  LeBot (bot)  honest v2 output; Q8 = mean(model, standard-props estimate) when props exist
               (until a props calibrator exists), else the model alone. Q8 from player_points (NB):
               user decision 2026-12-10. Q9 = model alone (user decision 2026-12-13, reverting the
               2026-12-12 props blend) until the hybrid Q9 (simulator P(5+) for players without a
               threes line) passes the Phase 12 shadow test. The Q9 props estimate is still logged
               in mkt_props.
  Ina (hand)   bold-selective (user decision 2026-12-19): further from 50 in log-odds (clipped 3-97), 1.4x on
               Q3 and 1.2x on Q4; current-season base rate on Q6; LeBot's value on the rest. No push on
               any question in a game with a Questionable/Doubtful key player (20+ min or 12+ ppg), nor
               when the injury report is unavailable (column no_push, logged per game).
  hedged       old hand entry (keep 50% of LeBot's distance from the base rate): CSV only, for Phase 8.

Games that have tipped (status not scheduled, or tip time passed) are never re-priced: no odds pull,
no credits, and their rows in predictions_<date>.csv are kept as they are. --game limits a run to
some games; the other games' rows are kept too.

predict --late: re-pulls the injury report and the free lines (paid data only from today's cache:
                no credits), re-runs, and reports only forecasts that moved by LATE_MIN_CHANGE+
                points since the last run (reports/late_<date>_<HHMM>.md).

Every run is also saved under reports/runs/<date>/<HHMMSS>.csv (the --late baseline), and the live
lines are logged to market_lines so future fits can use them.
"""

from __future__ import annotations

import datetime as dt
import logging
from pathlib import Path

import numpy as np
import pandas as pd

from forecaster import latecheck
from forecaster.config import ROOT
from forecaster.evaluate.base_rates import md_table
from forecaster.labels.questions import QUESTION_TEXT
from forecaster.models import interim, shadow, v2

log = logging.getLogger(__name__)
QS = interim.QS
LATE_MIN_CHANGE = 3
PROP_QS = {"q8", "q9", "q10"}
BLEND_QS = {"Q8"}                             # LeBot = mean(model, props) when props exist; Q9 model-only (2026-12-13)
BOLD_FACTORS = {"q3": 1.4, "q4": 1.2}   # Ina: log-odds push away from 50 (2026-12-19)
BASE_QS = {"q6"}                              # Ina: current-season base rate (others: LeBot)
DEFAULT_HEDGE = 0.5
ENTRIES = {"probability": "LeBot", "ina": "Ina"}
MANILA = "Asia/Manila"


def props_blend(p_model: float, p_props) -> float:
    """LeBot Q8 (BLEND_QS): average of the model and the standard-props estimate; the model alone without props."""
    return p_model if p_props is None or pd.isna(p_props) else 0.5 * (p_model + float(p_props))


def ina_value(q: str, p_lebot: float, p_base: float, no_push: bool = False) -> int:
    q = q.lower()
    if q in BOLD_FACTORS and not no_push:
        return int(v2.to_bold_int(p_lebot, BOLD_FACTORS[q]))
    if q in BASE_QS:
        return int(interim.to_submission(p_base))
    return int(interim.to_submission(p_lebot))


def push_blocked(pred: pd.DataFrame) -> list[bool]:
    """The no_push column as booleans (also after a CSV round trip); missing = push allowed."""
    if "no_push" not in pred:
        return [False] * len(pred)
    return [str(v).lower() in {"true", "1", "1.0"} for v in pred["no_push"]]


def add_entries(pred: pd.DataFrame, hedge_keep: float | None = None) -> pd.DataFrame:
    """(Re)compute probability (LeBot), ina, hedged and bold from p_model, mkt_props and base_rate.
    Idempotent. Rows written before p_model existed fall back to probability / 100."""
    if pred.empty:
        return pred
    out = pred.copy()
    keep = DEFAULT_HEDGE if hedge_keep is None else hedge_keep
    pm = pd.to_numeric(out["p_model"], errors="coerce") if "p_model" in out else pd.Series(np.nan, index=out.index)
    pm = pm.fillna(out["probability"] / 100)
    props = pd.to_numeric(out.get("mkt_props"), errors="coerce") if "mkt_props" in out else pd.Series(np.nan, index=out.index)
    is_blend = out["question"].str.upper().isin(BLEND_QS)
    p_lebot = [props_blend(m, pr) if b else m for m, pr, b in zip(pm, props, is_blend)]
    out["p_model"] = pm.round(4)
    out["p_lebot"] = np.round(p_lebot, 4)
    out["probability"] = [int(interim.to_submission(p)) for p in p_lebot]
    out["ina"] = [ina_value(q, p, b, n) for q, p, b, n in zip(out["question"], p_lebot, out["base_rate"], push_blocked(out))]
    out["hedged"] = [int(interim.to_submission(b + keep * (p - b))) for p, b in zip(p_lebot, out["base_rate"])]
    out["bold"] = [int(v2.to_bold_int(p)) for p in p_lebot]
    if "method" in out:
        out["method"] = [m if not (b and pd.notna(pr)) or str(m).endswith("+props") else f"{m}+props"
                         for m, pr, b in zip(out["method"], props, is_blend)]
    return shadow.add_derived(out)                     # Phase 12 shadow columns (never submitted)


def has_tipped(status, tip_utc, now: pd.Timestamp | None = None) -> bool:
    """A game is off-limits once it is live/final or its scheduled tip time has passed."""
    if str(status) != "scheduled":
        return True
    if not tip_utc or pd.isna(tip_utc):
        return False
    tip = pd.Timestamp(tip_utc)
    tip = tip.tz_localize("UTC") if tip.tzinfo is None else tip
    return (now or pd.Timestamp.now(tz="UTC")) >= tip


def select_games(upcoming: pd.DataFrame, games: list[str] | None) -> pd.DataFrame:
    """--game: game ids or tricodes (either team)."""
    if not games:
        return upcoming
    keys = {g.upper() for g in games}
    m = (upcoming["game_id"].isin(games) | upcoming["home_tricode"].str.upper().isin(keys)
         | upcoming["away_tricode"].str.upper().isin(keys))
    return upcoming[m]


def manila_time(tip_utc) -> str:
    if not tip_utc or pd.isna(tip_utc):
        return "?"
    t = pd.Timestamp(tip_utc)
    t = t.tz_localize("UTC") if t.tzinfo is None else t
    return t.tz_convert(MANILA).strftime("%a %H:%M")


def merge_kept(existing: pd.DataFrame | None, new: pd.DataFrame, repriced: set[str]) -> pd.DataFrame:
    """Existing rows for games not re-priced in this run + the new rows, ordered by tip time."""
    if existing is None or existing.empty:
        out = new
    else:
        out = pd.concat([existing[~existing["game_id"].isin(repriced)], new], ignore_index=True)
    if out.empty:
        return out
    qn = out["question"].str[1:].astype(int)
    return out.assign(_q=qn).sort_values(["tip_utc", "game", "_q"]).drop(columns="_q").reset_index(drop=True)


def q8_check(train: pd.DataFrame, season: str) -> dict:
    from forecaster.models.players import prev_season

    cur = train.loc[train["season"] == season, "q8"].dropna()
    prev = train.loc[train["season"] == prev_season(season), "q8"].dropna()
    return {"base_used": v2.season_base(train, season, "q8"), "cur_rate": float(cur.mean()) if len(cur) else np.nan,
            "cur_n": int(len(cur)), "prev_rate": float(prev.mean()) if len(prev) else np.nan, "prev_n": int(len(prev))}


def runs_dir(game_date: str, out_dir: Path | None = None) -> Path:
    return (out_dir or ROOT / "reports") / "runs" / game_date


def last_run(game_date: str, out_dir: Path | None = None) -> pd.DataFrame | None:
    d = runs_dir(game_date, out_dir)
    files = sorted(d.glob("*.csv")) if d.exists() else []
    return pd.read_csv(files[-1], dtype={"game_id": str}) if files else None


def late_changes(prev: pd.DataFrame | None, cur: pd.DataFrame, min_change: int = LATE_MIN_CHANGE,
                 col: str = "probability") -> pd.DataFrame:
    """Rows of `cur` whose `col` moved by min_change+ points vs `prev` (new games count as changed)."""
    cols = ["game", "question", "question_text", "before", "now", "change", "method"]
    if prev is None:
        return cur.assign(before=np.nan, now=cur[col], change=np.nan)[cols]
    m = cur.merge(prev[["game_id", "question", col]].rename(columns={col: "before"}),
                  on=["game_id", "question"], how="left")
    m["now"] = m[col]
    m["change"] = m["now"] - m["before"]
    return m[m["before"].isna() | (m["change"].abs() >= min_change)][cols]


def late_changes_both(prev: pd.DataFrame | None, cur: pd.DataFrame, min_change: int = LATE_MIN_CHANGE) -> pd.DataFrame:
    """Moves of min_change+ points for LeBot and Ina (entry column first)."""
    if prev is not None:
        prev = add_entries(prev)
    parts = [late_changes(prev, cur, min_change, col).assign(entry=name) for col, name in ENTRIES.items()]
    out = pd.concat(parts, ignore_index=True)
    return out[["entry"] + [c for c in out.columns if c != "entry"]]


def training_data(con, game_date) -> pd.DataFrame:
    """Labeled games strictly before the slate, with closing lines and our logged pre-tip lines."""
    d = v2.load_data(con, include_live=True)
    return d[d["game_date"] < pd.Timestamp(game_date)]


def sim_probs(con, upcoming: pd.DataFrame, injuries, n_sims: int) -> tuple[pd.DataFrame, dict[str, pd.DataFrame]]:
    """Simulator probabilities per game, plus per-player P(5+ threes) per game (for the q9_hybrid shadow)."""
    from forecaster.models.game import simulate

    rows, p5, cache = [], {}, {}
    for _, g in upcoming.iterrows():
        p, sims = simulate(con, int(g["home_team_id"]), int(g["away_team_id"]), g["game_date"], injuries=injuries,
                           n=n_sims, seed=0, game_id=g["game_id"], cache=cache,   # real id: same-day games never leak
                           return_sims=True)
        rows.append({"game_id": g["game_id"], **{f"p_sim_{q}": p[q] for q in QS}})
        p5[g["game_id"]] = shadow.sim_player_p5(sims)
    return pd.DataFrame(rows), p5


def predict_games(con, upcoming: pd.DataFrame, snap: dict[str, dict], injuries, cfg, hedge_keep=None,
                  n_sims: int = 20000, train: pd.DataFrame | None = None) -> pd.DataFrame:
    from forecaster.features.build import features_for_matchups
    from forecaster.market_live import as_columns

    game_date = pd.Timestamp(upcoming["game_date"].min())
    train = training_data(con, game_date) if train is None else train
    prod = v2.Production.fit(train, cfg, str(upcoming["season"].iloc[0]))
    feats = features_for_matchups(con, upcoming)
    feats = v2.attach_market(feats, as_columns(snap))
    sim_p5, sim_q10 = {}, {}
    if any(c.uses_sim() for c in cfg.values()):
        sp, sim_p5 = sim_probs(con, upcoming, injuries, n_sims)
        feats = feats.merge(sp, on="game_id", how="left")
        sim_q10 = dict(zip(sp["game_id"], sp["p_sim_q10"]))
    long = prod.predict(feats)
    roll10 = shadow.roll_rate(train, game_date)

    info = upcoming.set_index("game_id")
    rows = []
    for r in long.itertuples(index=False):
        g, m = info.loc[r.game_id], snap.get(r.game_id, {})
        q = r.q
        row = {"game_id": r.game_id, "game": f"{g['away_tricode']} @ {g['home_tricode']}", "tip_utc": g["tip_utc"],
               "status": g["status"], "neutral": g["neutral"], "question": q.upper(),
               "question_text": QUESTION_TEXT[q], "probability": int(interim.to_submission(r.p)),
               "p_model": round(float(r.p), 4), "method": r.method,
               "priced_at": dt.datetime.now().strftime("%H:%M"),
               "interim": round(float(r.p_interim), 4) if not np.isnan(r.p_interim) else None,
               "base_rate": round(r.p_base, 4),
               "mkt_p_home": m.get("p_home"), "mkt_spread": m.get("home_spread"), "mkt_total": m.get("total"),
               "mkt_props": round(m[f"props_{q}"], 4) if q in PROP_QS and m.get(f"props_{q}") is not None else None,
               "alt_check": round(m[f"alt_{q}"], 4) if q in PROP_QS and m.get(f"alt_{q}") is not None else None}
        if q == "q9":                                   # Phase 12 shadows that need data (not submitted)
            hp = shadow.hybrid_props(m.get("threes_detail"), sim_p5.get(r.game_id))
            row["q9_hybrid_props"] = None if hp is None else round(hp, 4)
            row["q9_hybrid"] = None if hp is None else int(interim.to_submission(props_blend(float(r.p), hp)))
        if q == "q10":
            row["q10_roll60"] = int(interim.to_submission(r.p_base if roll10 is None else roll10))
            ps = sim_q10.get(r.game_id)
            row["q10_game"] = None if ps is None or pd.isna(ps) else int(interim.to_submission(ps))
        rows.append(row)
    return add_entries(pd.DataFrame(rows), hedge_keep)


def _entry(pred: pd.DataFrame, col: str) -> pd.DataFrame:
    return pred.pivot(index="game", columns="question", values=col)[[q.upper() for q in QS]]


def no_push_line(pred) -> str:
    games = pred.loc[push_blocked(pred), "game"].drop_duplicates()
    return ("No push (Questionable/Doubtful key player, or no injury report): "
            + (", ".join(games) if len(games) else "none") + ".")


def q10_shadow_lines(pred) -> list[str]:
    """Q10 submitted vs the q10_game shadow, one row per game (empty when the run logged no q10_game)."""
    if "q10_game" not in pred or pred["q10_game"].isna().all():
        return []
    t = pred[pred["question"] == "Q10"][["game", "probability", "q10_game"]]
    t = t.assign(difference=t["q10_game"] - t["probability"]).rename(
        columns={"probability": "base rate (submitted)", "q10_game": "q10_game (shadow)"})
    return ["## Q10 shadow (NOT submitted)", "", "q10_game = share of simulated games where the losing team's top "
            "scorer has 25+. Logged to be scored by `review`.", "", md_table(t, fmt="{:.0f}", index=False), ""]


def render_md(pred, game_date, report_ts, unsettled, hedge_keep, notes, meta, show_bold: bool = False,
              late_sheet: pd.DataFrame | None = None) -> str:
    lines = [f"# Predictions for {game_date} (US date), model v2", "",
             f"Generated {dt.datetime.now():%Y-%m-%d %H:%M} local. Injury report: "
             f"{report_ts if report_ts else 'UNAVAILABLE (check injuries by hand)'} ET. Model v2 tuned "
             f"{meta.get('tuned_at', '?')} on {', '.join(meta.get('tune_seasons', []))} (reports/backtest_v2.md). "
             "Q1 = market moneyline when posted; Q10 (and Q6 without a line) = current-season base rate; "
             "Q8 = mean(model, standard props) when props exist; Q9 = model alone. Games that had tipped were not re-priced.", ""]
    lines += [f"- {n}" for n in notes] + ([""] if notes else [])
    lines += ["## LeBot (bot entry: honest v2, submit as-is)", "", md_table(_entry(pred, "probability"), fmt="{:.0f}"), "",
              "## Ina (hand entry: bold-selective)", "",
              "Further from 50 in log-odds (clipped 3-97): 1.4x on Q3, 1.2x on Q4; current-season base rate on "
              "Q6; LeBot on the rest. (The old hedged entry is in the CSV only.)", "", no_push_line(pred), "",
              md_table(_entry(pred, "ina"), fmt="{:.0f}"), ""]
    if show_bold:
        lines += ["## Bold on every question (1.4x, clipped 3-97; NOT an entry)", "",
                  md_table(_entry(pred, "bold"), fmt="{:.0f}"), ""]
    lines += latecheck.render(late_sheet, list(pred["game"].drop_duplicates()))
    lines += q10_shadow_lines(pred)
    lines += ["## Re-run before tip?", ""]
    if unsettled is None:
        lines += ["Injury report unavailable.", ""]
    elif unsettled.empty:
        lines += ["No key player is still Questionable or Doubtful.", ""]
    else:
        lines += ["Still open: run `predict --late` closer to tip (re-pulls the report and the lines).", "",
                  md_table(unsettled, fmt="{:.1f}", index=False), ""]
    for game, g in pred.groupby("game", sort=False):
        first = g.iloc[0]
        mk = []
        if pd.notna(first["mkt_p_home"]):
            mk.append(f"home ML {100 * first['mkt_p_home']:.1f}%")
        if pd.notna(first["mkt_spread"]):
            mk.append(f"home spread {first['mkt_spread']:+.1f}")
        if pd.notna(first["mkt_total"]):
            mk.append(f"total {first['mkt_total']:.1f}")
        note = " (NEUTRAL SITE)" if first["neutral"] else ""
        cols = ["question_text", "probability", "ina"] + (["bold"] if show_bold else []) + [
            "p_model", "method", "interim", "base_rate", "mkt_props", "alt_check"]
        t = g.set_index("question")[cols].copy()
        for c in ("p_model", "interim", "base_rate", "mkt_props", "alt_check"):
            t[c] = (100 * pd.to_numeric(t[c], errors="coerce")).round(1)
        t = t.rename(columns={"probability": "LeBot", "ina": "Ina", "p_model": "model"})
        priced = f", priced {first['priced_at']}" if pd.notna(first.get("priced_at")) else ""
        lines += [f"## {game}, tip {first['tip_utc']} ({manila_time(first['tip_utc'])} Manila){note}{priced}", "",
                  f"Market: {', '.join(mk) if mk else 'no line'}. model = v2 before the Q8 props blend; "
                  "mkt_props = standard props via NB/Poisson (used for Q8; Q9/Q10 shown only); alt_check = alternate lines.", "",
                  md_table(t, fmt="{:.1f}"), ""]
    return "\n".join(lines)


def render_late(changes: pd.DataFrame, game_date: str, report_ts, notes) -> str:
    lines = [f"# Late update for {game_date}: forecasts that moved {LATE_MIN_CHANGE}+ points (LeBot and Ina)", "",
             f"Generated {dt.datetime.now():%Y-%m-%d %H:%M} local. Injury report {report_ts or 'UNAVAILABLE'} ET; "
             "free lines re-pulled; total/props from today's cache (no credits). Tipped games not re-priced.", ""]
    lines += [f"- {n}" for n in notes] + ([""] if notes else [])
    if changes.empty:
        lines += ["Nothing moved by 3+ points: keep what you submitted.", ""]
    else:
        lines += [md_table(changes, fmt="{:.0f}", index=False), ""]
    return "\n".join(lines)


def _read_csv(path: Path) -> pd.DataFrame | None:
    return pd.read_csv(path, dtype={"game_id": str}) if path.exists() else None


def run(con, game_date: str, hedge_keep: float | None = None, use_injuries: bool = True, late: bool = False,
        alt_check: bool = False, show_bold: bool = False, n_sims: int = 20000,
        out_dir: Path | None = None, games: list[str] | None = None) -> dict | None:
    from forecaster import market_live
    from forecaster.features.build import build_features_table
    from forecaster.ingest import lines
    from forecaster.ingest.injuries import injury_flags, latest_report, open_key_players
    from forecaster.ingest.schedule import games_on
    from forecaster.labels.build import build_labels
    from forecaster.predict_sim import unsettled_players

    cfg, meta = v2.load_config()
    out_dir = out_dir or ROOT / "reports"
    out_dir.mkdir(parents=True, exist_ok=True)
    all_games = games_on(game_date)
    if all_games.empty:
        return None
    chosen = select_games(all_games, games)
    if chosen.empty:
        raise ValueError(f"--game {games} matches none of: "
                         + ", ".join(all_games["away_tricode"] + " @ " + all_games["home_tricode"]))
    now = pd.Timestamp.now(tz="UTC")
    tipped = chosen.apply(lambda g: has_tipped(g["status"], g["tip_utc"], now), axis=1)
    upcoming, gone = chosen[~tipped], chosen[tipped]
    notes = [f"skipped (already tipped, rows kept as they were): {', '.join(gone['away_tricode'] + ' @ ' + gone['home_tricode'])}"] if len(gone) else []

    csv_path = out_dir / f"predictions_{game_date}.csv"
    existing = _read_csv(csv_path)
    prev = last_run(game_date, out_dir) if late else None
    report_ts, unsettled, new = None, None, pd.DataFrame()
    train = None
    if len(upcoming):
        build_labels(con)
        build_features_table(con)
        injuries, flags, open_games, report = None, None, None, None
        if use_injuries:
            try:
                report_ts, report = latest_report()
                injuries = dict(zip(report["Player Name"], report["Current Status"])) if len(report) else {}
                flags = injury_flags(con, report, upcoming, upcoming["season"].iloc[0])
                open_games = set(open_key_players(con, report, upcoming, upcoming["season"].iloc[0])["game_id"])
            except Exception as err:
                log.warning("injury report unavailable: %s", err)
        snap, mnotes = market_live.snapshot(con, game_date, upcoming, cached_only=late, alt_check=alt_check)
        notes += mnotes
        lines.log_pull(con, market_live.log_rows(snap, upcoming))
        train = training_data(con, game_date)
        new = predict_games(con, upcoming, snap, injuries, cfg, hedge_keep, n_sims, train=train)
        # AMBIGUITY: without an injury report we cannot tell who is Questionable, so nothing is pushed
        new["no_push"] = True if open_games is None else new["game_id"].isin(open_games)
        new = add_entries(new, hedge_keep)
        unsettled = unsettled_players(flags) if use_injuries and report_ts else None
        sheet = latecheck.build(con, game_date, upcoming, snap, report)
        detail = [d.assign(game=f"{g['away_tricode']} @ {g['home_tricode']}")
                  for _, g in upcoming.iterrows() if (d := snap.get(g["game_id"], {}).get("props_detail")) is not None]
        detail3 = [d.assign(game=f"{g['away_tricode']} @ {g['home_tricode']}")
                   for _, g in upcoming.iterrows() if (d := snap.get(g["game_id"], {}).get("threes_detail")) is not None]
    else:
        notes.append("nothing to price: every selected game has tipped (no credits spent, nothing overwritten)")
        detail, detail3 = [], []

    repriced = set(upcoming["game_id"])
    pred = add_entries(merge_kept(existing, new, repriced), hedge_keep)
    res = {"pred": pred, "unsettled": unsettled, "notes": notes, "repriced": repriced,
           "props_detail": pd.concat(detail, ignore_index=True) if detail else None,
           "threes_detail": pd.concat(detail3, ignore_index=True) if detail3 else None,
           "q8_check": q8_check(train, str(upcoming["season"].iloc[0])) if train is not None else None}
    if not repriced:
        res.update({"md": out_dir / f"predictions_{game_date}.md", "changes": pd.DataFrame(), "had_previous": prev is not None})
        return res

    rd = runs_dir(game_date, out_dir)
    rd.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now().strftime("%H%M%S")
    pred.to_csv(rd / f"{stamp}.csv", index=False)
    pred.to_csv(csv_path, index=False)
    if res["props_detail"] is not None:
        res["props_detail"].to_csv(out_dir / f"props_{game_date}.csv", index=False)
    if res["threes_detail"] is not None:
        res["threes_detail"].to_csv(out_dir / f"threes_{game_date}.csv", index=False)
    if unsettled is not None:
        un_path = out_dir / f"unsettled_{game_date}.csv"
        old_un = _read_csv(un_path)
        if old_un is not None and "game" in old_un:
            names = set(new["game"]) if len(new) else set()
            unsettled = pd.concat([old_un[~old_un["game"].isin(names)], unsettled], ignore_index=True)
        unsettled.to_csv(un_path, index=False)
        res["unsettled"] = unsettled
    q8 = res["q8_check"]
    if q8:
        notes.append(f"Q8 base rate the model uses: {100 * q8['base_used']:.1f}% (current-season, shrunk); "
                     f"actual 2026-27 Yes rate {100 * q8['cur_rate']:.1f}% over {q8['cur_n']} games; "
                     f"last season {100 * q8['prev_rate']:.1f}% ({q8['prev_n']}).")
    sheet_path = out_dir / f"latecheck_{game_date}.csv"
    sheet = latecheck.merge(_read_csv(sheet_path), sheet)
    sheet.to_csv(sheet_path, index=False)
    res["late_sheet"] = sheet
    md = out_dir / f"predictions_{game_date}.md"
    md.write_text(render_md(pred, game_date, report_ts, res["unsettled"], hedge_keep, notes, meta, show_bold, sheet),
                  encoding="utf-8")
    res["md"] = md
    if late:
        cur = pred[pred["game_id"].isin(repriced)]
        ch = late_changes_both(prev, cur)
        late_md = out_dir / f"late_{game_date}_{stamp[:4]}.md"
        late_md.write_text(render_late(ch, game_date, report_ts, notes), encoding="utf-8")
        res.update({"changes": ch, "late_md": late_md, "had_previous": prev is not None})
        try:
            lines.save_closing_csv(con, game_date, upcoming, snap, out_dir / "runs" / "closing_lines.csv")
        except OSError as err:                      # e.g. the CSV is open in Excel: never fail the late run
            log.warning("closing_lines.csv not saved: %s", err)
    return res
