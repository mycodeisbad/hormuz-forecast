"""Tests for coupling build C2 (specs/06-us-crisis2-architecture.md §10,
items 1 and 3) — production coupled to corridor state, the re-sourced
BP_effective_crisis2, and FS/production made BRANCH-INDEPENDENT.

ITEM 0 ANSWER (how C1 preserved crisis2_baseline continuity with FS "live"):
C1 gated FS behind an explicit opt-in kwarg (`include_floating_storage:
bool = False` on run_simulation) — a CALL-SITE gate, not a per-branch
computation inside FS itself (floating_storage_step never knew which branch
it was running under). Every headline/pinned run in main() and every
pre-C1 test called run_simulation WITHOUT that kwarg, so the drain-into-S(t)
step simply never executed for them; only the dedicated branch-d demo run
in main() passed include_floating_storage=True. This build (C2) retires
that kwarg entirely — FS liveness (and production coupling) is now keyed
off the SAME `_scenario_branch` marker apply_scenario_branch sets, so it is
live for every crisis2 branch (crisis2_baseline included), not a single
demo. This is why tests/test_coupling_c1.py's `_BASELINE_PINS` are gone,
not preserved: crisis2_baseline's own trajectory genuinely changes under
C2 (P_gulf now derived from corridor state, FS now draining), a re-derived
baseline, not a regression.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from src.buffer import PLACEHOLDER_REQUIRED
from src.model import (
    SIMULATION_REQUIRED,
    _load_raw_params,
    _resolve_placeholders,
    apply_scenario_branch,
    load_params,
    run_simulation,
)
from src.recovery import floating_storage_step, production_capacity_crisis2, production_ramp_step

ROOT = Path(__file__).resolve().parent.parent
PARAMS_PATH = ROOT / "params" / "params.yaml"


@pytest.fixture
def params() -> dict[str, float]:
    raw = _load_raw_params(PARAMS_PATH)
    p = load_params(PARAMS_PATH, required=SIMULATION_REQUIRED)
    _resolve_placeholders(raw, p, set(PLACEHOLDER_REQUIRED))
    return p


def _flat_p0_series(params: dict[str, float], days: int) -> dict[int, float]:
    return {d: params["P0"] for d in range(days + 1)}


# --- Item 1: BP_effective_crisis2 re-source ---


def test_bp_effective_crisis2_supersedes_nameplate(params: dict[str, float]) -> None:
    """BP_effective_crisis2 (4.8) = BP_adcop_leg + BP_yanbu_effective, and
    apply_scenario_branch must override BP_now with it (not the stale 8.8
    nameplate) for crisis2_baseline and full_de_escalation, HELD FLAT
    (BP_rate=0) — the spec's own offtake formula treats BP_effective as a
    constant, not a second independent ramp on top of T's own recovery."""
    expected = params["BP_adcop_leg"] + params["BP_yanbu_effective"]
    assert params["BP_effective_crisis2"] == pytest.approx(expected)

    for branch in ("crisis2_baseline", "full_de_escalation"):
        branch_params = apply_scenario_branch(params, branch)
        assert branch_params["BP_now"] == pytest.approx(params["BP_effective_crisis2"])
        assert branch_params["BP_ceiling"] == pytest.approx(branch_params["BP_now"])
        assert branch_params["BP_rate"] == pytest.approx(0.0)

    # Nameplate itself is untouched.
    assert params["BP_now"] == pytest.approx(8.8)


# --- Item 3: recovery_onset_day retired for crisis2 ---


def test_recovery_onset_day_not_overridden_for_crisis2_branches(params: dict[str, float]) -> None:
    """TOMBSTONE (specs/06 §10 item 3): apply_scenario_branch no longer sets
    recovery_onset_day for any crisis2 branch — the coupled production
    mechanism never reads it (only legacy/benign production_P_gulf does)."""
    for branch in ("crisis2_baseline", "bab_al_mandab_closure", "full_de_escalation"):
        branch_params = apply_scenario_branch(params, branch)
        assert branch_params["recovery_onset_day"] == pytest.approx(params["recovery_onset_day"])


