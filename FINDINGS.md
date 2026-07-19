# Findings — Hormuz Reserve-Depletion Model (benign scenario, Feb–Jul 2026)

*Public summary. Every claim below carries its evidence tier from [docs/CLAIMS.md](docs/CLAIMS.md); depth and caveats live in [MODEL_CARD.md](MODEL_CARD.md). Figures regenerate deterministically from the frozen model run (see "Reproducing" below).*

---

## The thesis in one paragraph

When the Strait of Hormuz closed in February 2026, oil prices spiked, then calmed. This model's central finding is that the calm was **purchased from a stack of finite buffers** — floating storage, IEA emergency releases, China's reserve drawdown, and OECD commercial inventories — each running down on its own clock, while the futures market priced the calm as if it were free and permanent. Prices stayed near pre-war levels not because the shortage was resolved but because most of the adjustment was cleared *administratively* (government rationing, reserve releases) rather than through price. As each buffer exhausts, the underlying disruption reasserts — and when the drawn-down reserves are eventually rebuilt, that refill demand re-enters the market as a bid. The model does **not** claim prices were artificially suppressed; it claims the market's forward curve did not reflect the timing of the exhaustion cascade.

---

## 1. The cascade: each buffer runs down on its own clock

![The cascade](docs/figures/fig_a_cascade.png)

Four buffers sustained the post-spike calm, with staggered exhaustion dates *(direction-validated structure; dates are central-parameter estimates)*:

- **Floating-storage backlog (~20 Mbbl):** tankers already loaded when the crisis began. Exhausted in the first week (~day 8). A one-time gift, spent immediately.
- **IEA coordinated releases (400 Mbbl committed, ~1.8 mb/d):** the publicly announced, market-priced buffer. Begins tapering around day ~188 (mid-Q3) and is effectively exhausted around day ~323 (Q4). Its wind-down contributes **+1.55 mb/d** to the Q4 draw *(conditional-cardinal)*.
- **China reserve substitution (~1.6 mb/d at midpoint assumptions):** the genuinely unobservable buffer. Exhausts around day ~249 (early November), contributing **+1.04 mb/d** to Q4 *(ordinal-only — the split between China's true demand destruction and reserve drawdown, `alpha`, is unsourced)*. At exhaustion China flips from supply cushion to re-import bidder.
- **OECD commercial inventories (~1,800 Mbbl):** the primary buffer, troughing at **~1,001 Mbbl around day 312** at central parameters (Monte-Carlo band [857, 1,150] p5–p95) *(disclosed-gap: this trough sits below the EIA-implied 1,300–1,400 — see "What this model does not claim")*.

On **day 133 (July 8)** the ceasefire MOU collapsed and escalation began. The model did not predict that political event. What it had already computed was the state the shock landed on: buffer down ~32% (~1,230 Mbbl), delivery capability degraded ~67%, backlog gone, IEA taper 55 days away *(the escalation-state numbers are model outputs, not observations)*.

## 2. The prediction ledger — registered before data, wins and misses

All bets were committed to git before the data releases, and graded against actuals *(registered-prediction tier; registration commit `3068f8d`, 2026-07-07 09:30 CT)*:

| Bet | Registered (commit, time) | Outcome |
|---|---|---|
| Q3 global draw **direction**: EASING (model 5.35 mb/d vs June STEO's 7.6 accelerating) — a sign-level disagreement with the EIA | `3068f8d`, Jul 7 09:30 | **WIN** — July STEO revised Q3 from 7.6 to 2.2 mb/d, flipping to EASING (graded `abe31bf`, Jul 7 14:00) |
| Q3 draw **magnitude**: 5.35 mb/d | `3068f8d`, Jul 7 09:30 | **MISS (+3.15 mb/d)** vs the revised 2.2. Partially explained post-hoc by Cape-rerouted cargo (93 Mbbl, Kpler-sourced); a **+0.71 mb/d residual remains unexplained** and is disclosed, not tuned away |
| WPSR week ending Jul 3: US commercial crude **draw**, band [3, 13] Mbbl, central 8 | `3068f8d`, Jul 7 09:30 | **MISS** — actual was a **+3.0 Mbbl build** (graded `aca60dc`, Jul 8). A pre-declared contaminant triggered: a 6.2 Mbbl SPR-to-commercial transfer inflated the commercial print; the underlying market-driven draw was ≈0–3 Mbbl, and the total including SPR was a 3.2 Mbbl draw. The registered grade is still MISS — the contaminant was named in advance, not invented after |
| Q4 draw vs build (model 1.22 mb/d draw vs EIA +2.7 build) | `3068f8d`, Jul 7 09:30 | **SUPERSEDED** — the MOU collapse voided the benign conditioning scenario before Q4 |
| Buffer trough ~1,001 Mbbl @ day ~312 | `3068f8d`, Jul 7 09:30 | **DISCLOSED GAP → SUPERSEDED** — stands ~230–280 Mbbl below the EIA-implied trough; three candidate explanations documented, none adopted by tuning |

One week of predictions is a small sample; the ledger is presented for its *process* (pre-registration, immutable files, misses graded as prominently as wins), not as proof of skill.

## 3. The mechanism: price cleared about a quarter of the adjustment

![The mechanism](docs/figures/fig_c_mechanism.png)

The EIA's data implies a total demand adjustment of ~2.3 mb/d. Decomposed by channel *(conditional-cardinal; boundaries carry ±30% assignment uncertainty)*:

- **0.9 mb/d** — government-mandated rationing (Asian import curbs), cleared by decree, not price;
- **~0.8 mb/d** — physical shortage (demand unmet regardless of willingness to pay);
- **~0.6 mb/d** — price-elastic response. **Price cleared ~26% of the adjustment.**

Backing the elasticity out of this decomposition gives **eps_h ≈ 0.015** (band [0.008, 0.025]) — far below the 0.08–0.12 that the academic literature finds when price is the *sole* adjustment mechanism. **That gap is the finding**: in this crisis, administrative channels crowded out the price channel. It is also why the "required price" balloons when computed against a price-only counterfactual — the price system was never asked to do the work.

## 4. The mispricing: direction robust, magnitude mostly not interpretable

![The race](docs/figures/fig_b_race.png)

The model solves daily for **P★**, the price that would have destroyed enough demand to avoid physical rationing, and compares it to the market price path. Two results:

- **Direction *(direction-validated, elasticity-independent)*:** P★ exceeded the market price on **92 of 92 Q3 days** and **87–90 of 92 Q4 days**, across the entire calibrated elasticity band. The physical balance required demand destruction the near-pre-war futures curve did not reflect — through both tightening quarters. The futures curve reached near-contango on **day 121 (June 26)** — five days before Q3 began, ~67 days before the IEA taper, ~128 days before China's reserve exhaustion.
- **Magnitude *(ordinal-only, with a narrow conditional exception)*:** throughout Q3 and most of the parameter space, P★ exceeds the model's linear-elasticity validity ceiling (2× the pre-war price), so its dollar level is **not interpretable** — only the direction of the gap is citable (shaded region in the figure). In Monte-Carlo across the calibrated parameter space (N=1,000), **97% of Q4 draws are ordinal-only**. For the ~3% of draws where P★ stays in valid range (requiring elasticity in the top third of its band plus an above-median starting buffer), the conditional Q4 shortfall is **median $13/bbl** (p5 $0, p95 $38) *(conditional-cardinal — cite only with this caveat)*.

The honest headline is therefore not a dollar figure. It is: **across virtually the whole plausible parameter space, the market did not clear through price.**

## 5. The discipline: every re-sourced number got smaller — the findings survived

![The discipline](docs/figures/fig_d_discipline.png)

Every parameter that moved from placeholder to sourced value was revised **downward** *(direction-validated pattern)*: the Cape-routing pulse (290 → 93 Mbbl after removing a circular sizing and a double-count), out-of-model supply (5.5 → 4.7 mb/d), dark-fleet flow (2.0 → 1.0), China's reserve draw (3.0 → 1.6), IEA draw pace (3.5 → 1.8), and the elasticity (0.04 → 0.015). The model became *less* alarming as it became more rigorous. The direction findings (#4) are elasticity-independent and survived every revision; the mechanism finding (#3) *strengthened* under them, because a smaller price-elastic channel means a larger administrative share. Roughly **46% of the residual supply filling the gap is genuinely unobservable** (China reserves + dark fleet); the majority is observable and priced — the market's blind spot is concentrated, not general, and the mispricing is about **timing**, not hidden barrels.

## What this model does NOT claim

- **No price forecasts.** The market price path is an *input* (EIA STEO or futures-implied), never an output. P★ is a physical-requirement diagnostic, not a prediction of where prices will go.
- **No causal claims about the conflict** — no prediction of the closure, the MOU, or its collapse. The escalation timing was outside the model; only the depleted state it landed on was computed. Consistency of the subsequent price spike with the model's mechanism is noted; **confirmation is not claimed**.
- **No macro/GDP outputs.** Block D was never built.
- **Q2 agreement is by construction, not validation.** The model's Q2 draw (~6.45 mb/d) matches the EIA's 6.3 because the buffer's delivery-rate parameter was calibrated against that same Q2 observation. It demonstrates internal consistency only.
- **Disclosed gaps** *(disclosed-gap tier, kept open rather than tuned closed)*:
  - **The trough gap.** The model's commercial-inventory trough (MC [857, 1,150] Mbbl) sits below the EIA-implied 1,300–1,400. A structural result (late-crisis supply cannot refill a rate-limited buffer) localizes the missing ~230–280 Mbbl to early-crisis (Q1–Q2) supply. Three candidate explanations are documented (front-loaded supply not in the ledger; understated starting inventory; dark-fleet at the top of its band); none was adopted without sourcing. **The repository's test suite contains one intentionally failing test that marks exactly this gap.**
  - **The Q3 residual (+0.71 mb/d)** after the sourced Cape-routing correction; the lead hypothesis (post-June-17 Cape loadings) is named and trackable, not assumed.
  - **`alpha` (China's demand/reserve split) is unsourced** — every China-related magnitude is provisional until it is pinned.
  - **The elasticity's provenance is a back-out** from one crisis's decomposition, not an identified point estimate; its band, not its central value, carries the claims.

## Reproducing

```bash
make run    # regenerates the frozen benign run deterministically (seed 42, pinned deps)
make test   # 80 pass + 1 intentional failure (the trough-gap marker test)
python scripts/make_findings_figures.py   # rebuilds docs/figures/*.png byte-identically
```

Full depth: [MODEL_CARD.md](MODEL_CARD.md) (assumptions, data, validation, limitations) · [docs/CLAIMS.md](docs/CLAIMS.md) (claims register with evidence tiers, mechanism inventory) · [predictions/](predictions/) (immutable registration and grading files) · [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) (re-initialization for the post-escalation scenario).
