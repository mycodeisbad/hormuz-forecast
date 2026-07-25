"""Tests for src.price — R2 (market price), R3 (price-elastic demand
destruction), R7 (solved rationing-avoidance price), and the race verdict.
"""

import pytest

from src.price import (
    compute_p_mkt,
    gap_price_clearable,
    implied_demand_destruction_frac,
    mispricing_shortfall,
    p_mkt_exogenous,
    p_mkt_fundamentals,
    p_star_tag,
    price_elastic_demand_destruction,
    price_elastic_demand_target,
    rationing_avoided,
    solve_P_star,
)
from tests.conftest import sanguine_series


# --- R2: P_mkt modes ---
# TOMBSTONE (2026-07-24): test_p_mkt_converge_moves_toward_p_star removed — p_mkt_converge
# and the 'converge' mode CUT per specs/06-us-crisis2-architecture.md §4 (cut list) / §9
# Decisions D2. Preserved at git tag v1.0-benign-wrap.
#
# TOMBSTONE (2026-07-24): test_p_mkt_sanguine_holds_at_p0 removed — the CONFLICT FLAGGED
# note previously here is RESOLVED: p_mkt_sanguine is DEMOTED to test-only infrastructure
# (tests/conftest.py:sanguine_series, exercised below via test_sanguine_series_fixture),
# not a production src.price function anymore. Preserved at git tag v1.0-benign-wrap.


def test_sanguine_series_fixture() -> None:
    """The demoted test fixture (tests/conftest.py) must reproduce the former
    p_mkt_sanguine behavior: P_mkt(t) = P0 for every t in [0, T_cal]."""
    series = sanguine_series(72.0, 5)
    assert series == {0: 72.0, 1: 72.0, 2: 72.0, 3: 72.0, 4: 72.0, 5: 72.0}


def test_p_mkt_fundamentals_equals_p_star() -> None:
    assert p_mkt_fundamentals(150.0) == 150.0


def test_p_mkt_exogenous_looks_up_series() -> None:
    series = {0: 80.0, 1: 82.0}
    assert p_mkt_exogenous(1, series) == 82.0
    with pytest.raises(ValueError):
        p_mkt_exogenous(5, series)


def test_compute_p_mkt_dispatches_surviving_modes() -> None:
    assert compute_p_mkt("fundamentals", 0, 72.0, 150.0, 72.0, 60.0) == 150.0
    assert compute_p_mkt("exogenous", 0, 72.0, 150.0, 72.0, 60.0, {0: 90.0}) == 90.0
    assert compute_p_mkt(
        "futures_implied", 0, 72.0, 150.0, 72.0, 60.0,
        futures_anchors=[(0.0, 72.0), (10.0, 90.0)],
    ) == 72.0
    # The demoted sanguine behavior, reproduced via 'exogenous' + sanguine_series:
    series = sanguine_series(72.0, 10)
    assert compute_p_mkt("exogenous", 0, 72.0, 150.0, 72.0, 60.0, series) == 72.0
    with pytest.raises(ValueError):
        compute_p_mkt("not-a-mode", 0, 72.0, 150.0, 72.0, 60.0)


def test_compute_p_mkt_rejects_cut_modes() -> None:
    """'eia_steo', 'converge', and 'sanguine' are CUT (specs/06 §4 / §9 Decisions D2) —
    the dispatcher must fail loudly, not silently no-op or fall through."""
    for cut_mode in ("eia_steo", "converge", "sanguine"):
        with pytest.raises(ValueError):
            compute_p_mkt(cut_mode, 0, 72.0, 150.0, 72.0, 60.0)


# --- R3: price-elastic demand destruction ---


def test_price_elastic_demand_target_zero_at_p0() -> None:
    assert price_elastic_demand_target(P_mkt=72.0, P0=72.0, D_base=102.5, eps_h=0.05) == 0.0


def test_price_elastic_demand_target_positive_above_p0() -> None:
    target = price_elastic_demand_target(P_mkt=144.0, P0=72.0, D_base=102.5, eps_h=0.05)
    assert target == pytest.approx(102.5 * 0.05 * 1.0)


