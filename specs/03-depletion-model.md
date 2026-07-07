# Hormuz Reserve-Depletion Model — Model Spec (agent build brief)

*A stock-flow depletion simulation. A global reserve buffer drains toward an operational floor; the question is whether supply inflow recovers before the buffer breaks. Two scenarios are parameter sets over the same engine. The headline output is a tipping threshold: the combination of throttle intensity and production lag at which reserves hit the floor before flows recover.*

---

## How to read this brief (the flexibility contract)

Each module below gives four things, in two tiers:

- **Fixed (the contract you preserve):** *Purpose* (why the step exists, what it does, where it sits in the chain), *Requirements* (what it must accomplish), and *Inputs/Outputs* (the interface, so modules compose).
- **Flexible (yours to decide):** *Possible approach* — a suggested method only. Choose your own functional forms, solver, and sampling. You may restructure a module's internals, or split/merge steps, if it improves rigor — **as long as the I/O contract holds and the discipline holds:** every parameter ships with a source tag and an uncertainty band, and every module carries sanity-check assertions that fail loudly (values outside physical bounds, reserves below zero, supply exceeding capacity ceilings).

### The chain in one paragraph

Net flow = effective supply − demand. Net flow drains or refills a **tiered reserve buffer**; the **operational floor** of that buffer is the detonation line. **Effective supply** is the *binding constraint* — `min(production, throughput)` — plus bypass capacity, plus a temporary destocking term that must be kept separate from sustainable flow. **Demand** is price-elastic (a stabilizing feedback) plus a two-directional China swing. The race is *buffer-to-floor* against *supply-to-recovery*; the **threshold** is where those two cross.

---

## Module 0 — Scenario parameter vector

**Purpose.** The single exogenous control surface. Everything downstream is conditioned on this vector; the two scenarios are just two settings of it. Isolating it here means the rest of the model never changes between scenarios — only this does.

**Requirements.** Encode every lever the scenarios differ on as a named, time-aware parameter with a band.

**Inputs (the levers).** Throttle intensity `θ(t)` ∈ [0,1] and throttle duration; production-restart parameters (fast-fraction, slow-fraction, restart rate, permanent-loss); demining timeline; confidence/war-risk path; China mode (drawdown ↔ replenish, with magnitude); settlement-at-day-60 (boolean → resets θ and confidence); second-chokepoint flag (Bab el-Mandeb); and `escort_guaranteed_flow` — the contested "US controls Hormuz" claim, entered here as a *swept parameter bounded by the bypass ceiling*, not an assumption.

**Outputs.** A parameter object consumed by all modules.

**Possible approach.** Plain config object / dataclass. Time-varying levers as step or ramp functions. Flexible.

---

## Module 1 — Reserve buffer (the state variable)

**Purpose.** The stock that drains — the thing the whole model is watching. Reserves are *not* one bucket: the floor that matters is operational, because below line-fill and tank-bottoms the system physically cannot move oil. This module also encodes that the buffer's *release rate decays as it empties*, so the break arrives before zero.

**Requirements.** Represent tiered stocks (operational/working, commercial, strategic); track each over time; encode the operational floor; and represent the maximum achievable release rate as a declining function of remaining stock. Emit a "floor breached" event and the time it occurs.

**Inputs.** Current inventory by tier (EIA / IEA / JODI); operational-minimum estimates (line-fill + tank-bottoms — flag as an estimate to refine from pipeline/terminal data); the IEA drawdown-rate profile (high for ~2 months, then decaying).

**Outputs.** Buffer level by tier over time; current max-achievable release rate; `floor_breached` flag and `time_to_floor`.

**Possible approach.** A depleting stock with a state-dependent drawdown cap; tiers either cascade (draw strategic last, operational protected) or collapse into one effective curve with a hard floor. Your call.

---

## Module 2 — Supply inflow (the binding-constraint engine)

**Purpose.** The inflow side, and the model's sharpest single idea: throughput without production is empty, production without throughput is stranded — so effective supply is the *minimum* of the two, not either alone. It also separates *sustainable* flow from a *temporary* backlog-release that will step down when the queue clears.

**Requirements.** Produce effective sustainable supply, the temporary destocking stream *separately*, and a label at each step for which constraint binds (production-limited vs throughput-limited).

