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

Price feedback is ON (M2b build, 2026-07-25, specs/06 §2 Module 2): P_mkt is
held flat at $97 (`PRICE_FEEDBACK_LEVEL`, the 'flat_hold' scenario — the
operative baseline per validation/price_feedback.py's P_mkt scenario
dimension), isoelastic ΔD_price feeding G_resid via lag_demand. See
validation/price_feedback.py for the full branch x P_mkt scenario table and
the feedback-on-vs-off escape/surplus date comparison against this sweep's
prior feedback-OFF baseline (259 / 2027-03-25 central cell).

Grid: `T_ceiling` x `BP` (branch-specific BP axis — see `_bp_grid`), each
axis built from that param's own params.yaml band edges + central value (no
invented grid points), run across all four M0b scenario branches
(`src.model.SCENARIO_BRANCHES`). Per cell: steady-state physical-rationing
rate, escape Y/N, escape day + calendar date if Y, buffer level at escape (or
at the T_cal horizon if no escape), the surplus date, and cumulative
rationing-days-until-relief.

TOMBSTONE (2026-08-11, coupling build C1, specs/06 §10): `throughput_recovery`
(branch c, the CORRIDOR-ONLY incoherence control — T ramped toward T_ceiling,
production stayed frozen at its day-0 anchor) is RETIRED. It served its
purpose (proving corridor-only reopening never escapes the rate-limited
regime in any sourced-band grid cell, docs/PROJECT_HANDOFF.md) but was built
on the same single-gate T ramp the demining-gate falsification
(docs/event_ledger.yaml EV-2026-07-09-01) flags — `full_de_escalation` (branch
d) now runs the two-stage corridor mechanism (specs/06 §10 item 2) with
P_gulf still exogenous in this build (production coupling is task C2), which
directly answers the "does corridor reopening alone restore balance"
question branch c existed for, without carrying forward falsified machinery.
`src.model.apply_scenario_branch("throughput_recovery")` now raises
ValueError — see `tests/test_coupling_c1.py`.

ESCAPE vs SURPLUS — two distinct dates, deliberately not conflated. `escape`
(`G_resid(t) <= R_available(t)`) is the moment physical rationing stops, but
`R_available` itself SHRINKS toward 0 as `B(t)` decays toward `B_floor_eff`
(see the regime-flip note above) — late in a long non-escaping run, the
escape THRESHOLD itself becomes trivially easy to clear even without real
supply relief, so a late escape date is a weaker signal than an early one.
`surplus` (`G_resid(t) < 0`, i.e. supply genuinely exceeds demand) is the
threshold-independent, physically meaningful relief date — it doesn't move
just because the buffer has drained. `rationing_days_until_relief_mbbl` (the
integral of physical_rationing from day 0 to the escape day) is the cost of
the lag between trigger and relief, in Mbbl — comparable in scale to the
buffer-floor/ceiling params, not just a rate.

SUSTAINED ESCAPE (redefined build C3, specs/06 §10 item 6e). The headline
`escape_day`/`escape_date` below are no longer the FIRST day G_resid(t) <=
R_available(t) crosses ("first-crossing") — they are the first day AFTER
WHICH the condition holds for every remaining day of the horizon
("sustained"). PRE-REGISTERED by C1's own FS_init watch condition (commit
fbb7a71, docs/event_ledger.yaml, added 2026-08-11), verbatim: "Directly
determines how much of any future stage-1 recovery episode's early relief
is FS-drain-driven vs. genuine production/corridor recovery" — i.e. C1
flagged, before any C2/C3 result existed, that an FS-drain-driven dip below
R_available is not necessarily durable relief. First-crossing let exactly
that kind of transient dip (a fast FS drain emptying early in a coupled
ramp, before production/corridor capacity genuinely catches demand) read as
"escaped" even though G_resid could relapse above R_available once FS ran
dry. `find_first_crossing_day` is RETAINED, computing the prior definition,
but ONLY as a labeled diagnostic column (`first_crossing_day`/
`first_crossing_date` on CellResult) — never the headline, never cited as
"the escape date." A `min_run_days=30` variant (`escape_day_30`/
`escape_date_30`) is also reported per this task's own instruction; flagged
when it diverges from the full-horizon sustained definition.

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
    flat_price_series,
    load_params,
    run_simulation,
)

