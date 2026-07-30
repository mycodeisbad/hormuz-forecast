---
addendum_id: WPSR-2026-07-24-GRADE-ADDENDUM-2
addends: predictions/2026-07-29-wpsr-grade.md   # commit 916d415
supersedes_data_in: predictions/2026-07-29-wpsr-grade-addendum.md   # NOT edited — this is a further dated addition
week_ending: 2026-07-24
registered: 2026-07-29
immutable: true
primary_metric:
  actual_mbbl_primary: -11.0
  actual_mbbl_precise_flow_side: -10.962
  amended_band: [-11.850, 5.891]
  verdict: HIT
  margin_mbbl: 0.85
  margin_pct_of_width: 4.8
identity_fix:
  term_added: transfers_to_crude_supply
  location: src/us_balance.py
  identity: "production + transfers + imports - exports + adjustment - refinery_inputs = stock change"
  verified_week_ending_jul24_kb_d: "13796 + 226 + 5683 - 3467 - 468 - 17336 = -1566"
error_decomposition_mbbl:
  production: -0.028
  transfers: 1.582
  imports: -0.819
  exports: -0.819
  adjustment: -6.944
  refinery: -1.652
  total: -8.68
  dominant_contributor: adjustment
  dominant_contributor_share_pct: 80.0
contaminant_updates:
  a_export_persistence: HELD
  d_adjustment_volatility: FIRED_AND_DOMINATED
---

# Addendum 2 to WPSR Grade — Week Ending 2026-07-24

**Addends:** `predictions/2026-07-29-wpsr-grade.md` (commit `916d415`) — not edited.
**Does not edit `predictions/2026-07-29-wpsr-grade-addendum.md`** (the first addendum) either — that file's own content (HIT margin rule, SPR operational-minimum band correction, floor-date re-derivation) stands unchanged; this is a further dated addition per specs/06 §5 rule 3, superseding only the DATA (relay-sourced production/exports/SPR figures, the 5-term identity) that addendum inherited from the original grade, not its own findings.

---

## 1. Primary data (EIA WPSR Table 1, week ending 2026-07-24 — supersedes all press relays)

**Stocks (Mbbl):** commercial 404.5 (-7.2); SPR 307.7 (**-3.8, corrects the -3.7 relay figure**); total crude 712.2 (**-11.0**).

