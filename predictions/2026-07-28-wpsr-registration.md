---
registration_id: WPSR-2026-07-24
week_ending: 2026-07-24
release_date: 2026-07-29
release_time_et: "10:30"
registered: 2026-07-25T07:07:00Z
deadline: 2026-07-28
immutable: true
grading_file: predictions/2026-07-29-wpsr-grade.md   # NOT YET CREATED — do not create until after the release
primary_metric:
  name: total_us_crude_stock_change_mbbl
  description: "Commercial + SPR combined crude stock change, week ending 2026-07-24. SPR-policy-independent by construction (see structural claim)."
  conditioning_scenario: null   # gradeable as a model/persistence prediction, not conditional on any policy input
  central: -2.282
  band: [-21.650, 6.591]
  direction: DRAW
secondary_metrics:
  - name: commercial_crude_change_mbbl
    conditioning_scenario: spr_halt
    central: -2.282
    policy_input: true
    predicted: false
  - name: commercial_crude_change_mbbl
    conditioning_scenario: spr_persistence_recent_pace
    spr_draw_assumed_mbbl: [3.0, 5.1]
    central: 1.768
    band: [0.718, 2.818]
    policy_input: true
    predicted: false
  - name: commercial_crude_change_mbbl
    conditioning_scenario: spr_accelerated
    spr_draw_assumed_mbbl: 6.2
    central: 3.918
    policy_input: true
    predicted: false
structural_claim: "Commercial crude builds only if the SPR draw exceeds the total-crude draw; absent SPR support the commercial balance is in deficit at current run rates."
structural_claim_gradeable: true
---

# WPSR Registration — Week Ending 2026-07-24

**Registered: 2026-07-25 | BEFORE the 2026-07-29 WPSR release.**
**This file is immutable once committed. Grading goes in a separate file (`predictions/2026-07-29-wpsr-grade.md`), written AFTER the release — not created here.**

This is the **first weekly WPSR registration under the crisis-2.0 weekly spine**
(specs/06-us-crisis2-architecture.md §5) — it starts the graded cadence that
replaces v1.0's quarterly EIA-reconciliation rhythm. See the honesty note at
the end before reading the numbers as more than they are.

---

## Step 1 — Persistence inputs (all sourced, week ending 2026-07-17)

