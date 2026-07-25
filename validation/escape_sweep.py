"""Module 0 re-init, part B — the escape-condition sweep (M0b, 2026-07-24,
specs/06-us-crisis2-architecture.md §2 Module 0 Corrections 2/3, §8 build
order step 4).

THE REGIME FLIP (restated here — this is the reason this sweep exists, not a
generic sensitivity scan): the crisis-2.0 baseline is PERMANENTLY
RATE-LIMITED. `G_resid` (~6.6 mb/d, RISING as cushions exhaust) exceeds
`R_available` (~2.47 mb/d, FALLING) from day 0 — `covered == R_available`
every single day, the buffer decays EXPONENTIALLY toward `B_floor_eff` with
NO trough (time constant ~= (B_taper_ref - B_floor_eff) / R_max ~= 126 days),
and physical rationing of ~4+ mb/d is the steady STATE, not a transient. A
direct structural consequence (documented in specs/06 §7, the M0a
"rate-limited buffer" finding): while `G_resid(t) > R_available(t)` holds,
`R_available(t)` is a function of `B(t)`, `B_floor_eff`, `B_taper_ref`, and
`R_max` ONLY — never of `G_resid` or any supply-side lever — so `B(t)`'s own
trajectory is INVARIANT to which scenario/branch/T-or-BP setting is run,
right up until (if ever) a scenario's `G_resid(t)` actually drops below that
shared, near-fixed `R_available(t)` curve. The question this sweep answers is
therefore no longer "when does trouble arrive" (it already has, at t=0) but
"WHICH corridor configurations let `G_resid` fall back below `R_available` —
i.e. escape the rate-limited regime" — and, since `P_gulf` (production) sits
far below the corridor's `T + BP` capacity across most of the grid, that
question resolves mostly to whether a branch/grid-cell combination is even
capable of moving `G_resid` at all (only when `T + BP` actually binds against
the depressed `P_gulf` does varying `T_ceiling`/`BP` change anything).

Price feedback is OFF: P_mkt is held flat at P0 (physical balance only) —
Module 2's isoelastic price block is not yet built (specs/06 §8 step 5), so a
mispricing-driven demand-destruction channel would be unsourced fiction here.

Grid: `T_ceiling` x `BP` (branch-specific BP axis — see `_bp_grid`), each
axis built from that param's own params.yaml band edges + central value (no
invented grid points), run across all three M0b scenario branches
(`src.model.SCENARIO_BRANCHES`). Per cell: steady-state physical-rationing
rate, escape Y/N, escape day + calendar date if Y, buffer level at escape (or
at the T_cal horizon if no escape).

Read-only: does not modify src/, params.yaml, or any equation.
"""

from __future__ import annotations

import datetime
from dataclasses import dataclass
from pathlib import Path

from src.buffer import CHINA_DECOMP_PLACEHOLDER_REQUIRED, PLACEHOLDER_REQUIRED
from src.model import (
    IEA_DEPLETING_REQUIRED,
    SCENARIO_BRANCHES,
    SIMULATION_REQUIRED,
    ROOT,
    _load_raw_params,
    _resolve_placeholders,
    apply_scenario_branch,
    load_params,
    run_simulation,
)

PARAMS_PATH = ROOT / "params" / "params.yaml"

# Calendar convention (pinned 2026-07-24, specs/06 §2 Init epoch subsection,
# M0a): crisis-2.0 simulated day t = 2026-07-09 + t.
CRISIS2_DAY0_CALENDAR_DATE = datetime.date(2026, 7, 9)

STEADY_STATE_WINDOW_DAYS = 30
ESCAPE_TOL = 1e-9


def crisis2_calendar_date(model_day: float) -> datetime.date:
    return CRISIS2_DAY0_CALENDAR_DATE + datetime.timedelta(days=round(model_day))


@dataclass
class CellResult:
    branch: str
    T_ceiling: float
    BP: float
    escaped: bool
    escape_day: int | None
    escape_date: datetime.date | None
    steady_state_rationing_mbd: float
    B_at_escape_or_horizon: float


def _band(raw: dict, key: str) -> tuple[float, float]:
    entry = raw.get(key)
    if entry is None or entry.get("band") is None:
        raise ValueError(f"params.yaml entry {key!r} has no band to build a grid from")
    lo, hi = entry["band"]
    return float(lo), float(hi)


def _t_ceiling_grid(raw: dict, params: dict[str, float]) -> list[float]:
    lo, hi = _band(raw, "T_ceiling")
    return sorted({lo, params["T_ceiling"], hi})


def _bp_grid(raw: dict, params: dict[str, float], branch: str) -> list[float]:
    """Branch-specific BP grid — BP_now's own band for baseline/recovery
    branches; the Yanbu-residual band (added to the fixed ADCOP leg) for the
    bab_al_mandab_closure branch, since that's the axis the blockade
    scenario actually varies (specs/06 §2 Correction 3)."""
    if branch == "bab_al_mandab_closure":
        lo, hi = _band(raw, "BP_yanbu_residual_blockade")
        adcop = params["BP_adcop_leg"]
        return sorted({adcop + lo, adcop + params["BP_yanbu_residual_blockade"], adcop + hi})
    lo, hi = _band(raw, "BP_now")
    return sorted({lo, params["BP_now"], hi})


