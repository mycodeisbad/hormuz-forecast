"""The price block (R2, R3, R7) — market price input, price-elastic demand
destruction, and the solved rationing-avoidance price.

Implements specs/hormuz-rationing-race-spec.md § R2, R3, R7 and the race
verdict. Shares eps_h with src/rationing.py's R5/R6 by design.
"""

from __future__ import annotations

import math

P_MKT_MODES = {"sanguine", "fundamentals", "exogenous", "futures_implied"}

# TOMBSTONE (2026-07-24): p_mkt_eia_steo (R2 'eia_steo' mode) and p_mkt_converge (R2
# 'converge' mode) CUT per specs/06-us-crisis2-architecture.md §4 (cut list) and
# §9 Decisions D2 (eia_steo: dormant-mode-pointing-at-void-anchors footgun) — 'converge'
# depended on the never-sourced P_mkt_converge_lag param, also cut. compute_p_mkt's
# dispatcher below now raises ValueError for either mode name, which is the intended
# fail-loud behavior (belt-and-suspenders with the config load-time validation guard,
# src/io.py). Both functions preserved at git tag v1.0-benign-wrap.
#
# CONFLICT FLAGGED (2026-07-24), per CLAUDE.md "if code must deviate, stop and flag the
# conflict instead of deviating silently": specs/06 §4 also lists the 'sanguine' P_mkt
# mode (p_mkt_sanguine below) as CUT, with the rationale that holding P_mkt at P0 is an
# "actively misleading" scenario narrative for crisis-2.0 reporting. That rationale is
# sound for SCENARIO use, but p_mkt_sanguine also functions as load-bearing TEST
# INFRASTRUCTURE: ~15 tests in tests/test_model.py use p_mkt_mode="sanguine" purely to
# hold P_mkt constant at P0 while isolating an unrelated supply-side mechanism (China
# decomposition, IEA depleting, hidden supply) from price-path assumptions — deleting it
# would silently gut mechanism test coverage, not just remove a scenario mode. NOT deleted
# here; flagging for a human decision (e.g. keep it for tests only, and have the config
# validation guard separately block scenario=crisis2 combined with p_mkt_mode=sanguine as
# a REPORTING safeguard, decoupling "usable in tests" from "usable as a reported scenario
# price path"). This conflict was not present in the original spec author's assessment.


def p_mkt_sanguine(P0: float) -> float:
    """R2 'sanguine': market price held near P0 — normalization narrative,
    underreacts to physical scarcity. The mispricing scenario.

    NOT CUT despite specs/06 §4 listing it as CUT — see the CONFLICT FLAGGED
    comment above P_MKT_MODES. Also used as general-purpose test infrastructure
    (a deterministic P_mkt=P0 stub) throughout tests/test_model.py.
    """
    return P0


def p_mkt_fundamentals(P_star_t: float) -> float:
    """R2 'fundamentals': price always clears — P_mkt = P_star. Upper-bound
    benchmark; by construction this mode produces zero physical rationing."""
    return P_star_t


def p_mkt_exogenous(t: int, series: dict[int, float]) -> float:
    """R2 'exogenous': read P_mkt(t) from a supplied series (observed or
    futures-implied data, for later use)."""
    try:
        return series[t]
    except KeyError as exc:
        raise ValueError(f"No exogenous P_mkt value supplied for t={t}") from exc


def _piecewise_linear_price_path(t: float, anchors: list[tuple[float, float]]) -> float:
    """Piecewise-linear interpolation through (day, price) anchor points.

    Clamped flat before the first anchor and after the last. `anchors` must
    be sorted ascending by day and have at least 2 points.

    RENAMED (2026-07-24) from the former p_mkt_eia_steo — this is a generic
    interpolation helper, not eia_steo-specific; the 'eia_steo' P_mkt MODE
    that used to be its sole caller is CUT (see the TOMBSTONE comment above
    P_MKT_MODES), but 'futures_implied' still needs this exact interpolation
    logic and is NOT cut (specs/06 §2 Module 2: "futures_implied remains the
    live mode"). Splitting the helper from the mode it originally served
    avoids re-deleting load-bearing code a second time.
    """
    if len(anchors) < 2:
        raise ValueError("price-path interpolation requires at least 2 anchor points")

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
    price path (sourced from params.yaml futures_anchor_day_*/price_*) — an
    independent market-expectation track for the timing-mispricing analysis.

    `converge_lag` and `eia_anchors` are now VESTIGIAL parameters (2026-07-24):
    the only modes that consumed them ('converge', 'eia_steo') are CUT per
    specs/06-us-crisis2-architecture.md §4. Left in the signature rather than
    removed, to avoid churning src/model.py's call site for a build step
    scoped to params/config/guards (specs/06 §8 step 1) — a future Module 2
    build pass (§8 step 5) is the natural point to clean up the signature.
    """
    if mode == "sanguine":
        return p_mkt_sanguine(P0)
    if mode == "fundamentals":
        return p_mkt_fundamentals(P_star_t)
    if mode == "exogenous":
        if exogenous_series is None:
            raise ValueError("'exogenous' P_mkt mode requires an exogenous_series")
        return p_mkt_exogenous(t, exogenous_series)
    if mode == "futures_implied":
        if futures_anchors is None:
            raise ValueError("'futures_implied' P_mkt mode requires futures_anchors")
        return _piecewise_linear_price_path(float(t), futures_anchors)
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
