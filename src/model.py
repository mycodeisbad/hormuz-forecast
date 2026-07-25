"""Model integrator and main simulation loop — the rationing race.

Orchestrates Block A/B supply + the rationing-race buffer/price mechanism per
specs/hormuz-rationing-race-spec.md. Does not build Block D (price -> output).
"""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

import matplotlib.pyplot as plt
import yaml

from src.buffer import (
    BLOCK_A_REQUIRED,
    CHINA_DECOMP_PLACEHOLDER_REQUIRED,
    PLACEHOLDER_REQUIRED,
    StepState,
    backlog_step,
    demand,
    effective_supply,
    load_params,
    net_draw,
)
from src.io import validate_config
from src.price import (
    compute_p_mkt,
    gap_price_clearable,
    implied_demand_destruction_frac,
    mispricing_shortfall,
    p_star_tag,
    price_elastic_demand_destruction,
    rationing_avoided,
    solve_P_star,
)
from src.rationing import RaceOutcome, available_drawdown_rate, compute_race_outcome, draw_inventory, effective_floor
from src.recovery import (
    BLOCK_B_REQUIRED,
    CAPE_ROUTING_REQUIRED,
    bypass_BP,
    cape_ledger_step,
    cape_routing_flow,
    production_P_gulf,
    throughput_T,
)

ROOT = Path(__file__).resolve().parent.parent
SIMULATION_REQUIRED = BLOCK_A_REQUIRED | BLOCK_B_REQUIRED

# Additional params required when include_iea_depleting=True.
# iea_strategic_draw is already in params.yaml (as a sub-component of
# out_of_model_supply); iea_committed_stock and iea_taper_cushion are new.
IEA_DEPLETING_REQUIRED: frozenset[str] = frozenset({
    "iea_committed_stock",
    "iea_strategic_draw",
    "iea_taper_cushion",
    "out_of_model_supply",
})


@dataclass
class SimulationResult:
    """Full rationing-race simulation output."""

    steps: list[StepState] = field(default_factory=list)
    outcome: RaceOutcome = field(default_factory=RaceOutcome)
    params: dict[str, float] = field(default_factory=dict)
    config: dict[str, float | str] = field(default_factory=dict)
    placeholders_used: set[str] = field(default_factory=set)


def load_config(path: Path | str) -> dict[str, float | str]:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def _load_raw_params(path: Path | str) -> dict[str, Any]:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def _resolve_placeholders(
    raw: dict[str, Any],
    params: dict[str, float],
    names: set[str],
) -> set[str]:
    """Fill in band-midpoint placeholders for required-but-unsourced params.

    Mutates `params` in place. Returns the set of names actually
    placeholdered (i.e. that were null in params.yaml) so callers can flag
    every output that depends on an unsourced value.
    """
    resolved: set[str] = set()
    for name in names:
        if name in params:
            continue  # already has a real sourced value — not a placeholder
        entry = raw.get(name)
        if entry is None:
            raise ValueError(f"params.yaml has no entry for required param {name!r}")
        band = entry.get("band")
        if band is None:
            raise ValueError(
                f"params.yaml entry {name!r} has value: null and no band — "
                "cannot derive a placeholder"
            )
        params[name] = (float(band[0]) + float(band[1])) / 2.0
        resolved.add(name)
    return resolved


# Maps the all-reserves upper-bound param names onto the commercial-scope
# keys the rationing mechanism actually reads — no mechanism change, just a
# different params dict fed into the same run_simulation().
ALL_RESERVES_OVERRIDE_MAP = {
    "B_0": "B_0_allreserves",
    "B_floor_physical": "B_floor_allreserves",
    "R_max": "R_max_allreserves",
}


def apply_buffer_scope(params: dict[str, float], buffer_scope: str) -> dict[str, float]:
    """Return a params dict scoped to either the commercial base case
    (unchanged, returned as-is) or the all_reserves upper-bound bracket.

    The strategic pool's own political reluctance is already baked into
    B_floor_allreserves (via political_reserve_strategic, params.yaml), so
    `political_reserve` is zeroed out in the all_reserves scope to avoid
    layering the commercial pool's reluctance margin on top of it as well.
    """
    if buffer_scope == "commercial":
        return params
    if buffer_scope != "all_reserves":
        raise ValueError(f"Unknown buffer_scope: {buffer_scope!r} (expected 'commercial' or 'all_reserves')")
    scoped = dict(params)
    for key, source_key in ALL_RESERVES_OVERRIDE_MAP.items():
        scoped[key] = params[source_key]
    scoped["political_reserve"] = 0.0
    # The B_init/B_taper_ref fresh-buffer-trap split (see run_simulation) is
    # commercial-scope-specific — all_reserves has its own single, undepleted
    # B_0_allreserves reference and needs no split. Drop any leaked
    # commercial-scope keys so run_simulation's B_0 fallback applies cleanly.
    scoped.pop("B_init", None)
    scoped.pop("B_taper_ref", None)
    return scoped


def flat_price_series(level: float, T_cal: int) -> dict[int, float]:
    """A P_mkt(t) = level series for t in [0, T_cal] — used to run a scenario
    P_mkt path (M2b build, specs/06 §2 Module 2) via the surviving 'exogenous'
    mode. `level` is always a SCENARIO INPUT, never a forecast (specs/06 §1b,
    §6 'No P_mkt forecasts anywhere')."""
    return {t: level for t in range(int(T_cal) + 1)}


def apply_cpc_disruption_overlay(params: dict[str, float]) -> dict[str, float]:
    """PROVISIONAL scenario overlay (M2b build, specs/06 §2, docs/event_ledger.yaml
    EV-2026-07-23-02): reduces P_und by cpc_disruption_p_und_reduction_mbd to
    model a CPC/Kazakhstan Black Sea disruption, WITHOUT touching P_und's own
    baseline value — returns a NEW dict; `params` is never mutated. Composes
    with any of the four scenario branches (apply on top of
    apply_scenario_branch's output). The event-ledger WATCH condition on
    P_und stays open — this overlay exists so the scenario can be modeled
    explicitly and reversibly without pre-empting that confirmation by
    editing the baseline param.
    """
    scoped = dict(params)
    scoped["P_und"] = params["P_und"] - params["cpc_disruption_p_und_reduction_mbd"]
    return scoped


# Scenario branches (M0b, 2026-07-24, specs/06 §2 Module 0 Correction 2/3,
# §8 build order step 4). Param overlays only — no code forks in src/recovery.py.
# Each branch reuses TWO existing knobs recovery.py already reads:
#   - T_init_mbd: throughput_T's day-0 anchor (overridden here with the
#     re-sourced T_now_crisis2 level instead of the snapshot's stale figure).
#   - demining_days: throughput_T's ramp-start gate. Setting it to the SAME
#     >>T_cal sentinel recovery_onset_day already uses for "no P_gulf
#     recovery" (9999.0) makes throughput_T return T_start forever — the
#     "T holds at a re-sourced flat LEVEL, not the old-clock deterioration
#     curve" baseline simplification (specs/06 §2), with zero new branching
#     logic in recovery.py itself.
SCENARIO_BRANCHES: frozenset[str] = frozenset({
    "crisis2_baseline", "bab_al_mandab_closure", "throughput_recovery", "full_de_escalation",
})


