"""Tests for validation.escape_sweep — the M0b escape-condition sweep
(specs/06-us-crisis2-architecture.md §2 Module 0, §8 build order step 4)."""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from src.model import SCENARIO_BRANCHES
from validation.escape_sweep import (
    ESCAPE_TOL,
    _bp_grid,
    _prepared_params,
    _t_ceiling_grid,
    find_escape_day,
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
