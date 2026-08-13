"""Tests for validation.escape_sensitivity — sensitivity bands for the
M0b-2 branch-d ("full_de_escalation") escape finding."""

from __future__ import annotations

import pytest

from src.model import apply_scenario_branch
from validation.escape_sensitivity import (
    DIMENSIONS,
    TAU_FAST_EIA_ANCHOR_VARIANT_DIMENSION,
    joint_corner_runs,
    one_at_a_time_sweep,
    run_draw,
    tau_fast_eia_anchor_variant_sweep,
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
# tau_fast (CORRECTED 2026-07-24): recovery_onset_day is now held at branch
# d's structural definition for the HEADLINE sweep itself (not just this
# isolated check) — see the module docstring's correction note. The headline
# one_at_a_time_sweep's own tau_fast dimension is therefore expected to be
# monotonic, checked directly below via one_at_a_time_sweep's own output
# (not a separately-constructed draw), so this test also guards against a
# future regression back to co-varying onset. perm_loss's monotonicity check
# still constructs its own draws in isolation (that dimension was never
# co-varied with anything).


def test_headline_tau_fast_dimension_is_monotonic() -> None:
    """The reported (headline) tau_fast dimension — onset held at branch d's
    structural value, per the 2026-07-24 correction — must be monotonic:
    faster restart (smaller tau_fast) must never make escape come LATER."""
    results = one_at_a_time_sweep()
    tau_results = sorted(
        (r for r in results if r.dimension == "tau_fast"), key=lambda r: r.value
    )
    assert len(tau_results) == 3
    escape_days = [r.escape_day for r in tau_results]
    assert all(d is not None for d in escape_days)
    assert escape_days == sorted(escape_days), (
        f"headline tau_fast dimension must be monotonic post-correction: "
        f"{[(r.value, r.escape_day) for r in tau_results]}"
    )


def test_escape_day_monotone_in_tau_fast_holding_onset_fixed() -> None:
    """Direct isolation check (constructs its own draws rather than reusing
    one_at_a_time_sweep) — the underlying escape mechanism's own direction:
    holding recovery_onset_day fixed, a faster restart must never make
    escape come later. Redundant with the headline check above by design
    (belt-and-suspenders on the same corrected behavior)."""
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


# --- tau_fast EIA-anchor-preserving variant: historical comparison only ---


def test_eia_anchor_variant_is_excluded_from_headline_dimensions() -> None:
    assert TAU_FAST_EIA_ANCHOR_VARIANT_DIMENSION not in DIMENSIONS


def test_eia_anchor_variant_sweep_deterministic_and_labeled() -> None:
    r1 = tau_fast_eia_anchor_variant_sweep()
    r2 = tau_fast_eia_anchor_variant_sweep()
    key = lambda r: (r.dimension, r.label, r.value, r.escape_day, r.cumulative_rationing_mbbl)
    assert [key(r) for r in r1] == [key(r) for r in r2]
    assert all(r.dimension == TAU_FAST_EIA_ANCHOR_VARIANT_DIMENSION for r in r1)
    assert {r.label for r in r1} == {"lo", "central", "hi"}


def test_eia_anchor_variant_matches_central_at_central_value() -> None:
    """The co-varied variant and the corrected headline dimension must agree
    exactly at the CENTRAL draw — recovery_onset_day's co-varied formula is
    a no-op there by construction (target_day - 3*tau_central == onset_central)."""
    variant_results = tau_fast_eia_anchor_variant_sweep()
    headline_results = [r for r in one_at_a_time_sweep() if r.dimension == "tau_fast"]
    variant_central = next(r for r in variant_results if r.label == "central")
    headline_central = next(r for r in headline_results if r.label == "central")
    assert variant_central.escape_day == headline_central.escape_day


# INTERIM NOTE (2026-08-11, coupling build C2, specs/06 §10): the two tests
# below asserted a substantive claim of the OLD single-gate mechanism —
# perm_loss at its band ceiling (5.0) blocks branch-d's escape ENTIRELY
# within T_cal, because that mechanism's escape was driven by production
# CAPACITY recovering enough to close the gap, and perm_loss caps that
# capacity directly. C2's coupled mechanism falsifies this: branch-d now
# escapes almost immediately (day ~10, vs the old ~day 240) via a transient
# FS-drain effect (the corridor's pre-existing idle bypass capacity racing
# to fill the offtake-production gap once the two-stage ramp's stage-1
# begins draining FS) — a mechanism perm_loss does not gate at all, since it
# only caps P_capacity, not FS's own drain rate. This is the "falsification
# fix landing" this task's own item 5 anticipates. Re-pinned to the NEW
# behavior, INTERIM (full band re-derivation, including whether this
# FS-driven early escape survives a proper re-sweep, is task C3) — do not
# cite either test's pinned expectation as a final, re-derived sensitivity
# band.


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

    # INTERIM (see module note above): perm_loss's band ceiling no longer
    # blocks escape at all under C2's coupled mechanism — the early
    # FS-driven escape (day ~10) does not depend on P_capacity, which is
    # the only thing perm_loss constrains. Asserted directly, not silently
    # dropped: escape_day is a small, FINITE, IDENTICAL value at every
    # perm_loss draw (the FS-drain transient is perm_loss-invariant).
    hi_draw = next(d for p, d in zip(perm_values, draws) if p == hi)
    assert hi_draw.escape_day is not None
    assert hi_draw.escape_day == escape_days_finite[0]


# --- Joint corners: data-driven edge selection ---


def test_joint_worst_case_escapes_via_fs_drain_interim() -> None:
    """INTERIM (see module note above, coupling build C2): the joint
    worst-case corner (perm_loss's adverse end + the other three dimensions'
    adverse ends) NOW escapes within T_cal — C1's/C2's own falsification of
    the single-gate mechanism means production-capacity-driven blocking no
    longer holds. Re-pinned to a finite escape day, not None; full band
    re-derivation (whether this survives across the OTHER three dimensions'
    own adverse ends jointly) is task C3."""
    worst, _best, _chosen = joint_corner_runs()
    assert worst.escape_day is not None
    # surplus (G_resid < 0, threshold-independent) ALSO now fires — the
    # FS-drain transient briefly produces genuine oversupply, not merely a
    # shrinking-threshold artifact. Same INTERIM caveat as escape_day above.
    assert worst.surplus_day is not None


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
