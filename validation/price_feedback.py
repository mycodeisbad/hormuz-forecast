"""Module 2, part B — price feedback wired into the four scenario branches,
the P_mkt scenario dimension, and the quantity-space headline (M2b build,
2026-07-25, specs/06-us-crisis2-architecture.md §2 Module 2).

WHAT THIS ADDS ON TOP OF M2A: M2a built the isoelastic P_star form and dual
guard as a standalone mechanism (src/price.py) and wired it into the
headline `make run` output. This module wires that SAME mechanism into the
four M0b scenario branches (`src.model.apply_scenario_branch`) with an
explicit P_MKT_SCENARIOS dimension (all SCENARIO INPUTS, never forecasts —
futures anchors end at day 15 = 2026-07-24; everything beyond that day is an
assumption, not a forecast, per specs/06 §1b/§6), reports the
QUANTITY-SPACE headline (`unavoidable_rationing`) rather than a price-space
one, quantifies the price-feedback-ON vs OFF shift on the branch-d escape
finding, and adds the CPC/Kazakhstan disruption as an explicit, provisional
scenario overlay (not a baseline param edit).

BRANCHES (`src.model.SCENARIO_BRANCHES`, per apply_scenario_branch's own
docstring order): (a) crisis2_baseline, (b) bab_al_mandab_closure,
(d) full_de_escalation. Branch (c) throughput_recovery is RETIRED (coupling
build C1, 2026-08-11, specs/06 §10 — see validation/escape_sweep.py's own
tombstone note). Branches a/b never escape the rate-limited regime under any
P_mkt scenario in or beyond historical experience (see
assert_rate_limited_for_non_escaping_branches) — branch d is the only one
whose coupled production restart is strong enough to flip the regime at all,
per the M0b-2 finding (now running the two-stage corridor mechanism, C1,
with P_gulf still exogenous).

Read-only: does not modify src/, params.yaml, or any equation.
"""

from __future__ import annotations

import datetime
from dataclasses import dataclass, field

from src.buffer import CHINA_DECOMP_PLACEHOLDER_REQUIRED, PLACEHOLDER_REQUIRED
from src.model import (
    IEA_DEPLETING_REQUIRED,
    ROOT,
    SCENARIO_BRANCHES,
    SIMULATION_REQUIRED,
    _load_raw_params,
    _resolve_placeholders,
    apply_cpc_disruption_overlay,
    apply_scenario_branch,
    flat_price_series,
    load_params,
    run_simulation,
)
from validation.escape_sweep import (
    crisis2_calendar_date,
    find_escape_day,
    find_surplus_day,
    rationing_days_until,
)

PARAMS_PATH = ROOT / "params" / "params.yaml"

# P_mkt scenario dimension (specs/06 §2 Module 2) — all SCENARIO INPUTS,
# never forecasts (specs/06 §1b, §6 "No P_mkt forecasts anywhere"). Futures
# anchors (params.yaml futures_anchor_day_*/price_*) end at day 15
# (2026-07-24); everything after that day, in every one of these scenarios,
# is an assumption, not an extension of the observed curve.
P_MKT_SCENARIOS: dict[str, float] = {
    "flat_hold": 97.0,       # current implementation (day-15 settle) sustained — the operative baseline
    "elevated": 120.0,
    "extreme": 150.0,
    "guard_ceiling": 222.0,  # upper reference only — the largest price inside historical experience
}

# Branches that never escape the rate-limited regime, per the M0b-2 finding
# (branch d's coupled production restart is the only lever strong enough).
# throughput_recovery (branch c) RETIRED, coupling build C1 (specs/06 §10) —
# see validation/escape_sweep.py's tombstone note.
NON_ESCAPING_BRANCHES = ("crisis2_baseline", "bab_al_mandab_closure")

REPORT_DAYS: tuple[int, ...] = (0, 30, 90, 180, 365)
STEADY_STATE_WINDOW_DAYS = 30


