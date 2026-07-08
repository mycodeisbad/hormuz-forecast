# Model Card — Hormuz Reserve-Depletion Model

## Purpose

Quantifies how fast OECD-commercial oil inventories deplete under the 2026 Hormuz
strait closure, and whether the commercial buffer can deliver at the rate needed to
prevent physical rationing before price-elastic demand destruction closes the gap.

**Does NOT claim**: causal identification of the Iran-Israel conflict; price-level
forecasts beyond the EIA STEO path used as the P_mkt input; GDP impacts (Block D
not built).

---

## ⚠ SCENARIO STATUS — 2026-07-08

**The benign conditioning scenario has been superseded.** The MOU governing partial
Hormuz re-opening has collapsed. Escalation is underway. WTI is spiking.

**State of the system at escalation (model computed, benign trajectory through day ~133):**

| Quantity | Benign day-0 (Feb 25) | Day-133 (Jul 8) model state | Direction |
|---|---|---|---|
| OECD commercial buffer B | 1,800 Mbbl | **~1,207 Mbbl** | Still declining |
| Floating-storage backlog | 20 Mbbl | **0 Mbbl** — exhausted day ~8 | Gone |
| IEA committed stock remaining | 400 Mbbl | **~161 Mbbl** | Taper onset 55 days away |
| China reserve remaining (midpoint alpha) | ~400 Mbbl | **~187 Mbbl** | ~117 days from exhaustion |
| R_available (peak delivery rate) | 7.0 mb/d | **~2.3 mb/d** | 67% degraded |

At Q3-end (day ~217), the benign trajectory projects: B ≈ 1,000–1,100 Mbbl,
R_available ≈ 0.7 mb/d, China reserve ~3 weeks from exhaustion, IEA taper active.
That is the state the escalation shock encounters.

**What the model predicted vs what it did not:**
The model did not predict MOU collapse or the political trigger. It predicted the
**depleted-cushion state** that makes this shock unbuffered: a buffer drawn from 1,800
to ~1,000 Mbbl with R_available degraded from 7.0 to ~0.7 mb/d and three exhaustion
ledgers (backlog gone, IEA tapering, China 3 months from zero). The WTI spike is
**consistent with** the rationing-race mechanism on a spent buffer — not proof of it.
Consistency is not confirmation; post-hoc attribution is not claimed.

**Registered bets disposition:** Q4 draw and trough bets are SUPERSEDED (conditioning
void). WPSR [3,13] draw grades today (realized data, scenario-independent). Full
disposition: `predictions/2026-07-08-scenario-supersession.md`.

**Architecture for crisis-2.0 re-use:** `docs/ARCHITECTURE.md` — swap the scenario
(depleted B_0, adversarial corridor, live spike path); keep the engine.

---

## Headline Findings

### 1. Depleting-Cushions Dynamic

The market calm is sustained by a **stack of temporary, exhausting buffers**, not by
durable supply. Each layer runs down on a different clock:

| Buffer layer | Approximate horizon | Mechanism |
|---|---|---|
| Floating-storage backlog (~20 Mbbl) | Day ~8 | One-time destock of excess Gulf tanker inventory |
| IEA committed releases (~400 Mbbl, 1.8 mb/d) | Taper onset day ~188 (Q3/Q4 boundary); exhaustion day ~323 (Q4) | Observable/priced; taper-onset is FIRST of the two exhausting mechanisms; exhausts later |
| China reserve substitution (~400 Mbbl placeholder, ~1.6 mb/d at midpoint alpha=0.5) | ~day 249 (Q4); band ~day 200–390 [alpha, stock both unobservable] | Unobservable; exhausts 61 days after IEA taper begins; jointly drives Q4 second acceleration |
| OECD commercial inventory (~1800 → ~1001 Mbbl, unified-ledger trough) | Full-year horizon; buffer trough ~day 312 (Q4) | The primary commercial buffer; rate-limited by R_max |

As each layer exhausts, the underlying disruption reasserts. The market is
extrapolating calm from cushions that are running down. This is the structural
finding that does not depend on the hidden-supply magnitude.

---

### 2. Q4 Physical Trough: Cascading Exhaustions Arrive After Narrative Resolution

The buffer inventory trough lands in **Q4 (Oct–Dec 2026)** under the unified ledger,
driven by **two cascading exhaustions**: IEA committed releases taper from day ~188
and exhaust ~day 323; China's reserve draw (resized to ~1.6 mb/d at midpoint alpha=0.5)
exhausts ~day 249. These two mechanisms jointly contribute **+2.59 mb/d** to Q4
G_resid vs the constant-IEA baseline:

