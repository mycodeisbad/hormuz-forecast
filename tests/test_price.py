"""Tests for src.price — R2 (market price), R3 (price-elastic demand
destruction), R7 (solved rationing-avoidance price), and the race verdict.
"""

import pytest

from src.price import (
    compute_p_mkt,
    mispricing_shortfall,
    p_mkt_exogenous,
    p_mkt_fundamentals,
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
