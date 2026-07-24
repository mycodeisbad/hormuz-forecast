"""Tests for src.us_balance — the Module 1a/1b US crude balance
(specs/06-us-crisis2-architecture.md §2), build adjudicated 2026-07-24.

The calibration-gate tests are the load-bearing ones here: they assert the
crude-balance identity closes EXACTLY (to rounding) against the two WPSR
anchor weeks, using only params.yaml-sourced terms — a regression guard
against silent drift (if a future edit changes any sourced input without
updating eia_adjustment_term, these tests catch it).

Note on scope: the original build-1b draft's "export-pull monotone in
signal" test requirement is SUPERSEDED — the 2026-07-24 adjudication cut
the signal-coefficient export-pull channel entirely (contradicted by
Jul-2026 data, see specs/06 §7); exports are exogenous-observed with
persistence, not a function of any signal, so there is no such channel to
test monotonicity against.
"""

from __future__ import annotations

import datetime
from pathlib import Path

import pytest

from src.buffer import load_params
from src.us_balance import (
    GlobalSignal,
    USBalanceStepState,
    WPSRWeekRow,
    run_us_balance,
    weekly_balance_identity_residual,
    weekly_registration_rows,
    wpsr_week_ending,
)

ROOT = Path(__file__).resolve().parent.parent
PARAMS_PATH = ROOT / "params" / "params.yaml"

BALANCE_PARAMS = {
    "us_crude_production_weekly",
    "us_crude_imports_weekly",
    "us_crude_imports_weekly_prior",
    "us_crude_exports_weekly",
    "us_crude_exports_weekly_prior",
    "us_refinery_crude_inputs",
    "spr_draw_week_jul10_mbbl",
    "spr_draw_week_jul17_mbbl",
    "eia_adjustment_term",
    "wpsr_commercial_crude_mbbl",
    "wpsr_commercial_crude_prior_mbbl",
    "wpsr_commercial_crude_prior_prior_mbbl",
}


@pytest.fixture
def params() -> dict[str, float]:
    return load_params(PARAMS_PATH, required=BALANCE_PARAMS)


# --- Calibration gate (task item 3/4): the identity must close EXACTLY ---


def test_calibration_gate_closes_week_ending_jul10(params: dict[str, float]) -> None:
    """Week ending 2026-07-10: delta_C = wpsr_commercial_crude_prior_mbbl -
    wpsr_commercial_crude_prior_prior_mbbl (computed from params, not
    hardcoded); delta_SPR = -spr_draw_week_jul10_mbbl (a draw is a level
    DECREASE). The residual this produces must match the documented
    +0.62 mb/d adjudicated derivation, to 2-decimal rounding."""
    delta_C = params["wpsr_commercial_crude_prior_mbbl"] - params["wpsr_commercial_crude_prior_prior_mbbl"]
    delta_spr = -params["spr_draw_week_jul10_mbbl"]

    residual = weekly_balance_identity_residual(
        production_mbd=params["us_crude_production_weekly"],
        imports_mbd=params["us_crude_imports_weekly_prior"],
        exports_mbd=params["us_crude_exports_weekly_prior"],
        refinery_inputs_mbd=params["us_refinery_crude_inputs"],
        delta_C_mbbl=delta_C,
        delta_spr_mbbl=delta_spr,
    )
    assert round(residual, 2) == pytest.approx(0.62)


def test_calibration_gate_closes_week_ending_jul17(params: dict[str, float]) -> None:
    """Week ending 2026-07-17: same gate, second anchor week. Documented
    adjudicated derivation: +0.41 mb/d."""
    delta_C = params["wpsr_commercial_crude_mbbl"] - params["wpsr_commercial_crude_prior_mbbl"]
    delta_spr = -params["spr_draw_week_jul17_mbbl"]

    residual = weekly_balance_identity_residual(
        production_mbd=params["us_crude_production_weekly"],
        imports_mbd=params["us_crude_imports_weekly"],
        exports_mbd=params["us_crude_exports_weekly"],
        refinery_inputs_mbd=params["us_refinery_crude_inputs"],
        delta_C_mbbl=delta_C,
        delta_spr_mbbl=delta_spr,
    )
    assert round(residual, 2) == pytest.approx(0.41)


