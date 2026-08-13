"""Block B — recovery curves (time-varying drivers).

Implements specs/01-equations-and-data.md § Block B — Recovery curves (B1–B4).
"""

from __future__ import annotations

import math

BLOCK_B_REQUIRED = {
    "T_now",
    "T_ceiling",
    "T_prewar",
    "T_rate",
    "demining_days",
    "P_fast",
    "P_slow",
    "tau_fast",
    "perm_loss",
    "P_gulf_prewar",
    "P_slow_ramp_days",
    "recovery_onset_day",
    "BP_now",
    "BP_ceiling",
    "BP_rate",
    # TOMBSTONE (2026-07-24): "delta_D_base" removed — CUT per
    # specs/06-us-crisis2-architecture.md §4 (cut list). See demand_destruction_delta_D
    # below for the matching function removal. Preserved at tag v1.0-benign-wrap.
    "lag_arrival",
    "shutin_peak_day",
}

# Cape-routing pulse: params required when include_cape_routing=True.
# Tagged observable/priced: tanker tracking (Kpler/Vortexa) can identify Cape-
# rerouted ships in near-real-time; this was never hidden supply.
CAPE_ROUTING_REQUIRED: frozenset[str] = frozenset({
    "cape_routing_mbbl",
    "cape_arrival_start_day",
    "cape_arrival_duration_days",
})

# Peak additional shut-in volume (mb/d) layered on top of the already-modeled
# P_fast+P_slow+perm_loss cut, as storage saturation forces producers to shut
# in more barrels through the deterioration phase. Midpoint of the EIA-implied
# 0.3-0.8 mb/d range (total shut-ins 12.2 -> ~12.8 mb/d, within the 12.5-13
# band); not a separate calibrated param per the task's "one deterioration
# param" scope (shutin_peak_day carries the timing).
SHUTIN_DETERIORATION_MBD = 0.6


def throughput_T(t: float, params: dict[str, float]) -> float:
    """B1: throughput recovery toward sub-pre-war ceiling, gated by demining.

    T_start priority (EVIDENCE-HIERARCHY ORDER, corrected 2026-07-29,
    specs/06 §6 — the same fix pattern as the BP_now/BP_init split):
      1. `T_now_crisis2` x `T_prewar`, if `T_now_crisis2` is present — the
         SOURCED crisis-2.0 corridor observation (Lloyd's List/VesselTracker,
         re-sourced weekly), the correct forward-looking t=0 anchor.
      2. `T_init_mbd`, if present — a MODEL-DERIVED snapshot echo
         (predictions/crisis2_init_state.json T_throughput_mbd, itself the
         old benign engine's own re-run state, not an independent
         observation). Retained ONLY for the day-0 continuity test
         (tests/test_crisis2_init.py); never a forward-looking mechanism
         input as of this fix — see params.yaml's own T_init_mbd rationale.
      3. `T_now` x `T_prewar` — the legacy v1.0-benign-sourced fraction,
         for any params dict that carries neither of the above.
    PRIOR BEHAVIOR (2026-07-24 through 2026-07-28, corrected here): this
    function read `T_init_mbd` (12.21 mb/d) unconditionally when present,
    even though `T_now_crisis2` (re-sourced 2026-07-27 from VesselTracker
    volume data to ~1.0 mb/d, docs/event_ledger.yaml EV-2026-07-27-02) is
    the actually-sourced observation — an evidence-hierarchy inversion of
    the same class as the BP_now incident, ~12x in magnitude. It went
    unnoticed because `min(P_gulf, T+BP)` (src/buffer.py:gulf_to_market) was
    PRODUCTION-BINDING at every T value exercised before this fix (BP_now=8.8
    alone already exceeds P_gulf_init=5.46 regardless of T) — see the
    corridor-binding diagnostic, specs/06 §6, for the full cell-by-cell
    verification, including the one branch (bab_al_mandab_closure, BP
    reduced to 2.8) where the choice of T DOES now flip the regime.
    """
    if "T_now_crisis2" in params:
        T_start = params["T_now_crisis2"] * params["T_prewar"]
    else:
        T_start = params.get("T_init_mbd", params["T_now"] * params["T_prewar"])
    T_end = params["T_ceiling"] * params["T_prewar"]

    if t < params["demining_days"]:
        return T_start

    t_eff = t - params["demining_days"]
    if params["T_rate"] <= 0:
        return T_end
    frac = 1.0 - math.exp(-t_eff / params["T_rate"])
    return T_start + (T_end - T_start) * frac


