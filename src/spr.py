"""The SPR policy ledger (specs/06-us-crisis2-architecture.md §2 Module 1,
subsection 1b) — Strategic Petroleum Reserve level, deliverability, and the
two statutory-floor switches.

DESIGN PRINCIPLES
------------------
- **SPR draws are POLICY INPUTS (named scenario paths), never model
  predictions.** This module never forecasts what the SPR will do; the
  caller selects a scenario (a policy path) and this module computes the
  CONSEQUENCES of that path: the realized draw after physical/legal
  clipping, the resulting level trajectory, and the dates thresholds are
  crossed. Per specs/06 §1(b)/§6: "SPR draws are never presented as model
  predictions, under any framing."
- **Any flow from a finite stock carries a depletion ledger** (standing
  project rule, mirrored from the IEA/China depleting-ledger pattern in
  src/model.py). SPR is a finite cavern inventory; every day's realized
  draw is subtracted from the running level, never treated as an
  unlimited flow.

This module is standalone per specs/06 §8 build order step 3 ("a
standalone, testable unit against Module 0's output contract... stub/mock
Module 0's output for unit testing") — it is not yet wired into
src/model.py's main loop.
"""

from __future__ import annotations

import datetime
from dataclasses import dataclass

SPR_TAPER_SHAPES = {"linear", "step", "convex"}
SPR_SCENARIOS = {"spr_current_pace", "spr_halt", "spr_to_floor_max_rate", "spr_emergency"}

# Pinned crisis-2.0 clock anchor (specs/06 §2 Module 0 "Calendar convention",
# CLAUDE.md): model day 0 = 2026-07-09. `run_spr_ledger`'s own `t` index is
# relative to whatever date its `L_0` argument represents (the ledger's OWN
# anchor), which is NOT always crisis-2.0 day 0 — e.g. the specs/06 §7
# threshold-table re-derivation anchors on the observed 2026-07-24 level, not
# the day-0 level. Any "day N" reported by this module (or a caller) must
# either use this pinned convention via `spr_day_to_crisis2_day` or explicitly
# label its own anchor date — never a bare, unlabeled "day N".
CRISIS2_DAY0 = datetime.date(2026, 7, 9)


def spr_day_to_crisis2_day(ledger_day: int, ledger_anchor_date: datetime.date) -> int:
    """Convert a ledger-relative day index (t=0 at `ledger_anchor_date`) to
    the pinned crisis-2.0 clock (t=0 at CRISIS2_DAY0), so SPR threshold days
    are comparable to the exhaustion-clock days reported elsewhere (e.g.
    src/model.py's `_crisis2_date`)."""
    offset = (ledger_anchor_date - CRISIS2_DAY0).days
    return ledger_day + offset


def spr_deliverability(
    L: float,
    ref_level: float,
    nominal: float,
    haircut: float,
    shape: str = "linear",
) -> float:
    """R_spr(L) = nominal x haircut x g(L), the effective max SPR drawdown
    rate at level L (mb/d).

    `nominal` (spr_deliverability_nominal) and `haircut`
    (spr_deliverability_capability_haircut) are level-INDEPENDENT — the GAO
    infrastructure-degradation haircut applies regardless of how full the
    reserve is. `g(L)` is the separate, pluggable, level-DEPENDENT taper
    (config knob spr_taper_shape); kept as a distinct multiplicative factor
    because the two have different provenance (GAO audit vs. an unsourced
    inventory-taper assumption — see params.yaml spr_taper_ref_level).

    g(L) = clamp(L / ref_level, 0, 1), then shaped:
      - "linear" (default): g(L) = frac.
      - "step": g(L) = 1 if frac >= 1 else 0 (no partial credit).
      - "convex": g(L) = frac**2 (collapses faster than linear as L falls).
    """
    if ref_level <= 0:
        raise ValueError("spr_taper_ref_level must be positive")
    frac = min(max(L / ref_level, 0.0), 1.0)

    if shape == "linear":
        taper = frac
    elif shape == "step":
        taper = 1.0 if frac >= 1.0 else 0.0
    elif shape == "convex":
        taper = frac**2
    else:
        raise ValueError(f"Unknown SPR taper shape: {shape!r} (expected one of {sorted(SPR_TAPER_SHAPES)})")

    return nominal * haircut * taper