def _prepared_params() -> tuple[dict, dict[str, float], int, float]:
    raw = _load_raw_params(PARAMS_PATH)
    params = load_params(PARAMS_PATH, required=SIMULATION_REQUIRED | IEA_DEPLETING_REQUIRED)
    _resolve_placeholders(raw, params, set(PLACEHOLDER_REQUIRED) | CHINA_DECOMP_PLACEHOLDER_REQUIRED)
    return raw, params, 365, 1.0


def find_escape_day(steps) -> int | None:
    """The escape condition, as its own pure/testable function: the first
    day t where G_resid(t) <= R_available(t) — the buffer's rate-limited
    regime (covered == R_available, physical_rationing > 0 every day) flips
    to stock-exhausted/no-rationing. `steps` is any sequence of objects
    exposing `.t`, `.G`, `.R_available` (duck-typed on src.buffer.StepState;
    a synthetic sequence works fine for tests)."""
    return next(
        (int(s.t) for s in steps if s.G <= s.R_available + ESCAPE_TOL), None
    )


def run_cell(params: dict[str, float], branch: str, T_ceiling: float, BP: float, T_cal: int, dt: float) -> CellResult:
    cell_params = apply_scenario_branch(params, branch)
    cell_params["T_ceiling"] = T_ceiling
    cell_params["BP_now"] = BP
    if branch == "bab_al_mandab_closure":
        # Keep the branch's flat-BP override (BP_ceiling==BP_now, BP_rate=0,
        # see apply_scenario_branch) consistent with THIS cell's grid value —
        # otherwise a grid BP above the branch's central-value BP_ceiling
        # would silently clamp back down.
        cell_params["BP_ceiling"] = BP

    flat_p_mkt = {t: cell_params["P0"] for t in range(T_cal + 1)}  # price feedback OFF

    result = run_simulation(
        cell_params, T_cal=T_cal, dt=dt,
        p_mkt_mode="exogenous", exogenous_p_mkt=flat_p_mkt,
        include_hidden_supply=True, include_iea_depleting=True,
        include_china_decomposition=True, include_cape_routing=True, cape_stateful=True,
    )

    escape_day = find_escape_day(result.steps)
    escaped = escape_day is not None

    window = result.steps[-STEADY_STATE_WINDOW_DAYS:]
    steady_state = sum(s.physical_rationing for s in window) / len(window)

    if escaped:
        B_ref = next(s.B for s in result.steps if int(s.t) == escape_day)
    else:
        B_ref = result.steps[-1].B

    return CellResult(
        branch=branch,
        T_ceiling=T_ceiling,
        BP=BP,
        escaped=escaped,
        escape_day=escape_day,
        escape_date=crisis2_calendar_date(escape_day) if escaped else None,
        steady_state_rationing_mbd=steady_state,
        B_at_escape_or_horizon=B_ref,
    )


def run_sweep() -> list[CellResult]:
    raw, params, T_cal, dt = _prepared_params()
    results: list[CellResult] = []
    for branch in sorted(SCENARIO_BRANCHES):
        t_grid = _t_ceiling_grid(raw, params)
        bp_grid = _bp_grid(raw, params, branch)
        for T_ceiling in t_grid:
            for BP in bp_grid:
                results.append(run_cell(params, branch, T_ceiling, BP, T_cal, dt))
    return results


def _print_table(results: list[CellResult]) -> None:
    header = f"{'branch':<24}{'T_ceiling':>10}{'BP':>8}{'escape':>8}{'esc_day':>9}{'esc_date':>12}{'rationing(mb/d)':>17}{'B@ref(Mbbl)':>13}"
    print(header)
    print("-" * len(header))
    for r in results:
        print(
            f"{r.branch:<24}{r.T_ceiling:>10.3f}{r.BP:>8.2f}{('Y' if r.escaped else 'N'):>8}"
            f"{(r.escape_day if r.escape_day is not None else '-'):>9}"
            f"{(r.escape_date.isoformat() if r.escape_date else '-'):>12}"
            f"{r.steady_state_rationing_mbd:>17.3f}{r.B_at_escape_or_horizon:>13.1f}"
        )


def main() -> None:
    print("=" * 120)
    print("Escape-condition sweep (M0b) — T_ceiling x BP grid, all three scenario branches")
    print("Price feedback OFF (P_mkt flat at P0) — physical balance only, pending Module 2.")
    print("=" * 120)
    results = run_sweep()
    _print_table(results)
    escaped = [r for r in results if r.escaped]
    print()
    print(f"Escaped cells: {len(escaped)} / {len(results)}")
    if escaped:
        earliest = min(escaped, key=lambda r: r.escape_day)
        print(
            f"Earliest escape: branch={earliest.branch} T_ceiling={earliest.T_ceiling:.3f} "
            f"BP={earliest.BP:.2f} -> day {earliest.escape_day} ({earliest.escape_date})"
        )
    else:
        print("No cell in this grid escapes the rate-limited regime within the T_cal horizon.")


if __name__ == "__main__":
    main()
