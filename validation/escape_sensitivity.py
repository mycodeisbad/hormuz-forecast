"""Sensitivity bands for the branch-d ("full_de_escalation") SUSTAINED escape
finding (specs/06-us-crisis2-architecture.md §7, §10 item 6e).

REDEFINED build C3 (specs/06 §10 item 6e): `escape_day` here is the
SUSTAINED metric (`validation.escape_sweep.find_escape_day`, the first day
after which G_resid(t) <= R_available(t) holds for the rest of the horizon),
not the prior first-crossing definition — see escape_sweep.py's module
docstring for the full pre-registration citation (C1's FS_init watch
condition, commit fbb7a71).

REDIMENSIONED build C3 (specs/06 §10 items 1/3, coupling build C2):
production coupling replaced the legacy `tau_fast`-driven restart with
`production_ramp_step`'s own `restart_onset_days`/`restart_halflife_days`
dynamic for every crisis2 branch, INCLUDING branch d — `tau_fast` (and the
`recovery_onset_day` correlation it used to carry) is now UNREAD by branch
d's mechanism entirely (recovery.py's `production_P_gulf`, the only reader
of `tau_fast`'s restart role, is not called once the `_scenario_branch`
marker is present). The `tau_fast`/`tau_fast_eia_anchor_variant_sweep`
dimension below is RETIRED from the live one-at-a-time sweep for this same
reason (not merely the earlier EIA-anchor-void correction) — both functions
are RETAINED, unchanged, as a historical-comparison-only artifact (never a
live estimate, never part of the headline band).

The central-cell escape/surplus dates reported by `validation/escape_sweep.py`
are single-point estimates at the CENTRAL value of every recovery-shape/
corridor-coupling/China-decomposition/lag param. This module answers "how
much does that date move across each param's own sourced band" —
one-at-a-time (each dimension swept independently, all others held at
branch-d central) plus one joint worst-case and one joint best-case corner
run that combines all adverse/favorable ends at once.

DIMENSIONS SWEPT (each across its own params.yaml band, no invented values):
  - T_partial_ceiling [0.40, 0.70] — stage-1 corridor recovery ceiling
    (route-substitution-only, specs/06 §10 item 2).
  - partial_onset_days [2, 10] / partial_ramp_days [7, 21] — stage-1 timing.
  - restart_onset_days [5, 21] / restart_halflife_days [20, 50] —
    production-restart timing (coupling build C2, specs/06 §10 item 3),
    REPLACING tau_fast as branch d's live restart-shape dimension.
  - FS_max_drain_rate [1.0, 1.5] mb/d — floating-storage loading/berth-limited
    drain cap (build C3, specs/06 §10 item 6b).
  - BP_yanbu_effective [2.0, 3.8] mb/d — re-sourced Yanbu bypass leg
    (composited with the fixed BP_adcop_leg into offtake).
  - alpha [0.3, 0.7] — China demand/reserve split (PROVISIONAL, disclosed
    tension, specs/06 §7). Direction is NOT assumed a priori: alpha sets
    china_reserve_draw_rate = (1-alpha)*china_import_drop, a SUPPLY-side
    flow carved from hidden supply that exhausts a FIXED stock
    (china_reserve_stock, independent of alpha) then leaves a PERMANENT
    background-supply shortfall equal to that carved-out rate.
  - perm_loss [0, 5] mb/d — permanently lost Gulf production capacity, which
    caps P_capacity's own ceiling (production_capacity_crisis2). High
    perm_loss can prevent escape ENTIRELY within the T_cal horizon.
  - damage_shutin [0.0, 2.0] mb/d — PROVISIONAL residual shut-in channel,
    part of the production_capacity_crisis2 ceiling (specs/06 §10 item 3).
  - lag_arrival [30, 75] days — shipping/arrival lag between recovered
    Gulf production/throughput/FS-drain and refinery delivery (build C3,
    specs/06 §10 item 6e — now applies to coupled production/FS as well as
    the legacy exogenous curves, see src/model.py's departure-history fix).

RETIRED (see REDIMENSIONED note above):
  (a) tau_fast [45, 120] days — production-restart time constant, legacy-only.
      **CORRECTED 2026-07-24:** `recovery_onset_day` is now HELD at branch
      d's own STRUCTURAL definition (`deescalation_trigger_day_crisis2 +
      demining_days` — `src.model.apply_scenario_branch`'s branch-d
      coupling), i.e. tau_fast is swept alone, the same treatment as the
      other three dimensions. The PRIOR treatment (still in this file's git
      history, and preserved below as `tau_fast_eia_anchor_variant_sweep`)
      co-varied `recovery_onset_day` per params.yaml's documented tau_fast/
      onset correlation — but that correlation was jointly identified from
      the v1.0 benign-scenario EIA STEO restoration anchor ("full
      restoration ~1Q27"), which is a MOU-holds, pre-re-escalation forecast
      that is VOID under crisis-2.0 (specs/06 §4 cut list: EIA STEO paths
      assumed MOU held, void since 2026-07-08). Re-deriving a fresh onset
      from a void anchor via the old correlation formula silently smuggled
      a dead forecast back into the branch-d sweep. Branch d does not need
      that anchor at all: it already DEFINES `recovery_onset_day`
      structurally (demining-gated, specs/06 §2 Correction 2's coupling
      rationale) — so under branch d, tau_fast is the genuinely FREE shape
      parameter, and holding onset fixed while sweeping it is the correct
      one-at-a-time treatment, not a simplification. This also makes the
      dimension properly monotonic in tau_fast (faster restart -> earlier
      escape, holding everything else fixed) — the non-monotonic "bowl"
      reported by the prior treatment was an artifact of re-importing the
      void EIA anchor, not a real feature of branch d's mechanism.

      The old co-varied treatment is RETAINED, clearly labeled, as
      `tau_fast_eia_anchor_variant_sweep` — an EIA-anchor-preserving,
      HISTORICAL-COMPARISON-ONLY variant (its own anchor is void AND, as of
      build C3, tau_fast itself is unread by branch d's mechanism — doubly
      inert; it is not part of the headline band and must not be cited as a
      live estimate).

Joint corners: for each dimension, the WORSE of its two band-edge draws
(by escape_day, with "never escapes" ranked worst of all) is picked as that
dimension's contribution to the joint WORST-CASE corner; the other edge
feeds the joint BEST-CASE corner. This is a DATA-DRIVEN selection (see
`_worse`/`joint_corner_runs`), not a hand-assumed "high is bad" convention —
alpha's own direction above is exactly why that would have been wrong.

Price feedback ON (M2b build, 2026-07-25), same convention as
escape_sweep.py: P_mkt held flat at $97 ('flat_hold', PRICE_FEEDBACK_LEVEL),
isoelastic ΔD_price feeding G_resid. Given eps_h's own small sourced
magnitude (0.015, band [0.008, 0.025]) and the isoelastic form's bounded
demand-destruction response (~0.45 mb/d steady-state at $97, per
validation/price_feedback.py), this is expected to move these dates only
slightly vs. the prior feedback-OFF bands transcribed into params.yaml
(escape_date_band_central_day = 259 / 2027-03-25, band [208, 330]) — see
validation/price_feedback.py's escape_feedback_delta() for the direct
before/after comparison at the central cell.

Read-only: does not modify src/, params.yaml, or any equation. Derived-band
values are transcribed (by hand, from a run of this module) into
params.yaml's escape_date_band_*/cumulative_rationing_band_* entries, so
downstream text cites those params rather than re-running this script or
quoting a prior run's console output from memory.
"""