def spr_requested_draw(scenario: str, R_spr_t: float, spr_current_pace: float) -> float:
    """The POLICY-requested draw rate (mb/d) before any physical/legal
    clipping, per the named scenario path.

    - "spr_halt": policy stops drawing — 0.
    - "spr_current_pace": continuation of the recently observed average pace
      (params.yaml spr_current_pace) — a scenario input, not a forecast.
    - "spr_to_floor_max_rate" / "spr_emergency": policy draws at the full
      deliverable rate every day (request = R_spr_t); the floor logic in
      run_spr_ledger, not this function, is what actually stops the draw.
    """
    if scenario == "spr_halt":
        return 0.0
    if scenario == "spr_current_pace":
        return spr_current_pace
    if scenario in ("spr_to_floor_max_rate", "spr_emergency"):
        return R_spr_t
    raise ValueError(f"Unknown SPR scenario: {scenario!r} (expected one of {sorted(SPR_SCENARIOS)})")


def spr_clip_draw(
    requested: float,
    R_spr_t: float,
    L_prev: float,
    floor: float,
    dt: float,
) -> tuple[float, float]:
    """Clip a requested draw to what physics/law actually allow this step.

    Returns (realized_draw, shortfall) in mb/d. `shortfall` is the FINDING
    channel: requested-vs-realized gap, i.e. where policy wanted to draw
    more than the deliverability taper or the binding floor permitted.
    """
    capped_by_deliverability = min(requested, R_spr_t)
    headroom_above_floor = max(L_prev - floor, 0.0)
    realized = max(min(capped_by_deliverability, headroom_above_floor / dt), 0.0)
    shortfall = max(requested - realized, 0.0)
    return realized, shortfall


@dataclass
class SPRStepState:
    """One day's SPR ledger state."""

    t: int
    L: float  # level at END of day t, Mbbl
    R_spr: float  # deliverability at start-of-day L, mb/d
    requested_draw: float  # policy-requested draw, mb/d
    realized_draw: float  # actually drawn after clipping, mb/d
    shortfall: float  # requested - realized, mb/d (>= 0)
    spr_to_commercial_mbbl: float  # this day's realized draw routed to the WPSR-contaminant hook, Mbbl