def test_price_elastic_demand_target_clamped_nonnegative_below_p0() -> None:
    """A price drop below P0 must not produce negative destruction (added
    demand) in this MVP — clamped at 0."""
    target = price_elastic_demand_target(P_mkt=50.0, P0=72.0, D_base=102.5, eps_h=0.05)
    assert target == 0.0


def test_price_elastic_demand_target_clamped_at_d_base() -> None:
    """Destruction cannot exceed total baseline demand."""
    target = price_elastic_demand_target(P_mkt=10_000.0, P0=72.0, D_base=102.5, eps_h=0.05)
    assert target == pytest.approx(102.5)


def test_delta_d_price_bounded(params_eps_h=0.05) -> None:
    """ΔD_price(t) stays within [0, D_base] regardless of lag form."""
    for lag_form in ("linear", "exponential"):
        delta_D = 0.0
        for _ in range(50):
            delta_D = price_elastic_demand_destruction(
                delta_D, P_mkt=500.0, P0=72.0, D_base=102.5, eps_h=params_eps_h,
                lag_demand=30.0, lag_form=lag_form,
            )
            assert 0.0 <= delta_D <= 102.5, f"lag_form={lag_form}: ΔD_price out of bounds: {delta_D}"


def test_delta_d_price_approaches_target_over_time() -> None:
    """Repeated steps at a constant P_mkt should converge delta_D toward its
    target under either lag form."""
    target = price_elastic_demand_target(P_mkt=144.0, P0=72.0, D_base=102.5, eps_h=0.05)
    for lag_form in ("linear", "exponential"):
        delta_D = 0.0
        for _ in range(500):
            delta_D = price_elastic_demand_destruction(
                delta_D, P_mkt=144.0, P0=72.0, D_base=102.5, eps_h=0.05,
                lag_demand=30.0, lag_form=lag_form,
            )
        assert delta_D == pytest.approx(target, rel=1e-3), f"lag_form={lag_form} did not converge"


def test_delta_d_price_unknown_lag_form_raises() -> None:
    with pytest.raises(ValueError):
        price_elastic_demand_destruction(0.0, 144.0, 72.0, 102.5, 0.05, 30.0, lag_form="quadratic")


# --- R7: solve_P_star ---


def test_solve_p_star_at_p0_when_gap_matches_available() -> None:
    """When the gap exactly equals what inventory can deliver, no price
    move is required — P_star == P0."""
    P_star = solve_P_star(G_raw=5.0, R_available=5.0, D_base=102.5, eps_h=0.05, P0=72.0)
    assert P_star == pytest.approx(72.0)


def test_solve_p_star_above_p0_when_gap_exceeds_available() -> None:
    """Spec assertion: P_star >= P0 when gap > deliverable."""
    P_star = solve_P_star(G_raw=10.0, R_available=5.0, D_base=102.5, eps_h=0.05, P0=72.0)
    assert P_star > 72.0


def test_solve_p_star_guards_nonpositive_eps_h() -> None:
    with pytest.raises(ValueError):
        solve_P_star(G_raw=10.0, R_available=5.0, D_base=102.5, eps_h=0.0, P0=72.0)
    with pytest.raises(ValueError):
        solve_P_star(G_raw=10.0, R_available=5.0, D_base=102.5, eps_h=-0.01, P0=72.0)


def test_solve_p_star_guards_nonpositive_d_base_and_p0() -> None:
    with pytest.raises(ValueError):
        solve_P_star(G_raw=10.0, R_available=5.0, D_base=0.0, eps_h=0.05, P0=72.0)
    with pytest.raises(ValueError):
        solve_P_star(G_raw=10.0, R_available=5.0, D_base=102.5, eps_h=0.05, P0=0.0)


# --- race verdict ---


def test_mispricing_shortfall_zero_when_market_at_or_above_p_star() -> None:
    assert mispricing_shortfall(P_star=150.0, P_mkt=150.0) == 0.0
    assert mispricing_shortfall(P_star=150.0, P_mkt=200.0) == 0.0


def test_mispricing_shortfall_positive_when_market_below_p_star() -> None:
    assert mispricing_shortfall(P_star=150.0, P_mkt=80.0) == pytest.approx(70.0)


def test_rationing_avoided_verdict() -> None:
    assert rationing_avoided(P_mkt=150.0, P_star=150.0) is True
    assert rationing_avoided(P_mkt=160.0, P_star=150.0) is True
    assert rationing_avoided(P_mkt=100.0, P_star=150.0) is False


