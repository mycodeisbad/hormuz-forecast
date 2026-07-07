"""The price block (R2, R3, R7) — market price input, price-elastic demand
destruction, and the solved rationing-avoidance price.

Implements specs/hormuz-rationing-race-spec.md § R2, R3, R7 and the race
verdict. Shares eps_h with src/rationing.py's R5/R6 by design.
"""

from __future__ import annotations

import math

P_MKT_MODES = {"sanguine", "converge", "fundamentals", "exogenous", "eia_steo", "futures_implied"}


def p_mkt_sanguine(P0: float) -> float:
    """R2 'sanguine': market price held near P0 — normalization narrative,
    underreacts to physical scarcity. The mispricing scenario."""
    return P0


def p_mkt_fundamentals(P_star_t: float) -> float:
    """R2 'fundamentals': price always clears — P_mkt = P_star. Upper-bound
    benchmark; by construction this mode produces zero physical rationing."""
    return P_star_t


def p_mkt_converge(P_mkt_prev: float, P_star_t: float, converge_lag: float) -> float:
    """R2 'converge': market eventually wakes — P_mkt rises toward the
    current P_star with a lag (linear-approach toward the target each step)."""
    if converge_lag <= 0:
        return P_star_t
    return P_mkt_prev + (P_star_t - P_mkt_prev) / converge_lag


def p_mkt_exogenous(t: int, series: dict[int, float]) -> float:
    """R2 'exogenous': read P_mkt(t) from a supplied series (observed or
    futures-implied data, for later use)."""
    try:
        return series[t]
    except KeyError as exc:
        raise ValueError(f"No exogenous P_mkt value supplied for t={t}") from exc


def p_mkt_eia_steo(t: float, anchors: list[tuple[float, float]]) -> float:
    """R2 'eia_steo': piecewise-linear interpolation of the EIA June 2026
    STEO Brent price path (anchors supplied from params.yaml — see
    eia_anchor_day_*/eia_anchor_price_*). Clamped flat before the first
    anchor and after the last.

    `anchors` must be sorted ascending by day and have at least 2 points.
    """
    if len(anchors) < 2:
        raise ValueError("eia_steo P_mkt mode requires at least 2 anchor points")

    if t <= anchors[0][0]:
        return anchors[0][1]
    if t >= anchors[-1][0]:
        return anchors[-1][1]

    for (day_a, price_a), (day_b, price_b) in zip(anchors, anchors[1:]):
        if day_a <= t <= day_b:
            if day_b == day_a:
                return price_b
            frac = (t - day_a) / (day_b - day_a)
            return price_a + (price_b - price_a) * frac

    raise AssertionError("unreachable: t bracketed by clamps above")  # pragma: no cover


def compute_p_mkt(
    mode: str,
    t: int,
    P0: float,
    P_star_t: float,
    P_mkt_prev: float,
    converge_lag: float,
    exogenous_series: dict[int, float] | None = None,
    eia_anchors: list[tuple[float, float]] | None = None,
    futures_anchors: list[tuple[float, float]] | None = None,
) -> float:
    """R2 dispatcher: P_mkt(t) is supplied, never solved. `mode` is the
    pluggable selector (set via config.yaml's p_mkt_mode).

    'futures_implied': piecewise-linear through the observed Brent front-month
    price path (sourced from params.yaml futures_anchor_day_*/price_*).
    Mechanically identical to 'eia_steo' but driven by the actual futures
    market quotes rather than the EIA's institutional forecast — an
    independent market-expectation track for the timing-mispricing analysis.
    """
    if mode == "sanguine":
        return p_mkt_sanguine(P0)
    if mode == "converge":
        return p_mkt_converge(P_mkt_prev, P_star_t, converge_lag)
    if mode == "fundamentals":
        return p_mkt_fundamentals(P_star_t)
    if mode == "exogenous":
        if exogenous_series is None:
            raise ValueError("'exogenous' P_mkt mode requires an exogenous_series")
        return p_mkt_exogenous(t, exogenous_series)
    if mode == "eia_steo":
        if eia_anchors is None:
            raise ValueError("'eia_steo' P_mkt mode requires eia_anchors")
        return p_mkt_eia_steo(float(t), eia_anchors)
    if mode == "futures_implied":
        if futures_anchors is None:
            raise ValueError("'futures_implied' P_mkt mode requires futures_anchors")
        return p_mkt_eia_steo(float(t), futures_anchors)
    raise ValueError(f"Unknown P_mkt mode: {mode!r} (expected one of {sorted(P_MKT_MODES)})")


