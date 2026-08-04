# Model Logic — a mechanism trace by shock timeline

**Method.** Every mechanism claim below cites the file and line range that implements it, read directly from the code on this branch (`crisis2`) at the time of writing. Where a spec document (`specs/`) or `CLAUDE.md` describes a mechanism the code does not implement, or implements differently, that is stated as a **divergence** and the code is treated as authoritative. Three tags are used throughout and never blurred:

- **PROJECTED** — the model computes this forward from state and parameters as the simulation runs.
- **SCENARIO** — a human sets this (a config choice, a named policy path, a branch overlay); the model does not forecast it.
- **OBSERVED** — read from data (EIA, IEA, press, a prior model snapshot treated as a fixed anchor) and held fixed or persisted, not recomputed.

Every variable is named once in plain language on first use, then referred to by that name.

---

## §1. Where the model starts (day 0 = 2026-07-09)

The simulation clock is pinned explicitly: `CRISIS2_DAY0 = datetime.date(2026, 7, 9)` (`src/spr.py:42`), and `src/model.py`'s own date formatter reproduces the same anchor: `datetime.date(2026, 7, 9) + datetime.timedelta(days=model_day)` (`src/model.py:1347-1348`). The model does **not** simulate the crisis from its outbreak. `predictions/crisis2_init_state.json` records that the state it hands to the new engine is the output of running the *old* (pre-crisis-2.0) benign engine forward 133 days from a 2026-02-25 origin, to a snapshot dated 2026-07-08 (`crisis2_init_state.json:4-7`) — the new clock's day 0 (July 9) begins from the end of that old-clock day 133. Put plainly: **day 0 is not the war's start, it is a measured/derived position 133 days in**, and everything before it is off-screen.

What "frozen in" means concretely — `src/model.py:687-710` reads five values out of `params.yaml`, all of which trace back to that one JSON snapshot, and falls back to the ordinary (non-crisis) defaults if any is absent:

| Quantity | Plain name | Tag | Value | Source |
|---|---|---|---|---|
| `B_init` | commercial buffer starting level | OBSERVED (frozen anchor) | 1228.98 Mbbl | `crisis2_init_state.json` → `params.yaml:80-88`, read at `src/model.py:696` |
| `B_taper_ref` | buffer "full tank" reference for the deliverability taper (§5) | SCENARIO (fixed assumption) | 1800.0 Mbbl | the *original* v1.0 pre-crisis B₀, deliberately **not** re-initialized to the depleted level (`params.yaml:92-99`), read at `src/model.py:697` |
| `delta_D_price_init` | already-accumulated price-driven demand destruction | OBSERVED (frozen anchor) | 0.355 mb/d | `crisis2_init_state.json` → `params.yaml:164-171`, read at `src/model.py:707` |
| `P_gulf_init` | Gulf production level at day 0 | OBSERVED (frozen anchor) | 5.459 mb/d | `crisis2_init_state.json` → read by `src/recovery.py:120-123` |
| `cape_remaining` | Cape-of-Good-Hope in-transit pulse still outstanding | OBSERVED (frozen anchor) | 84.73 Mbbl | direct integration of the old pulse formula, cross-checked against the spec's own hand arithmetic (`crisis2_init_state.json:38-47`, "CONFIRMED... no discrepancy found") |

Two of the depleting-ledger anchors are **not** simple carry-forwards of the old model's own output — they are externally corrected:

- `iea_committed_stock` = **104.0 Mbbl** (OBSERVED, external override) — the raw old-model value was 158.8 Mbbl, but `crisis2_init_state.json:49-56` records that this was replaced with the IEA's own July 2026 OMR figure (124 Mbbl at end-June) rolled forward 11 days at the modeled draw rate. This is the one point in the init state where an external, independently-published number supersedes the internal model's own arithmetic.
- `china_reserve_stock` = **185.6 Mbbl** (OBSERVED, frozen anchor, low confidence) — carried forward from the old model's own run with **no** external cross-check; `params.yaml:400-408` still tags it `observability: unobservable`.

**What this buys:** the new engine starts from a state that already reflects 133 days of shut-ins, backlog exhaustion, and partial depleting-ledger drawdown, without re-deriving any of that machinery — the specs/06 Module 0 build treats this as "re-initialization," not a restart. **What it costs:** every one of these five anchors is a single point estimate from one prior run (or, for `iea_committed_stock`, one external report) with no independent day-133 verification against, e.g., a raw EIA print for that exact date — an error in the old 133-day run (a parameter that has since been re-sourced, or a mechanism since cut, such as the old `eia_steo` price mode) propagates silently into day 0 and is never re-checked. `china_reserve_stock` in particular is carried forward with **no** external check at all, unlike the IEA figure.

---

## §2. How much oil is missing, and how that changes over time