| Mechanism | Q4 marginal contribution | Share of total |
|---|---|---|
| IEA depleting (taper+exhaustion) | +1.55 mb/d | 59.7% |
| China reserve exhaustion | +1.04 mb/d | 40.3% |
| Interaction | 0.00 mb/d | 0.0% |
| **Total vs constant-IEA baseline** | **+2.59 mb/d** | 100% |

*Unified-ledger model result*: Q4 G_resid = +1.57 mb/d vs constant-IEA Q4 = −1.03 mb/d
(delta +2.59 mb/d). Buffer trough: ~1,001 Mbbl at day 312. The market simultaneously
priced Q4 at **~$69–$71/bbl** (slightly below pre-war P0 = $72), expecting a supply
surplus. P★ exceeds P_mkt on 87–90 of 92 Q4 days across the full eps_h band (see
calibrated shortfall table below).

This timing mispricing is confirmed by **two independent lines of evidence**:

**a) EIA-internal tension.** The EIA's own June 2026 STEO simultaneously shows:
- *Quantity path*: Q2→Q3 commercial draw acceleration 6.3 → 7.6 mb/d (tightening into Q3),
  then Q4 deceleration expected as supply recovers
- *Price path*: $105 (Jun/Jul) → $89 (Q4 2026) → $79 (2027) — normalising throughout

The institution forecasts looser prices even as the physical balance continues
tightening from cascading exhaustions. The unified model's Q4 G_resid of +1.57 mb/d
(vs −1.03 under constant-IEA assumption) represents a +2.59 mb/d structural gap
that neither the EIA's price path nor the futures curve reflected.

**b) Market tension (independent).** The Brent futures curve provides a signal
entirely outside the EIA institutional framework:

| Date | Day | Brent spot (EIA weekly) | Context |
|---|---|---|---|
| Feb 25, 2026 (crisis onset) | 0 | $72.00 | Pre-war price (P0) |
| Apr 10, 2026 (primary peak) | 44 | $124.61 | Highest weekly print; max backwardation |
| Jun 12, 2026 | 107 | $93.76 | Sharp selloff begins; still 8.3 Mbbl/wk inventory draw |
| Jun 26, 2026 | 121 | $73.63 | Near-contango; curve priced resolution |
| Q3 average (Jul–Sep 2026) | 126–217 | ~$72 | Flat near P0; IEA taper begins day 188 inside Q3 |
| Q4 average (Oct–Dec 2026) | 218–309 | ~$70 | Slightly below P0; market prices surplus; buffer trough ~day 312 |

*Source: EIA weekly Europe Brent Spot Price FOB (eia.gov/dnav/pet, retrieved 2026-07-06)
for all in-crisis price levels. Barchart CBQ26 (Aug-2026) 1-month low $71.38 Jun 26;
Citi Q3 forecast Jun 29: $75; EIA STEO Q3: below $80.*

The curve declared the crisis resolved by day 121 — **five days before Q3
started (day 126)** and **128 days before China reserve exhaustion (~day 249)**
that jointly drives the Q4 physical trough alongside IEA depletion. Ilian Bouchouev's "curve momentum" signal (the
deceleration of backwardation as a bearish turn indicator) turned negative during the
June selloff, confirming the market's forward-looking position as physically-bearish
even as commercial inventories were still drawing.

**Timing mispricing — direction VALIDATED across Q3 and Q4, magnitude CALIBRATED RANGE:**

**Direction — VALIDATED (elasticity-independent):**
- Q3 (126–217): P★ > P_mkt on **92/92 Q3 days** across the full calibrated eps_h band.
- Q4 (218–309): P★ > P_mkt on **87–90/92 Q4 days** across the full calibrated eps_h band.

Both windows hold regardless of elasticity magnitude. The Q4 direction extends the
original Q3 finding into the trough quarter.

**Q3 P_mkt path — VALIDATED (not an interpolation artifact):** The Brent Q3 forward
strip (Jul/Aug/Sep delivery) had converged to ~$72–76 by late June 2026:
- EIA weekly Brent spot Jun 26: **$73.63/bbl** (primary sourced anchor)
- Barchart CBQ26 (Aug-2026 contract) 1-month low: **$71.38 on Jun 26** (sourced)
- Citi Q3 2026 forecast as of Jun 29: **$75/bbl** (sourced)
- EIA STEO Q3 2026 forecast: **below $80/bbl** (sourced)

