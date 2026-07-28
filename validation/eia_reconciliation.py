"""EIA scope reconciliation: commercial-alone vs commercial+hidden-supply.

The commercial buffer model (B(t), OECD-commercial scope) and the EIA's
net-global balance figure are DIFFERENT SCOPES, not different calibrations
of the same thing. No in-band recovery/deterioration tuning makes the
commercial-alone model match the EIA net-global trough, because the
commercial draw already reconciles across scope: commercial draw (Q2 ~11.8)
= EIA net-global (6.3) + out_of_model_supply (4.7, band [3.2,6.2]).

RESIDUAL DECOMPOSITION (2026-07-02): the prior 5.5 mb/d residual comprised:
  ~3.7 mb/d observable supply (iea_strategic 1.8 + us_export_surge 1.5 + non_gulf_opec 0.4)
  ~0.9 mb/d government-mandated demand rationing (MISLABELED as supply, now on demand side)
  ~1.0 mb/d genuinely-hidden dark-fleet supply
  ──────────────────────────────────────────────────────────────────────────────
  ~5.6 mb/d ≈ 5.5 mb/d (rounding)

After correction: out_of_model_supply = 4.7 (supply residual only);
unmodeled_demand_rationing = 0.9 (demand side, wired in src/model.py).

This script runs four scenarios and reports troughs + quarterly draws
side by side, per the task brief:
  1. WITHOUT offset — commercial-alone stress case (the lower bound).
  2. WITH offset (constant 4.7 mb/d) — draws at the EIA net rate; validated
     against EIA Q2 (6.3) and the Dec trough (1300-1400 Mbbl).
  3. WITH a DECLINING offset (taper hypothesis: strategic reserves deplete,
     dark fleet maxes out) — tests whether hidden-supply EXHAUSTION, not
     production deterioration, explains the EIA's Q2->Q3 acceleration
     (6.3 -> 7.6 mb/d).
  4. BENIGN COMMERCIAL WITH CHINA DECOMPOSITION — hidden supply re-partitioned
     as a THREE-WAY split (no double-count):
       out_of_model_supply (4.7) = china_reserve_draw [exhausting] + non_china_bg [steady]
     where china_reserve_draw = (1-alpha)*china_import_drop and
           non_china_bg       = out_of_model_supply - china_reserve_draw.
     Pre-exhaustion: total hidden supply = china_rd + non_china_bg = 4.7 (unchanged).
     Post-exhaustion (~day 133): total = non_china_bg only → deepens Q3 draws.
     DEMAND ARM REMOVED: eps_h was calibrated against the EIA's full 2.3 mb/d
     demand swing ('mostly Asia'); unmodeled_demand_rationing handles the
     government-mandate channel separately. D_base is net of unmodeled_demand_rationing
     via effective_D_base in src/model.py.
     CHECK: trough back in 1300-1400 Mbbl?
     CHECK: Q3>Q2 survives via reserve-exhaustion thinning the supply cushion?

ASSERTS (code-enforced below):
  TOMBSTONE (2026-06-vintage four-way split, superseded 2026-07-25): the
  original assert here was iea_strategic_draw + us_export_surge +
  non_gulf_opec + dark_fleet_supply == out_of_model_supply (4.7 mb/d). It
  broke (3.10 != 4.70) once us_export_surge was reclassified from 1.5 to 0.0
  mb/d (2026-07-06, "redirected P_und barrels, not new global supply")
  without a corresponding update here. Replaced with the china-carve-out
  five-way split below, which was already the mechanism run_simulation
  actually implements (see Item 4 above).
  china_reserve_draw + iea_strategic_draw + non_gulf_opec + dark_fleet_supply
      == out_of_model_supply (4.7 mb/d)  [five-way supply split]
      NOTE: china_reserve_draw = (1-alpha)*china_import_drop is
      ALPHA-DEPENDENT (alpha in [0.3, 0.7]) — this equality reproduces 4.7
      ONLY at alpha's band midpoint (0.5), which is what placeholder
      resolution always yields today (at alpha=0.3: 5.34; at alpha=0.7:
      4.06). It is a calibration-consistency check at the currently-resolved
      alpha, not a structural invariant — do not tighten it to hold across
      the whole alpha band.
  out_of_model_supply + unmodeled_demand_rationing ≈ 5.5  [reconciliation, ±0.2]
  china_reserve_draw + non_china_bg == out_of_model_supply  [three-way partition,
      holds for ANY alpha — non_china_bg is DEFINED as oom - china_reserve_draw]
  non_china_bg >= 0 (supply arm cannot exceed the pool it is carved from)
"""