# --- Item 4a: day-0 continuity ---


def test_day0_continuity_within_documented_tolerance(params: dict[str, float]) -> None:
    """|mechanism P_gulf(0) - 5.459| <= 0.35, where 'mechanism P_gulf(0)' is
    the day-0 TARGET (min(P_capacity, offtake(0))), not the ramped/frozen
    state (which trivially equals the anchor during the onset-delay window
    regardless of re-sourcing quality — see production_ramp_step's own
    'neutral until crossing' behavior). offtake(0) = T_start(1.0) +
    BP_effective_crisis2(4.8) = 5.8, per this task's own worked arithmetic —
    NOT tuned to close the gap exactly (BP_yanbu_effective's own params.yaml
    rationale says so explicitly)."""
    P_capacity = production_capacity_crisis2(params)
    T_start = params["T_now_crisis2"] * params["T_prewar"]
    offtake0 = T_start + params["BP_effective_crisis2"]
    target0 = min(P_capacity, offtake0)
    assert target0 == pytest.approx(offtake0)  # P_capacity must not bind at day 0
    diff = abs(target0 - params["P_gulf_init"])
    assert diff <= 0.35, f"day-0 continuity residual {diff:.4f} exceeds the documented 0.35 tolerance"
    assert diff > 0.30, "sanity: this should be the disclosed ~0.34 residual, not a coincidental near-zero"


# --- Build C4: un-cancel perm_loss (fixes the C3 discovery, commit cef01ec) ---


def test_p_gulf_prewar_model_is_frozen_not_recomputed(params: dict[str, float]) -> None:
    """P_gulf_prewar_model must be read directly from params.yaml (a frozen
    constant), not re-derived from P_gulf_init+P_fast+P_slow+perm_loss at
    call time — that inline re-derivation was exactly the C3 bug (build C4
    fix). Confirms the frozen value matches the documented one-time
    arithmetic (params.yaml's own rationale)."""
    expected = (
        params["P_gulf_init"] + params["P_fast"] + params["P_slow"] + params["perm_loss"]
    )
    assert params["P_gulf_prewar_model"] == pytest.approx(expected)


def test_perm_loss_uncancels_capacity_by_exactly_its_own_delta(params: dict[str, float]) -> None:
    """THE C4 FIX, asserted directly: production_capacity_crisis2(perm_loss=X)
    must differ from production_capacity_crisis2(perm_loss=0) by EXACTLY X —
    P_gulf_prewar_model is now frozen, so perm_loss no longer cancels out of
    the formula (P_capacity = P_gulf_prewar_model - perm_loss - damage_shutin,
    linear in perm_loss with slope -1)."""
    p_zero = dict(params)
    p_zero["perm_loss"] = 0.0
    p_ceiling = dict(params)
    p_ceiling["perm_loss"] = 5.0

    cap_zero = production_capacity_crisis2(p_zero)
    cap_ceiling = production_capacity_crisis2(p_ceiling)

    assert cap_zero - cap_ceiling == pytest.approx(5.0), (
        f"expected P_capacity to drop by exactly 5.0 mb/d from perm_loss=0 to perm_loss=5.0, "
        f"got a {cap_zero - cap_ceiling:.4f} mb/d drop — perm_loss is still canceling"
    )


def test_branch_d_trajectory_diverges_across_perm_loss_band() -> None:
    """THE C3 SYMPTOM, asserted gone: under the OLD (canceling) formula,
    every perm_loss draw across the full band produced the IDENTICAL branch-d
    escape day (94, every time). Post-fix, perm_loss=5.0 (its band ceiling)
    must produce a DIFFERENT trajectory (a lower P_capacity, hence a later or
    blocked escape) than perm_loss=0.0 (its band floor)."""
    from validation.escape_sweep import _prepared_params, find_escape_day
    from src.model import apply_scenario_branch, flat_price_series, run_simulation

    _, params, T_cal, dt = _prepared_params()
    branch_params = apply_scenario_branch(params, "full_de_escalation")
    price_series = flat_price_series(97.0, T_cal)

    def _escape_day_at(perm_loss: float) -> int | None:
        p = dict(branch_params)
        p["perm_loss"] = perm_loss
        result = run_simulation(
            p, T_cal=T_cal, dt=dt,
            p_mkt_mode="exogenous", exogenous_p_mkt=price_series, price_star_form="isoelastic",
            include_hidden_supply=True, include_iea_depleting=True,
            include_china_decomposition=True, include_cape_routing=True, cape_stateful=True,
        )
        return find_escape_day(result.steps)

    escape_floor = _escape_day_at(0.0)
    escape_ceiling = _escape_day_at(5.0)
    assert escape_floor != escape_ceiling, (
        "perm_loss=0.0 and perm_loss=5.0 produced the SAME escape day — the C3 "
        "identical-day-94-everywhere cancellation symptom is still present"
    )


