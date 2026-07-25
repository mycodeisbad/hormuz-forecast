"""Tests for validation.escape_sweep — the M0b escape-condition sweep
(specs/06-us-crisis2-architecture.md §2 Module 0, §8 build order step 4)."""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from src.io import validate_config
from src.model import SCENARIO_BRANCHES, _load_raw_params, apply_scenario_branch, load_config
from validation.escape_sweep import (
    ESCAPE_TOL,
    PARAMS_PATH,
    _band,
    _bp_grid,
    _prepared_params,
    _t_ceiling_grid,
    find_escape_day,
    find_surplus_day,
    rationing_days_until,
    run_cell,
    run_sweep,
)


@dataclass
class _FakeStep:
    t: int
    G: float
    R_available: float


# --- Escape logic: pure-function tests, thresholds derived from params ---


def test_find_escape_day_none_when_G_always_exceeds_R_available() -> None:
    """Known NOT to escape: G_resid held far above R_max (the ceiling on
    R_available) for the whole series — derived from params.yaml's own
    R_max, not an arbitrary magic number."""
    _, params, _, _ = _prepared_params()
    R_max = params["R_max"]
    steps = [_FakeStep(t=t, G=R_max + 5.0, R_available=2.0) for t in range(10)]
    assert find_escape_day(steps) is None


def test_find_escape_day_found_when_G_drops_below_R_available() -> None:
    """Known TO escape: G_resid starts above R_max, then drops below the
    (fixed, derived-from-params) R_available floor partway through."""
    _, params, _, _ = _prepared_params()
    R_max = params["R_max"]
    steps = (
        [_FakeStep(t=t, G=R_max + 5.0, R_available=2.0) for t in range(5)]
        + [_FakeStep(t=t, G=1.0, R_available=2.0) for t in range(5, 10)]
    )
    assert find_escape_day(steps) == 5


def test_find_escape_day_boundary_case_uses_tolerance() -> None:
    steps = [_FakeStep(t=0, G=2.0 + ESCAPE_TOL / 2.0, R_available=2.0)]
    assert find_escape_day(steps) == 0


# --- Grid construction: built from params.yaml bands, no invented points ---


def test_t_ceiling_grid_spans_band_and_includes_central() -> None:
    raw, params, _, _ = _prepared_params()
    grid = _t_ceiling_grid(raw, params)
    lo, hi = raw["T_ceiling"]["band"]
    assert min(grid) == pytest.approx(float(lo))
    assert max(grid) == pytest.approx(float(hi))
    assert params["T_ceiling"] in grid


def test_bp_grid_baseline_uses_BP_now_band() -> None:
    raw, params, _, _ = _prepared_params()
    grid = _bp_grid(raw, params, "crisis2_baseline")
    lo, hi = raw["BP_now"]["band"]
    assert min(grid) == pytest.approx(float(lo))
    assert max(grid) == pytest.approx(float(hi))


def test_bp_grid_bab_al_mandab_uses_yanbu_residual_band_plus_adcop() -> None:
    raw, params, _, _ = _prepared_params()
    grid = _bp_grid(raw, params, "bab_al_mandab_closure")
    lo, hi = raw["BP_yanbu_residual_blockade"]["band"]
    adcop = params["BP_adcop_leg"]
    assert min(grid) == pytest.approx(adcop + float(lo))
    assert max(grid) == pytest.approx(adcop + float(hi))


# --- run_cell: sanity on a single, small-horizon cell ---


def test_run_cell_no_negative_buffer(tmp_path=None) -> None:
    _, params, _, dt = _prepared_params()
    result_cell = run_cell(params, "crisis2_baseline", T_ceiling=params["T_ceiling"], BP=params["BP_now"], T_cal=30, dt=dt)
    assert result_cell.B_at_escape_or_horizon >= 0.0
    assert result_cell.steady_state_rationing_mbd >= 0.0


def test_run_cell_bab_al_mandab_BP_does_not_ramp_back_to_ceiling() -> None:
    """A grid BP well below the pre-blockade BP_ceiling must NOT silently
    ramp back up over the run (the blockade must hold) — regression guard
    for the BP_ceiling/BP_rate override in apply_scenario_branch."""
    from src.model import apply_scenario_branch, run_simulation

    _, params, T_cal, dt = _prepared_params()
    bp_value = params["BP_adcop_leg"]  # Yanbu fully closed
    cell_params = apply_scenario_branch(params, "bab_al_mandab_closure")
    cell_params["BP_now"] = bp_value
    cell_params["BP_ceiling"] = bp_value
    flat = {t: cell_params["P0"] for t in range(31)}
    result = run_simulation(
        cell_params, T_cal=30, dt=dt, p_mkt_mode="exogenous", exogenous_p_mkt=flat,
    )
    assert all(s.BP == pytest.approx(bp_value) for s in result.steps)


# --- Full sweep: deterministic, covers all branches ---


