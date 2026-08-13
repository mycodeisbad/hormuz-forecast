"""Tests for validation.escape_sensitivity — sensitivity bands for the
M0b-2 branch-d ("full_de_escalation") escape finding."""

from __future__ import annotations

import pytest

from src.model import apply_scenario_branch
from validation.escape_sensitivity import (
    DIMENSION_OVERRIDE_FNS,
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
# tau_fast RETIRED as a live dimension (build C3, specs/06 §10 items 1/3):
# coupling build C2 replaced tau_fast's restart role with
# production_ramp_step's own restart_onset_days/restart_halflife_days for
# every crisis2 branch, including branch d — tau_fast is UNREAD by the
# coupled mechanism (recovery.py's production_P_gulf, tau_fast's only
# reader, is never called once the `_scenario_branch` marker is present).
# restart_halflife_days is the live replacement dimension; its monotonicity
# is checked below the same way tau_fast's used to be.


def test_headline_restart_halflife_dimension_is_monotonic() -> None:
    """The reported (headline) restart_halflife_days dimension must be
    monotonic: a faster restart (smaller halflife) must never make escape
    come LATER. Replaces the retired tau_fast monotonicity check (build C3
    — tau_fast is no longer read by branch d's coupled mechanism)."""
    results = one_at_a_time_sweep()
    halflife_results = sorted(
        (r for r in results if r.dimension == "restart_halflife_days"), key=lambda r: r.value
    )
    assert len(halflife_results) == 3
    escape_days = [r.escape_day for r in halflife_results]
    assert all(d is not None for d in escape_days)
    assert escape_days == sorted(escape_days), (
        f"restart_halflife_days dimension must be monotonic: "
        f"{[(r.value, r.escape_day) for r in halflife_results]}"
    )


def test_escape_day_monotone_in_restart_halflife_holding_others_fixed() -> None:
    """Direct isolation check (constructs its own draws rather than reusing
    one_at_a_time_sweep) — the underlying escape mechanism's own direction:
    a faster restart (smaller restart_halflife_days) must never make escape
    come later. Replaces the retired tau_fast isolation check (same
    retirement reason as the headline test above)."""
    raw, params, T_cal, dt = _prepared_params()
    branch_params = apply_scenario_branch(params, "full_de_escalation")
    lo, hi = _band(raw, "restart_halflife_days")
    halflife_values = sorted({lo, params["restart_halflife_days"], hi})

    escape_days = []
    for halflife in halflife_values:
        draw = run_draw(
            branch_params, {"restart_halflife_days": halflife}, T_cal, dt,
            dimension="restart_halflife_days", label="test", value=halflife,
        )
        assert draw.escape_day is not None
        escape_days.append(draw.escape_day)

    assert escape_days == sorted(escape_days), (
        f"escape day must be non-decreasing as restart_halflife_days (recovery slowness) "
        f"increases: {list(zip(halflife_values, escape_days))}"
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


# TOMBSTONE (build C3, specs/06 §10 items 1/3): test_eia_anchor_variant_
# matches_central_at_central_value RETIRED — its premise (a live "headline
# tau_fast" dimension to compare the historical variant against) no longer
# exists; tau_fast is unread by branch d's coupled mechanism (see the
# retirement note above test_headline_restart_halflife_dimension_is_monotonic).
# tau_fast_eia_anchor_variant_sweep itself is untouched and still exercised
# by test_eia_anchor_variant_sweep_deterministic_and_labeled above.


# PERM_LOSS STRUCTURAL FINDING — RESTORED (build C4, fixes the C3 discovery,
# commit cef01ec; specs/06 §10 item 6e / task item 4d). FULL CHAIN, preserved
# as history: (1) ORIGINAL finding (pre-coupling, single-gate mechanism):
# perm_loss capped P_gulf's recovery ceiling directly, and at its band
# ceiling (5.0) blocked branch-d's escape ENTIRELY within T_cal, even
# combining every other dimension's most favorable end. (2) C3 DISCOVERY:
# coupling build C2's production_capacity_crisis2 re-derived
# P_gulf_prewar_model INLINE every call (P_gulf_init + P_fast + P_slow +
# perm_loss), then subtracted the SAME live perm_loss back out deriving
# P_capacity — an algebraic cancellation that made perm_loss fully INERT
# (every draw across its band gave the identical escape day). C3 reported
# this without fixing it (out of that task's scope). (3) C4 FIX:
# P_gulf_prewar_model is now a FROZEN params.yaml constant, derived ONCE and
# never recomputed from a live perm_loss — the cancellation is gone.
# (4) RE-TEST: perm_loss=5.0 once again blocks escape entirely within T_cal,
# even with every OTHER live dimension at its own most favorable end — the
# original finding, restored, now across 10 co-dimensions instead of 3.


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


def test_perm_loss_ceiling_blocks_sustained_escape() -> None:
    """THE C4 FIX, asserted directly (supersedes C3's
    test_perm_loss_ceiling_does_not_block_sustained_escape, same name-space,
    opposite verdict): at perm_loss's band ceiling (5.0), sustained escape
    IS prevented within T_cal — perm_loss no longer cancels out of
    production_capacity_crisis2's own formula (see the module note above).
    A divergence here (ceiling escaping, or matching the central draw) means
    the cancellation regressed."""
    raw, params, T_cal, dt = _prepared_params()
    branch_params = apply_scenario_branch(params, "full_de_escalation")
    lo, hi = _band(raw, "perm_loss")

    central_draw = run_draw(
        branch_params, {"perm_loss": params["perm_loss"]}, T_cal, dt,
        dimension="perm_loss", label="central", value=params["perm_loss"],
    )
    ceiling_draw = run_draw(
        branch_params, {"perm_loss": hi}, T_cal, dt,
        dimension="perm_loss", label="hi", value=hi,
    )
    assert central_draw.escape_day is not None
    assert ceiling_draw.escape_day is None, (
        "perm_loss=5.0 is expected to block escape entirely within T_cal "
        "(the un-canceled formula) — got a finite escape day, meaning "
        "perm_loss is cancelling out of production_capacity_crisis2 again"
    )


def test_perm_loss_ceiling_blocks_escape_even_at_every_other_favorable_end() -> None:
    """The full re-test of the ORIGINAL (pre-coupling) claim: perm_loss=5.0
    blocks escape even when EVERY OTHER live sensitivity dimension is set to
    its own most-favorable-for-escape end — not just at the branch-d central
    cell. Mirrors joint_corner_runs()'s own data-driven edge selection but
    pins perm_loss at its adverse end regardless of what _worse would pick."""
    raw, params, T_cal, dt = _prepared_params()
    branch_params = apply_scenario_branch(params, "full_de_escalation")
    favorable_ends = {
        "T_partial_ceiling": "hi", "partial_onset_days": "lo", "partial_ramp_days": "lo",
        "restart_onset_days": "lo", "restart_halflife_days": "lo", "FS_max_drain_rate": "hi",
        "BP_yanbu_effective": "hi", "alpha": "hi", "damage_shutin": "lo", "lag_arrival": "lo",
    }
    overrides: dict = {}
    for dim, label in favorable_ends.items():
        lo, hi = _band(raw, dim)
        value = hi if label == "hi" else lo
        overrides.update(DIMENSION_OVERRIDE_FNS[dim](params, branch_params, value))
    overrides["perm_loss"] = 5.0

    draw = run_draw(branch_params, overrides, T_cal, dt, dimension="perm_loss", label="worst-with-favorable-rest", value=5.0)
    assert draw.escape_day is None, (
        "expected perm_loss=5.0 to block escape even with every other dimension "
        f"at its own favorable end, got escape_day={draw.escape_day}"
    )


# --- Joint corners: data-driven edge selection ---


def test_joint_worst_case_does_not_escape_within_horizon() -> None:
    """Re-derived (build C4, fixes the C3 perm_loss-cancellation finding —
    supersedes C3's own note that this was 'NOT driven by perm_loss'): the
    joint worst-case corner (all eleven dimensions' adverse ends combined)
    does NOT escape within T_cal=365 days, and is now OVER-DETERMINED —
    perm_loss=5.0 alone (see test_perm_loss_ceiling_blocks_escape_even_at_
    every_other_favorable_end above) is already sufficient to block escape,
    and the other ten dimensions' adverse ends compound on top of that
    (each of restart_halflife_days/lag_arrival/BP_yanbu_effective/alpha
    alone already pushes the central-cell escape date out by dozens of
    days, per validation/escape_sensitivity.py's one-at-a-time table)."""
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
