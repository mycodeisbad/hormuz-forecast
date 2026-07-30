---
registration_id: WPSR-2026-07-31
week_ending: 2026-07-31
release_date: 2026-08-05
release_time_et: "10:30"
registered: 2026-08-03
deadline: 2026-08-04   # API print — commit before, per task instruction
immutable: true
grading_file: predictions/2026-08-06-wpsr-grade.md   # NOT YET CREATED — do not create until after the release
identity_version: v2   # six-term (adds transfers) — see src/us_balance.py IDENTITY_VERSION_CURRENT.
                        # Last week's registration (f19a91c/b2087a4) used v1 — see the 2026-07-30
                        # identity-version backfill amendment.
generating_commit: 34306cee2ce90b5c00936f380ea498163849b53a
generator: scripts/generate_wpsr_registration_ex_adjustment.py
primary_metric:
  name: flow_balance_ex_adjustment_mbbl
  description: "production + transfers + imports - exports - refinery_inputs (identity v2 MINUS the adjustment term), week ending 2026-07-31. NOT the same quantity as last week's total_us_crude_stock_change_mbbl, which included adjustment. See Step 0 below."
  conditioning_scenario: null   # gradeable as a model/persistence prediction, not conditional on any policy input
  central: -7.686
  band: [-16.156, 0.784]
  direction: DRAW
adjustment_metric:
  name: adjustment_mbbl
  description: "EIA WPSR Table 1 line 16 ('Adjustment'), graded as its own separate line for the first time this week — a balancing item (Table 1 footnote 9), not a physical flow, and therefore not part of the primary metric above."
  conditioning_scenario: null
  central: 0.056
  band: [-3.276, 1.050]
  forecast_method: four_week_average   # NOT persistence-at-last-observation — see Step 4
secondary_metrics:
  - name: total_us_crude_change_mbbl
    description: "DERIVED COMPOSITE: primary_metric + adjustment_metric. Reported for continuity with last week's headline number, but is NOT itself the primary graded claim this week — see Step 0."
    conditioning_scenario: null
    central: -7.630
    band: [-19.432, 1.834]
    derived_composite: true
  - name: commercial_crude_change_mbbl
    conditioning_scenario: spr_halt
    central: -7.630
    policy_input: true
    predicted: false
  - name: commercial_crude_change_mbbl
    conditioning_scenario: spr_persistence_recent_pace
    spr_draw_assumed_mbbl: 4.525   # spr_current_pace (0.646429 mb/d) x 7 days — see Step 5 note
    central: -3.105
    policy_input: true
    predicted: false
  - name: commercial_crude_change_mbbl
    conditioning_scenario: spr_accelerated
    spr_draw_assumed_mbbl: 6.2
    central: -1.430
    policy_input: true
    predicted: false
structural_claims:
  - id: adjustment_reversion
    statement: "The adjustment lands closer to the 4-week average (+8 kb/d) than to the prior week's -468 kb/d."
    falsification_threshold_kb_d: -230   # midpoint of (8, -468); falsified if actual <= -230
    gradeable: true
  - id: refinery_ceiling
    statement: "Refinery crude inputs do not exceed ~17.4 mb/d and utilization does not exceed ~97.5%."
    falsification_thresholds: {crude_inputs_mbd: 17.4, utilization_pct: 97.5}
    gradeable: true
---

# WPSR Registration — Week Ending 2026-07-31

**Registered: 2026-08-03 | BEFORE the 2026-08-04 API print and the 2026-08-05 EIA WPSR release.**
**This file is immutable once committed. Grading goes in a separate file (`predictions/2026-08-06-wpsr-grade.md`), written AFTER the release — not created here.**

**GENERATED, not hand-computed.** Every number in this file was produced by
`scripts/generate_wpsr_registration_ex_adjustment.py` (a thin script over
`src.us_balance.weekly_registration_rows` — the same build-1 registration
entry point the w/e 2026-07-24 registration used, unmodified) running at
commit `34306cee2ce90b5c00936f380ea498163849b53a` — see the frontmatter's
`generating_commit`/`generator` fields. The script's own output is
transcribed below, not re-derived by hand.

