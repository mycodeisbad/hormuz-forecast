"""Tests for src.recovery — Block B recovery curves.

Sanity-check assertions per specs/01-equations-and-data.md § Discipline:
throughput capped below pre-war and gated by demining; bypass capped;
production capped by permanent-loss floor; flat demand destruction.
"""

from pathlib import Path

import pytest

from src.buffer import PLACEHOLDER_REQUIRED, load_params
from src.model import SIMULATION_REQUIRED, _load_raw_params, _resolve_placeholders, run_simulation, load_config
from src.recovery import (
    BLOCK_B_REQUIRED,
    bypass_BP,
    demand_destruction_delta_D,
    production_P_gulf,
    production_ceiling_mb_d,
    throughput_T,
    throughput_ceiling_mb_d,
)

ROOT = Path(__file__).resolve().parent.parent
PARAMS_PATH = ROOT / "params" / "params.yaml"
CONFIG_PATH = ROOT / "config.yaml"


@pytest.fixture
def params() -> dict[str, float]:
    return load_params(PARAMS_PATH, required=BLOCK_B_REQUIRED | {"T_prewar"})


@pytest.fixture
def simulation(params: dict[str, float]):
    config = load_config(CONFIG_PATH)
    raw = _load_raw_params(PARAMS_PATH)
    full_params = load_params(PARAMS_PATH, required=SIMULATION_REQUIRED)
    _resolve_placeholders(raw, full_params, set(PLACEHOLDER_REQUIRED))
    return run_simulation(
        full_params,
        T_cal=int(config["T_cal"]),
        dt=float(config["dt"]),
        p_mkt_mode=str(config.get("p_mkt_mode", "sanguine")),
    )


def test_throughput_never_exceeds_ceiling(params: dict[str, float]) -> None:
    """B1: T(t) ≤ T_ceiling × T_prewar and strictly below full pre-war."""
    T_max = throughput_ceiling_mb_d(params)
    T_prewar = params["T_prewar"]
    assert T_max < T_prewar, (
        f"T_ceiling must be below pre-war: ceiling={T_max:.2f} >= T_prewar={T_prewar:.2f}"
    )

    for day in range(0, 401):
        t = float(day)
        T = throughput_T(t, params)
        assert T <= T_max + 1e-9, (
            f"T exceeds ceiling at t={day}: T={T:.4f} > T_max={T_max:.4f} mb/d"
        )
        assert T <= T_prewar - 1e-9, (
            f"T reaches pre-war at t={day}: T={T:.4f} >= T_prewar={T_prewar:.4f}"
        )


def test_throughput_suppressed_until_demining(params: dict[str, float]) -> None:
    """B1: no central-channel rise before demining_days completes."""
    T_start = params["T_now"] * params["T_prewar"]
    demining = int(params["demining_days"])

    for day in range(demining):
        T = throughput_T(float(day), params)
        assert T == pytest.approx(T_start), (
            f"T should stay at T_start before demining at t={day}: "
            f"T={T:.4f} != T_start={T_start:.4f}"
        )

    T_after = throughput_T(float(demining + 1), params)
    assert T_after > T_start, (
        f"T should begin rising after demining gate t={demining}: "
        f"T({demining + 1})={T_after:.4f} <= T_start={T_start:.4f}"
    )


def test_bypass_never_exceeds_ceiling(params: dict[str, float]) -> None:
    """B3: BP(t) ≤ BP_ceiling."""
    ceiling = params["BP_ceiling"]
    for day in range(0, 401):
        BP = bypass_BP(float(day), params)
        assert BP <= ceiling + 1e-9, (
            f"BP exceeds ceiling at t={day}: BP={BP:.4f} > BP_ceiling={ceiling:.4f}"
        )