# --- Module 2: isoelastic form + dual guard (specs/06 §2 Module 2, §9 D3) ---

P0 = 72.0
D_BASE = 102.5
EPS_H = 0.015
MAX_FRAC = 0.05
P_STAR_CEILING = 222.0


def test_isoelastic_matches_linear_slope_at_p0() -> None:
    """The isoelastic and linear demand-destruction forms must be locally
    identical at P0 — same eps_h, same slope, by construction (specs/06 §2
    Module 2 eps_h mapping convention). Checked via a tiny symmetric bump
    around P0, since both forms are exactly 0 at P0 itself."""
    bump = 1e-3
    linear_up = price_elastic_demand_target(P0 + bump, P0, D_BASE, EPS_H, form="linear")
    iso_up = price_elastic_demand_target(P0 + bump, P0, D_BASE, EPS_H, form="isoelastic")
    assert linear_up == pytest.approx(iso_up, rel=1e-3)


def test_isoelastic_diverges_from_linear_at_high_price() -> None:
    """Deliberately divergent at high prices, by design (specs/06 §2 Module 2
    'form change') — isoelastic saturates toward D_base; linear does not."""
    linear_far = price_elastic_demand_target(10_000.0, P0, D_BASE, EPS_H, form="linear")
    iso_far = price_elastic_demand_target(10_000.0, P0, D_BASE, EPS_H, form="isoelastic")
    assert linear_far == pytest.approx(D_BASE)  # clamped ceiling reached, unbounded by construction
    assert iso_far < linear_far  # isoelastic saturates well below D_base at the same price
    assert 0.0 < iso_far < D_BASE


def test_price_elastic_demand_target_unknown_form_raises() -> None:
    with pytest.raises(ValueError):
        price_elastic_demand_target(100.0, P0, D_BASE, EPS_H, form="quadratic")


def test_solve_p_star_isoelastic_at_p0_when_gap_matches_available() -> None:
    P_star = solve_P_star(G_raw=5.0, R_available=5.0, D_base=D_BASE, eps_h=EPS_H, P0=P0, form="isoelastic")
    assert P_star == pytest.approx(P0)


def test_solve_p_star_isoelastic_round_trips_through_demand_target() -> None:
    """P_star's isoelastic inversion must round-trip: plugging P_star back
    into the isoelastic demand-destruction target must reproduce the gap
    fraction f exactly (this is the algebraic identity the dual guard's
    condition (i) relies on)."""
    G_raw, R_available = 20.0, 12.0
    f = (G_raw - R_available) / D_BASE
    P_star = solve_P_star(G_raw=G_raw, R_available=R_available, D_base=D_BASE, eps_h=EPS_H, P0=P0, form="isoelastic")
    implied = price_elastic_demand_target(P_star, P0, D_BASE, EPS_H, form="isoelastic")
    assert implied == pytest.approx(f * D_BASE, rel=1e-6)


def test_solve_p_star_isoelastic_returns_inf_when_f_at_or_above_one() -> None:
    """f = (G_raw - R_available)/D_base >= 1 means destroying all baseline
    demand still wouldn't close the gap — undefined in real terms, flagged
    as +inf (always ordinal via p_star_tag, never a finite $/bbl figure)."""
    P_star = solve_P_star(G_raw=D_BASE, R_available=0.0, D_base=D_BASE, eps_h=EPS_H, P0=P0, form="isoelastic")
    assert P_star == float("inf")


def test_solve_p_star_unknown_form_raises() -> None:
    with pytest.raises(ValueError):
        solve_P_star(G_raw=10.0, R_available=5.0, D_base=D_BASE, eps_h=EPS_H, P0=P0, form="quadratic")


def test_dual_guard_condition_ii_binds_before_condition_i() -> None:
    """Derived from the sourced params (specs/06 §9 D3): at eps_h in
    [0.008, 0.025], the f-terms cardinal ceiling implied by condition (ii)
    (P_star <= 222) is far below condition (i)'s 5% threshold — condition
    (ii) always binds first."""
    for eps_h in (0.008, 0.015, 0.025):
        f_max = 1.0 - (P_STAR_CEILING / P0) ** (-eps_h)
        assert f_max < MAX_FRAC, f"eps_h={eps_h}: f_max={f_max} not below MAX_FRAC={MAX_FRAC}"
    # central eps_h: f_max ~1.7%, band top (eps_h=0.025): ~2.8%, both < 5%.
    f_max_central = 1.0 - (P_STAR_CEILING / P0) ** (-0.015)
    assert f_max_central == pytest.approx(0.017, abs=0.002)