def throughput_T_two_stage(t: float, params: dict[str, float]) -> float:
    """B1 variant — two-stage corridor recovery (coupling build C1, specs/06
    §10 item 2, 'Corridor recovery: two stages, not one gate'). Used ONLY for
    the full_de_escalation branch (src/model.py:_block_b_curves dispatches on
    the branch's own params overlay); crisis2_baseline and
    bab_al_mandab_closure keep calling `throughput_T` above, unchanged.

    Stage 1 — route substitution, UNGATED by demining_days: starts at
    `deescalation_trigger_day_crisis2 + partial_onset_days`, ramps LINEARLY
    over `partial_ramp_days` from T_start to T_partial_ceiling*T_prewar. This
    resolves the demining-gate falsification (docs/event_ledger.yaml
    EV-2026-07-09-01): June's partial recovery happened with the central
    channel unmined, via route substitution, so stage 1 must not wait on
    `demining_days`.

    Stage 2 — full recovery, GATED by demining_days exactly as before: starts
    no earlier than `deescalation_trigger_day_crisis2 + demining_days`, then
    reuses the SAME exponential-approach shape as the legacy single-gate
    ramp (T_rate-driven, un-re-sourced, carried unchanged per specs/06 §10
    item 2's own 'shape un-re-sourced, carried' flag) to close the remaining
    distance from T_partial_ceiling*T_prewar to T_ceiling*T_prewar.

    T(t) is the max of the two stages at every t — stage 2, once active,
    never returns a value below stage 1's own ceiling (T_partial_ceiling is
    stage 2's own start-of-ramp value), and stage 1 alone is monotone
    non-decreasing, so this is equivalent to "whichever stage is furthest
    along," with no discontinuity at the stage-2 start day.
    """
    if "T_now_crisis2" in params:
        T_start = params["T_now_crisis2"] * params["T_prewar"]
    else:
        T_start = params.get("T_init_mbd", params["T_now"] * params["T_prewar"])
    T_partial = params["T_partial_ceiling"] * params["T_prewar"]
    T_end = params["T_ceiling"] * params["T_prewar"]
    trigger = params.get("deescalation_trigger_day_crisis2", 0.0)

    # Stage 1: ungated linear ramp toward the partial ceiling.
    onset = trigger + params["partial_onset_days"]
    ramp_days = params["partial_ramp_days"]
    if t < onset:
        stage1 = T_start
    elif ramp_days <= 0:
        stage1 = T_partial
    else:
        frac = min((t - onset) / ramp_days, 1.0)
        stage1 = T_start + (T_partial - T_start) * frac

    # Stage 2: demining-gated exponential approach from the partial ceiling
    # to the full ceiling — same shape/time-constant as the legacy single-gate
    # ramp (throughput_T above), just anchored at T_partial instead of T_start.
    stage2_start = trigger + params["demining_days"]
    if t < stage2_start:
        stage2 = T_start
    elif params["T_rate"] <= 0:
        stage2 = T_end
    else:
        t_eff = t - stage2_start
        frac2 = 1.0 - math.exp(-t_eff / params["T_rate"])
        stage2 = T_partial + (T_end - T_partial) * frac2

    return max(stage1, stage2)


def corridor_stage_label(t: float, params: dict[str, float]) -> str:
    """Human-readable stage label for the two-stage corridor mechanism, at
    time t — 'flat' (pre-stage-1), 'stage1' (route substitution ramping or
    holding at the partial ceiling), 'stage2' (demining complete, ramping or
    holding at the full ceiling). Report-formatting helper only; does not
    affect any simulated quantity."""
    trigger = params.get("deescalation_trigger_day_crisis2", 0.0)
    if t >= trigger + params["demining_days"]:
        return "stage2"
    if t >= trigger + params["partial_onset_days"]:
        return "stage1"
    return "flat"