def test_production_never_exceeds_pre_war_minus_perm_loss(
    params: dict[str, float],
) -> None:
    """B2: P_gulf(t) ≤ P_gulf_prewar − perm_loss."""
    ceiling = production_ceiling_mb_d(params)
    assert ceiling < params["P_gulf_prewar"], (
        "perm_loss must keep ceiling strictly below pre-war production"
    )

    for day in range(0, 401):
        P = production_P_gulf(float(day), params)
        assert P <= ceiling + 1e-9, (
            f"P_gulf exceeds permanent-loss ceiling at t={day}: "
            f"P={P:.4f} > ceiling={ceiling:.4f}"
        )


def test_production_has_fast_and_slow_components(params: dict[str, float]) -> None:
    """B2: fast component rises on tau_fast scale after recovery_onset_day;
    slow tail adds further production over the longer ramp horizon.

    Timing is relative to recovery_onset_day, not t=0 — production stays flat
    at baseline_remaining during the pre-onset deterioration phase.
    """
    onset = params["recovery_onset_day"]
    baseline = production_P_gulf(0.0, params)
    early = production_P_gulf(onset + params["tau_fast"], params)
    late = production_P_gulf(onset + params["P_slow_ramp_days"], params)
    assert early > baseline, (
        f"Fast restart should add above baseline_remaining within tau_fast of onset: "
        f"P_gulf(onset+tau_fast)={early:.3f} <= baseline={baseline:.3f}"
    )
    assert late > early, "Slow tail should add production beyond fast component alone"


def test_demand_destruction_bounded_at_base(params: dict[str, float]) -> None:
    """B4: flat MVP haircut equals ΔD_base at all times."""
    base = params["delta_D_base"]
    for day in range(0, 401):
        delta_D = demand_destruction_delta_D(float(day), params)
        assert delta_D == pytest.approx(base), (
            f"ΔD not flat at t={day}: ΔD={delta_D:.4f} != ΔD_base={base:.4f}"
        )


def test_recovery_curves_drive_simulation(simulation) -> None:
    """Integrated check: recovery curves produce finite, non-negative flows."""
    for step in simulation.steps:
        assert step.T >= 0
        assert step.P_gulf >= 0
        assert step.BP >= 0
        assert step.delta_D_price >= 0


def test_production_starts_at_baseline_remaining(params: dict[str, float]) -> None:
    """B2: P_gulf(0) must start from the post-crisis baseline that never shut
    in, not from zero — within 10% of baseline_remaining."""
    baseline_remaining = params["P_gulf_prewar"] - (
        params["P_fast"] + params["P_slow"] + params["perm_loss"]
    )
    P0 = production_P_gulf(0.0, params)
    assert P0 == pytest.approx(baseline_remaining, rel=0.10), (
        f"P_gulf(0)={P0:.2f} not within 10% of baseline_remaining={baseline_remaining:.2f}"
    )


def test_baseline_balance_identity(params: dict[str, float]) -> None:
    """params.yaml invariant: P_und + P_gulf_prewar == D_base.

    Bypass (BP) is transit capacity inside gulf_to_market = min(P_gulf, T+BP),
    not an independent production source, so BP_prewar drops out of this
    identity entirely — it is not added to nor subtracted from either side.
    """
    full_params = load_params(PARAMS_PATH, required=BLOCK_B_REQUIRED | {"P_und", "D_base"})
    total = full_params["P_und"] + full_params["P_gulf_prewar"]
    assert total == pytest.approx(full_params["D_base"], rel=1e-3), (
        f"Baseline balance broken: P_und+P_gulf_prewar={total:.2f} "
        f"!= D_base={full_params['D_base']:.2f}"
    )


def test_shut_in_decomposition_within_peak_band(params: dict[str, float]) -> None:
    """params.yaml invariant: P_fast + P_slow + perm_loss within the 11-14 peak band."""
    shut_in_total = params["P_fast"] + params["P_slow"] + params["perm_loss"]
    assert 11.0 <= shut_in_total <= 14.0, (
        f"Shut-in decomposition out of band: P_fast+P_slow+perm_loss={shut_in_total:.2f} "
        "not in [11, 14]"
    )