def _prepared_params() -> tuple[dict, dict[str, float], int, float]:
    raw = _load_raw_params(PARAMS_PATH)
    params = load_params(PARAMS_PATH, required=SIMULATION_REQUIRED | IEA_DEPLETING_REQUIRED)
    _resolve_placeholders(raw, params, set(PLACEHOLDER_REQUIRED) | CHINA_DECOMP_PLACEHOLDER_REQUIRED)
    return raw, params, 365, 1.0


def run_branch_scenario(
    params: dict[str, float], branch: str, level: float, T_cal: int, dt: float,
    *, cpc_overlay: bool = False,
):
    """Run one (branch, P_mkt level) cell with price feedback ON (isoelastic
    form) at the branch's own central T_ceiling/BP_now (no grid sweep here —
    see validation/escape_sweep.py for the T_ceiling x BP grid)."""
    branch_params = apply_scenario_branch(params, branch)
    if cpc_overlay:
        branch_params = apply_cpc_disruption_overlay(branch_params)
    price_series = flat_price_series(level, T_cal)
    return run_simulation(
        branch_params, T_cal=T_cal, dt=dt,
        p_mkt_mode="exogenous", exogenous_p_mkt=price_series, price_star_form="isoelastic",
        include_hidden_supply=True, include_iea_depleting=True,
        include_china_decomposition=True, include_cape_routing=True, cape_stateful=True,
    )


@dataclass
class ScenarioRow:
    branch: str
    p_mkt_scenario: str
    p_mkt_level: float
    delta_D_price_by_day: dict[int, float] = field(default_factory=dict)
    delta_D_price_steady_state: float = 0.0
    unavoidable_rationing_by_day: dict[int, float] = field(default_factory=dict)
    gap_by_day: dict[int, float] = field(default_factory=dict)  # G_raw - R_available (reference)
    rate_limited_every_day: bool = True  # G_resid > R_available every day (branches a/b/c)


def summarize(result, branch: str, level_name: str, level: float) -> ScenarioRow:
    by_day = {int(s.t): s for s in result.steps}
    return ScenarioRow(
        branch=branch,
        p_mkt_scenario=level_name,
        p_mkt_level=level,
        delta_D_price_by_day={d: by_day[d].delta_D_price for d in REPORT_DAYS if d in by_day},
        delta_D_price_steady_state=(
            sum(s.delta_D_price for s in result.steps[-STEADY_STATE_WINDOW_DAYS:])
            / len(result.steps[-STEADY_STATE_WINDOW_DAYS:])
        ),
        unavoidable_rationing_by_day={d: by_day[d].unavoidable_rationing for d in REPORT_DAYS if d in by_day},
        gap_by_day={d: by_day[d].G_raw - by_day[d].R_available for d in REPORT_DAYS if d in by_day},
        rate_limited_every_day=all(s.G > s.R_available for s in result.steps),
    )


def branch_x_pmkt_table() -> tuple[list[ScenarioRow], dict[tuple[str, str], list]]:
    """The full 4-branch x 4-P_mkt-scenario grid, price feedback ON."""
    _, params, T_cal, dt = _prepared_params()
    rows: list[ScenarioRow] = []
    steps_by_cell: dict[tuple[str, str], list] = {}
    for branch in sorted(SCENARIO_BRANCHES):
        for level_name, level in P_MKT_SCENARIOS.items():
            result = run_branch_scenario(params, branch, level, T_cal, dt)
            rows.append(summarize(result, branch, level_name, level))
            steps_by_cell[(branch, level_name)] = result.steps
    return rows, steps_by_cell


def assert_rate_limited_for_non_escaping_branches(rows: list[ScenarioRow]) -> None:
    """Item 4's headline structural assertion: no P_mkt scenario in or
    beyond historical experience exits the rate-limited regime for branches
    a/b/c. Raises AssertionError with the offending row if violated —
    derived from the actual run, never hardcoded."""
    violations = [
        row for row in rows
        if row.branch in NON_ESCAPING_BRANCHES and not row.rate_limited_every_day
    ]
    if violations:
        raise AssertionError(
            f"Expected G_resid > R_available every day for branches {NON_ESCAPING_BRANCHES} "
            f"under every P_mkt scenario; violated by: "
            f"{[(r.branch, r.p_mkt_scenario) for r in violations]}"
        )


