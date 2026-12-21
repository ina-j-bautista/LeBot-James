"""Live market snapshot for one slate: everything model v2 and the reports need from sportsbooks.

  moneyline + spread  free NBA live odds feed (re-pulled on every call)
  total               Odds API main endpoint, markets=totals: 1 credit, once per day (cached)
  props               Odds API per event, standard player_points + player_threes: ~2 credits per game,
                      once per day (cached) -> models.props (NB / Poisson from the line)
  alternates          only with alt_check=True (+~2 credits per game): flat-vig milestone lines, cross-check

cached_only=True (predict --late) never spends credits: paid data come from today's cache or are skipped.
"""

from __future__ import annotations

import logging

import numpy as np
import pandas as pd
from scipy.stats import norm

from forecaster.ingest import odds
from forecaster.models import market, props

log = logging.getLogger(__name__)
SPREAD_SD = 13.0    # AMBIGUITY: margin sd used only to turn a spread into p when no moneyline is posted
PAID_MAX_AGE_HOURS = 6.0   # a main run re-pulls total/props cached longer ago than this (run ~2 h before tip)


def _team_names() -> dict[int, str]:
    from nba_api.stats.static import teams

    return {t["id"]: t["full_name"] for t in teams.get_teams()}


def home_spread(frame: pd.DataFrame, home: str) -> float | None:
    s = frame[(frame["market"] == "spreads") & (frame["name"] == home)]["point"].dropna()
    return float(s.median()) if len(s) else None


def game_total(frame: pd.DataFrame) -> float | None:
    s = frame[(frame["market"] == "totals") & (frame["name"] == "Over")]["point"].dropna()
    return float(s.median()) if len(s) else None


def spread_to_p(spread: float) -> float:
    return float(norm.cdf(-spread / SPREAD_SD))


def alt_cross_check(alt: pd.DataFrame, p_home: float | None, sides: dict[str, str]) -> dict[str, float | None]:
    p30 = market.player_over(alt, ["player_points_alternate"], 30)
    p25 = market.player_over(alt, ["player_points_alternate"], 25)
    p5 = market.player_over(alt, ["player_threes_alternate"], 5)
    h = {k: v for k, v in p25.items() if sides.get(k) == "home"}
    a = {k: v for k, v in p25.items() if sides.get(k) == "away"}
    return {"q8": market.any_of(p30.values()) if p30 else None, "q9": market.any_of(p5.values()) if p5 else None,
            "q10": market.q10_loser_25(p_home, h, a)}


def _row(upcoming: pd.DataFrame, gid: str) -> pd.Series:
    return upcoming.loc[upcoming["game_id"] == gid].iloc[0]


def cached_h2h(client, game_date: str, event_id: str, home: str, away: str) -> float | None:
    """No-vig home win probability from an Odds API h2h pull ALREADY on disk; never spends credits.

    For games the free NBA feed doesn't list (e.g. the NBA Cup final). The paid pull is made by hand:
    client.event_odds(game_date, event_id, ("h2h",)) = 1 credit."""
    try:
        ev = client.event_odds(game_date, event_id, ("h2h",), refresh=False, cached_only=True)
    except odds.NotCached:
        return None
    return market.q1_home_win(odds.outcomes_frame(ev), home, away)


