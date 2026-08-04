---
amendment_id: WPSR-2026-07-31-AMEND-2
amends: predictions/2026-08-03-wpsr-registration.md
amends_commit: 4f8745c5e43cf99450ad3c11b0a1950bfcc26677
also_amends: predictions/2026-07-30-wpsr-registration-amendment.md
also_amends_commit: e666fd9f000d88b747a0b9f5196ead93357771c0
also_corrects: predictions/2026-07-29-wpsr-grade.md
also_corrects_addendum: predictions/2026-07-29-wpsr-grade-addendum-2.md
week_ending: 2026-07-31
registered: 2026-08-02
deadline: 2026-08-04   # API print — unchanged
immutable: true
no_new_data_for_w_e_0731: true   # the Jul-10 WPSR issue ingested here is OLDER data (w/e 2026-07-03/07-10), not new information about the forecast week
identity_version: v2
generating_commit: 2de7c7bf34644d7a9f1b29fa8445b3eab4bace11
generator: scripts/generate_wpsr_registration_ex_adjustment.py
primary_metric:
  name: flow_balance_ex_adjustment_mbbl
  central: -7.686   # UNCHANGED across both amendments
  amend1_band: [-16.436, 1.064]
  amend2_band: [-17.318, 1.946]
  operative_band_for_grading: amend2
adjustment_metric:
  name: adjustment_mbbl
  central: 0.05775   # was 0.056 (amend 1) / 0.056 (original registration)
  amend1_band: [-3.276, 1.050]
  amend2_band: [-3.276, 2.800]
  forecast_method: four_week_average   # unchanged, re-derived off 4 observations instead of 2
band_revision_rule_status: unchanged   # specs/06 §5 rule 6, exports — not yet triggered, grade not in
---

# Amendment 2 to WPSR Registration — Week Ending 2026-07-31

**Registered: 2026-08-02 | BEFORE the 2026-08-04 API print.**
**This file is immutable once committed. Neither `predictions/2026-08-03-wpsr-registration.md` (commit `4f8745c`) nor `predictions/2026-07-30-wpsr-registration-amendment.md` (commit `e666fd9`) is edited — both preserved byte-identical. This is a dated ADDITION, per specs/06 §5 rule 3.**

**GENERATED, not hand-computed.** All figures below were produced by `scripts/generate_wpsr_registration_ex_adjustment.py` running at commit `2de7c7bf34644d7a9f1b29fa8445b3eab4bace11` (see frontmatter).

---

## Step 0 — What changed and why

The EIA WPSR issue released 2026-07-15 (Table 1, week ending 2026-07-10, with its own week-ago column for week ending 2026-07-03) was ingested. This is **older data** (two weeks that predate even the original w/e 2026-07-24 registration) — not new information about the w/e 2026-07-31 forecast week. It matters to this registration because it: (a) resolves the last open transfers/adjustment data gap, letting five WoW-volatility bands be re-derived from 3-4 observations instead of 1-2; (b) adds a fourth adjustment observation, changing that line's forecast; (c) surfaces that the "benchmarking week" explanation for the Jul-24 adjustment anomaly was mis-attributed; (d) prompted a broader precision pass (futures anchors, spr_current_pace) using data gathered in the same ingest.

---

## Step 1 — Four-week gate results (Jul-3 and Jul-10, six-term identity)

Published EIA Table 1 figures (kb/d), and the six-term identity closure check (`production + transfers + imports - exports + adjustment - refinery`, compared against the published total stock change):

| Week ending | Production | Transfers | Imports | Exports | Refinery | Adjustment | Computed total | Published total | Gap |
|---|---|---|---|---|---|---|---|---|---|
| 2026-07-03 | 13,860 | 393 | 5,629 | 3,262 | 17,024 | -49 | **-453** | **-453** | **0 kb/d — EXACT** |
| 2026-07-10 | 13,861 | 225 | 5,689 | 3,721 | 17,123 | +400 | **-669** | **-668** | **1 kb/d** |

Both weeks close to within 1 kb/d or exactly — consistent with the Jul-17 (1 kb/d) and Jul-24 (0 kb/d) gates already closed in prior passes. All four calibration/grading weeks (Jul 3, 10, 17, 24) now close the six-term identity to within EIA's own rounding, with every term independently sourced.