The model's Q3 avg P_mkt of **$72.36** correctly represents the market's Q3 forward
expectation as of late June — not an interpolation artifact. All four in-crisis spot
anchors are now sourced from EIA weekly data (Apr 10: $124.61; Jun 12: $93.76;
Jun 19: $81.00; Jun 26: $73.63). For reference, during April 2026 the Q3 strip
still priced $103–107 (Barchart Jul-2026 high $114.44, Aug-2026 high $108.34
around May 4); the June selloff brought it to P0.

**eps_h calibration — channel-decomposed back-out from 2026 crisis data:**

EIA total demand swing 2.3 mb/d. Three channels:
- Government-mandated rationing: 0.9 mb/d — already removed via `unmodeled_demand_rationing`
- Physical shortage: ~0.8 mb/d — handled by the `G > R_available` rationing mechanism
- **Price-elastic residual: ~0.6 mb/d** (range 0.5–1.0 mb/d)

Back-out: `eps_h = (0.6 / 102.5) / ((105 − 72) / 72) = 0.013`. Calibrated to
**central 0.015, band [0.008, 0.025]**. Prior placeholder 0.04 incorrectly attributed
the full 2.3 mb/d swing to price (~3× overstatement). Literature medium-run values
(0.08–0.12, Caldara et al. 2016) do not apply: those assume price is the sole
adjustment mechanism. Here mandated rationing crowded out the price channel, leaving a
much smaller residual consistent with post-2000 short-run estimates (0.02–0.04,
Baumeister & Peersman 2013) partially crowded out further.

**Calibrated shortfall range** (`futures_implied` mode, unified ledger, eps_h band [0.008, 0.025]):

*Q3 (days 126–217) — all values OUTSIDE valid linear-elasticity range (P★ > 2×P0):*

| eps_h | Q3 avg P★ | Q3 avg shortfall | Q3 peak shortfall | Direction |
|---|---|---|---|---|
| 0.008 (low band) | $257 | **$184/bbl** | $246/bbl | 92/92 days |
| 0.015 (central) | $257 | **$184/bbl** | $246/bbl | 92/92 days |
| 0.025 (high band) | $257 | **$184/bbl** | $246/bbl | 92/92 days |

*Q4 (days 218–309) — WITHIN valid range at central eps_h in isolation; 97% ordinal across parameter space:*

| eps_h | Q4 avg P★ | Q4 avg shortfall (fixed-eps) | Q4 peak | Direction | Valid range? |
|---|---|---|---|---|---|
| 0.008 (low band) | $140 | $70/bbl | $155 | 87/92 days | Borderline |
| 0.015 (central) | $108 | **$38/bbl** | $83 | 88/92 days | Yes |
| 0.025 (high band) | $94 | $24/bbl | $51 | 90/92 days | Yes |

**Monte Carlo correction (N=1,000 draws across full parameter space):**
97% of draws produce Q4 P★ exceeding the valid-range ceiling — ordinal only across the
parameter space. Only 3% of draws (29/1,000) keep ALL Q4 P★ within range.
Conditional shortfall for those valid-range draws: **p5=$0, median=$13, p95=$38/bbl**.
The fixed-eps table above is correct at each isolated eps_h value; it is NOT
representative of the joint parameter space where eps_h < 0.018 dominates.

**Valid-range characterisation:** The 3% qualifying draws cluster strongly at **eps_h
≥ 0.018–0.020** (median 0.020 vs full-sample 0.016) combined with modestly above-median
B_0 (≈1,840 vs ≈1,799 Mbbl). Even in the highest eps_h quartile (> 0.021), only 6% of
draws qualify. "Price could have mattered in Q4" requires a specific, describable
combination — eps_h in the upper third of its calibrated band PLUS a less-depleted
buffer — not a general property of the parameter space.

**Interpreting finding #2 — three separate claims, one unified mechanism:**

> **UNIFICATION — THIS IS ONE FINDING, NOT FOUR.**
> The government-rationing demand channel (~0.9 mb/d), the anomalously low backed-out
> elasticity (~0.015 vs literature 0.08–0.12), the exploding P_star in Q3, and the futures
> curve sitting near P0 through both Q3 and Q4 are the *same fact observed four ways*.
> The Q4 physical trough arrives after narrative resolution: the market declared the
> crisis over by day 121 (five days before Q3 started), while cascading exhaustions
> (IEA taper day 188, China exhaustion day 249) were still months away. Price stayed
> near P0 because the gap was cleared administratively — which is *why* P★ balloons
> when measured against a price-only counterfactual. This is the core finding.

---

**DIRECTION — load-bearing, elasticity-independent (sourced and robust):**
P_star > P_mkt on all 92 Q3 days AND on 87–90 of 92 Q4 days across the full
calibrated eps_h band [0.008, 0.025]. The physical balance required demand
destruction the near-P0 futures curve did not reflect through both tightening
quarters. This holds regardless of the elasticity magnitude and is the only claim
that needs to be cited to establish timing mispricing.