def apply_scenario_branch(params: dict[str, float], branch: str) -> dict[str, float]:
    """Overlay params for one of the three M0b scenario branches (specs/06
    §2 Corrections 2/3). Returns a NEW dict; `params` is never mutated.

    - crisis2_baseline: T holds flat at T_now_crisis2*T_prewar (re-sourced
      corridor level, no recovery). BP unchanged (BP_now, 8.8).
    - bab_al_mandab_closure: same flat T as baseline, PLUS BP decomposes —
      the Fujairah/ADCOP leg survives, the Yanbu leg is cut to its
      blockade residual (specs/06 §2 Correction 3).
    - throughput_recovery: T starts at the SAME re-sourced level but is
      allowed to ramp toward T_ceiling (demining_days stays at its sourced
      value) — CORRIDOR-ONLY de-escalation, recovery shape carried unchanged
      from benign Block B (un-re-sourced, flagged at the param level).
      Retained (M0b-2, 2026-07-24) as the deliberate INCOHERENCE CONTROL
      against full_de_escalation below — see specs/06 §2 Correction 2 for
      the branch-c-vs-d writeup.
    - full_de_escalation: branch c's T ramp (same T_init_mbd, same
      un-touched demining_days/T_rate/T_ceiling) PLUS a coupled production
      restart — recovery_onset_day is overridden to
      deescalation_trigger_day_crisis2 + demining_days (production cannot
      restart before the corridor itself is demined; the two are physically
      coupled because current shut-ins are storage/export-constrained —
      Kuwait force majeure, Iraq storage — not just corridor-access-
      constrained). tau_fast/P_fast/P_slow/perm_loss/P_slow_ramp_days are
      carried UNCHANGED from benign Block B (same un-re-sourced-shape flag
      as branch c); lag_arrival applies unchanged (not overridden, so
      recovered supply still takes lag_arrival days to reach market).
    """
    if branch not in SCENARIO_BRANCHES:
        raise ValueError(f"Unknown scenario_branch: {branch!r} (expected one of {sorted(SCENARIO_BRANCHES)})")

    scoped = dict(params)
    scoped["T_init_mbd"] = params["T_now_crisis2"] * params["T_prewar"]

    if branch == "crisis2_baseline":
        scoped["demining_days"] = params["recovery_onset_day"]  # >>T_cal sentinel: T never leaves T_start
    elif branch == "bab_al_mandab_closure":
        scoped["demining_days"] = params["recovery_onset_day"]
        scoped["BP_now"] = params["BP_adcop_leg"] + params["BP_yanbu_residual_blockade"]
        # bypass_BP (src/recovery.py) unconditionally ramps BP_now toward
        # BP_ceiling at BP_rate — correct for the un-blockaded legs, but
        # would silently ramp a "sustained blockade" back up to the
        # pre-blockade 9.0 ceiling in ~(9.0-2.8)/0.133 =~ 47 days. Holding
        # BP_ceiling==BP_now with BP_rate=0 makes bypass_BP return this
        # branch's BP_now FLAT for the run's duration — reusing bypass_BP's
        # existing ramp formula (BP_now + BP_rate*t, capped at BP_ceiling)
        # rather than forking a new "blockade holds" code path.
        scoped["BP_ceiling"] = scoped["BP_now"]
        scoped["BP_rate"] = 0.0
    elif branch == "throughput_recovery":
        pass  # demining_days stays at its sourced value; T ramps toward T_ceiling*T_prewar
    elif branch == "full_de_escalation":
        # demining_days untouched (sourced value) -> T ramps exactly as in
        # throughput_recovery. Production restart is gated to begin only
        # once demining completes, per this branch's coupling rationale.
        scoped["recovery_onset_day"] = params["deescalation_trigger_day_crisis2"] + params["demining_days"]

    return scoped


def _linear_ramp(t: float, start: float, end: float, ramp_days: float) -> float:
    if ramp_days <= 0:
        return end
    frac = min(t / ramp_days, 1.0)
    return start + (end - start) * frac


# TOMBSTONE (2026-07-24): _placeholder_curves (Block A smoke-test comparison curves) CUT
# along with the five params it read (P_gulf_now, P_gulf_ceiling, P_gulf_ramp_days,
# T_ramp_days, BP_ramp_days) per specs/06-us-crisis2-architecture.md §4 (cut list).
# DISCOVERED DURING THIS BUILD STEP: params.yaml's own prior doc-comment on these params
# ("superseded by Block B; unused by the main run") was WRONG — main() DID call
# _placeholder_curves(placeholder_params) to print a "Block A placeholders" comparison
# line. That call site (and the placeholder_params/block_a plumbing feeding it) is removed
# below in the same pass, so main()/`make run` does not crash on the now-missing params.
# Preserved at git tag v1.0-benign-wrap.


# TOMBSTONE (2026-07-24): eia_steo_anchors_from_params CUT along with the 'eia_steo'
# P_mkt mode and its eia_anchor_* params, per specs/06-us-crisis2-architecture.md §4
# (cut list) and §9 Decisions D2. Preserved at git tag v1.0-benign-wrap.


def futures_implied_anchors_from_params(params: dict[str, float]) -> list[tuple[float, float]]:
    """Build the (day, price) anchor list for the 'futures_implied' P_mkt mode
    from params.yaml's futures_anchor_day_*/futures_anchor_price_*.

    These anchor the OBSERVED EIA weekly Brent spot price path during the crisis
    (all prices sourced from EIA weekly Brent Spot Price FOB series, retrieved
    2026-07-06):
      day 0  ($72.00, P0 pre-war) → day 44 ($124.61, Apr 10 primary peak) →
      day 65 ($119.63, May 1 secondary peak) → day 107 ($93.76, Jun 12) →
      day 113 ($81.00, Jun 19) → day 121 ($73.63, Jun 26, near-P0) →
      day 265 ($70, Dec implied, estimated) → day 365 ($68, end-2026, estimated).

    The curve priced near-P0 by Jun 26 (day 121) — FIVE DAYS before Q3 started
    (day 126) and ~12 days before China reserve exhaustion (~day 133). The
    'futures_implied' run makes that timing tension explicit: P_star (rationing-
    avoidance price from the physical balance) is compared against the market's
    own realized price path rather than the EIA forecast path.

    Anchors are sorted by day value before return so that non-sequential index
    numbers (e.g. futures_anchor_day_6/7 added later) work correctly.
    """
    indices = sorted(
        int(k.removeprefix("futures_anchor_day_"))
        for k in params
        if k.startswith("futures_anchor_day_")
    )
    anchors = [(params[f"futures_anchor_day_{i}"], params[f"futures_anchor_price_{i}"]) for i in indices]
    return sorted(anchors, key=lambda x: x[0])


def _block_b_curves(params: dict[str, float]) -> dict[str, Callable[[float], float]]:
    return {
        "P_gulf": lambda t: production_P_gulf(t, params),
        "T": lambda t: throughput_T(t, params),
        "BP": lambda t: bypass_BP(t, params),
    }


def hidden_supply_constant(params: dict[str, float]) -> Callable[[float], float]:
    """Constant out_of_model_supply offset (params.yaml's point estimate,
    5.5 mb/d) — the simplest 'production deterioration' counterfactual:
    strategic-reserve + dark-fleet supply holds steady all year."""
    value = params["out_of_model_supply"]
    return lambda t: value


