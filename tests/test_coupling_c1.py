"""Tests for coupling build C1 (specs/06-us-crisis2-architecture.md §10,
'Corridor-production coupling and two-stage recovery (v2)') — the two-stage
corridor recovery mechanism (§10 item 2) and the floating-storage passthrough
ledger (§10 item 4). P_gulf stays exogenous in this build; production
coupling (§10 §1/§3) is task C2.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from src.buffer import PLACEHOLDER_REQUIRED
from src.model import (
    SCENARIO_BRANCHES,
    SIMULATION_REQUIRED,
    _load_raw_params,
    _resolve_placeholders,
    apply_scenario_branch,
    load_params,
    run_simulation,
)
from src.recovery import corridor_stage_label, floating_storage_step, throughput_T_two_stage

ROOT = Path(__file__).resolve().parent.parent
PARAMS_PATH = ROOT / "params" / "params.yaml"


@pytest.fixture
def params() -> dict[str, float]:
    raw = _load_raw_params(PARAMS_PATH)
    p = load_params(PARAMS_PATH, required=SIMULATION_REQUIRED)
    _resolve_placeholders(raw, p, set(PLACEHOLDER_REQUIRED))
    return p


@pytest.fixture
def branch_d_params(params: dict[str, float]) -> dict[str, float]:
    return apply_scenario_branch(params, "full_de_escalation")


# --- Branch-c retirement ---


def test_throughput_recovery_branch_retired_raises(params: dict[str, float]) -> None:
    """throughput_recovery (branch c) is RETIRED (coupling build C1,
    specs/06 §10) — apply_scenario_branch must raise, not silently apply a
    stale overlay."""
    assert "throughput_recovery" not in SCENARIO_BRANCHES
    with pytest.raises(ValueError, match="throughput_recovery"):
        apply_scenario_branch(params, "throughput_recovery")


def test_scenario_branches_has_exactly_three_members() -> None:
    assert SCENARIO_BRANCHES == frozenset({"crisis2_baseline", "bab_al_mandab_closure", "full_de_escalation"})


# --- Two-stage corridor recovery: stage timing ---


def test_stage1_onset_precedes_demining_days(branch_d_params: dict[str, float]) -> None:
    """The falsification fix, asserted directly: stage-1 onset
    (trigger + partial_onset_days) must land BEFORE demining_days — route
    substitution is ungated, per docs/event_ledger.yaml EV-2026-07-09-01."""
    trigger = branch_d_params["deescalation_trigger_day_crisis2"]
    stage1_onset = trigger + branch_d_params["partial_onset_days"]
    assert stage1_onset < trigger + branch_d_params["demining_days"]


def test_T_holds_at_start_before_stage1_onset(branch_d_params: dict[str, float]) -> None:
    """Before stage-1 onset, T must still equal T_start (no premature ramp)."""
    trigger = branch_d_params["deescalation_trigger_day_crisis2"]
    onset = trigger + branch_d_params["partial_onset_days"]
    T_start = branch_d_params["T_now_crisis2"] * branch_d_params["T_prewar"]
    for t in [trigger, onset - 1.0, onset - 0.01]:
        assert throughput_T_two_stage(t, branch_d_params) == pytest.approx(T_start)


def test_stage2_never_starts_before_demining_days(branch_d_params: dict[str, float]) -> None:
    """Stage 2 (the increment above T_partial_ceiling) must never move T
    above the stage-1/partial ceiling before demining_days completes."""
    trigger = branch_d_params["deescalation_trigger_day_crisis2"]
    stage2_start = trigger + branch_d_params["demining_days"]
    T_partial = branch_d_params["T_partial_ceiling"] * branch_d_params["T_prewar"]
    for t in [trigger, stage2_start - 1.0, stage2_start - 0.01]:
        assert throughput_T_two_stage(t, branch_d_params) <= T_partial + 1e-9


def test_T_reaches_partial_ceiling_by_stage1_complete(branch_d_params: dict[str, float]) -> None:
    """Stage 1 alone (before demining_days, held fixed at a large enough
    horizon by construction — the sourced bands never let partial_onset_days
    + partial_ramp_days exceed demining_days) must reach T_partial_ceiling."""
    trigger = branch_d_params["deescalation_trigger_day_crisis2"]
    stage1_complete = trigger + branch_d_params["partial_onset_days"] + branch_d_params["partial_ramp_days"]
    T_partial = branch_d_params["T_partial_ceiling"] * branch_d_params["T_prewar"]
    assert throughput_T_two_stage(stage1_complete, branch_d_params) == pytest.approx(T_partial)


def test_T_monotone_non_decreasing_through_both_stages(branch_d_params: dict[str, float]) -> None:
    """T(t) must never decrease across the two-stage ramp, day 0 through the
    model horizon."""
    values = [throughput_T_two_stage(float(t), branch_d_params) for t in range(0, 366, 5)]
    assert values == sorted(values)


def test_T_reaches_full_ceiling_late_in_horizon(branch_d_params: dict[str, float]) -> None:
    """Stage 2's exponential approach should have closed most of the
    distance to T_ceiling by day 365 (same T_rate-driven shape as the
    legacy single-gate ramp, just anchored at T_partial instead of T_start)."""
    T_end = branch_d_params["T_ceiling"] * branch_d_params["T_prewar"]
    late = throughput_T_two_stage(365.0, branch_d_params)
    assert late < T_end  # exponential approach never exactly reaches the ceiling
    assert late > branch_d_params["T_partial_ceiling"] * branch_d_params["T_prewar"]


def test_corridor_stage_label_sequence(branch_d_params: dict[str, float]) -> None:
    trigger = branch_d_params["deescalation_trigger_day_crisis2"]
    onset = trigger + branch_d_params["partial_onset_days"]
    stage2_start = trigger + branch_d_params["demining_days"]
    assert corridor_stage_label(trigger, branch_d_params) == "flat"
    assert corridor_stage_label(onset, branch_d_params) == "stage1"
    assert corridor_stage_label(stage2_start, branch_d_params) == "stage2"


# --- Floating-storage ledger: conservation, self-extinction, absorption ---


def test_floating_storage_drains_and_never_goes_negative() -> None:
    remaining = 23.0
    day = 0
    seen_zero = None
    while day < 60:
        remaining, flow = floating_storage_step(remaining, corridor_capacity=13.8, P_gulf=5.459, FS_cap=96.0, dt=1.0)
        assert remaining >= 0.0
        assert flow >= 0.0
        if remaining == 0.0 and seen_zero is None:
            seen_zero = day + 1
            break
        day += 1
    assert seen_zero is not None, "FS ledger never reached exactly 0 within 60 days"


def test_floating_storage_absorbs_and_never_exceeds_cap() -> None:
    """When production exceeds corridor capacity, FS absorbs the excess
    (bookkeeping only) — capped at FS_cap, never negative flow to S."""
    remaining = 23.0
    FS_cap = 96.0
    for _ in range(200):
        remaining, flow = floating_storage_step(remaining, corridor_capacity=1.0, P_gulf=10.0, FS_cap=FS_cap, dt=1.0)
        assert flow == 0.0  # absorbing, never drains
        assert remaining <= FS_cap
    assert remaining == pytest.approx(FS_cap)


def test_floating_storage_zero_flow_when_disabled(params: dict[str, float]) -> None:
    """include_floating_storage=False (the default, every pre-C1 caller):
    zero effect on S(t) — FS_remaining reports the static FS_init value all
    run, exactly like cape_remaining/iea_committed_remaining report their
    static initial value when their own depleting flags are off."""
    branch_params = apply_scenario_branch(params, "crisis2_baseline")
    result = run_simulation(
        branch_params, T_cal=30, dt=1.0,
        p_mkt_mode="exogenous", exogenous_p_mkt={d: params["P0"] for d in range(31)},
    )
    assert all(s.FS_remaining == pytest.approx(params["FS_init"]) for s in result.steps)


# --- FS / cape partition: never double-count the same barrels ---


def test_fs_and_cape_ledgers_are_independent(params: dict[str, float]) -> None:
    """Toggling include_floating_storage on/off must not change the cape
    ledger's trajectory, and toggling cape on/off must not change FS's own
    trajectory — the two states never read or influence each other."""
    branch_params = apply_scenario_branch(params, "crisis2_baseline")
    p_mkt = {d: params["P0"] for d in range(61)}

    cape_only = run_simulation(
        branch_params, T_cal=60, dt=1.0, p_mkt_mode="exogenous", exogenous_p_mkt=p_mkt,
        include_cape_routing=True, cape_stateful=True,
    )
    cape_and_fs = run_simulation(
        branch_params, T_cal=60, dt=1.0, p_mkt_mode="exogenous", exogenous_p_mkt=p_mkt,
        include_cape_routing=True, cape_stateful=True, include_floating_storage=True,
    )
    fs_only = run_simulation(
        branch_params, T_cal=60, dt=1.0, p_mkt_mode="exogenous", exogenous_p_mkt=p_mkt,
        include_floating_storage=True,
    )

    cape_trajectory_a = [s.cape_remaining for s in cape_only.steps]
    cape_trajectory_b = [s.cape_remaining for s in cape_and_fs.steps]
    assert cape_trajectory_a == pytest.approx(cape_trajectory_b), (
        "cape ledger trajectory must be unaffected by whether FS is enabled"
    )

    fs_trajectory_a = [s.FS_remaining for s in fs_only.steps]
    fs_trajectory_b = [s.FS_remaining for s in cape_and_fs.steps]
    assert fs_trajectory_a == pytest.approx(fs_trajectory_b), (
        "FS ledger trajectory must be unaffected by whether the cape ledger is enabled"
    )


# --- Continuity: crisis2_baseline (no trigger) must be byte-for-bit unchanged ---

_BASELINE_PINS = {
    0: {"B": 1226.511101, "G": 11.289313, "T": 1.000000},
    100: {"B": 1056.642138, "G": 11.738609, "T": 1.000000},
    300: {"B": 945.424773, "G": 11.786502, "T": 1.000000},
    365: {"B": 933.944087, "G": 11.701177, "T": 1.000000},
}


def test_crisis2_baseline_continuity_unchanged_by_C1(params: dict[str, float]) -> None:
    """Pinned against the actual pre-C1 mechanism (crisis2_baseline never
    sets the `_scenario_branch=full_de_escalation` marker, so
    _block_b_curves keeps calling the legacy single-gate throughput_T
    unchanged, and include_floating_storage defaults False) — C1 must not
    move a single digit of the baseline headline run. dt=1 exogenous P_mkt=
    P0 (no price feedback) isolates the physical mechanism from any P_mkt
    scenario choice."""
    branch_params = apply_scenario_branch(params, "crisis2_baseline")
    result = run_simulation(
        branch_params, T_cal=365, dt=1.0,
        p_mkt_mode="exogenous", exogenous_p_mkt={d: params["P0"] for d in range(366)},
    )
    by_day = {int(s.t): s for s in result.steps}
    for day, pins in _BASELINE_PINS.items():
        step = by_day[day]
        assert step.B == pytest.approx(pins["B"], abs=1e-4), f"day {day} B regressed"
        assert step.G == pytest.approx(pins["G"], abs=1e-4), f"day {day} G regressed"
        assert step.T == pytest.approx(pins["T"], abs=1e-4), f"day {day} T regressed"
        assert step.FS_remaining == pytest.approx(params["FS_init"]), f"day {day} FS should be inert (feature off)"
        assert step.corridor_stage == "flat"