@dataclass
class EscapeFeedbackDelta:
    escape_day_off: int | None
    escape_day_on: int | None
    surplus_day_off: int | None
    surplus_day_on: int | None
    escape_date_off: datetime.date | None
    escape_date_on: datetime.date | None
    surplus_date_off: datetime.date | None
    surplus_date_on: datetime.date | None
    shift_days: int | None  # escape_day_on - escape_day_off, None if either side never escapes


def escape_feedback_delta() -> EscapeFeedbackDelta:
    """Branch-d central cell (T_ceiling, BP_now at their own params.yaml
    central values), price feedback OFF (P_mkt flat at P0, the prior
    escape_sweep.py/escape_sensitivity.py convention) vs ON (isoelastic,
    flat_hold $97) — the direct before/after comparison against the
    feedback-OFF baseline transcribed into params.yaml
    (escape_date_band_central_day = 259 / 2027-03-25, band [208, 330])."""
    _, params, T_cal, dt = _prepared_params()
    branch_params = apply_scenario_branch(params, "full_de_escalation")

    flat_p0 = flat_price_series(branch_params["P0"], T_cal)
    result_off = run_simulation(
        branch_params, T_cal=T_cal, dt=dt,
        p_mkt_mode="exogenous", exogenous_p_mkt=flat_p0,
        include_hidden_supply=True, include_iea_depleting=True,
        include_china_decomposition=True, include_cape_routing=True, cape_stateful=True,
    )
    result_on = run_branch_scenario(params, "full_de_escalation", P_MKT_SCENARIOS["flat_hold"], T_cal, dt)

    escape_off = find_escape_day(result_off.steps)
    escape_on = find_escape_day(result_on.steps)
    surplus_off = find_surplus_day(result_off.steps)
    surplus_on = find_surplus_day(result_on.steps)

    return EscapeFeedbackDelta(
        escape_day_off=escape_off, escape_day_on=escape_on,
        surplus_day_off=surplus_off, surplus_day_on=surplus_on,
        escape_date_off=crisis2_calendar_date(escape_off) if escape_off is not None else None,
        escape_date_on=crisis2_calendar_date(escape_on) if escape_on is not None else None,
        surplus_date_off=crisis2_calendar_date(surplus_off) if surplus_off is not None else None,
        surplus_date_on=crisis2_calendar_date(surplus_on) if surplus_on is not None else None,
        shift_days=(escape_on - escape_off) if (escape_on is not None and escape_off is not None) else None,
    )


@dataclass
class CpcOverlayRow:
    branch: str
    p_mkt_scenario: str
    gap_day0_without: float
    gap_day0_with: float
    gap_increase: float  # should equal cpc_disruption_p_und_reduction_mbd exactly
    escape_day_without: int | None
    escape_day_with: int | None
    escape_shift_days: int | None


def cpc_overlay_row(branch: str = "full_de_escalation", p_mkt_scenario: str = "flat_hold") -> CpcOverlayRow:
    """The CPC/Kazakhstan disruption as an additional sweep row (item 6) —
    applied on top of `branch`'s central cell, price feedback ON. Reports
    the gap increase (should equal cpc_disruption_p_und_reduction_mbd
    exactly, since P_und feeds S linearly and G_raw = effective_D_base - S)
    and the escape/surplus shift. Does NOT edit P_und's baseline value —
    see apply_cpc_disruption_overlay."""
    _, params, T_cal, dt = _prepared_params()
    level = P_MKT_SCENARIOS[p_mkt_scenario]

    result_without = run_branch_scenario(params, branch, level, T_cal, dt, cpc_overlay=False)
    result_with = run_branch_scenario(params, branch, level, T_cal, dt, cpc_overlay=True)

    gap_without = result_without.steps[0].G_raw - result_without.steps[0].R_available
    gap_with = result_with.steps[0].G_raw - result_with.steps[0].R_available

    escape_without = find_escape_day(result_without.steps)
    escape_with = find_escape_day(result_with.steps)

    return CpcOverlayRow(
        branch=branch,
        p_mkt_scenario=p_mkt_scenario,
        gap_day0_without=gap_without,
        gap_day0_with=gap_with,
        gap_increase=gap_with - gap_without,
        escape_day_without=escape_without,
        escape_day_with=escape_with,
        escape_shift_days=(escape_with - escape_without) if (escape_with is not None and escape_without is not None) else None,
    )