def run_spr_ledger(
    T_cal: int,
    dt: float,
    L_0: float,
    scenario: str,
    *,
    spr_deliverability_nominal: float,
    spr_deliverability_capability_haircut: float,
    spr_taper_ref_level: float,
    spr_floor_limited_drawdown: float,
    spr_operational_minimum: float,
    spr_current_pace: float = 0.0,
    spr_to_commercial_transfer_frac: float = 0.0,
    taper_shape: str = "linear",
    switch_b_emergency: bool = False,
) -> list[SPRStepState]:
    """Run the SPR ledger for T_cal+1 days (t=0..T_cal, matching
    src/model.py's `for day in range(T_cal + 1)` convention — step t's `L`
    is the level AFTER day t's draw is applied).

    Floor regime is fixed for the whole run (SPR policy switches are
    scenario inputs, not something toggled mid-simulation):
      - Switch A (default, switch_b_emergency=False): effective_floor =
        max(spr_floor_limited_drawdown, spr_operational_minimum) — the
        252.4 Mbbl statutory floor (EPCA §161(h)) is a LEGAL constraint on
        this path only, but the operational minimum is a PHYSICAL cavern
        constraint that binds regardless of which legal authority is in
        effect, so it still clips Switch A whenever it sits above the
        statutory floor.
      - Switch B (switch_b_emergency=True, OR scenario="spr_emergency"
        which always implies Switch B): effective_floor =
        spr_operational_minimum — no statutory floor (EPCA §161(d)), so
        only the physical constraint binds.

    TOMBSTONE (2026-07-29, floor-logic correction): the prior spec had this
    inverted — Switch A floored at spr_floor_limited_drawdown alone (ignoring
    the physical minimum) and Switch B floored at spr_operational_minimum
    alone (ignoring the statutory floor as a lower bound on itself). That was
    written when spr_operational_minimum's band was [0, 100] Mbbl, well below
    the statutory floor, so the physical constraint never bound Switch A in
    practice and the simplification was harmless. It inverts under the
    corrected [250, 300] Mbbl band (2026-07-29 WPSR grade-addendum, press-
    relay sourced): the physical minimum can now sit ABOVE the statutory
    floor, and a Switch A that ignores it would let policy draw the reserve
    below what is physically deliverable. Switch B was never wrong on its own
    (no statutory floor is correct), but Switch A must take the max of both
    constraints to stay physically valid.
    """
    if scenario not in SPR_SCENARIOS:
        raise ValueError(f"Unknown SPR scenario: {scenario!r} (expected one of {sorted(SPR_SCENARIOS)})")

    effective_switch_b = switch_b_emergency or scenario == "spr_emergency"
    if effective_switch_b:
        floor = max(spr_operational_minimum, 0.0)
    else:
        floor = max(spr_floor_limited_drawdown, spr_operational_minimum, 0.0)

    steps: list[SPRStepState] = []
    L = L_0
    for day in range(T_cal + 1):
        R_spr_t = spr_deliverability(
            L, spr_taper_ref_level, spr_deliverability_nominal,
            spr_deliverability_capability_haircut, shape=taper_shape,
        )
        requested = spr_requested_draw(scenario, R_spr_t, spr_current_pace)
        realized, shortfall = spr_clip_draw(requested, R_spr_t, L, floor, dt)

        L_new = max(L - realized * dt, 0.0)
        spr_to_commercial_mbbl = realized * dt * spr_to_commercial_transfer_frac

        steps.append(
            SPRStepState(
                t=day,
                L=L_new,
                R_spr=R_spr_t,
                requested_draw=requested,
                realized_draw=realized,
                shortfall=shortfall,
                spr_to_commercial_mbbl=spr_to_commercial_mbbl,
            )
        )
        L = L_new

    return steps


@dataclass
class SPRThresholds:
    """Threshold-crossing ledger, per specs/06 §1(b): the date L first
    reaches the limited-drawdown floor, and the dates R_spr(L) first falls
    below each named deliverability tier. None if the threshold is never
    crossed within the run."""

    floor_crossing_day: int | None
    r_spr_below_2_0_day: int | None
    r_spr_below_1_5_day: int | None
    r_spr_below_1_0_day: int | None


def spr_threshold_crossings(
    steps: list[SPRStepState],
    spr_floor_limited_drawdown: float,
    tol: float = 1e-9,
) -> SPRThresholds:
    """Scan a completed ledger for the first day each threshold is crossed."""
    floor_day: int | None = None
    r2: int | None = None
    r15: int | None = None
    r1: int | None = None
    for s in steps:
        if floor_day is None and s.L <= spr_floor_limited_drawdown + tol:
            floor_day = s.t
        if r2 is None and s.R_spr < 2.0 - tol:
            r2 = s.t
        if r15 is None and s.R_spr < 1.5 - tol:
            r15 = s.t
        if r1 is None and s.R_spr < 1.0 - tol:
            r1 = s.t
    return SPRThresholds(
        floor_crossing_day=floor_day,
        r_spr_below_2_0_day=r2,
        r_spr_below_1_5_day=r15,
        r_spr_below_1_0_day=r1,
    )
