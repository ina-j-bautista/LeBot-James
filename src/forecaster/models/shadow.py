"""Phase 12 shadow forecasts: candidate methods logged next to the live entries, never submitted.

Each shadow column holds the integer 1-99 that would have been submitted under the candidate method,
on the rows of the questions it targets (empty elsewhere). `review` scores them against the real crowd
and flags one per question for promotion when the rule in evaluate/review.py is met.

  q9_hybrid    LeBot Q9 = mean(model, hybrid props). Hybrid props = union of P(5+ threes) over players:
               the standard-props P(5+) for players with a threes line, the simulator's P(5+) for the
               rest. Only logged when threes props exist. The hybrid props value itself goes to
               q9_hybrid_props (0-1, diagnostic, not scored).
  q10_roll60   Q10 Yes rate over labeled games in the 60 days before the slate (current-season base
               rate when fewer than 100 games).
  q10_game     Q10 from the game simulator: the share of simulated games in which the losing team's top scorer
               has 25+ (points and result are drawn together, so the drop in a loss is built in). Uses the
               same injury play probabilities as Q8. Raw share: no market win probability, no props.
               Backtest: `backtest-q10` -> reports/backtest_q10_game.md.
  q8_w30/w70   LeBot Q8 with 30% / 70% weight on the props estimate (live: 50%). Model alone without props.
  q5_shift     LeBot Q5 shifted up by +0.5 in log-odds (45 -> 57): live Q5 ran low (2026-12-17 review).
  ina_b12/b16  Q1/Q3/Q4/Q5/Q7 pushed 1.2x / 1.6x from 50 in log-odds, clipped 3-97 whatever the
               injury report says. Live Ina since 2026-12-19: 1.4x on Q2/Q3, 1.2x on Q4, no push on
               Q1/Q5/Q7, so on those three this tests a push against none.

q8_w*, q5_shift, ina_b* and q10_roll60 depend only on logged pre-tip inputs (p_model, mkt_props, p_lebot, labels
before the slate), so `review` fills them in for older prediction files too. q9_hybrid and q10_game
need the simulator and exist only from the runs that logged them.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from forecaster.models import interim, v2
from forecaster.models.market import any_of

BOLD_QS = ("Q1", "Q3", "Q4", "Q5", "Q7")      # ina_b12 / ina_b16 (live: predict_v2.BOLD_FACTORS)
Q5_SHIFT = 0.5                                 # log-odds
ROLL_DAYS, ROLL_MIN_GAMES = 60, 100


@dataclass(frozen=True)
class Shadow:
    name: str
    questions: tuple[str, ...]
    baseline: str              # predictions column of the live method it competes with
    what: str
    backtest_agrees: bool = False   # set True only after a walk-forward backtest agrees (promotion rule)
    needs_backtest: bool = False    # True: no promotion without backtest_agrees, however good the live interval


SHADOWS = (
    Shadow("q9_hybrid", ("Q9",), "probability", "mean(model, props P(5+) with simulator P(5+) for players without a line)"),
    Shadow("q10_roll60", ("Q10",), "probability", "60-day rolling Q10 base rate"),
    Shadow("q10_game", ("Q10",), "probability", "simulator P(losing team's top scorer has 25+)", needs_backtest=True),
    Shadow("q8_w30", ("Q8",), "probability", "Q8 props weight 30%"),
    Shadow("q8_w70", ("Q8",), "probability", "Q8 props weight 70%"),
    Shadow("q5_shift", ("Q5",), "probability", "LeBot Q5 +0.5 in log-odds"),
    Shadow("ina_b12", BOLD_QS, "ina", "Ina bold 1.2x"),
    Shadow("ina_b16", BOLD_QS, "ina", "Ina bold 1.6x"),
)
SHADOW_COLS = [s.name for s in SHADOWS]
BY_NAME = {s.name: s for s in SHADOWS}


def props_weight(p_model: float, p_props, w: float) -> float:
    """(1 - w) x model + w x props; the model alone without props."""
    return p_model if p_props is None or pd.isna(p_props) else (1 - w) * p_model + w * float(p_props)


def logit_shift(p: float, shift: float) -> float:
    """p moved by `shift` in log-odds."""
    p = min(max(float(p), 1e-6), 1 - 1e-6)
    return float(1 / (1 + np.exp(-(np.log(p / (1 - p)) + shift))))


def _ints(values, mask) -> pd.Series:
    return pd.array([int(v) if m and pd.notna(v) else pd.NA for v, m in zip(values, mask)], dtype="Int64")


def add_derived(pred: pd.DataFrame) -> pd.DataFrame:
    """q8_w30, q8_w70, q5_shift, ina_b12, ina_b16 from p_model / mkt_props / p_lebot. Idempotent."""
    out = pred.copy()
    q = out["question"].str.upper()
    pm = pd.to_numeric(out["p_model"], errors="coerce")
    props = pd.to_numeric(out["mkt_props"], errors="coerce") if "mkt_props" in out else pd.Series(np.nan, index=out.index)
    lebot = pd.to_numeric(out["p_lebot"], errors="coerce")
    is_q8, is_bold = (q == "Q8").to_numpy(), q.isin(BOLD_QS).to_numpy()
    for name, w in (("q8_w30", 0.3), ("q8_w70", 0.7)):
        vals = [interim.to_submission(props_weight(m, p, w)) if pd.notna(m) else np.nan for m, p in zip(pm, props)]
        out[name] = _ints(vals, is_q8)
    out["q5_shift"] = _ints([interim.to_submission(logit_shift(p, Q5_SHIFT)) if pd.notna(p) else np.nan for p in lebot],
                            (q == "Q5").to_numpy())
    for name, f in (("ina_b12", 1.2), ("ina_b16", 1.6)):
        vals = [int(v2.to_bold_int(p, f)) if pd.notna(p) else np.nan for p in lebot]
        out[name] = _ints(vals, is_bold)
    return out


def roll_rate(labels: pd.DataFrame, date, q: str = "q10", days: int = ROLL_DAYS,
              min_games: int = ROLL_MIN_GAMES) -> float | None:
    """Yes rate of `q` over labeled games in [date - days, date). None with fewer than min_games."""
    d = pd.Timestamp(date)
    gd = pd.to_datetime(labels["game_date"])
    y = labels.loc[(gd < d) & (gd >= d - pd.Timedelta(days=int(days))), q].dropna()
    return float(y.mean()) if len(y) >= min_games else None


def roll60_value(labels: pd.DataFrame, date, fallback: float) -> int:
    r = roll_rate(labels, date)
    return int(interim.to_submission(fallback if r is None else r))


def hybrid_props(threes: pd.DataFrame | None, sim_p5: pd.DataFrame | None) -> float | None:
    """Union of P(5+ threes): props p5 for players with a line, simulator p5 for everyone else.
    threes: player, p5 (players with a threes line). sim_p5: player_name, p5_sim (projected roster).
    None when there are no threes props (then the shadow is not logged).
    AMBIGUITY: players are treated as independent, as in the props estimate."""
    from forecaster.ingest.injuries import norm_name

    if threes is None or threes.empty or threes["p5"].notna().sum() == 0:
        return None
    lined = {norm_name(p): float(v) for p, v in zip(threes["player"], threes["p5"]) if pd.notna(v)}
    rest = []
    if sim_p5 is not None and len(sim_p5):
        rest = [float(v) for n, v in zip(sim_p5["player_name"], sim_p5["p5_sim"]) if norm_name(n) not in lined]
    return any_of(list(lined.values()) + rest)


def q9_hybrid_value(p_model_q9: float, threes: pd.DataFrame | None, sim_p5: pd.DataFrame | None
                    ) -> tuple[float | None, int | None]:
    """(hybrid props P, submitted q9_hybrid) for one game, exactly as predict_v2 logs it live:
    mean(model, hybrid props). (None, None) when the game had no threes props."""
    hp = hybrid_props(threes, sim_p5)
    if hp is None:
        return None, None
    return hp, int(interim.to_submission(0.5 * (float(p_model_q9) + hp)))


def sim_player_p5(sims: dict) -> pd.DataFrame:
    """Per-player P(5+ threes) from simulator.run(..., return_sims=True) output, both teams."""
    parts = []
    for side in ("home", "away"):
        pl = sims[f"{side}_players"]
        fg3m = sims[side]["fg3m"]
        if len(pl):
            parts.append(pd.DataFrame({"player_name": pl["player_name"].to_numpy(),
                                       "p5_sim": (fg3m >= 5).mean(axis=0)}))
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=["player_name", "p5_sim"])
