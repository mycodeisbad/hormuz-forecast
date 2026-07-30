"""Tests for src.us_balance — the Module 1a/1b US crude balance
(specs/06-us-crisis2-architecture.md §2), build adjudicated 2026-07-24,
un-tuning fix 2026-07-24 (rule-5 incident, specs/06 §6), transfers-term /
adjustment-sourcing fix 2026-07-29 (WPSR grade-addendum-2 pass).

The calibration-gate tests are the load-bearing ones here.

Week ending 2026-07-10: no independently-sourced transfers/adjustment split
exists — the 5-term identity (transfers defaulted to 0.0) still returns a
BLENDED residual (published adjustment + transfers combined), pinned against
eia_adjustment_derived_jul10_mbd (unchanged, still open — see that param's
rationale) and checked to fall within eia_adjustment_term's own band
[-1.0, 1.0] mb/d.

Weeks ending 2026-07-17 and 2026-07-24: a real, independently-sourced
transfers figure now exists for both (us_crude_transfers_to_supply_weekly/
_prior) — passing it to the 6-term identity turns the calibration gate from
a SOLVE (whatever residual closes it) into a VERIFICATION (does the
identity, fed EIA's own independently-published adjustment figure, close to
within rounding?). This is the structural fix: the old 5-term identity
silently blended two separately-published EIA Table 1 lines into one
"derived" number; never adjust an input to make either form match a target
— that circularity is exactly the incident this file's docstring update
already fixed once (see specs/06 §6 "Adjudication figures from chat are
cross-check estimates, never calibration targets").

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
import yaml

from src.buffer import CHINA_DECOMP_PLACEHOLDER_REQUIRED, PLACEHOLDER_REQUIRED, load_params
from src.us_balance import (
    GlobalSignal,
    USBalanceStepState,
    WPSRWeekRow,
    global_signal_from_steps,
    run_us_balance,
    weekly_balance_identity_residual,
    weekly_registration_rows,
    wpsr_week_ending,
)

ROOT = Path(__file__).resolve().parent.parent
PARAMS_PATH = ROOT / "params" / "params.yaml"

BALANCE_PARAMS = {
    "us_crude_production_weekly",
    "us_crude_production_weekly_prior",
    "us_crude_imports_weekly",
    "us_crude_imports_weekly_prior",
    "us_crude_exports_weekly",
    "us_crude_exports_weekly_prior",
    "us_refinery_crude_inputs",
    "us_refinery_crude_inputs_prior",
    "spr_draw_week_jul10_mbbl",
    "spr_draw_week_jul17_mbbl",
    "eia_adjustment_term",
    "eia_adjustment_derived_jul10_mbd",
    "wpsr_commercial_crude_mbbl",
    "wpsr_commercial_crude_prior_mbbl",
    "wpsr_commercial_crude_prior_prior_mbbl",
    "us_crude_transfers_to_supply_weekly",
    "us_crude_transfers_to_supply_weekly_prior",
    "wpsr_commercial_crude_change_jul24_mbbl",
    "spr_draw_week_jul24_mbbl",
    "us_crude_production_week_jul24_mbd",
    "us_crude_imports_week_jul24_mbd",
    "us_crude_exports_week_jul24_mbd",
    "us_refinery_crude_inputs_week_jul24_mbd",
}


@pytest.fixture
def params() -> dict[str, float]:
    return load_params(PARAMS_PATH, required=BALANCE_PARAMS)


@pytest.fixture
def eia_adjustment_band() -> tuple[float, float]:
    """eia_adjustment_term's own band — load_params only exposes `value`,
    so this reads the raw yaml directly for the band the primary
    calibration-gate assertion checks against."""
    with open(PARAMS_PATH, encoding="utf-8") as f:
        raw = yaml.safe_load(f)
    lo, hi = raw["eia_adjustment_term"]["band"]
    return float(lo), float(hi)


# --- Calibration gate: PRIMARY = within eia_adjustment_term's band ---


def test_calibration_gate_within_band_week_ending_jul10(
    params: dict[str, float], eia_adjustment_band: tuple[float, float]
) -> None:
    """PRIMARY assertion, week ending 2026-07-10: the residual derived from
    sourced, week-specific inputs (production/imports/exports/refinery all
    Jul-10-specific, not reused Jul-17 approximations) must fall within
    eia_adjustment_term's own band — the substantive claim that the
    identity closes to a plausible EIA-adjustment magnitude."""
    delta_C = params["wpsr_commercial_crude_prior_mbbl"] - params["wpsr_commercial_crude_prior_prior_mbbl"]
    delta_spr = -params["spr_draw_week_jul10_mbbl"]

    residual = weekly_balance_identity_residual(
        production_mbd=params["us_crude_production_weekly_prior"],
        imports_mbd=params["us_crude_imports_weekly_prior"],
        exports_mbd=params["us_crude_exports_weekly_prior"],
        refinery_inputs_mbd=params["us_refinery_crude_inputs_prior"],
        delta_C_mbbl=delta_C,
        delta_spr_mbbl=delta_spr,
    )
    lo, hi = eia_adjustment_band
    assert lo <= residual <= hi


def test_calibration_gate_within_band_week_ending_jul17(
    params: dict[str, float], eia_adjustment_band: tuple[float, float]
) -> None:
    """PRIMARY assertion, week ending 2026-07-17 — companion to the Jul-10
    test above. Uses the CORRECTED 6-term identity (transfers now sourced
    for this week) — still checked against the band for consistency with
    the Jul-10 test, but see test_six_term_identity_verifies_published_
    adjustment_week_ending_jul17 below for the much tighter, non-tautological
    check this week's data now supports."""
    delta_C = params["wpsr_commercial_crude_mbbl"] - params["wpsr_commercial_crude_prior_mbbl"]
    delta_spr = -params["spr_draw_week_jul17_mbbl"]

    residual = weekly_balance_identity_residual(
        production_mbd=params["us_crude_production_weekly"],
        imports_mbd=params["us_crude_imports_weekly"],
        exports_mbd=params["us_crude_exports_weekly"],
        refinery_inputs_mbd=params["us_refinery_crude_inputs"],
        delta_C_mbbl=delta_C,
        delta_spr_mbbl=delta_spr,
        transfers_mbd=params["us_crude_transfers_to_supply_weekly_prior"],
    )
    lo, hi = eia_adjustment_band
    assert lo <= residual <= hi


