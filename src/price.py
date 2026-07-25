"""The price block (R2, R3, R7) — market price input, price-elastic demand
destruction, and the solved rationing-avoidance price.

Implements specs/hormuz-rationing-race-spec.md § R2, R3, R7 and the race
verdict. Shares eps_h with src/rationing.py's R5/R6 by design.
"""

from __future__ import annotations

import math

P_MKT_MODES = {"fundamentals", "exogenous", "futures_implied"}

# TOMBSTONE (2026-07-24): p_mkt_eia_steo (R2 'eia_steo' mode) and p_mkt_converge (R2
# 'converge' mode) CUT per specs/06-us-crisis2-architecture.md §4 (cut list) and
# §9 Decisions D2 (eia_steo: dormant-mode-pointing-at-void-anchors footgun) — 'converge'
# depended on the never-sourced P_mkt_converge_lag param, also cut. compute_p_mkt's
# dispatcher below now raises ValueError for either mode name, which is the intended
# fail-loud behavior (belt-and-suspenders with the config load-time validation guard,
# src/io.py). Both functions preserved at git tag v1.0-benign-wrap.
#
# TOMBSTONE (2026-07-24) — CONFLICT RESOLVED: p_mkt_sanguine (R2 'sanguine' mode) is now
# DEMOTED, not merely flagged. The 2026-07-24 CONFLICT FLAGGED note (previously here)
# identified that specs/06 §4 lists 'sanguine' as CUT, but the function was also
# load-bearing TEST INFRASTRUCTURE for ~15 mechanism tests. Resolution: the production
# mode is removed from P_MKT_MODES and this file entirely (per the original CUT
# rationale — holding P_mkt flat at P0 is an actively misleading scenario narrative for
# crisis-2.0 reporting); the deterministic P_mkt=P0 behavior itself is retained as
# test-only infrastructure in tests/conftest.py:sanguine_series(), consumed via the
# surviving 'exogenous' mode (a supplied series) rather than a reintroduced mode name.
# compute_p_mkt's dispatcher now raises ValueError for mode='sanguine' like any other CUT
# mode. Full function preserved at git tag v1.0-benign-wrap.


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
    # TOMBSTONE (2026-07-24): the "sanguine" dispatch branch here is CUT along with the
    # mode itself — see the p_mkt_sanguine tombstone above. Its deterministic P_mkt=P0
    # behavior lives on ONLY as tests/conftest.py:sanguine_series, fed through 'exogenous'.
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


def price_elastic_demand_target(
    P_mkt: float, P0: float, D_base: float, eps_h: float, form: str = "linear"
) -> float:
    """R3 target demand destruction, in either functional form (specs/06 §2
    Module 2). `eps_h` is shared, unchanged, between both forms — it is
    reinterpreted, not re-derived, as the constant elasticity matched at P0
    (identical local slope at P0 by construction; divergent at high prices).

      - "linear" (default, benign reproduction only):
        ΔD_target = D_base * eps_h * (P_mkt - P0) / P0.
      - "isoelastic" (crisis-2.0 live form):
        ΔD_target = D_base * (1 - (P_mkt/P0)^(-eps_h)) — a bounded percentage
        response that saturates toward D_base rather than growing without limit.

    Clamped to [0, D_base] under both forms: price only ever destroys demand
    (a price drop below P0 does not create negative destruction / added
    demand in this MVP), and destruction cannot exceed total baseline demand.
    """
    if P0 <= 0:
        raise ValueError("P0 must be positive")
    if form == "linear":
        raw = D_base * eps_h * (P_mkt - P0) / P0
    elif form == "isoelastic":
        raw = D_base * (1.0 - (P_mkt / P0) ** (-eps_h))
    else:
        raise ValueError(f"Unknown demand-destruction form: {form!r} (expected 'linear' or 'isoelastic')")
    return min(max(raw, 0.0), D_base)


def price_elastic_demand_destruction(
    delta_D_prev: float,
    P_mkt: float,
    P0: float,
    D_base: float,
    eps_h: float,
    lag_demand: float,
    lag_form: str = "linear",
    form: str = "linear",
) -> float:
    """R3: ΔD_price(t) adjusts toward its target with a lag.

    `lag_form` selects the response form (mandatory robustness check):
      - "linear" (default): linear-approach, ΔD(t) = ΔD(t-1) + (target-ΔD(t-1))/lag_demand.
      - "exponential": exponential smoothing with an equivalent e-folding
        time of lag_demand days (alpha = 1 - exp(-1/lag_demand)).

    `form` selects the demand-destruction functional form fed to
    price_elastic_demand_target (specs/06 §2 Module 2) — "linear" (benign
    reproduction) or "isoelastic" (crisis-2.0 live form). Independent of
    `lag_form`, which governs the time dynamics, not the price-response shape.
    """
    target = price_elastic_demand_target(P_mkt, P0, D_base, eps_h, form=form)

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