---

## Step 0 — Structure change, declared explicitly (not silent)

**This registration changes what "the primary graded metric" means, and
that change is stated here, before any data, per the standing rule that
convention changes are declared, never applied silently.**

1. **PRIMARY GRADED METRIC changes from total crude change to the FLOW
   BALANCE EX-ADJUSTMENT**: `production + transfers + imports - exports -
   refinery_inputs` — identity v2 (`src/us_balance.py`) minus the
   `adjustment` term. **Rationale:** EIA defines "Adjustment" as a
   *balancing item* (Table 1, footnote 9 — "Balancing item, formerly
   Unaccounted-for Crude Oil"), a statistical residual EIA computes to
   force its own accounting to close, not a measured physical flow. It
   drove **80.0%** of last week's forecast error (`predictions/2026-07-29-
   wpsr-grade-addendum-2.md` §4) while the five physical-flow terms
   together missed by only -1.7 Mbbl. This model's claims are about
   physical flows (production, trade, refining, SPR policy) — grading a
   metric dominated by a term the model has no mechanism for, and that EIA
   itself does not characterize as a flow, mis-states what is actually
   being tested. Full cadence analysis: `specs/06-us-crisis2-architecture.md`
   §7 (added during the w/e 2026-07-24 grade-addendum-3 pass).
2. **ADJUSTMENT becomes its own graded line** — forecast, actual, and
   verdict recorded separately (Step 4 below), not folded into the primary
   band as a "contaminant" the way it was last week.
3. **Expected consequence, stated before the print:** removing adjustment
   removes ITS range from the primary band. The primary band this week is
   `[-16.156, +0.784]` Mbbl (width 16.940 Mbbl) — narrower in an absolute
   sense than last week's amended band (`[-11.850, +5.891]`, width 17.741
   Mbbl) is wide by only a small margin, because production's band
   tightened sharply (corrected from a 500-kb/d level band to a 63-kb/d
   WoW-change band) while imports' and refinery's bands widened sharply
   (corrected from artificially tight level-derived change assumptions to
   their true, much larger, observed WoW swings) — see Step 2 for the
   full accounting. **The real change is not primarily the number, it is
   what a miss now MEANS**: last week, a bad adjustment print alone
   (which is exactly what happened) could blow the primary band even if
   every physical-flow term was forecast well — the band's own
   construction gave adjustment implicit room to do that. This week,
   adjustment cannot contaminate the primary verdict at all, by
   construction; a primary-band miss can only mean a physical-flow
   forecast (production/transfers/imports/exports/refinery) was wrong.
   That is what "materially harder test" means here — a test that can no
   longer be passed or failed by a term the model doesn't actually model.
4. **Identity version: v2** (six-term, includes `transfers`) — see the
   frontmatter's `identity_version` field. Last week's registration
   (`f19a91c`/`b2087a4`) used v1 (five-term, no transfers); see
   `predictions/2026-07-30-identity-version-amendment.md` for the backfill
   declaring that.

---

## Step 1 — Persistence inputs (EIA Table 1, week ending 2026-07-24, already sourced in params.yaml)

| Input | Value (kb/d) | Value (mb/d) | params.yaml key |
|---|---|---|---|
| Production | 13,796 | 13.796 | `us_crude_production_week_jul24_mbd` |
| Transfers to crude supply | 226 | 0.226 | `us_crude_transfers_to_supply_weekly` |
| Imports | 5,683 | 5.683 | `us_crude_imports_week_jul24_mbd` |
| Exports | 3,467 | 3.467 | `us_crude_exports_week_jul24_mbd` |
| Refinery crude inputs | 17,336 | 17.336 | `us_refinery_crude_inputs_week_jul24_mbd` |

**Primary central = 7 × their signed sum:**
```
net_flow (mb/d) = 13.796 + 0.226 + 5.683 - 3.467 - 17.336 = -1.098 mb/d
primary_central (Mbbl, weekly) = -1.098 x 7 = -7.686 Mbbl
```

---

## Step 2 — Band construction: the level-vs-change error, fixed for ALL FIVE terms

**Last week only exports was corrected** (2026-07-26 amendment,
`us_crude_exports_wow_volatility_mbd`). Production, imports, refinery, and
transfers still carried LEVEL bands (`us_crude_production_weekly`'s
`[13.5, 14.0]`, etc.) — the plausible range each series has occupied across
the whole crisis, not how much it can plausibly move in ONE week. That is
the wrong question for a one-week-ahead persistence forecast, exactly as
the 2026-07-26 amendment diagnosed for exports specifically.

**Method (uniform across all five terms):** central 0.0 (no directional
WoW assumption), half-width = **max observed |WoW change|** across the
available weekly deltas (weeks ending Jul 10 → 17 → 24). New params:
`us_crude_production_wow_volatility_mbd`, `us_crude_imports_wow_volatility_mbd`,
`us_refinery_crude_inputs_wow_volatility_mbd`, `us_crude_transfers_wow_volatility_mbd`
(`us_crude_exports_wow_volatility_mbd` already existed).

| Term | Observed WoW changes (kb/d) | n | Half-width (kb/d) | Old level band (kb/d, as used directly last week) | New WoW-change band width (kb/d) |
|---|---|---|---|---|---|
| Production | -63 (Jul10→17), -2 (Jul17→24) | 2 | 63 | [13,500, 14,000], width 500 | **126** |
| Imports | +117 (Jul10→17), -124 (Jul17→24) | 2 | 124 | [5,700, 5,800], width 100 | **248** |
| Refinery | -58 (Jul10→17), +271 (Jul17→24) | 2 | 271 | [17,000, 17,200], width 200 | **542** |
| Transfers | -2 (Jul17→24 only — Jul10 unavailable) | **1** | 2 | not in v1 identity at all | **4** |
| Exports | -368 (Jul10→17), +114 (Jul17→24) | 2 | max(368, 114) = 368 → **retained at 750** (see below) | already WoW-based last week, [-750,+750] | **1,500** (deliberately wider than the 736 the method alone would give) |

**Symptoms this fixes, stated exactly as observed:** last week's joint-band
construction used production's/imports'/refinery's LEVEL bands' EDGES
directly as the extreme values each term could take in one week (not a
symmetric ± half-width around central) — e.g. production ranging the full
`[13,500, 14,000]` kb/d in a single week, a 500-kb/d span, against actually
observed swings of only 63 and 2 kb/d: far too wide, most of that level
range was never reachable in one week. Imports' and refinery's level bands
(100 and 200 kb/d wide) are, by the same literal-edges-as-extremes
treatment, effectively far TIGHTER than the true one-week swings (117/124
and 58/271 kb/d respectively, each individually exceeding half of the old
band's own width) — the opposite direction of error from production. The
old level-band convention answered the wrong question in BOTH directions
depending on the term, not consistently one way.

**Sample size, stated as a limitation, not hidden:** production, imports,
and refinery each have **n=2** observed WoW deltas. Transfers has **n=1**
— the week-ending-2026-07-10 transfers/adjustment split remains an open
data request (`docs/event_ledger.yaml` watch condition on
`wpsr_commercial_crude_prior_mbbl`, registered 2026-07-30) — so transfers'
±2 kb/d band is the thinnest-supported number in this entire registration:
one observation restates itself, it does not estimate a range. **None of
these five bands should be read as well-estimated.** Two-to-three data
points bound plausible movement; they do not calibrate it with precision.

**ONE DELIBERATE WIDENING (exports):** the mechanical method above would
give exports a half-width of max(368, 114) = 368 kb/d — narrower than the
750 kb/d half-width used last week. **Retained at 750, not narrowed**,
because the week ending 2026-07-31 contains the Brent collapse from
~$102/bbl (Jul 23) to $83.95/bbl (Jul 28) — the exact regime-break
condition flagged as export persistence's own failure mode (contaminant
(a) below: exports respond to the Brent-WTI arb, not the Brent level, and
a move this large plausibly shifts that arb sharply). The wider of
(observed max |WoW change| = 368, prior half-width = 750) is kept — this
is the one deliberate deviation from the uniform method in this
registration; every other term above uses the mechanical result unmodified.

**Combination method: LINEAR (corner), retained for consistency with last
week.** Every contributor simultaneously at its own extreme — the widest
defensible bound, not a claim that this specific combination is likely.
Noted explicitly, as last week: this is the more conservative (wider)
choice versus quadrature (root-sum-square combination), which would assume
independence across the five contributors that this project has no
evidence for one way or the other.

**Primary band (linear corner):**
```
max (build): (13.796+0.063) + (0.226+0.002) + (5.683+0.124) - (3.467-0.75) - (17.336-0.271)
           = 13.859 + 0.228 + 5.807 - 2.717 - 17.065 = 0.112 mb/d x 7 = +0.784 Mbbl

min (draw):  (13.796-0.063) + (0.226-0.002) + (5.683-0.124) - (3.467+0.75) - (17.336+0.271)
           = 13.733 + 0.224 + 5.559 - 4.217 - 17.607 = -2.308 mb/d x 7 = -16.156 Mbbl
```

**REGISTERED PRIMARY BAND (flow balance ex-adjustment): [-16.156, +0.784] Mbbl, central -7.686 Mbbl (draw).**

---

## Step 3 — Before/after band-width comparison vs. last week

| | Last week (`f19a91c`/`b2087a4`, v1, total incl. adjustment) | This week (v2, flow balance ex-adjustment) |
|---|---|---|
| Central | -2.282 Mbbl | -7.686 Mbbl |
| Band | [-11.850, +5.891] Mbbl | [-16.156, +0.784] Mbbl |
| Band width | 17.741 Mbbl | 16.940 Mbbl |
| Adjustment's contribution | Included via its own operational band (±0.234 mb/d central-adjacent) — width contribution 1.6415 Mbbl of the 28.242 Mbbl pre-amendment joint width | **Excluded entirely** — graded on its own separate line (Step 4) |
| Production band basis | LEVEL [13.5, 14.0] | WoW-change ±0.063 (n=2) |
| Imports band basis | LEVEL [5.7, 5.8] | WoW-change ±0.124 (n=2) |
| Refinery band basis | LEVEL [17.0, 17.2] | WoW-change ±0.271 (n=2) |
| Transfers band basis | Not in v1 identity at all | WoW-change ±0.002 (n=1) |
| Exports band basis | WoW-volatility ±0.75 (already corrected) | WoW-volatility ±0.75 (retained, deliberately, see Step 2) |

**The two numbers are similar in width (a ~4.5% narrowing) but not
comparable in scope** — different identity version, different term set
(adjustment out, transfers in), different band-construction method on
four of five remaining terms. The width similarity is itself a coincidence
of production's band shrinking roughly as much as imports'/refinery's grew
— not evidence the two registrations are equally strict. What genuinely
changed is described in Step 0 point 3: what a band miss can now mean.

---

## Step 4 — Adjustment line (graded separately)

**Forecast: four-week average, +8 kb/d (`eia_adjustment_4wk_avg_mbd`) —
NOT persistence at the most recent observation (-468 kb/d).**

**Rationale:** the adjustment line mean-reverts. Two weekly observations on
record swing wildly and flip sign (+150 kb/d w/e Jul 17, -468 kb/d w/e Jul
24), but EIA's own Table 1 release also publishes a 4-week average of **8
kb/d** and a cumulative (year-to-date) daily average of **18 kb/d** for the
same period — an order of magnitude smaller than either weekly print (full
analysis: `specs/06-us-crisis2-architecture.md` §7, added during the
w/e 2026-07-24 grade-addendum-3 pass). The -468 kb/d reading specifically
reflects a **scheduled Petroleum Supply Monthly (PSM) benchmarking rebase**
— EIA's own release note for that week states data were rebased to the
June PSM — a one-time structural event, not a recurring feature of the
series; it does not recur the following week.

**Forecast:** central **+0.056 Mbbl** (8 kb/d × 7 days).
**Band: [-3.276, +1.050] Mbbl** — spans at least the full observed range
(+150 kb/d and -468 kb/d, each × 7 days), wide and low-confidence by
construction, not narrowed toward the central forecast. **Two clean
observations spanning a benchmark week cannot support a tight band** — this
band is stated as such, not presented as well-estimated.

---

## Step 5 — Conditional (NOT graded): commercial crude change under three SPR paths

Per specs/06 §1b/§6: SPR change is scenario-conditioning, never a graded
model prediction.

| SPR path | SPR draw assumed (Mbbl) | Commercial Δ (Mbbl) | Direction |
|---|---|---|---|
| **(a) Halt** — no further SPR release | 0.0 | **-7.630** | DRAW |
| **(b) Persistence** — `spr_current_pace` (re-derived, 0.646429 mb/d) × 7 days | 4.525 | **-3.105** | DRAW |
| **(c) Accelerated** — crisis-to-date single-week high (`spr_draw_week_jul03_mbbl`) | 6.2 | **-1.430** | DRAW |

**Definitional note (declared, not silent):** last week's "persistence"
path used the average of the two most recent observed weekly draws
(3.0, 5.1 → 4.05 Mbbl). This week's "persistence" path uses
`spr_current_pace` directly (0.646429 mb/d × 7 = 4.525 Mbbl) — the
properly re-derived 4-week-average pace (`params.yaml`, re-derived
2026-07-29/30 off the corrected -3.8 Mbbl primary Jul-24 draw). This is a
more robust anchor than a 2-week average and is used going forward; flagged
here as a small definitional shift, not applied silently.

**Total crude change (derived composite, NOT primary, NOT graded as such):**
`flow_balance_ex_adjustment + adjustment_forecast` = **-7.630 Mbbl**, band
**[-19.432, +1.834] Mbbl** — reported for continuity with last week's
headline framing only. The graded claims this week are the primary metric
(Step 0/2) and the adjustment line (Step 4), separately.

---

## Step 6 — Two structural claims, each falsifiable independently of the point forecast

Per specs/06 §5 rule 5 (added 2026-07-29): a claim mechanically derivable
from the central estimate is a restatement of the forecast, not a separate
thing being tested, and must not be scored as if it were. Both claims below
are checked against a FIXED, pre-declared threshold, not the point
forecast itself.

**(a) ADJUSTMENT REVERSION.** *The adjustment lands closer to the 4-week
average (+8 kb/d) than to the prior week's -468 kb/d.* Falsification
threshold: the midpoint of the two reference points, `(8 + -468) / 2 =
-230` kb/d. **Falsified if the actual print is ≤ -230 kb/d** (closer to, or
beyond, the benchmark-week reading than to the 4-week average); held
otherwise. This is independent of the 0.056 Mbbl point forecast itself —
the adjustment could land anywhere between -230 and +8 kb/d (or above) and
this claim would still hold even if the point forecast misses by some
margin, and conversely could fail even in a print that isn't wildly far
from the point forecast, if it lands on the wrong side of -230.

**(b) REFINERY CEILING.** *Crude inputs do not exceed ~17.4 mb/d and
utilization does not exceed ~97.5%.* Rationale: refinery utilization was
97.2% for the week ending 2026-07-24 — at or near the top of the observed
range (96.1% the week before) — and physical refining capacity is a real
ceiling, not a persistence assumption. **Falsified if crude inputs exceed
17.4 mb/d OR utilization exceeds 97.5%** in the week-ending-2026-07-31
print. Falsifiable in a single print, independent of the primary metric's
own central value (refinery inputs enter the primary metric as a
SUBTRACTED term with its own WoW-change band already; this claim tests a
different, physically-motivated ceiling, not the band edge).

---

## Pre-declared contaminants, for the Jul 25–31 window specifically

**(a) Export economics — the Brent-WTI arb, not the Brent level.** Crude
exports respond to the arbitrage between US (WTI Cushing) and international
(Brent) benchmarks, not to Brent's absolute level. WTI Cushing spot was
$91.74 on Jul 24 while Brent fell to $83.95 by Jul 28 — the arb may have
narrowed sharply (WTI closer to, or even above, Brent would remove the
economic incentive to export). Direction uncertain — this is exactly why
exports' band was deliberately widened (Step 2), not narrowed to the
mechanical WoW-change result.

**(b) Post-benchmark settling.** The prior print (w/e Jul 24) carried a PSM
benchmark rebase. Terms may show discontinuities as the series settles
back toward its pre-rebase baseline — this is the SAME mechanism behind
the adjustment-reversion structural claim (a), but could in principle also
affect production/imports/exports/refinery if any of THEIR levels were
touched by the same rebase.

**(c) Refinery has more room to fall than rise.** At 97.2% utilization
(near the observed ceiling), refinery inputs have asymmetric room to move
— a rise toward 100% utilization is far less plausible than a pullback.
This is the same physical logic behind structural claim (b), stated here
as a band-level (not just a structural-claim-level) risk.

**(d) Import composition volatility.** Venezuela at 673 kb/d (4-week
average 630) is a large and recently volatile single-country source; the
CPC/Kazakhstan Black Sea disruption (`docs/event_ledger.yaml`
`EV-2026-07-23-02`, WATCH-only) may shift arrival timing into or out of
this window.

**(e) SPR policy path is unknown.** All three Step 5 rows are scenario
inputs, not predictions. The actual print could fall outside all three
named paths.

**(f) Crude-only scope.** Total petroleum product exports rose +1,129 kb/d
last week (`wpsr_total_product_exports_jul24_mbd`) against a crude-only
move of +114 kb/d the same week — product-side flows remain entirely
unmodeled by this crude-only ledger (`src/us_balance.py`).

**(g) Escalation events INSIDE this data window for the first time.**
Unlike the week-ending-2026-07-24 print (which only partially overlapped
the escalation string, per that grade's own §5 finding), THIS data week
(Jul 25–31) contains: the Jizan refinery strike (Jul 25, Saudi refining —
out of this ledger's crude-only, US-only scope, but a signal of regional
severity); the Bab al-Mandab effective closure (Jul 26–28); and the ~18%
Brent decline underlying contaminant (a) above. This is the first WPSR
print with genuine exposure to the full Red Sea escalation string in the
underlying data, not just in market pricing.

---

## Honesty note

**This remains an accounting/persistence forecast, not a model-edge
forecast.** Every input is a straight carry-forward of the most recent
observed week's EIA print, now band-corrected for what a one-week
persistence forecast actually needs (WoW-change volatility, not
multi-month level range) across all five flow terms, plus a
mean-reversion-informed (not persistence) forecast for the adjustment
line specifically. Its value this week is threefold: (1) the graded
weekly cadence continues; (2) the band-construction error identified last
week (level bands answering a change question) is corrected across every
remaining term, not just exports; (3) the two structural claims (Step 6)
are genuinely falsifiable independent of the point forecast, testing the
adjustment mean-reversion hypothesis and the refinery capacity ceiling
directly.

---

## Registration seal

```
Registered:       2026-08-03
Before:            2026-08-04 API print [NOT YET READ]
                    August 5 2026 WPSR release (week ending July 31 2026), 10:30am ET [NOT YET READ]
Deadline:          2026-08-04
Parameters:        FROZEN — no params.yaml changes between this commit and grading
Identity version:  v2 (six-term, with transfers)
Generating commit: 34306cee2ce90b5c00936f380ea498163849b53a
Generator:         scripts/generate_wpsr_registration_ex_adjustment.py
Grading:           predictions/2026-08-06-wpsr-grade.md (written AFTER the release — NOT created here)
```

*This file is never edited after the commit below. Any post-registration
updates, corrections, or new information go to a separate, dated grading
or amendment file — never a rewrite of the numbers above.*