def production_P_gulf(t: float, params: dict[str, float]) -> float:
    """B2: deterioration phase, then post-crisis baseline plus fast shut-in
    restart plus slow tail, capped below pre-war minus perm_loss.

    The baseline that never shut in (P_gulf_prewar minus the fast/slow/permanent
    shut-in volumes) keeps flowing from t=0, but it is NOT flat through the
    full pre-recovery window: EIA reports shut-ins still RISING (11.3 mb/d in
    May, rising through 2Q26) as storage saturates and producers are forced to
    shut in additional volumes. baseline_remaining therefore deteriorates
    further, ramping an extra shut-in volume up to shutin_peak_day (the
    storage-saturation peak, ~Q2/Q3 boundary), then lets that extra volume
    decay away (same tau_fast time constant as the recovery ramp) so the
    ceiling is unaffected once recovery completes. Recovery of the original
    fast/slow shut-in volumes is gated by recovery_onset_day — before that
    day, only the deterioration term moves; strait flows only slowly resuming
    from 3Q26 onward.
    """
    # P_gulf_init, if present (crisis-2.0 M0a build, 2026-07-24), OVERRIDES the
    # derived baseline_0 with the crisis-2.0 day-0 anchor (predictions/
    # crisis2_init_state.json P_gulf_mbd) directly — same fresh-buffer-trap-
    # style split as B_init/T_init_mbd: baseline_0 as derived below assumes a
    # fresh benign-clock t=0 deterioration/restart trajectory, which does not
    # reproduce the crisis-2.0 epoch's already-133-days-elapsed state. Falls
    # back to the legacy derived formula when absent.
    baseline_0 = params.get(
        "P_gulf_init",
        params["P_gulf_prewar"] - (params["P_fast"] + params["P_slow"] + params["perm_loss"]),
    )

    peak_day = params["shutin_peak_day"]
    if t <= peak_day:
        extra_shutin = SHUTIN_DETERIORATION_MBD * (t / peak_day if peak_day > 0 else 1.0)
    else:
        t_decay = t - peak_day
        if params["tau_fast"] <= 0:
            extra_shutin = 0.0
        else:
            extra_shutin = SHUTIN_DETERIORATION_MBD * math.exp(-t_decay / params["tau_fast"])

    baseline_remaining = baseline_0 - extra_shutin

    # Time elapsed since production recovery onset (zero during the flat phase).
    recovery_onset = params.get("recovery_onset_day", 0.0)
    t_rec = max(0.0, t - recovery_onset)

    if params["tau_fast"] <= 0:
        fast = params["P_fast"]
    else:
        fast = params["P_fast"] * (1.0 - math.exp(-t_rec / params["tau_fast"]))

    ramp_days = params["P_slow_ramp_days"]
    if ramp_days <= 0:
        slow_frac = 1.0
    else:
        slow_frac = min(t_rec / ramp_days, 1.0)
    slow = params["P_slow"] * slow_frac

    ceiling = params["P_gulf_prewar"] - params["perm_loss"]
    return min(baseline_remaining + fast + slow, ceiling)


def production_capacity_crisis2(params: dict[str, float]) -> float:
    """Coupling build C2 (specs/06 §10 items 1/3): P_capacity, the ceiling
    production ramps TOWARD (not jumps to — see production_ramp_step below).

    TOMBSTONE (build C4, commit-to-follow, discovered build C3 (`cef01ec`),
    fixed here): the ORIGINAL formula derived `P_gulf_prewar_model` INLINE,
    every call, as `P_gulf_init + P_fast + P_slow + perm_loss`, then computed
    `P_capacity = P_gulf_prewar_model − perm_loss − damage_shutin` — perm_loss
    was added composing the baseline and subtracted straight back out
    deriving the ceiling, CANCELING ALGEBRAICALLY (`P_capacity` reduced to
    `P_gulf_init + P_fast + P_slow − damage_shutin`, independent of
    perm_loss). C3 (specs/06 §10 item 6e, task item 4d) discovered this and
    reported it as a structural finding without fixing it (out of that
    task's scope) — every perm_loss draw across its full band produced the
    identical escape day. Build C4 fixes it: `P_gulf_prewar_model` is now a
    FROZEN params.yaml value (`params["P_gulf_prewar_model"]`), derived ONCE
    from the same P_gulf_init + P_fast + P_slow + perm_loss(central)
    arithmetic (5.459354838709676 + 10.5 + 1.3 + 0.4 = 17.659354838709675
    mb/d, params.yaml's own rationale shows the arithmetic) and never
    recomputed from a LIVE perm_loss again — so a swept/scenario perm_loss
    value no longer has anything to cancel against.

    P_capacity = P_gulf_prewar_model − perm_loss − damage_shutin, where
    P_gulf_prewar_model is the frozen baseline above (NOT the same number as
    the pre-existing P_gulf_prewar param, 18.0 — a ~0.34 mb/d discrepancy
    between the two independently-arrived-at pre-war figures; this is the
    SAME 0.34 residual the day-0 continuity tolerance, specs/06 §10 item 6a,
    tests/test_coupling_c2.py, absorbs — disclosed, not tuned away), and
    damage_shutin is the residual channel from the corridor-coupling
    diagnostic (specs/06 §10 item 3) — PROVISIONAL, single-source-derived.
    """
    return params["P_gulf_prewar_model"] - params["perm_loss"] - params["damage_shutin"]