# --- Item 6c: Kuwait-scaled restart calibration ---


def test_kuwait_calibration_70_to_80_percent_closed_at_6_weeks(params: dict[str, float]) -> None:
    """A CONSTANT-target restart (isolating production_ramp_step's own
    shape from any corridor dynamics) must close 70-80% of the gap 6 weeks
    (42 days) after the restart_onset_days delay itself ends — the Kuwait
    calibration point (KPC: 70% in 6-8 weeks, delivered 77% at ~6 weeks)."""
    onset = params["restart_onset_days"]
    halflife = params["restart_halflife_days"]
    shutdown_lag = params["shutdown_lag_days"]

    P_gulf_start = 5.0
    target = 10.0  # arbitrary constant target above start; only the fraction closed matters
    target_baseline = target_prev_start = 5.0  # equals P_gulf_start: a crossing fires at t=0
    gap0 = target - P_gulf_start

    P_gulf = P_gulf_start
    direction, crossing_day = "neutral", 0.0
    horizon_days = int(onset + 42)
    for day in range(1, horizon_days + 1):
        P_gulf, direction, crossing_day = production_ramp_step(
            float(day), P_gulf, target, target_baseline, direction, crossing_day,
            onset, halflife, shutdown_lag, 1.0,
        )
    frac_closed = 1.0 - (target - P_gulf) / gap0
    assert 0.70 <= frac_closed <= 0.80, (
        f"expected 70-80% of the gap closed 6 weeks after restart onset ends, got {frac_closed:.3f} "
        f"(onset={onset}, halflife={halflife})"
    )


# --- Item 6d: baseline FS drain — the C1 artifact fix, asserted directly ---


def test_baseline_fs_drain_exhausts_in_55_to_75_days_not_5(params: dict[str, float]) -> None:
    """THE C1 ARTIFACT FIX: under crisis2_baseline (target constant forever
    at offtake(0)=5.8), FS must exhaust in ~55-75 days at a roughly CONSTANT
    ~0.34 mb/d slack — not in ~5 days (C1's unconditional-spare-capacity
    artifact) and not asymptote short of exhaustion (an earlier version of
    production_ramp_step, keyed off target's day-to-day delta rather than a
    fixed day-0 baseline, would have let the static day-0 gap decay away
    instead of persisting)."""
    branch_params = apply_scenario_branch(params, "crisis2_baseline")
    result = run_simulation(
        branch_params, T_cal=120, dt=1.0,
        p_mkt_mode="exogenous", exogenous_p_mkt=_flat_p0_series(params, 120),
    )
    by_day = {int(s.t): s for s in result.steps}
    exhaustion_day = next((d for d in range(121) if by_day[d].FS_remaining <= 0.0), None)
    assert exhaustion_day is not None, "FS never exhausted within 120 days"
    assert 55 <= exhaustion_day <= 75, f"expected exhaustion in [55, 75] days, got {exhaustion_day}"

    # Production itself must stay PINNED at the day-0 anchor the whole time
    # — the disclosed day-0 gap is a snapshot artifact, not a genuine
    # corridor-state change, so it must never trigger an active ramp.
    for d in (0, 30, 60, 90, 120):
        assert by_day[d].P_gulf == pytest.approx(params["P_gulf_init"], abs=1e-6)
        assert by_day[d].production_direction == "neutral"
        assert by_day[d].corridor_stage == "flat"