# --- Calibration gate: SECONDARY = reproducibility pin, NOT a target ---


def test_calibration_gate_regression_pin_week_ending_jul10(params: dict[str, float]) -> None:
    """SECONDARY, reproducibility-only: pins the residual to the STORED
    derived value (eia_adjustment_derived_jul10_mbd). This is a drift
    detector for the sourced inputs, not a target they were fitted to —
    if this test ever fails, the fix is to re-derive and update the stored
    value, never to adjust production/imports/exports/refinery to make the
    old stored value keep matching."""
    delta_C = params["wpsr_commercial_crude_prior_mbbl"] - params["wpsr_commercial_crude_prior_prior_mbbl"]
    delta_spr = -params["spr_draw_week_jul10_mbbl"]
    residual = weekly_balance_identity_residual(
        production_mbd=params["us_crude_production_weekly_prior"],
        imports_mbd=params["us_crude_imports_weekly_prior"],
        exports_mbd=params["us_crude_exports_weekly_prior"],
        refinery_inputs_mbd=params["us_refinery_crude_inputs_prior"],
        delta_C_mbbl=delta_C,
        delta_spr_mbbl=delta_spr,
    )
    assert residual == pytest.approx(params["eia_adjustment_derived_jul10_mbd"], abs=1e-3)