def test_p_star_tag_cardinal_inside_both_guards() -> None:
    """A small gap, comfortably inside both guard conditions, must tag cardinal."""
    G_raw, R_available = 6.0, 5.0  # f = 1/102.5 ~ 0.0098, well under either bound
    P_star = solve_P_star(G_raw=G_raw, R_available=R_available, D_base=D_BASE, eps_h=EPS_H, P0=P0, form="isoelastic")
    f = implied_demand_destruction_frac(G_raw, R_available, D_BASE)
    assert p_star_tag(P_star, f, MAX_FRAC, P_STAR_CEILING) == "cardinal"


def test_p_star_tag_ordinal_when_gap_exceeds_guard() -> None:
    """A crisis-2.0-scale gap (~9 mb/d) blows through the guard — must tag
    ordinal, and specifically via condition (ii) since it binds first."""
    G_raw, R_available = 12.0, 10.0  # f ~ 0.0195, > f_max (~0.017) but < MAX_FRAC (0.05)
    P_star = solve_P_star(G_raw=G_raw, R_available=R_available, D_base=D_BASE, eps_h=EPS_H, P0=P0, form="isoelastic")
    f = implied_demand_destruction_frac(G_raw, R_available, D_BASE)
    assert f < MAX_FRAC  # condition (i) alone would NOT flag this
    assert P_star > P_STAR_CEILING  # condition (ii) is what actually fires
    assert p_star_tag(P_star, f, MAX_FRAC, P_STAR_CEILING) == "ordinal"


def test_gap_price_clearable_matches_f_max_boundary() -> None:
    """gap_price_clearable(R_available) must equal exactly the gap whose
    isoelastic P_star sits at the guard ceiling — i.e. tagging that gap
    should land exactly on the cardinal/ordinal boundary."""
    R_available = 90.0
    gap = gap_price_clearable(R_available, D_BASE, P0, EPS_H, P_STAR_CEILING)
    G_raw = gap  # by construction, R_available=90 => G_raw - R_available = f_max*D_base
    P_star = solve_P_star(G_raw=G_raw, R_available=R_available, D_base=D_BASE, eps_h=EPS_H, P0=P0, form="isoelastic")
    assert P_star == pytest.approx(P_STAR_CEILING, rel=1e-6)


# --- M2b: isoelastic demand-destruction monotonicity, bounded by the guard's f_max ---


def test_isoelastic_demand_target_monotone_in_p_mkt_level() -> None:
    """price_elastic_demand_target (isoelastic form) must be non-decreasing
    in P_mkt — a higher sustained price destroys at least as much demand."""
    levels = [72.0, 97.0, 120.0, 150.0, 222.0, 300.0]
    targets = [
        price_elastic_demand_target(level, P0, D_BASE, EPS_H, form="isoelastic")
        for level in levels
    ]
    assert targets == sorted(targets)


def test_isoelastic_demand_target_bounded_by_guard_f_max_at_ceiling_price() -> None:
    """At P_mkt == the guard's own price ceiling (p_star_historical_max_real),
    the isoelastic demand-destruction target must equal f_max * D_base exactly
    (the algebraic identity gap_price_clearable relies on) — and every price
    AT OR BELOW that ceiling must destroy no more than that amount."""
    f_max = 1.0 - (P_STAR_CEILING / P0) ** (-EPS_H)
    target_at_ceiling = price_elastic_demand_target(P_STAR_CEILING, P0, D_BASE, EPS_H, form="isoelastic")
    assert target_at_ceiling == pytest.approx(f_max * D_BASE, rel=1e-6)

    for level in (72.0, 97.0, 120.0, 150.0, P_STAR_CEILING):
        target = price_elastic_demand_target(level, P0, D_BASE, EPS_H, form="isoelastic")
        assert target <= target_at_ceiling + 1e-9