def test_baseline_fs_never_negative(params: dict[str, float]) -> None:
    branch_params = apply_scenario_branch(params, "crisis2_baseline")
    result = run_simulation(
        branch_params, T_cal=200, dt=1.0,
        p_mkt_mode="exogenous", exogenous_p_mkt=_flat_p0_series(params, 200),
    )
    assert all(s.FS_remaining >= 0.0 for s in result.steps)
    assert all(s.B >= 0.0 for s in result.steps)


# --- Item 6b: June replay (fixture, not the live branch) ---


def test_june_replay_production_rise_shape(params: dict[str, float]) -> None:
    """SHAPE TEST (wide tolerances, per this task's own instruction) against
    a FIXTURE approximating June's corridor recovery — NOT the live
    full_de_escalation branch (whose FS_init=23 Mbbl, today's already-
    depleted balance, cannot reproduce a ~70 Mbbl historical drawdown from
    the pre-episode ~96 Mbbl peak). Offtake ramps T_start(1.0)->
    T_partial_ceiling*T_prewar(11.0)+BP_effective(4.8) over
    partial_onset_days/partial_ramp_days, matching stage-1's own shape.

    Production rise (3-4 mb/d within 30 days): MEETS the item 6b target.

    Export/production ratio (spec target 1.6-2.1x, i.e. exports = production
    delta + FS drain, per specs/06 §10 item 6b): build C3 fix. The prior
    (C2) mechanism bounded FS drain only by spare corridor capacity and
    remaining stock, letting a single day's flow spike arbitrarily high once
    a large offtake-production gap opened — that reproduced a >20x ratio
    when compared as RATES (production_delta vs. cumulative fs_drained_total,
    a units mismatch: mb/d vs Mbbl) and still missed the 1.6-2.1x target
    even under a dimensionally-consistent comparison. FS_max_drain_rate
    (sourced, params.yaml, build C3) caps the drain at a loading/berth-
    limited rate, and the ratio is now computed as CUMULATIVE volume above
    baseline (Mbbl) over the episode — export volume (production's own
    cumulative excess + FS's cumulative drain) vs. production's cumulative
    excess alone — the correct unit comparison for 'how much extra barrels
    exported vs. produced over the window', matching the spec's own 6.5/3.5
    June-wedge framing (both cumulative-over-the-episode quantities, not a
    rate snapshot). Asserted directly, no widened tolerances.
    """
    restart_onset_days, restart_halflife_days, shutdown_lag_days = 10.0, 30.0, 10.0
    T_start, T_partial, BP_effective = 1.0, 11.0, 4.8
    partial_onset_days, partial_ramp_days = 5.0, 14.0
    FS_cap = 96.0
    FS_max_drain_rate = params["FS_max_drain_rate"]

    def offtake_at(t: float) -> float:
        if t < partial_onset_days:
            T = T_start
        elif t < partial_onset_days + partial_ramp_days:
            T = T_start + (T_partial - T_start) * (t - partial_onset_days) / partial_ramp_days
        else:
            T = T_partial
        return T + BP_effective

    P_gulf = P0 = 5.459354838709676
    target_baseline = offtake_at(0.0)
    FS = FS_cap
    direction, crossing_day = "neutral", 0.0
    cum_production_excess = 0.0
    cum_fs_drained = 0.0

    for day in range(1, 31):
        t = float(day)
        target = offtake_at(t)
        P_gulf, direction, crossing_day = production_ramp_step(
            t, P_gulf, target, target_baseline, direction, crossing_day,
            restart_onset_days, restart_halflife_days, shutdown_lag_days, 1.0,
        )
        FS, drain = floating_storage_step(FS, target, P_gulf, FS_cap, 1.0, FS_max_drain_rate)
        cum_production_excess += P_gulf - P0
        cum_fs_drained += drain

    production_delta = P_gulf - P0
    assert 3.0 <= production_delta <= 4.0, (
        f"expected production +3-4 mb/d within 30 days (June episode target), got {production_delta:.2f}"
    )

    export_production_ratio = (cum_production_excess + cum_fs_drained) / cum_production_excess
    assert 1.6 <= export_production_ratio <= 2.1, (
        f"expected the June-wedge export/production ratio (1.6-2.1x) at FS_max_drain_rate="
        f"{FS_max_drain_rate}, got {export_production_ratio:.3f} "
        f"(cum_production_excess={cum_production_excess:.2f} Mbbl, cum_fs_drained={cum_fs_drained:.2f} Mbbl)"
    )