def test_six_term_identity_verifies_published_adjustment_week_ending_jul17(
    params: dict[str, float],
) -> None:
    """VERIFICATION, not a solve (2026-07-29 fix): week ending 2026-07-17 now
    has an independently-sourced transfers figure, so feeding it into the
    6-term identity and comparing the result to EIA's own independently-
    published Adjustment line (Table 1, line 16 — NOT this same figure
    re-derived) is a genuine, falsifiable check, unlike the old 5-term
    blended-residual pin this test replaces (formerly pinned against the
    now-tombstoned eia_adjustment_derived_jul17_mbd)."""
    delta_C = params["wpsr_commercial_crude_mbbl"] - params["wpsr_commercial_crude_prior_mbbl"]
    delta_spr = -params["spr_draw_week_jul17_mbbl"]
    residual = weekly_balance_identity_residual(
        production_mbd=params["us_crude_production_weekly"],
        imports_mbd=params["us_crude_imports_weekly"],
        exports_mbd=params["us_crude_exports_weekly"],
        refinery_inputs_mbd=params["us_refinery_crude_inputs"],
        delta_C_mbbl=delta_C,
        delta_spr_mbbl=delta_spr,
        transfers_mbd=params["us_crude_transfers_to_supply_weekly_prior"],
    )
    published_adjustment_jul17_mbd = 0.15  # EIA Table 1, +150 kb/d, week ending 2026-07-17
    assert residual == pytest.approx(published_adjustment_jul17_mbd, abs=0.05), (
        "the 6-term identity, fed the sourced transfers figure, should verify (not just "
        "approximately bound) EIA's own published week-ending-2026-07-17 Adjustment line — "
        "a mismatch here means one of the sourced inputs (production/imports/exports/"
        "refinery/transfers) for this week has drifted, not that the published adjustment "
        "figure is wrong"
    )


def test_six_term_identity_closes_week_ending_jul24(params: dict[str, float]) -> None:
    """VERIFICATION (2026-07-29): week ending 2026-07-24 has every term of
    the 6-term identity independently sourced from EIA WPSR Table 1 —
    production, transfers, imports, exports, adjustment, and refinery
    inputs are ALL directly published, not solved-for. The identity should
    therefore close almost exactly against the observed total stock
    change (commercial + SPR) with essentially zero leftover residual —
    a strong, non-tautological confirmation that the transfers-term fix is
    correct, not merely plausible."""
    delta_C = params["wpsr_commercial_crude_change_jul24_mbbl"]
    delta_spr = -params["spr_draw_week_jul24_mbbl"]
    implied_adjustment = weekly_balance_identity_residual(
        production_mbd=params["us_crude_production_week_jul24_mbd"],
        imports_mbd=params["us_crude_imports_week_jul24_mbd"],
        exports_mbd=params["us_crude_exports_week_jul24_mbd"],
        refinery_inputs_mbd=params["us_refinery_crude_inputs_week_jul24_mbd"],
        delta_C_mbbl=delta_C,
        delta_spr_mbbl=delta_spr,
        transfers_mbd=params["us_crude_transfers_to_supply_weekly"],
    )
    assert implied_adjustment == pytest.approx(params["eia_adjustment_term"], abs=0.05), (
        "with every term independently sourced for week ending 2026-07-24, the identity "
        "should close almost exactly against EIA's own published Adjustment line — a "
        "material mismatch here would mean a sourced input for this week is wrong, since "
        "there is no unsourced residual left to absorb the difference"
    )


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


def test_global_signal_from_steps_wired_to_real_module0_run() -> None:
    """INTEGRATION (M0b, 2026-07-24): global_signal_from_steps must produce
    a correctly-shaped GlobalSignal series from a REAL crisis-2.0
    run_simulation output, not just the fixture above (which stays as the
    fast-path shape/API check)."""
    from src.model import SIMULATION_REQUIRED, IEA_DEPLETING_REQUIRED, _load_raw_params, _resolve_placeholders, run_simulation

    raw = _load_raw_params(PARAMS_PATH)
    p = load_params(PARAMS_PATH, required=SIMULATION_REQUIRED | IEA_DEPLETING_REQUIRED)
    _resolve_placeholders(raw, p, set(PLACEHOLDER_REQUIRED) | CHINA_DECOMP_PLACEHOLDER_REQUIRED)

    T_cal = 10
    flat_p_mkt = {t: p["P0"] for t in range(T_cal + 1)}  # price feedback OFF, matches escape_sweep convention
    result = run_simulation(
        p, T_cal=T_cal, dt=1.0, p_mkt_mode="exogenous", exogenous_p_mkt=flat_p_mkt,
    )

    signal = global_signal_from_steps(result.steps, p["P0"])

    assert len(signal) == T_cal + 1
    assert all(isinstance(s, GlobalSignal) for s in signal)
    assert [s.t for s in signal] == list(range(T_cal + 1))
    assert [s.G_resid for s in signal] == [pytest.approx(step.G) for step in result.steps]
    # price_pressure is flat 0 here: P_mkt held at P0 for every day.
    assert all(s.price_pressure == pytest.approx(0.0) for s in signal)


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
        imports=(params["us_crude_imports_weekly"], 5.7, 5.806),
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