def _fmt(v) -> str:
    if v is None:
        return "-"
    if isinstance(v, datetime.date):
        return v.isoformat()
    if isinstance(v, float):
        return f"{v:.3f}"
    return str(v)


def _print_branch_x_pmkt_table(rows: list[ScenarioRow]) -> None:
    print("Branch x P_mkt scenario table (price feedback ON, isoelastic):")
    header = (
        f"{'branch':<24}{'p_mkt':<14}{'level($)':>9}"
        + "".join(f"{'dD_price@d'+str(d):>14}" for d in REPORT_DAYS)
        + f"{'steady_state':>14}{'rate_limited':>14}"
    )
    print(header)
    print("-" * len(header))
    for r in rows:
        cells = "".join(f"{r.delta_D_price_by_day.get(d, float('nan')):>14.4f}" for d in REPORT_DAYS)
        print(
            f"{r.branch:<24}{r.p_mkt_scenario:<14}{r.p_mkt_level:>9.0f}{cells}"
            f"{r.delta_D_price_steady_state:>14.4f}{str(r.rate_limited_every_day):>14}"
        )
    print()
    print("Unavoidable rationing (mb/d) = gap(t) - R_available(t) - delta_D_price(t):")
    header2 = f"{'branch':<24}{'p_mkt':<14}" + "".join(f"{'day'+str(d):>12}" for d in REPORT_DAYS)
    print(header2)
    print("-" * len(header2))
    for r in rows:
        cells = "".join(f"{r.unavoidable_rationing_by_day.get(d, float('nan')):>12.3f}" for d in REPORT_DAYS)
        print(f"{r.branch:<24}{r.p_mkt_scenario:<14}{cells}")


def main() -> None:
    rows, _ = branch_x_pmkt_table()
    _print_branch_x_pmkt_table(rows)

    assert_rate_limited_for_non_escaping_branches(rows)
    print()
    print(f"Confirmed: G_resid > R_available every day, every P_mkt scenario, for branches {NON_ESCAPING_BRANCHES}.")

    print()
    print("=" * 100)
    print("Feedback delta on branch-d (full_de_escalation) central-cell escape/surplus:")
    delta = escape_feedback_delta()
    print(f"  Feedback OFF: escape_day={_fmt(delta.escape_day_off)} ({_fmt(delta.escape_date_off)})  "
          f"surplus={_fmt(delta.surplus_date_off)}")
    print(f"  Feedback ON:  escape_day={_fmt(delta.escape_day_on)} ({_fmt(delta.escape_date_on)})  "
          f"surplus={_fmt(delta.surplus_date_on)}")
    print(f"  Shift: {_fmt(delta.shift_days)} day(s)  vs. params.yaml baseline "
          f"escape_date_band_central_day=259 (2027-03-25), band [208, 330]")

    print()
    print("=" * 100)
    print("CPC/Kazakhstan disruption — scenario overlay, additional sweep row (branch d, flat_hold $97):")
    cpc = cpc_overlay_row()
    print(f"  Day-0 gap without overlay: {cpc.gap_day0_without:.3f} mb/d")
    print(f"  Day-0 gap with overlay:    {cpc.gap_day0_with:.3f} mb/d")
    print(f"  Gap increase: {cpc.gap_increase:.3f} mb/d "
          f"(expected: cpc_disruption_p_und_reduction_mbd, PROVISIONAL)")
    print(f"  Escape day without: {_fmt(cpc.escape_day_without)}   with: {_fmt(cpc.escape_day_with)}   "
          f"shift: {_fmt(cpc.escape_shift_days)} day(s)")


if __name__ == "__main__":
    main()
