---
grading_id: WPSR-2026-07-24-GRADE
grades: predictions/2026-07-28-wpsr-registration.md   # commit f19a91c, registered 2026-07-25
grades_amendment: predictions/2026-07-26-wpsr-registration-amendment.md   # commit b2087a4, registered 2026-07-26
week_ending: 2026-07-24
release_date: 2026-07-29
graded: 2026-07-29
immutable: true
primary_metric:
  name: total_us_crude_stock_change_mbbl
  registered_central: -2.282
  original_band: [-21.650, 6.591]
  amended_band: [-11.850, 5.891]
  operative_band: amended
  actual_mbbl: -10.9
  actual_precise_cross_check_mbbl: -10.867
  verdict: HIT
  verdict_against_original_band: HIT
structural_claim:
  text: "Commercial crude builds only if the SPR draw exceeds the total-crude draw; absent SPR support the commercial balance is in deficit at current run rates."
  literal_predeclared_test_verdict: FALSIFIED
  identity_level_verdict: NOT_FALSIFIED
error_decomposition_mbbl:
  imports: -0.700
  exports: -0.791
  refinery: -1.400
  unresolved_production_and_adjustment: -5.727
  total: -8.618
  dominant_contributor: unresolved_production_and_adjustment
  dominant_contributor_share_pct: 66.5
contaminants:
  a_export_persistence: PARTIALLY_CONSISTENT_NOT_MATERIALLY_FIRED
  b_spr_policy_path: persistence
  c_cpc_kazakhstan_import_timing: PLAUSIBLE_UNCONFIRMED
  d_eia_adjustment_volatility: INDETERMINATE_ENTANGLED_WITH_PRODUCTION_GAP
  e_crude_only_scope: FIRED_AS_EXPECTED
  post_registration_escalation: PARTIAL_EXPOSURE
data_quality_flags:
  benchmarking_week: true
  production_jul24_missing: true
  spr_change_primary_confirmation_needed: true
---

# WPSR Grade — Week Ending 2026-07-24

**Grades:** `predictions/2026-07-28-wpsr-registration.md` (commit `f19a91c`, registered 2026-07-25)
**Amendment:** `predictions/2026-07-26-wpsr-registration-amendment.md` (commit `b2087a4`, registered 2026-07-26)
**Release graded:** EIA WPSR, released 2026-07-29, week ending 2026-07-24.

**Neither the registration nor the amendment is edited by this file.** Both remain byte-identical historical records, per specs/06 §5 rule 3 ("Registrations are never edited... a correction is a dated addition, never a rewrite"). Everything below is new content in this new file.

---

## Step 1 — Record the print (before any comparison)

Per grading discipline, the actual print is captured in full, with source tiers and conflicts recorded, BEFORE any comparison to the registered forecast. Full sourcing and cross-checks are in `params.yaml`'s new `*_jul24_*` anchor entries (added alongside this file, not overwriting the jul10/jul17 anchors).

