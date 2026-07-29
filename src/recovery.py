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