### The corridor gate

Effective supply is `S(t) = P_und + gulf_to_market(t) + BL(t)` (`src/buffer.py:117-127`, "A1"), where `gulf_to_market(t) = min(P_gulf(t), T(t) + BP(t))` (`src/buffer.py:106-114`). The docstring is explicit about why this is a `min`, not a sum: **bypass capacity (`BP`) is a route around the strait, not a second source of oil** — the same barrels reach market either through the strait (capacity `T`, "corridor throughput") or around it via pipeline (capacity `BP`, "bypass"), but never more barrels than were actually produced in the Gulf (`P_gulf`), and never more than the two routes' combined capacity can carry. Confirmed by direct execution (see below): at every day tested, `P_gulf` (≈5.0–5.5 mb/d) sits far below `T(t) + BP(t)`, so the corridor gate is **production-binding**, not corridor-binding, for the entire run under current parameters.

| Term | Plain name | Tag | Mechanism |
|---|---|---|---|
| `P_gulf(t)` | Gulf production | PROJECTED (deterministic function of `t` and fixed params — not fit to incoming data) | `src/recovery.py:96-154` — starts at the OBSERVED `P_gulf_init` anchor, subtracts a further **deterioration** term that ramps to a peak additional 0.6 mb/d shut-in by `shutin_peak_day`=155 then decays (`SHUTIN_DETERIORATION_MBD`, `src/recovery.py:48,125-135`), and would add a "fast" and "slow" recovery term only once `t` passes `recovery_onset_day` |
| `T(t)` | corridor throughput | PROJECTED (deterministic function of `t`) | `src/recovery.py:51-93` — starts at `T_now_crisis2 * T_prewar` and, once `t ≥ demining_days`, ramps exponentially toward `T_ceiling * T_prewar` with time constant `T_rate` |
| `BP(t)` | bypass pipeline capacity | PROJECTED (deterministic function of `t`) | `src/recovery.py:157-159` — linear ramp from `BP_now` to `BP_ceiling` at rate `BP_rate` |
| `P_und` | non-Gulf ("understrait") supply | SCENARIO (fixed constant unless a scenario overlay changes it) | `params.yaml:770-778`, value 84.5 mb/d — the CPC/Kazakhstan overlay (`src/model.py:358-371`) is the only thing that moves it, and it is not applied by default |
| `BL(t)` | floating-storage backlog release | PROJECTED | `src/buffer.py:140-156` — drains at a fixed rate until the stock (`BL_stock_0`) is gone; already at 0 by day 0 (§1) |

**Divergence, verified by direct execution.** `config.yaml:11-16` and the crisis-2.0 spec both describe the live default (`crisis2_baseline`) as holding corridor throughput *flat* — achieved in `src/model.py:apply_scenario_branch` (lines 424-425) by overriding `demining_days` to the same far-future sentinel (`9999.0`) that already freezes production. But `main()` (`src/model.py:985-1157`) **never calls `apply_scenario_branch`** — only `validation/*.py` scripts do (confirmed by grep: the only call sites are in `escape_sensitivity.py`, `escape_sweep.py`, `price_feedback.py`). The primary `result` run therefore uses `params.yaml`'s literal, un-overlaid `demining_days = 45` (`params.yaml:877-880`). Executing `throughput_T` directly against the live params confirms the consequence:

```
day    T(t) mb/d    P_gulf(t) mb/d   T(t)+BP(t)   gulf_to_market
  0        1.00           5.459          9.80          5.459
 45        1.00           5.285         10.00          5.285
 90        8.11           5.111         17.11          5.111
180       13.82           5.029         22.82          5.029
365       15.85           5.423         24.85          5.423
```

So corridor throughput is **not** frozen in the code path `make run` actually executes — it ramps from 1.0 mb/d toward the 16.0 mb/d ceiling (`T_ceiling`×`T_prewar`) starting day 45, exactly the throughput-recovery behavior the baseline branch is supposed to suppress. It is currently **inert on every headline output**, because `gulf_to_market` stays production-bound at `P_gulf(t)` regardless — bypass capacity alone (`BP_now`=8.8) already exceeds Gulf production, so the corridor's own capacity never becomes the limiting factor (this is the identical "wide band, zero leverage" pattern `docs/DATA_ROADMAP.md` §1b documents for `T_now_crisis2`'s own uncertainty band). But it is a live, unflagged gap between the documented mechanism and the code path that actually runs, not a hypothetical — confirm whether `main()` should call `apply_scenario_branch(params_unified, config["scenario_branch"])` before treating the primary result as reflecting the intended frozen-corridor baseline.