| Quantity | Value | Source tier | Notes |
|---|---|---|---|
| Commercial crude level | 404.5 Mbbl | primary (EIA) | 7% below 5-yr avg |
| Commercial crude change | **-7.2 Mbbl** | primary (EIA) | Trading Economics relay: -7.167 Mbbl (precision cross-check, not a conflict — consistent with the rounded 404.5/411.7 levels) |
| Prior week (Jul 17) level | 411.7 Mbbl | primary (EIA) | already in params — unchanged |
| SPR level | 307.7 Mbbl | **relay (OilPrice) — PRIMARY CONFIRMATION NEEDED** | Internally consistent: 311.4 (primary-confirmed Jul-17 SPR level) - 3.7 = 307.7 |
| SPR change | **-3.7 Mbbl** | relay — PRIMARY CONFIRMATION NEEDED | Falls inside the registration's own "persistence" policy-path band [3.0, 5.1] Mbbl |
| Total crude change (commercial + SPR) | **-10.9 Mbbl** | derived from the two above | Precise cross-check (TE commercial + relay SPR): -10.867 Mbbl |
| Cushing | -771 kb | EIA/TE | context only, not part of the crude-balance identity used here |
| Distillate | +1.1 Mbbl (EIA) / +1.062 (TE) | primary/relay | product-side, crude-only-scope context |
| Gasoline | "slightly increased" | primary (EIA) — no precise figure retrieved | product-side context |
| Propane/propylene | +2.5 Mbbl | primary (EIA) | product-side context |
| Refinery crude inputs | 17.3 mb/d, +271 kb/d WoW | primary (EIA) | **CONFLICT**: Oil & Gas 360 (relay) reports the same 271 kb/d as a DECREASE. Adjudicated toward INCREASE — utilization rose 96.1%→97.2% and 17.1→17.3 is itself an increase; both corroborate EIA's own direction, not the relay's. Recorded, not deleted. |
| Refinery utilization | 97.2% | primary (EIA) | up from 96.1% |
| Crude imports | 5.7 mb/d, DOWN 124 kb/d WoW | primary (EIA) | |
| Net crude imports | DOWN 237 kb/d WoW | relay (TE) | broader quantity (net of exports), used only for the exports derivation below |
| Crude exports | **NOT DIRECTLY PRINTED** — DERIVED ≈ 3.463 mb/d | derived, flagged for replacement | `d(net) = d(imports) - d(exports)` → `-237 = -124 - d(exports)` → exports UP ~113 kb/d → 3.35 (Jul-17 actual) + 0.113 = 3.463 mb/d |
| Production | **NOT FOUND for w/e Jul 24** — disclosed gap | — | Known: Jul 10 = 13.861, Jul 17 = 13.798 mb/d (press relay). NOT assumed forward — carried as an explicit gap, see Step 3. |
| Gasoline production | 9.9 mb/d | primary (EIA) | context |
| Distillate production | 5.4 mb/d | primary (EIA) | context |

**Structural note on this release, not noise:** the EIA's own release text states *"Data for the week ending July 24 reflect benchmarking to the June Petroleum Supply Monthly containing April data."* This is a **scheduled, structural discontinuity** in the weekly series (a periodic rebasing to monthly survey data), not an ordinary week-to-week print. Treated as such throughout this grade, especially in Step 3's residual discussion.

**Market context (not the model's own forecast, cited for scale):** Trading Economics' consensus was a 1.3 Mbbl commercial draw; the actual print (-7.167 to -7.2 Mbbl) missed that consensus by a wide margin too — the market broadly, not just this registration, underestimated the draw's depth this week.

---

## Step 2 — Grade the primary metric

**Registered:** central -2.282 Mbbl, amended operative band **[-11.850, +5.891]** Mbbl (original band [-21.650, +6.591] Mbbl, preserved not edited).

**Actual: -10.9 Mbbl** (commercial -7.2 + SPR -3.7; precise cross-check -10.867 Mbbl using the Trading-Economics-precision commercial figure).

```
-11.850  <=  -10.9  <=  +5.891   ✓ inside the amended band
```

### GRADE: **HIT** (against the amended, operative band)

No straddle situation arises — the print falls inside the *narrower* amended band, so it trivially falls inside the wider original band too ([-21.650, +6.591]) as well; the pre-declared straddle rule (grade against amended, note the original alongside) does not need to be invoked, since there is no case where the two bands disagree on the verdict here. **Verdict against the original band: HIT** (recorded for completeness, not because it changes anything).

This HIT is robust to the one unconfirmed input: even using only the primary-confirmed commercial figure (-7.2) with SPR fully excluded (a hypothetical, not a real scenario), -7.2 alone still sits comfortably inside [-11.850, +5.891] — the verdict does not hinge on `spr_draw_week_jul24_mbbl`'s eventual primary confirmation.

**But — see Step 3.** A HIT on the primary metric is not evidence of a good forecast if the errors inside it offset each other. They mostly don't, here: the errors are overwhelmingly one-directional (all four decomposable/estimable terms miss in the SAME direction — toward a deeper draw), and the band happened to be wide enough (a consequence of the amendment's own conservatism, Step 3 of that file) to absorb a large, one-directional miss. This is closer to "the band was wide enough to survive a big miss" than "the forecast was accurate."

---

## Step 3 — Five-way error decomposition

**Identity** (`src/us_balance.py`): `net_flow = production + imports - exports - refinery + adjustment`; `total_crude_change = net_flow × 7`.