def snapshot(con, game_date: str, upcoming: pd.DataFrame, client: odds.OddsClient | None = None,
             cached_only: bool = False, alt_check: bool = False, with_props: bool = True
             ) -> tuple[dict[str, dict], list[str]]:
    """game_id -> {p_home, home_spread, total, props_q8.., alt_q8.., props_players}; plus notes."""
    from forecaster.market_report import roster_sides

    full, notes = _team_names(), []
    client = client or odds.OddsClient()
    try:
        live = odds.nba_live_lines(game_date)
        ml_pulled_at = pd.Timestamp.now(tz="UTC").floor("s")
    except Exception as err:
        live = {}
        notes.append(f"free NBA odds feed unavailable: {err}")
    out = {}
    for _, g in upcoming.iterrows():
        home, away = full[int(g["home_team_id"])], full[int(g["away_team_id"])]
        f = live.get(g["game_id"])
        r = {"p_home": None, "home_spread": None, "total": None}
        if f is not None and len(f):
            r["p_home"] = market.q1_home_win(f, home, away)
            if r["p_home"] is not None:             # a real, fresh moneyline (not a spread or cached fallback)
                r.update(p_home_ml=r["p_home"], ml_pulled_at=ml_pulled_at, p_source="moneyline")
            r["home_spread"] = home_spread(f, home)
            if r["p_home"] is None and r["home_spread"] is not None:
                r.update(p_home=spread_to_p(r["home_spread"]), p_source="spread")
            if r["p_home"] is not None:
                r["p_pulled_at"] = ml_pulled_at     # when the line behind p_home was pulled (late-check sheet)
        out[g["game_id"]] = r

    ev_of = {}
    try:
        ev_of = odds.match_events(client.events(game_date), upcoming)        # free
    except odds.MissingKey as err:
        notes.append(f"no total/props: {err}")
        return out, notes
    except Exception as err:
        notes.append(f"Odds API events unavailable: {err}")
        return out, notes

    for gid, eid in ev_of.items():
        if out[gid]["p_home"] is None:
            p = cached_h2h(client, game_date, eid, full[int(_row(upcoming, gid)["home_team_id"])],
                           full[int(_row(upcoming, gid)["away_team_id"])])
            if p is not None:
                out[gid].update(p_home=p, p_source="cache")
                notes.append(f"{gid}: moneyline from a cached Odds API h2h pull (not in the free feed)")

    try:
        by_event = {e["id"]: odds.outcomes_frame(e) for e in client.daily_totals(game_date, cached_only, PAID_MAX_AGE_HOURS)}
        for gid, eid in ev_of.items():
            if eid in by_event:
                out[gid]["total"] = game_total(by_event[eid])
    except odds.NotCached:
        notes.append("no total: not pulled earlier today (late runs spend no credits)")
    except odds.BudgetExhausted as err:
        notes.append(str(err))

    if not with_props:
        return out, notes
    budget_ok = True
    for _, g in upcoming.iterrows():
        eid = ev_of.get(g["game_id"])
        if eid is None or not budget_ok:
            continue
        r = out[g["game_id"]]
        sides = roster_sides(con, game_date, g["home_team_id"], g["away_team_id"], g["season"])
        try:
            pf = odds.outcomes_frame(client.event_odds(game_date, eid, tuple(odds.PROP_MARKETS), refresh=False,
                                                       cached_only=cached_only, max_age_hours=PAID_MAX_AGE_HOURS))
            phi, phi_lg = props.player_phi(con, game_date, g["season"])
            pp = props.player_probs(pf, phi, phi_lg)
            r.update({f"props_{k}": v for k, v in props.market_q8_q10(pp, r["p_home"], sides).items()})
            r["props_players"] = int(pp["mu_pts"].notna().sum())
            r["props_detail"] = props.points_detail(pf, pp)
            r["threes_detail"] = props.threes_detail(pf, pp)
            if alt_check:
                af = odds.outcomes_frame(client.event_odds(game_date, eid, tuple(odds.ALT_MARKETS), refresh=False,
                                                           cached_only=cached_only,
                                                           max_age_hours=PAID_MAX_AGE_HOURS))
                r.update({f"alt_{k}": v for k, v in alt_cross_check(af, r["p_home"], sides).items()})
        except odds.NotCached:
            notes.append(f"{g['away_tricode']} @ {g['home_tricode']}: props not pulled earlier today")
        except odds.BudgetExhausted as err:
            notes.append(str(err))
            budget_ok = False
    return out, list(dict.fromkeys(notes))


def log_rows(snap: dict[str, dict], upcoming: pd.DataFrame) -> list[dict]:
    """Rows for ingest.lines.log_pull (pre_tip from the scheduled tip time)."""
    now = pd.Timestamp.now(tz="UTC")
    rows = []
    for _, g in upcoming.iterrows():
        r = snap.get(g["game_id"], {})
        if r.get("p_home") is None and r.get("total") is None:
            continue
        tip = pd.Timestamp(g["tip_utc"]) if g.get("tip_utc") else None
        if tip is not None and tip.tzinfo is None:
            tip = tip.tz_localize("UTC")
        rows.append({"game_id": g["game_id"], "p_home": r.get("p_home"), "home_spread": r.get("home_spread"),
                     "total": r.get("total"), "pre_tip": bool(tip is None or now < tip), "source": r.get("p_source", "live")})
    return rows


def as_columns(snap: dict[str, dict]) -> pd.DataFrame:
    """game_id, p_mkt, mkt_total, mkt_spread for v2.attach_market."""
    return pd.DataFrame([{"game_id": gid, "p_mkt": r.get("p_home"), "mkt_total": r.get("total"),
                          "mkt_spread": r.get("home_spread"), "mkt_source": "live"} for gid, r in snap.items()],
                        columns=["game_id", "p_mkt", "mkt_total", "mkt_spread", "mkt_source"]).astype(
        {"p_mkt": float, "mkt_total": float, "mkt_spread": float})