from __future__ import annotations

from pathlib import Path

from src.buffer import CHINA_DECOMP_PLACEHOLDER_REQUIRED, PLACEHOLDER_REQUIRED
from src.model import (
    SIMULATION_REQUIRED,
    _load_raw_params,
    _resolve_placeholders,
    apply_buffer_scope,
    hidden_supply_taper,
    load_config,
    load_params,
    run_simulation,
)

ROOT = Path(__file__).resolve().parent.parent

# Calendar windows relative to crisis onset day 0 = 2026-02-25 (same
# convention as tests/test_model.py).
_Q2_DAYS = range(35, 126)   # Apr 1  – Jun 30
_Q3_DAYS = range(126, 218)  # Jul 1  – Sep 30

EIA_Q2 = 6.3
EIA_Q3 = 7.6
EIA_TROUGH_LOW = 1300.0
EIA_TROUGH_HIGH = 1400.0

# Taper hypothesis: hidden supply declines from out_of_model_supply (5.5)
# to 3.5 (midpoint of the brief's "3-4" target) by the start of Q3 (day 126),
# then holds flat through the rest of the year.
TAPER_END_VALUE = 3.5
TAPER_START_DAY = 0.0
TAPER_END_DAY = 126.0


def avg_over(steps, day_range: range, field: str) -> float:
    by_day = {int(s.t): s for s in steps}
    vals = [getattr(by_day[d], field) for d in day_range if d in by_day]
    return sum(vals) / len(vals) if vals else float("nan")


def trough_of(steps) -> tuple[float, int]:
    s = min(steps, key=lambda s: s.B)
    return s.B, int(s.t)