**Sub-components (compose as you see fit):**
- **2a Production restart** — a *curve with hysteresis*, not a number: a fast component (undamaged shut-in, days-to-weeks) and a slow/permanent component (damaged fields, quarters-to-years). This is the loosest, most consequential parameter — the band lives here.
- **2b Throughput capacity** — gated by demining timeline (hard capacity ceiling), confidence/war-risk (soft throttle), and Iranian permission `θ`.
- **2c Bypass** — capacity-capped (~9 mb/d), and note Gulf spare capacity is itself stranded behind the chokepoint, so spare isn't a free buffer here.
- **2d Temporary destocking** — the one-time backlog release (~150M+ barrels of stranded crude), tracked apart from production so the model knows when supply "steps back down."

**Inputs.** Pre-war production baseline; damage/shut-in estimates; restart timelines (ClearView-type); demining timeline and mine count; throughput-recovery projections (Kpler-type); war-risk premia and owner-confidence indicators; bypass capacities; backlog volume.

**Outputs.** `effective_supply(t)` (sustainable); `destocking(t)` (temporary); binding-constraint label per step.

**Possible approach.** Parametric restart curve (logistic or piecewise for fast/slow); throughput = capacity_ceiling × confidence_multiplier × (1 − θ); bypass as a capped additive. Forms are yours.

---

## Module 3 — Demand outflow (endogenous, with the China swing)

**Purpose.** The outflow side. Demand destruction is *not* an exogenous input — it's price-elastic, which makes it a stabilizing feedback that lengthens the runway. And China is not simply "re-entry = more demand": holding ~1bn barrels of reserve and taking ~⅓ of Hormuz oil, it can drain its own stocks (easing the balance) or replenish hard (tightening it). It's the biggest swing, and bidirectional.

**Requirements.** Demand as a function of price (elastic), plus a China module that can subtract from or add to the global balance depending on mode.

**Inputs.** Baseline demand; short-run price elasticity (banded, ~[0.02–0.10]); demand-revision references (EIA); China reserve level, import share, and mode parameter.

**Outputs.** `demand(t)`; net China contribution to the balance.

**Possible approach.** `demand = baseline × (P/P₀)^(−ε)` with ε banded; China as a ± term set by mode. Refine as needed.

---

## Module 4 — Balance integrator + price decomposition

**Purpose.** Closes the loop and produces the price bridge. Net flow (supply − demand) is what actually drains or refills the buffer (feeding Module 1), so this is where the system becomes dynamic. It also turns the simulated physical balance into a *fundamentals-implied price*, whose gap from the market price is the premium — making this model the fundamentals engine the mispricing thesis needed.

**Requirements.** Each step: compute net flow, update the buffer, derive a fundamentals price from the balance, and compute `premium = market_price − fundamentals_price`.

**Inputs.** Module 2 supply, Module 3 demand, Module 1 buffer state, observed market price, the balance→price mapping (elasticity-based).

**Outputs.** `net_flow(t)`; the buffer trajectory (loop closed); fundamentals-price band; premium series.

**Possible approach.** Inverse-demand / scarcity mapping from the balance to price; band it because ε is small. Mapping is yours.

---

## Module 5 — Threshold engine (the output)

**Purpose.** Where the finding is produced. Running the assembled model once gives one trajectory; the point is the *boundary* — across the uncertain parameters, where does "buffer survives" flip to "buffer breaks"? Because the decisive parameter (production restart) is genuinely uncertain, the answer must be a distribution, not a date.

**Requirements.** Simulate across parameter ranges; for each run compute `time_to_floor` and `time_to_recovery`; locate the tipping surface where they cross; and Monte-Carlo the uncertain parameters to yield a *probability* of floor-breach per scenario.

**Inputs.** The assembled model (M1–M4); parameter ranges/bands from M0; the two scenario definitions.

**Outputs.** Distribution over `time_to_floor`; the tipping surface over (throttle-duration × throttle-severity × production-lag); a single headline threshold per scenario; P(breach) per scenario.

**Possible approach.** Parameter sweep + Monte-Carlo; use more efficient sampling (Latin hypercube, Sobol) if you prefer. Yours.

---

## How the model finds the threshold (plain terms)

Think of it as a **race between two clocks.**