| Contributor | Forecast | Actual | Error (mb/d) | Error (Mbbl/week) | Share of total miss |
|---|---|---|---|---|---|
| Imports | 5.8 | 5.7 | -0.100 | **-0.700** | 8.1% |
| Exports (derived) | 3.35 | 3.463 | -0.113 (contribution*) | **-0.791** | 9.2% |
| Refinery inputs | 17.1 | 17.3 | -0.200 (contribution*) | **-1.400** | 16.2% |
| **Unresolved (production + adjustment, combined)** | 14.324 | 13.506 | -0.818 | **-5.727** | **66.5%** |
| **Total** | | | -1.231 | **-8.618** | 100% |

*Exports and refinery contribute to `net_flow` with a **negative** sign (`-exports`, `-refinery`), so an increase in either DEEPENS the draw; the "contribution" column already carries that sign, not the raw actual-minus-forecast delta.

**Dominant contributor: the unresolved production+adjustment residual, at 66.5% of the total -8.618 Mbbl miss.** Because `us_crude_production_week_jul24_mbd` is a disclosed gap (not assumed, per grading discipline), production's error cannot be separated from the EIA adjustment line's own error this week — both fall into one combined -5.727 Mbbl bucket. See Step 5(d) for a labeled sensitivity estimate of how that bucket might split, and the benchmarking-week context that plausibly inflated it.

**This is the single most important finding of this grade: the pre-registered uncertainty budget was miscalibrated in WHERE the risk actually was.** The amended band's width is 59.2% attributable to exports (10.5 of 17.741 Mbbl — matches the amendment's own band-width construction exactly), the single largest pre-registered risk. But exports' ACTUAL contribution to this week's miss was only 9.2% (-0.791 Mbbl) — a small, well-behaved miss. The week's real risk came from a bucket the registration had NO dedicated uncertainty allowance for at all: production data availability itself, compounded by (or confused with) adjustment-line volatility, and very plausibly amplified by the June-PSM benchmarking rebase disclosed in the EIA's own release note. **Exports dominating the band width did not mean exports dominated the error** — a hit with the "wrong" uncertainty budget behind it is exactly the kind of hit the task brief warns is not a good forecast.

**Did the export persistence assumption hold? Yes, reasonably well.** The +0.113 mb/d miss is small relative to exports' own observed WoW volatility band (`us_crude_exports_wow_volatility_mbd`, [-0.75, 0.75] mb/d) — smaller than either of the two data points that band was built from (0.368, 0.468 mb/d). The direction (a small increase) is nominally consistent with a "rebound toward the price-responsive direction" the registration's contaminant (a) worried about, but the magnitude is ordinary volatility, not a dramatic channel re-emergence. See Step 5(a) for the timing reason this week's data likely could not have shown much more than this.

---

## Step 4 — Structural claim grade

> **Commercial crude builds only if the SPR draw exceeds the total-crude draw; absent SPR support, the commercial balance is in deficit at current run rates.**

This claim was registered with a specific, literal, pre-declared falsification test (registration Step 4): *"a commercial BUILD with an SPR draw below 2.282 Mbbl would falsify the claim; a commercial DRAW with an SPR draw above 2.282 Mbbl would falsify it in the other direction."*

**Actual: SPR draw = 3.7 Mbbl (above 2.282). Commercial change = -7.2 Mbbl (a DRAW, not a build).**

### Applying the literal, pre-declared test: **FALSIFIED**

A commercial DRAW occurred with an SPR draw above the pre-declared 2.282 Mbbl threshold — exactly the registration's own stated falsification condition, triggered.

### Why this happened, and what it actually means: the identity itself is NOT falsified

The 2.282 Mbbl threshold was the registration's **forecast** central `net_flow` magnitude, frozen at registration time — it is not a fixed property of the accounting identity, it was this week's *predicted* total-crude draw. The identity underlying the claim is `delta_C = net_flow + SPR_draw_magnitude` (always true by EIA accounting construction, since the "adjustment" line is defined as whatever residual balances it). Substituting the **actual** net_flow (-1.557 mb/d → 10.9 Mbbl actual total draw) instead of the forecast's 2.282 Mbbl: commercial builds only if SPR draw exceeds 10.9 Mbbl. The actual SPR draw (3.7 Mbbl) does **not** exceed 10.9 Mbbl, so a commercial draw is exactly what the identity implies — **not falsified** at the identity level.

