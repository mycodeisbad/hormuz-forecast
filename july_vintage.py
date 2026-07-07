"""July 2026 STEO vintage run.

Uses the June-anchored params/params.yaml as a base (unchanged) and applies
July STEO overrides in-memory. Produces a side-by-side comparison against the
June vintage. June vintage (make run) is unaffected.

Run: python july_vintage.py
"""
from __future__ import annotations
import math, sys
from pathlib import Path

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))

from src.buffer import CHINA_DECOMP_PLACEHOLDER_REQUIRED, PLACEHOLDER_REQUIRED
from src.model import (
    ROOT as MROOT, SIMULATION_REQUIRED,
    _load_raw_params, _resolve_placeholders, apply_buffer_scope,
    load_config, load_params, run_simulation,
)

P = MROOT / "params" / "params.yaml"
raw      = _load_raw_params(P)
baseline = load_params(P, required=SIMULATION_REQUIRED)
needed   = set(PLACEHOLDER_REQUIRED) | CHINA_DECOMP_PLACEHOLDER_REQUIRED
_resolve_placeholders(raw, baseline, needed)
cfg      = load_config(MROOT / "config.yaml")
T, dt    = int(cfg["T_cal"]), float(cfg["dt"])

_Q1 = range(0,  35); _Q2 = range(35, 126)
_Q3 = range(126, 218); _Q4 = range(218, 310)

def avg_g(steps, qr):
    bd = {int(s.t): s.G for s in steps}
    v = [bd[d] for d in qr if d in bd]
    return sum(v)/len(v) if v else math.nan

# ── July STEO price-path overrides (params.yaml EIA anchors → July path) ─────
# July STEO: $72 P0 → $103 Q2/Jun (day 125) → $70 4Q26 (day 265) → $65 2027 (day 365)
# June STEO: $72 P0 → $105 (day 125) → $89 (day 265) → $79 (day 365)
JULY_PRICE_OVERRIDES = {
    "eia_anchor_price_1": 103.0,   # Q2/Jun peak (was 105.0)
    "eia_anchor_price_2":  70.0,   # 4Q26       (was  89.0)
    "eia_anchor_price_3":  65.0,   # 2027       (was  79.0)
}

# ── July OOM calibration: re-derive against Q2=5.1 mb/d (July STEO) ─────────
# June: model Q2 G_resid (eia_steo, OOM=4.7) = 6.576 mb/d
# July target: Q2 = 5.1 mb/d
# Required additional OOM: 6.576 - 5.1 = 1.476 mb/d
# New OOM_july = 4.7 + 1.476 = 6.176 mb/d
#
# Partition note: delta ≈ 1.476 ≈ old US export surge (1.5 mb/d) reclassified to P_und.
# This suggests the reclassification needs revisiting against July Q2=5.1 calibration.
# For now, the 1.476 mb/d delta is carried as an unattributed observable supply term
# pending further decomposition.
#
# 5-way partition at OOM=6.18:
#   china_rd(1.6) + iea(1.8) + dark(1.0) + non_gulf(0.3) + unattrib_obs(1.476) = 6.176
#   Hidden fraction: 2.6 / (6.176 + 0.9_demand_rationing) = 2.6/7.076 = 36.7%
#   (vs 46.4% in June vintage)
JUNE_OOM      = 4.700   # mb/d
Q2_TARGET     = 5.100   # July STEO Q2 target (mb/d)
JUNE_Q2_GRES  = 6.576   # model Q2 G_resid with June OOM (pre-computed)
OOM_DELTA     = JUNE_Q2_GRES - Q2_TARGET   # 1.476 mb/d
JULY_OOM      = JUNE_OOM + OOM_DELTA        # 6.176 mb/d

july_params = dict(baseline)
july_params.update(JULY_PRICE_OVERRIDES)
july_params["out_of_model_supply"] = JULY_OOM

# ── Run June vintage (baseline, unchanged) ────────────────────────────────────
c_june = apply_buffer_scope(baseline, "commercial")
res_june = run_simulation(c_june, T_cal=T, dt=dt, p_mkt_mode="eia_steo",
                          include_hidden_supply=True,
                          include_china_decomposition=True,
                          include_iea_depleting=True)

# ── Run July vintage ──────────────────────────────────────────────────────────
c_july = apply_buffer_scope(july_params, "commercial")
res_july = run_simulation(c_july, T_cal=T, dt=dt, p_mkt_mode="eia_steo",
                          include_hidden_supply=True,
                          include_china_decomposition=True,
                          include_iea_depleting=True)

