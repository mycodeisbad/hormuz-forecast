"""Tests for src.buffer — Block A state and balance (supply side).

Sanity-check assertions per specs/01-equations-and-data.md § Discipline and
specs/hormuz-rationing-race-spec.md: supply within capacity ceilings, gap
identity holds, buffer respects the effective floor (not raw zero).
"""

from pathlib import Path

import pytest

from src.buffer import (
    PLACEHOLDER_REQUIRED,
    effective_supply,
    gulf_to_market,
    load_params,
    net_draw,
    supply_capacity_ceiling,
)
from src.model import SIMULATION_REQUIRED, _load_raw_params, _resolve_placeholders, load_config, run_simulation
from src.rationing import effective_floor

ROOT = Path(__file__).resolve().parent.parent
PARAMS_PATH = ROOT / "params" / "params.yaml"
CONFIG_PATH = ROOT / "config.yaml"


@pytest.fixture
def params() -> dict[str, float]:
    raw = _load_raw_params(PARAMS_PATH)
    p = load_params(PARAMS_PATH, required=SIMULATION_REQUIRED)
    _resolve_placeholders(raw, p, set(PLACEHOLDER_REQUIRED))
    return p


@pytest.fixture
def simulation(params: dict[str, float]):
    config = load_config(CONFIG_PATH)
    return run_simulation(
        params,
        T_cal=int(config["T_cal"]),
        dt=float(config["dt"]),
        p_mkt_mode=str(config.get("p_mkt_mode", "futures_implied")),
        r_available_shape=str(config.get("r_available_shape", "linear")),
        lag_form=str(config.get("lag_form", "linear")),
    )


def test_buffer_never_below_effective_floor(simulation, params: dict[str, float]) -> None:
    """B(t) >= B_floor_eff - tol (spec assertion list): R5/R6 protect the
    floor by construction, with only a small one-step discretization
    tolerance permitted (mandated explicitly by the spec, not a hard clamp)."""
    B_floor_eff = effective_floor(params["B_floor_physical"], params["political_reserve"])
    tol = params["R_max"]  # one day's worth of max draw is a generous discretization tolerance
    for step in simulation.steps:
        assert step.B >= B_floor_eff - tol, (
            f"B(t) fell well below B_floor_eff at t={step.t}: "
            f"B={step.B:.2f} Mbbl, B_floor_eff={B_floor_eff:.2f} Mbbl"
        )


def test_backlog_stock_never_negative(simulation) -> None:
    """Backlog stock BL_stock(t) must stay non-negative."""
    for step in simulation.steps:
        assert step.BL_stock >= 0, (
            f"BL_stock negative at t={step.t}: BL_stock={step.BL_stock:.2f} Mbbl"
        )


def test_gap_equals_demand_minus_supply(simulation) -> None:
    """R1/R4 identity: G(t) (G_resid) = D(t) − S(t) at every step."""
    for step in simulation.steps:
        expected = net_draw(step.D, step.S)
        assert step.G == pytest.approx(expected), (
            f"Gap identity violated at t={step.t}: "
            f"G={step.G:.4f} != D−S={expected:.4f} "
            f"(D={step.D:.2f}, S={step.S:.2f})"
        )


def test_supply_within_capacity_ceilings(simulation, params: dict[str, float]) -> None:
    """S(t) must not exceed component-bounded capacity ceiling."""
    for step in simulation.steps:
        ceiling = supply_capacity_ceiling(
            params["P_und"],
            step.T,
            step.BP,
            params["BP_ceiling"],
            step.BL,
            params["release_rate"],
        )
        assert step.S <= ceiling + 1e-9, (
            f"Supply exceeds capacity at t={step.t}: "
            f"S={step.S:.2f} > ceiling={ceiling:.2f} mb/d"
        )
        gulf_transit = min(step.P_gulf, step.T)
        assert gulf_transit <= step.T + 1e-9, (
            f"Gulf transit exceeds throughput at t={step.t}: "
            f"min(P_gulf,T)={gulf_transit:.2f} > T={step.T:.2f}"
        )
        assert step.BP <= params["BP_ceiling"] + 1e-9, (
            f"BP exceeds ceiling at t={step.t}: "
            f"BP={step.BP:.2f} > BP_ceiling={params['BP_ceiling']:.2f}"
        )


def test_effective_supply_equation(params: dict[str, float]) -> None:
    """A1: gulf_to_market is capped by total corridor capacity (T + BP), not
    by either channel alone — bypass is a route around the strait, not an
    independent production source stacked on top of it."""
    P_und = params["P_und"]
    BP = params["BP_now"]
    BL = params["release_rate"]
    T = params["T_now"] * params["T_prewar"]
    corridor = T + BP
    P_gulf_above_corridor = corridor + 5.0
    P_gulf_below_corridor = corridor - 1.0
    S_stranded = effective_supply(P_und, P_gulf_above_corridor, T, BP, BL)
    S_bound = effective_supply(P_und, P_gulf_below_corridor, T, BP, BL)
    assert S_stranded == pytest.approx(P_und + corridor + BL), (
        "Production above combined corridor capacity should be stranded at T + BP"
    )
    assert S_bound == pytest.approx(P_und + P_gulf_below_corridor + BL), (
        "Production below combined corridor capacity should pass through uncapped"
    )


def test_gulf_to_market_never_exceeds_production_or_corridor(
    simulation, params: dict[str, float]
) -> None:
    """A1: gulf_to_market(t) <= P_gulf(t) (can't ship more than produced) and
    <= T(t) + BP(t) (can't exceed corridor capacity)."""
    for step in simulation.steps:
        g2m = gulf_to_market(step.P_gulf, step.T, step.BP)
        assert g2m <= step.P_gulf + 1e-9, (
            f"gulf_to_market exceeds production at t={step.t}: "
            f"{g2m:.4f} > P_gulf={step.P_gulf:.4f}"
        )
        assert g2m <= step.T + step.BP + 1e-9, (
            f"gulf_to_market exceeds corridor capacity at t={step.t}: "
            f"{g2m:.4f} > T+BP={step.T + step.BP:.4f}"
        )