PARAMS_PATH = ROOT / "params" / "params.yaml"

# Price feedback ON (M2b, 2026-07-25): 'flat_hold' scenario, the operative
# baseline (validation/price_feedback.py's P_mkt scenario dimension) — a
# SCENARIO INPUT, never a forecast (specs/06 §1b, §6).
PRICE_FEEDBACK_LEVEL = 97.0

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
    escape_day: int | None  # HEADLINE (build C3): sustained-escape day, not first-crossing
    escape_date: datetime.date | None
    steady_state_rationing_mbd: float
    B_at_escape_or_horizon: float
    surplus_day: int | None
    surplus_date: datetime.date | None
    rationing_days_until_relief_mbbl: float | None
    first_crossing_day: int | None = None  # DIAGNOSTIC ONLY — prior (first-crossing) definition, never the headline
    first_crossing_date: datetime.date | None = None
    escape_day_30: int | None = None  # >=30-consecutive-day sustained variant (task item 3)
    escape_date_30: datetime.date | None = None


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


def find_first_crossing_day(steps) -> int | None:
    """DIAGNOSTIC ONLY (redefined build C3 — see the module docstring's
    SUSTAINED ESCAPE note). The FIRST day t where G_resid(t) <= R_available(t),
    with no requirement that the condition persists — the pre-C3 definition,
    which a transient FS-drain-driven dip could trip without durable relief.
    `steps` is any sequence of objects exposing `.t`, `.G`, `.R_available`
    (duck-typed on src.buffer.StepState; a synthetic sequence works fine for
    tests). NEVER cite this function's output as 'the escape date' — use
    find_escape_day (the sustained, headline metric) for that."""
    return next(
        (int(s.t) for s in steps if s.G <= s.R_available + ESCAPE_TOL), None
    )


def find_escape_day(steps, *, min_run_days: int | None = None) -> int | None:
    """HEADLINE escape metric (redefined build C3, specs/06 §10 item 6e): the
    first day AFTER WHICH G_resid(t) <= R_available(t) holds for every
    remaining day of the horizon (`min_run_days=None`, the default) — or, if
    `min_run_days` is given, for at least that many consecutive days (the
    >=30-day variant this task also reports; returns None if no such run of
    that length exists before the horizon ends). Pre-registered by C1's own
    FS_init watch condition (commit fbb7a71) before any C2/C3 result existed
    — see the module docstring's SUSTAINED ESCAPE note for the verbatim
    citation. The prior first-crossing definition is retained, unchanged, as
    `find_first_crossing_day` — a labeled diagnostic column, never the
    headline."""
    n = len(steps)
    for i in range(n):
        window = steps[i:] if min_run_days is None else steps[i:i + min_run_days]
        if min_run_days is not None and len(window) < min_run_days:
            return None
        if all(s.G <= s.R_available + ESCAPE_TOL for s in window):
            return int(steps[i].t)
    return None


def find_surplus_day(steps) -> int | None:
    """The SURPLUS condition (M0b-2): the first day t where G_resid(t) < 0,
    i.e. supply genuinely exceeds demand — threshold-independent (does not
    shrink toward triviality as the buffer drains, unlike `find_escape_day`;
    see the module docstring's ESCAPE vs SURPLUS note). `steps` is any
    sequence exposing `.t`, `.G`."""
    return next((int(s.t) for s in steps if s.G < 0.0), None)


