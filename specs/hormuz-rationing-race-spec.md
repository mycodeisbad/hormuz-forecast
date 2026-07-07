# Hormuz Model — The Rationing Race (revised buffer + price block)

*Replaces the tiered-buffer / A5a structure with a single mechanism: the race between price-rationing and physical-rationing. The model's central output is whether price destroys enough demand, fast enough, to keep the residual gap under what inventory can deliver — before the buffer hits its effective floor. The mispricing thesis becomes causal here: a market price held below what physics requires suppresses the demand destruction that would have prevented shortage, so the complacency produces the rationing it fails to price.*

---

## Core reframe

Don't track the buffer's *composition* (commercial vs strategic vs China) — it's unsourceable and irrelevant to the threshold. Track one **aggregate drawable inventory** and ask a flow question at every step: can the gap be cleared by price-induced demand destruction plus deliverable inventory, or not? When it can't, that's physical rationing.

**Two prices, and the thesis lives in their gap:**
- `P_star(t)` — the **rationing-avoidance price**: the price that would destroy exactly enough demand to pull the residual gap down to what inventory can deliver. What price *should* be if it priced physical scarcity. The model SOLVES for this.
- `P_mkt(t)` — the **market price**: what's actually quoted, including the normalization narrative and financial premium. The model TAKES this as input or scenario — it is not physically determined.

The finding is the comparison: when `P_mkt < P_star`, the market is underpricing relative to what's physically required, demand destruction falls short, and physical rationing follows. The mispricing *causes* the shortage.

---

## State & the race (per time step t)

**R1. Raw gap** (from existing supply/demand blocks)
`G(t) = D_base − ΔD_price(t) − S(t)`
- Demand net of price-elastic destruction, minus effective supply. Note `ΔD_price` now replaces the old flat `delta_D` haircut — demand destruction is price-responsive, not constant.

**R2. Market price** (input or scenario — NOT solved)
`P_mkt(t)` = supplied exogenously: either the observed/futures-implied path, or a scenario ("market stays sanguine" = held low; "market wakes" = converges to P_star with a lag).
- The model does not forecast this. It is the sentiment/financial object. Treat as a lever.

**R3. Price-elastic demand destruction** (lagged response to market price)
`ΔD_price_target(t) = D_base × ε_h × (P_mkt(t) − P0) / P0`
`ΔD_price(t) = ΔD_price(t−1) + (ΔD_price_target(t) − ΔD_price(t−1)) / lag_demand`
- Demand falls in response to the *market* price (R2), via horizon-dependent elasticity `ε_h`, but adjusts toward its target with a lag (`lag_demand`, days). The lag is the "can't happen fast enough" channel: even a sufficient eventual elasticity, if slow, lets rationing arrive first.
- `ε_h` is the elasticity at the relevant horizon — small short-run, larger medium-run (the elasticity-by-horizon curve IS the lag, sourced as one object).

**R4. Residual gap**
`G_resid(t) = G(t)`  *(G already nets ΔD_price via R1)*
- The gap remaining after price has destroyed what demand it can. This is what inventory must cover.

**R5. Available drawdown rate** (floor-degrading)
`R_available(t) = R_max × clamp( (B(t) − B_floor_eff) / cushion, 0, 1 )`
- Inventory delivers at `R_max` while comfortably above the effective floor, tapering to 0 as `B(t) → B_floor_eff` over the last `cushion` Mbbl. Below the floor, delivery is 0.
- **Shape-robustness required:** the taper is linear by default; the spec mandates a check (run linear / step / convex) confirming the *rationing-onset date* moves negligibly. If it moves, document by how much; if not, the shape is declared immaterial. Do not debate the shape — make the model report its sensitivity.

**R6. Inventory draw and physical rationing**
`covered(t) = min( max(G_resid(t), 0), R_available(t) )`
`physical_rationing(t) = max(G_resid(t), 0) − covered(t)`
`B(t) = B(t−1) − covered(t)·Δt`  (refills when G_resid < 0, uncapped)
- Inventory covers the residual gap up to its deliverable rate. Anything above is **physical rationing** — shortage regardless of willingness to pay. This fires in two regimes: rate-limited (G_resid > R_max while B is full) or stock-exhausted (R_available → 0 near the floor).

**R7. The rationing-avoidance price** (SOLVED — the headline)
`P_star(t)` solves: `D_base × ε_h × (P_star − P0)/P0 = G_raw(t) − R_available(t)`
i.e. `P_star(t) = P0 × (1 + (G_raw(t) − R_available(t)) / (D_base × ε_h))`
- The price at which price-destroyed demand exactly closes the gap down to deliverable inventory. *Above* `P_star`, price clears the gap; *below*, rationing. `G_raw` is the gap before price destruction (demand at P0 minus supply), so P_star is the price needed from baseline.
- **The race verdict:** `rationing_avoided(t) = (P_mkt(t) ≥ P_star(t))` AND demand has had time to adjust (lag satisfied). The mispricing shortfall is `P_star(t) − P_mkt(t)` when positive.