**Does the model forecast future Hormuz throughput?** Yes, in a narrow sense: `T(t)` is a deterministic curve fixed at day 0 and evaluated forward — it does not react to any incoming data, news, or price signal, so it is closer to a SCENARIO assumption dressed as a formula than a real forecast, but it is technically PROJECTED (computed forward from state) under the letter of the tag definitions. Given the divergence above, it is *currently* projecting throughput recovery even under the "no recovery" baseline label. **Does the model forecast whether other producers fill the gap?** No — `P_und` is a flat SCENARIO constant; there is no non-Gulf supply-response mechanism (no upward-sloping supply curve, no reaction to `P_mkt`).

### The four depleting cushions

Four finite pools drain over calendar time, independent of price and independent of each other's state (each is checked not to overdraw the others — `src/model.py:596-658`):

| Cushion | Tag | Starting level (day 0) | Drain mechanism | Exhaustion (live run, hidden-supply ON) |
|---|---|---|---|---|
| Floating-storage backlog `BL_stock` | OBSERVED anchor, PROJECTED drain | 0.0 Mbbl (already exhausted, §1) | `src/buffer.py:140-156` | day 0 |
| IEA committed stock | OBSERVED anchor (§1), PROJECTED taper | 104.0 Mbbl | linear taper below `iea_taper_cushion`=60 Mbbl, `src/model.py:751-777` | ~day 158 (practical, live run) |
| China reserve stock | OBSERVED anchor (§1, unverified), PROJECTED drain | 185.6 Mbbl | constant rate `(1-alpha)*china_import_drop`, `src/model.py:779-785` | ~day 115 (live run) |
| Cape in-transit pulse | OBSERVED anchor (§1), PROJECTED drain | 84.73 Mbbl | uniform rate, self-extinguishes, `src/recovery.py:211-238` | ~day 82 from day 0 (93/1.0333 Mbbl/day) |

All four are additive to `S(t)` only when `include_hidden_supply=True`, which is the crisis-2.0 default (`config.yaml:60-73`, `src/model.py:1032`). A minor code anomaly, not a mechanism divergence: `src/recovery.py:239` contains a dead `return 0.0` line after the function's actual `return` on line 237 — unreachable, harmless, but worth cleaning up.

---

## §3. How demand changes

Baseline global demand `D_base` = 102.5 mb/d (SCENARIO/OBSERVED constant, `params.yaml:756-763`, sourced to IEA/EIA STEO) is reduced by a fixed administrative-rationing offset before anything else happens: `effective_D_base = D_base - unmodeled_demand_rationing` (`src/model.py:683`), where `unmodeled_demand_rationing` = 0.9 mb/d (SCENARIO constant, `params.yaml:1242-1249`) represents government-mandated rationing abroad that the model does not simulate as a mechanism — it is subtracted once, up front, and never varies with `t`.

From that adjusted baseline, one term responds to price: **price-driven demand destruction**, `delta_D_price(t)`. Its target level is `price_elastic_demand_target` (`src/price.py:123-149`) — under the crisis-2.0 live form (`isoelastic`), `ΔD_target = D_base * (1 - (P_mkt/P0)^(-eps_h))`, a percentage response that saturates toward total demand rather than growing without bound (the `linear` form is retained only for the frozen benign scenario; `src/io.py:94-105` rejects it elsewhere). `eps_h` = 0.015 (SCENARIO/OBSERVED constant, band [0.008, 0.025], `params.yaml:140-148`) is **the constant elasticity matched at `P0`** — physically, it says a price roughly double the pre-war level destroys on the order of 1.5% of baseline demand at the margin near `P0`; the isoelastic form reuses the same number as a curvature parameter rather than a literal linear slope, deliberately diverging from the linear form at high prices (`src/price.py:126-140`).

The actual `delta_D_price(t)` does not jump straight to that target — it approaches it with a lag (`src/price.py:152-186`, "R3"): `ΔD(t) = ΔD(t-1) + (target - ΔD(t-1)) / lag_demand`, with `lag_demand` = 90 days (SCENARIO/OBSERVED constant, `params.yaml:152-159`). This is PROJECTED (computed each step from the previous step's own state), but it responds to only one input — `P_mkt(t)`, itself either a SCENARIO series or OBSERVED market data (§4) — and to nothing else: it does not know about the physical gap, the buffer level, or any other channel.

**What responds to anything, and what is fixed:** `delta_D_price(t)` is the only demand-side quantity that moves with the market price path; `D_base` and `unmodeled_demand_rationing` are both fixed SCENARIO constants for the whole run.

---

## §4. How price enters, and what the model does and does not say about it

Two distinct quantities are kept structurally separate in the code and must never be conflated:

**The market price path, `P_mkt(t)`** — SCENARIO/OBSERVED, never solved by the model. `compute_p_mkt` (`src/price.py:82-120`) is a pure dispatcher: under the live `futures_implied` mode, it calls `_piecewise_linear_price_path` (`src/price.py:50-79`) through anchor points read from `params.yaml`'s `futures_anchor_day_*`/`price_*` (assembled and sorted by `futures_implied_anchors_from_params`, `src/model.py:473-502`). Between anchors, price is linearly interpolated; **before the first anchor and after the last, the path is clamped flat** (`src/price.py:67-70`) — this is exactly the mechanism that produced the day-0–5 overstatement fixed in the most recent amendment (flat-backfilling at the day-6 anchor's price until a day-0 anchor was added). The current anchor set runs day 0 ($74.46, EIA spot) through day 18 ($90.83); every day after day 18 holds flat at $90.83 for the rest of the 365-day run — this is why the live run prints the identical $90.83 at both day 30 and day 90 (§6). **The model does not forecast market prices at any point** — this path is either a supplied scenario series (`exogenous` mode) or an externally observed futures/spot curve extended flat past its last data point, never a solved quantity.

