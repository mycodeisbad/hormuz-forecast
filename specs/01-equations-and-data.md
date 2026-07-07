# Hormuz Reserve-Depletion MVP — Equations & Data Spec

*A build-ready blueprint. The full equation system, each equation's inputs and outputs, and exactly what data feeds it. Scenario: benign — strait opens slowly, production ramps as fast as it can, reserves absorb the gap. The question the model answers: **does effective supply recover before the reserve buffer hits its operational floor**, and what does the path imply for oil price and output.*

---

## How to read this spec

- **The equations are the contract** — implement these relationships. **The numerical method is yours** (functional form of each recovery curve, solver, time step). Where a form is suggested it's a default, overridable.
- **Two layers.** Layer 1 is the physical stock-flow model (the buffer draining and recovering). Layer 2 is a thin operationalization that maps the physical result into price and output. Layer 2 is a transformation of Layer 1, not a second model.
- **Discipline.** Every parameter carries a band and a source. Lead results on the tight quantities (buffer, throughput); band the loose ones (production-restart, elasticities). Sanity-check assertions fail loudly (negative stocks, supply above capacity ceilings, elasticity out of range).

### The chain in one line
`Net draw = Demand − Effective supply` drains the **buffer**; recovery curves shrink the draw; the model races *buffer-to-floor* against *supply-to-recovery*, then maps the resulting shortfall to **price**, and price to **output**.

---

## Notation & units

| Symbol | Meaning | Unit |
|---|---|---|
| `t` | time step | days (Δt = 1 day suggested) |
| `B(t)` | drawable reserve buffer (above the floor) | Mbbl (million barrels) |
| `B_floor` | operational minimum (the detonation line) | Mbbl |
| `D(t)` | global oil demand | mb/d |
| `S(t)` | effective global supply reaching market | mb/d |
| `G(t)` | net draw (the "gap") = `D − S` | mb/d |
| `P_und` | undisrupted (non-Hormuz) production | mb/d |
| `P_gulf(t)` | recovering Hormuz-region production | mb/d |
| `T(t)` | Hormuz throughput capacity | mb/d |
| `BP(t)` | bypass-pipeline flow | mb/d |
| `BL(t)` | temporary backlog release (floating storage) | mb/d |
| `BL_stock(t)` | remaining backlog stock | Mbbl |
| `ΔD(t)` | demand destruction (haircut) | mb/d |
| `Poil(t)` | fundamentals oil price | $/bbl |
| `shock(t)` | net supply shortfall as share of demand | fraction |
| `ε` | short-run price elasticity of demand | (0.02–0.10) |
| `η` | oil-price→GDP elasticity | (banded) |
| `κ` | Kilian supply-shock multiplier (>1) | (banded) |

*Flows are mb/d, stocks are Mbbl; conversion in the buffer update uses `mb/d × days = Mbbl`.*

---

## Block A — State & balance (the core stock-flow)

**A1. Effective supply**
`S(t) = P_und + min( P_gulf(t), T(t) ) + BP(t) + BL(t)`
- *What it does:* total oil reaching market. The `min()` is the binding-constraint idea — Gulf oil only counts if it's both produced **and** can transit; throughput without production is empty, production without throughput is stranded.
- *Inputs:* `P_und` (const), `P_gulf(t)` (B-block curve), `T(t)` (B-block curve), `BP(t)` (B-block curve), `BL(t)` (A4).
- *Output:* `S(t)`.

**A2. Demand**
`D(t) = D_base − ΔD(t)`
- *What it does:* demand net of the price-induced haircut (a stabilizing force that lengthens the runway).
- *Inputs:* `D_base` (const), `ΔD(t)` (B-block).
- *Output:* `D(t)`.

**A3. Net draw (the gap)**
`G(t) = D(t) − S(t)`
- *What it does:* the imbalance the buffer must cover. Positive → buffer drains; negative → buffer refills.
- *Inputs:* `D(t)` (A2), `S(t)` (A1).
- *Output:* `G(t)` — also the **net supply shock** in physical terms.

**A4. Backlog release (temporary supply)**
`BL(t) = release_rate while BL_stock > 0, else 0`  and  `BL_stock(t) = BL_stock(t−1) − BL(t)·Δt`
- *What it does:* the one-time floating-storage backlog adds to supply until exhausted, then **supply steps down** — the trap of reading rising throughput as durable recovery. Tracked separately from production on purpose.
- *Inputs:* `BL_stock(0)` (const), `release_rate` (param).
- *Outputs:* `BL(t)`, `BL_stock(t)`.