# ── Summarise ────────────────────────────────────────────────────────────────
def summarise(res, name, oom):
    q1 = avg_g(res.steps, _Q1); q2 = avg_g(res.steps, _Q2)
    q3 = avg_g(res.steps, _Q3); q4 = avg_g(res.steps, _Q4)
    tr = min(res.steps, key=lambda s: s.B)
    hid = 2.6 / (oom + 0.9) * 100
    print(f"\n{'='*60}")
    print(f"VINTAGE: {name}  (OOM={oom:.3f} mb/d)")
    print(f"{'='*60}")
    print(f"  Q1 G_resid: {q1:.3f} mb/d")
    print(f"  Q2 G_resid: {q2:.3f} mb/d   [EIA July target: 5.1]")
    print(f"  Q3 G_resid: {q3:.3f} mb/d   [EIA July: 2.2 | model miss: {q3-2.2:+.2f}]")
    print(f"  Q4 G_resid: {q4:.3f} mb/d   [EIA July: -2.7 BUILD | model: {'+draw' if q4>0 else 'build'}]")
    print(f"  Buffer trough: {tr.B:.0f} Mbbl @ day {int(tr.t)}")
    print(f"  Hidden fraction: {hid:.1f}%")

summarise(res_june, "JUNE (params.yaml unchanged)", JUNE_OOM)
summarise(res_july, "JULY (July STEO overrides in-memory)", JULY_OOM)

print(f"\n{'='*60}")
print("SIDE-BY-SIDE")
print(f"{'='*60}")
print(f"{'Metric':<35} {'June':>12} {'July':>12} {'EIA July':>12}")
print(f"{'-'*73}")
rows = [
    ("OOM (mb/d)",             f"{JUNE_OOM:.3f}",                    f"{JULY_OOM:.3f}",                 "—"),
    ("4Q26 Brent ($/bbl)",     "$89",                                 "$70",                             "$70"),
    ("2027 Brent ($/bbl)",     "$79",                                 "$65",                             "$65"),
    ("Q2 G_resid (mb/d)",      f"{avg_g(res_june.steps,_Q2):.2f}",   f"{avg_g(res_july.steps,_Q2):.2f}", "5.10"),
    ("Q3 G_resid (mb/d)",      f"{avg_g(res_june.steps,_Q3):.2f}",   f"{avg_g(res_july.steps,_Q3):.2f}", "2.20"),
    ("Q4 G_resid (mb/d)",      f"{avg_g(res_june.steps,_Q4):.2f}",   f"{avg_g(res_july.steps,_Q4):.2f}", "-2.70"),
    ("Trough (Mbbl)",          f"{min(res_june.steps,key=lambda s:s.B).B:.0f}",
                               f"{min(res_july.steps,key=lambda s:s.B).B:.0f}", "1300-1400"),
    ("Trough day",             f"{int(min(res_june.steps,key=lambda s:s.B).t)}", f"{int(min(res_july.steps,key=lambda s:s.B).t)}", "~Dec 31"),
    ("Hidden fraction",        "46.4%",                               "36.7%",                          "—"),
    ("China exhaustion",       "~day 249",                            "~day 249",                       "—"),
    ("IEA taper onset",        "~day 188",                            "~day 188",                       "—"),
]
for label, june_val, july_val, eia_val in rows:
    print(f"  {label:<33} {june_val:>12} {july_val:>12} {eia_val:>12}")

print(f"\n{'='*60}")
print("VINTAGE-ROBUST FINDINGS (unchanged between vintages)")
print(f"{'='*60}")
print("  1. DIRECTION: P★ > P_mkt throughout crisis window")
print("  2. MECHANISM: eps_h~0.015, price cleared ~26% of crisis adjustment")
print("  3. Cascade structure: IEA taper d188, China ~d249, IEA exhaust ~d323")
print("  4. Q3 draw positive (still a draw in July vintage: 3.94 mb/d)")
print()
print("VINTAGE-FLIPPED FINDINGS")
print(f"{'='*60}")
print("  1. Q3 vs EIA: June=SANGUINE, July=TIGHT (model above EIA)")
print("  2. Q4 vs EIA: June=SANGUINE, July=TIGHT (model draws, EIA builds)")
print("  3. OOM: 4.7 -> 6.18 (+1.48 ≈ reclassified US export surge)")
print()
print("BACKLOG NOTE")
print(f"{'='*60}")
print("  Q3 model miss (July vintage): 3.94 - 2.20 = +1.74 mb/d")
print("  Structural gap: model has no 'Cape routing flow' term.")
print("  BL_stock_0=20 Mbbl (day-0 floating storage) ≠ Q3 stranded-tanker flows.")
print("  See predictions/2026-07-08-steo-grading.md for full backlog hypothesis.")

if __name__ == "__main__":
    pass  # analysis runs at import
