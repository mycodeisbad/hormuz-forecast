# Pre-Reg Grades: July 7 STEO + July 8 WPSR (STEO portion)
**Registration:** commit `3068f8d` (2026-07-07T09:30-05:00)
**Grading date:** 2026-07-07 (STEO) / 2026-07-08 (WPSR, pending)
**This file is append-only. The registration file is never edited.**

---

## STEO GRADES (July 7, 2026 release)

### 1. Q3 draw direction — **WIN (directional hit; magnitude miss)**

| | Registered prediction | Actual (July STEO) | Grade |
|---|---|---|---|
| Q3 draw direction | EASING (model 5.35 < Q2 6.58) | EASING (2.2 mb/d) | **WIN** |
| Q3 draw magnitude | 5.35 mb/d | 2.2 mb/d | **MAGNITUDE MISS** (+3.15 too high) |
| Registered ask "does Q3 revise < 7.6?" | YES | 2.2 << 7.6 | **WIN** |

**Interpretation:** The registered directional call was correct. The EIA revised Q3 from
7.6 mb/d (June, ACCELERATING) all the way to 2.2 mb/d (July, EASING), surpassing the
model's 5.35 mb/d estimate. The model correctly called the direction of Q2→Q3 change
but overstated the draw rate by 3.15 mb/d. See backlog hypothesis in vintage fork for
the leading structural explanation.

---

### 2. Q2 anchor revision — **WITHIN REGISTERED NOISE BAND**

| | Pre-reg ledger value | June STEO | July STEO |
|---|---|---|---|
| Q2 global draw (mb/d) | Model 6.58 registered | 6.3 | **5.1** |

Revision: June 6.3 → July 5.1 = **−1.2 mb/d** (one-month revision).
Registration pre-stated ±2 mb/d EIA revision noise. The 6.58 (model) vs 5.1 (July) 
gap = 1.48 mb/d sits at the outer edge of the ±2 mb/d noise band.

**EIA Q2 revision history (registered pre-release):**

| STEO vintage | Q2 2026 draw estimate |
|---|---|
| April 2026 | 5.1 mb/d |
| May 2026 | 8.5 mb/d |
| June 2026 | 6.3 mb/d |
| **July 2026** | **5.1 mb/d** |

Vintage series: 5.1 → 8.5 → 6.3 → **5.1** (back to the April estimate after a
±3.4 mb/d round-trip). The ~1.5 mb/d residual between model (6.58) and July STEO (5.1)
is approximately equal to the US export surge term (1.5 mb/d) we reclassified to P_und.
This suggests the reclassification may have been premature — the EIA's lower Q2 figure
implies more supply was flowing than P_und alone, not less. See vintage fork item 6.

---

### 3. Q4 posture — **POSTURE FLIP; NEW STANDING DISAGREEMENT**

| | June STEO | Model (registered) | July STEO |
|---|---|---|---|
| Q4 draw (mb/d) | ~3–4 draw (implied) | 1.22 draw | **+2.7 BUILD** |
| Model posture vs EIA | EASIER than EIA | — | **TIGHTER than EIA** |

The EIA leapfrogged from "more severe than model" to "more sanguine than model" in one
month WITHOUT any model parameter change. The model did not move; the EIA crossed it.

**June posture:** Model Q4 1.22 draw was **sanguine** relative to EIA Q4 3-4 draw
(model predicted less severe Q4 tightening than EIA).

**July posture:** Model Q4 1.22 draw is now **tight** relative to EIA Q4 +2.7 build
(model predicts a draw when EIA now forecasts surplus/restocking). Net swing: ~3.9 mb/d.

**EIA's mechanism for Q4 build** (quoted July STEO):
*"restocking strategic and commercial reserves will attenuate this decline in price"*
This is a SHARED mechanism (model has China ~day 249 + IEA ~day 323 restocking demand)
but OPPOSITE weighting (EIA weights restocking supply surge higher; model weights
exhaustion-driven draw higher).

**New standing Q4 disagreement — pre-registered grading criteria (as of 2026-07-07):**

| Outcome | Criterion | Grading date |
|---|---|---|
| **Model WIN** | Q4 2026 actual shows a DRAW ≥ 0 (inventories decline or flat) | Jan 12, 2027 EIA STEO (first Q4 actuals) |
| **EIA WIN** | Q4 2026 actual shows a BUILD (inventories increase) | Jan 12, 2027 EIA STEO |
| **DRAW call partial** | Q4 draws 0–1.22 mb/d (model directionally right, magnitude uncertain) | Jan 12, 2027 EIA STEO |