def price_elastic_demand_target(P_mkt: float, P0: float, D_base: float, eps_h: float) -> float:
    """R3 target: ΔD_price_target = D_base * eps_h * (P_mkt - P0) / P0.

    Clamped to [0, D_base]: price only ever destroys demand (a price drop
    below P0 does not create negative destruction / added demand in this
    MVP), and destruction cannot exceed total baseline demand.
    """
    if P0 <= 0:
        raise ValueError("P0 must be positive")
    raw = D_base * eps_h * (P_mkt - P0) / P0
    return min(max(raw, 0.0), D_base)


def price_elastic_demand_destruction(
    delta_D_prev: float,
    P_mkt: float,
    P0: float,
    D_base: float,
    eps_h: float,
    lag_demand: float,
    lag_form: str = "linear",
) -> float:
    """R3: ΔD_price(t) adjusts toward its target with a lag.

    `lag_form` selects the response form (mandatory robustness check):
      - "linear" (default): linear-approach, ΔD(t) = ΔD(t-1) + (target-ΔD(t-1))/lag_demand.
      - "exponential": exponential smoothing with an equivalent e-folding
        time of lag_demand days (alpha = 1 - exp(-1/lag_demand)).
    """
    target = price_elastic_demand_target(P_mkt, P0, D_base, eps_h)

    if lag_demand <= 0:
        new_delta_D = target
    elif lag_form == "linear":
        new_delta_D = delta_D_prev + (target - delta_D_prev) / lag_demand
    elif lag_form == "exponential":
        alpha = 1.0 - math.exp(-1.0 / lag_demand)
        new_delta_D = delta_D_prev + alpha * (target - delta_D_prev)
    else:
        raise ValueError(f"Unknown lag_demand response form: {lag_form!r}")

    return min(max(new_delta_D, 0.0), D_base)


def solve_P_star(G_raw: float, R_available: float, D_base: float, eps_h: float, P0: float) -> float:
    """R7: solve for the rationing-avoidance price.

    P_star = P0 * (1 + (G_raw - R_available) / (D_base * eps_h)).
    G_raw is the gap BEFORE price-driven demand destruction (demand at P0
    minus supply). Guards against eps_h <= 0 (division by zero / sign flip)
    and non-positive D_base or P0.
    """
    if eps_h <= 0:
        raise ValueError(f"eps_h must be positive to solve P_star, got {eps_h!r}")
    if D_base <= 0:
        raise ValueError(f"D_base must be positive to solve P_star, got {D_base!r}")
    if P0 <= 0:
        raise ValueError(f"P0 must be positive to solve P_star, got {P0!r}")
    return P0 * (1.0 + (G_raw - R_available) / (D_base * eps_h))


def p_star_out_of_valid_range(P_star: float, P0: float, ceiling: float = 150.0, multiple: float = 2.0) -> bool:
    """True when P_star has left the linear-elasticity model's valid range.

    Triggers when P_star > ceiling (default $150) OR P_star > multiple * P0
    (default 2×). Both conditions reflect the same physical fact: the gap
    required more demand destruction than the linear-elasticity formula can
    deliver at any finite price within its valid operating region.

    When this flag is True, P_star is an ORDINAL signal of price/physical
    decoupling — not a cardinal price forecast, not a market price, not a
    target level.

    PROHIBITED downstream uses when this flag is True:
      - Do NOT average P_star and present the result as $/bbl.
      - Do NOT cite the shortfall (P_star − P_mkt) as a "required price move."
      - Do NOT include out-of-range P_star values in price-level tables or
        Monte-Carlo outputs alongside in-range price estimates.

    PERMITTED downstream uses:
      - Count the fraction of steps where P_star > P_mkt (direction signal).
      - Note that the flag fired as evidence of price/physical decoupling.
      - Report "P_star exceeded the valid range on N of 92 Q3 days" — that
        statement is valid; "the required price was $X" is not.

    Note: all Q3 steps fire this flag at central and low-band eps_h (P_star
    ≫ 2× P0 = $144). The large magnitude is a consequence of the price-alone
    path never being taken — the gap was cleared administratively. See
    MODEL_CARD.md finding #2 for the full interpretation.
    """
    return P_star > ceiling or P_star > multiple * P0


def mispricing_shortfall(P_star: float, P_mkt: float) -> float:
    """How far below the physically-required price the market sits (0 if
    the market is at or above P_star)."""
    return max(P_star - P_mkt, 0.0)


def rationing_avoided(P_mkt: float, P_star: float) -> bool:
    """The race verdict: does the market price clear the gap in time?"""
    return P_mkt >= P_star