def production_ramp_step(
    t: float,
    P_gulf_prev: float,
    target: float,
    target_baseline: float,
    direction: str,
    crossing_day: float,
    restart_onset_days: float,
    restart_halflife_days: float,
    shutdown_lag_days: float,
    dt: float,
) -> tuple[float, str, float]:
    """Coupling build C2 (specs/06 §10 item 3): production does not jump to
    `target` (= min(P_capacity, offtake), computed by the caller — see
    src/model.py's step-loop comment for why `storage_absorption` from the
    spec's literal min() formula is realized through the FS ledger's own
    'absorb' job on the RAMPED production vs offtake gap, rather than folded
    into this function's own target ceiling) — it ramps toward it,
    ASYMMETRICALLY by construction.

    CROSSING DETECTION IS ON TARGET vs `target_baseline` — a FIXED reference
    (target(0), computed ONCE by the caller before the day loop and never
    updated) — NOT on the static gap between `target` and `P_gulf_prev`, and
    NOT on target's day-to-day delta either (an earlier version of this
    function compared `target` to the PREVIOUS day's target instead, which
    breaks the moment target plateaus mid-ramp — e.g. full_de_escalation's
    target holds flat between stage-1 completing and stage-2 starting — a
    plateau would spuriously read as 'no restart in progress' and freeze
    P_gulf mid-ramp even with a large gap still open). Comparing against the
    FIXED day-0 baseline instead means: a target that is CURRENTLY above
    where it started is, and stays, in an active restart regime for as long
    as that holds — through any plateau — until it either converges or
    target itself falls back toward/below the baseline.

    This matters for TWO cases specs/06 §10 item 6 (a)/(d) both exercise:
    crisis2_baseline's target is CONSTANT forever (T and BP both held flat)
    but sits ~0.34 mb/d above the day-0 P_gulf_init anchor — the disclosed
    day-0 continuity residual (item 6a), a snapshot/derivation artifact, not
    a genuine corridor-state change. Since target NEVER departs from its own
    baseline there, direction stays 'neutral' forever — P_gulf stays pinned
    at its anchor, and the 0.34 mb/d gap persists unchanged for FS to drain
    at a steady rate (item 6d: exhausts in ~55-75 days). full_de_escalation's
    target DOES genuinely rise above its own baseline once stage-1 lifts T,
    and stays elevated (through the stage-1/stage-2 plateau) all the way to
    T_ceiling — production keeps ramping continuously across that whole
    window, not just at the moment of the initial crossing.

    RESTART (target > target_baseline): frozen for `restart_onset_days`
    after the day target first rose above target_baseline (`crossing_day`),
    then closes the gap to target via the SAME per-step relaxation
    convention throughput_T's T_rate already uses (`1 - exp(-dt/tau)`
    applied each step, tau=restart_halflife_days — mathematically identical
    to the continuous form for a constant target, and correctly tracks a
    MOVING target under the two-stage corridor ramp). Calibration check
    (tests/test_coupling_c2.py, specs/06 §10 item 6c): a constant-target
    ramp with restart_halflife_days=30 reaches ~75% closed 6 weeks after the
    onset delay ends — inside the task's 70-80% Kuwait-scaled acceptance
    band. Despite the param's name, this is a `1-exp(-t/tau)` TIME CONSTANT,
    not a literal `0.5**(t/halflife)` half-life — the name is inherited from
    the spec's own prose; the math is what the calibration target requires
    (0.5**(t/h) would only reach ~62% at 6 weeks with h=30, missing the
    band).

    SHUTDOWN (target < target_baseline): frozen for `shutdown_lag_days` (FS
    absorbs the excess in the meantime, per its own 'absorb' job), then
    SNAPS DIRECTLY to target — no separate shutdown ramp-shape param exists
    in specs/06 §10 item 3 (only a lag, no half-life), so once the grace
    period ends the transition is immediate rather than gradual. Documented
    ASYMMETRY, not an oversight: FS's absorption already smooths the
    pre-lag window, so the post-lag adjustment reflects an operational
    shut-in decision on a much faster timescale than a multi-week restart.

    `direction`/`crossing_day` are carried state: `direction` is which
    regime was active as of the PREVIOUS step ('neutral' if target ==
    target_baseline); `crossing_day` is the day the CURRENT direction began
    (reset whenever direction flips). Returns
    (new_P_gulf, new_direction, new_crossing_day).
    """
    if math.isclose(target, target_baseline, abs_tol=1e-9):
        new_direction = "neutral"
    elif target > target_baseline:
        new_direction = "restart"
    else:
        new_direction = "shutdown"

    if new_direction != direction:
        crossing_day = t

    if new_direction == "neutral":
        return P_gulf_prev, new_direction, crossing_day

    elapsed = t - crossing_day

    if new_direction == "restart":
        if elapsed < restart_onset_days:
            return P_gulf_prev, new_direction, crossing_day
        if restart_halflife_days <= 0:
            return target, new_direction, crossing_day
        frac = 1.0 - math.exp(-dt / restart_halflife_days)
        return P_gulf_prev + (target - P_gulf_prev) * frac, new_direction, crossing_day

    # shutdown
    if elapsed < shutdown_lag_days:
        return P_gulf_prev, new_direction, crossing_day
    return target, new_direction, crossing_day


