---
amendment_id: WPSR-2026-07-24-AMEND-1
amends: predictions/2026-07-28-wpsr-registration.md
amends_commit: f19a91c
week_ending: 2026-07-24
release_date: 2026-07-29
registered: 2026-07-26
deadline: 2026-07-27
immutable: true
no_new_data: true
grading_file: predictions/2026-07-29-wpsr-grade.md   # NOT YET CREATED
primary_metric:
  name: total_us_crude_stock_change_mbbl
  central: -2.282   # UNCHANGED from the original registration
  original_band: [-21.650, 6.591]
  amended_band: [-11.850, 5.891]
  operative_band_for_grading: amended
  combination_method: linear_corner   # retained; quadrature considered and rejected — see Step 3
grading_rule_on_straddle: "If the actual print falls outside the amended band but inside the original band, grade against the AMENDED band (MISS/DIRECTIONAL-HIT as applicable) and separately NOTE that the original band would have recorded a HIT. Pre-declared here, before any data."
---

# Amendment to WPSR Registration — Week Ending 2026-07-24

**Registered: 2026-07-26 | BEFORE the 2026-07-29 WPSR release. No new WPSR
data exists as of this amendment — see Step 0.**
**This file is immutable once committed, exactly like the original. The
original registration (`predictions/2026-07-28-wpsr-registration.md`, commit
`f19a91c`) is NOT edited by this amendment — it is preserved byte-identical.
This file is a dated ADDITION, per specs/06 §5 rule 3 ("Registrations are
never edited... a correction is a dated addition, never a rewrite").**

---

## Step 0 — This is a methodology correction, not a re-forecast

**No new WPSR data exists as of 2026-07-26.** The week-ending-2026-07-24
release is still three days out (2026-07-29). Nothing below uses any
observation unavailable to the original 2026-07-25 registration — this
amendment corrects how the *original* evidence was turned into a band, not
what the band should say in light of new information. If new WPSR data had
landed between the original registration and this amendment, that would be a
DIFFERENT kind of document (a re-forecast) and would need to be labeled as
such; it is not what happened here.

---

## Step 1 — Stated reason: a level-vs-change treatment inconsistency

The original registration's band decomposition (Step 2b of the original file)
treated its five contributors inconsistently:

- **`eia_adjustment_term`** used an **operational band built from observed
  WEEK-OVER-WEEK CHANGE evidence** — the two derived weekly residuals
  (0.6416, 0.4071) — appropriate for a one-week persistence forecast, where
  what matters is how much the quantity can plausibly MOVE in a single week.
- **`us_crude_exports_weekly`**, by contrast, used its **LEVEL band [2.5,
  5.5] mb/d** — the plausible range of exports' absolute level across the
  whole crisis-to-date period — as if it were a one-week change band.

**These are different quantities.** A level band answers "what range has this
series occupied over the crisis so far"; a one-week persistence forecast
needs "how much could this series move between last week and next week."
Using the level band overstates the second by conflating it with the first —
exports' level band is 3.0 mb/d wide because exports have genuinely ranged
from ~2.5 to ~5.5 mb/d across MONTHS of the crisis, not because a single week
could plausibly swing that far.

**Consequence:** the original registered band, `[-21.650, +6.591]` Mbbl, is
**not falsifiable on the draw side** — see Step 4's falsifiability check
below for the concrete demonstration. A band that wide, built by letting one
contributor swing across its entire multi-month level range in a single
week, ends up wide enough that almost any realistic single-week print lands
inside it — which is the practical symptom of the level-vs-change error, not
a coincidence.

---

## Step 2 — Amended contributor: `us_crude_exports_wow_volatility_mbd`

New param, added to `params/params.yaml` with full required metadata:

| Field | Value |
|---|---|
| `value` (central) | 0.0 mb/d (no directional assumption on the coming week's WoW move) |
| `band` | [-0.75, 0.75] mb/d |
| `confidence` | low |
| `observability` | estimated |
| `market_priced` | priced |

**Evidence behind the band** (two data points, both already on record):
1. **EIA-reported realized WoW change**, week ending 2026-07-10 → week ending
   2026-07-17: exports fell **0.368 mb/d** (the same 368 kb/d WoW decline
   already cited in `us_crude_exports_weekly_prior`'s own source field).
2. **Macquarie's pre-release model** forecast +0.1 mb/d WoW for the same
   week and **missed by ~0.47 mb/d** (`|-0.368 - 0.1| = 0.468`) once the
   actual print landed.

Half-width 0.75 mb/d is chosen to comfortably bound both observed magnitudes
(0.368, 0.468) with headroom, given only two observations exist — the same
"operational band from thin evidence, disclosed as such" treatment already
applied to `eia_adjustment_term`. `us_crude_exports_weekly`'s own value (3.35
mb/d) and level band ([2.5, 5.5]) are **unchanged** — they remain the correct
anchor for the point estimate itself; only the *band-construction* use of
exports is amended.

---

## Step 3 — Recomputed band, and the linear-vs-quadrature question

**Point estimate is UNCHANGED at -2.282 Mbbl.** Only the uncertainty
statement (the band) is being corrected — this is not a re-forecast of the
central value.

### Recomputed joint band (linear corner, exports now via the volatility band around its unchanged central 3.35 mb/d)

```
max (build): production 14.0 + imports 5.8 − exports (3.35−0.75=2.60) − refinery 17.0 + adjustment 0.6416
           = 0.8416 mb/d × 7 = +5.891 Mbbl
min (draw):  production 13.5 + imports 5.7 − exports (3.35+0.75=4.10) − refinery 17.2 + adjustment 0.4071
           = -1.6929 mb/d × 7 = -11.850 Mbbl
```

**AMENDED BAND: [-11.850, +5.891] Mbbl** — all four other contributors
(production, imports, refinery, adjustment) are carried forward from the
original registration UNCHANGED; only exports' contribution is corrected.

### Linear (worst-case corner) vs. quadrature (root-sum-square)

The original registration combined contributor bands **linearly** — every
contributor simultaneously at its own extreme, the widest defensible bound.
An alternative is **quadrature**: combine each contributor's deviation from
central as `sqrt(sum of squares)`, appropriate if the five contributors'
week-to-week errors are independent and roughly normally distributed.

Computed for comparison (build-direction / draw-direction deviations from
the -2.282 Mbbl central, mb/d before the ×7 weekly conversion):

| Method | Build-side half-width (mb/d) | Draw-side half-width (mb/d) | Weekly band (Mbbl) |
|---|---|---|---|
| **Linear (corner)** | 1.1676 | 1.3669 | **[-11.850, +5.891]** |
| Quadrature (RSS) | 0.7914 | 0.8284 | [-8.081, +3.258] (for reference only) |

**Recommendation: retain LINEAR for the operative band.** This is a
consistency choice, not a claim that quadrature is wrong in principle —
quadrature would require an independence assumption across the five
contributors (production, imports, exports, refinery, adjustment) that this
project has no evidence for one way or the other; asserting independence
without evidence to get a narrower band would trade a stated conservatism for
an unstated, unvalidated assumption. Linear corner-summing is also the
convention already used throughout this project's band construction
(`params.yaml`'s additive-band philosophy, and the original registration
itself) — retaining it keeps this amendment a correction of the LEVEL-VS-
CHANGE error specifically, not a second, simultaneous methodology change.
**Explicitly noted: this makes the amended band more conservative (wider)
than a quadrature treatment would — [-11.850, +5.891] vs. [-8.081, +3.258].**
The quadrature figures are reported above for transparency, not adopted.

---

## Step 4 — Both bands, side by side

| | Original (registered 2026-07-25, commit `f19a91c`) | Amended (this file, operative for grading) |
|---|---|---|
| Central | -2.282 Mbbl | -2.282 Mbbl (**unchanged**) |
| Band | **[-21.650, +6.591] Mbbl** | **[-11.850, +5.891] Mbbl** |
| Band width | 28.241 Mbbl | 17.741 Mbbl |
| Exports treatment | Level band [2.5, 5.5] mb/d | WoW volatility band [2.60, 4.10] mb/d (central 3.35 ± 0.75) |
| Status | **Preserved, never edited** — stands as the historical record of what was originally registered | **Operative for grading** — this is the band the release is graded against |

### Falsifiability check — what print would break each band

- **Original band `[-21.650, +6.591]`:** broken only by a total-crude BUILD
  exceeding +6.591 Mbbl, or a DRAW exceeding 21.650 Mbbl, in a single week.
  Neither has been observed at any point in the crisis-to-date weekly data —
  the largest single-contributor weekly swings on record are sub-1-Mbbl/day
  (production ±0.3, imports ±0.1, refinery ±0.2, adjustment ±0.23 mb/d,
  exports' *realized* WoW move of 0.368 mb/d). A band this wide is
  **effectively unfalsifiable on the draw side** in practice: almost any
  plausible single-week total-crude draw, including a genuinely large one
  (e.g. 10-15 Mbbl), lands comfortably inside it.
- **Amended band `[-11.850, +5.891]`:** broken by a total-crude BUILD
  exceeding +5.891 Mbbl, or a DRAW exceeding 11.850 Mbbl. This is still a
  generous band (17.7 Mbbl wide), but it now excludes a genuinely large
  single-week move — e.g. a 13-15 Mbbl draw (which the original band would
  have absorbed without comment) would **fall outside the amended band** and
  register as a DIRECTIONAL HIT (correct sign, band exceeded) rather than a
  silent HIT. This is the concrete sense in which the amendment restores
  falsifiability: the band can now actually be wrong about magnitude, not
  just about direction.

### Pre-declared straddle rule (before any data)

**If the actual print falls outside the amended band but inside the original
band, the grade is recorded against the AMENDED band** (HIT / DIRECTIONAL HIT
/ MISS per the amended edges), **and the original band's more permissive
verdict is separately noted** in the grading file for transparency — e.g. "MISS
against the amended band; would have graded HIT against the original band."
This rule is declared now, before the release, precisely so it cannot be
chosen after seeing which band is more favorable to the actual print.

---

## Step 5 — Grading criteria (amended, operative)

| Grade | Criterion |
|---|---|
| **HIT** | Actual total-crude change in **[-11.850, +5.891] Mbbl** |
| **DIRECTIONAL HIT** | Actual is a DRAW (matches the central prediction's sign) but magnitude exceeds 11.850 Mbbl |
| **MISS** | Actual is a BUILD exceeding +5.891 Mbbl |

All other content of the original registration — the persistence inputs
(Step 1), the three SPR-conditional commercial-crude paths (Step 3 of the
original, all still policy inputs / not predicted), the structural claim
(Step 4 of the original), and the five pre-declared contaminants — is
**unchanged and still in force**. This amendment touches ONLY the primary
metric's band construction.

---

## Amendment seal

```
Amends:      predictions/2026-07-28-wpsr-registration.md (commit f19a91c, registered 2026-07-25)
Amendment registered: 2026-07-26
Before:      July 29 2026 WPSR release (week ending July 24 2026) [NOT YET READ]
             July 28 2026 API print [NOT YET READ]
Deadline:    2026-07-27 (per task instruction)
No new data: confirmed — see Step 0
Parameters:  us_crude_exports_wow_volatility_mbd ADDED to params.yaml (full metadata);
             no existing param VALUES changed
Grading:     predictions/2026-07-29-wpsr-grade.md (written AFTER the release — NOT created here);
             grades against the AMENDED band per Step 4/5, original noted per the straddle rule
```

*This file is never edited after the commit below, exactly like the
original it amends. A further correction would be yet another new, separately
dated file — never a rewrite of this one or the original.*