**A5. Buffer update (the state equation)**
`B(t) = B(t−1) − G(t)·Δt`
- *What it does:* the heart of the model — the buffer is spent (or refilled) at the gap rate.
- *Inputs:* `B(t−1)`, `G(t)` (A3), `Δt`.
- *Output:* `B(t)`.

**A6. Floor check (the outcome)**
`breach = TRUE if B(t) ≤ B_floor`; record `time_to_floor`. Recovery achieved when `G(t) ≤ 0`; record `time_to_recovery`.
- *What it does:* resolves the race. The headline is `time_to_floor` vs `time_to_recovery` (and the minimum margin `B(t) − B_floor` reached).
- *Inputs:* `B(t)` (A5), `B_floor` (const), `G(t)` (A3).
- *Outputs:* `breach`, `time_to_floor`, `time_to_recovery`, `min_margin`.

---

## Block B — Recovery curves (the time-varying drivers)

These are the inputs that shrink the gap over time. Suggested forms given; the agent may substitute, provided each respects its ceiling and gate.

**B1. Throughput recovery** `T(t)`
- *What it does:* ramps from the current low toward a ceiling **below pre-war** (Iran retains leverage; uncertainty premium lingers), gated by demining for the central channel.
- *Suggested form:* logistic from `T_now` toward `T_ceiling` (< pre-war, e.g. ~85–90%), with the steepest rise allowed only after `demining_days`.
- *Inputs:* `T_now`, `T_ceiling`, `T_rate`, `demining_days` (params).
- *Output:* `T(t)`.

**B2. Production restart** `P_gulf(t)`
- *What it does:* the single most decision-governing curve. Three phases: (i) a storage-saturation **deterioration** phase — shut-ins keep RISING (EIA: 11.3 mb/d in May, rising through 2Q26 as storage reaches maximum limits) until `shutin_peak_day`, pulling the never-shut-in baseline down further; (ii) a flat/transitional window gated by `recovery_onset_day`; (iii) recovery — a fast component (undamaged shut-in, back in weeks) plus a slow/permanent tail (damaged facilities, quarters-to-years), with the deterioration's extra shut-in volume decaying away on the same `τ_fast` clock so the ceiling is unaffected once recovery completes. Benign case = limited damage.
- *Suggested form:* `P_gulf(t) = baseline_0 − extra_shutin(t) + P_fast·(1 − e^(−t_rec/τ_fast)) + P_slow·ramp(t_rec)`, where `extra_shutin(t)` ramps 0 → `SHUTIN_DETERIORATION_MBD` over `[0, shutin_peak_day]` then decays via `e^(−(t−shutin_peak_day)/τ_fast)`, `t_rec = max(0, t − recovery_onset_day)`, with a permanent-loss floor.
- *Inputs:* `P_fast`, `P_slow`, `τ_fast`, `perm_loss`, `recovery_onset_day`, `shutin_peak_day` (params — **band widest here**).
- *Output:* `P_gulf(t)`.

**B3. Bypass ramp** `BP(t)`
- *What it does:* Saudi/UAE max out alternative routes; ramps toward the pipeline ceiling, relatively fast since the pipes already exist.
- *Suggested form:* ramp from `BP_now` to `BP_ceiling` (~9 mb/d combined) with rate `BP_rate`.
- *Inputs:* `BP_now`, `BP_ceiling`, `BP_rate` (params).
- *Output:* `BP(t)`.

**B4. Demand destruction** `ΔD(t)`
- *What it does:* price-elastic demand erosion; for MVP a simple haircut is enough.
- *Suggested form (MVP):* flat `ΔD ≈ 1 mb/d`. *(Optional upgrade: make it `ε`-driven off `Poil(t)` — a feedback loop.)*
- *Inputs:* `ΔD_base` or (`ε`, `Poil(t)`).
- *Output:* `ΔD(t)`.

---

## Block C — Operationalization: net supply shock → price

**C1. Shock as share of demand**
`shock(t) = G(t) / D_base`
- *What it does:* expresses the physical gap as a fraction of consumption — the unit the price map needs.
- *Inputs:* `G(t)` (A3), `D_base`.
- *Output:* `shock(t)`.