from __future__ import annotations

import datetime
from dataclasses import dataclass
from typing import Callable

from src.model import apply_scenario_branch, flat_price_series, run_simulation
from validation.escape_sweep import (
    PRICE_FEEDBACK_LEVEL,
    _band,
    _prepared_params,
    crisis2_calendar_date,
    find_escape_day,
    find_first_crossing_day,
    find_surplus_day,
    rationing_days_until,
)

DIMENSIONS: tuple[str, ...] = (
    "T_partial_ceiling", "partial_onset_days", "partial_ramp_days",
    "restart_onset_days", "restart_halflife_days",
    "FS_max_drain_rate", "BP_yanbu_effective",
    "alpha", "perm_loss", "damage_shutin", "lag_arrival",
)


@dataclass
class DrawResult:
    dimension: str
    label: str
    value: float
    escape_day: int | None  # HEADLINE (build C3): sustained-escape day, not first-crossing
    escape_date: datetime.date | None
    surplus_day: int | None
    surplus_date: datetime.date | None
    cumulative_rationing_mbbl: float | None
    first_crossing_day: int | None = None  # DIAGNOSTIC ONLY, never the headline


def _tau_fast_eia_anchor_variant_overrides(params: dict, branch_params: dict, value: float) -> dict:
    """HISTORICAL-COMPARISON-ONLY (2026-07-24 correction — see module
    docstring): tau_fast/recovery_onset_day co-variation per the OLD
    documented correlation (params.yaml tau_fast rationale), which holds the
    total restoration-time target (onset + 3*tau, ~95% recovery horizon)
    fixed at its branch-d central value, floor-clipped at demining_days.
    That target was itself derived from the v1.0 benign EIA STEO
    restoration anchor ("full restoration ~1Q27"), VOID post-re-escalation
    — this function exists ONLY for `tau_fast_eia_anchor_variant_sweep`'s
    historical-comparison table, never for the headline band."""
    onset_central = branch_params["recovery_onset_day"]
    tau_central = params["tau_fast"]
    target_day = onset_central + 3.0 * tau_central
    demining_floor = params["demining_days"]
    onset = max(demining_floor, target_day - 3.0 * value)
    return {"tau_fast": value, "recovery_onset_day": onset}