# --- Item 6e: conservation / no negative states, branch-derived runs ---


def test_no_negative_states_full_de_escalation(params: dict[str, float]) -> None:
    branch_params = apply_scenario_branch(params, "full_de_escalation")
    result = run_simulation(
        branch_params, T_cal=200, dt=1.0,
        p_mkt_mode="exogenous", exogenous_p_mkt=_flat_p0_series(params, 200),
    )
    assert all(s.FS_remaining >= 0.0 for s in result.steps)
    assert all(s.FS_remaining <= params["FS_cap"] + 1e-6 for s in result.steps)
    assert all(s.B >= 0.0 for s in result.steps)
    assert all(s.P_gulf >= 0.0 for s in result.steps)


# --- FS / cape partition (rewritten from tests/test_coupling_c1.py — the
# include_floating_storage kwarg it used is retired; FS is now marker-driven,
# not a separate opt-in) ---


def test_fs_and_cape_ledgers_are_independent(params: dict[str, float]) -> None:
    """Toggling include_cape_routing on/off must not change FS's own
    trajectory — the two states never read or influence each other (FS is
    ALWAYS live for a branch-derived params dict since C2; there is no
    'FS-only vs cape-only' toggle to compare any more, only 'cape on vs
    off', both with FS live throughout)."""
    branch_params = apply_scenario_branch(params, "crisis2_baseline")
    p_mkt = _flat_p0_series(params, 60)

    fs_alone = run_simulation(
        branch_params, T_cal=60, dt=1.0, p_mkt_mode="exogenous", exogenous_p_mkt=p_mkt,
    )
    fs_and_cape = run_simulation(
        branch_params, T_cal=60, dt=1.0, p_mkt_mode="exogenous", exogenous_p_mkt=p_mkt,
        include_cape_routing=True, cape_stateful=True,
    )

    fs_trajectory_a = [s.FS_remaining for s in fs_alone.steps]
    fs_trajectory_b = [s.FS_remaining for s in fs_and_cape.steps]
    assert fs_trajectory_a == pytest.approx(fs_trajectory_b), (
        "FS ledger trajectory must be unaffected by whether the cape ledger is enabled"
    )
    # cape_remaining must be genuinely inert (flat at its static initial
    # value, same convention as FS_remaining when its own feature is off)
    # without include_cape_routing — it must not DEPLETE.
    assert all(s.cape_remaining == pytest.approx(params["cape_remaining"]) for s in fs_alone.steps)
    assert fs_and_cape.steps[-1].cape_remaining < fs_and_cape.steps[0].cape_remaining


# --- Item 5: escape date, INTERIM re-pin ---


def test_branch_d_escape_date_moved_from_c1_pin() -> None:
    """INTERIM re-pin (full band re-derivation is task C3): branch-d's
    central-cell escape date must no longer sit near the pre-C2 pinned
    value (day 240, 2027-03-06) — production coupling is expected to move
    it substantially ('the falsification fix landing', per this task's own
    item 5). Asserted as a directional/magnitude check, not a brittle exact
    day, since the C3 re-sweep may adjust the FS mechanism's own rate
    behavior (see test_june_replay_production_rise_shape's disclosed gap)."""
    from validation.escape_sweep import _prepared_params, run_cell

    _, params, T_cal, dt = _prepared_params()
    cell = run_cell(
        params, "full_de_escalation",
        T_ceiling=params["T_ceiling"], BP=params["BP_effective_crisis2"], T_cal=T_cal, dt=dt,
    )
    assert cell.escaped
    assert cell.escape_day is not None
    assert cell.escape_day < 100, (
        f"expected branch-d's escape date to move well earlier than the C1 pin (day 240), "
        f"got day {cell.escape_day}"
    )