- **Clock A — time to break:** how long until reserves drain to the operational floor. Set by the *gap* (how far demand exceeds effective supply) and how fast the buffer can drain to cover it. Bigger gap → shorter clock.
- **Clock B — time to relief:** how long until effective supply recovers enough to close the gap. Set by how fast production restarts and demining/throughput reopens capacity.

If **B rings first**, the wires were cut in time — flows recover, the buffer stabilizes, crisis contained. If **A rings first**, the fuse detonates — reserves hit the floor while supply is still short, producing rationing, allocation, refinery run-cuts, and price spiking to whatever clears demand.

The **threshold is the dead heat** — the conditions where both clocks ring together. The model finds it by turning three dials and watching the outcome flip:
- **How long Iran throttles** (duration) → lengthens Clock B.
- **How hard Iran throttles** (severity) → widens the gap, shortens Clock A.
- **How badly production lags** (mishaps/damage) → both widens the gap *and* lengthens Clock B.

Sweep the dials; the surface where "contained" becomes "breaks" is the threshold. The headline is one sentence — *"the system absorbs up to ~X weeks of throttling, or a production shortfall of ~Y mb/d, before reserves hit the floor; past that, the outcome is Z"* — and because the production dial is the uncertain one, you report the *probability* of breach per scenario, not a single date.

---

## The two scenarios (settings of Module 0)

| Lever | Scenario 1 — wires cut | Scenario 2 — fuse detonates |
|---|---|---|
| Production restart | Fast; damage limited; on-curve | Stalled; damage + no investment under renewed conflict; large permanent-loss |
| Demining | Pursued urgently, on schedule | Stalls / deprioritized amid conflict |
| Throttle `θ` | Falls to a residual **floor > 0** (Iran retains leverage), not to zero — set by the capability spec's benign θ-floor | High and sustained |
| Confidence / war-risk | Rebuilds *incompletely*; an uncertainty premium persists, owners return slowly | Collapses; owners stay out |
| China mode | Neutral-to-drawdown (eases balance) | Replenish (tightens balance) |
| Settlement at day 60 | Reached | Fails |
| Second chokepoint | Off | Bab el-Mandeb in play; Red Sea reroute Houthi-compromised |
| Escort-guaranteed flow | Secondary (flows recovering, but to a sub-pre-war ceiling) | Tested hard, bounded by bypass ceiling |

> **S1 is not full normalization.** Because Iran retains leverage, S1's throughput ceiling sits *below* pre-war and a residual uncertainty premium deters shipping short-to-medium term. The supply-inflow module (M2) should cap S1 recovery accordingly, drawing θ-floor and ceiling from the capability spec rather than assuming a return to 100%.

---

## Calibration anchors (sourced, banded — refine on build)

- **Buffer / floor:** US crude inventories at multi-decade lows, Cushing below operational minimums (EIA). Operational floor = line-fill + tank-bottoms — *estimate; refine from pipeline/terminal data.*
- **Drawdown profile:** ~25 mb/d achievable for ~2 months, then declining, exhaustion ~6 months (IEA, via CRS).
- **Bypass ceiling:** ~9 mb/d combined pipeline capacity vs ~20 mb/d normal strait throughput (CRS / open sources).
- **Production:** Middle East output cut >11 mb/d in May (EIA). Restart shape: undamaged shut-in days-to-weeks; pre-war output multiple quarters-to-years (ClearView-type).
- **Throughput / demining:** ~50% of pre-war transit within 30 days absent setbacks (Kpler); central channel mined (~80 mines, ~40–50 days to clear); confidence gate — major operators decline transit until proven safe in practice.
- **Destocking:** ~150M+ barrels of stranded crude released by the deal (analyst estimate) — temporary, not production.
- **Demand:** short-run price elasticity ~[0.02–0.10]; 2026 global demand already revised down ~1.1 mb/d (EIA). China ~1bn barrels reserve, ~⅓ of Hormuz oil — bidirectional swing.

---

## Output & deliverable

Per scenario, conditional and banded (never a single blended number): the buffer trajectory to the floor, `time_to_floor` vs `time_to_recovery`, the tipping surface, and P(breach). Lead public claims on the tight quantities (buffer levels, drawdown ceiling, bypass capacity, demining timeline); explicitly band the loose one (the production-restart curve), where the honest uncertainty concentrates. The fundamentals price from Module 4 doubles as the physical-side input to the price-decomposition / mispricing analysis — same apparatus, two ends.