def rationing_days_until(steps, until_day: int | None, dt: float) -> float | None:
    """Integral of physical_rationing from day 0 up to (not including)
    `until_day`, in Mbbl — the cumulative cost of the lag before relief.
    None if `until_day` is None (no relief reached: the integral is
    undefined/unbounded within the run's horizon, not zero)."""
    if until_day is None:
        return None
    return sum(s.physical_rationing * dt for s in steps if s.t < until_day)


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

    price_series = flat_price_series(PRICE_FEEDBACK_LEVEL, T_cal)  # price feedback ON (M2b)

    result = run_simulation(
        cell_params, T_cal=T_cal, dt=dt,
        p_mkt_mode="exogenous", exogenous_p_mkt=price_series, price_star_form="isoelastic",
        include_hidden_supply=True, include_iea_depleting=True,
        include_china_decomposition=True, include_cape_routing=True, cape_stateful=True,
    )

    escape_day = find_escape_day(result.steps)  # HEADLINE: sustained (build C3)
    escaped = escape_day is not None
    surplus_day = find_surplus_day(result.steps)
    first_crossing_day = find_first_crossing_day(result.steps)  # DIAGNOSTIC ONLY
    escape_day_30 = find_escape_day(result.steps, min_run_days=30)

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
        surplus_day=surplus_day,
        surplus_date=crisis2_calendar_date(surplus_day) if surplus_day is not None else None,
        rationing_days_until_relief_mbbl=rationing_days_until(result.steps, escape_day, dt),
        first_crossing_day=first_crossing_day,
        first_crossing_date=crisis2_calendar_date(first_crossing_day) if first_crossing_day is not None else None,
        escape_day_30=escape_day_30,
        escape_date_30=crisis2_calendar_date(escape_day_30) if escape_day_30 is not None else None,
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
    # escape_day/escape_date below are the HEADLINE, sustained-escape metric
    # (build C3) — first_crossing is a labeled diagnostic column, never the
    # headline (see the module docstring's SUSTAINED ESCAPE note).
    header = (
        f"{'branch':<24}{'T_ceiling':>10}{'BP':>8}{'escape':>8}{'esc_day':>9}{'esc_date':>12}"
        f"{'first_cross':>13}{'esc_day_30':>11}"
        f"{'rationing(mb/d)':>17}{'B@ref(Mbbl)':>13}{'surplus_date':>14}{'rationing_days(Mbbl)':>22}"
    )
    print(header)
    print("-" * len(header))
    for r in results:
        print(
            f"{r.branch:<24}{r.T_ceiling:>10.3f}{r.BP:>8.2f}{('Y' if r.escaped else 'N'):>8}"
            f"{(r.escape_day if r.escape_day is not None else '-'):>9}"
            f"{(r.escape_date.isoformat() if r.escape_date else '-'):>12}"
            f"{(r.first_crossing_day if r.first_crossing_day is not None else '-'):>13}"
            f"{(r.escape_day_30 if r.escape_day_30 is not None else '-'):>11}"
            f"{r.steady_state_rationing_mbd:>17.3f}{r.B_at_escape_or_horizon:>13.1f}"
            f"{(r.surplus_date.isoformat() if r.surplus_date else '-'):>14}"
            f"{(f'{r.rationing_days_until_relief_mbbl:.1f}' if r.rationing_days_until_relief_mbbl is not None else '-'):>22}"
        )