def bypass_BP(t: float, params: dict[str, float]) -> float:
    """B3: bypass pipeline ramp from BP_now toward BP_ceiling at BP_rate."""
    return min(params["BP_now"] + params["BP_rate"] * t, params["BP_ceiling"])


# TOMBSTONE (2026-07-24): demand_destruction_delta_D (B4, flat MVP demand haircut) CUT
# along with its delta_D_base param — never wired into the active rationing-race
# mechanism; superseded by the isoelastic Module 2 form (specs/06 §2). CUT per
# specs/06-us-crisis2-architecture.md §4. Preserved at tag v1.0-benign-wrap.


def throughput_ceiling_mb_d(params: dict[str, float]) -> float:
    """Maximum throughput in mb/d (T_ceiling fraction × T_prewar)."""
    return params["T_ceiling"] * params["T_prewar"]


def production_ceiling_mb_d(params: dict[str, float]) -> float:
    """Maximum recoverable Gulf production (pre-war minus permanent loss)."""
    return params["P_gulf_prewar"] - params["perm_loss"]


def cape_routing_flow(t: float, params: dict[str, float]) -> float:
    """B5: Cape-of-Good-Hope rerouting supply pulse (Block B extension).

    Ships loaded at Gulf terminals during the crisis window (~days 35-125) that
    could not transit Hormuz rerouted via Cape of Good Hope, adding ~45 extra
    transit days (vs the standard lag_arrival=45d Hormuz route). These barrels
    arrive as a distributed supply pulse in Q3 (~days 125-215), structurally
    distinct from:
      - BL_stock: floating storage at the Gulf, exhausted day ~8
      - gulf_to_market: Hormuz/bypass flows with lag_arrival=45
      - OOM residual: calibrated against Q2 balance only

    Observable/priced: Kpler/Vortexa can track Cape-rerouted tankers in
    near-real-time; this supply was never hidden from the market.

    NO-DOUBLE-COUNT rationale: OOM was calibrated to match Q2 EIA balance.
    The Q2 balance already reflects Cape ships NOT having arrived yet in Q2.
    These barrels arrive in Q3 — a period not covered by the OOM calibration.
    Gulf_to_market with lag_arrival=45 implicitly put these barrels in Q2;
    the cape_routing_flow corrects the timing for the Q3 arrival reality.
    The OOM implicitly absorbed the Q2 timing error during calibration;
    adding cape_routing in Q3 fixes the forward deficit without re-opening Q2.
    """
    start    = params["cape_arrival_start_day"]
    duration = params["cape_arrival_duration_days"]
    total    = params["cape_routing_mbbl"]
    if total <= 0.0 or duration <= 0.0:
        return 0.0
    if start <= t < start + duration:
        return total / duration
    return 0.0