def solve_P_star(
    G_raw: float, R_available: float, D_base: float, eps_h: float, P0: float, form: str = "linear"
) -> float:
    """R7: solve for the rationing-avoidance price, inverting whichever
    demand-destruction form (specs/06 §2 Module 2) is selected.

    Let f = (G_raw - R_available) / D_base — the fraction of baseline demand
    that must be destroyed by price alone to close the gap.

      - "linear" (default, benign reproduction only):
        P_star = P0 * (1 + f / eps_h).
      - "isoelastic" (crisis-2.0 live form — inverts price_elastic_demand_target's
        isoelastic form): P_star = P0 * (1 - f)^(-1/eps_h). f >= 1 means the gap
        demands destroying all (or more than) baseline demand — undefined/
        infeasible in real terms, so P_star is returned as +inf, which the
        dual guard (p_star_tag) always flags ordinal-only.

    Guards against eps_h <= 0 (division by zero / sign flip) and non-positive
    D_base or P0, under either form.
    """
    if eps_h <= 0:
        raise ValueError(f"eps_h must be positive to solve P_star, got {eps_h!r}")
    if D_base <= 0:
        raise ValueError(f"D_base must be positive to solve P_star, got {D_base!r}")
    if P0 <= 0:
        raise ValueError(f"P0 must be positive to solve P_star, got {P0!r}")
    if form == "linear":
        return P0 * (1.0 + (G_raw - R_available) / (D_base * eps_h))
    if form == "isoelastic":
        f = (G_raw - R_available) / D_base
        if f >= 1.0:
            return math.inf
        return P0 * (1.0 - f) ** (-1.0 / eps_h)
    raise ValueError(f"Unknown P_star form: {form!r} (expected 'linear' or 'isoelastic')")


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


def implied_demand_destruction_frac(G_raw: float, R_available: float, D_base: float) -> float:
    """f = (G_raw - R_available) / D_base — the fraction of baseline demand
    the isoelastic form's P_star implies destroying by price alone. By
    construction of solve_P_star's isoelastic inversion, this equals the
    isoelastic demand-destruction target evaluated at P_star / D_base
    exactly (specs/06 §2 Module 2 dual guard, condition (i))."""
    return (G_raw - R_available) / D_base


def p_star_tag(
    P_star: float,
    f: float,
    max_historical_demand_destruction_frac: float,
    p_star_historical_max_real: float,
) -> str:
    """Dual guard (specs/06 §2 Module 2, §9 Decisions D3): a cardinal P_star
    claim is permitted only where BOTH hold — f <= max_historical_demand_
    destruction_frac (condition i) AND P_star <= p_star_historical_max_real
    (condition ii). Returns 'cardinal' or 'ordinal'.

    At all eps_h in the sourced band, condition (ii) binds first: the
    f-terms cardinal ceiling implied by condition (ii) alone
    (1 - (p_star_historical_max_real/P0)^(-eps_h), see gap_price_clearable)
    is far below the 5% threshold in condition (i) — condition (i) is a
    backstop, not the binding constraint, under this param set.
    """
    if f > max_historical_demand_destruction_frac:
        return "ordinal"
    if P_star > p_star_historical_max_real:
        return "ordinal"
    return "cardinal"


def gap_price_clearable(
    R_available: float,
    D_base: float,
    P0: float,
    eps_h: float,
    p_star_historical_max_real: float,
) -> float:
    """The largest total gap (mb/d, R_available + price-destroyed demand)
    price could clear while staying inside the dual guard's price-level
    ceiling (condition ii) — the citable cardinal quantity when P_star itself
    is ordinal-only (specs/06 §2 Module 2, item 3).

    f_max is the isoelastic demand-destruction fraction at which P_star
    exactly equals p_star_historical_max_real: f_max = 1 - (ceiling/P0)^(-eps_h).
    """
    f_max = 1.0 - (p_star_historical_max_real / P0) ** (-eps_h)
    return R_available + f_max * D_base


def mispricing_shortfall(P_star: float, P_mkt: float) -> float:
    """How far below the physically-required price the market sits (0 if
    the market is at or above P_star)."""
    return max(P_star - P_mkt, 0.0)


def rationing_avoided(P_mkt: float, P_star: float) -> bool:
    """The race verdict: does the market price clear the gap in time?"""
    return P_mkt >= P_star
