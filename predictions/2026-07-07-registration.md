# Pre-Registration: WPSR wk-ending Jul 3 & July STEO Comparison Ledger
**Registered: 2026-07-07 | BEFORE reading July 7 STEO or July 8 WPSR**
**This file is immutable once committed. Grading goes in a separate file.**

---

## PREDICTION 1: EIA WPSR — US Commercial Crude Stock Change, Week Ending July 3, 2026
*(Released Wednesday July 8, 2026, ~10:30am ET)*

### Step 1 — Model's global OECD-commercial net draw for the WPSR window

**Model configuration:** EIA STEO price path · unified supply ledger (China reserve
exhaustion + IEA committed-stock depletion, both active) · `include_hidden_supply=True`
· day 0 = Feb 25, 2026

**Day-to-date mapping:**
- Day 122 = Jun 27 | Day 123 = Jun 28 | Day 124 = Jun 29 | Day 125 = Jun 30
- Day 126 = Jul 1  | Day 127 = Jul 2  | Day 128 = Jul 3

| Day | Date   | G_resid (mb/d) | Buffer B (Mbbl) |
|-----|--------|----------------|-----------------|
| 122 | Jun 27 | 6.586          | 1,257.5         |
| 123 | Jun 28 | 6.586          | 1,254.8         |
| 124 | Jun 29 | 6.586          | 1,252.2         |
| 125 | Jun 30 | 6.585          | 1,249.5         |
| 126 | Jul 1  | 6.585          | 1,246.9         |
| 127 | Jul 2  | 6.585          | 1,244.2         |
| 128 | Jul 3  | 6.585          | 1,241.7         |

**7-day average G_resid: 6.586 mb/d**
**Weekly OECD-commercial draw (model): 6.586 × 7 = 46.10 Mbbl**

*Context: Day 125 = Jun 30 = final day of Q2; day 126 = Jul 1 = Q3 start. Gulf production
recovery onset is day 125 (no meaningful supply increase yet visible in this window).
IEA committed stock still flowing at full 1.8 mb/d rate (taper onset: day ~188).
China reserves still flowing at ~1.6 mb/d (exhaustion: ~day 249). Hence G_resid is
flat at late-Q2 levels — the week ending Jul 3 is still fully in the crisis draw regime.*

---

### Step 2 — US scaling: empirical derivation

**Calibration data point:**
EIA WPSR week ending Jun 12, 2026: US commercial crude stocks drew **~8.3 Mbbl**
(Source: commodity-board.com CMB News ~Jun 12 2026: "inventories still falling [8.3 Mbbl
weekly draw], stocks 6% below 5-yr average" — cited in params.yaml observability note
for futures_anchor_price_2. Caveat: this figure may be US commercial petroleum broadly,
not crude-only; noting as risk.)

Model OECD-commercial draw for the same week (~days 101-107, late Q2):
Q2 average = 6.576 mb/d → 6.576 × 7 = **46.0 Mbbl/week**

**Derived US share:** 8.3 / 46.0 = **~18.0%**

**Why this share may be unstable:**
- US is a net crude EXPORTER (~4 mb/d net exports per June STEO); its commercial crude
  stocks reflect DOMESTIC production minus exports plus imports, NOT proportional global draw
- US strategic reserve transfers to/from commercial (SPR-to-commercial swaps) can swing
  the WPSR by ±5 Mbbl in a single week independent of market draw
- Export timing: if a large tanker loaded at the end of the week, crude export volumes
  shift between WPSR reporting windows
- The US is structurally less exposed to Hormuz disruption than Asian/European importers;
  its share of the crisis draw is LOW (~18%) and more volatile than inland importers
- This calibration uses ONE data point; confidence interval on the share is wide (±8 pp)

---

### Step 3 — Registered Prediction

**Derivation:**
```
Model OECD-commercial weekly draw:    46.10 Mbbl
× US empirical share:                 × 18.0%
= US commercial crude central draw:   8.30 Mbbl (round to 8 Mbbl)

Band construction:
  Lower: 46.10 × 0.10 (share −8 pp) = 4.6 → ~4 Mbbl (round down for holiday noise)
  Upper: 46.10 × 0.26 (share +8 pp) = 12.0 → ~12 Mbbl (round up)
  Final band: [3, 13] Mbbl draw
```