**Model mechanism driving Q4 draw (frozen):**
- China reserve exhaustion: ~day 249 (~Nov 2, 2026) removes 1.6 mb/d supply
- IEA committed-stock taper begins: day 188; practical exhaustion ~day 323 (~Nov 28)
- Net Q4 acceleration vs perpetual-supply baseline: +2.59 mb/d

**Key test date:** If EIA Aug/Sep 2026 STEO shows Q4 re-tightening beginning around
Oct-Nov 2026 (days 218-249), that would be consistent with the model's cascade
structure. If Q4 stays in build or eases further, model is wrong on mechanism.

---

### 4. Days-of-cover — **REVISED UPWARD (registered ask: "does it revise downward?") — NO**

Registered question: "does December OECD days-of-cover revise downward from June's 50 days?"

July STEO projects Q4 as a **+2.7 mb/d BUILD**. If inventories are building throughout
Q4, December OECD commercial stocks will be HIGHER than the crisis trough, implying
MORE days of cover than June's 50-day warning level — the registered question answer
is **NO: days-of-cover revised upward**.

*Note: the exact July STEO days-of-cover figure was not available at time of writing;
this grade is inferred from the Q4 build narrative. To be confirmed against the July
STEO PDF full data tables.*

**Implication:** The June "lowest since 2003" language and 50-day floor warning has
been walked back. The July STEO is no longer a crisis-shortage narrative; it's a
price-driven normalization + restocking narrative.

---

### 5. "The EIA crossed us" — explicit note

Between June and July STEO releases, with **zero model parameter changes**:

| Quarter | vs June EIA | vs July EIA |
|---|---|---|
| Q3 | Model SANGUINE (5.35 vs EIA 7.6 ACCELERATING) | Model TIGHT (5.35 vs EIA 2.2 EASING) |
| Q4 | Model SANGUINE (1.22 vs EIA 3-4 draw) | Model TIGHT (1.22 draw vs EIA +2.7 BUILD) |

The model's position did not change. The EIA's position moved ~5.4 mb/d in Q3
and ~5.7 mb/d in Q4 in a single month. The model now sits on the tight side of every
EIA quarterly estimate after being on the sanguine side of all of them last month.

**This is not an indictment of either view** — it documents the revision volatility
and its implication: single-vintage comparisons are unreliable; the true test is
how the actual Q3/Q4 data prints resolve.

---

## WPSR GRADE (July 8, 2026 release)

*Full grade and contaminant analysis: `predictions/2026-07-08-wpsr-grade.md`.*

Registered prediction: **8 Mbbl draw, band [3, 13] Mbbl** (US commercial crude,
week ending July 3, 2026).

| Field | Value |
|---|---|
| Actual WPSR print — commercial crude (WCESTUS1, excl. SPR) | **+3.0 Mbbl BUILD** (408,359 → 411,357 thousand barrels) |
| Actual WPSR — total crude (WCRSTUS1, incl. SPR) | **−3.2 Mbbl DRAW** (734,014 → 730,846 thousand barrels) |
| Implied SPR change | **−6.2 Mbbl** (SPR drew down; release went to commercial) |
| Grade | **MISS** (commercial shows a BUILD; registered criterion for MISS = "actual shows a BUILD") |
| Contaminant status | **TRIGGERED** — SPR-to-commercial transfer (pre-declared registered risk) |

**Pre-print context note (recorded before release):** Jun 26 realized draw was ~1.3 Mbbl
(preliminary), decelerating sharply from the 8.3 Mbbl mid-June anchor used in calibration.
Band-miss risk flagged in advance before Jul 3 release.

**Interpretation:** The MISS is the pre-declared SPR contaminant, not a global draw failure.
Total crude (incl. SPR) drew −3.2 Mbbl, consistent with ongoing OECD commercial draw
dynamics. The commercial-only BUILD (+3.0) reflects SPR release (~6.2 Mbbl) partially
routed to commercial storage — converting a likely ~3 Mbbl market-driven draw into a
reported +3 Mbbl build. The US-share instability (±8pp, registered pre-condition)
materialized. The model's global draw mechanism continues to operate. See full analysis
in `predictions/2026-07-08-wpsr-grade.md`.