Per the M1b calibration adjudication (git commit `a069dc4`, `d7b333c`), this
registration carries forward the most recent week's sourced EIA WPSR inputs
as a **persistence forecast** for the week ending 2026-07-24 — no new
external data for the *forecast* week exists yet (that is exactly what
Wednesday's release will provide).

| Input | Value (mb/d) | params.yaml key | Band |
|---|---|---|---|
| Production | 13.8 | `us_crude_production_weekly` | [13.5, 14.0] |
| Imports | 5.8 | `us_crude_imports_weekly` | [5.7, 5.8] |
| Exports | 3.35 | `us_crude_exports_weekly` | [2.5, 5.5] |
| Refinery crude inputs | 17.1 | `us_refinery_crude_inputs` | [17.0, 17.2] |
| Adjustment | 0.524 | `eia_adjustment_term` | [-1.0, 1.0] (prior) / **[0.4071, 0.6416] (operational, this registration — see Step 2b)** |

---

## Step 2a — Arithmetic: total US crude change (commercial + SPR combined)

Per the identity (`src/us_balance.py`): `production + imports − exports + adjustment = refinery + delta_C + delta_SPR`,
so `delta_C + delta_SPR = production + imports − exports − refinery + adjustment` — the **total** crude change, independent of how any SPR draw splits between commercial and SPR accounts.

```
net_flow (mb/d) = 13.8 + 5.8 − 3.35 − 17.1 + 0.524
                = 19.6 − 3.35 − 17.1 + 0.524
                = -0.326 mb/d

net_flow (Mbbl, weekly) = -0.326 × 7 = -2.282 Mbbl
```

**This is the PRIMARY graded prediction** — a **total US crude draw of 2.282 Mbbl**
for the week ending 2026-07-24 — and it is **SPR-policy-independent by
construction**: no assumption about SPR policy enters this number at all. This
is the registered lesson from the week-ending-Jul-3 WPSR miss (C10): grading a
"commercial crude" prediction that a policy-driven SPR transfer can silently
contaminate produced a false MISS; grading the SPR-policy-independent total
instead removes that failure mode structurally, not just by disclosure.

## Step 2b — Band construction and contributor decomposition

**Adjustment band choice, stated explicitly:** `eia_adjustment_term`'s own
params.yaml band is the wide prior `[-1.0, 1.0]` mb/d (a generic placeholder
reflecting EIA's WPSR adjustment line's typically-small historical
magnitude, set before any crisis-2.0-specific data existed). Two real weeks
of derived residuals are now on record — `eia_adjustment_derived_jul10_mbd`
= 0.6416 and `eia_adjustment_derived_jul17_mbd` = 0.4071 — so this
registration uses the **operational band [0.4071, 0.6416]** (the observed
range across those two weeks) instead of the wide prior. Rationale: with two
real data points bounding the adjustment term tightly, carrying forward the
generic ±1.0 placeholder would overstate this contributor's uncertainty by
~8.5x relative to what has actually been observed, and would (per the
decomposition below) make an unsourced placeholder the dominant term in the
band — backwards, given the two sourced weeks now available. This is a
band-width choice only; it does not touch `eia_adjustment_term`'s own
params.yaml value or its prior-band field.

**Contributor band widths** (own band range × 7, in Mbbl over the week):

| Contributor | Band (mb/d) | Width (mb/d) | Width (Mbbl/week) | Share of total width |
|---|---|---|---|---|
| **Exports** | [2.5, 5.5] | 3.000 | **21.000** | **74.4%** |
| Production | [13.5, 14.0] | 0.500 | 3.500 | 12.4% |
| Adjustment (operational) | [0.4071, 0.6416] | 0.2345 | 1.6415 | 5.8% |
| Refinery | [17.0, 17.2] | 0.200 | 1.400 | 5.0% |
| Imports | [5.7, 5.8] | 0.100 | 0.700 | 2.5% |
| **Total (additive)** | | **4.0345** | **28.2415** | 100% |

**Exports dominate the band by a wide margin** — nearly 3 times the next-largest
contributor (production), and almost as much as all four other contributors
combined. This is not a coincidence: exports are the one persistence-forecast
input in this ledger with no calibrated uncertainty of its own (see contaminant
(a) below) — a wide band on a genuinely volatile, thinly-observed (2 data
points) series, not ordinary EIA print noise on a series with a real forecast
model behind it.

**Isolating exports' contribution directly** (holding exports fixed at its
central 3.35 mb/d, sweeping everything else across its own band):
```
max (exports fixed): 14.0 + 5.8 − 3.35 − 17.0 + 0.6416 = 0.0916 mb/d  → +0.641 Mbbl
min (exports fixed): 13.5 + 5.7 − 3.35 − 17.2 + 0.4071 = -0.9429 mb/d → -6.600 Mbbl
```
Width with exports fixed: 7.242 Mbbl, vs. 28.242 Mbbl with exports free — exports
alone account for 21.0 of the 28.242 Mbbl total width (74.4%, matching the table).

**Full joint band** (every contributor at its own extreme simultaneously —
the widest defensible bound, not a claim that this specific combination is
likely):
```
max: production 14.0 + imports 5.8 − exports 2.5 − refinery 17.0 + adjustment 0.6416
   = 0.9416 mb/d × 7 = +6.591 Mbbl (build)
min: production 13.5 + imports 5.7 − exports 5.5 − refinery 17.2 + adjustment 0.4071
   = -3.0929 mb/d × 7 = -21.650 Mbbl (draw)
```

**REGISTERED PRIMARY BAND: [-21.650, +6.591] Mbbl, central -2.282 Mbbl (draw).**

---

## Step 3 — Commercial crude change, conditional on SPR policy path (NOT PREDICTED)

Per specs/06 §5 and the C10 lesson: SPR change is **scenario-conditioning, never
a graded model prediction**. `delta_C = net_flow − delta_SPR = net_flow + SPR_draw_magnitude`
(SPR draw expressed as a positive Mbbl magnitude). Three named paths, **each a
policy input, not a forecast**:

| SPR path | SPR draw assumed (Mbbl) | Commercial Δ (Mbbl) | Direction |
|---|---|---|---|
| **(a) Halt** — no further SPR release | 0.0 | **-2.282** | DRAW |
| **(b) Persistence** — continues the two most recent observed weekly draws (3.0–5.1 Mbbl/week, `spr_draw_week_jul10_mbbl` / `spr_draw_week_jul17_mbbl`) | [3.0, 5.1], central 4.05 | **[0.718, 2.818], central 1.768** | BUILD |
| **(c) Accelerated** — the crisis-to-date single-week high (6.2 Mbbl/week, per `spr_current_pace`'s own disclosed 3.0–6.2 Mbbl/week range) | 6.2 | **3.918** | BUILD |

**All three rows are POLICY INPUTS, NOT PREDICTED.** No path is registered as
"the" forecast for commercial crude — the model does not predict SPR policy
(specs/06 §1b, §6). These rows exist so that, once Wednesday's actual SPR
change is known, the commercial-crude print can be read against the *matching*
row without re-deriving the arithmetic after the fact.

---

## Step 4 — Structural claim (the falsifiable content beyond the point estimate)

> **Commercial crude builds only if the SPR draw exceeds the total-crude draw;
> absent SPR support, the commercial balance is in deficit at current run rates.**

This follows directly from Step 2a/3's arithmetic (`delta_C = net_flow +
SPR_draw`, with `net_flow` negative at -2.282 Mbbl): commercial crude can only
show a **build** this week if the SPR draw exceeds 2.282 Mbbl. **Gradeable
weekly, independent of the point-estimate band**: after Wednesday's release,
check whether the sign of the actual commercial-crude change matches this
claim given the actual (not assumed) SPR draw for the week — a commercial
BUILD with an SPR draw *below* 2.282 Mbbl would falsify the claim; a
commercial DRAW with an SPR draw *above* 2.282 Mbbl would falsify it in the
other direction. Both are cleaner falsification tests than grading the point
estimate alone, because they test the underlying accounting relationship, not
just this week's specific numbers.

---

## Pre-declared contaminants

1. **Export persistence may break.** Crude exports are a persistence forecast
   (`us_crude_exports_weekly`, band [2.5, 5.5] mb/d) carried forward after the
   original price-responsive export-pull channel was falsified by Jul-2026 data
   (exports fell as the price signal rose — domestic refiners at record
   utilization outbid exporters for the marginal barrel). The Jul 23-24 Brent
   spike to $97-100 (see `docs/event_ledger.yaml` EV-2026-07-24-02) is exactly
   the kind of price move that could break this persistence assumption — a
   rebound in exports toward the price-responsive direction would push the
   total-crude number toward a deeper draw than registered here.
2. **SPR policy path is unknown.** All three Step-3 rows are scenario inputs,
   not predictions — see Step 3 above. The actual print could fall outside all
   three named paths.
3. **CPC/Kazakhstan disruption may shift import timing.** The CPC Black Sea
   suspension (`docs/event_ledger.yaml` EV-2026-07-23-02, WATCH-only, no param
   change) could show up as an import-timing effect in this US-crude ledger
   before (or instead of) showing up in `P_und` — imports here are a
   persistence forecast (5.8 mb/d) that does not yet reflect any CPC-linked
   disruption.
4. **EIA adjustment-line volatility.** The operational band [0.4071, 0.6416]
   is built from only TWO observed weeks (Step 2b) — a third week could easily
   land outside this range, and the wider prior [-1.0, 1.0] band exists for
   exactly this reason. Treat the operational band as a documented choice for
   THIS registration, not a permanently narrowed uncertainty.
5. **Crude-only scope.** This ledger (`src/us_balance.py`) is crude-only by
   design — product-side moves (gasoline, distillate) are unmodeled here and
   could diverge materially from the crude-side picture, particularly given
   record refinery utilization (~96%, `wpsr_refinery_utilization_pct`).

---

## Honesty note

**This is an accounting/persistence forecast, not a model-edge forecast.** Every
input above is a straight carry-forward of the most recent observed week's EIA
print (or, for the adjustment term, an average of two such weeks) — there is no
mechanism here that predicts a CHANGE from last week's levels. Its value is
(1) starting the graded weekly cadence specs/06 §5 calls for, and (2) testing
the structural claim (Step 4), which is genuinely falsifiable and not just a
restatement of the arithmetic. Later model-driven refinements — a channel that
actually forecasts export or import movement, rather than assuming persistence
— will be graded **against this registration as the baseline**, not compared
to some other standard; if a future mechanism cannot beat this persistence
forecast, it has not earned its complexity.

---

## Registration seal

```
Registered:  2026-07-25
Before:      July 29 2026 WPSR release (week ending July 24 2026), 10:30am ET [NOT YET READ]
Deadline:    2026-07-28 (per task instruction; actual registration lands 3 days earlier)
Parameters:  FROZEN — no params.yaml changes between this commit and grading
Grading:     predictions/2026-07-29-wpsr-grade.md (written AFTER the release — NOT created here)
```

*This file is never edited after the commit below. Any post-registration
updates, corrections, or new information go to the separate grading file —
never a rewrite of the numbers above.*