**Flows (kb/d):** production 13,796; **transfers to crude supply 226** (a line the model's identity never had its own term for until now); imports 5,683; exports 3,467; net imports 2,216; refinery inputs 17,336; **adjustment -468**; commercial stock change -1,024; SPR stock change -542.

**Prior week (Jul 17), restated at full precision:** adjustment +150; transfers 228; exports 3,353; refinery 17,065.

**Also captured** (context, `params.yaml`): Cushing 18.6 Mbbl (-0.8); WTI Cushing spot $91.74 (7/24); retail regular $4.096 and diesel $5.313 (7/27); crude imports from Saudi Arabia 0 and Iraq 0 (current, prior, AND 4-week average); Venezuela 673 kb/d (4-wk avg 630); total product exports 8,063 kb/d (+1,129 WoW); crude+product exports 11,530 kb/d (+1,243 WoW).

---

## 2. Balance identity fix: `transfers_to_crude_supply` added as its own term

**Old identity (`src/us_balance.py`, pre-2026-07-29):** `production + imports - exports + adjustment = refinery_inputs + delta_C + delta_SPR` — five terms, no transfers.

**New identity:** `production + transfers + imports - exports + adjustment - refinery_inputs = stock change`.

**Verified, week ending 2026-07-24 (kb/d):**
```
13796 + 226 + 5683 - 3467 - 468 - 17336 = -1566 kb/d
```
`-1566 kb/d × 7 / 1000 = -10.962 Mbbl` — matches the Table 1 stock-side total (-11.0 Mbbl) to within EIA's own rounding. **The identity closes with no leftover unexplained residual**, now that both `transfers` and `adjustment` are independently sourced rather than one term solving for both blended together.

### Three-week calibration gate, re-run with the corrected identity

| Week ending | Production | Transfers | Imports | Exports | Refinery | Residual computed | Compared against | Result |
|---|---|---|---|---|---|---|---|---|
| **2026-07-10** | 13.863 | *(none sourced)* | 5.7 | 3.718 | 17.158 | 0.6416 mb/d (unchanged) | — | **STILL BLENDED, still open** — no published adjustment/transfers split for this week was supplied; `eia_adjustment_derived_jul10_mbd` retained as-is, flagged as an open data request (§4 below), NOT decomposed by assumption. |
| **2026-07-17** | 13.8 | 0.228 | 5.8 | 3.35 | 17.1 | 0.179 mb/d | EIA published adjustment: **0.15 mb/d** | **VERIFIED** (within 0.03 mb/d, attributable to the rounded mb/d-precision production/imports anchors used here rather than exact kb/d prints) — no longer a solve, a genuine check that passed. |
| **2026-07-24** | 13.796 | 0.226 | 5.683 | 3.467 | 17.336 | -0.473 mb/d | EIA published adjustment: **-0.468 mb/d** | **VERIFIED** (within 0.005 mb/d) — every term independently sourced; this is the cleanest possible confirmation the fix is correct. |

Week ending 2026-07-10 remains the one open item: it still returns a **blended** figure (published adjustment + transfers combined) because no transfers/adjustment split was ever published or supplied for that specific week — see the open data request, §4.

---

## 3. Adjustment term: upgraded from derived to sourced

`eia_adjustment_term` was a DERIVED residual (the unrounded average of two week-specific solved-for values, 0.524 mb/d). **EIA publishes the Adjustment line directly (Table 1, line 16)** — the derivation was never necessary; it existed only because the identity was missing `transfers`, so the old "derived residual" was never actually measuring adjustment alone.

**Upgraded** (`params.yaml`): `value` = **-0.468 mb/d** (the most recent sourced observation, week ending 2026-07-24, matching the persistence-forecast convention already used for production/imports/exports/refinery_inputs). Two real observations now on record: +0.15 (Jul 17), -0.468 (Jul 24) — the prior derived values (0.6416, 0.4071) decompose as published adjustment + transfers (Jul 17: 0.15 + 0.228 = 0.378 ≈ 0.4071, within rounding; Jul 10 not independently decomposable, see §4).

**Band deliberately NOT narrowed.** Two observations spanning a **benchmarking week** (EIA's own release note: "data for the week ending July 24 reflect benchmarking to the June Petroleum Supply Monthly") are not enough to calibrate a tight range — the [-1.0, 1.0] mb/d prior is retained, flagged for WIDENING (not narrowing) once more weekly observations accumulate and benchmarking-week volatility can be distinguished from ordinary noise.

`eia_adjustment_derived_jul17_mbd` **tombstoned**, dated 2026-07-29 (`params.yaml`, `src.io.CUT_PARAMS`) — superseded by the sourced figure. `eia_adjustment_derived_jul10_mbd` retained, still open.

---

## 4. Grade revision: verdict, margin, and the six-term error decomposition

**Actual total crude change: -11.0 Mbbl** (primary, Table 1; precise flow-side cross-check -10.962 Mbbl — see §2).

```
-11.850  <=  -11.0  <=  +5.891   ✓ inside the amended band
```

### GRADE: **HIT**, margin **0.85 Mbbl = 4.8% of the 17.741 Mbbl band width**

(Slightly tighter than the first grade addendum's provisional 0.98 Mbbl / 5.5% margin, now that both the commercial and SPR components are primary rather than partly relay-sourced — the true miss was marginally deeper than the relay data suggested.)

### Six-term error decomposition (replaces the five-term version in the original grade)

| Contributor | Forecast (mb/d) | Actual (mb/d) | Contribution to error (Mbbl) | Share of total miss |
|---|---|---|---|---|
| Production | 13.8 | 13.796 | -0.028 | 0.3% |
| **Transfers** *(new term)* | 0 *(omitted)* | 0.226 | **+1.582** | -18.2% (offsetting) |
| Imports | 5.8 | 5.683 | -0.819 | 9.4% |
| Exports | 3.35 | 3.467 | -0.819 | 9.4% |
| **Adjustment** | 0.524 | -0.468 | **-6.944** | **80.0%** |
| Refinery inputs | 17.1 | 17.336 | -1.652 | 19.0% |
| **Total** | | | **-8.68** | 100% |

**Adjustment alone is 80.0% of the total error.** Transfers, now correctly counted as its own term, actually pushed the OTHER direction (+1.582 Mbbl, offsetting ~18% of the miss) — had transfers stayed silently blended into "adjustment" as before, the true magnitude of the adjustment-line swing would have been invisible, masked by netting against an unrelated, unrelated-in-cause structural line.

### Contaminant verdicts, updated

**(a) Export persistence: HELD**, decisively. Exports missed by only +114 kb/d (0.114 mb/d) — under 10% of the total error (9.4% by this decomposition). This was the contaminant the original registration ranked most dangerous (exports were 59.2% of the pre-registered band's width) — it turned out to be nearly inert this week.

**(d) EIA adjustment volatility: FIRED, and dominated.** At 80.0% of the total miss, this is not a secondary contaminant — it is the story of this week's grade. The contaminant the registration flagged with the LEAST band allocation (adjustment was a small fraction of band width, built from a thin two-point operational range) turned out to be the largest source of actual error, while the contaminant with the LARGEST band allocation (exports) was nearly inert.

**Record the inversion as this grade's primary lesson, alongside the identity omission itself:** the registration's uncertainty budget and the week's actual error were almost perfectly INVERTED — the parameter the registration was most worried about (exports) barely moved, and the parameter it was least worried about (adjustment, previously blended and invisible) dominated. This is a stronger, more specific version of the band-width-vs-error-share mismatch already flagged in the first grade addendum, now fully explained: the mismatch existed because adjustment's TRUE volatility (a benchmarking-week swing of over 0.6 mb/d) was structurally hidden inside a blended residual that the registration's band-construction process had no way to see.

---

## 5. New lesson, as a rule

**A residual term that closes a calibration gate may be absorbing an omitted structural line item. Before accepting a derived residual, verify against the source's own published balance identity line-by-line.**

A solved-for residual is tautologically self-consistent — it will ALWAYS close the identity it was solved from, regardless of what the identity is missing. That property was mistaken for evidence the identity was complete. It is not: it is only evidence that some set of terms, known and unknown, sums to what the residual reports. `transfers_to_crude_supply` sat unnoticed inside `eia_adjustment_term`'s derived value for three weeks because nothing about the identity closing cleanly could have revealed its absence — only a direct, line-by-line check against EIA's own published Table 1 (available in full for the first time this week) could. **Cited instance:** this grade addendum. Recorded as a standing rule: specs/06 §6.

---

## 6. Summary

| Item | Prior state | This addendum |
|---|---|---|
| Total crude change | -10.9 Mbbl (commercial primary + SPR relay) | **-11.0 Mbbl** (fully primary) |
| SPR draw | 3.7 Mbbl (relay) | **3.8 Mbbl** (primary, corrected) |
| Identity | 5-term, adjustment derived | **6-term**, adjustment sourced, transfers added |
| Verdict | HIT, margin 0.98 Mbbl (5.5%) | HIT, margin **0.85 Mbbl (4.8%)** |
| Dominant error contributor | Unresolved production+adjustment residual, 66.5% | **Adjustment alone, 80.0%** |
| Export persistence | Assessed "held," qualitatively | **HELD, quantified: +114 kb/d, <10% of error** |
| Adjustment volatility | Flagged "indeterminate" | **FIRED AND DOMINATED — the grade's primary lesson** |