def hidden_supply_taper(
    params: dict[str, float],
    *,
    end_value: float,
    taper_start_day: float,
    taper_end_day: float,
) -> Callable[[float], float]:
    """Declining out_of_model_supply offset — the 'hidden-supply-exhaustion'
    hypothesis: strategic reserves deplete and the dark fleet maxes out, so
    the residual taper from params.yaml's out_of_model_supply value down to
    `end_value` between taper_start_day and taper_end_day, then holds flat.
    """
    start_value = params["out_of_model_supply"]

    def curve(t: float) -> float:
        if t <= taper_start_day:
            return start_value
        if t >= taper_end_day:
            return end_value
        frac = (t - taper_start_day) / (taper_end_day - taper_start_day)
        return start_value + (end_value - start_value) * frac

    return curve


def run_simulation(
    params: dict[str, float],
    T_cal: int,
    dt: float,
    *,
    curves: dict[str, Callable[[float], float]] | None = None,
    # Default updated 2026-07-24: "sanguine" is CUT (specs/06 §4, demoted to
    # tests/conftest.py:sanguine_series) — "futures_implied" is now the production
    # default, matching config.yaml.
    p_mkt_mode: str = "futures_implied",
    r_available_shape: str = "linear",
    lag_form: str = "linear",
    price_star_form: str = "isoelastic",
    exogenous_p_mkt: dict[int, float] | None = None,
    eia_anchors: list[tuple[float, float]] | None = None,
    futures_anchors: list[tuple[float, float]] | None = None,
    include_hidden_supply: bool = False,
    hidden_supply_curve: Callable[[float], float] | None = None,
    include_china_decomposition: bool = False,
    include_iea_depleting: bool = False,
    include_cape_routing: bool = False,
    cape_stateful: bool = False,
) -> SimulationResult:
    """The rationing-race time loop: supply (Block A/B, unchanged) feeding
    into R1 (raw gap) -> R5 (available drawdown) -> R7 (solved P_star) ->
    R2 (market price) -> R3 (price-elastic demand destruction) -> R4
    (residual gap) -> R6 (inventory draw / physical rationing), per step.

    `include_hidden_supply` (default False, the commercial-alone stress case)
    toggles an additive out_of_model_supply offset onto S(t) — strategic-
    reserve + dark-fleet supply that the EIA's net-global balance includes
    but the commercial buffer model excludes by scope (params.yaml's
    out_of_model_supply). When True, the buffer draws at the EIA NET rate
    instead of the commercial-alone rate; see validation/eia_reconciliation.py.
    `hidden_supply_curve` overrides the default constant curve (e.g. to test
    a declining/tapering offset); ignored when include_hidden_supply is False.

    `include_china_decomposition` (default False) wires in the China reserve-
    exhaustion supply arm. Requires include_hidden_supply=True and params to
    contain alpha, china_import_drop, and china_reserve_stock. Effect:
      - SUPPLY side only (exhausting stock): china_reserve_draw_rate =
        (1-alpha)*china_import_drop is carved OUT of the hidden-supply pool
        (out_of_model_supply already includes it), then added back as an
        exhausting stock until china_reserve_stock depletes. Background hidden
        supply = hidden_supply_curve(t) - china_reserve_draw_rate (non-China
        residual). Pre-exhaustion total = china_rd + non_china_bg = oom.
        After exhaustion: only non_china_bg flows, deepening Q3 draws (the
        Q3>Q2 flip mechanism).
      - DEMAND side REMOVED: eps_h was calibrated against the EIA's full 2.3
        mb/d demand swing which is 'mostly Asia' — subtracting china demand
        destruction would double-count that effect. D_base is unchanged.
    ASSERT: china_reserve_draw_rate + non_china_bg == out_of_model_supply;
    non_china_bg >= 0 (checked at setup when include_hidden_supply=True).
    """
    if curves is None:
        curves = _block_b_curves(params)
    # TOMBSTONE (2026-07-24): the "eia_steo" auto-anchor branch here is CUT along with the
    # mode itself — see the eia_steo_anchors_from_params tombstone above.
    if p_mkt_mode == "futures_implied" and futures_anchors is None:
        futures_anchors = futures_implied_anchors_from_params(params)
    if include_hidden_supply and hidden_supply_curve is None:
        hidden_supply_curve = hidden_supply_constant(params)

    # China decomposition setup — supply arm only; demand arm removed.
    # eps_h was calibrated against the EIA's full 2.3 mb/d demand swing
    # ("mostly Asia"), so subtracting china_demand_destruction would
    # double-count it.  D_base is left intact.
    china_reserve_draw_rate = 0.0
    china_reserve_remaining = 0.0
    if include_china_decomposition:
        alpha = params["alpha"]
        china_import_drop = params["china_import_drop"]
        china_reserve_draw_rate = (1.0 - alpha) * china_import_drop
        china_reserve_remaining = params["china_reserve_stock"]
        # ASSERT: non-China background hidden supply is non-negative (supply
        # arm cannot exceed the pool it is carved from).
        if include_hidden_supply:
            oom = params["out_of_model_supply"]
            non_china_bg = oom - china_reserve_draw_rate
            if non_china_bg < -1e-9:
                raise AssertionError(
                    f"china_reserve_draw_rate ({china_reserve_draw_rate:.4f} mb/d) "
                    f"exceeds out_of_model_supply ({oom:.4f} mb/d) — "
                    "reduce alpha or china_import_drop"
                )

    # IEA committed-stock side-ledger setup.
    # Converts iea_strategic_draw from a constant into a depleting flow:
    #   non_iea_bg = out_of_model_supply - iea_strategic_draw  (constant background)
    #   iea_flow(t) = iea_strategic_draw * taper_frac(t)        (exhausting portion)
    #   taper_frac(t) = min(1, remaining / iea_taper_cushion)
    # Pre-exhaustion sum: non_iea_bg + iea_flow = out_of_model_supply.
    # UNIFIED LEDGER: china_rd(1.6) + iea(1.8) = 3.4 < oom(4.7);
    #   non_china_non_iea_bg = 4.7 - 1.8 - 1.6 = 1.3 >= 0 → both run together.
    iea_committed_remaining = 0.0
    iea_recommitted = False
    non_iea_bg = 0.0
    if include_iea_depleting:
        non_iea_bg = params["out_of_model_supply"] - params["iea_strategic_draw"]
        if non_iea_bg < -1e-9:
            raise AssertionError(
                f"iea_strategic_draw ({params['iea_strategic_draw']:.3f} mb/d) exceeds "
                f"out_of_model_supply ({params['out_of_model_supply']:.3f} mb/d)"
            )
        # Combined-run check: non-China non-IEA background must be >= 0.
        if include_china_decomposition and include_hidden_supply and china_reserve_draw_rate > 0:
            non_china_non_iea_bg = non_iea_bg - china_reserve_draw_rate
            if non_china_non_iea_bg < -1e-9:
                raise AssertionError(
                    f"Unified-ledger overflow: non_iea_bg ({non_iea_bg:.3f}) < "
                    f"china_reserve_draw_rate ({china_reserve_draw_rate:.3f}). "
                    "Reduce china_import_drop or alpha."
                )
        iea_committed_remaining = params["iea_committed_stock"]

    # Cape in-flight ledger setup (M0a build, 2026-07-24, specs/06 §2 Module 0 D1).
    # Crisis-2.0 pathway (cape_stateful=True): params["cape_remaining"] (84.7333
    # Mbbl at the init epoch) drives a STATEFUL depleting ledger
    # (recovery.cape_ledger_step), re-indexed to the crisis-2.0 clock — the legacy
    # pure-time-function cape_routing_flow assumes the OLD/benign clock's
    # cape_arrival_start_day=125, which is wrong for a fresh crisis-2.0 t=0 (the
    # pulse is already ~9% in progress at the init epoch). cape_stateful is an
    # EXPLICIT opt-in (not inferred from cape_remaining's mere presence in
    # params.yaml) so existing include_cape_routing=True legacy/benign callers keep
    # their unchanged pure-time-function behavior even though cape_remaining is now
    # also a live param.
    cape_remaining_state = params.get("cape_remaining", 0.0)
    use_stateful_cape = include_cape_routing and cape_stateful
    if cape_stateful and "cape_remaining" not in params:
        raise ValueError("cape_stateful=True requires params['cape_remaining']")

    # effective_D_base subtracts the government-mandated demand rationing channel
    # (unmodeled_demand_rationing, 0.9 mb/d) from D_base — the third EIA demand-
    # swing channel alongside eps_h (price) and physical_rationing (shortage).
    # eps_h is calibrated to the price-only portion; unmodeled_demand_rationing is
    # wired here, not via eps_h, to avoid mixing channels.  Default 0.0 for
    # backward-compatibility with runs that do not include this term.
    effective_D_base = params["D_base"] - params.get("unmodeled_demand_rationing", 0.0)

    result = SimulationResult(params=params)

    # Fresh-buffer-trap split (M0a build, 2026-07-24, specs/06 §2 Module 0):
    # B_init is the STARTING LEVEL (crisis-2.0: the depleted day-133 state,
    # 1228.98 Mbbl); B_taper_ref is the R_available taper's "full tank"
    # NORMALIZING REFERENCE, which must stay at the pre-crisis 1800 Mbbl —
    # using the depleted level as its own taper denominator would silently
    # read the already-degraded reserve as 100% full, erasing the very
    # depletion R_available exists to reflect (R_available would compute
    # near R_max=7 instead of the correct ~2.49 mb/d). Both params fall back
    # to B_0 for any params dict that doesn't carry them (benign/legacy).
    B = params.get("B_init", params["B_0"])
    B_0 = params.get("B_taper_ref", params["B_0"])
    BL_stock = params["BL_stock_0"]
    B_floor_eff = effective_floor(params["B_floor_physical"], params["political_reserve"])
    # Same fresh-buffer-trap family as B_init/B_taper_ref (specs/06 §2 Module 0,
    # M2b build 2026-07-25): the crisis-2.0 init epoch carries 133 days of
    # accumulated price-elastic demand destruction (delta_D_price_init,
    # params.yaml) — starting the lagged state at 0.0 unconditionally would
    # silently discard it and re-introduce the same day-0 discontinuity the
    # B_init split fixed. Falls back to 0.0 for any params dict that doesn't
    # carry it (benign/legacy runs).
    delta_D_price = params.get("delta_D_price_init", 0.0)
    P_mkt_prev = params["P0"]
    converge_lag = params.get("P_mkt_converge_lag", 0.0)
    lag_arrival = params.get("lag_arrival", 0.0)

    for day in range(T_cal + 1):
        t = float(day)
        # Arrival lag: gulf production and throughput that DEPARTED lag_arrival
        # days ago are what's reaching refineries today.  BP (pipeline bypass) is
        # already delivering to nearby terminals with negligible incremental lag.
        t_lag = max(0.0, t - lag_arrival)
        P_gulf = curves["P_gulf"](t_lag)
        T_mbd = curves["T"](t_lag)
        BP = curves["BP"](t)

        BL, BL_stock = backlog_step(BL_stock, params["release_rate"], dt)
        S = effective_supply(params["P_und"], P_gulf, T_mbd, BP, BL)

        # Cape-routing pulse (Block B extension): late-arriving tankers rerouted
        # via Cape of Good Hope during the crisis window, arriving in Q3.
        # Observable/priced; not double-counted with OOM (see recovery.py).
        if use_stateful_cape:
            cape_remaining_state, cape_step = cape_ledger_step(
                cape_remaining_state, params["cape_routing_mbbl"],
                params["cape_arrival_duration_days"], dt,
            )
            S += cape_step
        elif include_cape_routing:
            S += cape_routing_flow(t, params)
        if include_hidden_supply:
            if include_iea_depleting:
                # IEA depleting: background is the non-IEA constant (2.9 mb/d);
                # the IEA exhausting portion is computed separately below.
                hs = non_iea_bg
            else:
                hs = hidden_supply_curve(t)
            if include_china_decomposition:
                # China reserve draw is carved OUT of the hidden-supply pool
                # (out_of_model_supply already contains it).  Add only the
                # non-China steady residual here; china_reserve_step adds the
                # exhausting portion below, keeping pre-exhaustion total == oom.
                hs = max(0.0, hs - china_reserve_draw_rate)
            S += hs

        # IEA strategic-release depleting flow (supply side, exhausting).
        # Taper: full rate while committed stock > iea_taper_cushion; degrades
        # proportionally to zero at exhaustion (R_available-style linear taper).
        # Recommitment: refills the ledger ONCE from iea_recommitment_stock when
        # exhausted; base case = 0 (no second release assumed).
        iea_step = 0.0
        if include_iea_depleting and include_hidden_supply:
            if iea_committed_remaining > 0:
                taper_cushion = params["iea_taper_cushion"]
                taper_frac = (
                    min(1.0, iea_committed_remaining / taper_cushion)
                    if taper_cushion > 0
                    else 1.0
                )
                iea_step = min(
                    params["iea_strategic_draw"] * taper_frac,
                    iea_committed_remaining / dt,
                )
                iea_committed_remaining -= iea_step * dt
                if iea_committed_remaining < 0:
                    iea_committed_remaining = 0.0
            elif not iea_recommitted:
                recommit = params.get("iea_recommitment_stock", 0.0)
                if recommit > 0:
                    iea_committed_remaining = recommit
                    iea_recommitted = True
            S += iea_step

        # China reserve draw (supply side, exhausting): carved from hidden-supply
        # pool — only runs when include_hidden_supply is also True.
        china_reserve_step = 0.0
        if include_china_decomposition and include_hidden_supply and china_reserve_remaining > 0:
            china_reserve_step = min(china_reserve_draw_rate, china_reserve_remaining / dt)
            china_reserve_remaining -= china_reserve_step * dt
            S += china_reserve_step

        # R1 (gap before price destruction) / R7 input.
        G_raw = effective_D_base - S

        # R5: available drawdown rate — full-range inventory-proportional form.
        # B_0 is the reference for "full inventory = R_max delivery"; rate
        # scales down with headroom ((B − B_floor_eff) / (B_0 − B_floor_eff))
        # so inventory level directly governs deliverable rate throughout the
        # whole range, not just in the final cushion zone.
        R_available = available_drawdown_rate(
            B, B_floor_eff, params["R_max"], params["cushion"],
            shape=r_available_shape, B_ref=B_0,
        )

        # R7: solved rationing-avoidance price (depends only on G_raw and
        # R_available — never on P_mkt, so no circularity with R2 below).
        P_star = solve_P_star(
            G_raw, R_available, effective_D_base, params["eps_h"], params["P0"], form=price_star_form,
        )

        # R2: market price is supplied, not solved.
        P_mkt = compute_p_mkt(
            p_mkt_mode, day, params["P0"], P_star, P_mkt_prev, converge_lag,
            exogenous_p_mkt, eia_anchors, futures_anchors,
        )

        # R3: price-elastic demand destruction, lagged toward its target.
        delta_D_price = price_elastic_demand_destruction(
            delta_D_price, P_mkt, params["P0"], effective_D_base, params["eps_h"],
            params["lag_demand"], lag_form=lag_form, form=price_star_form,
        )

        # Dual guard (specs/06 §2 Module 2, §9 D3): cardinal only where BOTH
        # implied demand destruction and the P_star level stay inside
        # historical experience. gap_price_clearable is the citable cardinal
        # quantity when P_star itself is ordinal-only.
        f_implied = implied_demand_destruction_frac(G_raw, R_available, effective_D_base)
        star_tag = p_star_tag(
            P_star, f_implied,
            params["max_historical_demand_destruction_frac"], params["p_star_historical_max_real"],
        )
        gap_clearable = gap_price_clearable(
            R_available, effective_D_base, params["P0"], params["eps_h"],
            params["p_star_historical_max_real"],
        )

        D = demand(effective_D_base, delta_D_price)
        G_resid = net_draw(D, S)  # R4: G_raw - delta_D_price

        # R6: draw inventory up to R_available; excess is physical rationing.
        B_new, covered, physical_rationing = draw_inventory(B, G_resid, dt, R_available)

        shortfall = mispricing_shortfall(P_star, P_mkt)
        avoided = rationing_avoided(P_mkt, P_star)
        days_of_cover = B_new / D if D > 0 else float("inf")

        # Quantity-space headline (specs/06 §2 Module 2, M2b build 2026-07-25):
        # unavoidable_rationing = gap(t) - R_available(t) - delta_D_price(t)
        #   = G_raw - R_available - delta_D_price = G_resid - R_available.
        # An EXACT identity (no clipping) so R_available + delta_D_price +
        # unavoidable_rationing == G_raw always — equals physical_rationing
        # exactly on any day the rate-limited regime binds (G_resid > R_available);
        # negative once/if a branch escapes (R_available+delta_D_price alone
        # over-cover the gap).
        unavoidable = G_raw - R_available - delta_D_price

        result.steps.append(
            StepState(
                t=day,
                B=B_new,
                BL_stock=BL_stock,
                S=S,
                D=D,
                G_raw=G_raw,
                G=G_resid,
                BL=BL,
                P_gulf=P_gulf,
                T=T_mbd,
                BP=BP,
                delta_D_price=delta_D_price,
                P_mkt=P_mkt,
                P_star=P_star,
                R_available=R_available,
                covered=covered,
                physical_rationing=physical_rationing,
                mispricing_shortfall=shortfall,
                rationing_avoided=avoided,
                days_of_cover=days_of_cover,
                china_reserve_remaining=china_reserve_remaining,
                iea_committed_remaining=iea_committed_remaining,
                cape_remaining=cape_remaining_state,
                p_star_tag=star_tag,
                gap_price_clearable=gap_clearable,
                f_implied=f_implied,
                unavoidable_rationing=unavoidable,
            )
        )

        B = B_new
        P_mkt_prev = P_mkt

    result.outcome = compute_race_outcome(result.steps, params["R_max"])
    return result