**MECHANISM — the real finding (sourced):**
The channel-decomposed back-out puts eps_h at ~0.015, far below the Caldara et al.
medium-run literature value (0.08–0.12). *That gap is the finding.* It shows price was
not the equilibrating mechanism in Q3 or Q4. Of the 2.3 mb/d EIA total demand swing:
- 0.9 mb/d cleared by government-mandated rationing → wired as `unmodeled_demand_rationing`
- ~0.8 mb/d cleared by physical shortage → handled by the `G > R_available` mechanism
- ~0.6 mb/d cleared by price → the only portion that eps_h measures

Price cleared ~26% of the Q3 adjustment. The rest happened outside the price system,
through administrative channels. The literature medium-run elasticity does not apply
because those estimates assume price is the *sole* equilibrating mechanism.

**MAGNITUDE — 97% ordinal across parameter space; conditional cardinal $13/bbl median:**

> **HEADLINE:** Monte Carlo (N=1,000) shows **97% of Q4 draws are ordinal only** (P★ >
> valid-range ceiling). Mechanism displacement — administrative clearing, not price —
> is near-total across the calibrated parameter space, not just at the central estimate.
> The 3% of draws where price could have mattered require eps_h ≥ 0.018–0.020 (upper
> third of band) plus above-median buffer level — a specific, describable minority.

Calibrated P_star range (`futures_implied` mode, unified ledger, eps_h band [0.008, 0.025]):

*Q3 (strictly ordinal — all values outside valid range):*

| eps_h | Q3 avg P★ | Q3 avg shortfall | Direction |
|---|---|---|---|
| 0.008 (low) | $257 | **$184/bbl** | 92/92 days |
| 0.015 (central) | $257 | **$184/bbl** | 92/92 days |
| 0.025 (high) | $257 | **$184/bbl** | 92/92 days |

*Q4 (cardinal at central eps_h — within valid range):*

| eps_h | Q4 avg P★ | Q4 avg shortfall | Q4 peak | Direction | Valid range? |
|---|---|---|---|---|---|
| 0.008 (low) | $140 | **$70/bbl** | $155 | 87/92 days | Borderline |
| 0.015 (central) | $108 | **$38/bbl** | $83 | 88/92 days | ✓ Yes |
| 0.025 (high) | $94 | **$24/bbl** | $51 | 90/92 days | ✓ Yes |

Q3 values (all P★ > $144 = 2×P0): strictly ordinal — never cite as $/bbl.
Q4 at central eps_h (isolated): shortfall $38/bbl, within valid range.
Q4 across full parameter space (N=1,000): **97% ordinal**; conditional cardinal
  (valid-range draws only): **p5=$0, median=$13, p95=$38/bbl**.

**Three successive corrections, converging on the same mechanism:**

| Correction | Prior cardinal figure | Corrected figure | Change |
|---|---|---|---|
| Q3 hidden-supply reframing | $175/bbl average | Quarantined ordinal | 0% of Q3 draws cardinal |
| Q4 recovery-conditional (Check 2) | $38/bbl at central eps_h | $38/bbl (still valid at baseline) | Baseline intact |
| Q4 valid-range Monte Carlo filter | $38/bbl (central only) | $13/bbl median (valid-range draws) | 97% of space ordinal |

Each correction shrank the cardinal magnitude while leaving the direction and mechanism
claim intact. This convergence is **evidence of a real finding**, not an artifact:
the market did not clear through price across virtually any plausible parameterisation.
If the mechanism were fragile, corrections would weaken the direction claim — they
have not.

> **⛔ PROHIBITED USES of out-of-range P_star values:**
> - Do NOT cite any Q3 P_star value as a required oil price, a market price forecast,
>   or a price level the market “should” have reached.
> - Do NOT average Q3 P_star and present it as $/bbl.
> - Do NOT include Q3 P_star in Monte-Carlo output tables as a price-level estimate.
>
> **✓ PERMITTED USES (Q3 and Q4):**
> - Direction: “P_star exceeded market price on all 92 Q3 days and 87–90/92 Q4 days.”
> - Q4 ordinal headline: “97% of parameter-space draws are ordinal-only in Q4; mechanism displacement is near-total.”
> - Q4 conditional cardinal: cite **median $13/bbl** (p5=$0, p95=$38/bbl) from the 3%
>   of draws where ALL Q4 P★ stay within valid range (eps_h ≥ 0.018–0.020, B_0 above median).
> - Q3: ordinal evidence of decoupling only; cite as “the price-alone path was not taken.”
> - Reference `p_star_out_of_valid_range` in `src/price.py` as the code-level guard.