**C2. Fundamentals price (shortfall term)**
`Poil_short(t) = P0 · (1 + shock(t)/ε)`
- *What it does:* converts the shortfall to a price via the (small) short-run elasticity. Because ε is tiny, small shortfalls produce large moves — the convexity that defines oil shocks. (A 2% shortfall at ε=0.05 ⇒ ~+40%.)
- *Inputs:* `P0` (pre-shock price), `shock(t)` (C1), `ε` (param, banded).
- *Output:* `Poil_short(t)`.

**C3. Scarcity premium (buffer term)**
`Poil(t) = Poil_short(t) · (1 + scarcity(B(t)))`, where `scarcity` rises as `B(t) → B_floor`
- *What it does:* as days-of-cover thin, the market prices proximity to the floor on top of the flow shortfall. Captures that price tracks *inventory stress*, not just the instantaneous gap.
- *Suggested form:* `scarcity = a · (B_floor / B(t))` or a function of days-of-cover `B(t)/D(t)`; keep banded and simple.
- *Inputs:* `Poil_short(t)` (C2), `B(t)` (A5), `B_floor`, `a` (param).
- *Output:* `Poil(t)` — the **fundamentals price**.

**C4. Financial-premium decomposition (optional, ties to the mispricing thesis)**
`premium(t) = Pmarket(t) − Poil(t)`
- *What it does:* the gap between observed market price and the model's fundamentals price is the financial/risk overlay — the same decomposition from the mispricing analysis, produced for free here.
- *Inputs:* `Pmarket(t)` (observed data), `Poil(t)` (C3).
- *Output:* `premium(t)`.

---

## Block D — Operationalization: price → output

**D1. Price change (sustained, asymmetric)**
`dP(t) = max(0, (Poil(t) − P0)/P0)`
- *What it does:* only sustained price *increases* drag output (Hamilton asymmetry); decreases don't symmetrically help.
- *Inputs:* `Poil(t)` (C3), `P0`.
- *Output:* `dP(t)`.

**D2. Output drag (per region)**
`dGDP_r(t) = − η_r · κ · dP(t)`
- *What it does:* maps the sustained price rise to a GDP hit via the oil-GDP elasticity `η_r`, scaled by the Kilian multiplier `κ>1` because this is a **supply-driven** shock (more contractionary than demand-driven). Region-specific `η_r` makes importers hurt more — the incidence channel.
- *Inputs:* `dP(t)` (D1), `η_r` (param per region), `κ` (param).
- *Output:* `dGDP_r(t)`.

**D3. Terms-of-trade transfer (optional, sharper)**
`transfer_r(t) = (Poil(t) − P0) · net_imports_r`
- *What it does:* the real-income transfer from importers to exporters — the distributional/incidence face of the shock, by region.
- *Inputs:* `Poil(t)` (C3), `net_imports_r` (data).
- *Output:* `transfer_r(t)`.

---

## Parameters (banded defaults — refine on calibration)

| Param | Meaning | Default / band | Source basis |
|---|---|---|---|
| `B_floor` | operational minimum | **estimate**, refine | Cushing ~20 Mbbl op-min cited; line-fill + tank-bottoms |
| `B(0)` | starting drawable buffer | wide band (~1–2 Bbbl global drawable) | EIA/IEA/JODI |
| `D_base` | baseline global demand | ~102–103 mb/d | IEA/EIA STEO |
| `P_und` | undisrupted supply | derive from baseline less Hormuz-routed | OPEC/IEA |
| `T_now` | current throughput | ~50% pre-war within 30d | Kpler (AIS) |
| `T_ceiling` | benign throughput ceiling | ~85–90% pre-war (< 100%) | S1 refinement |
| `demining_days` | central-channel gate | ~40–50 days | ClearView/GEF |
| `P_fast/P_slow/τ_fast/perm_loss` | restart curve | **band widest** | ME cut >11 mb/d May (EIA); ClearView |
| `BP_ceiling` | bypass capacity | ~9 mb/d (Petroline ~5 + ADCOP ~1.8) | CRS/open |
| `BL_stock(0)` | backlog | ~150M+ bbl | analyst (Piper Sandler) |
| `ΔD_base` | demand haircut | ~1 mb/d | EIA 2026 revision |
| `ε` | demand elasticity | 0.02–0.10 | literature |
| `η_r` | oil-GDP elasticity | banded, per region | Hamilton-type |
| `κ` | Kilian supply multiplier | >1, banded | Kilian |
| `a` | scarcity-premium scale | banded | fit/judgment |
| `P0` | pre-shock price | ~$72/bbl | pre-crisis Brent |

---

## Data requirements

### 1. Live / updating series the model consumes