def test_calibration_gate_residuals_average_to_eia_adjustment_term(
    params: dict[str, float],
) -> None:
    """eia_adjustment_term's stored value (0.5) must be exactly what it
    claims to be: the rounded average of the two week-specific derived
    residuals — a regression guard so the forward-looking constant can't
    silently drift out of sync with its own documented derivation."""
    delta_C_10 = params["wpsr_commercial_crude_prior_mbbl"] - params["wpsr_commercial_crude_prior_prior_mbbl"]
    r10 = weekly_balance_identity_residual(
        params["us_crude_production_weekly"], params["us_crude_imports_weekly_prior"],
        params["us_crude_exports_weekly_prior"], params["us_refinery_crude_inputs"],
        delta_C_10, -params["spr_draw_week_jul10_mbbl"],
    )
    delta_C_17 = params["wpsr_commercial_crude_mbbl"] - params["wpsr_commercial_crude_prior_mbbl"]
    r17 = weekly_balance_identity_residual(
        params["us_crude_production_weekly"], params["us_crude_imports_weekly"],
        params["us_crude_exports_weekly"], params["us_refinery_crude_inputs"],
        delta_C_17, -params["spr_draw_week_jul17_mbbl"],
    )
    assert round((r10 + r17) / 2.0, 1) == pytest.approx(params["eia_adjustment_term"])


# --- Daily ledger: no negative stocks, ledger conservation ---


def test_no_negative_stocks(params: dict[str, float]) -> None:
    steps = run_us_balance(
        60, 1.0, params["wpsr_commercial_crude_mbbl"],
        production_mbd=params["us_crude_production_weekly"],
        imports_mbd=params["us_crude_imports_weekly"],
        exports_mbd=params["us_crude_exports_weekly"],
        refinery_inputs_mbd=params["us_refinery_crude_inputs"],
        adjustment_mbd=params["eia_adjustment_term"],
    )
    assert all(s.C >= 0.0 for s in steps)


def test_ledger_reflects_spr_draws_in_full(params: dict[str, float]) -> None:
    """The M1a realized SPR draw enters supply IN FULL (no fractional
    transfer hook) — a nonzero spr_realized_draws_mbd series must shift the
    resulting level exactly by its cumulative sum, all else equal."""
    days = 10
    spr_draws = [1.0] * (days + 1)
    with_spr = run_us_balance(
        days, 1.0, 400.0,
        production_mbd=10.0, imports_mbd=5.0, exports_mbd=5.0,
        refinery_inputs_mbd=10.0, adjustment_mbd=0.0,
        spr_realized_draws_mbd=spr_draws,
    )
    without_spr = run_us_balance(
        days, 1.0, 400.0,
        production_mbd=10.0, imports_mbd=5.0, exports_mbd=5.0,
        refinery_inputs_mbd=10.0, adjustment_mbd=0.0,
    )
    for w, wo in zip(with_spr, without_spr):
        assert w.C - wo.C == pytest.approx(1.0 * (w.t + 1))  # full draw, cumulative, dt=1


# --- Module 0 interface stub (fixture-driven only) ---


def test_global_signal_is_a_plain_fixture_contract() -> None:
    fixture_series = [
        GlobalSignal(t=0, G_resid=1.2, price_pressure=0.05),
        GlobalSignal(t=1, G_resid=1.1, price_pressure=0.04),
    ]
    assert fixture_series[0].t == 0
    assert fixture_series[1].G_resid == pytest.approx(1.1)


# --- WPSR week-ending (Friday) boundary alignment ---