def cape_ledger_step(
    cape_remaining: float,
    cape_routing_mbbl: float,
    cape_arrival_duration_days: float,
    dt: float,
) -> tuple[float, float]:
    """Crisis-2.0 IN-FLIGHT cape ledger step (M0a build, 2026-07-24, specs/06
    §2 Module 0, D1). Unlike cape_routing_flow (a pure function of absolute
    t against the OLD/benign clock's cape_arrival_start_day), this is a
    STATEFUL depleting ledger, re-indexed to the crisis-2.0 clock: at
    crisis-2.0 t=0 the pulse is already ~9% arrived (8.27 of 93 Mbbl, per
    predictions/crisis2_init_state.json), so params.yaml's cape_remaining
    (84.7333 Mbbl) is the correct starting balance, drawn at the ORIGINAL
    uniform rate (cape_routing_mbbl / cape_arrival_duration_days = 93/90 =
    1.0333 Mbbl/day) until self-extinguishing (~82 days) — never negative,
    and with no mechanism to increase it (new loadings are hard-zero,
    enforced separately by the config validation guard, src/io.py check 4).

    Returns (new_remaining, flow_this_step) — mirrors src/spr.py's
    run_spr_ledger / src/model.py's inline iea_committed_remaining and
    china_reserve_remaining depleting-ledger pattern.
    """
    if cape_remaining <= 0.0 or cape_arrival_duration_days <= 0.0:
        return max(cape_remaining, 0.0), 0.0
    rate = cape_routing_mbbl / cape_arrival_duration_days
    flow = min(rate, cape_remaining / dt)
    new_remaining = max(cape_remaining - flow * dt, 0.0)
    return new_remaining, flow
    return 0.0


def floating_storage_step(
    FS_remaining: float,
    corridor_capacity: float,
    P_gulf: float,
    FS_cap: float,
    dt: float,
    FS_max_drain_rate: float = float("inf"),
) -> tuple[float, float]:
    """Floating-storage passthrough ledger (coupling build C1, specs/06 §10
    item 4, 'Floating storage: one small state, two jobs'). NOT the cape
    ledger above: cape_remaining tracks in-transit historical loadings
    (already left the Gulf, arriving on their own old-clock schedule);
    FS tracks Gulf-side crude already loaded and floating, still waiting for
    Hormuz/bypass transit — the two states never share a barrel, and neither
    function reads the other's state (see tests/test_coupling_c1.py's
    FS/cape partition test for the conservation check).

    Two jobs, one state, mutually exclusive per step:
      - Job 1, DRAIN (corridor_capacity > P_gulf): spare corridor capacity
        lets already-loaded floating barrels transit ahead of fresh
        production. `flow` is the S(t)-additive drain rate — same additive
        treatment as `cape_ledger_step`'s flow, added directly to S(t).
        Bounded not only by spare capacity and remaining stock but also by
        `FS_max_drain_rate` (build C3, specs/06 §10 item 6b) — a sourced
        loading/berth-limited throughput ceiling. Without this cap, a large
        offtake-production gap (the normal shape of a fast corridor-coupling
        ramp) let a single day's drain spike to whatever spare capacity
        allowed, reproducing an unrealistic >20x export/production ratio
        instead of the observed ~1.6-2.1x June wedge (96->23 Mbbl, ~73 Mbbl
        cleared over the episode window, Kpler via Reuters) — see
        FS_max_drain_rate's own params.yaml rationale and
        tests/test_coupling_c2.py::test_june_replay_production_rise_shape.
      - Job 2, ABSORB (corridor_capacity < P_gulf): production exceeds what
        the corridor can carry; `gulf_to_market` (src/buffer.py) already
        caps S(t) at corridor_capacity, so the excess production is never
        counted in S — absorption here is bookkeeping only (that excess
        finds tank space instead of being discarded), capped at FS_cap, and
        does NOT reduce `flow` (returned 0.0 whenever absorbing). Not
        rate-limited by FS_max_drain_rate — that cap is a loading/berth
        throughput limit on DEPARTING cargo, not on tanks accepting excess
        production.

    Self-extinguishing both directions: never drains below 0, never absorbs
    above FS_cap. Returns (new_remaining, drain_flow).
    """
    spare = corridor_capacity - P_gulf
    if spare > 0.0:
        drain = min(spare, FS_remaining / dt, FS_max_drain_rate) if dt > 0 else 0.0
        drain = max(drain, 0.0)
        new_remaining = max(FS_remaining - drain * dt, 0.0)
        return new_remaining, drain
    deficit = -spare
    headroom = FS_cap - FS_remaining
    absorb = min(deficit, headroom / dt) if dt > 0 else 0.0
    absorb = max(absorb, 0.0)
    new_remaining = min(FS_remaining + absorb * dt, FS_cap)
    return new_remaining, 0.0