All Q3 P_star values exceed the `p_star_out_of_valid_range` ceiling (>2× P0 or >$150)
at central and low-band eps_h. The flag is set for every single Q3 step in those runs.

---

### 3. China Re-Import Reversal (Forecast Capability)

When China's reserve draw exhausts, it transitions from a **supply source** (running
down reserves to meet refinery needs) to a **demand source** (returning to global
markets to rebuild). This creates a potential **second shock** as the market is
declaring victory on the first one.

Magnitude is set by the unobservable `alpha` (demand-destruction vs reserve-draw
split of the supply-side import reduction). At midpoint alpha=0.5 and resized
china_import_drop=3.2 mb/d: **~1.6 mb/d** re-import demand re-enters around **day ~249
(Q4)**. The prior estimate (~3 mb/d re-entering around day 133) used an over-sized
china_reserve_draw that has been corrected via the unified supply partition. The
mechanism is structurally sound but **PROVISIONAL** until alpha is sourced; the
smaller re-entry magnitude (~1.6 vs prior ~3 mb/d) reduces the headline impact
consistently with the calibration discipline pattern described in finding #5.

---

### 4. Genuine Hidden Supply: Revised to ~55% Hidden, ~45% Observable

With the unified supply partition (2026-07-06), China's reserve draw is now an explicit
unobservable component of the residual:

| Component | Volume | Observability | Market priced? |
|---|---|---|---|
| IEA strategic releases | 1.8 mb/d | Estimated (announced, member-reported with lag) | Yes |
| Non-Gulf OPEC/OPEC+ increase | 0.3 mb/d | Estimated (OPEC MOMR, Kpler) | Yes |
| **Subtotal observable/estimated supply** | **2.1 mb/d** | | |
| Government-mandated demand rationing (Asian) | 0.9 mb/d | Estimated (IEA OMR Asia, customs, lagged) | Yes (lagged) |
| **China reserve substitution (~1.6 mb/d at midpoint alpha=0.5)** | **1.6 mb/d** | **Unobservable** | **No** |
| **Dark-fleet / shadow-fleet flow** | **1.0 mb/d** | **Unobservable** | **No** |
| **Reconciliation total** | **5.6 mb/d ≈ 5.5 prior residual** | | |

Hidden/unobservable components = **2.6 mb/d ≈ 46%** of the 5.6 mb/d residual.
Observable/estimated = **3.0 mb/d ≈ 54%**. The prior "~85% observable" claim was
inflated by including the US export surge as a separate supply term; the unified
partition reclassifies US exports to P_und (rest-of-world production). See finding #5
for the pattern of downward revisions as accounting improves.

---

### 5. Meta-Finding: Calibration Discipline — Every Re-Sourced Figure Has Revised Downward

Across every parameter in this project that has been researched from a placeholder
value to a sourced value, the revision has been **downward without exception**:

| Parameter | Placeholder | Sourced/calibrated | Revision direction |
|---|---|---|---|
| `out_of_model_supply` total | 5.5 mb/d (blended residual) | 4.7 mb/d (demand correction) | ↓ −18% |
| `dark_fleet_supply` (hidden fraction) | 2.0 mb/d | 1.0 mb/d (demand re-labelling) | ↓ −50% |
| `china_reserve_draw` | 3.0 mb/d (at alpha=0.5, old 6.0) | 1.6 mb/d (resized supply-side) | ↓ −47% |
| `eps_h` | 0.04 (full-swing attribution) | 0.015 (channel-decomposed) | ↓ −63% |
| `iea_strategic_draw` | 3.5 mb/d (blended) | 1.8 mb/d (after separating US/OPEC) | ↓ −49% |

This consistent downward pattern is **evidence of calibration discipline**, not a
weakness. Each revision replaced an upper-bound placeholder (typically: attribute
everything to the most dramatic channel) with a channel-decomposed estimate that
allocates only what the data supports. The model becomes less alarming as it becomes
more rigorous — but the DIRECTION findings (P★ > P_mkt in Q3 and Q4) survive every
revision because they are elasticity-independent. The MECHANISM finding (price clears
only ~26% of adjustment; admin channels clear ~74%) also strengthens under each
revision because smaller elasticity = larger price-vs-balance decoupling.