def test_wpsr_week_ending_friday_maps_to_itself() -> None:
    friday = datetime.date(2026, 7, 17)
    assert friday.weekday() == 4
    assert wpsr_week_ending(friday) == friday


def test_wpsr_week_ending_saturday_lands_in_following_week() -> None:
    """A draw recorded on a Saturday must land in the NEXT week's report,
    not the one that just closed the prior Friday."""
    saturday = datetime.date(2026, 7, 18)  # day after the Jul 17 Friday anchor
    assert saturday.weekday() == 5
    following_friday = datetime.date(2026, 7, 24)
    assert wpsr_week_ending(saturday) == following_friday


def test_wpsr_week_ending_covers_full_week_span() -> None:
    """Every day Sat..Fri of one reporting week must map to the SAME
    week-ending Friday."""
    week_friday = datetime.date(2026, 7, 17)
    saturday_start = week_friday - datetime.timedelta(days=6)
    for offset in range(7):
        d = saturday_start + datetime.timedelta(days=offset)
        assert wpsr_week_ending(d) == week_friday


# --- Registration-format outputs ---


def test_weekly_registration_rows_format_and_metrics(params: dict[str, float]) -> None:
    week_ending = datetime.date(2026, 7, 17)
    rows = weekly_registration_rows(
        week_ending,
        production=(params["us_crude_production_weekly"], 13.5, 14.0),
        imports=(params["us_crude_imports_weekly"], 5.7, 5.8),
        exports=(params["us_crude_exports_weekly"], 2.5, 5.5),
        refinery_inputs=(params["us_refinery_crude_inputs"], 17.0, 17.2),
        adjustment=(params["eia_adjustment_term"], -1.0, 1.0),
        spr_draw_central_mbbl=params["spr_draw_week_jul17_mbbl"],
        spr_scenario="spr_current_pace",
    )
    assert len(rows) == 3
    assert all(isinstance(r, WPSRWeekRow) for r in rows)
    metrics = {r.metric for r in rows}
    assert metrics == {"commercial_crude_delta_mbbl", "spr_delta_mbbl", "total_us_crude_delta_mbbl"}
    for r in rows:
        assert r.week_ending == week_ending
        assert r.band[0] <= r.central <= r.band[1]

    spr_row = next(r for r in rows if r.metric == "spr_delta_mbbl")
    assert "spr_current_pace" in spr_row.conditioning_scenario
    assert "never graded" in spr_row.conditioning_scenario


def test_total_equals_commercial_plus_spr(params: dict[str, float]) -> None:
    """total_us_crude_delta_mbbl must equal commercial_crude_delta_mbbl +
    spr_delta_mbbl EXACTLY, by construction — this is the contamination-
    robust grading metric's whole reason for existing (specs/06 §1a/§5),
    identical to the real EIA identity WCRSTUS1 = WCESTUS1 + WCSSTUS1."""
    rows = weekly_registration_rows(
        datetime.date(2026, 7, 10),
        production=(params["us_crude_production_weekly"], 13.5, 14.0),
        imports=(params["us_crude_imports_weekly_prior"], 5.7, 5.7),
        exports=(params["us_crude_exports_weekly_prior"], 2.5, 5.5),
        refinery_inputs=(params["us_refinery_crude_inputs"], 17.0, 17.2),
        adjustment=(params["eia_adjustment_term"], -1.0, 1.0),
        spr_draw_central_mbbl=params["spr_draw_week_jul10_mbbl"],
        spr_scenario="spr_to_floor_max_rate",
    )
    by_metric = {r.metric: r for r in rows}
    commercial = by_metric["commercial_crude_delta_mbbl"]
    spr = by_metric["spr_delta_mbbl"]
    total = by_metric["total_us_crude_delta_mbbl"]

    assert total.central == pytest.approx(commercial.central + spr.central)
    assert total.band[0] == pytest.approx(commercial.band[0] + spr.central)
    assert total.band[1] == pytest.approx(commercial.band[1] + spr.central)