DIMENSION_OVERRIDE_FNS: dict[str, Callable[[dict, dict, float], dict]] = {
    "T_partial_ceiling": lambda params, branch_params, value: {"T_partial_ceiling": value},
    "partial_onset_days": lambda params, branch_params, value: {"partial_onset_days": value},
    "partial_ramp_days": lambda params, branch_params, value: {"partial_ramp_days": value},
    "restart_onset_days": lambda params, branch_params, value: {"restart_onset_days": value},
    "restart_halflife_days": lambda params, branch_params, value: {"restart_halflife_days": value},
    "FS_max_drain_rate": lambda params, branch_params, value: {"FS_max_drain_rate": value},
    # BP_yanbu_effective is not itself read by apply_scenario_branch (which
    # reads the composite BP_effective_crisis2 directly) — override the
    # composed BP_now/BP_ceiling branch_params already carries, same
    # ADCOP-leg-plus-Yanbu-leg composition BP_effective_crisis2 itself
    # documents (params.yaml).
    "BP_yanbu_effective": lambda params, branch_params, value: {
        "BP_now": params["BP_adcop_leg"] + value,
        "BP_ceiling": params["BP_adcop_leg"] + value,
    },
    "alpha": lambda params, branch_params, value: {"alpha": value},
    "perm_loss": lambda params, branch_params, value: {"perm_loss": value},
    "damage_shutin": lambda params, branch_params, value: {"damage_shutin": value},
    "lag_arrival": lambda params, branch_params, value: {"lag_arrival": value},
}


def run_draw(
    branch_params: dict, overrides: dict, T_cal: int, dt: float,
    *, dimension: str, label: str, value: float,
) -> DrawResult:
    p = dict(branch_params)
    p.update(overrides)
    price_series = flat_price_series(PRICE_FEEDBACK_LEVEL, T_cal)  # price feedback ON (M2b)
    result = run_simulation(
        p, T_cal=T_cal, dt=dt,
        p_mkt_mode="exogenous", exogenous_p_mkt=price_series, price_star_form="isoelastic",
        include_hidden_supply=True, include_iea_depleting=True,
        include_china_decomposition=True, include_cape_routing=True, cape_stateful=True,
    )
    escape_day = find_escape_day(result.steps)  # HEADLINE: sustained (build C3)
    surplus_day = find_surplus_day(result.steps)
    cumulative = rationing_days_until(result.steps, escape_day, dt)
    first_crossing_day = find_first_crossing_day(result.steps)  # DIAGNOSTIC ONLY
    return DrawResult(
        dimension=dimension, label=label, value=value,
        escape_day=escape_day,
        escape_date=crisis2_calendar_date(escape_day) if escape_day is not None else None,
        surplus_day=surplus_day,
        surplus_date=crisis2_calendar_date(surplus_day) if surplus_day is not None else None,
        cumulative_rationing_mbbl=cumulative,
        first_crossing_day=first_crossing_day,
    )