**REGISTERED PREDICTION:**

| | Value |
|---|---|
| **Direction** | **DRAW** (US commercial crude declines) |
| **Central estimate** | **8 Mbbl draw** |
| **Registered band** | **[3, 13] Mbbl draw** |

**Pre-registered grading criteria (assessed after WPSR release):**

| Grade | Criterion |
|---|---|
| **HIT** | Actual in [3, 13] Mbbl draw range |
| **DIRECTIONAL HIT** | Draw (not a build), but magnitude outside band |
| **MISS** | Actual shows a BUILD (crude stocks increase) |

**Known contaminants that could invalidate single-week grade:**
1. **July 4 holiday effects:** July 4, 2026 falls on Saturday (outside the Jul 3 week-end),
   but holiday gasoline demand surge may start Thu Jul 3 — products draw, limited crude impact
2. **SPR-to-commercial transfers:** Any SPR release directed to commercial storage inflates
   apparent commercial "stock increase" without market draw — would produce a false MISS
3. **Tanker arrival timing:** A supertanker docking on Jul 4 vs Jul 3 shifts 2 Mbbl between
   reporting weeks — pure noise, not market signal
4. **Kpler tracking vs EIA adjustment:** EIA uses adjustment factors in weeks with import
   timing mismatches; final figures can be revised +/-3 Mbbl from the initial print
5. **API vs EIA:** The API industry report (Tuesday Jul 7, evening) will give a preliminary
   signal — if this pre-registration is read after 6pm ET Tuesday Jul 7, it is STALE

**Stated upfront: a one-week grade on a single WPSR observation is inherently noisy.
A DIRECTIONAL HIT (correct sign) is the primary validation signal; the band grade is
secondary. Model validity should be judged over multiple WPSR observations, not one.**

---

## PREDICTION 2: July 2026 STEO Comparison Ledger
*(Released Monday July 7, 2026)*

### Frozen model values (EIA STEO mode, unified ledger, as of 2026-07-07 commit)

| Quantity | **Model value (frozen)** | June STEO target | Relationship |
|---|---|---|---|
| Q2 net draw (mb/d) | **6.58** | 6.3 | Model ~4% above; consistent |
| Q3 net draw (mb/d) | **5.35** | **7.6** | **STANDING DISAGREEMENT — direction opposite** |
| Q4 net draw (mb/d) | **1.22** | ~3-4 (EIA implied decay) | Model easing faster in early Q4, second acceleration from exhaustions |
| Buffer trough (Mbbl) | **1,001 @ day 312 (~Nov 8)** | 1,300–1,400 @ Dec | Model ~285-400 Mbbl below EIA |
| Buffer at year-end (Mbbl) | **1,031** | ~1,300+ | Model undershoots |
| Brent Jun/Jul ($/bbl) | **$105** (model P_mkt input) | $105 | Identical (by construction — model uses STEO as input) |
| Brent 4Q26 ($/bbl) | **$89** (model P_mkt input) | $89 | Identical (by construction) |
| Brent 2027 ($/bbl) | **$79** (model P_mkt input) | $79 | Identical (by construction) |
| OECD days of cover at trough | **~35 days** (1,001 Mbbl ÷ ~28 mb/d OECD throughput) | 50 days by Dec | Model 15 days lower |

*Note: Brent entries are IDENTICAL by construction — the EIA STEO price path IS the model's P_mkt input in eia_steo mode. No model-vs-EIA comparison is possible on price; the comparison is purely on quantities (draws, trough).*

---

### Q3 Standing Directional Disagreement — explicit logging

**June STEO said:** Q3 draw = **7.6 mb/d** (ACCELERATING vs Q2 6.3 mb/d, +1.3 mb/d QoQ)
**Model says:** Q3 draw = **5.35 mb/d** (EASING vs Q2 6.58 mb/d, −1.23 mb/d QoQ)

This is a **sign-level disagreement on the Q2→Q3 direction**, not just a magnitude gap.