def _print_central_cell_timeline(params: dict[str, float], T_cal: int, dt: float) -> None:
    """The full_de_escalation central-cell timeline: trigger -> stage-1 onset
    -> stage-1 complete -> demining end (stage-2 start) -> first arrival
    (recovery_onset_day + lag_arrival, since curves are evaluated at
    t_lag = t - lag_arrival in src.model.run_simulation) -> escape ->
    surplus, all as calendar dates. Stage-1 onset/complete added (coupling
    build C1, specs/06 §10 item 2) — the two-stage corridor mechanism.

    BP=params['BP_effective_crisis2'] (coupling build C2, specs/06 §10 item
    1), NOT params['BP_now'] — the CENTRAL cell must use the re-sourced
    corridor-effective bypass figure (4.8), not the stale pre-blockade
    nameplate (8.8) run_cell's own BP grid-sweep argument otherwise expects
    a caller to supply directly (run_cell overwrites apply_scenario_branch's
    own BP_now overlay unconditionally with whatever BP is passed in — a
    grid-sweep convenience that this central-cell single-point call must
    account for explicitly). The BROADER T_ceiling x BP sweep grid this
    module's run_sweep() builds (_bp_grid, still keyed off BP_now's own
    stale band) is NOT reconciled to BP_effective_crisis2 in this build —
    that is scoped to C3's full band re-derivation, per this task's own
    item 5 instruction.
    """
    branch_params = apply_scenario_branch(params, "full_de_escalation")
    result = run_cell(
        params, "full_de_escalation",
        T_ceiling=params["T_ceiling"], BP=params["BP_effective_crisis2"], T_cal=T_cal, dt=dt,
    )
    trigger_day = params["deescalation_trigger_day_crisis2"]
    stage1_onset_day = trigger_day + params["partial_onset_days"]
    stage1_complete_day = stage1_onset_day + params["partial_ramp_days"]
    # RETIRED FOR CRISIS2 (C2, specs/06 §10 item 3): recovery_onset_day is no
    # longer overridden by apply_scenario_branch — stage-2 start is computed
    # directly from trigger+demining_days instead.
    demining_end_day = trigger_day + branch_params["demining_days"]
    first_arrival_day = demining_end_day + params["lag_arrival"]

    print()
    print("full_de_escalation central-cell timeline (T_ceiling=%.3f, BP_effective=%.2f):" % (params["T_ceiling"], params["BP_effective_crisis2"]))
    print(f"  trigger:            day {trigger_day:.0f}  ({crisis2_calendar_date(trigger_day)})")
    print(f"  stage-1 onset:      day {stage1_onset_day:.0f}  ({crisis2_calendar_date(stage1_onset_day)})")
    print(f"  stage-1 complete:   day {stage1_complete_day:.0f}  ({crisis2_calendar_date(stage1_complete_day)})")
    print(f"  demining end (stage-2 start): day {demining_end_day:.0f}  ({crisis2_calendar_date(demining_end_day)})")
    print(f"  first arrival:      day {first_arrival_day:.0f}  ({crisis2_calendar_date(first_arrival_day)})")
    if result.escaped:
        print(f"  escape (sustained, HEADLINE):  day {result.escape_day}  ({result.escape_date})")
    else:
        print("  escape (sustained, HEADLINE):  NOT REACHED within T_cal")
    print(
        f"  first-crossing (diagnostic only, NEVER cite as escape date): "
        f"day {result.first_crossing_day if result.first_crossing_day is not None else '-'}"
        f"  ({result.first_crossing_date if result.first_crossing_date else '-'})"
    )
    if result.escape_day_30 != result.escape_day:
        print(
            f"  escape (>=30-consecutive-day variant): day {result.escape_day_30 if result.escape_day_30 is not None else '-'}"
            f"  ({result.escape_date_30 if result.escape_date_30 else '-'})  <-- DIVERGES from the full-horizon sustained metric, flagged"
        )
    else:
        print(f"  escape (>=30-consecutive-day variant): matches the full-horizon sustained metric (day {result.escape_day_30})")
    if result.surplus_date:
        print(f"  surplus:        day {result.surplus_day}  ({result.surplus_date})")
    else:
        print("  surplus:        NOT REACHED within T_cal")
    if result.rationing_days_until_relief_mbbl is not None:
        print(f"  rationing-days until relief (day 0 to sustained escape): {result.rationing_days_until_relief_mbbl:.1f} Mbbl")


def main() -> None:
    print("=" * 140)
    print("Escape-condition sweep (M0b/M0b-2/C1) — T_ceiling x BP grid, all three scenario branches")
    print(f"Price feedback ON (isoelastic, flat_hold ${PRICE_FEEDBACK_LEVEL:.0f} sustained — M2b build).")
    print("=" * 140)
    raw, params, T_cal, dt = _prepared_params()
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

    by_branch = {branch: [r for r in results if r.branch == branch] for branch in SCENARIO_BRANCHES}
    d_escapes = any(r.escaped for r in by_branch.get("full_de_escalation", []))
    print()
    print(f"Branch d (full_de_escalation, two-stage coupled) escapes anywhere in the grid: {d_escapes}")

    _print_central_cell_timeline(params, T_cal, dt)


if __name__ == "__main__":
    main()