**Verdict, stated precisely: the literal pre-declared test is FALSIFIED; the underlying structural/identity claim is NOT falsified.** The apparent falsification is an artifact of anchoring a falsification threshold to a point forecast that itself missed badly (Step 2/3) — a lesson carried into Step 6: a falsification test built from a forecast's central value stops being a meaningful test of the underlying relationship once that forecast misses by enough, and should be restated in terms of the actual/realized total-crude draw, not frozen at the registration-time point estimate.

---

## Step 5 — Contaminant assessment

**(a) Export persistence after channel falsification.** The registration flagged the Jul 23-24 Brent spike to ~$97-102 as a risk to the persistence assumption. **Timing matters here**: that spike (day 14/15 of the futures-anchor series, 2026-07-23/24) falls at the very END of this data week (Jul 18-24) — there was essentially no time within the week itself for a price-responsive export reaction to that specific spike to show up in the print. The modest +0.113 mb/d export miss (Step 3) is ordinary volatility, not a rebound. **Verdict: did not materially fire this week** — but the spike's later effects (and the subsequent ~11% retreat to ~$90.43-90.83 by day 18/Jul 27, and to $83.95 by Jul 28 per Brent's continued slide) fall in the FOLLOWING data week (w/e Jul 31), where this contaminant remains live and should be re-checked.

**(b) SPR policy path — realized, not predicted.** Realized SPR draw: 3.7 Mbbl. Against the three registered policy-input paths: Halt (0.0), **Persistence ([3.0, 5.1], central 4.05)**, Accelerated (6.2). **3.7 Mbbl falls inside the Persistence band**, close to but below its central 4.05 — the realized policy resembles continuation of the two prior weeks' pace, not a halt or an acceleration. Stated as a POLICY-INPUT OBSERVATION per specs/06 §1b/§6, never a graded model prediction. Note, however, that even matching the correct policy path does not rescue the forecast: the Persistence row's own implied commercial figure ([0.718, 2.818] Mbbl, a BUILD) is far from the actual -7.2 Mbbl DRAW, because that row's arithmetic still rests on the same badly-missed `net_flow` forecast (Step 2/3) — matching the right SPR path does not fix a wrong total-crude forecast.

**(c) CPC/Kazakhstan import timing.** Imports came in at 5.7 mb/d, DOWN 124 kb/d WoW — a small, modest decline. Directionally consistent with a CPC-linked reduction in Kazakh-origin barrels reaching the US, but **this cannot be confirmed** from the data supplied (no country-of-origin import breakdown was retrieved). **Verdict: plausible, unconfirmed** — recorded as an open item, not asserted either way, consistent with the CPC watch condition's own existing "do not adjust on the initial disruption report alone" discipline (`docs/event_ledger.yaml` EV-2026-07-23-02).