def plot_buffer_trajectory(result: SimulationResult, output_path: Path, *, title: str) -> None:
    """Save a simple chart showing inventory versus the minimum operational floor."""
    days = [s.t for s in result.steps]
    B_traj = [s.B for s in result.steps]
    B_floor_eff = effective_floor(
        result.params["B_floor_physical"], result.params["political_reserve"]
    )

    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(days, B_traj, color="#2563eb", linewidth=2.2, label="Buffer")
    ax.axhline(
        B_floor_eff,
        color="#dc2626",
        linestyle="--",
        linewidth=1.8,
        label="Operational floor",
    )

    ax.set_xlabel("Days")
    ax.set_ylabel("Buffer (Mbbl)")
    ax.set_title("Buffer vs. minimum floor")
    ax.legend(loc="best", frameon=False)
    ax.grid(True, alpha=0.25)

    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)

    fig.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=180)
    plt.close(fig)


def _format_p_star_for_humans(step: StepState, params: dict[str, float]) -> str:
    """Human-output formatting rule (M2b build, 2026-07-25, specs/06 §2 Module
    2 / CLAUDE.md prohibited citations): a raw ordinal-only P_star number
    must never reach a printed report — only 'ordinal (exceeds
    historical-experience range)' plus which guard condition bound. The
    numeric P_star value stays available in StepState/data structures
    (tagged with p_star_tag) for any downstream analysis that needs it with
    its caveat attached; this function governs HUMAN-FACING text only.
    """
    if step.p_star_tag != "ordinal":
        return f"${step.P_star:.2f} [cardinal]"
    reasons = []
    if step.f_implied > params["max_historical_demand_destruction_frac"]:
        reasons.append(
            f"condition (i): implied demand-destruction frac {step.f_implied:.4f} "
            f"> {params['max_historical_demand_destruction_frac']:.2f}"
        )
    if step.P_star > params["p_star_historical_max_real"]:
        reasons.append(
            f"condition (ii): P_star exceeds the ${params['p_star_historical_max_real']:.0f} "
            "2026-real historical price ceiling"
        )
    reason_text = "; ".join(reasons) if reasons else "dual guard fired"
    return f"ordinal (exceeds historical-experience range) [{reason_text}]"