---

## Effective political floor (B_floor_eff)

Countries won't draw to the physical operational minimum — it's too risky. Model this reluctance as an *elevated* floor, not a behavioral model:
`B_floor_eff = B_floor_physical + political_reserve`
- `B_floor_physical` = the operational minimum (~842 Mbbl OECD-commercial concept, or the aggregate equivalent).
- `political_reserve` = how far above it governments stop voluntarily drawing. Banded, sourced from how close to minimums countries actually let stocks fall in past crises (they stop well short). This raises the effective floor, so rationing/price effects bind *earlier* than a pure-physical model — which is realistic.
- Optional later refinement: make `political_reserve` price-dependent (governments draw more aggressively at higher prices). For MVP, banded constant.

---

## Parameters (the sourcing targets — band wide, MVP)

| Param | Meaning | Basis |
|---|---|---|
| `B_0` | aggregate drawable inventory | commercial + strategic + China est.; band wide |
| `R_max` | max aggregate drawdown rate | ~11 mb/d (global all-source, sourced; TotalEnergies realized 10–13 validates) |
| `B_floor_physical` | operational minimum | JPMorgan ~842 (or aggregate equiv.) |
| `political_reserve` | reluctance margin above floor | historical crisis behaviour; banded |
| `cushion` | headroom over which R_available tapers | last ~15–20% of drawable; shape-robustness-checked |
| `ε_h` | elasticity by horizon | energy-econ literature (~−0.02 short to larger medium-run); back-out realized ε from 2026 demand revisions |
| `lag_demand` | demand adjustment lag | the horizon in the ε_h curve |
| `P0` | pre-shock price | ~$72 Brent |

`P_mkt(t)` is not a parameter — it's an input/scenario path.

---

## Outputs (the headline metrics)

1. **`P_star(t)`** — the rationing-avoidance price trajectory. *"Oil needs to reach $X by day Y to destroy enough demand to avoid physical rationing."* A dated, banded, falsifiable claim.
2. **The race verdict** — does `P_mkt(t) ≥ P_star(t)` in time? If not, **rationing-onset date** and **physical_rationing(t) volume**.
3. **Which regime triggers** — rate-limited (gap > R_max, stocks full) vs stock-exhausted (B → floor). Different mechanisms, different policy implications.
4. **The mispricing shortfall** `P_star(t) − P_mkt(t)` — how far below the physically-required price the market sits, and for how long. This is the quantified thesis.
5. **Inventory runway** — days until either regime bites, and how it moves with the recovery curves and scenario.

---

## What this model CAN predict

- The **rationing-avoidance price** `P_star` — what price physics requires to prevent shortage, dated and banded.
- The **race outcome**: given a market-price path (observed, futures-implied, or scenario'd), whether price-rationing closes the gap in time or physical rationing occurs, and when.
- The **mispricing-causes-shortage claim**: if the market holds `P_mkt < P_star` (normalization narrative), the model shows the resulting physical rationing — quantifying how complacency produces the shortage it fails to price.
- **Conditional-on-scenario runways**: benign vs adverse (re-closure) give different rationing timelines; the spread is the value of the capability contest and the bridge to the political layer.

## What this model CANNOT predict (state plainly)

- The **market price level `P_mkt`** itself — it has a large non-fundamental/sentiment component; the model *takes* it as input or scenario, never forecasts it.
- The **political choice** of how to ration (subsidies, allocation, who absorbs the shortage) — that's the qualitative distribution/incidence layer.
- Anything past the **medium term**, where structural adjustment (new pipelines, demand shifts, capacity changes) dominates.

It is a **physical-runway-and-rationing-onset model with a solved required-price**, not a price-forecasting or political-outcome model. Naming this boundary is what makes the `P_star` and race outputs credible.

---

## Build notes

- This replaces the single-bucket buffer + A5a cap. `R_max` (aggregate, ~11) now correctly scopes to aggregate `B(t)` — the earlier commercial-vs-global scope mismatch dissolves because the buffer is now aggregate.
- The price block (R2, R3, R7) and the rationing block (R5, R6) are inseparable — they share `ε_h`. Build together.
- `ε_h` is the single most decisive new parameter (sets `P_star`); `lag_demand` is second (decides the race). Source the elasticity-by-horizon curve as one object; back out a realized ε from the 2026 demand revisions as a cross-check (residual-as-instrument).
- Mandatory robustness checks, reported not assumed: (i) `R_available` taper shape vs onset date; (ii) `P_mkt`→demand lag form vs onset date. If onset moves negligibly, declare the forms immaterial — a stronger position than picking one.
- Keep loose bands. The deliverable is a *distribution* of rationing-onset dates and a banded `P_star` path, via Monte-Carlo over the bands — not a point forecast. Loose-but-honest is the correct MVP, not a compromise.
- Assertions: physical_rationing ≥ 0; B(t) ≥ B_floor_eff − ε; ΔD_price ≥ 0 and bounded; P_star ≥ P0 when gap > deliverable; refills uncapped.