**Why the model diverges:**
1. Gulf production recovery onset = day 125 (Jul 1 per EIA STEO timeline) → supply
   immediately increases at Q3 start, reducing G_resid
2. EIA STEO price path ($105 Jun/Jul) drives price-elastic demand destruction in Q3,
   further reducing net draw
3. China reserve supply (~1.6 mb/d) still flowing through Q3 (exhaustion ~day 249 = Q4)
4. IEA committed-stock flow (1.8 mb/d) still at partial rate through Q3

**Why EIA may be right and the model wrong:**
- EIA may be incorporating Iran re-escalation or supply disruptions not in the model's
  benign recovery assumption
- Storage saturation forcing additional producer shut-ins (the `SHUTIN_DETERIORATION_MBD`
  param in `src/recovery.py`) may be understated in the model
- Global demand destruction may be smaller than the model's eps_h = 0.015 implies
  (if eps_h is too low, demand stays high, maintaining the draw rate)

**Grading metric for July STEO:** Does July STEO revise Q3 toward the model (< 7.6)
or away (> 7.6)? And does it show Q4 re-tightening consistent with the model's
exhaustion cascade?

---

### EIA quarterly draw REVISION HISTORY — context for grading

The comparison target itself is unstable:

| STEO release | Q2 2026 global draw estimate |
|---|---|
| April 2026 STEO | **5.1 mb/d** |
| May 2026 STEO   | **8.5 mb/d** |
| June 2026 STEO  | **6.3 mb/d** |

**Implication:** a ±2 mb/d revision in a single month is within the EIA's own
revision range. Model disagreements of ~1 mb/d (vs EIA Q3) should be judged against
this ±2 mb/d revision volatility — a "miss" of 1 mb/d is within one month's EIA
self-revision. The model's Q2 (6.58 vs EIA 6.3) is well within this noise band.

The model's Q3 disagreement (+2.25 mb/d = model EASINGs, EIA ACCELERATing) IS
larger than the historical revision noise and represents a genuine structural divergence.

---

### Q4 profile — what to look for in July STEO

**Model predicts:** Q4 G_resid = 1.22 mb/d with a SECOND ACCELERATION structure:
- Early Q4 (Oct): IEA taper begins reducing hidden supply (taper onset day 188 = ~Jul 8)
- Mid Q4 (~day 249 = ~Nov 2): China reserve supply exhausts, −1.6 mb/d supply step-down
- Late Q4 (~day 312 = Nov 8): buffer trough
- The model's Q4 average (1.22 mb/d) is LOW because EIA STEO price/recovery path implies
  robust Q4 supply recovery offsetting the exhaustion effects

**What July STEO would confirm/deny:**
- Does July STEO show ANY Q4 re-tightening vs Q3 (consistent with exhaustion cascade),
  or smooth monotonic easing from Q2→Q3→Q4?
- Does July STEO revise the December days-of-cover downward from 50 days?
- Does July STEO show a Q3 revision TOWARD the model's 5.35 (i.e., less aggressive Q3
  acceleration than the June 7.6)?

---

### Operational note on model vs STEO scope

The model tracks **OECD commercial inventory** only. EIA STEO "global inventory draw"
includes strategic reserves and non-OECD commercial. The comparison is approximate:
model G_resid ≈ EIA Q2 "6.3 mb/d" only after adding `out_of_model_supply = 4.7 mb/d`
(which includes IEA strategic releases, US export surge residual, non-Gulf OPEC, dark
fleet). The model's commercial trough (1,001 Mbbl) is lower than the EIA's implied
OECD-commercial trough because the model does NOT include the ~285 Mbbl of additional
supply the EIA implicitly assumes is filling the commercial buffer (the documented
structural gap — see MODEL_CARD).

---

## Registration seal

```
Registered: 2026-07-07
Before:     July 7 STEO (released Mon Jul 7 2026) [NOT YET READ]
            July 8 WPSR (released Wed Jul 8 2026) [NOT YET READ]
Parameters: FROZEN — no params.yaml changes between this commit and grading
Grading:    predictions/2026-07-07-grades.md (written AFTER both releases)
```

*This file is never edited after the commit below. Any post-registration updates go
to the separate grading file.*
