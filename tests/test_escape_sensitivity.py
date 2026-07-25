"""Tests for validation.escape_sensitivity — sensitivity bands for the
M0b-2 branch-d ("full_de_escalation") escape finding."""

from __future__ import annotations

import pytest

from src.model import apply_scenario_branch
from validation.escape_sensitivity import (
    DIMENSIONS,
    joint_corner_runs,
    one_at_a_time_sweep,
    run_draw,
)
from validation.escape_sweep import _band, _prepared_params, find_escape_day


# --- Determinism ---


def test_one_at_a_time_sweep_is_deterministic() -> None:
    r1 = one_at_a_time_sweep()
    r2 = one_at_a_time_sweep()
    key = lambda r: (r.dimension, r.label, r.value, r.escape_day, r.surplus_day, r.cumulative_rationing_mbbl)
    assert [key(r) for r in r1] == [key(r) for r in r2]


def test_joint_corner_runs_is_deterministic() -> None:
    worst1, best1, chosen1 = joint_corner_runs()
    worst2, best2, chosen2 = joint_corner_runs()
    assert (worst1.escape_day, worst1.cumulative_rationing_mbbl) == (worst2.escape_day, worst2.cumulative_rationing_mbbl)
    assert (best1.escape_day, best1.cumulative_rationing_mbbl) == (best2.escape_day, best2.cumulative_rationing_mbbl)
    assert chosen1 == chosen2


def test_sweep_covers_all_four_dimensions() -> None:
    results = one_at_a_time_sweep()
    assert {r.dimension for r in results} == set(DIMENSIONS)
    for dim in DIMENSIONS:
        labels = {r.label for r in results if r.dimension == dim}
        assert labels == {"lo", "central", "hi"}


# --- Monotonicity regression guards ---
#
# These deliberately do NOT use the reported one-at-a-time tau_fast sweep
# (which co-varies recovery_onset_day per the documented correlation and is
# genuinely non-monotonic by construction — see the module docstring). They
# check the underlying escape MECHANISM's own direction in isolation:
# holding everything else fixed, a faster restart (smaller tau_fast) or a
# smaller permanently-lost-capacity ceiling (smaller perm_loss) must never
# make escape come LATER.


def test_escape_day_monotone_in_tau_fast_holding_onset_fixed() -> None:
    raw, params, T_cal, dt = _prepared_params()
    branch_params = apply_scenario_branch(params, "full_de_escalation")
    lo, hi = _band(raw, "tau_fast")
    tau_values = sorted({lo, params["tau_fast"], hi})

    escape_days = []
    for tau in tau_values:
        draw = run_draw(
            branch_params, {"tau_fast": tau}, T_cal, dt,
            dimension="tau_fast", label="test", value=tau,
        )
        assert draw.escape_day is not None
        escape_days.append(draw.escape_day)

    assert escape_days == sorted(escape_days), (
        f"escape day must be non-decreasing as tau_fast (recovery slowness) increases "
        f"when recovery_onset_day is held fixed: {list(zip(tau_values, escape_days))}"
    )


def test_escape_day_monotone_in_perm_loss_where_escape_occurs() -> None:
    raw, params, T_cal, dt = _prepared_params()
    branch_params = apply_scenario_branch(params, "full_de_escalation")
    lo, hi = _band(raw, "perm_loss")
    perm_values = sorted({lo, params["perm_loss"], hi})

    draws = [
        run_draw(branch_params, {"perm_loss": p}, T_cal, dt, dimension="perm_loss", label="test", value=p)
        for p in perm_values
    ]
    finite = [(p, d.escape_day) for p, d in zip(perm_values, draws) if d.escape_day is not None]
    assert len(finite) >= 2, "expected at least two finite draws to compare monotonicity"
    escape_days_finite = [e for _, e in finite]
    assert escape_days_finite == sorted(escape_days_finite)

    # perm_loss's own band ceiling must be capable of blocking escape entirely —
    # the substantive claim the sensitivity module's docstring makes.
    hi_draw = next(d for p, d in zip(perm_values, draws) if p == hi)
    assert hi_draw.escape_day is None


# --- Joint corners: data-driven edge selection ---


def test_joint_worst_case_never_escapes_within_horizon() -> None:
    """The joint worst-case corner (perm_loss's adverse end combined with the
    other three dimensions' adverse ends) must not escape within T_cal —
    the substantive finding recorded in specs/06 §7."""
    worst, _best, _chosen = joint_corner_runs()
    assert worst.escape_day is None
    assert worst.surplus_day is None


def test_joint_best_case_escapes_within_horizon() -> None:
    _worst, best, _chosen = joint_corner_runs()
    _, _params, T_cal, _dt = _prepared_params()
    assert best.escape_day is not None
    assert 0 <= best.escape_day <= T_cal
    assert best.surplus_day is not None
    assert best.surplus_day >= best.escape_day


def test_joint_corner_chosen_edges_are_actually_worse_and_better() -> None:
    """For every dimension, the edge fed into the worst corner must have an
    escape_day that is >= (or None, ranked worst) the edge fed into the best
    corner — i.e. _worse's selection is self-consistent."""
    results = one_at_a_time_sweep()
    _worst, _best, chosen = joint_corner_runs()
    for dim in DIMENSIONS:
        worse_label, worse_value, better_label, better_value = chosen[dim]
        worse_draw = next(r for r in results if r.dimension == dim and r.label == worse_label)
        better_draw = next(r for r in results if r.dimension == dim and r.label == better_label)
        if worse_draw.escape_day is None:
            continue  # ranked worst by definition (never escapes)
        assert better_draw.escape_day is not None
        assert worse_draw.escape_day >= better_draw.escape_day