**Replaces the WoW-reconstructed Jul-10 estimates** (`us_crude_production_weekly_prior`, `us_crude_imports_weekly_prior`, `us_crude_exports_weekly_prior`, `us_refinery_crude_inputs_prior`) with these published values — corrections of 2, 11, 3, and 35 kb/d respectively (refinery's WoW reconstruction carried the largest, previously undetected error). `eia_adjustment_derived_jul10_mbd` (the last remaining blended adjustment+transfers residual) is TOMBSTONED (`params.yaml`, `src.io.CUT_PARAMS`) — the real split (adjustment 0.400, transfers 0.225, sum 0.625) confirms the blend was close but not exact, matching the same pattern already seen at Jul-17.

---

## Step 2 — Band re-derivation: old vs. new, per-term contributions

Three-to-four WoW observations are now available for every term (was one-to-three). Method unchanged from the original registration (central 0.0, half-width = max observed |WoW change|):

| Term | Observations (kb/d) | Old half-width | New half-width | Changed? |
|---|---|---|---|---|
| Production | +1 (Jul3→10), -63 (Jul10→17), -2 (Jul17→24) | 63 | **63** | No — new obs. inside existing band |
| Imports | +60, +117, -124 | 124 | **124** | No — new obs. inside existing band |
| Refinery | +99, -58, +271 | 271 | **271** | No — new obs. inside existing band |
| Transfers | -168 (Jul3→10), +3 (Jul10→17), -2 (Jul17→24) | 42 (inferred floor) | **168** (directly observed) | **YES — 4x wider** |
| Exports | +459 (Jul3→10, NEW max), -368, +114 | 750 (discretionary) | **750** (discretionary, retained) | No — mechanical baseline moved 368→459 but stays under 750 |

**Transfers is the one real change.** The prior ±42 kb/d band was an INFERRED floor (from a 4-week-average-vs-current-week gap, since only one direct WoW delta existed). The Jul-10 ingest supplies a genuine second and third data point, revealing a real -168 kb/d delta (Jul 3→10) — the band-construction method's own mechanical result, not a further discretionary widening. **Ambiguity disclosed, not resolved:** the four-level series (393→225→228→226 kb/d) is consistent with either a one-time level shift (implying small ~2-3 kb/d FORWARD volatility) or occasional large jumps (implying 168 kb/d is the right forward half-width) — three observations cannot distinguish them. Defaulted to the conservative reading (168 kb/d), per specs/06 §6's "hypothesis is a cross-check, not a finding" discipline (added this same pass) — a level-shift story built on three points is exactly the kind of premature pattern-lock that discipline warns against.

**Exports' mechanical baseline rose (368 → 459 kb/d) but the discretionary 750 kb/d widening is retained unchanged** — 459 is still below 750, so the pre-committed band-revision rule (specs/06 §5 rule 6) is not yet triggered either way; it activates once the w/e 2026-07-31 print is graded and exports' actual error share is known.

### Primary band: old vs. new

```
OLD (amendment 1, transfers half-width 42 kb/d):
  [-16.436, +1.064] Mbbl, width 17.500 Mbbl

NEW (this amendment, transfers half-width 168 kb/d, all else unchanged):
  max: (13.796+0.063) + (0.226+0.168) + (5.683+0.124) - (3.467-0.75) - (17.336-0.271)
     = 13.859 + 0.394 + 5.807 - 2.717 - 17.065 = 0.278 mb/d x 7 = +1.946 Mbbl
  min: (13.796-0.063) + (0.226-0.168) + (5.683-0.124) - (3.467+0.75) - (17.336+0.271)
     = 13.733 + 0.058 + 5.559 - 4.217 - 17.607 = -2.474 mb/d x 7 = -17.318 Mbbl
  -> [-17.318, +1.946] Mbbl, width 19.264 Mbbl
```

**Central UNCHANGED at -7.686 Mbbl. Band WIDENED by 1.764 Mbbl (+10.1%)** — driven entirely by transfers' half-width increase (126 kb/d x 7 days = 0.882 Mbbl on each side). **Stated plainly, per this amendment's own instruction: this widening makes the band MORE DEFENSIBLE, not more discriminating.** The old ±42 kb/d transfers band was an inference, not an observation — closing that gap with a real data point is a correction toward honesty about uncertainty, not a tightening that would have made this week's eventual grade easier to hit. A wider, correctly-supported band is the right outcome of finding out the old band was under-evidenced, even though "the band got wider" reads superficially like the forecast got worse — it did not; the forecast's precision claim simply now matches what the evidence actually supports.

| | Amendment 1 (registered 2026-07-30) | This amendment (registered 2026-08-02) |
|---|---|---|
| Central | -7.686 Mbbl | -7.686 Mbbl (unchanged) |
| Band | [-16.436, +1.064] Mbbl | **[-17.318, +1.946] Mbbl** |
| Width | 17.500 Mbbl | **19.264 Mbbl (+1.764, +10.1%)** |
| Transfers half-width | 42 kb/d (inferred) | **168 kb/d (observed)** |
| Status | Preserved, historical record | **Operative for grading** |

---

## Step 3 — Adjustment line: widened to the full four-observation range

Four weekly adjustment observations now on record: -49 (Jul 3), +400 (Jul 10), +150 (Jul 17), -468 (Jul 24) kb/d.

**Mean = (-49+400+150-468)/4 = +8.25 kb/d** — matching EIA's own published 4-week-average figure (+8 kb/d, week-ending-2026-07-24 release) to within rounding, a genuine cross-check since these are the same four weeks that release's own rolling average covers.

**Band widened from [-468, +150] to [-468, +400] kb/d** — the full four-observation range, since +400 (Jul 10) is now the observed maximum.

**Anchor instability, disclosed:** the Jul-10 WPSR issue reports its OWN 4-week-average adjustment figure, for its own (earlier, different) rolling window, as **+148 kb/d** — substantially different from both this amendment's re-derived +8.25 and the week-ending-2026-07-24 release's own +8. Three different "4-week average" readings (148, 8, 8.25) from windows overlapping by three of four weeks means the 4-week average ITSELF is not a stable anchor across releases — it moves with which four weeks happen to be in the window, same in kind as the underlying weekly series' own volatility, just at lower amplitude. This does not overturn the mean-reversion finding (weekly swings are still an order of magnitude larger than any 4-week reading) but means the specific number used as "the" forecast anchor should be read as somewhat unstable, not fixed.

| | Amendment 1 | This amendment |
|---|---|---|
| Central | +0.056 Mbbl (8 kb/d) | +0.05775 Mbbl (8.25 kb/d) |
| Band | [-3.276, +1.050] Mbbl | **[-3.276, +2.800] Mbbl** |
| Observations | 2 | **4** |

---

## Step 4 — Retraction: the benchmarking-week lesson (correcting the grade, not this registration)

**This section corrects `predictions/2026-07-29-wpsr-grade.md` (Step 3(d)/Step 5) and `predictions/2026-07-29-wpsr-grade-addendum-2.md` — neither file is edited; this is the dated correction specs/06 §5 rule 3 requires.**

Both files treated EIA's release-note disclosure — *"data for the week ending July 24 reflect benchmarking to the June Petroleum Supply Monthly containing April data"* — as a plausible STRUCTURAL EXPLANATION specific to that week's unusually large -468 kb/d adjustment swing, i.e. a candidate cause for why THAT week's residual was so large.

**The Jul-10 WPSR issue carries the IDENTICAL note.** Its release covers the +400 kb/d week ending 2026-07-10 — a print that differs from the -468 kb/d Jul-24 print by 868 kb/d and flips sign. Two releases carrying the same disclosure text on two adjustment prints that differ this much is direct evidence the note is **standing boilerplate about EIA's revision methodology**, present across consecutive releases, not a week-specific causal explanation. It cannot be doing the explanatory work the original grade implicitly assigned it, because it is present on a week that needed no such explaining.

**RETRACTED as a stand-alone finding.** The original grade's language ("a plausible structural driver of an unusually large adjustment/residual swing, distinct from ordinary week-to-week noise") is withdrawn as a claim about THAT week specifically. What survives: the mean-reversion finding itself (adjustment swings hundreds of kb/d weekly but averages near zero over 4 weeks) is unaffected and, if anything, reinforced — a term whose "explanation" turns out to be boilerplate present on every release is exactly the kind of term that should be modeled as noise around a stable mean, not as a series with identifiable per-week structural drivers.

**New standing rule** (added to specs/06 §6): *a hypothesis proposed in chat is a cross-check, not a finding — verify against a second observation before recording it as a lesson.* A single-observation pattern-match is worth writing down, but should be labeled provisional at the time it is first recorded, so a later retraction reads as the process working as intended, not as a hidden reversal.

---

## Step 5 — Futures anchors: primary EIA spot supersedes the relayed-futures backfill

**Problem:** `_piecewise_linear_price_path` clamps flat to the FIRST anchor's price for any day before it. With the first sourced anchor at clock-day 6 ($84.95, a Sep-2026 futures SETTLEMENT, relayed), every day 0-5 ran at $84.95 — roughly $10.50 (14%) above the actual EIA-published Brent SPOT price for that window.

**Fix:** two new primary anchors, EIA Table 11 (spot Brent): day 0 (2026-07-09) = $74.46; day 1 (2026-07-10) = $74.34. **Instrument mismatch disclosed, not blended silently**: days 0-1 are EIA SPOT; days 6+ remain Sep-futures SETTLEMENT (relayed) — the interpolator treats the whole set as one path (unchanged behavior), but the params.yaml rationale for the new anchors states the instrument boundary explicitly.

**Effect on day-0/30/90 outputs** (`python -m src.model`, futures_implied mode, isoelastic form):

| Day | P_mkt (before → after) | delta_D_price (before → after) | gap_price_clearable (before → after) |
|---|---|---|---|
| 0 | $84.95 → **$74.46** | 0.3541 → **0.3519** | 4.175 → 4.175 (unchanged) |
| 30 | $90.83 → $90.83 (unchanged) | 0.3531 → **0.3466** | 3.650 → 3.650 (unchanged) |
| 90 | $90.83 → $90.83 (unchanged) | 0.3533 → **0.3499** | 2.910 → 2.910 (unchanged) |

Day 0's price drops by the full $10.49 the flat-backfill bug had been overstating it by, moving P_mkt much closer to P0 ($72). `delta_D_price` (accumulated price-elastic demand destruction) shows small downstream decreases at all three checkpoints — an expected hysteresis effect: less demand destruction accrues on the now-lower-priced early days, and that lower accumulated stock persists forward (delta_D_price is a running total, not memoryless). `gap_price_clearable` is UNCHANGED at all three checkpoints — it is not sensitive to the day-0-5 price-path correction under the current guard/regime (days 30/90 sit beyond the corrected window entirely; day 0's own value is apparently governed by a different binding constraint than the raw P_mkt level here). Days 30/90 P_mkt are unaffected because both sit beyond the corrected day-0-5 window, anchored the same way in both configurations.

