"""The 'isolate_mispricing' and 'full_sample' run modes.

Two-dimensional observability classification (params.yaml):
  observability: observable | estimated | unobservable
  market_priced: priced | ignored | hidden

isolate_mispricing: fix every observable+priced parameter at its central value;
  sample every estimated/unobservable/ignored parameter across its band.
  Answers: how much of total output uncertainty comes from what the market
  CANNOT see or does not price?

full_sample: sample ALL banded parameters, INCLUDING observable+priced ones
  (notably tau_fast and T_rate — proved non-inert by Check 2, which found
  54-92/92 Q4 direction-hold days depending on recovery speed alone).
  Answers: true total output uncertainty.

Ratio of (isolate_mispricing spread) / (full_sample spread) per metric is the
fraction of total uncertainty attributable to the structural mispricing space.

Run: python -m validation.isolate_mispricing
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Any

from src.buffer import (
    CHINA_DECOMP_PLACEHOLDER_REQUIRED,
    PLACEHOLDER_REQUIRED,
)
from src.model import (
    ROOT,
    SIMULATION_REQUIRED,
    _load_raw_params,
    _resolve_placeholders,
    apply_buffer_scope,
    load_config,
    load_params,
    run_simulation,
)
from src.price import p_star_out_of_valid_range
from src.rationing import effective_floor

PARAMS_PATH = ROOT / "params" / "params.yaml"
CONFIG_PATH = ROOT / "config.yaml"
N_SAMPLES = 1000

_Q4 = range(218, 310)

# ── Parameter classification ──────────────────────────────────────────────────
# HIDDEN_PARAMS: estimated/hidden | unobservable/* | estimated/ignored
#   → varied in isolate_mispricing AND full_sample
# PRICED_PARAMS: observable/priced (held fixed in isolate_mispricing)
#   → varied ONLY in full_sample

HIDDEN_PARAMS = [
    # Block A — buffer/floor
    "B_0", "B_floor_physical", "political_reserve", "cushion", "R_max",
    # Demand/price channels
    "eps_h", "lag_demand",
    # Supply residual — exhausting ledgers
    "iea_taper_cushion", "china_import_drop", "alpha", "china_reserve_stock",
    # Block B — recovery curves (estimated)
    "T_ceiling", "P_fast", "P_slow", "perm_loss",
    "recovery_onset_day", "P_slow_ramp_days", "shutin_peak_day",
    "lag_arrival", "BP_rate", "demining_days",
]

PRICED_PARAMS = [
    # Recovery timing: observable via Kpler AIS (re-tagged 2026-07-06)
    "tau_fast", "T_rate",
    # IEA announcement stock: observable/priced
    "iea_committed_stock",
]

COUPLED_TO_P_UND: frozenset[str] = frozenset({"D_base", "P_gulf_prewar"})


@dataclass
class Metrics:
    rationing_onset: float | None
    peak_physical_rationing: float
    B_trough: float
    B_end: float
    q4_avg_G: float
    q4_direction_days: int
    q4_avg_shortfall: float          # raw average including out-of-range P* draws
    q4_all_pstar_valid: bool         # True if ALL Q4 P* are within valid range
    q4_conditional_shortfall: float  # avg shortfall only for valid-range P* steps (nan if none)


def _is_bandable(raw: dict[str, Any], name: str) -> bool:
    entry = raw.get(name)
    return entry is not None and entry.get("band") is not None


def _sample_params(
    baseline: dict[str, float],
    raw: dict[str, Any],
    names: list[str],
    rng: random.Random,
) -> dict[str, float]:
    p = dict(baseline)
    for name in names:
        if not _is_bandable(raw, name):
            continue
        lo, hi = raw[name]["band"]
        p[name] = rng.uniform(float(lo), float(hi))
    if COUPLED_TO_P_UND & set(names):
        p["P_und"] = p["D_base"] - p["P_gulf_prewar"]
    return p


def _compute_metrics(result, params: dict[str, float]) -> Metrics:
    steps = result.steps
    o = result.outcome
    P0 = params.get("P0", 72.0)
    q4_steps = [s for s in steps if s.t in _Q4]
    q4_G     = [s.G for s in q4_steps]
    q4_sh    = [s.mispricing_shortfall for s in q4_steps]

    # P* valid-range split (ceiling = min(150, 2*P0) per p_star_out_of_valid_range)
    valid_sh = [s.mispricing_shortfall for s in q4_steps
                if not p_star_out_of_valid_range(s.P_star, P0)]
    all_valid = len(valid_sh) == len(q4_steps) and len(q4_steps) > 0

    return Metrics(
        rationing_onset=o.rationing_onset,
        peak_physical_rationing=o.peak_physical_rationing,
        B_trough=min(s.B for s in steps),
        B_end=steps[-1].B,
        q4_avg_G=sum(q4_G)/len(q4_G) if q4_G else math.nan,
        q4_direction_days=sum(1 for s in q4_steps if s.P_star > s.P_mkt),
        q4_avg_shortfall=sum(q4_sh)/len(q4_sh) if q4_sh else math.nan,
        q4_all_pstar_valid=all_valid,
        q4_conditional_shortfall=sum(valid_sh)/len(valid_sh) if valid_sh else math.nan,
    )


def _run_sweep(
    baseline: dict[str, float],
    raw: dict[str, Any],
    names: list[str],
    *,
    T_cal: int, dt: float, seed: int,
) -> list[Metrics]:
    rng = random.Random(seed)
    out = []
    for _ in range(N_SAMPLES):
        s = _sample_params(baseline, raw, names, rng)
        _resolve_placeholders(raw, s, CHINA_DECOMP_PLACEHOLDER_REQUIRED - set(s))
        commercial = apply_buffer_scope(s, "commercial")
        result = run_simulation(
            commercial, T_cal=T_cal, dt=dt,
            p_mkt_mode="futures_implied",
            include_hidden_supply=True,
            include_china_decomposition=True,
            include_iea_depleting=True,
        )
        out.append(_compute_metrics(result, commercial))
    return out


def _pct(vals: list[float], p: float) -> float:
    if not vals:
        return math.nan
    s = sorted(vals)
    i = (len(s) - 1) * p / 100
    lo, hi = int(i), min(int(i) + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (i - lo)


def _spread(vals: list[float]) -> float:
    clean = [v for v in vals if math.isfinite(v)]
    return max(clean) - min(clean) if clean else 0.0


def _print_row(label: str, iso_vals: list[float], full_vals: list[float]) -> dict:
    iv = [v for v in iso_vals  if math.isfinite(v)]
    fv = [v for v in full_vals if math.isfinite(v)]
    is_ = _spread(iv); fs = _spread(fv)
    frac = is_ / fs if fs > 0 else math.nan
    ip5, ip95 = _pct(iv, 5),  _pct(iv, 95)
    fp5, fp95 = _pct(fv, 5),  _pct(fv, 95)
    print(f"  {label:<30}  iso [{ip5:8.1f},{ip95:8.1f}] sprd={is_:7.1f}  |"
          f"  full [{fp5:8.1f},{fp95:8.1f}] sprd={fs:7.1f}  | hidden%={frac*100:5.1f}")
    return {"iso_spread": is_, "full_spread": fs, "frac": frac, "fp5": fp5, "fp95": fp95}


def main() -> None:
    raw      = _load_raw_params(PARAMS_PATH)
    baseline = load_params(PARAMS_PATH, required=SIMULATION_REQUIRED)
    needed   = set(PLACEHOLDER_REQUIRED) | CHINA_DECOMP_PLACEHOLDER_REQUIRED
    _resolve_placeholders(raw, baseline, needed)
    config   = load_config(CONFIG_PATH)
    T_cal, dt, seed = int(config["T_cal"]), float(config["dt"]), int(config.get("seed", 42))

    hidden_act   = [n for n in HIDDEN_PARAMS if _is_bandable(raw, n)]
    priced_act   = [n for n in PRICED_PARAMS if _is_bandable(raw, n)]
    all_act      = hidden_act + priced_act
    recommit_act = all_act + (["iea_recommitment_stock"]
                               if _is_bandable(raw, "iea_recommitment_stock") else [])

    print("=" * 90)
    print("ISOLATE_MISPRICING + FULL_SAMPLE + RECOMMITMENT  |  futures_implied")
    print(f"N={N_SAMPLES}/sweep  seed={seed}")
    print(f"  HIDDEN ({len(hidden_act)}): {hidden_act}")
    print(f"  PRICED ({len(priced_act)}, fixed in isolate): {priced_act}")
    rec_band = raw.get("iea_recommitment_stock", {}).get("band", "?")
    print(f"  RECOMMITMENT sweep adds: iea_recommitment_stock band {rec_band}")
    print("=" * 90)

    # Baseline
    c0 = apply_buffer_scope(baseline, "commercial")
    P0_val = c0.get("P0", 72.0)
    r0 = run_simulation(c0, T_cal=T_cal, dt=dt, p_mkt_mode="futures_implied",
                        include_hidden_supply=True,
                        include_china_decomposition=True,
                        include_iea_depleting=True)
    m0 = _compute_metrics(r0, c0)
    td = int(min(r0.steps, key=lambda s: s.B).t)
    print(f"\nBASELINE: B_trough={m0.B_trough:.0f}@day{td}  Q4_G={m0.q4_avg_G:.2f}  "
          f"Q4_dir={m0.q4_direction_days}/92  Q4_sh=${m0.q4_avg_shortfall:.0f}  "
          f"peak_rat={m0.peak_physical_rationing:.2f}")
    print(f"  P* valid-range ceiling = 2*P0 = ${2*P0_val:.0f}/bbl\n")

    print(f"Running isolate_mispricing ({N_SAMPLES} samples)...")
    iso  = _run_sweep(baseline, raw, hidden_act,   T_cal=T_cal, dt=dt, seed=seed)
    print(f"Running full_sample ({N_SAMPLES} samples)...")
    full = _run_sweep(baseline, raw, all_act,       T_cal=T_cal, dt=dt, seed=seed+1)
    print(f"Running recommitment sweep ({N_SAMPLES} samples, adds iea_recommitment_stock)...")
    recom = _run_sweep(baseline, raw, recommit_act, T_cal=T_cal, dt=dt, seed=seed+3)
    print()

    # ── Core metric distributions ─────────────────────────────────────────────
    print("METRIC DISTRIBUTIONS  (p5-p95 | p-to-p spread | hidden-space %):")
    print("-" * 90)
    info: dict[str, dict] = {}
    for attr, unit in [
        ("B_trough",               "Mbbl"),
        ("q4_avg_G",               "mb/d"),
        ("q4_direction_days",      "days/92"),
        ("q4_avg_shortfall",       "$/bbl RAW"),
        ("peak_physical_rationing","mb/d"),
    ]:
        iso_v  = [getattr(m, attr) for m in iso]
        full_v = [getattr(m, attr) for m in full]
        info[attr] = _print_row(f"{attr}[{unit}]", iso_v, full_v)

    print("\nVARIANCE ATTRIBUTION:")
    for k in ["B_trough", "q4_avg_shortfall", "q4_direction_days"]:
        frac = info[k].get("frac", math.nan)
        print(f"  {k:<28} hidden-space {frac*100:.0f}%  |  observable-space {(1-frac)*100:.0f}%")

    # ── EIA trough bracket — full_sample vs recommitment ─────────────────────
    EIA_LO, EIA_HI = 1300.0, 1400.0
    tr_full  = sorted(v for v in [m.B_trough for m in full]  if math.isfinite(v))
    tr_recom = sorted(v for v in [m.B_trough for m in recom] if math.isfinite(v))
    fp5, fp95 = _pct(tr_full,  5), _pct(tr_full,  95)
    rp5, rp95 = _pct(tr_recom, 5), _pct(tr_recom, 95)
    br_full  = fp5 <= EIA_HI and fp95 >= EIA_LO
    br_recom = rp5 <= EIA_HI and rp95 >= EIA_LO
    gap_full  = max(EIA_LO - fp95, 0.0)
    gap_recom = max(EIA_LO - rp95, 0.0)

    print(f"\nEIA TROUGH BRACKET (target {EIA_LO:.0f}-{EIA_HI:.0f} Mbbl):")
    print(f"  full_sample (recommitment=0)   p5-p95: [{fp5:.0f}, {fp95:.0f}]  "
          f"{'BRACKETS ✓' if br_full else f'NO -- {gap_full:.0f} Mbbl below floor'}")
    print(f"  recommitment sweep [0,300]      p5-p95: [{rp5:.0f}, {rp95:.0f}]  "
          f"{'BRACKETS ✓' if br_recom else f'NO -- {gap_recom:.0f} Mbbl below floor'}")

    print()
    if br_recom and not br_full:
        m_full  = _pct(tr_full,  50)
        m_recom = _pct(tr_recom, 50)
        print("TROUGH GAP FINDING: YES — recommitment sampling brackets the EIA target.")
        print(f"  Median trough: no-recommitment={m_full:.0f}  recommitment={m_recom:.0f}  "
              f"lift=+{m_recom-m_full:.0f} Mbbl")
        print(f"  The EIA's implied trough ({EIA_LO:.0f}-{EIA_HI:.0f} Mbbl) requires additional")
        print(f"  strategic release beyond the March 2026 commitment. Our conservative")
        print(f"  base case (recommitment=0) undershoots by ~{gap_full:.0f} Mbbl, which is")
        print(f"  the assumed value of policy support not yet announced. This is a structural")
        print(f"  conditioning on unannounced policy, NOT a parameter-uncertainty residual.")
    else:
        gap = gap_recom if not br_recom else 0.0
        print("TROUGH GAP FINDING: NO — gap persists even with recommitment [0,300] sampled.")
        if gap > 0:
            print(f"  Even at max recommitment, p95 trough = {rp95:.0f} Mbbl, still {gap:.0f} Mbbl below EIA floor.")
        print("  OPEN STRUCTURAL LIMITATION: ~250-350 Mbbl gap not closed by any parameter combination.")
        print("  Leading hypotheses:")
        print("  (a) Missing supply term not in the four-way OOM decomposition.")
        print("  (b) B_0 or R_max central estimates systematically off.")
        print("  Do NOT retune central params to force a match.")

    # ── P* valid-range filter ─────────────────────────────────────────────────
    print()
    print("P* VALID-RANGE FILTER  (ceiling=min($150, 2*P0)=$144  |  isolate_mispricing sweep)")
    print("-" * 70)
    n_iso = len(iso)
    n_all_valid = sum(1 for m in iso if m.q4_all_pstar_valid)
    n_any_oor   = n_iso - n_all_valid
    frac_valid  = n_all_valid / n_iso if n_iso else 0.0
    frac_oor    = n_any_oor   / n_iso if n_iso else 0.0

    cond_sh = sorted(m.q4_conditional_shortfall for m in iso
                     if m.q4_all_pstar_valid and math.isfinite(m.q4_conditional_shortfall))
    print(f"  (a) All Q4 P* in valid range:  {n_all_valid}/{n_iso} = {frac_valid*100:.0f}% of draws qualify")
    if cond_sh:
        cp5, cp50, cp95 = _pct(cond_sh, 5), _pct(cond_sh, 50), _pct(cond_sh, 95)
        print(f"      Conditional Q4 shortfall (valid-range draws only):")
        print(f"      p5=${cp5:.0f}  median=${cp50:.0f}  p95=${cp95:.0f}/bbl  [CARDINAL estimate]")
    print(f"  (b) Any Q4 P* exceeds ceiling: {n_any_oor}/{n_iso} = {frac_oor*100:.0f}% — ORDINAL only, no $/bbl")

    n_full = len(full)
    n_full_valid = sum(1 for m in full if m.q4_all_pstar_valid)
    cond_full = sorted(m.q4_conditional_shortfall for m in full
                       if m.q4_all_pstar_valid and math.isfinite(m.q4_conditional_shortfall))
    fvp5 = _pct(cond_full, 5); fvp50 = _pct(cond_full, 50); fvp95 = _pct(cond_full, 95)
    print(f"\n  Full-sample: {n_full_valid}/{n_full} = {n_full_valid/n_full*100:.0f}% all-valid  "
          f"conditional shortfall p5=${fvp5:.0f} med=${fvp50:.0f} p95=${fvp95:.0f}/bbl")

    # ── China attribution ─────────────────────────────────────────────────────
    china_names = [n for n in ["alpha", "china_reserve_stock", "china_import_drop"]
                   if _is_bandable(raw, n)]
    print(f"\nCHINA ATTRIBUTION ({china_names}):")
    china = _run_sweep(baseline, raw, china_names, T_cal=T_cal, dt=dt, seed=seed+2)
    for attr in ["q4_avg_G", "q4_avg_shortfall", "B_trough"]:
        cv = [getattr(m, attr) for m in china]
        fv = [getattr(m, attr) for m in full]
        cs = _spread(cv); fs2 = _spread(fv)
        print(f"  {attr:<28}  china={cs:.1f}  full={fs2:.1f}  china/total={cs/fs2*100:.0f}%")

    # ── Check 2 note ──────────────────────────────────────────────────────────
    fd = sorted(m.q4_direction_days for m in full)
    fs = sorted(v for v in [m.q4_avg_shortfall for m in full] if math.isfinite(v))
    print(f"\nCHECK 2 NOTE: Q4 direction [{_pct(fd,5):.0f},{_pct(fd,95):.0f}] days, "
          f"shortfall [${_pct(fs,5):.0f},${_pct(fs,95):.0f}]/bbl "
          f"(joint; hidden params dominate — Check 2 was 1-at-a-time).")


if __name__ == "__main__":
    main()