| Variable | Series | Primary source | Frequency / latency | Access |
|---|---|---|---|---|
| Buffer (US) | Commercial crude, SPR, Cushing | EIA Weekly Petroleum Status Report | weekly, ~5-day lag | **free** |
| Buffer (global) | OECD/commercial stocks, days-of-cover | IEA Oil Market Report | monthly, lagged | headlines free / **paid** |
| Buffer + balance (global) | Production, demand, stocks by country | JODI | monthly | **free** |
| Throughput `T` | Hormuz transits & barrels | AIS trackers — Kpler, Vortexa, Lloyd's List Intelligence, TankerTrackers, Windward | daily / near-real-time | mostly **paid** (cheaper tiers exist) |
| Backlog `BL` | Floating storage | Kpler / Vortexa (AIS-derived) | near-real-time | **paid** |
| Production `P_gulf` | Gulf output | OPEC MOMR, IEA, EIA STEO + infer from exports (AIS) | monthly (lagged); nowcast from exports | free / paid |
| Bypass `BP` | Petroline/ADCOP utilization; Fujairah stocks | Kpler loadings; S&P Global Platts Fujairah data | weekly-ish | **paid** |
| Demand `D` proxy | US products supplied; refinery runs | EIA WPSR | weekly | **free** |
| Price `Pmarket` + curve | Brent/WTI spot + futures term structure | ICE / CME; mirrored on EIA, FRED | daily / real-time | **free** |
| Implied vol | OVX (oil VIX) | CBOE / FRED | daily | **free** |
| Freight (risk proxy) | **TD3C** Arabian Gulf→East Asia VLCC | Baltic Exchange | daily | partly paid, widely reported |

### 2. Static / calibration inputs (set once, band)

`ε`, `η_r`, `κ` (literature); `B_floor` (engineering estimate); `BP_ceiling`, `demining_days`, `BL_stock(0)`, `net_imports_r` (CRS / EIA / open sources). See parameter table.

### 3. Data the model must CONSTRUCT (no clean feed — the real gaps)

- **Global net draw rate `G(t)`** — *not published daily anywhere.* US is weekly (EIA, precise); global is monthly/lagged (IEA/JODI). So the live draw must be **nowcast** from the balance — production (inferred from AIS exports) + throughput (AIS) − demand (proxies) — and **validated against the lagged authoritative stocks** when they print. This triangulation is the core data-engineering task.
- **China reserves** — China publishes no SPR figure; estimate from satellite tank-farm imagery (Kayrros / Ursa / Orbital Insight, paid) or Kpler-implied (imports − runs − apparent demand). Treat as a banded estimate.
- **War-risk insurance premium** — a key real-time risk signal with **no clean public feed.** Available via Lloyd's List (paid trade press), LMA statements, and the **JWC Listed-Areas status** (public, near-binary). Use the JWC listing as the free signal and trade-press quotes (~0.125–0.2% pre-crisis → 2.5–5% in-crisis; ~$0.8–2M per VLCC voyage) as the level. Flag as a gap; the freight series (TD3C) is the best free real-time proxy for the same stress.
- **Operational floor `B_floor`** — an estimate, not a reported number; refine from pipeline line-fill and tank-bottom engineering figures.
- **Near-real-time production** — reported monthly with lag; infer current levels from export (AIS) plus domestic-consumption estimates.

---

## Outputs the model emits

1. **Buffer trajectory** `B(t)` to the floor, with `min_margin`.
2. **The race:** `time_to_floor` vs `time_to_recovery`, and `breach` (true/false).
3. **Net supply shock** `G(t)` — physical (mb/d) and as `shock(t)` (% of demand).
4. **Fundamentals price** `Poil(t)`, and optionally `premium(t)` vs market.
5. **Output drag** `dGDP_r(t)` and terms-of-trade `transfer_r(t)` by region.

All conditional and banded — report ranges driven by the parameter bands (above all the production-restart curve), never a single point.

---

## MVP simplifications (this build)

Single benign scenario; one reserve bucket with one floor (no tiers, no decaying release cap — they don't bind when the draw is modest); flat demand haircut (no `ε` feedback loop yet); single global `η` plus one or two regional splits; no Monte-Carlo, no event tree, no capability node, no adverse branch. Those are the next layer — the equation contracts here are written so they bolt on without rework: the throttle `θ` enters through `T(t)`'s ceiling/rate, the tree supplies scenario weights, and Monte-Carlo wraps the parameter bands.