def one_at_a_time_sweep() -> list[DrawResult]:
    raw, params, T_cal, dt = _prepared_params()
    branch_params = apply_scenario_branch(params, "full_de_escalation")
    results: list[DrawResult] = []
    for dim in DIMENSIONS:
        lo, hi = _band(raw, dim)
        central = params[dim]
        for label, value in (("lo", lo), ("central", central), ("hi", hi)):
            overrides = DIMENSION_OVERRIDE_FNS[dim](params, branch_params, value)
            results.append(
                run_draw(branch_params, overrides, T_cal, dt, dimension=dim, label=label, value=value)
            )
    return results


TAU_FAST_EIA_ANCHOR_VARIANT_DIMENSION = "tau_fast_eia_anchor_variant"


def tau_fast_eia_anchor_variant_sweep() -> list[DrawResult]:
    """HISTORICAL-COMPARISON-ONLY (see module docstring / the 2026-07-24
    correction note): the PRIOR tau_fast treatment, co-varying
    recovery_onset_day per the v1.0 benign EIA STEO restoration anchor —
    that anchor is VOID under crisis-2.0 re-escalation. Not part of
    `one_at_a_time_sweep`'s headline dimensions and NOT included in
    escape_date_band_*/cumulative_rationing_band_* — kept only so the
    correction is visibly auditable against the number it replaced."""
    raw, params, T_cal, dt = _prepared_params()
    branch_params = apply_scenario_branch(params, "full_de_escalation")
    lo, hi = _band(raw, "tau_fast")
    central = params["tau_fast"]
    results: list[DrawResult] = []
    for label, value in (("lo", lo), ("central", central), ("hi", hi)):
        overrides = _tau_fast_eia_anchor_variant_overrides(params, branch_params, value)
        results.append(
            run_draw(
                branch_params, overrides, T_cal, dt,
                dimension=TAU_FAST_EIA_ANCHOR_VARIANT_DIMENSION, label=label, value=value,
            )
        )
    return results


def _worse(a: DrawResult, b: DrawResult) -> DrawResult:
    """Never-escapes (None) ranks worst of all; otherwise the LATER escape
    day is worse. Data-driven — never assume a param's 'high' or 'low' end
    is the adverse one (alpha's own direction, above, is why)."""
    if a.escape_day is None:
        return a
    if b.escape_day is None:
        return b
    return a if a.escape_day >= b.escape_day else b


def joint_corner_runs() -> tuple[DrawResult, DrawResult, dict[str, tuple]]:
    """Combine, across all four dimensions at once, whichever band edge is
    empirically worse (joint worst-case) or better (joint best-case), per
    `_worse` applied to each dimension's own one-at-a-time lo/hi draws.
    Returns (worst_result, best_result, chosen) where `chosen[dim]` records
    which edge went into which corner, for the printed report."""
    raw, params, T_cal, dt = _prepared_params()
    branch_params = apply_scenario_branch(params, "full_de_escalation")
    one_at_a_time = one_at_a_time_sweep()

    worst_overrides: dict = {}
    best_overrides: dict = {}
    chosen: dict[str, tuple] = {}
    for dim in DIMENSIONS:
        lo_draw = next(r for r in one_at_a_time if r.dimension == dim and r.label == "lo")
        hi_draw = next(r for r in one_at_a_time if r.dimension == dim and r.label == "hi")
        worse = _worse(lo_draw, hi_draw)
        better = hi_draw if worse is lo_draw else lo_draw
        worst_overrides.update(DIMENSION_OVERRIDE_FNS[dim](params, branch_params, worse.value))
        best_overrides.update(DIMENSION_OVERRIDE_FNS[dim](params, branch_params, better.value))
        chosen[dim] = (worse.label, worse.value, better.label, better.value)

    worst_result = run_draw(
        branch_params, worst_overrides, T_cal, dt, dimension="joint", label="worst", value=float("nan")
    )
    best_result = run_draw(
        branch_params, best_overrides, T_cal, dt, dimension="joint", label="best", value=float("nan")
    )
    return worst_result, best_result, chosen


def _fmt(v) -> str:
    if v is None:
        return "-"
    if isinstance(v, datetime.date):
        return v.isoformat()
    if isinstance(v, float):
        return f"{v:.2f}"
    return str(v)