def main() -> None:
    config = load_config(ROOT / "config.yaml")
    raw = _load_raw_params(ROOT / "params" / "params.yaml")
    params = load_params(ROOT / "params" / "params.yaml", required=SIMULATION_REQUIRED)
    _resolve_placeholders(raw, params, set(PLACEHOLDER_REQUIRED))
    # Resolve china decomp placeholders (alpha, china_reserve_stock) to band midpoints.
    _resolve_placeholders(raw, params, CHINA_DECOMP_PLACEHOLDER_REQUIRED)
    commercial_params = apply_buffer_scope(params, "commercial")

    iea = commercial_params.get("iea_strategic_draw", float("nan"))
    us_exp = commercial_params.get("us_export_surge", float("nan"))
    non_gulf = commercial_params.get("non_gulf_opec", float("nan"))
    dark = commercial_params.get("dark_fleet_supply", float("nan"))
    oom = commercial_params.get("out_of_model_supply", float("nan"))
    udr = commercial_params.get("unmodeled_demand_rationing", 0.0)
    alpha_val = commercial_params["alpha"]
    china_drop = commercial_params["china_import_drop"]
    china_rd = (1.0 - alpha_val) * china_drop

    # TOMBSTONE (2026-06 vintage, superseded 2026-07-25): the original ASSERT 1
    # checked iea_strategic_draw + us_export_surge + non_gulf_opec +
    # dark_fleet_supply == out_of_model_supply. That broke the moment
    # us_export_surge was reclassified from 1.5 to 0.0 mb/d (2026-07-06,
    # "redirected P_und barrels, not new global supply") without a
    # corresponding update here — sum went 4.7 -> 3.1, crashing this script
    # (3.10 != 4.70). The four-way split has been superseded by the china
    # carve-out (china_reserve_draw + iea + non_gulf + dark) since 2026-07-06;
    # this check now uses that partition instead.
    #
    # STRUCTURAL FINDING (M3 review, 2026-07-28): china_reserve_draw =
    # (1-alpha)*china_import_drop is ALPHA-DEPENDENT, so this equality is NOT
    # an invariant across alpha's sourced band [0.3, 0.7] — at alpha=0.3 the
    # four terms sum to 5.34, at alpha=0.7 to 4.06, and out_of_model_supply
    # (4.7) is reproduced ONLY at the band midpoint (alpha=0.5), which is what
    # placeholder resolution (_resolve_placeholders) always yields today. This
    # is therefore a documentation/calibration-consistency check valid at the
    # CURRENTLY-RESOLVED alpha, not a structural invariant of the model — do
    # NOT tighten the tolerance or re-derive out_of_model_supply to force it
    # to hold at other alpha values; report the alpha-sensitivity instead.
    five_way_sum = china_rd + iea + non_gulf + dark
    if abs(five_way_sum - oom) > 1e-6:
        raise AssertionError(
            f"Supply split broken: china_reserve_draw ({china_rd:.2f}, alpha={alpha_val:.2f}) + "
            f"iea_strategic_draw ({iea:.2f}) + non_gulf_opec ({non_gulf:.2f}) + "
            f"dark_fleet_supply ({dark:.2f}) = {five_way_sum:.2f} "
            f"!= out_of_model_supply ({oom:.2f}) at the currently-resolved alpha"
        )

    # ASSERT 1b: reconciliation identity — supply residual + demand term ≈ old 5.5 residual.
    OLD_RESIDUAL = 5.5
    RECONCILIATION_TOL = 0.2
    recon_sum = oom + udr
    if abs(recon_sum - OLD_RESIDUAL) > RECONCILIATION_TOL:
        raise AssertionError(
            f"Reconciliation identity broken: out_of_model_supply ({oom:.2f}) + "
            f"unmodeled_demand_rationing ({udr:.2f}) = {recon_sum:.2f} "
            f"is not within {RECONCILIATION_TOL} of old residual {OLD_RESIDUAL:.2f}. "
            f"Supply side + demand term must sum back to the original 5.5 mb/d residual."
        )

    # ASSERT 2: three-way partition for the China decomp case (a true
    # invariant for ANY alpha — non_china_bg is defined as oom - china_rd, so
    # this always holds by construction; unlike ASSERT 1 above, it does not
    # depend on alpha landing at any particular value).
    non_china_bg = oom - china_rd
    if non_china_bg < -1e-9:
        raise AssertionError(
            f"Three-way partition broken: china_reserve_draw ({china_rd:.2f}) "
            f"> out_of_model_supply ({oom:.2f}) — non_china_bg would be negative"
        )
    if abs(china_rd + non_china_bg - oom) > 1e-9:
        raise AssertionError(
            f"Three-way partition sum error: china_rd ({china_rd:.4f}) + "
            f"non_china_bg ({non_china_bg:.4f}) = {china_rd+non_china_bg:.4f} "
            f"!= oom ({oom:.4f})"
        )

    sim_kwargs = dict(
        T_cal=int(config["T_cal"]),
        dt=float(config["dt"]),
        p_mkt_mode=str(config.get("p_mkt_mode", "sanguine")),
        r_available_shape=str(config.get("r_available_shape", "linear")),
        lag_form=str(config.get("lag_form", "linear")),
    )

    # 1. WITHOUT offset — commercial-alone stress case.
    result_no_offset = run_simulation(commercial_params, **sim_kwargs)

    # 2. WITH constant offset — draws at the EIA net rate.
    result_with_offset = run_simulation(
        commercial_params, **sim_kwargs, include_hidden_supply=True
    )

    # 3. WITH declining offset — hidden-supply-exhaustion hypothesis.
    taper_curve = hidden_supply_taper(
        commercial_params,
        end_value=TAPER_END_VALUE,
        taper_start_day=TAPER_START_DAY,
        taper_end_day=TAPER_END_DAY,
    )
    result_taper = run_simulation(
        commercial_params, **sim_kwargs,
        include_hidden_supply=True, hidden_supply_curve=taper_curve,
    )

    # 4. BENIGN COMMERCIAL WITH CHINA DECOMPOSITION.
    # hidden supply = iea_strategic_draw + dark_fleet_supply (= out_of_model_supply, constant)
    # PLUS china_demand_destruction on the demand side (sticky/structural)
    # PLUS china_reserve_draw on the supply side (exhausting stock → Q3 deepening)
    result_china = run_simulation(
        commercial_params, **sim_kwargs,
        include_hidden_supply=True,
        include_china_decomposition=True,
    )

    trough_no, day_no = trough_of(result_no_offset.steps)
    trough_with, day_with = trough_of(result_with_offset.steps)
    trough_taper, day_taper = trough_of(result_taper.steps)
    trough_china, day_china = trough_of(result_china.steps)

    G_Q2_no = avg_over(result_no_offset.steps, _Q2_DAYS, "G")
    G_Q3_no = avg_over(result_no_offset.steps, _Q3_DAYS, "G")
    G_Q2_with = avg_over(result_with_offset.steps, _Q2_DAYS, "G")
    G_Q3_with = avg_over(result_with_offset.steps, _Q3_DAYS, "G")
    G_Q2_taper = avg_over(result_taper.steps, _Q2_DAYS, "G")
    G_Q3_taper = avg_over(result_taper.steps, _Q3_DAYS, "G")
    G_Q2_china = avg_over(result_china.steps, _Q2_DAYS, "G")
    G_Q3_china = avg_over(result_china.steps, _Q3_DAYS, "G")

    china_stock = commercial_params["china_reserve_stock"]
    # Approximate depletion day for the three-way split report.
    depletion_day = china_stock / china_rd if china_rd > 0 else float("inf")

    print("=" * 78)
    print("EIA SCOPE RECONCILIATION (commercial-alone vs +hidden-supply offset)")
    print("=" * 78)
    print(
        f"\nTROUGHS (side by side):\n"
        f"  WITHOUT offset (commercial-alone, lower bound): {trough_no:.0f} Mbbl @ day {day_no}\n"
        f"  WITH offset (constant 5.5 mb/d, EIA net rate):  {trough_with:.0f} Mbbl @ day {day_with}\n"
        f"  WITH declining offset (5.5->{TAPER_END_VALUE:.1f} by day {TAPER_END_DAY:.0f}): "
        f"{trough_taper:.0f} Mbbl @ day {day_taper}\n"
        f"  WITH china decomp (+demand destruction +reserve draw): {trough_china:.0f} Mbbl @ day {day_china}\n"
        f"  EIA target (Dec 2026 window): {EIA_TROUGH_LOW:.0f}-{EIA_TROUGH_HIGH:.0f} Mbbl\n"
        f"  Gap (no-offset trough - with-offset trough) = {trough_no - trough_with:.0f} Mbbl "
        f"-- this IS the strategic+dark-fleet contribution, the hidden-buffer measurement.\n"
        f"  Trough lift (china decomp vs constant-offset): "
        f"{trough_china - trough_with:+.0f} Mbbl "
        f"({'toward EIA target' if EIA_TROUGH_LOW <= trough_china <= EIA_TROUGH_HIGH else 'outside EIA band'})"
    )

    print(
        f"\nQUARTERLY G_resid (mb/d), WITH constant offset (already net of out_of_model_supply "
        f"since it's wired into S directly -- no post-hoc subtraction needed):\n"
        f"  Q2: model={G_Q2_with:.2f}  EIA target={EIA_Q2}\n"
        f"  Q3: model={G_Q3_with:.2f}  EIA target={EIA_Q3}\n"
        f"  Q3>Q2? {'YES (ACCEL)' if G_Q3_with > G_Q2_with else 'NO (EASING)'} "
        f"(model delta Q3-Q2 = {G_Q3_with - G_Q2_with:+.2f}; EIA delta = {EIA_Q3 - EIA_Q2:+.2f})"
    )

    print(
        f"\nQUARTERLY G_resid (mb/d), WITH DECLINING offset (taper hypothesis):\n"
        f"  Q2: model={G_Q2_taper:.2f}  EIA target={EIA_Q2}\n"
        f"  Q3: model={G_Q3_taper:.2f}  EIA target={EIA_Q3}\n"
        f"  Q3>Q2? {'YES (ACCEL)' if G_Q3_taper > G_Q2_taper else 'NO (EASING)'} "
        f"(model delta Q3-Q2 = {G_Q3_taper - G_Q2_taper:+.2f}; EIA delta = {EIA_Q3 - EIA_Q2:+.2f})"
    )

    print(
        f"\nFOR REFERENCE, WITHOUT any offset:\n"
        f"  Q2: model={G_Q2_no:.2f}  Q3: model={G_Q3_no:.2f}  "
        f"Q3>Q2? {'YES' if G_Q3_no > G_Q2_no else 'NO'}"
    )

    print(
        f"\n{'='*78}\n"
        f"BENIGN COMMERCIAL WITH CHINA DECOMPOSITION (re-partitioned, no double-count)\n"
        f"{'='*78}\n"
        f"\nPARAMS (midpoint placeholders — both unobservable):\n"
        f"  china_import_drop   = {china_drop:.1f} mb/d [observable, priced]\n"
        f"  alpha               = {alpha_val:.2f} [unobservable, hidden] -> placeholder midpoint of [0.3, 0.7]\n"
        f"  china_reserve_stock = {china_stock:.0f} Mbbl [unobservable, hidden] -> placeholder midpoint of [200, 600]\n"
        f"\nTHREE-WAY SUPPLY PARTITION (sums to out_of_model_supply, no China on demand side):\n"
        f"  1. china_reserve_draw = {china_rd:.1f} mb/d [unobservable, hidden] "
        f"-- exhausting @ ~day {depletion_day:.0f} (carved from oom, not additive)\n"
        f"  2. non-China residual = {non_china_bg:.1f} mb/d [steady; = oom - china_rd]\n"
        f"     (five-way supply pool, china carve-out (superseded 2026-07-06 four-way with "
        f"us_export_surge, TOMBSTONED 2026-07-25 — see ASSERT 1 comment): "
        f"china_reserve_draw={china_rd:.1f} + iea_strategic={iea:.1f} "
        f"+ non_gulf_opec={non_gulf:.1f} + dark_fleet={dark:.1f} = {five_way_sum:.1f}; "
        f"us_export_surge={us_exp:.1f} reclassified out of the pool 2026-07-06, redirected "
        f"P_und barrels not new global supply)\n"
        f"  THREE-WAY ASSERT: {china_rd:.2f} + {non_china_bg:.2f} = {china_rd+non_china_bg:.2f} "
        f"== out_of_model_supply {oom:.2f} "
        f"{'OK' if abs(china_rd + non_china_bg - oom) < 1e-9 else 'FAIL'}\n"
        f"  FIVE-WAY ASSERT (pool total, AT CURRENT ALPHA={alpha_val:.2f} — not alpha-invariant, "
        f"see ASSERT 1 comment): {china_rd:.2f}+{iea:.2f}+{non_gulf:.2f}+{dark:.2f} = {five_way_sum:.2f} "
        f"== out_of_model_supply {oom:.2f} "
        f"{'OK' if abs(five_way_sum - oom) < 1e-6 else 'FAIL'}\n"
        f"  RECONCILIATION: oom ({oom:.2f}) + unmodeled_demand_rationing ({udr:.2f}) = {oom+udr:.2f} "
        f"~= old residual 5.5 "
        f"{'OK' if abs(oom+udr - OLD_RESIDUAL) <= RECONCILIATION_TOL else 'FAIL'}\n"
        f"  DEMAND SIDE: unchanged — D_base={commercial_params['D_base']:.1f} mb/d "
        f"(eps_h encodes EIA demand swing; no china_demand_destruction subtracted)\n"
        f"\nQUARTERLY G_resid WITH CHINA DECOMP:\n"
        f"  Q2: model={G_Q2_china:.2f}  EIA target={EIA_Q2}\n"
        f"  Q3: model={G_Q3_china:.2f}  EIA target={EIA_Q3}\n"
        f"  Q3>Q2? {'YES (ACCEL) -- reserve exhaustion mechanism ACTIVE' if G_Q3_china > G_Q2_china else 'NO (EASING) -- exhaustion insufficient to flip direction'} "
        f"(model delta Q3-Q2 = {G_Q3_china - G_Q2_china:+.2f}; EIA delta = {EIA_Q3 - EIA_Q2:+.2f})\n"
        f"\nTROUGH CHECK vs EIA 1300-1400 Mbbl:\n"
        f"  China decomp trough: {trough_china:.0f} Mbbl @ day {day_china}\n"
        f"  vs constant-offset:  {trough_with:.0f} Mbbl (delta = {trough_china - trough_with:+.0f} Mbbl; "
        f"negative = deeper, positive = shallower)\n"
        f"  EIA band:            {EIA_TROUGH_LOW:.0f}-{EIA_TROUGH_HIGH:.0f} Mbbl\n"
        f"  In band? {'YES' if EIA_TROUGH_LOW <= trough_china <= EIA_TROUGH_HIGH else 'NO -- trough is ' + ('ABOVE' if trough_china > EIA_TROUGH_HIGH else 'BELOW') + ' EIA band'}"
    )

    # Which mechanism better matches the EIA acceleration: compare the
    # constant-offset (production-deterioration-only) Q3-Q2 model delta vs
    # the taper-offset (hidden-supply-exhaustion) Q3-Q2 model delta against
    # the EIA's own observed delta (+1.3 mb/d, 6.3 -> 7.6).
    eia_delta = EIA_Q3 - EIA_Q2
    const_delta = G_Q3_with - G_Q2_with
    taper_delta = G_Q3_taper - G_Q2_taper
    china_delta = G_Q3_china - G_Q2_china
    const_err = abs(const_delta - eia_delta)
    taper_err = abs(taper_delta - eia_delta)
    china_err = abs(china_delta - eia_delta)
    best = min(
        ("DECLINING OFFSET (hidden-supply exhaustion)", taper_err),
        ("CONSTANT OFFSET (production deterioration only)", const_err),
        ("CHINA DECOMP (reserve exhaustion mechanism)", china_err),
        key=lambda x: x[1],
    )[0]
    print(
        f"\nMECHANISM COMPARISON vs EIA Q2->Q3 acceleration ({eia_delta:+.2f} mb/d):\n"
        f"  constant-offset model delta: {const_delta:+.2f} mb/d (error {const_err:.2f})\n"
        f"  taper-offset model delta:    {taper_delta:+.2f} mb/d (error {taper_err:.2f})\n"
        f"  china-decomp model delta:    {china_delta:+.2f} mb/d (error {china_err:.2f})\n"
        f"  Best match: {best}"
    )


if __name__ == "__main__":
    main()
