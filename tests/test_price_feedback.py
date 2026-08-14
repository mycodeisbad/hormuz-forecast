"""Tests for validation/price_feedback.py — Module 2 part B (M2b, specs/06 §2
Module 2): price feedback wired into the four scenario branches, the P_mkt
scenario dimension, the quantity-space headline, and the CPC/Kazakhstan
scenario overlay.
"""

from __future__ import annotations

import pytest

from src.model import SCENARIO_BRANCHES, apply_cpc_disruption_overlay
from validation.price_feedback import (
    NON_ESCAPING_BRANCHES,
    P_MKT_SCENARIOS,
    _prepared_params,
    assert_rate_limited_for_non_escaping_branches,
    branch_x_pmkt_table,
    cpc_overlay_row,
    escape_feedback_delta,
)


def test_p_mkt_scenarios_cover_flat_hold_through_guard_ceiling() -> None:
    assert P_MKT_SCENARIOS["flat_hold"] == pytest.approx(97.0)
    assert P_MKT_SCENARIOS["guard_ceiling"] == pytest.approx(222.0)
    assert P_MKT_SCENARIOS["flat_hold"] < P_MKT_SCENARIOS["elevated"] < P_MKT_SCENARIOS["extreme"] < P_MKT_SCENARIOS["guard_ceiling"]


def test_non_escaping_branches_are_the_three_non_d_branches() -> None:
    assert set(NON_ESCAPING_BRANCHES) == set(SCENARIO_BRANCHES) - {"full_de_escalation"}


# --- Rate-limited invariance across all P_mkt scenarios (item 4/8) ---


def test_rate_limited_invariance_across_all_p_mkt_scenarios() -> None:
    """G_resid > R_available every day, every P_mkt scenario (including the
    $222 guard ceiling), for branches a/b/c — no P_mkt scenario in or beyond
    historical experience exits the rate-limited regime."""
    rows, _ = branch_x_pmkt_table()
    assert_rate_limited_for_non_escaping_branches(rows)  # must not raise
    for row in rows:
        if row.branch in NON_ESCAPING_BRANCHES:
            assert row.rate_limited_every_day is True, (row.branch, row.p_mkt_scenario)


def test_delta_d_price_steady_state_matches_derived_expectation() -> None:
    """Derived, not hardcoded: at flat_hold ($97), steady-state delta_D_price
    should be small relative to the ~9 mb/d gap (~0.57 mb/d per the module
    docstring's expectation); at guard_ceiling ($222), still small (~1.79
    mb/d) — confirming no scenario in this dimension escapes the rate-limited
    regime through the price channel alone. UPDATED 2026-08-13 (P0
    adjudication, $72 -> $66.60, CLAUDE.md citation rule): both figures
    shifted upward from the prior ~0.45/~1.7 — a lower P0 widens the
    P_mkt/P0 ratio for any given P_mkt, raising the isoelastic demand-
    destruction target at every price level."""
    rows, _ = branch_x_pmkt_table()
    baseline_rows = {r.p_mkt_scenario: r for r in rows if r.branch == "crisis2_baseline"}
    assert baseline_rows["flat_hold"].delta_D_price_steady_state == pytest.approx(0.57, abs=0.05)
    assert baseline_rows["guard_ceiling"].delta_D_price_steady_state == pytest.approx(1.79, abs=0.1)
    # Monotone across the scenario dimension.
    steady_states = [baseline_rows[name].delta_D_price_steady_state for name in P_MKT_SCENARIOS]
    assert steady_states == sorted(steady_states)


# --- CPC overlay: loads through the guard, raises the gap by the expected amount ---


def test_cpc_overlay_does_not_edit_p_und_baseline() -> None:
    _, params, _, _ = _prepared_params()
    overlaid = apply_cpc_disruption_overlay(params)
    assert overlaid["P_und"] == pytest.approx(params["P_und"] - params["cpc_disruption_p_und_reduction_mbd"])
    assert params["P_und"] == pytest.approx(84.5)  # baseline untouched by the overlay call itself


def test_cpc_overlay_raises_gap_by_exactly_the_reduction_amount() -> None:
    """S = effective_supply(P_und, ...) is linear in P_und, so reducing P_und
    by cpc_disruption_p_und_reduction_mbd must raise G_raw (and hence the
    gap G_raw - R_available, since R_available is a same-day function of B
    alone, unaffected by this day-0 supply change) by EXACTLY that amount —
    the overlay 'loads through' additively, not through the guard's
    nonlinearity (which only affects P_star/the demand side, not G_raw)."""
    row = cpc_overlay_row()
    _, params, _, _ = _prepared_params()
    assert row.gap_increase == pytest.approx(params["cpc_disruption_p_und_reduction_mbd"], abs=1e-6)


def test_cpc_overlay_row_is_provisional_and_sourced() -> None:
    _, params, _, _ = _prepared_params()
    assert 0.8 <= params["cpc_disruption_p_und_reduction_mbd"] <= 1.4
    assert params["cpc_disruption_p_und_reduction_mbd"] == pytest.approx(1.15)


# --- Feedback delta on branch-d escape (item 5) ---


def test_escape_feedback_delta_shifts_escape_earlier() -> None:
    """Price feedback ON must not shift branch-d's escape LATER (price-driven
    demand destruction only ever helps close the gap, never widens it).

    RE-DERIVED (build C3, specs/06 §10 item 6e — supersedes the C2 INTERIM
    note): with the arrival-lag fix on coupled production/FS (the 'day-10
    bug') and the sustained-escape redefinition, branch-d's central-cell
    escape is now arrival-driven (day 97 feedback OFF, day 94 ON — both
    shortly after first arrival, day 90) rather than an early FS-drain
    artifact. A small, genuine, non-zero shift (-3 days) reappears now that
    there is real gap left at the escape boundary for price-driven demand
    destruction to close. Kept as a `<= 0` bound (never DELAY escape) rather
    than a pinned exact shift, since the sensitivity bands (params.yaml
    escape_date_band_*) are what carries the citable magnitude."""
    delta = escape_feedback_delta()
    assert delta.escape_day_off is not None
    assert delta.escape_day_on is not None
    assert delta.shift_days is not None
    assert delta.shift_days <= 0, "feedback ON must not delay escape"


# --- Determinism ---


def test_branch_x_pmkt_table_is_deterministic() -> None:
    rows1, _ = branch_x_pmkt_table()
    rows2, _ = branch_x_pmkt_table()
    key = lambda r: (r.branch, r.p_mkt_scenario, tuple(sorted(r.delta_D_price_by_day.items())), r.delta_D_price_steady_state)
    assert [key(r) for r in rows1] == [key(r) for r in rows2]


def test_cpc_overlay_row_is_deterministic() -> None:
    r1 = cpc_overlay_row()
    r2 = cpc_overlay_row()
    assert r1 == r2


def test_escape_feedback_delta_is_deterministic() -> None:
    d1 = escape_feedback_delta()
    d2 = escape_feedback_delta()
    assert d1 == d2