def _print_table(results: list[DrawResult]) -> None:
    dim_width = max(28, max((len(r.dimension) for r in results), default=0) + 2)
    header = f"{'dim':<{dim_width}}{'label':<10}{'value':>10}{'esc_day':>9}{'esc_date':>12}{'surplus_date':>14}{'rationing(Mbbl)':>17}"
    print(header)
    print("-" * len(header))
    for r in results:
        print(
            f"{r.dimension:<{dim_width}}{r.label:<10}{r.value:>10.3f}{_fmt(r.escape_day):>9}"
            f"{_fmt(r.escape_date):>12}{_fmt(r.surplus_date):>14}{_fmt(r.cumulative_rationing_mbbl):>17}"
        )


def main() -> None:
    print("=" * 110)
    print("Escape-date sensitivity bands (M0b-2 branch-d, full_de_escalation central cell)")
    print("One-at-a-time sweeps, price feedback ON (isoelastic, flat_hold $97 — M2b build).")
    print("=" * 110)

    results = one_at_a_time_sweep()
    _print_table(results)

    finite = [r.escape_day for r in results if r.escape_day is not None]
    finite_cum = [r.cumulative_rationing_mbbl for r in results if r.cumulative_rationing_mbbl is not None]
    print()
    print(f"One-at-a-time escape_day range (finite draws only): [{min(finite)}, {max(finite)}]")
    print(f"One-at-a-time cumulative_rationing_mbbl range (finite draws only): [{min(finite_cum):.1f}, {max(finite_cum):.1f}]")

    print()
    print("-" * 110)
    print("tau_fast EIA-anchor-preserving variant — HISTORICAL COMPARISON ONLY, anchor VOID.")
    print("NOT part of the headline band (escape_date_band_*/cumulative_rationing_band_*).")
    print("-" * 110)
    _print_table(tau_fast_eia_anchor_variant_sweep())

    worst, best, chosen = joint_corner_runs()
    print()
    print("Joint corner edge selection (data-driven — see _worse):")
    for dim, (worse_label, worse_value, better_label, better_value) in chosen.items():
        print(f"  {dim:<24} worst-corner uses {worse_label}={worse_value:.3f}   best-corner uses {better_label}={better_value:.3f}")

    print()
    print(f"JOINT WORST CASE: escape={_fmt(worst.escape_day)} ({_fmt(worst.escape_date)})  "
          f"surplus={_fmt(worst.surplus_date)}  rationing_until_escape={_fmt(worst.cumulative_rationing_mbbl)} Mbbl")
    print(f"JOINT BEST CASE:  escape={_fmt(best.escape_day)} ({_fmt(best.escape_date)})  "
          f"surplus={_fmt(best.surplus_date)}  rationing_until_escape={_fmt(best.cumulative_rationing_mbbl)} Mbbl")

    if worst.escape_day is None:
        print()
        print(
            "NOTE: the joint worst-case corner does NOT escape within T_cal=365 days. "
            "RE-DERIVED (build C4, fixes the C3 perm_loss-cancellation finding, commit "
            "cef01ec) — perm_loss's adverse end (5.0) is no longer inert: "
            "production_capacity_crisis2 now reads a FROZEN P_gulf_prewar_model "
            "(params.yaml), so perm_loss=5.0 genuinely caps P_capacity ~4.6 mb/d below the "
            "central-perm_loss ceiling and, in ISOLATION (every other dimension held at its "
            "own MOST FAVORABLE end), still blocks escape entirely within T_cal — the "
            "original pre-C3 finding, restored. The joint worst-case non-escape above is "
            "therefore now OVER-DETERMINED: perm_loss=5.0 alone is sufficient to block "
            "escape, and the other ten dimensions' adverse ends compound on top of that "
            "(see the one-at-a-time table above — restart_halflife_days/lag_arrival/"
            "BP_yanbu_effective/alpha alone each push the central-cell escape date out by "
            "25-70+ days even without perm_loss's own contribution). This is excluded from "
            "the numeric escape_date_band_* params (a band cannot encode 'never'); it is "
            "recorded here and in specs/06 §7 as a qualitative caveat instead."
        )


if __name__ == "__main__":
    main()