**The required price, `P_star(t)`** — PROJECTED, solved every step. `solve_P_star` (`src/price.py:189-222`, "R7") inverts the same isoelastic demand-destruction form: given the raw gap and the currently deliverable buffer rate, it asks "what price would destroy exactly enough demand, by itself, to close what the buffer cannot cover?" It depends only on `G_raw`, `R_available`, `D_base`, `eps_h`, `P0` — **never on `P_mkt`**, so there is no circularity between the two prices.

**The dual guard, in plain terms.** A raw `P_star` number in this regime is enormous — the live run's day-0 value would be tens of thousands of dollars per barrel — because the gap the model is asking price alone to close (after the buffer's rate limit) is far outside anything the historical elasticity data (1979-81, 2008) was ever estimated on. `p_star_tag` (`src/price.py:266-287`) checks two conditions before allowing a `P_star` figure to be treated as a real dollar amount: (i) the implied demand-destruction fraction stays under 5% of baseline (`max_historical_demand_destruction_frac`, `params.yaml:2570-2578`), and (ii) `P_star` itself stays under $222/bbl 2026-real (`p_star_historical_max_real`, the 2008 all-time Brent settlement, inflation-adjusted; `params.yaml:2590-2597`). At every `eps_h` value in the sourced band, under current gaps, condition (ii) fires first — the price level itself, not the destruction fraction, is what leaves historical experience. Whenever either condition fails, `_format_p_star_for_humans` (`src/model.py:924-947`) forces the printed output to read `"ordinal (exceeds historical-experience range)"` and the reason — **the numeric value is never printed**, though it stays available in `StepState` for downstream code that needs it with its tag attached. The live run confirms this fires on **all** printed checkpoints (day 0, 30, 90) and on 92/92 days of the Q3 averaging window.

**What survives when `P_star` is ordinal:** `gap_price_clearable` (`src/price.py:290-306`) — the largest total gap (buffer coverage plus price-destroyed demand) that price could clear while staying inside the $222 ceiling. This is the citable cardinal quantity: the live run prints **4.17 mb/d** at day 0, falling to **2.91 mb/d** by day 90 as the buffer's own deliverable rate declines (§5). **The model does not say what price will be, and when `P_star` is ordinal it deliberately does not say what price *would need to be* either — only how much of the gap price could plausibly close.**

---

## §5. How the buffer draws down, and why the draw rate falls

The commercial buffer `B(t)` is drawn by whatever the price-elastic channel leaves uncovered (`G_resid`, "R4"), up to a rate-limited ceiling `R_available(t)` — anything above that ceiling becomes physical rationing, not a buffer draw (`draw_inventory`, `src/rationing.py:85-105`, "R6").

**Why the deliverable rate falls as stocks fall.** `available_drawdown_rate` (`src/rationing.py:25-82`, "R5") scales the maximum deliverable rate linearly with how full the buffer is: `R_available = R_max * (B(t) - B_floor_eff) / (B_ref - B_floor_eff)`, clamped to [0, R_max]. This is a logistics-physics stand-in — full tank farms can surge harder, a nearly empty system cannot — not a fitted curve. Two reference levels matter and must not be confused: `B_ref` (called `B_taper_ref` in params, fixed at the pre-crisis $1800 Mbbl level, §1) is the "100% full" denominator; `B(t)`'s own starting level (`B_init` = 1228.98 Mbbl, already well below `B_ref`) is where the run begins. Using the depleted starting level as its own denominator would silently read the buffer as artificially "full" — this is exactly the "fresh-buffer-trap" the split guards against (`src/model.py:687-696`). `B_floor_eff = B_floor_physical + political_reserve` (`src/rationing.py:14-22`) is 842.0 Mbbl (SCENARIO/OBSERVED, `params.yaml:104-112`) plus an unsourced political-reluctance margin resolved to a band-midpoint placeholder at runtime (`params.yaml:116-124`).