def test_run_sweep_is_deterministic() -> None:
    r1 = run_sweep()
    r2 = run_sweep()
    assert [(c.branch, c.T_ceiling, c.BP, c.escaped, c.escape_day, c.steady_state_rationing_mbd, c.B_at_escape_or_horizon) for c in r1] == [
        (c.branch, c.T_ceiling, c.BP, c.escaped, c.escape_day, c.steady_state_rationing_mbd, c.B_at_escape_or_horizon) for c in r2
    ]


def test_run_sweep_covers_all_branches() -> None:
    results = run_sweep()
    assert {c.branch for c in results} == set(SCENARIO_BRANCHES)


# --- M0b-2: coupled de-escalation branch (branch d) vs corridor-only control (branch c) ---


def test_full_de_escalation_branch_passes_config_guard() -> None:
    """branch d's overlay must validate cleanly under the crisis-2.0 config
    guard (src.io.validate_config), same discipline as the other branches."""
    raw = _load_raw_params(PARAMS_PATH)
    params_tuple = _prepared_params()
    _, params, _, _ = params_tuple
    overlaid = apply_scenario_branch(params, "full_de_escalation")
    assert overlaid
    config = dict(load_config(PARAMS_PATH.parent.parent / "config.yaml"))
    config["scenario_branch"] = "full_de_escalation"
    config["p_mkt_mode"] = "exogenous"  # avoid the unrelated stale-futures-anchor guard
    validate_config(config, raw)  # must not raise


def test_full_de_escalation_escapes_at_central_cell() -> None:
    """Branch d must escape at the CENTRAL grid cell (T_ceiling, BP_now both
    read directly from params — no hardcoded literal) — the coupled
    production restart is strong enough to flip the regime within T_cal."""
    _, params, T_cal, dt = _prepared_params()
    cell = run_cell(
        params, "full_de_escalation",
        T_ceiling=params["T_ceiling"], BP=params["BP_now"], T_cal=T_cal, dt=dt,
    )
    assert cell.escaped
    assert cell.surplus_day is not None
    assert cell.surplus_day >= cell.escape_day  # surplus is a strictly-stronger, later-or-equal condition


def test_throughput_recovery_control_never_escapes_at_central_cell() -> None:
    """Branch c (corridor-only, the incoherence control) must NOT escape at
    the same central cell branch d escapes at — this is the whole point of
    retaining branch c: corridor-only reopening does not restore balance."""
    _, params, T_cal, dt = _prepared_params()
    cell = run_cell(
        params, "throughput_recovery",
        T_ceiling=params["T_ceiling"], BP=params["BP_now"], T_cal=T_cal, dt=dt,
    )
    assert not cell.escaped
    assert cell.surplus_day is None


def test_surplus_date_monotone_in_recovery_speed() -> None:
    """Faster recovery (smaller tau_fast, params.yaml's own band) must reach
    surplus no later than slower recovery — swept across tau_fast's sourced
    band edges + central value, no invented magnitudes."""
    raw, params, T_cal, dt = _prepared_params()
    lo, hi = _band(raw, "tau_fast")
    tau_values = sorted({lo, params["tau_fast"], hi})  # ascending: faster -> slower recovery

    surplus_days = []
    for tau in tau_values:
        p = dict(params)
        p["tau_fast"] = tau
        cell = run_cell(
            p, "full_de_escalation",
            T_ceiling=params["T_ceiling"], BP=params["BP_now"], T_cal=T_cal, dt=dt,
        )
        assert cell.surplus_day is not None, f"tau_fast={tau} never reached surplus within T_cal={T_cal}"
        surplus_days.append(cell.surplus_day)

    assert surplus_days == sorted(surplus_days), (
        f"surplus day must be non-decreasing as tau_fast (recovery slowness) increases: {surplus_days}"
    )


# --- find_surplus_day / rationing_days_until: pure-function tests ---


def test_find_surplus_day_none_when_G_never_negative() -> None:
    steps = [_FakeStep(t=t, G=1.0, R_available=2.0) for t in range(5)]
    assert find_surplus_day(steps) is None


def test_find_surplus_day_found_when_G_goes_negative() -> None:
    steps = (
        [_FakeStep(t=t, G=1.0, R_available=2.0) for t in range(3)]
        + [_FakeStep(t=t, G=-0.5, R_available=2.0) for t in range(3, 6)]
    )
    assert find_surplus_day(steps) == 3


@dataclass
class _FakeRationingStep:
    t: int
    physical_rationing: float


def test_rationing_days_until_none_when_until_day_is_none() -> None:
    steps = [_FakeRationingStep(t=t, physical_rationing=1.0) for t in range(5)]
    assert rationing_days_until(steps, None, 1.0) is None


def test_rationing_days_until_sums_up_to_but_excluding_until_day() -> None:
    steps = [_FakeRationingStep(t=t, physical_rationing=2.0) for t in range(5)]
    assert rationing_days_until(steps, 3, 1.0) == pytest.approx(6.0)  # days 0,1,2 -> 2.0*3