Module 3's own day-0 price-transmission line moves substantially as a downstream consequence: price move relative to P0 drops from ~18% to ~3.4% at day 0 (`python -m src.model` output, Block D section) — a large change in a headline-adjacent number, flagged here since it was not separately requested but is a direct, mechanical consequence of this fix.

**Also logged (observation, not a finding, `docs/event_ledger.yaml` EV-2026-08-02-03):** the MOU-collapse move, Jul 7-8 (clock days -2/-1, pre-model-horizon): spot Brent $71.78 (Jul 7) → $76.50 (Jul 8) → $74.46 (Jul 9, day 0) — a ~$4.72 one-day spike that had faded to within ~$3 of the pre-move level within 24 hours. One data point; no claim about this crisis's general price-response-to-news dynamics.

---

## Step 6 — P0 conflict (reported, not re-anchored)

`P0` ($72.00, band [70, 75], documented "pre-crisis Brent") sits above both candidate EIA monthly Brent anchors now on record: **January 2026 $66.60** (clean pre-war month) and **February 2026 $70.89** (closer to $72, but CONTAMINATED — this crisis's war days begin 2026-02-25, so the last four days of February are not pre-war observations blended into a clean monthly average). **Not re-anchored here** — P0 scales the isoelastic demand-destruction solve directly across the entire model; changing it is a live-mechanism decision needing its own scoped adjudication, not a value swap alongside a data-ingest task. Filed as an open adjudication, `specs/06-us-crisis2-architecture.md` §7, with both candidates and the Feb-contamination caveat on record.

---

## Step 7 — spr_current_pace re-derivation and floor-date re-run

Four primary weekly SPR stock-change RATES now on record (kb/d): -881 (Jul 3), -426 (Jul 10), -722 (Jul 17), -542 (Jul 24). Mean of magnitudes = 642.75 kb/d = **0.64275 mb/d** — supersedes the prior 0.646429 mb/d (computed from four independently-rounded Mbbl weekly totals; the new figure avoids that double-rounding).

**252.4 Mbbl statutory-floor / effective-floor crossing table, re-run** (`L₀ = 307.7 Mbbl @ 2026-07-24`, crisis-2.0 clock):

| Path | @ op_min=250 | @ op_min=275 | @ op_min=300 |
|---|---|---|---|
| `spr_halt` | never | never | never |
| `spr_current_pace` | crisis2 day 101 = **2026-10-18** (was day 100 = 2026-10-17) | crisis2 day 65 = 2026-09-12 (unchanged) | crisis2 day 26 = 2026-08-04 (unchanged) |
| `spr_to_floor_max_rate` | crisis2 day 59 = 2026-09-06 | crisis2 day 40 = 2026-08-18 | crisis2 day 20 = 2026-07-29 |
| `spr_emergency` | crisis2 day 61 = 2026-09-08 | crisis2 day 40 = 2026-08-18 | crisis2 day 20 = 2026-07-29 |

Only the `spr_current_pace` row is pace-dependent (the other three scenarios do not read `spr_current_pace`). The pace re-derivation (a 0.57% relative change) moves the crossing by exactly ONE day, and only at the single most rate-sensitive band edge (op_min=250) — unchanged at 275/300.

---

## Step 8 — Event ledger

Three new entries: `EV-2026-08-02-01` (the Jul-10 issue ingest, resolving the open transfers/adjustment data request, UPDATED adjudication), `EV-2026-08-02-02` (Gulf-import zeroing timeline: Saudi/Iraq weekly imports already 0 by Jul 3, 4-week averages 14/18 kb/d as of Jul 10, reaching 0/0 by Jul 24; Venezuela's concurrent rise, 40 → 587 → 630 kb/d, logged as a WATCHED substitution correlation, not a proven causal finding), `EV-2026-08-02-03` (the MOU-collapse spot-price observation, WATCH). The stale watch condition this ingest resolves (on `wpsr_commercial_crude_prior_mbbl`, registered 2026-07-30) is removed, per the resolution being logged as a dated event rather than left as an open trigger nobody will re-check.

---

## Amendment seal

```
Amends:              predictions/2026-08-03-wpsr-registration.md (commit 4f8745c)
                      predictions/2026-07-30-wpsr-registration-amendment.md (commit e666fd9)
Corrects (dated):     predictions/2026-07-29-wpsr-grade.md (benchmarking-week retraction, Step 4)
                      predictions/2026-07-29-wpsr-grade-addendum-2.md (same retraction)
Amendment registered: 2026-08-02 (actual git commit date)
Before:               2026-08-04 API print [NOT YET READ]
                      August 5 2026 WPSR release (week ending July 31 2026) [NOT YET READ]
Identity version:     v2 (unchanged)
Generating commit:    2de7c7bf34644d7a9f1b29fa8445b3eab4bace11
Primary (ex-adjustment): central -7.686 Mbbl (unchanged), band [-17.318, +1.946] Mbbl (was [-16.436, +1.064])
Adjustment line:      central +0.05775 Mbbl (was +0.056), band [-3.276, +2.800] Mbbl (was [-3.276, +1.050])
Band-revision rule:   exports — status unchanged, not yet triggered (specs/06 §5 rule 6)
Grading:              predictions/2026-08-06-wpsr-grade.md (written AFTER the release — NOT created here);
                       grades against THIS amendment's band per Step 2
```

*This file is never edited after the commit below, exactly like the files it amends. A further correction would be yet another new, separately dated file.*