**(d) EIA adjustment-line volatility.** Cannot be computed independently this week — see Step 3's disclosed production gap. The COMBINED production+adjustment residual missed by -0.818 mb/d (-5.727 Mbbl), the dominant contributor to the total miss. **Illustrative sensitivity only** (not used in grading, since it requires assuming a production value the task instructs against assuming): if production is hypothetically held flat at the week-ending-2026-07-17 actual (13.798 mb/d), the implied adjustment alone would be ≈ **-0.292 mb/d** — outside, and opposite-signed from, the operational band [0.4071, 0.6416] built from the two prior weeks. **This is exactly the kind of volatility the registration's own contaminant (4) disclosed as a risk of a two-data-point operational band** — a third week landing outside that range. Compounding factor: this release is a **benchmarking week** (EIA's own release note, rebased to the June Petroleum Supply Monthly), a plausible structural driver of an unusually large adjustment/residual swing, distinct from ordinary week-to-week noise. **Verdict: indeterminate whether this is "real" adjustment volatility or a production miss hiding inside the same bucket** — genuinely cannot be resolved without the missing production print.

**(e) Crude-only scope.** Confirmed firing as expected: product stocks tell a different story than crude this week — distillate +1.1 Mbbl, propane +2.5 Mbbl (both builds), gasoline "slightly increased," alongside record refinery utilization (97.2%) converting crude into products even as commercial crude draws sharply (-7.2 Mbbl). This is exactly the disclosed crude/product scope divergence the registration flagged — it does not change the crude-side grade (by design), but underscores that the crude-only picture is not the whole US petroleum-balance picture this week.

**Contaminant that emerged AFTER registration and could not have been pre-declared — partial exposure, stated explicitly.** The data week is Jul 18-24. The Houthi blockade declaration (Jul 20) and the first tanker diversions (Jul 22) fall INSIDE this data week — so if either had any US-import/export-timing effect, it could in principle already be present in this week's print (plausibly contributing to the small exports/imports misses in Step 3, though not confirmably attributed). The Jizan refinery strike (Jul 25) and the Bab al-Mandab closure (Jul 28) fall OUTSIDE this data week, entirely in the following one (w/e Jul 31). **This week's print is therefore only partially exposed to the Red Sea escalation string — the more severe escalation events are not yet in any graded US print, and should be watched for in next week's release,** not read into this week's (already large) miss.

---

## Step 6 — Lessons (stated as rules, not numbers)

1. **A falsification test built from a point forecast must be restated relative to the realized quantity it approximates, not frozen at the forecast's central value.** Step 4's literal test used the forecast's `net_flow` (2.282 Mbbl) as a fixed threshold; once the actual `net_flow` missed by nearly 5x, that threshold stopped meaningfully testing the claim it was built to test. **Rule: any falsification threshold derived from a point forecast should be re-expressed in terms of the actual realized quantity once known, with the original pre-declared version graded literally (as done here) but never treated as the last word on whether the underlying relationship holds.**

2. **A band's width allocation should be checked against where a miss actually occurs, not just whether the miss stayed inside the band.** Exports were 59.2% of this week's band width but only 9.2% of the actual error; the actual dominant error (66.5%) came from a bucket (production availability + adjustment) with no dedicated uncertainty term at all. **Rule: after every grading week, compare the pre-registered band-width allocation to the realized error-share allocation, and flag (don't just note) any contributor whose realized error share materially exceeds its band-width share — that mismatch is itself a finding, independent of HIT/MISS.**

3. **A missing weekly input (here, production) should be registered as an explicit gap BEFORE grading, with its error routed to a named "unresolved" bucket — never silently assumed from an adjacent week's trend, and never silently folded into "adjustment" as if it were resolved.** This grade followed that rule (Step 3); carrying it forward as a standing rule for any future week with a similarly missing print.

4. **Carried forward from the prior registration/amendment (both closed here, no correction filed):**
   - The band-construction fix should generalize to an **all-terms sweep** (recomputing each contributor's band from its own WoW-CHANGE evidence, the way the amendment corrected exports alone), not remain a one-off correction applied only to exports. This week's finding (lesson 2 above) makes the case sharper: production/adjustment had no change-based band at all, and turned out to be exactly where the real risk was.
   - The amendment file (`predictions/2026-07-26-wpsr-registration-amendment.md`) states its own content date as 2026-07-26, but its commit landed 2026-07-25 (one day earlier than its stated date) — a label/commit date mismatch. **Closed here, no correction filed**: the mismatch is cosmetic (a one-day discrepancy in a dated-addition file, not a factual or numerical error), and per the append-only rule a correction would itself need to be a new dated entry for a one-day label slip that changes no number — not worth the ledger noise. Recorded here so it is on the record, not silently noticed and dropped.

---

## Summary

| Item | Registered | Actual | Verdict |
|---|---|---|---|
| Primary metric (total crude change) | -2.282 Mbbl, band [-11.850, +5.891] (amended) | -10.9 Mbbl | **HIT** |
| Primary metric vs original band | band [-21.650, +6.591] | -10.9 Mbbl | HIT (non-binding) |
| Structural claim, literal test | falsify if draw + SPR draw > 2.282 | commercial DRAW, SPR draw 3.7 > 2.282 | **FALSIFIED** (literal) |
| Structural claim, identity level | delta_C builds iff SPR draw > actual total draw | SPR draw 3.7 < actual total draw 10.9 | **NOT FALSIFIED** |
| Dominant error contributor | — | unresolved production+adjustment residual | **-5.727 Mbbl (66.5%)** |
| Export persistence | assumed to hold | +0.113 mb/d miss, ordinary volatility | **HELD** |
| SPR realized policy path | not predicted | 3.7 Mbbl, inside Persistence band | **Persistence** |