def _supply_config_tag(hidden_supply: bool) -> str:
    """One-line human-facing label for which supply configuration produced a
    figure (crisis2 hidden-supply resolution, CLAUDE.md 2026-07-25): the two
    configurations diverge by several mb/d at day 0 (out_of_model_supply plus
    the IEA/China/cape ledgers, all gated behind this one flag), so every
    printed gap/rationing/trough figure must say which one it is."""
    return (
        "[config: EIA-net, hidden_supply=ON (iea/china/cape ledgers active)]"
        if hidden_supply else
        "[config: commercial-alone STRESS CASE, hidden_supply=OFF]"
    )


def _format_outcome(result: SimulationResult) -> str:
    final = result.steps[-1]
    o = result.outcome
    return (
        f"B(end)={final.B:.1f} Mbbl  rationing_onset={o.rationing_onset}  "
        f"onset_regime={o.onset_regime}  peak_physical_rationing={o.peak_physical_rationing:.2f} mb/d  "
        f"peak_mispricing_shortfall=${o.peak_mispricing_shortfall:.2f}"
    )


def main() -> None:
    # ponytail: Windows consoles default stdout to the system codepage (cp1252),
    # which can't encode the unicode arrows/approx signs in the report prints
    # below — reconfigure to utf-8 so `make run` completes on Windows.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    config = load_config(ROOT / "config.yaml")
    raw = _load_raw_params(ROOT / "params" / "params.yaml")
    validate_config(config, raw)
    params = load_params(ROOT / "params" / "params.yaml", required=SIMULATION_REQUIRED)

    # Fallback default updated 2026-07-24: "sanguine" is CUT (specs/06 §4).
    p_mkt_mode = str(config.get("p_mkt_mode", "futures_implied"))
    # TOMBSTONE (2026-07-24): the "converge" needed_placeholders branch here is CUT along
    # with the 'converge' P_mkt mode and its P_mkt_converge_lag param (specs/06 §4).
    needed_placeholders = set(PLACEHOLDER_REQUIRED)
    placeholders_used = _resolve_placeholders(raw, params, needed_placeholders)

    T_cal = int(config["T_cal"])
    dt = float(config["dt"])
    r_available_shape = str(config.get("r_available_shape", "linear"))
    lag_form = str(config.get("lag_form", "linear"))
    price_star_form = str(config.get("price_star_form", "isoelastic"))

    # Baseline balance identity (must still hold; price-elastic demand
    # destruction does not touch this — at P_mkt=P0, delta_D_price=0).
    identity = params["P_und"] + params["P_gulf_prewar"]
    if not math.isclose(identity, params["D_base"], rel_tol=1e-6):
        raise AssertionError(
            f"Baseline balance identity broken: P_und+P_gulf_prewar={identity} "
            f"!= D_base={params['D_base']}"
        )

    commercial_params = apply_buffer_scope(params, "commercial")

    # Hidden-supply resolution (CLAUDE.md 2026-07-25): under crisis2 the
    # depleting ledgers (iea_committed_stock, china_reserve_stock) are
    # initialized from the registered crisis2_init_state.json snapshot and
    # are load-bearing — their exhaustion clocks are registered findings, not
    # an optional stress overlay. include_hidden_supply therefore defaults
    # TRUE for crisis2 (config.yaml's own default); the iea/china/cape ledger
    # flags are gated behind it in run_simulation already (they are inert
    # when include_hidden_supply is False), so they follow the same toggle
    # rather than becoming separate config keys. config.yaml's
    # include_hidden_supply: false remains available as an explicitly-labeled
    # commercial-alone stress case (see _supply_config_tag / result_stress
    # below) — never the silent default.
    hidden_supply_default = bool(config.get("include_hidden_supply", True))

    # Unified ledger params: China reserve exhaustion AND IEA committed-stock
    # depletion both wired from the same commercial_params dict the primary
    # result below now runs on.
    # china_import_drop resized to 3.2 mb/d (supply-side only); at alpha_midpoint=0.5:
    #   china_rd = 1.6 mb/d  → exhaustion at ~day 250 (Q4)
    #   iea = 1.8 mb/d       → exhaustion at ~day 323 (Q4)
    #   non_china_non_iea_bg = 4.7 - 1.8 - 1.6 = 1.3 mb/d (constant background)
    # No mutual-exclusivity guard: the unified partition fits within out_of_model_supply.
    needed_china = set(PLACEHOLDER_REQUIRED) | CHINA_DECOMP_PLACEHOLDER_REQUIRED
    params_unified = dict(commercial_params)
    _resolve_placeholders(raw, params_unified, needed_china - set(params_unified))
    all_reserves_params = apply_buffer_scope(params_unified, "all_reserves")

    # PRIMARY / citable result: the resolved crisis2 default — EIA-net supply
    # scope (out_of_model_supply) plus both depleting ledgers plus the cape
    # in-flight pulse, all gated behind hidden_supply_default so a single
    # config.yaml toggle switches between this and the explicit stress case.
    result = run_simulation(
        params_unified, T_cal=T_cal, dt=dt,
        p_mkt_mode=p_mkt_mode, r_available_shape=r_available_shape, lag_form=lag_form,
        price_star_form=price_star_form,
        include_hidden_supply=hidden_supply_default,
        include_iea_depleting=hidden_supply_default,
        include_china_decomposition=hidden_supply_default,
        include_cape_routing=hidden_supply_default,
        cape_stateful=hidden_supply_default,
    )
    result.config = config
    result.placeholders_used = placeholders_used

    result_all_reserves = run_simulation(
        all_reserves_params, T_cal=T_cal, dt=dt,
        p_mkt_mode=p_mkt_mode, r_available_shape=r_available_shape, lag_form=lag_form,
        price_star_form=price_star_form,
        include_hidden_supply=hidden_supply_default,
        include_iea_depleting=hidden_supply_default,
        include_china_decomposition=hidden_supply_default,
        include_cape_routing=hidden_supply_default,
        cape_stateful=hidden_supply_default,
    )

    # Explicit commercial-alone STRESS CASE (hidden_supply=False): the lower-
    # bound scope that excludes out_of_model_supply and both depleting
    # ledgers entirely. Never the silent default — always printed with
    # _supply_config_tag(False) alongside it.
    result_stress = run_simulation(
        commercial_params, T_cal=T_cal, dt=dt,
        p_mkt_mode=p_mkt_mode, r_available_shape=r_available_shape, lag_form=lag_form,
        price_star_form=price_star_form,
        include_hidden_supply=False,
    )

    # Constant-hidden-supply comparison (hidden_supply ON, ledgers held
    # constant rather than depleting) — isolates the depleting-ledger effect
    # from the plain EIA-net-scope effect. See validation/eia_reconciliation.py
    # for the full Q2/Q3/taper-hypothesis analysis.
    result_with_offset = run_simulation(
        commercial_params, T_cal=T_cal, dt=dt,
        p_mkt_mode=p_mkt_mode, r_available_shape=r_available_shape, lag_form=lag_form,
        price_star_form=price_star_form,
        include_hidden_supply=True,
    )

    # IEA committed-stock depleting run: same physical scope as result_with_offset
    # but iea_strategic_draw (1.8 mb/d) is now a FINITE flow draining from the
    # announced 400 Mbbl commitment rather than a perpetual constant.
    # Background non-IEA supply (2.9 mb/d) remains constant.
    # Base case: no recommitment (iea_recommitment_stock = 0).
    result_iea = run_simulation(
        commercial_params, T_cal=T_cal, dt=dt,
        p_mkt_mode=p_mkt_mode, r_available_shape=r_available_shape, lag_form=lag_form,
        price_star_form=price_star_form,
        include_hidden_supply=True,
        include_iea_depleting=True,
    )

    # Unified run: BOTH China reserve exhaustion AND IEA committed-stock
    # depletion, no cape pulse — same params_unified dict the PRIMARY result
    # above now also runs on, kept as its own named result since downstream
    # cascade reporting below reads it directly.
    result_unified = run_simulation(
        params_unified, T_cal=T_cal, dt=dt,
        p_mkt_mode=p_mkt_mode, r_available_shape=r_available_shape, lag_form=lag_form,
        price_star_form=price_star_form,
        include_hidden_supply=True,
        include_china_decomposition=True,
        include_iea_depleting=True,
    )

    # Futures-curve market track: same physical dynamics as result_with_offset
    # (include_hidden_supply=True for scope parity) but P_mkt is the OBSERVED
    # Brent front-month path (peak ~$117 day 64 → near P0 $74 by day 120)
    # rather than the EIA institutional forecast.  This run quantifies the
    # timing mispricing against an independent market signal: P_star (the
    # physically-required rationing-avoidance price) vs what the futures curve
    # actually priced during Q3.
    result_futures = run_simulation(
        commercial_params, T_cal=T_cal, dt=dt,
        p_mkt_mode="futures_implied",
        r_available_shape=r_available_shape, lag_form=lag_form,
        price_star_form=price_star_form,
        include_hidden_supply=True,
    )

    # Q3 = days 126-217; compute average P_star and avg P_mkt for that window.
    Q3_steps = [s for s in result_futures.steps if 126 <= s.t <= 217]
    q3_avg_p_star = sum(s.P_star for s in Q3_steps) / len(Q3_steps) if Q3_steps else float("nan")
    q3_avg_p_mkt = sum(s.P_mkt for s in Q3_steps) / len(Q3_steps) if Q3_steps else float("nan")
    q3_avg_shortfall = sum(s.mispricing_shortfall for s in Q3_steps) / len(Q3_steps) if Q3_steps else float("nan")
    q3_peak_shortfall = max((s.mispricing_shortfall for s in Q3_steps), default=float("nan"))

    chart_path = ROOT / "outputs" / "buffer_rationing_race.png"
    plot_buffer_trajectory(result, chart_path, title=f"Rationing race — buffer trajectory ({p_mkt_mode})")

    s0 = result.steps[0]
    print("Rationing-race model run complete")
    print(f"  T_cal={T_cal} dt={dt} scenario={config.get('scenario')} p_mkt_mode={p_mkt_mode}")
    print(f"  Baseline identity OK: P_und+P_gulf_prewar={identity:.2f} == D_base={params['D_base']:.2f}")
    print(f"  t=0: G(0)={s0.G:.3f}  P_star(0)={_format_p_star_for_humans(s0, params)}  P_mkt(0)={s0.P_mkt:.2f}  delta_D_price(0)={s0.delta_D_price:.4f}")
    print(f"  Block B (real curves):       {_format_outcome(result)}  {_supply_config_tag(hidden_supply_default)}")
    print(f"  All-reserves upper bound:    {_format_outcome(result_all_reserves)}  {_supply_config_tag(hidden_supply_default)}")
    trough_no_offset = min(result_stress.steps, key=lambda s: s.B)
    trough_with_offset = min(result_with_offset.steps, key=lambda s: s.B)
    print(
        f"  Commercial trough WITHOUT hidden-supply offset: {trough_no_offset.B:.0f} Mbbl "
        f"@ day {int(trough_no_offset.t)} {_supply_config_tag(False)}"
    )
    print(
        f"  Commercial trough WITH hidden-supply offset:    {trough_with_offset.B:.0f} Mbbl "
        f"@ day {int(trough_with_offset.t)} (draws at EIA net rate; target ~1300-1400 Dec)  "
        f"{_supply_config_tag(True)}"
    )
    print(f"  PLACEHOLDER (unsourced, band-midpoint) params used: {sorted(placeholders_used)}")
    print(f"  chart -> {chart_path}")

    print()
    print(f"Module 2 (isoelastic P_star, dual guard) — form={price_star_form}  {_supply_config_tag(hidden_supply_default)}:")
    by_day = {int(s.t): s for s in result.steps}
    for d in (0, 30, 90):
        step = by_day.get(d)
        if step is None:
            continue
        print(
            f"  day {d:3d}: P_mkt=${step.P_mkt:.2f}  P_star_tag={step.p_star_tag}  "
            f"gap(G_raw-R_available)={step.G_raw - step.R_available:.2f} mb/d  "
            f"gap_price_clearable={step.gap_price_clearable:.2f} mb/d"
        )

    # ── IEA depleting-flow cascade report ─────────────────────────────────────
    def _q_avg_G(steps: list, days: range) -> float:
        by_day = {int(s.t): s.G for s in steps}
        vals = [by_day[d] for d in days if d in by_day]
        return sum(vals) / len(vals) if vals else float("nan")

    _Q1 = range(0, 35); _Q2 = range(35, 126); _Q3 = range(126, 218); _Q4 = range(218, 310)
    iea_steps = result_iea.steps
    iea_taper_onset   = next((int(s.t) for s in iea_steps
                              if 0 < s.iea_committed_remaining < params["iea_taper_cushion"]), None)
    iea_practical_exh = next((int(s.t) for s in iea_steps if s.iea_committed_remaining < 1.0), None)
    trough_iea        = min(iea_steps, key=lambda s: s.B)
    backlog_exh_day   = int(params["BL_stock_0"] / params["release_rate"])

    if not hidden_supply_default:
        print()
        print(
            "  NOTE: config.yaml selected the commercial-alone STRESS CASE "
            "(include_hidden_supply=false) for the headline 'result' above — the "
            "ledger-cascade sections below (result_iea/result_unified/result_with_offset/"
            "result_futures) are run under the EIA-net configuration regardless, per their "
            "own inline tags, so they are NOT directly comparable to the headline figures."
        )

    print()
    print(f"Unified ledger cascade (China + IEA both exhausting):  {_supply_config_tag(True)}")
    def _q_avg(steps, q_range: range, attr: str = "G") -> float:
        by_day = {int(s.t): getattr(s, attr) for s in steps}
        vals = [by_day[d] for d in q_range if d in by_day]
        return sum(vals) / len(vals) if vals else float("nan")
    _Q1 = range(0, 35); _Q2 = range(35, 126); _Q3 = range(126, 218); _Q4 = range(218, 310)
    china_rd_at_mid = (1.0 - params_unified.get("alpha", 0.5)) * params_unified["china_import_drop"]
    china_exh_day = next((int(s.t) for s in result_unified.steps if s.china_reserve_remaining < 1.0), None)
    iea_exh_day   = next((int(s.t) for s in result_unified.steps if s.iea_committed_remaining  < 1.0), None)
    iea_taper_day = next((int(s.t) for s in result_unified.steps
                          if 0 < s.iea_committed_remaining < params_unified["iea_taper_cushion"]), None)
    trough_unified = min(result_unified.steps, key=lambda s: s.B)
    trough_iea     = min(result_iea.steps,     key=lambda s: s.B)
    print(f"  china_reserve_draw (midpoint): {china_rd_at_mid:.2f} mb/d  "
          f"(china_import_drop={params_unified['china_import_drop']:.1f}, alpha=0.5)")
    print(f"  China exhaustion:              ~day {china_exh_day}  (Q4, ~Oct)")
    print(f"  IEA taper onset:               ~day {iea_taper_day}")
    print(f"  IEA practical exhaustion:      ~day {iea_exh_day}")
    print(f"  Buffer trough (unified):       {trough_unified.B:.0f} Mbbl @ day {int(trough_unified.t)}")
    print(f"  Buffer trough (IEA-only):      {trough_iea.B:.0f} Mbbl @ day {int(trough_iea.t)}")
    print(f"  Buffer trough (constant IEA):  {trough_with_offset.B:.0f} Mbbl @ day {int(trough_with_offset.t)}")
    print()
    print("  Quarterly G_resid (unified vs IEA-only vs constant):")
    for label, qr in [("Q1 (Feb-Mar)", _Q1), ("Q2 (Apr-Jun)", _Q2),
                       ("Q3 (Jul-Sep)", _Q3), ("Q4 (Oct-Dec)", _Q4)]:
        gu = _q_avg(result_unified.steps, qr)
        gi = _q_avg(result_iea.steps,     qr)
        gc = _q_avg(result_with_offset.steps, qr)
        print(f"    {label}: unified={gu:.2f}  iea-only={gi:.2f}  constant={gc:.2f}  mb/d")
    gq2u = _q_avg(result_unified.steps, _Q2)
    gq3u = _q_avg(result_unified.steps, _Q3)
    gq4u = _q_avg(result_unified.steps, _Q4)
    gq3i = _q_avg(result_iea.steps, _Q3)
    gq2i = _q_avg(result_iea.steps, _Q2)
    print(f"  Unified  Q3>Q2: {gq3u > gq2u}  ({gq3u:.2f} vs {gq2u:.2f})  "
          f"Q4>Q3: {gq4u > gq3u}  ({gq4u:.2f} vs {gq3u:.2f})")
    print(f"  IEA-only Q3>Q2: {gq3i > gq2i}  ({gq3i:.2f} vs {gq2i:.2f})  "
          f"[identification: IEA taper alone does NOT explain Q3>Q2]")
    print()
    print("  Cushion-exhaustion cascade (unified, central params):")
    bl_exh = int(params["BL_stock_0"] / params["release_rate"])
    print(f"    Day   0  Crisis onset")
    print(f"    Day  ~{bl_exh:3d}  Floating-storage backlog exhausted")
    print(f"    Day ~{china_exh_day}  China reserves exhausted (~day 250, Q4) [UNSOURCED band]")
    print(f"    Day ~{iea_taper_day}  IEA release taper begins")
    print(f"    Day ~{iea_exh_day}  IEA practical exhaustion")

    print()
    print(f"  non-IEA background supply (constant): {params['out_of_model_supply'] - params['iea_strategic_draw']:.2f} mb/d")
    print(f"  IEA flow at t=0:                      {params['iea_strategic_draw']:.2f} mb/d  (full rate, {params['iea_committed_stock']:.0f} Mbbl ledger)")
    print(f"  Taper onset (remaining < {params['iea_taper_cushion']:.0f} Mbbl):   day {iea_taper_onset}  (~{params['iea_committed_stock'] - params['iea_taper_cushion']:.0f}/{params['iea_strategic_draw']:.1f} \u2248 day {(params['iea_committed_stock'] - params['iea_taper_cushion']) / params['iea_strategic_draw']:.0f})")
    print(f"  Practical exhaustion (<1 Mbbl):       day {iea_practical_exh}")
    print(f"  Buffer trough (IEA depleting):        {trough_iea.B:.0f} Mbbl @ day {int(trough_iea.t)}")
    print(f"  Buffer trough (constant hidden):      {trough_with_offset.B:.0f} Mbbl @ day {int(trough_with_offset.t)}")
    print(f"  Trough delta (depleting vs constant): {trough_iea.B - trough_with_offset.B:.0f} Mbbl")
    print()
    print("  Quarterly net draw G_resid (IEA depleting):")
    for label, qrange in [("Q1 (Feb-Mar)", _Q1), ("Q2 (Apr-Jun)", _Q2),
                           ("Q3 (Jul-Sep)", _Q3), ("Q4 (Oct-Dec)", _Q4)]:
        g = _q_avg_G(iea_steps, qrange)
        g_const = _q_avg_G(result_with_offset.steps, qrange)
        print(f"    {label}: {g:.2f} mb/d  (constant-IEA: {g_const:.2f}, delta: {g - g_const:+.2f})")
    g_q2 = _q_avg_G(iea_steps, _Q2); g_q3 = _q_avg_G(iea_steps, _Q3); g_q4 = _q_avg_G(iea_steps, _Q4)
    q3_gt_q2 = g_q3 > g_q2; q4_gt_q3 = g_q4 > g_q3
    print(f"  Q3>Q2 preserved: {q3_gt_q2}  ({g_q3:.2f} > {g_q2:.2f})")
    print(f"  Q4>Q3 step-down: {q4_gt_q3}  ({g_q4:.2f} > {g_q3:.2f})  \u2190 IEA taper/exhaustion effect")
    print()
    print("  Cushion-exhaustion cascade (central params):")
    print(f"    Day   0  Crisis onset — commercial-alone gap {result_stress.steps[0].G_raw:.2f} mb/d  {_supply_config_tag(False)}")
    print(f"    Day  ~{backlog_exh_day:3d}  Floating-storage backlog exhausted ({params['BL_stock_0']:.0f} Mbbl \u00f7 {params['release_rate']:.1f} mb/d)")
    print(f"    Day ~133  China reserve placeholder exhausted (alpha=0.5, stock=400 Mbbl) [UNSOURCED]")
    print(f"    Day ~{iea_taper_onset}  IEA release taper begins ({params['iea_committed_stock']:.0f} Mbbl ledger, {params['iea_taper_cushion']:.0f} Mbbl cushion)")
    print(f"    Day ~{iea_practical_exh}  IEA practical exhaustion — commercial buffer absorbs full gap")

    q3_ordinal_n = sum(1 for s in Q3_steps if s.p_star_tag == "ordinal")
    print()
    print(f"Futures-implied timing mispricing (Q3 = days 126-217):  {_supply_config_tag(True)}")
    print(f"  Q3 avg P_mkt  (Brent futures actual path): ${q3_avg_p_mkt:.2f}")
    if q3_ordinal_n:
        # Human-output rule (M2b, CLAUDE.md prohibited citations): once ANY
        # day in the averaging window is ordinal, the average itself is a
        # prohibited "average an ordinal P_star" citation (src/price.py's own
        # p_star_out_of_valid_range docstring) — suppress the raw $ figures
        # for P_star AND its derived mispricing_shortfall (same information
        # via subtraction), never just P_star alone.
        print(
            f"  Q3 avg P_star (rationing-avoidance price): ordinal (exceeds historical-experience range) "
            f"on {q3_ordinal_n}/{len(Q3_steps)} days [condition (ii): P_star exceeds the "
            f"${params['p_star_historical_max_real']:.0f} 2026-real historical price ceiling]"
        )
        print(
            "  Q3 avg/peak mispricing shortfall: NOT PRINTED — derived from an ordinal-tagged P_star "
            "(see above); direction/magnitude-of-decoupling signal only, never a $/bbl figure."
        )
    else:
        print(f"  Q3 avg P_star (rationing-avoidance price): ${q3_avg_p_star:.2f} [cardinal]")
        print(f"  Q3 avg mispricing shortfall (P_star - P_mkt when below): ${q3_avg_shortfall:.2f}/bbl")
        print(f"  Q3 peak mispricing shortfall:               ${q3_peak_shortfall:.2f}/bbl")
    print(f"  [Context: curve priced resolution (~$74, day 120) 6d before Q3 start (day 126)]")


if __name__ == "__main__":
    main()