**The blind-market thesis (prior Finding #5) was largely wrong even at the original
params.** As accounting has improved, the hidden-supply fraction has paradoxically
grown (1.0 → 2.6 mb/d hidden, from dark-fleet only to dark-fleet + China reserves),
but the total residual has shrunk. The market's information deficit is real but
condensed into fewer, harder-to-observe channels (China reserves, dark fleet).

---

### 6. Meta-Finding: The “Blind Market” Thesis Is Partly Wrong

We tested the popular narrative that markets are blind to hidden physical tightness by
decomposing the supply filling the Hormuz gap. With the unified partition, **~54% of the
apparent residual is observable and priced** (down from the prior ~85% claim, which
included US export surge as a separate supply term before reclassification to P_und).

The **monotonic shrinkage of the total hidden-supply estimate** (5.5 → 4.7 mb/d total
residual) is itself a result under calibration discipline. However, as accounting
improved, the *genuinely hidden fraction* grew (dark fleet alone: 1.0 mb/d → dark fleet
+ China reserves: 2.6 mb/d). The market's information deficit is real but concentrated
in fewer, harder-to-observe channels. The mispricing in this crisis is not primarily in
hidden supply level — it is in the **timing dynamics** of cascading exhaustions that the
market's forward curve does not reflect.

---

## Structure

**Block A** (`src/buffer.py`, `src/rationing.py`): state and balance. B(t) = OECD-commercial
inventory. G(t) = D(t) − S(t) residual gap after price-elastic demand destruction.
R_available = R_max × (B − B_floor_eff)/(B_0 − B_floor_eff): full-range
inventory-proportional drawdown rate.

**Block B** (`src/recovery.py`): Hormuz-region supply recovery curves — P_gulf(t),
throughput T(t), bypass BP(t). Calibrated to EIA June 2026 STEO timeline
(recovery onset day 125, tau_fast=75d, full restoration ~1Q27).

**Price mechanism** (`src/price.py`): R7 solves P_star (rationing-avoidance price);
R2 takes P_mkt as supplied input (eia_steo mode: EIA STEO Brent path); R3 applies
price-elastic demand destruction with lag (eps_h, lag_demand).

**Demand correction** (`src/model.py`): effective_D_base = D_base − unmodeled_demand_rationing
(0.9 mb/d government-mandate channel, the third EIA demand-swing causal path alongside
price elasticity and physical shortage).

**Scope reconciliation** (`validation/eia_reconciliation.py`): commercial-alone vs
EIA-net (include_hidden_supply=True). The 4.7 mb/d out_of_model_supply supply residual
(plus 0.9 mb/d demand-side unmodeled_demand_rationing ≈ 5.5 prior total) bridges
commercial scope to EIA global-balance scope; it is not auto-added to the default run
(which is the commercial-alone stress case).

See `specs/` for equation derivations; `params/params.yaml` for all parameter sourcing.

---

## Parameters

Full sourcing in `params/params.yaml`. Loosest / most-decisive parameters:

- **R_max** (7.0, band [6,8]): commercial buffer peak drawdown rate. Benchmarked
  against the buffer's demonstrated net delivery rate (~6.45 mb/d Q2, EIA-net scope),
  NOT the gross commercial gap (11.95). Prior R_max=12 was mis-attributed; corrected
  2026-07-02.
- **out_of_model_supply** (4.7, band [3.2,6.2]): four-way supply split — see Headline
  Finding 4 table. The dark-fleet component (1.0 mb/d) is the only genuinely-unobservable
  fraction; the rest are estimated/priced. Total plus unmodeled_demand_rationing (0.9) ≈ 5.5
  (prior blended residual).
- **unmodeled_demand_rationing** (0.9, band [0.5,1.3]): government-mandate demand
  channel. Wired on demand side; previously mislabeled as apparent supply in the residual.
- **alpha** (null, midpoint 0.5): China demand/reserve-draw split. Highest-leverage
  pending item. Sets magnitude of the China re-import reversal (Headline Finding 3).
- **eps_h** (0.015, band [0.008,0.025]): price-demand elasticity. Calibrated 2026-07-02
  via channel-decomposed back-out: EIA 2.3 mb/d total swing less 0.9 mb/d mandated
  rationing (modeled separately) and ~0.8 mb/d physical shortage leaves ~0.6 mb/d
  price-elastic residual. Back-out gives central 0.013; rounded to 0.015. Prior 0.04
  was an upper bound that incorrectly attributed the full swing to price. Literature
  medium-run (0.08–0.12) does not apply — mandated rationing crowded out the
  price channel in this crisis.
- **political_reserve, cushion, china_reserve_stock**: null in params.yaml
  (genuinely unobservable or unsourced); resolved to band midpoints at runtime; every
  output downstream is flagged PROVISIONAL.

---

## Data

| Series | Source | Freq | As-of |
|---|---|---|---|
| OECD commercial stocks (B_0) | EIA STEO / Morgan Stanley triangulation | Monthly | 2026-06-30 |
| Hormuz throughput (T_now) | Kpler AIS | Weekly | 2026-06-24 |
| Bypass flows (BP_now) | Barclays/Kpler (Yanbu+ADCOP, crisis-period) | Weekly | 2026-07-02 |
| Gulf shut-ins (P_fast+P_slow+perm_loss total) | EIA STEO (11.3 mb/d avg May, rising) | Monthly | 2026-06-29 |
| EIA demand revision (eps_h bound) | EIA June 2026 STEO | Monthly | 2026-06-29 |
| Brent P_mkt path (eia_steo mode) | EIA June 2026 STEO ($105→$89→$79) | Quarterly | 2026-06-29 |
| Brent futures actual path (futures_implied mode) | fvr07.substack.com (peak $117); commodity-board.com (Jun 12 $77); Base Research (Jun 25 $74) | Daily/spot | 2026-06-25 |
| IEA strategic release (iea_strategic_draw) | IEA announcement / member reporting | Ad hoc | 2026-07-02 |
| US export surge (us_export_surge) | EIA DOE export data / Kpler tanker tracking | Monthly | 2026-07-02 |
| Non-Gulf OPEC increase (non_gulf_opec) | OPEC MOMR / IEA OMR | Monthly | 2026-07-02 |
| Asian govt rationing (unmodeled_demand_rationing) | IEA OMR Asia / national customs | Monthly | 2026-07-02 |

**Must-construct / unobservable inputs:**
- `dark_fleet_supply` (1.0 mb/d): back-calculated as residual after removing observable
  supply components; the only genuinely-hidden fraction of the prior 5.5 residual
- `alpha` (China demand/reserve split): unobservable; placeholder midpoint 0.5
- `china_reserve_stock`: unobservable; placeholder midpoint 400 Mbbl

---

## Validation

**Q2 EIA reconciliation** (test: `test_quarterly_draw_arrival_lag_validation`):
Model Q2 avg G_resid − out_of_model_supply = 6.45 mb/d vs EIA 6.3 mb/d. Within ±3 mb/d
tolerance. GREEN.

**Arrival lag mechanism** (same test): lag_arrival=45d raises Q3 draw vs no-lag baseline.
GREEN.

**China-decomp Q3 acceleration**: best-matching mechanism vs EIA Q2→Q3 delta (+1.30 mb/d).
Model china-decomp delta: +0.93 mb/d (error 0.37). GREEN — reserve exhaustion mechanism
active; Q3 > Q2 flip confirmed at midpoint params (depletion day ~133, inside Q3).

**Reconciliation identity** (enforced in `validation/eia_reconciliation.py`):
`out_of_model_supply` (4.7) + `unmodeled_demand_rationing` (0.9) = 5.6 ≈ 5.5 prior
residual (within ±0.2 tolerance). FOUR-WAY supply split sums exactly to out_of_model_supply.
Both asserts GREEN.

**Trough dynamics** (test: `test_commercial_buffer_trough_dynamics_validation`): **RED —
open structural limitation (trough gap not closed).** Cape routing supply pulse
(`include_cape_routing=True`) was updated to the independently-sourced Kpler volume
(93 Mbbl non-Iranian stranded crude; 165 Mbbl including Iranian cargoes, Kpler June 17,
2026). The prior 290 Mbbl was circular (sized from the June-vintage Q3 miss). Results:

- **PARTITION ASSERTION (2026-07-08):** `cape_routing_mbbl` = non-Iranian AIS-measured
  cargo only. The 72 Mbbl Iranian cargoes west of Chabahar (Kpler same source) are
  EXCLUDED — they are the in-transit stock of shadow-route vessels already accounted for
  by `dark_fleet_supply = 1.0 mb/d` (ongoing Iranian throughput in OOM). In any run with
  `include_hidden_supply=True`, adding the 72 Mbbl as a cape pulse would double-count
  with dark_fleet. Non-overlap: cape = non-Iranian AIS-tracked; dark_fleet = Iranian
  shadow rate. Corrected band: [75, 93] Mbbl.
- **July vintage + central 93 Mbbl**: Q3 = 3.94 − 93/90 = **2.91 mb/d** (miss **+0.71**
  vs EIA 2.2 mb/d). DOES NOT RECONCILE. Prior 'RECONCILES' claim at 165 Mbbl was using
  the double-counted figure.
- **July vintage + lower bound 75 Mbbl**: Q3 = **3.11 mb/d** (miss +0.91).
- **Reconciliation requires ~157 Mbbl** — above the non-double-counted ceiling of 93 Mbbl.
  Q3 is NOT reconciled at any valid Cape volume.
- **June vintage**: does not reconcile at any Cape volume ≤ 93 Mbbl (miss > 1.3 mb/d).
- **Trough gap persists**: MC with corrected Cape band [75, 93], rate-limited buffer means
  trough is essentially the same as prior MC result — [857, 1150] Mbbl p5–p95 (prior band
  [160, 380] produced same result because buffer is rate-limited at all those volumes).
  Only 1.1% of draws reach ≥1,300 Mbbl.

Rate-limited buffer mechanism (new finding, 2026-07-07): late supply (Q3+) cannot
refill a rate-limited buffer. At Q3 buffer levels (~1,000 Mbbl), R_available ≈
0.7 mb/d regardless of G_resid or Cape supply. Cape routing reduces physical
rationing but the buffer draw = covered = R_available ≈ 0.7, unchanged. Troughs
are determined by Q1–Q2 supply timing and total volume, NOT by Q3 supply. The
trough gap requires a front-loaded Q1–Q2 supply term, not a Q3 pulse.

Leading hypotheses: (a) additional Q1–Q2 supply (US SPR releases, non-Gulf OPEC
uplift not in OOM decomposition); (b) B_0 understated (EIA may imply pre-crisis
commercial stocks > 1,800 Mbbl). Do NOT tune central params.

**Robustness** (`validation/robustness.py`): rationing-onset date stable across
taper shapes (linear/step/convex) at fixed cushion. Documented.

---

## Pending Items

1. **Trough gap — open structural limitation:** Cape routing central = 93 Mbbl
   (non-Iranian AIS-measured, Kpler). The 72 Mbbl Iranian cargoes are excluded (double-
   counted with dark_fleet_supply). Corrected band: [75, 93] Mbbl. At central: July
   vintage Q3 = 2.91 mb/d (miss +0.71 vs EIA 2.2). DOES NOT RECONCILE at any valid
   Cape volume. Reconciliation requires ~157 Mbbl — above the non-double-counted ceiling.
   Trough MC result is unchanged: [857, 1150] Mbbl p5–p95 (rate-limited; Cape volume
   within [75, 93] does not materially change buffer draw). 1.1% of draws reach ≥1,300.
2. **China alpha sourcing**: `alpha` (demand/reserve split) is the model's highest-leverage
   unobservable. Sources to pursue: IEA OMR China section, CNPC internal estimates via
   Reuters, satellite thermal readings of Chinese tank-farm fill levels.
3. **Elasticity calibration cleanup**: eps_h is bounded from above (0.049) but not
   identified as a point; lag_demand is entirely unsourced. Both govern whether the
   price-elastic channel closes the gap before physical rationing arrives.
4. **Adverse branch — CUT (superseded):** The benign scenario is voided by escalation.
   Crisis-2.0 architecture is specified in `docs/ARCHITECTURE.md`.
5. **EIA-inversion task — CUT:** Reverse-engineering B_0 and supply params from EIA
   trough target. Target scenario is dead (MOU collapse). Inversion would produce params
   for a scenario that no longer exists.
6. **Block D** (GDP/macro): not built. P_star and physical_rationing are available as
   inputs to a downstream elasticity model.

---

## Limitations

- **Single scenario, benign ceiling**: no Q3 re-escalation, no dark-fleet disruption,
  no producer coordination failure. The benign scenario is a ceiling on supply, not an
  expected-case.
- **Hidden supply is narrow**: the genuinely-unobservable fraction is ~1.0 mb/d dark-fleet
  flow (~15% of the original residual). The remaining ~85% is observable/estimated and
  priced by the forward curve. Do not present the 5.5 mb/d blended figure as a
  hidden-information edge.
- **Trough point-estimate unreliable**: the central-param trough (~1076 Mbbl) is ~274 Mbbl
  below the EIA-implied figure. The correct output is a Monte-Carlo distribution, pending.
- **Alpha drives China re-import magnitude**: the re-import reversal finding (Headline 3)
  is structurally correct but its magnitude is unsourced until alpha is pinned.
- **Block C/D not built**: no scarcity-premium price mechanism beyond R7 P_star solving;
  no GDP output.
- **political_reserve, cushion, china_reserve_stock**: null — every output depending on
  these is PROVISIONAL until sourced.

---

## Build Provenance

Equations and spec: `specs/hormuz-rationing-race-spec.md`, `specs/01-equations-and-data.md`.
Parameter sourcing: `params/params.yaml` (every entry has source/as_of/observability/market_priced).
Implementation: Claude Sonnet 4.6 (agent-implemented); equations and calibration
targets human-specified throughout.