**The resulting decay, in arithmetic.** At day 0: `R_available = 7.0 * (1228.98 - 842.0) / (1800.0 - 842.0) ≈ 2.83 mb/d` before the political-reserve placeholder shifts it slightly (the live run's day-0 `gap_price_clearable` context implies an `R_available` near 2.5 mb/d, matching `crisis2_init_state.json`'s own registered 2.493 mb/d at the old-clock day-133 anchor). As `B(t)` falls toward `B_floor_eff`, the fraction — and therefore the deliverable rate — falls proportionally: specs/06 §7 documents (and this trace confirms) that under the crisis-2.0 baseline's sustained gap, the buffer is **rate-limited continuously from day 0 through day 365** (`covered == R_available`, physical rationing positive every day) — the live run's own `rationing_onset=0`, `onset_regime=stock-exhausted` confirms this directly. A structural consequence follows: because `R_available` is a pure function of `B(t)`, `B_floor_eff`, `B_ref`, and `R_max` — never of the supply-side configuration — the buffer's whole trajectory is **invariant** to whether the depleting ledgers (§2) run constant or exhausting, for as long as physical rationing stays positive. The live run's own trough figures confirm this exactly: "Buffer trough (unified)," "(IEA-only)," and "(constant IEA)" all print the identical **934 Mbbl @ day 365** (`src/model.py` run output).

**The SPR ledger** (`src/spr.py`) is a structurally separate, standalone module — not wired into `B(t)` or `R_available` at all, only into the US commercial-balance block (§6). Its own deliverability, `spr_deliverability(L) = nominal * haircut * g(L)` (`src/spr.py:54-90`), applies the same declining-with-level logic: `nominal`=4.4 mb/d (DOE design maximum) times a fixed `haircut`=0.61 (GAO-reported effective capability degradation) times a taper `g(L) = L/spr_taper_ref_level`. Two floors are modeled as named switches, not one blended threshold (`run_spr_ledger`, `src/spr.py:146-229`): **Switch A** (default) floors at `max(spr_floor_limited_drawdown, spr_operational_minimum)` = max(252.4, [250,300] placeholder) Mbbl — the statutory EPCA §161(h) floor, but clipped further by the physical cavern minimum whenever that sits higher; **Switch B** (`spr_emergency`) floors at the physical minimum alone, no statutory floor (EPCA §161(d)). The live run shows the `spr_current_pace` scenario path (0.643 mb/d requested draw, SCENARIO input) hitting its physical/legal floor by day 90 (`L=275.00 Mbbl`, `realized=0.000`, `shortfall=0.643 mb/d`) and staying there — the SPR ledger, unlike the commercial buffer, does reach a hard floor within the run.

---

## §6. What comes out, and what each output is conditional on

Every headline figure below is from the live `python -m src.model` run on this branch (crisis2, scenario=crisis2, p_mkt_mode=futures_implied, hidden_supply=ON — the config-default primary result).

| Output | Value | Conditional on |
|---|---|---|
| Day-0 raw gap (`G_raw - R_available`) | 3.43 mb/d | branch=crisis2_baseline (as-run, §2 divergence noted); supply config hidden-supply=ON; not conditional on P_mkt scenario |
| `gap_price_clearable`, days 0/30/90 | 4.17 / 3.65 / 2.91 mb/d | supply config hidden-supply=ON (via `R_available`); NOT conditional on `p_mkt_mode` (§4) |
| Buffer trough | 934 Mbbl @ day 365 | invariant to supply-ledger configuration (§5); IS conditional on `buffer_scope`=commercial (not tested against `all_reserves`, unavailable under crisis2, §7) |
| China reserve exhaustion | ~day 115 | `alpha`=0.5 placeholder (unsourced, band [0.3,0.7]); `china_reserve_stock`=185.6 Mbbl (unverified anchor, §1) |
| IEA practical exhaustion | ~day 158 | `iea_committed_stock`=104.0 Mbbl (externally corrected anchor, §1); `iea_taper_cushion`=60 Mbbl (unsourced estimate) |
| SPR floor crossing, `spr_current_pace` | day 101 (op_min=250) / never (op_min=275, 300) | `spr_scenario` (a named SCENARIO policy path, not a prediction, `src/spr.py:93-110`); `spr_operational_minimum` unsourced placeholder band |
| Weekly US total-crude balance | -7.392 Mbbl, band [-20.321, +10.171] | SPR-path-independent by construction (`weekly_registration_rows`, `src/us_balance.py:287-368`); commercial-only split IS SPR-path-conditional (halt/persistence/accelerated, three different commercial Δ figures) |
| Day-0 GDP effect (Module 3) | -0.060pp | branch=crisis2_baseline, p_mkt=futures_implied, supply=hidden-supply ON; **input is flagged `[INPUT ORDINAL]`** because it is built from `unavoidable_rationing`, itself downstream of the ordinal-tagged `P_star` regime (§4) |
| Day-90 CPI headline effect | +0.392pp | price_pct at day 90 (26.15%, computed off the flat-clamped $90.83 anchor past day 18, §4) — a mechanical consequence of the price path's own clamping, not an independent finding |

