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
    CAPE_ROUTING_REQUIRED,
    bypass_BP,
    cape_routing_flow,
    production_P_gulf,
    production_ceiling_mb_d,
    throughput_T,
    throughput_ceiling_mb_d,
)
from tests.conftest import sanguine_series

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
        p_mkt_mode=str(config.get("p_mkt_mode", "futures_implied")),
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
    """B1: no central-channel rise before demining_days completes.

    T_start computed the SAME way throughput_T itself does (2026-07-29
    evidence-hierarchy-inversion fix, specs/06 §6): T_now_crisis2*T_prewar
    (sourced) takes top priority when T_now_crisis2 is present, then
    T_init_mbd, then the legacy T_now*T_prewar — the live params.yaml
    carries T_now_crisis2, so hardcoding a stale priority order here would
    silently test the wrong T_start.
    """
    if "T_now_crisis2" in params:
        T_start = params["T_now_crisis2"] * params["T_prewar"]
    else:
        T_start = params.get("T_init_mbd", params["T_now"] * params["T_prewar"])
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


# TOMBSTONE (2026-07-24): test_demand_destruction_bounded_at_base removed —
# demand_destruction_delta_D and delta_D_base CUT per
# specs/06-us-crisis2-architecture.md §4 (cut list). Preserved at tag v1.0-benign-wrap.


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


# ── Cape-routing flow tests ───────────────────────────────────────────────────

@pytest.fixture
def cape_params() -> dict[str, float]:
    """Minimal params dict for cape_routing_flow."""
    return {
        "cape_routing_mbbl": 290.0,
        "cape_arrival_start_day": 125.0,
        "cape_arrival_duration_days": 90.0,
    }


def test_cape_routing_zero_before_window(cape_params: dict[str, float]) -> None:
    """Flow is zero before the arrival window opens."""
    for t in [0.0, 35.0, 100.0, 124.9]:
        assert cape_routing_flow(t, cape_params) == pytest.approx(0.0), (
            f"Expected zero before window at t={t}"
        )


def test_cape_routing_zero_after_window(cape_params: dict[str, float]) -> None:
    """Flow is zero after the arrival window closes."""
    end = cape_params["cape_arrival_start_day"] + cape_params["cape_arrival_duration_days"]
    for t in [end, end + 1.0, 300.0, 365.0]:
        assert cape_routing_flow(t, cape_params) == pytest.approx(0.0), (
            f"Expected zero after window at t={t}"
        )


def test_cape_routing_uniform_in_window(cape_params: dict[str, float]) -> None:
    """Flow is constant (uniform) inside the arrival window."""
    expected_rate = cape_params["cape_routing_mbbl"] / cape_params["cape_arrival_duration_days"]
    start = cape_params["cape_arrival_start_day"]
    dur   = cape_params["cape_arrival_duration_days"]
    for t in [start, start + 1.0, start + dur / 2, start + dur - 1.0]:
        assert cape_routing_flow(t, cape_params) == pytest.approx(expected_rate, rel=1e-9), (
            f"Expected uniform rate {expected_rate:.4f} at t={t}"
        )


def test_cape_routing_total_volume_over_window(cape_params: dict[str, float]) -> None:
    """Summing daily flows over the window must recover the total volume (dt=1)."""
    start = int(cape_params["cape_arrival_start_day"])
    dur   = int(cape_params["cape_arrival_duration_days"])
    total = sum(cape_routing_flow(float(t), cape_params) for t in range(start, start + dur))
    assert abs(total - cape_params["cape_routing_mbbl"]) < 1e-6, (
        f"Volume mismatch: integrated {total:.3f} != {cape_params['cape_routing_mbbl']:.3f}"
    )


def test_cape_routing_zero_if_disabled(cape_params: dict[str, float]) -> None:
    """Disabled (volume=0) returns zero at all times."""
    p0 = dict(cape_params); p0["cape_routing_mbbl"] = 0.0
    for t in [125.0, 160.0, 200.0]:
        assert cape_routing_flow(t, p0) == pytest.approx(0.0)


def test_cape_routing_params_in_params_yaml() -> None:
    """CAPE_ROUTING_REQUIRED params must all be present with values in params.yaml."""
    raw = _load_raw_params(PARAMS_PATH)
    for key in CAPE_ROUTING_REQUIRED:
        assert key in raw, f"Missing cape routing param: {key!r}"
        assert raw[key].get("value") is not None, f"{key!r} has null value — must be sourced"


def test_cape_routing_does_not_increase_q2_supply() -> None:
    """Cape routing window starts at cape_arrival_start_day; days before that
    must have identical supply whether cape routing is enabled or not."""
    raw = _load_raw_params(PARAMS_PATH)
    full_params = load_params(PARAMS_PATH, required=SIMULATION_REQUIRED)
    _resolve_placeholders(raw, full_params, set(PLACEHOLDER_REQUIRED))
    cfg = load_config(CONFIG_PATH)
    T_cal = int(cfg["T_cal"])
    sim_kw = dict(
        T_cal=T_cal, dt=float(cfg["dt"]), p_mkt_mode="exogenous",
        exogenous_p_mkt=sanguine_series(full_params["P0"], T_cal),
    )
    res_no_cape   = run_simulation(full_params, **sim_kw, include_cape_routing=False)
    res_with_cape = run_simulation(full_params, **sim_kw, include_cape_routing=True)
    cape_start = int(full_params["cape_arrival_start_day"])
    for day in range(35, cape_start):  # strictly before pulse onset
        s_nc = res_no_cape.steps[day].S
        s_wc = res_with_cape.steps[day].S
        assert s_nc == pytest.approx(s_wc, abs=1e-9), (
            f"Supply differs at day {day} (before cape start={cape_start}): "
            f"no_cape={s_nc:.4f} vs cape={s_wc:.4f}"
        )


def test_cape_routing_increases_q3_supply_vs_no_cape() -> None:
    """Cape routing must REDUCE Q3 G_resid (add supply, draw less from buffer)."""
    raw = _load_raw_params(PARAMS_PATH)
    full_params = load_params(PARAMS_PATH, required=SIMULATION_REQUIRED)
    _resolve_placeholders(raw, full_params, set(PLACEHOLDER_REQUIRED))
    cfg = load_config(CONFIG_PATH)
    T_cal = int(cfg["T_cal"])
    sim_kw = dict(
        T_cal=T_cal, dt=float(cfg["dt"]), p_mkt_mode="exogenous",
        exogenous_p_mkt=sanguine_series(full_params["P0"], T_cal),
    )
    res_no_cape   = run_simulation(full_params, **sim_kw, include_cape_routing=False)
    res_with_cape = run_simulation(full_params, **sim_kw, include_cape_routing=True)
    Q3 = range(126, 218)
    g_no_cape   = sum(res_no_cape.steps[d].G   for d in Q3) / len(Q3)
    g_with_cape = sum(res_with_cape.steps[d].G for d in Q3) / len(Q3)
    assert g_with_cape < g_no_cape, (
        f"Cape routing should reduce Q3 G_resid: no_cape={g_no_cape:.3f} vs cape={g_with_cape:.3f}"
    )