---

## §7. What the model does not do

- **No price forecast, at any point.** `P_mkt(t)` is always either an externally supplied scenario series or an observed price curve extended flat past its last anchor (§4) — never solved, never predicted. `docs/ARCHITECTURE.md`/specs/06 state this as a standing rule ("No P_mkt forecasts anywhere, including the Module 4 signal stub," `specs/06-us-crisis2-architecture.md:246`) and the code matches: no function in `src/price.py` produces a market-price *prediction*.
- **No forecast of the war, of a de-escalation date, or of throughput recovery as an event.** `apply_scenario_branch` (`src/model.py:390-447`) offers four named counterfactual overlays (baseline / corridor closure / throughput recovery / full de-escalation) that a human selects — none is triggered by any in-model condition. (Throughput's own curve is currently live by default regardless of branch selection — the §2 divergence — but it is a fixed function of elapsed time, not a response to any signal, so it is not a forecast of *when* de-escalation happens, only an unconditional ramp.)
- **No product block.** The US balance ledger is explicitly crude-only (`src/us_balance.py:1-6`); gasoline, distillate, and propane flows are entirely absent. The diagnosed reroute-into-products effect (crude exports fell even as global price pressure rose) is disclosed but not modeled (`specs/06-us-crisis2-architecture.md:337`).
- **No route-dependent transit lag.** A single scalar `lag_arrival` (45 days) is applied uniformly to all Gulf-origin barrels (`src/model.py:717`); there is no mechanism distinguishing a Hormuz-route cargo from a Suez/SUMED/Cape-rerouted one, so an observed 2026-07-25 Bab al-Mandab closure that produced real rerouting (not a volume loss) has no matching code path — `specs/06-us-crisis2-architecture.md:352-354` scopes the fix but it is not built.
- **The global engine has no weekly US-observable consumer.** `Module1Result.global_signal` is computed every run (`src/us_balance.py:76-93`, wired at `src/model.py:178`) but explicitly unconsumed — the one channel that would have connected it (a price-responsive export-pull term) was falsified by July 2026 data and cut (`src/us_balance.py:36-46`). The weekly US grading spine and the global rationing-race findings run on two different, disconconnected cadences (weekly vs. monthly/quarterly) — an accepted design, not a defect, per `specs/06-us-crisis2-architecture.md:350`.
- **No supply response to price.** `P_und`, and every Block B recovery curve, is a function of elapsed time only — none reads `P_mkt` or the gap. There is no upward-sloping non-Gulf supply curve.
- **No behavioral or game-theoretic modeling of any actor** (Iran, Gulf states, the US, OPEC+). Scenario branches are analyst-selected overlays, not equilibrium outcomes of any decision process.
- **No uncertainty propagation inside `run_simulation` itself.** The core loop runs once, at whatever central parameter values are passed in; bands in `params.yaml` are static intervals used by external sweep scripts (`validation/sensitivity.py`, `validation/robustness.py`, `validation/escape_sweep.py`), never a built-in Monte Carlo or distributional output.
- **No CFTC/positioning signal.** Module 4 (the signal layer) is a documented stub only (`specs/06-us-crisis2-architecture.md:141`), not built; no file in `src/` reads futures positioning data.
- **No `all_reserves` (strategic+China upper bound) figure under the live scenario.** `main()` explicitly prints an UNAVAILABLE line under `scenario="crisis2"` rather than a stale benign-vintage number (`src/model.py:1081-1094,1175-1183`) — the bracket exists in code (`apply_buffer_scope`, `src/model.py:324-347`) but is gated off pending a real epoch-alignment sourcing task.
- **No revenue, fiscal, or producer-state modeling.** Module 3's GDP/CPI channels are US-side reduced-form pass-throughs only (`src/output.py`); nothing tracks producer income, sanctions effects, or state budgets.
- **No adjustment of `unmodeled_demand_rationing` or `eps_h` over time.** Both are fixed constants for the entire 365-day run (§3) — the model does not model administrative-rationing policy loosening or tightening as the crisis evolves.

---

## §8. Data inventory

Sorted by dependency weight (how many headline findings a param's uncertainty actually moves), not alphabetically — drawing directly on `docs/DATA_ROADMAP.md`'s own finding-leverage ranking, cross-checked against `params.yaml`.

| Quantity | Value | Source | As-of | Tier | Tag | Findings depending on it |
|---|---|---|---|---|---|---|
| `perm_loss` | 0.4 mb/d, band ±1250% | EIA/ClearView facility assessments | 2026-06 | press/estimated | SCENARIO | The escape-sweep's dominant risk — at band ceiling, prevents `full_de_escalation`'s escape entirely within the model horizon (`DATA_ROADMAP.md` §1a); currently Tier-B inert under the live baseline |
| `us_crude_exports_wow_volatility_mbd` | ±0.75 mb/d discretionary | derived, this repo | 2026-08-02 | estimated | SCENARIO band | 59.2% of the operative weekly WPSR registration band's width (`DATA_ROADMAP.md` §1a) |
| `tau_fast` | 75 days, band [45,120] | ClearView/EIA restart estimates | 2026-06-30 | estimated | SCENARIO | 116-day escape-date swing in the escape sweep — the single largest of the four swept dimensions; Tier-B (inert under `crisis2_baseline`) |
| `alpha` | null → 0.5 placeholder, band [0.3,0.7] | unobservable, no proxy identified | — | unobservable | SCENARIO placeholder | 77-day escape-date swing; governs the China exhaustion date directly (~day 115, §6); the single highest-leverage TRUE unobservable in the repo |
| `lag_arrival` | 45 days, band [30,75] | EIA STEO / earnings calls | 2026-06-30 | estimated | SCENARIO | 50-day escape-date swing; Tier-B (verified zero effect on baseline output — a time shift on a frozen curve changes nothing) |
| `iea_committed_stock` | 104.0 Mbbl | IEA July 2026 OMR, rolled to epoch | 2026-07-10 | observable, externally corrected | OBSERVED (§1) | IEA exhaustion date (~day 158); the buffer trough is invariant to it (§5), but the ledger-cascade report is not |
| `T_now_crisis2` | 0.05 frac, band ±200% | Lloyd's List/VesselTracker, vessel-count only | 2026-06-30 | observable, count-not-volume | OBSERVED | Real leverage on the daily gap magnitude every day; **zero** leverage on the branch-d escape date (corridor never binds, §2) |
| `spr_operational_minimum` | null, band [250,300] | press relay only (OilPrice) | 2026-07-28 | press-relay | SCENARIO placeholder | Determines whether Switch B (emergency) unlocks any barrels beyond Switch A — only in the narrow [250,252.4) sliver (§5) |
| `p_star_historical_max_real` | $222/bbl 2026-real | Brent 2008 peak, CPI-deflated | 2026-07-24 | primary | SCENARIO/OBSERVED anchor | The dual guard's binding condition at every sourced `eps_h` (§4) — determines whether ANY `P_star` citation is permitted |
| `spr_current_pace` | 0.64275 mb/d, band [0.426,0.881] | EIA WPSR, 4 primary weekly rates | 2026-08-02 | observable | SCENARIO | Only the `spr_current_pace` SPR path reads it; moves the 250-floor crossing by exactly 1 day (§5) |
| `P0` | $72.00, band [70,75] | "pre-crisis Brent," no primary monthly figure pinned | — | OPEN ADJUDICATION | SCENARIO | Rescales every isoelastic solve in the model; two candidate anchors ($66.60 Jan, contaminated $70.89 Feb) sit below it, unresolved (`specs/06 §7`) |
| `eps_h` | 0.015, band [0.008,0.025] | channel-decomposed literature back-out | 2026-07-02 | estimated | SCENARIO | Governs both `delta_D_price`'s target and the dual guard's condition (i); band swept in `validation/sensitivity.py`, not in the escape sweep |
| `B_taper_ref` | 1800.0 Mbbl | old v1.0 pre-crisis B₀, deliberately not re-initialized | 2026-02-01 | estimated | SCENARIO | Denominator of `R_available`'s entire taper (§5) — the buffer's rate-limited-every-day finding depends on this staying at the pre-crisis (not the depleted) level |

---

## §9. Calibration — what would make this better

Grounded in `docs/DATA_ROADMAP.md`'s own ranking, cross-checked against the sensitivity/escape-sweep evidence actually in the repo.

1. **`alpha` (China demand-vs-reserve split) needs SOURCING, not building.** It is the repo's own documented "single highest-leverage TRUE unobservable" (`DATA_ROADMAP.md` §2 entry 4) — no free proxy resolves it even in principle; only a satellite-derived tank-farm fill-level read at named Chinese sites would convert it from a genuinely unobservable partition coefficient into a measured one. The escape sweep shows a 77-day date range from this one param's band. **Test:** does a satellite fill-level read, cross-checked against the concurrent customs total, land inside or outside the current [0.3, 0.7] band? Agreement with `DATA_ROADMAP.md`: full agreement, this is that document's own entry 4.

2. **`perm_loss`/`tau_fast`/`P_fast`/`P_slow` need SOURCING, gated on a real trigger, not acquired now.** All four are verified (`DATA_ROADMAP.md`'s Tier-B verification table) to move **zero** baseline output under `crisis2_baseline`, across their full bands — `recovery_onset_day` sits at the `9999` sentinel, so the recovery formula they feed never executes. `perm_loss` alone, at its band ceiling, prevents the `full_de_escalation` branch's escape entirely within the model horizon — the escape sweep's dominant structural risk, but inert until a real de-escalation trigger fires. **Test:** does a confirmed facility-damage assessment (not merely a strike report) exist for the specific Gulf terminals this param aggregates? Agreement: full agreement.

3. **The §2 throughput-freeze divergence needs BUILDING (a one-line fix or an explicit decision), not sourcing.** `main()` should either call `apply_scenario_branch(params_unified, config["scenario_branch"])` before running the primary result, or `config.yaml`'s comment claiming the corridor holds flat under the baseline should be corrected to say it does not. This is currently inert on every headline figure (§2), but it is exactly the kind of silent mechanism/narrative mismatch the repo's own discipline (`CLAUDE.md`) flags as the highest-cost failure mode — not because it changes today's numbers, but because the next person to touch `BP_now` or a bypass-blockade scenario will be reasoning from a corridor state that is not what the code actually computes. Not identified in `docs/DATA_ROADMAP.md` — this is a code-consistency finding this analysis surfaces, not a data-acquisition item, and DATA_ROADMAP.md does not cover it because it is scoped to param sourcing only, not mechanism/config consistency.

4. **`P0`'s open adjudication needs BUILDING (a scoped re-anchoring pass), not more sourcing** — the two candidate figures ($66.60 Jan, $70.89-contaminated Feb) are already sourced; what is missing is the actual sensitivity run showing how much of the isoelastic `P_star`/`gap_price_clearable` output would move under a materially lower `P0` (`specs/06 §7`'s own open question (b)). Not in `DATA_ROADMAP.md`'s ranked list at all — a gap in that document, since `P0` rescales literally every price-side output in the model and DATA_ROADMAP.md's method (finding-leverage from the escape sweep or the WPSR band) does not test it, because neither instrument varies `P0`.

5. **`spr_operational_minimum` needs SOURCING** — currently a press relay (OilPrice), not a primary DOE/GAO figure; `docs/event_ledger.yaml` already carries a watch condition on it. Its leverage is real but narrow: it only changes which barrels Switch B (emergency authority) unlocks beyond Switch A, and only in the [250, 252.4) Mbbl sliver of its own band (§5) — a DOE or GAO primary statement would resolve it directly. Agreement with `DATA_ROADMAP.md`: consistent, though not in that document's top-10 (it is a Module 1 addition made after the roadmap was written).

6. **`T_now_crisis2`/`BP_yanbu_leg` need SOURCING (volume, not vessel count) for the daily gap magnitude, but this does NOT move the escape date** — `DATA_ROADMAP.md` §1b already demonstrates the corridor axis is inert for the branch-d escape date (9/9 grid cells converge on the identical day). Acquiring volume-weighted transit data would sharpen every day's `unavoidable_rationing` figure without changing when (or whether) any branch escapes. Full agreement with `DATA_ROADMAP.md` entry 6.

**Disagreement with `docs/DATA_ROADMAP.md`, stated plainly:** that document's method (escape-sweep leverage + WPSR band share) is well-suited to params that feed the global rationing-race engine or the weekly US ledger, but it does not test `P0` (item 4 above) or code/mechanism-consistency issues like item 3 — both surfaced only by reading `src/model.py`'s actual call graph, which is exactly this report's method and not `DATA_ROADMAP.md`'s.

---

## Verification notes

- All `params.yaml` values cited above were checked against the file directly (not from memory or from spec prose) and, where feasible, against a live `python -m src.model` run on this branch.
- The §2 throughput-freeze divergence was confirmed by direct execution of `throughput_T`/`production_P_gulf`/`gulf_to_market` against the live `params.yaml`, shown in the table in §2.
- One dead-code line was found (`src/recovery.py:239`, an unreachable `return 0.0` after `cape_ledger_step`'s real return on line 237) — flagged as a code-quality note, not a mechanism-behavior issue, since it never executes.
- No other mechanism named in `specs/hormuz-rationing-race-spec.md` or `specs/06-us-crisis2-architecture.md` was expected but not found in code — every module named in the spec stack (Modules 0-3) has a corresponding, executing implementation; Module 4 is correctly documented as a stub and correctly absent from `src/`.
- Numbers in §6 are from a live run at the time of writing (branch `crisis2`); re-running after any params/config change will move the specific figures without invalidating the mechanism descriptions.
