# 06 — Crisis-2.0 US-Focused Architecture Spec

**Status: PLANNING ONLY. No code, no params.yaml edits, no test changes accompany this document.**
**Written: 2026-07-23. Research foundation: `docs/research/2026-07-23_us_extension_research.md` (as of 2026-07-23).**
**Supersedes nothing in `docs/ARCHITECTURE.md`; extends it downstream.**

---

## 0. Why this pivot

The v1.0 benign model was global-scope: one OECD-commercial buffer racing one global recovery curve. `docs/ARCHITECTURE.md` (frozen 2026-07-08) already re-scopes the *existing* engine for the adverse branch — depleted `B_0`, adversarial corridor, live spike path — without changing what the engine measures.

This spec goes one layer further: it adds a **US-focused downstream stack on top of** that re-initialized global engine. The global engine still answers "how bad is the shock" (Module 0). Everything new answers a narrower, more gradeable question: what does that shock do to the US specifically — commercial stocks, SPR, price bounds, macro — with the weekly WPSR as the grading spine instead of the quarterly EIA reconciliation used in v1.0.

Nothing here is a re-scope of Module 0; it is exactly `docs/ARCHITECTURE.md`'s re-initialization, with corrections from the July 23 research doc folded in (§2, §3).

---

## 1. Purpose and goals

Four goals, each with its gradeable output named and its evidence-tier ceiling stated up front, so no downstream module produces a claim tier it isn't entitled to.

**(a) Magnitude of the ongoing supply shock.**
Output: the re-initialized global gap / price-pressure state (`G_resid`, `R_available`, `P_star` at the Module 0 boundary — see §2). Evidence tier: **DIRECTION-VALIDATED / CONDITIONAL-CARDINAL within stated subspace**, identical ceiling to v1.0's Block A/B outputs. This is a re-run of the existing engine on corrected inputs, not a new claim type.

**(b) US reserve drawdown, decomposed.**
- Commercial crude (state variable, model output): gradeable weekly against WPSR (`WCESTUS1`). Evidence tier: **REGISTERED-PREDICTION**, same protocol as v1.0's C10 (registered pre-release, graded post-release, contaminants pre-declared).
- SPR (policy scenario input, never a model prediction): drawn from named policy scenarios (limited-drawdown continuation, §161(d) emergency invocation, congressionally-mandated sales). Evidence tier: **SCENARIO-CONDITIONING INPUT ONLY** — never graded as a model output, never presented as "the model predicted the SPR draw." This is the direct lesson from the WPSR contaminant miss (C10): SPR draws contaminate a commercial-crude registration if not separated at the source.

**(c) Scenario-conditional required-price bounds (P★).**
Output: P★ under named scenario sets (SPR-to-floor, China re-import, Bab al-Mandab sustained closure) — **NEVER a P_mkt forecast.** Evidence tier ceiling: **ORDINAL-ONLY outside the valid-range guard; CONDITIONAL-CARDINAL only inside it** (see §2 Module 2 for the new isoelastic guard definition). This is the same discipline CLAIMS.md enforces on C1–C4; the isoelastic form changes the guard's shape, not the discipline.

**(d) US macro impact via a minimal Block D.**
Output: one aggregate GDP-transmission channel + one distributional-incidence channel (consumer burden vs. producer gains), anchored to Dallas Fed WP2615 and FEDS Notes 2024-08-02-3. Evidence tier: **CONDITIONAL-CARDINAL, reduced-form, literature-anchored** — not a structural macro model, not a forecast of GDP or CPI prints. Anything requiring in-house estimation (a fitted pass-through coefficient, a DSGE re-run) is explicitly OUT OF SCOPE and flagged, not approximated.

A fifth item — Module 4, the signal layer — is **OUT OF SCOPE for building** but constrains the architecture: every module's output must be timestamped and point-in-time, and a `signals/` ledger stub must be specified (not built) so a future trading layer can be added without restructuring Modules 0–3.

---

## 2. Module stack and contracts

### Module 0 — Global shock engine (existing model, re-initialized)

#### Init epoch (pinned 2026-07-23)

**Crisis-2.0 day 0 = old-clock day 133 = 2026-07-08.** The repo's code convention — not a documentation choice — is what binds: `params/params.yaml` fixes `day 0 = 2026-02-25` (crisis onset) across every day-indexed anchor (`eia_anchor_day_0`'s source note, `futures_anchor_day_0`, the `T_ceiling`/`P_slow_ramp_days` rationale fields, and the explicit comment at line 509, "DAY INDEX: day 0 = 2026-02-25"); `src/model.py` and `src/recovery.py` consume these params as given and contain no independent day-0 definition of their own. Counting forward: Feb 25 + 133 days = **2026-07-08**. This matches `docs/ARCHITECTURE.md`'s own statement ("Crisis-2.0 day 0 = 2026-07-08 (MOU collapse date)") exactly — a check across `HANDOFF.md`, `docs/ARCHITECTURE.md`, `MODEL_CARD.md`, and `params/params.yaml` found all four using Feb 25, 2026 as day 0 with no Feb 28 variant anywhere in the repo. **No live discrepancy was found; Feb 25 is confirmed as the single, code-binding convention**, and this subsection exists to pin that explicitly for crisis-2.0 rather than leave it implicit across four separate documents.

**Calendar convention, pinned 2026-07-24 (M0a follow-up):** crisis-2.0 simulated day `t` maps to calendar date **2026-07-09 + t** — NOT 2026-07-08 + t. `2026-07-08` is the epoch's own reference date, the instant the snapshot state (`B_init`, `P_gulf_init`, `T_init_mbd`, `BP_init`, `iea_committed_stock`, `china_reserve_stock`, `cape_remaining`, all from `predictions/crisis2_init_state.json`) describes as its CLOSING balance — not a day still to be simulated. The model's day-0 step is the first day of NEW simulated flow acting on that closing balance, i.e. calendar date 2026-07-09. `tests/test_crisis2_init.py::test_day0_calendar_date_is_jul9` asserts this mapping directly.

**Exhaustion-clock reference table (M0a, re-derived from params — day = calendar date 2026-07-09 + model day):**

| Ledger | Model day (derived from params) | Calendar date |
|---|---|---|
| China reserve exhaustion | ~day 116 (185.6 / 1.6 Mbbl/mb/d) | **~2026-11-02** |
| IEA naive exhaustion (pre-taper reference only) | ~day 58 (104 / 1.8) | **~2026-09-05** |
| Cape ledger self-extinguishes | day 82 exactly (84.7333 / (93/90)) | **~2026-09-29** |

**Rule:** every initial-state value in this spec must be stated **as-of this epoch** (2026-07-08 = old-clock day 133). A value sourced at a different date must be rolled forward (or back) to day 133 at its documented rate, with the roll arithmetic shown inline — never silently used as-is when its source date differs from the init epoch. Applied immediately below to the IEA ledger (Correction 1); `china_reserve_stock` and `B_0` are flagged as needing the same treatment (noted, not resolved, here — see the end of Correction 1).

**Inputs (re-sourced initial state, per `docs/ARCHITECTURE.md` + research corrections):**
- `B_0`, `BL_stock_0`, `iea_committed_stock`, `china_reserve_stock`, `P0`, `T_now`, `T_ceiling`, `BP_now`, P_gulf recovery curve — all re-sourced from crisis-2.0 day 0 (2026-07-08) per the existing checklist.
- **Correction 1 — IEA remaining stock, rolled to the init epoch.** `docs/ARCHITECTURE.md` used ~161 Mbbl remaining (133 days × 1.8 mb/d from the 400 Mbbl committed total). The July 2026 OMR (publ. Jul 10) states ~276 Mbbl had been released as of that report, leaving **124 Mbbl** as its own reported accounting balance. **Vintage discrepancy, recorded not silently overwritten:** the 161 figure was a model-computed drawdown at the announced 1.8 mb/d rate; the 124 figure is IEA's own reported remaining balance and is the newer, primary-sourced vintage — but it is a balance **as-of the OMR's own accounting date, not as-of the init epoch.** The July OMR's underlying data cuts off around end-June (~old-clock day 122, per the Init epoch subsection above), not day 133. **Epoch roll:** 124 Mbbl (as-of day ~122) drawn at the modeled 1.8 mb/d rate for the 11 days to day 133 → 124 − (11 × 1.8) = 124 − 19.8 ≈ **104 Mbbl at the crisis-2.0 init epoch (day 133 = 2026-07-08)**. Adjudication: **use ~104 Mbbl** as `iea_committed_stock` at crisis-2.0 init — it is the source-reported figure correctly rolled forward to the epoch this spec actually initializes at, not the raw 124 figure used out of epoch. The residual gap between the rolled 104 and the prior 161 estimate (~57 Mbbl) still implies an effective draw pace somewhat above the modeled 1.8 mb/d over the full window; this remains an open reconciliation item in §7, not resolved by tuning the rate. **Same epoch-alignment treatment is required, but not performed here, for `china_reserve_stock` and `B_0`** — both are sourced at dates other than day 133 (see §3 reconciliation table) and must be rolled to the init epoch at their own documented rates as part of the params build task (§8 step 1), following the same roll-arithmetic pattern shown above.
- **Correction 2 — Gulf shut-ins, now time-varying.** `docs/ARCHITECTURE.md` treated Gulf shut-ins as inheriting the existing (effectively static) recovery-curve parameterization. The research doc shows shut-ins were **never flat**: IEA April OMR ~12.8 mb/d (peak, matches the model's prior ~12.2 static assumption), IEA May OMR >14 mb/d (true peak), IEA July OMR ~11.4 mb/d for June (EIA STEO: 8.3 mb/d average June, peaking 11.2 mb/d in May). **Action: replace the static 12.2 mb/d shut-in assumption with an explicit time-varying path** — piecewise: ramp to peak ~12–14 mb/d (Apr–May), step down to ~8–11 mb/d (June), with a **discrete post-Jul-8 re-escalation step-up as a named scenario branch** (not baseline — no post-escalation figure has been published as of Jul 23). This is a shape change to the existing Block B shut-in input, not a new mechanism.
- **Correction 3 — Bab al-Mandab / bypass status.** `docs/ARCHITECTURE.md`'s `BP_now` treatment assumed bypass (Yanbu/ADCOP overland routing) as a live, if degraded, capacity. The research doc confirms Bab al-Mandab traffic (~7.4 mb/d in June) was real and Yanbu-fed, but on **2026-07-20 the Houthis formally declared a naval blockade of Saudi Arabia**, and by Jul 22 tankers had begun diverting. **Action: Bab al-Mandab/Yanbu bypass moves from "degraded but live" (baseline) to a DECLARED BLOCKADE.** The Yanbu-contingent bypass path is now a **live scenario branch** (bypass degrades toward zero if the blockade holds) rather than the baseline assumption; baseline should use the pre-blockade `BP_now` as of Jul 19 with the blockade scenario as the explicit downside branch, since no post-blockade AIS-tracked bypass volume has been published as of Jul 23.

- **Cape-routing mechanism — reclassified as an in-flight exhausting ledger (resolved 2026-07-23, see Decisions §9 D1).** Not carried as a live flow, not cut: the mechanism is reclassified to reflect that cargoes loaded pre-escalation continue to arrive regardless of the Bab al-Mandab blockade. Initialize `cape_remaining` at crisis-2.0 day 0 as the balance still in transit from the original uniform-93-Mbbl-over-old-clock-days-125–215 pulse:
  - Arrival window: old-clock day 125 to day 215 (90 days total), uniform rate = 93 / 90 = 1.0333 Mbbl/day.
  - Crisis-2.0 init date = 2026-07-08 = old-clock day 133 (per `docs/ARCHITECTURE.md`'s day numbering, day 0 = 2026-02-25).
  - Elapsed inside the window at day 133: 133 − 125 = 8 days → 8 × 1.0333 = **8.27 Mbbl already arrived**.
  - Remaining in the original pulse at crisis-2.0 init: 93 − 8.27 = **~84.7 Mbbl**, still arriving uniformly over the remaining window (day 133 to day 215 = 82 days), i.e. continuing at the same 1.0333 Mbbl/day rate until the ledger empties (~day 215 old-clock ≈ late Sep 2026).
  - **New loadings = 0, hard-coded** — extrapolating a second pulse beyond the sourced Jun-17 Kpler snapshot is prohibited per the standing no-extrapolation rule; the ledger self-extinguishes at window end (~late Sep 2026) and is not replenished.

**Output contract to Module 1 (single handoff):** the global gap / price-pressure state — `G_resid(t)`, `R_available(t)`, `P_star_global(t)` — timestamped per model day. Module 1 consumes this as an exogenous price/pressure signal; it does not re-derive global supply-demand balance. This mirrors the existing `min(P_gulf, T+BP)` identity and the R_available taper mechanism unchanged — Module 0 is a re-run of Blocks A/B, not a rewrite.

### Module 1 — US balance block (new)

WPSR-calibrated. Two separate state ledgers, kept structurally distinct so a repeat of the WPSR-contaminant lesson (C10) is impossible by construction:

**1a. US commercial crude stock (state variable, gradeable).**
- Anchor: EIA WPSR `WCESTUS1`. Current level ~411.7 Mbbl (w/e Jul 17, 2026).
- Drawdown/build driven by: (i) the export-pull channel (below), (ii) refinery throughput/utilization (currently ~96%, a binding constraint on how much crude converts to product rather than accumulating as crude stock), (iii) import flow (currently ~5.5 mb/d, well below Gulf-dependent given only 8% Middle-East-Gulf import share).
- This ledger is what gets registered against WPSR weekly. SPR flows never enter it.

**1b. SPR (separate policy ledger, never a model prediction).**
Two floors encoded as **distinct switches**, not one blended threshold:
- **Switch A — limited-drawdown/exchange mode:** hard floor at **252.4 Mbbl** (EPCA §161(h)); may not be invoked and may not draw below this level. At ~316.5 Mbbl (w/e Jul 10, 2026) the reserve sits ~64 Mbbl above this floor — the near-term binding regime.
- **Switch B — §161(d) emergency authority:** **no statutory volume floor**, contingent on a Presidential finding of a "severe energy supply interruption." Modeled as a policy-contingent override: if triggered, Switch A's floor no longer binds, but triggering itself is a scenario input, not something the model forecasts.
- **Deliverability taper (declining function of inventory):** effective max drawdown = `min(4.4 mb/d nominal, effective_capability(t))`, where `effective_capability` starts at **~2.7 mb/d** (GAO-26-106918: ~61% of design capability, as of Dec 2025) and tapers further as remaining stock falls, built from the four site rates (Bryan Mound 1.3, Big Hill 1.1, West Hackberry 1.3 — throttled to 110 kb/d by brine-disposal capacity as a hard sub-site constraint, Bayou Choctaw 0.5; sum 4.22 mb/d nameplate). This directly implements the taper `docs/ARCHITECTURE.md` flagged as open work ("declining function of inventory... exactly the behavior the user wants" per the research doc).

**1c. Export-pull channel (replaces the fixed `us_export_surge` treatment).**
`docs/ARCHITECTURE.md` and v1.0 params.yaml treat US export surge as a small, largely zeroed-out reclassification term (`us_export_surge = 0.0`, reclassified into `P_und`). The research doc shows this understates the current channel: crude exports alone rose ~1.5 mb/d (Jan→Apr 2026), with product exports (distillate +~0.5, propane +~0.5) adding another ~1 mb/d — total observable delta ~2.5–3 mb/d across the barrel, and total petroleum exports hit a record 13.6 mb/d in April 2026. **Action: parameterize export-pull as price-responsive** — US net exports respond to the **spread between Module 0's global price signal and the US domestic price**, not as a fixed constant. This makes exports an explicit drain on the Module 1a commercial-stock ledger that scales with the global shock magnitude, rather than a static offset.

**Module 1 output contract to Module 2:** US commercial stock level/flow (`B_us(t)`), SPR level/flow (`SPR(t)`, tagged as scenario input), export-pull flow (`X_us(t)`) — all timestamped, all point-in-time (no revisions backfilled into a past date).

### Module 2 — Price block (isoelastic form replaces linear)

**Form change:** v1.0's `src/price.py` R3 (demand destruction) uses a **linear** approximation with a **valid-range guard at `P★ > 2×P0`** (CLAIMS.md C1–C4's ordinal ceiling). This spec replaces linear demand destruction with an **isoelastic (constant-elasticity) form**: `ΔD(P) = D_base × [(P/P0)^(-eps_h) − 1]`, so demand destruction scales as a constant percentage response per percentage price change rather than a constant absolute slope.

**New valid-range guard — DUAL GUARD (resolved 2026-07-23, see Decisions §9 D3):** the linear guard (`P★ > 2×P0` ⇒ ordinal-only) was a proxy for "outside the region where the linear Taylor approximation of the isoelastic curve is trustworthy." That single proxy is **superseded, everywhere in this spec**, by two independent conditions — a cardinal P★ claim is permitted only where **BOTH** hold:

1. **Demand-destruction plausibility:** implied price-channel demand destruction at P★ ≤ `max_historical_demand_destruction_frac` × `D_base` — anchored to the largest short-run price-driven global demand contraction on record (the 1979–81 second oil-shock episode; order of magnitude ~5%).
2. **Price-level plausibility:** P★ ≤ `p_star_historical_max_real` — the historical real-price maximum (2008 peak, expressed in 2026 dollars).

Beyond **either** bound: ordinal only. Both thresholds are params.yaml entries (full value/unit/band/source/as_of/rationale/confidence/observability/market_priced metadata) whose values were **sourced 2026-07-24** (Build order §8, step 2):

| Param (new) | Value | Band | Anchor | Status |
|---|---|---|---|---|
| `max_historical_demand_destruction_frac` | **0.05** | [0.03, 0.08] | 1979–81 second oil shock (free-world demand -5%/yr, Dean Witter Reynolds via UPI; BLS-era Brookings four-year total; IMF F&D Sep-2013 decomposition) | SOURCED (2026-07-24) |
| `p_star_historical_max_real` | **222** USD/bbl 2026-real | **[205, 230] USD/bbl 2026-real** | Brent all-time settlement high $146.08 (2008-07-03) × CPI-U factor 333.952/219.964 = 1.518 (Jun-2026/Jul-2008) ≈ $222 | SOURCED (2026-07-24) |

Band narrowed 2026-07-24 from the placeholder [195, 235] to [205, 230] once sourced: the placeholder band spanned generic ±10% uncertainty around a guessed midpoint, whereas the sourced band instead spans two named, concrete conventions either side of the $222 point estimate — settlement-vs-intraday price (intraday $147.50 pushes the upper edge to ~$224) and CPI-U-vs-PCE deflator choice (PCE's lower ~1.40 factor pulls the lower edge to ~$205) — a narrower, principled band around a pinned value rather than an order-of-magnitude guess.

The old `2×P0` linear guard is **superseded**, not deleted from history — CLAIMS.md's existing C1–C4 ordinal findings stand as-is (they were computed under the linear form and are frozen v1.0 results); the dual guard applies only to crisis-2.0 Module 2 runs. Every other reference to "the `2×P0` guard" in this spec (Integrity constraints §6, Build order §8) refers to this dual guard as of this revision.

**eps_h functional-form mapping (new convention, resolved 2026-07-23, see Decisions §9 reconciliation item b):** the isoelastic form does not get its own independently-calibrated elasticity. The existing linear-form `eps_h = 0.015` (band [0.008, 0.025], full provenance in `params/params.yaml`) is **reinterpreted, not re-derived, as a constant elasticity matched at P0** — i.e., the isoelastic curve's local slope at `P = P0` is set equal to the linear form's slope at P0, using the same `eps_h` value and band. **Consequence, stated explicitly so it is never mistaken for a bug:** the linear and isoelastic forms are *identical* in local behavior at P0, and *deliberately divergent* at high prices (the isoelastic form saturates demand destruction as a bounded percentage; the linear form does not bound it at all). Old-vs-new P★ paths are **expected to differ at high prices by design** — this is the entire reason the isoelastic form was adopted (§2 Module 2, form change), not an inconsistency to reconcile.

**P_mkt stays exogenous.** No mode change in kind: `futures_implied` remains the live mode (piecewise-linear through observed front-month Brent/WTI term structure). **Anchors re-sourced to the live term structure as of 2026-07-17** (per the research doc): front WTI low-to-mid $80s, Brent Sep ~$88.1 — near curve backwardated but materially flattened vs. spring; re-sourcing is listed as a Build order task (§8, Module 2 step). `eia_steo` mode, including its `eia_anchor_*` params, is **CUT entirely** (resolved 2026-07-23, see Decisions §9 D2 and cut list §4) — it no longer stays available structurally.

**P0 — retained as the structural reference price, not re-anchored (resolved 2026-07-23, see reconciliation table §3):** `P0 = $72` (pre-war baseline) stays fixed as the isoelastic form's reference price — it is the anchor the eps_h-matched local slope is defined against (above), and re-anchoring it to a live spot price would silently change what `eps_h` means. Only the `futures_implied` P_mkt anchors are re-sourced to the live curve; `P0` itself is not.

**Outputs:** P★ vs P_mkt gap (US-relevant P★, derived from Module 1's balance rather than Module 0's global balance), scenario-conditional bounds under three named scenario sets:
1. **SPR-to-floor** — SPR draws to the 252.4 Mbbl limited-drawdown floor and stops (Switch A binds).
2. **China re-import** — China's reserve draw exhausts and reverses to demand (carried over from v1.0 Finding 3 / M5, re-timed for crisis-2.0 initial conditions).
3. **Bab al-Mandab sustained closure** — the declared blockade (§2 Module 0 Correction 3) holds beyond a stated horizon, degrading bypass toward zero.

### Module 3 — Block D (minimal, reduced-form)

**Anchor:** Dallas Fed WP2615 (Kilian, Plante, Richter, Jun 2026) — net-exporter transmission: a 15% global supply disruption cuts US real GDP growth ~0.3 pp (vs 5.6 pp under 1980 trade-and-expenditure structure); rest-of-world falls 1.7 pp. Secondary anchor: FEDS Notes 2024-08-02-3 (Presno & Prestipino) — 10% oil price rise → +0.15 pp headline CPI, +0.06 pp core, year 1.

**One aggregate channel:** GDP growth impact scaled from Module 2's P★/P_mkt gap (or the realized price path) via the WP2615 elasticity, holding the net-exporter structural correction fixed (do not revert to a pre-2020 net-importer parameterization).

**One distributional-incidence channel:** consumer burden (regressive, via retail gasoline/diesel pass-through — AAA retail data) vs. producer/producing-state gains (net oil income offset, per WP2615's decomposition). Qualitative direction only where a quantitative anchor is missing (income-quintile burden figures were not retrieved — see §7).

**Explicitly out of scope for Module 3:** anything requiring new estimation — a fitted DSGE re-run, a state-level GDP decomposition, a CPI-basket reconstruction. If a downstream question needs one of these, it is flagged as a gap, not approximated with an invented coefficient.

### Module 4 — Signal layer (STUB ONLY — NOT BUILT)

Interface specification only, so Modules 0–3 don't have to be restructured later:
- Reads: any Module 0–3 output tagged `market_priced: hidden` or showing a **divergence** between a `market_priced: priced` value and the market's apparent behavior (e.g., P★ vs P_mkt gap in a valid-range regime, or a WPSR surprise vs. the futures-implied expectation).
- Writes: timestamped entries to a new `signals/` directory, structurally parallel to `predictions/` — one file per registered signal, named `YYYY-MM-DD-<slug>.md`.
- **Registration-before-outcome rule, identical to `predictions/`:** a signal must be committed to git before the triggering event/data release; amendments are dated additions, never edits (see §5).
- **Explicitly NOT BUILT in this phase.** No code, no `signals/` directory, no schema beyond this paragraph exists yet. This paragraph exists so a future build doesn't have to guess at the registration discipline it must inherit.

### Config validation guard (resolved 2026-07-23, see Decisions §9 D5)

Single `config.yaml` with an expanded `scenario` enum (`benign | adverse | crisis2`), not a separate per-scenario file — but the loader must **fail loudly at load time**, not silently at run time, on any inconsistent scenario/vintage combination. Specified checks (implementation lands with the params/config build task, §8 step 1):
1. **Void-anchor guard:** reject config load if `p_mkt_mode: eia_steo` is selected under `scenario: crisis2` (or any scenario dated after 2026-07-08) — the `eia_steo` mode and its anchors are CUT (§4); this check exists in case the dormant reference to the mode's name persists anywhere in tooling.
2. **Removed-param guard:** reject config load if any `scenario: crisis2` run references a param this spec CUT (§4: `epsilon`, `a`, `eta_r`, `kappa`, `delta_D_base`, smoke-test placeholders, `eia_anchor_*`) — catches stale config files pointing at deleted param keys.
3. **Scope guard:** reject config load if `scenario: benign` is combined with any Module 1–3 (US block) toggle — the benign scenario is frozen and tagged (`v1.0-benign-wrap`) and must never silently pick up crisis-2.0-only mechanisms.
4. **Cape-ledger guard:** reject config load if `scenario: crisis2` enables the cape-routing mechanism with a `new_loadings` value other than 0 (§4 cut-list resolution D1) — the ledger's "no new loadings" rule is a hard-coded invariant, not a default that can be silently overridden.

---

## 3. Reconciliation table

| Param | Old value/treatment | New value/treatment | Source + as_of | Action |
|---|---|---|---|---|
| `iea_committed_stock` | ~161 Mbbl remaining (rate-derived: 400 − 133d×1.8) | **124 Mbbl @ source date (~end-June, old day ~122, IEA July OMR); rolled to init epoch (day 133 = 2026-07-08) at 1.8 mb/d → ~104 Mbbl.** Use **~104 Mbbl** as `iea_committed_stock` at init | IEA July 2026 OMR (publ. 2026-07-10); ~276 Mbbl of 400 released, balance as-of ~end-June | UPDATE (vintage conflict + epoch roll recorded, see §2 Correction 1 / Init epoch) |
| `B_0`, `china_reserve_stock` | Sourced/estimated at dates other than crisis-2.0 day 133 (see their own v1.0 provenance) | **FLAGGED — epoch-alignment required, not performed in this spec.** Both must be rolled to the day-133 init epoch at their own documented rates (same roll-arithmetic pattern as `iea_committed_stock` above) as part of the params build task | v1.0 `params/params.yaml` (unchanged provenance) | FLAG for epoch-alignment (Build order §8 step 1); not recomputed here |
| Gulf shut-in path | Static ~12.2 mb/d | Time-varying: ramp to peak 12–14 mb/d (Apr–May) → 8–11 mb/d (June); post-Jul-8 step-up as scenario branch | IEA Apr/May/Jul OMR; EIA July STEO | MAKE TIME-VARYING |
| `us_export_surge` | 0.0 (reclassified into `P_und`, band [0.0, 0.5]) | Price-responsive export-pull channel: central ~1.5 mb/d crude + ~1 mb/d products (~2.5–3 mb/d total observable delta), function of global-minus-US price spread | EIA STEO, DOE export data, Kpler; as_of 2026-07-23 | UPDATE (mechanism change: fixed constant → price-responsive flow; new param, see below) |
| BP/Yanbu treatment | `BP_now`: degraded-but-live bypass capacity | Baseline: pre-blockade `BP_now` (as of ~Jul 19). Declared-blockade degradation: **live scenario branch**, not baseline | Houthi blockade declaration, 2026-07-20; Kpler tanker diversions, Jul 22 | UPDATE + NEW scenario branch |
| `cape_routing_mbbl` / cape mechanism | Central 93 Mbbl (non-Iranian, Kpler Jun 17 snapshot), band [75, 93], modeled as a continuing flow | **RECLASSIFIED as an in-flight exhausting ledger (resolved D1).** Initialize `cape_remaining` = ~84.7 Mbbl at crisis-2.0 day 0 (93 − 8.27 already-arrived; see §2 Module 0 arithmetic). New loadings = 0, hard-coded. Ledger self-extinguishes ~late Sep 2026 (old-clock day ~215) | Kpler, 2026-06-17 (no extrapolation beyond this snapshot) | RECLASSIFY (neither CUT nor ZERO-OUT — see Decisions §9 D1) |
| `iea_anchor_*` / `eia_steo` P_mkt anchors | June/July 2026 STEO Brent path ($105→$89→$79), piecewise-linear anchors | **CUT entirely**, params and mode both | STEO assumed MOU held; void since 2026-07-08 | CUT (resolved D2; see §4) |
| `P0` + `futures_implied` anchors | P0=$72 pre-war baseline; benign-scenario `futures_anchor_*` set | **SPLIT:** `P0` **CARRIED UNCHANGED** as the isoelastic form's fixed structural reference price (not re-anchored to spot — see §2 Module 2 eps_h mapping); `futures_implied` anchors **RE-SOURCED** to the live term structure (front WTI low-to-mid $80s, Brent Sep ~$88.1, backwardated but flattened) | Research doc, as_of 2026-07-17 | SPLIT — CARRY (`P0`) / RE-SOURCE (futures anchors); re-sourcing task in Build order §8 |
| `eps_h` | 0.015, band [0.008, 0.025] — linear-form slope | **REINTERPRETED, not re-derived**, as a constant elasticity matched at P0 in the isoelastic form. Identical local behavior at P0; deliberately divergent high-price behavior vs. the linear form, by design (see §2 Module 2) | Same provenance as v1.0 (channel-decomposed back-out, `params/params.yaml`) | CARRY OVER value/band; NEW functional-form mapping |
| `china_import_drop` | 3.2 mb/d (band [2.5, 4.0]) | **CARRY UNCHANGED — corroborated.** China customs: 11.6→7.1–7.8 mb/d (May/June 2026) matches ~3.0–3.5 mb/d drop | China customs data, released 2026-07-14 | CARRY UNCHANGED (corroboration strengthens confidence, does not change value) |
| `alpha` (China demand/reserve split) | null, midpoint 0.5, band [0.3, 0.7]; implies `china_reserve_draw` = 1.6 mb/d at midpoint | **RESOLVED D4 — disclosed tension, band unchanged.** Two observed figures conflict with each other, not just with the model: Reuters/Russell ~0.5 mb/d (May) / ~0.94 mb/d (June) vs. IEA "~41 Mbbl from reserves in June" ≈ 1.37 mb/d (June) — the IEA figure sits much closer to the modeled 1.6 mb/d than the Reuters figure does | Reuters (Clyde Russell column); IEA July OMR | CARRY UNCHANGED, flag tension (see §7 for full writeup; §5 adds a registered monthly China check as a repeatable external observable) |
| `max_historical_demand_destruction_frac` / `p_star_historical_max_real` (new dual guard anchors) | Not modeled (old guard was flat `P★ > 2×P0`) | **NEW, SOURCED 2026-07-24.** Values 0.05 and 222 USD/bbl 2026-real; bands [0.03, 0.08] (demand-destruction frac) and **[205, 230] USD/bbl 2026-real** (narrowed 2026-07-24 from the placeholder [195, 235] once pinned — see §2) | 1979–81 second oil shock; 2008 price peak, both primary-sourced (BLS/Brookings/Dean Witter Reynolds/IMF; Forbes Advisor Brent settlement + BLS CPI-U) | SOURCED (resolved D3; Build order §8 step 2 complete) |
| SPR level (new) | Not modeled in v1.0/ARCHITECTURE.md | **NEW: 316.5 Mbbl as of week ending 2026-07-10** | EIA weekly (WCSSTUS1), released 2026-07-15 | NEW |
| SPR limited-drawdown floor (new) | Not modeled | **NEW: 252.4 Mbbl, hard floor, Switch A** | EPCA §161(h); DOE Statutory Authority page | NEW |
| SPR emergency floor (new) | Not modeled | **NEW: no volume floor, Switch B, policy-contingent** | EPCA §161(d) | NEW |
| SPR effective withdrawal capability (new) | Not modeled | **NEW: ~2.7 mb/d (61% of 4.4 mb/d nominal design)**, tapering with inventory | GAO-26-106918, as of 2025-12 | NEW |
| SPR site drawdown rates (new) | Not modeled | **NEW: Bryan Mound 1.3, Big Hill 1.1, West Hackberry 1.3 (throttled 110 kb/d brine-disposal sub-cap), Bayou Choctaw 0.5 mb/d; nameplate sum 4.22 mb/d** | DOE Office of Petroleum Reserves presentation, April 2025 | NEW |
| Export-pull elasticity (new) | Not modeled (fixed constant instead) | **NEW: price-responsive coefficient**, central magnitude ~1.5 mb/d crude + ~1 mb/d products at current spread | EIA STEO, Kpler; as_of 2026-07-23 | NEW |
| WPSR anchors (new) | Not modeled as a calibration target | **NEW: weekly commercial crude (`WCESTUS1`), current 411.7 Mbbl w/e Jul 17 2026, ~6% below 5yr avg** | EIA WPSR, released weekly | NEW |
| Macro coefficients (new) | Not modeled (Block D unbuilt) | **NEW: WP2615 net-exporter GDP elasticity (~0.3pp/15% disruption); FEDS Notes CPI pass-through (headline +0.15pp / core +0.06pp per 10% oil rise)** | Dallas Fed WP2615 (Jun 2026); FEDS Notes 2024-08-02-3 | NEW |

---

## 4. Simplification: cut list

| Candidate | Decision | Rationale |
|---|---|---|
| Legacy Block C (`epsilon`, `a` params — scarcity-premium price mechanism) | **CUT** | Never wired into the active rationing-race mechanism (params.yaml marks both explicitly "Block C (not built)"); crisis-2.0's Module 2 isoelastic form is a full replacement path, not an extension of Block C. No plausible recurrence — the scarcity-premium concept is subsumed by the new isoelastic P★ mechanism. |
| `sanguine` P_mkt mode | **DEMOTED to test fixture (2026-07-24)** — production mode removed, deterministic path retained as test infrastructure | A "market held near P0" narrative mode; the current crisis (spiking, backwardated, actively re-escalating) makes this scenario assumption actively misleading rather than merely unused AS A REPORTED SCENARIO. Build order §8 step 1 execution discovered a conflict this row's original CUT verdict did not anticipate: `p_mkt_sanguine` was also load-bearing test infrastructure for ~15 mechanism tests (a deterministic P_mkt=P0 stub isolating supply-side mechanisms from price-path assumptions). Flagged, then resolved 2026-07-24: removed from `src/price.py`'s production `P_MKT_MODES` (selecting it now fails loudly, config-guard and dispatcher both); its deterministic behavior lives on only as `tests/conftest.py:sanguine_series`, consumed via the surviving `exogenous` mode. |
| `converge` P_mkt mode | **CUT** | Depends on `P_mkt_converge_lag`, itself flagged UNSOURCED in params.yaml with no real-world counterpart series ("even the 'estimated' tag is generous"). No data path exists to calibrate it for crisis-2.0 either. |
| `eia_steo` P_mkt mode, including `eia_anchor_*` params | **CUT ENTIRELY (resolved 2026-07-23, Decisions §9 D2)** — mode plumbing AND anchor values both removed, not just the anchors | `docs/ARCHITECTURE.md` already states "do NOT re-use eia_steo mode" — both STEO vintages assumed MOU held, now void. A dormant mode pointing at void anchors is a silent-failure footgun (a future config could select it without erroring); reinstatement cost is ~zero since the code is preserved at tag `v1.0-benign-wrap` if a genuine de-escalation ever produces a fresh STEO worth reusing this mode for. |
| Benign scenario configs (`config.yaml scenario: benign` and its params) | **ZERO-OUT (keep, do not delete)** | The benign scenario is the frozen, tagged (`v1.0-benign-wrap`), publicly-cited historical run (FINDINGS.md, CLAIMS.md). Deleting its config would break reproducibility of a published result. Keep the config path; crisis-2.0 runs use `scenario: adverse` / a new `scenario: crisis2` value, never overwriting `benign`. |
| `july_vintage.py` | **CUT** | Purpose-built one-shot comparison script for the June-vs-July STEO vintage question, specific to the benign-scenario Q3 residual investigation (now closed, disclosed-gap C11). Superseded by the general principle that crisis-2.0 uses `futures_implied`, not STEO vintages, at all. |
| Backlog mechanism (`BL_stock_0`, floating-storage pulse) | **ZERO-OUT** | Exhausted in v1.0 (day ~8) and confirmed still at 0 Mbbl at crisis-2.0 day 0 (`docs/ARCHITECTURE.md`). But a new floating-storage buildup under an active blockade (tankers backing up at a closed corridor) is physically plausible in crisis-2.0 and would reuse this exact mechanism — keep the general stock-and-release structure, set initial value to 0, do not delete the mechanism. |
| `all_reserves` bracket (`buffer_scope: all_reserves`, `B_0_allreserves`, `R_max_allreserves`, `B_floor_allreserves`, `B_floor_strategic_physical`, `political_reserve_strategic`) | **ZERO-OUT** | Upper-bound bracket scenario, not the primary case, but structurally still a valid sensitivity bracket for a crisis-2.0 run (the commercial/strategic/China split doesn't change in kind). Keep the mechanism; re-source the China sub-component figures if the bracket is actually run (do not carry the old China figures forward uncritically — see §7 alpha tension). |
| Block D placeholder params (`eta_r`, `kappa`) | **CUT** | Both null, `source: "Hamilton-type literature"` / `"Kilian"` with no as_of and no wiring — generic placeholders for a Block D that this spec now defines concretely (§2 Module 3, anchored to WP2615/FEDS Notes instead). Superseded by the new Module 3 spec, not merely unused. |
| Smoke-test placeholders (`BP_ramp_days`, `P_gulf_now`, `P_gulf_ceiling`, `P_gulf_ramp_days`, `T_ramp_days`) | **CUT** | params.yaml already marks these "superseded by Block B... Block A smoke-test only," unused by the main run in v1.0 and with no role in the new US-focused stack. |
| `delta_D_base` (flat EIA demand-swing haircut) | **CUT** | params.yaml already documents this as "NOT WIRED INTO THE ACTIVE RATIONING-RACE MECHANISM," kept only for a legacy Block-B curve. The isoelastic Module 2 form fully replaces this channel's role for crisis-2.0. |
| EIA-inversion task (reverse-engineer B_0/supply params from EIA trough target) | **Already CUT** (CLAIMS.md, MODEL_CARD.md) | Restated here only for completeness: the conditioning scenario that motivated it (benign recovery) is dead; do not resurrect for crisis-2.0 without a new named target. |

*Note: the cape-routing mechanism, previously listed here as an open cut-list candidate, is no longer a cut-list item — it was resolved (2026-07-23, Decisions §9 D1) as a reclassification to an in-flight exhausting ledger, specified in §2 Module 0.*

---

## 5. Prediction and grading protocol

**Weekly spine:** the WPSR (EIA weekly, Wednesday release for the prior week ending Thursday) replaces the quarterly EIA-reconciliation cadence as the primary grading rhythm for crisis-2.0. Monthly STEO checks continue as a secondary, lower-frequency validation layer (as in v1.0), but do not gate weekly grading.

**What gets registered, weekly:**
- **Commercial crude change (`WCESTUS1` week-over-week) — GRADEABLE.** Model's Module 1a output is the prediction; band + central value registered before the Wednesday release.
- **SPR change (`WCSSTUS1` week-over-week) — SCENARIO-CONDITIONING, NOT GRADED as a model prediction.** Per the C10 lesson: SPR draws must be checked and reported (they contaminate the commercial print if a transfer occurs, exactly as the −6.2 Mbbl SPR transfer inflated the w/e Jul 3 commercial print) but are never scored as "the model predicted this," because SPR draws are a policy input, not a model output.

**Registration timing:** commit the registration (central estimate, band, contaminant watch-list) to git with a timestamp **before** the Wednesday 10:30am ET WPSR release. Mirrors v1.0's `3068f8d` protocol exactly.

**Grading rules:**
1. Grade against the released `WCESTUS1` commercial figure only.
2. If a pre-declared contaminant (SPR transfer, a reclassification, a data revision) triggers, the grade is still MISS/WIN as registered — the contaminant explains, it does not overturn the grade (identical to C10's disposition).
3. Registrations are **never edited.** A correction or new information is a **dated addition** to the same file (new section, timestamped), never a rewrite of the original registered numbers.
4. Monthly STEO checks apply to the broader global-balance and macro (Module 0, Module 3) outputs, on the existing quarterly-ish cadence — they do not replace the weekly commercial-crude grading.

**Monthly China check (new, resolved 2026-07-23, see Decisions §9 D4):** a registered monthly observable on `alpha`, run alongside the STEO checks. Register, before each month's China customs release and IEA OMR publication, the two external figures the model tracks as an `alpha` cross-check: (i) China customs crude-import level (repeatable, dated, primary), and (ii) IEA OMR's reserve-draw commentary for China (repeatable but press/aggregator-relayed, per the Integrity constraints §6 relay rule — band, don't point-cite). This does not resolve `alpha` — it is a standing external-observable registration so the disclosed tension (§7) accumulates a dated track record rather than staying a single-snapshot flag.

---

## 6. Integrity constraints (carried forward + new)

**Carried forward verbatim from CLAIMS.md / MODEL_CARD.md:**
- Never tune parameters to improve in-sample fit or make a backtest pass.
- Do not cite an ordinal-only P★ value as a $/bbl magnitude or market-price forecast.
- Do not present the blended/aggregate hidden-supply figure as a hidden-information edge without the observable/unobservable split.
- Chart-read and aggregator-relayed figures are banded, not point-cited, until confirmed against a primary source.

**New, specific to crisis-2.0 US block:**
- **No P_mkt forecasts anywhere, including the Module 4 signal stub.** The signal layer may flag a *divergence* between P★ and P_mkt; it may never assert what P_mkt will do next.
- **New dual guard (§2 Module 2, resolved 2026-07-23, Decisions §9 D3)** — cardinal claims permitted only where BOTH `max_historical_demand_destruction_frac` and `p_star_historical_max_real` hold — replaces the `P★ > 2×P0` linear guard for crisis-2.0 runs; the old guard's historical outputs (CLAIMS.md C1–C4) are not retroactively reinterpreted under the new guard — they remain v1.0, linear-form, frozen results. Both guard-anchor values were sourced 2026-07-24 (§2, §3; Build order §8 step 2 complete) — 0.05 and $222/bbl 2026-real, bands [0.03, 0.08] and [205, 230].
- **SPR draws are never presented as model predictions**, under any framing — not "the model anticipated the SPR drawdown," not as a component of a graded forecast. SPR is scenario input, full stop (§1b, §5).
- **Press/aggregator relays** (IEA OMR relays via news outlets, third-party SPR trackers like the OilPriceAPI mirror cited in the research doc) **may seed bands but not point values** without primary (EIA/DOE/GAO/IEA-direct) confirmation. Example already flagged in the research doc: the 311.4 Mbbl SPR tracker figure (Jul 22) is a relay and must not be cited as a point value ahead of the next EIA primary print. **RESOLVED 2026-07-24:** the primary EIA WPSR release (2026-07-22, week ending 2026-07-17) confirms 311.4 Mbbl as the actual SPR level — the relay's figure happened to be accurate, but the citable source as of this revision is the primary release (`spr_draw_week_jul17_mbbl` in params.yaml), not the earlier relay.
- **Adjudication figures from chat are cross-check estimates, never calibration targets; sourced inputs are never adjusted to reproduce them.** Same treatment as the file-scoping commingling lesson recorded in `CLAUDE.md`'s "clean-tree check before every task" rule. Incident (2026-07-24): the M1b calibration build's `us_crude_exports_weekly_prior` was originally backed out to be exactly whatever value closed the calibration-gate identity at a pre-stated `+0.62 mb/d` residual (3.72→3.69 mb/d) — a chat-supplied approximate figure treated as a target rather than a cross-check, discovered and corrected 2026-07-24 by re-sourcing the input independently (EIA's own 368 kb/d WoW export decline) and letting the residual fall out of the arithmetic wherever it lands (0.64 mb/d, not forced to match the original 0.62).
- **A model OUTPUT must never silently overwrite the sourced INPUT it was computed from — evidence-hierarchy inversion, same register as the exports incident above.** Incident (2026-07-24, M0a follow-up): the M0a build's `BP_now` (sourced: Barclays/Kpler Yanbu ~7 + ADCOP ~1.8 = 8.8 mb/d) was overwritten same-day with `predictions/crisis2_init_state.json`'s snapshot `BP_bypass_mbd=9.0` — a MODEL-STATE value that is itself `BP_now` (8.8) ramped forward to `BP_ceiling` (9.0) by the old benign run's own `BP_now + BP_rate*t` mechanism over 133 days, i.e. a computed OUTPUT of the very input it replaced. Caught and corrected 2026-07-24: split into `BP_now` (restored sourced 8.8, the correct forward-looking anchor for `bypass_BP`'s own t=0) and `BP_init` (9.0, retained ONLY for the day-0 continuity test, never a forward-looking mechanism input). The 0.2 mb/d gap between them is DOCUMENTED, not reconciled as a discrepancy — the two figures are the same physical quantity at two different points on `BP_now`'s own already-known ramp (which completes in ~1.5 days and then holds flat at the ceiling), not an independent second observation in tension with the first.

---

## 7. Disclosed gaps

**Imported from the research doc's unresolved list:**
- **Days-of-supply** (SPR and commercial) as single published EIA figures — not retrieved; computable from stocks ÷ products-supplied but not sourced as a direct EIA statistic. Treat any days-of-supply figure used downstream as derived, not quoted.
- **Income-quintile gasoline/energy-burden figures** (EIA RECS) — not retrieved. Module 3's distributional-incidence channel stays qualitative-only until sourced.
- **CFTC NYMEX WTI managed-money net length** — only ICE Futures Europe fragments retrieved (net-short), not the clean NYMEX disaggregated figure. Do not cite a NYMEX managed-money number; the ICE fragment may be noted as directional color only.
- **OECD commercial inventories, absolute barrel count** — only a May 2026 aggregator approximation (~2,626 Mbbl) plus an EIA year-end STEO projection (<2.3 Bbbl by Dec 2026); no primary-confirmed current absolute figure.
- **2026-specific "rockets and feathers" (asymmetric retail pass-through) quantitative estimate** — the qualitative phenomenon is well-established in the literature; no 2026-specific coefficient was retrieved. Module 3's gasoline pass-through stays a literature-anchored rule of thumb, not a fitted 2026 estimate.

**New gaps from the Module 1a SPR ledger build (`src/spr.py`, 2026-07-24):**
- **SPR deliverability taper — reference level and functional shape both unsourced.** `R_spr(L) = spr_deliverability_nominal x spr_deliverability_capability_haircut x g(L)`, where `g(L) = L / spr_taper_ref_level` (pluggable shape: linear/step/convex, config knob `spr_taper_shape`). Neither `spr_taper_ref_level` (candidate 713.5 Mbbl = summed site authorized capacity, but which reference level the taper should actually use is unsourced) nor the taper's functional shape itself has a primary source — `docs/ARCHITECTURE.md`'s original flag ("declining function of inventory... exactly the behavior the user wants") named the need for a taper, not its shape. Treated as PROVISIONAL/disclosed; robustness-checked across shapes at the sign/ordering level only (mirrors the `r_available_shape` treatment of the same open question for the commercial buffer).
- **SPR operational (cavern-physical) minimum — unsourced.** `spr_operational_minimum`, the physical floor Switch B (§161(d) emergency, no statutory volume cap) still clips against, has no primary DOE figure; band `[0, 100]` Mbbl is an order-of-magnitude guess.
- **SPR-to-commercial transfer fraction — TOMBSTONED 2026-07-24.** `spr_to_commercial_transfer_frac` (formerly here as an unsourced fractional-transfer hook) is superseded by the M1b crude-balance identity form (adjudication 2026-07-24, §2 Module 1a/1b): the M1a realized SPR draw now enters the identity's `delta_SPR` term IN FULL, not via a fractional transfer hook. No longer a disclosed gap — removed from params.yaml.

**New gaps from the Module 0 re-init, part A build (M0a, 2026-07-24) — state initialization and continuity:**
- **Crisis-2.0 baseline buffer is permanently rate-limited — a genuine finding, discovered building the fresh-buffer-trap fix and the "no production recovery" baseline (`recovery_onset_day` corrected from an erroneous 0.0, which meant recovery started IMMEDIATELY at t=0, to a >>T_cal sentinel, meaning NO recovery ever in the baseline per this spec's own instruction).** With `B_init` (1228.98, already depleted) and `P_gulf_init`/`T_init_mbd` frozen at their crisis-2.0 day-0 anchors with zero recovery, the buffer is rate-limited (`covered == R_available`, `physical_rationing > 0`) continuously from day 0 through day 365 — confirmed by direct inspection of a full run. Since `R_available(t)` (specs/hormuz-rationing-race-spec.md R5) is a function of `B(t)`, `B_floor_eff`, `B_taper_ref`, and `R_max` ONLY — never of `G_resid` or any supply-side offset — `B(t)`'s entire trajectory becomes INVARIANT to any supply-side mechanism (IEA depleting vs constant, China decomposition, hidden-supply toggle) as long as physical rationing stays positive, which it does for the whole crisis-2.0 baseline horizon. This is the pre-existing M6 "rate-limited buffer" mechanism (`HANDOFF.md`, DIRECTION-VALIDATED) applying with full force to the ENTIRE crisis-2.0 trajectory rather than only part of it (v1.0 benign had enough headroom, `B_0=1800`, that the system was only rate-limited some of the time). Two now-structurally-invalid trough-differentiation tests were tombstoned (`tests/test_model.py`: `test_china_decomp_exhaustion_deepens_trough_vs_constant_offset`, `test_iea_depleting_deepens_trough_vs_constant`) rather than tuned to pass. A NEW test validating these mechanisms against some OTHER observable (e.g. `G_resid`, or each ledger's own exhaustion date, not the buffer trough) should be written once this finding is further characterized — not a resurrection of the old ones with a new target.
- **`P_gulf_init`/`T_init_mbd` fix t=0 exactly; ongoing (t>0) deterioration/decay shape is NOT re-indexed to the crisis-2.0 clock.** `shutin_peak_day` (155) and the cape/production ramp shapes still run on OLD-clock-relative timing assumptions. This is squarely specs/06 §2 Correction 2 (time-varying Gulf shut-ins) — a separate, not-yet-built work item; M0a only guarantees correct STATE AT THE INIT EPOCH, not a re-derived ongoing trajectory shape.

**New gaps from the Module 1b US crude-balance build (`src/us_balance.py`, 2026-07-24):**
- **Crude export-pull channel — contradicted by Jul-2026 data, not built as a signal-coefficient channel.** The Module 1c design (§2, this section originally) proposed a price-responsive `crude_exports(t) = baseline + coefficient x signal(t)` form backed out from the Jan->Apr 2026 episode (exports 3.9->5.6 mb/d as the global signal rose). The M1b calibration build found this CONTRADICTED: crude exports subsequently FELL to 3.35-3.69 mb/d even as the price-pressure signal stayed elevated — a sign reversal versus the back-out episode. Diagnosis (adjudicated): record refinery utilization/crack spreads mean domestic refiners are outbidding exporters for the marginal crude barrel; the crisis-driven export pull appears to have rerouted into PRODUCTS (distillate, propane), not crude. `src/us_balance.py` instead treats crude exports as an EXOGENOUS OBSERVED INPUT with simple week-over-week persistence (`us_crude_exports_weekly`/`_prior`). The `us_export_pull_*` params are retained in params.yaml as historical documentation of the Jan->Apr episode only, marked NOT-A-CHANNEL.
- **Product-level export pull — unmodeled, crude-only scope.** If the diagnosed reroute-into-products effect above is real, a genuine price-responsive export-pull channel likely still exists, just at the product level (distillate, propane) — entirely out of this crude-only balance ledger's scope. Revisit only if a product block is ever added to the model.
- **`eia_adjustment_term` — DERIVED, not independently published.** Per real EIA WPSR methodology, the "Adjustment" line is itself always a computed balancing residual (unaccounted crude), never an independently measured quantity. This param (0.5 mb/d, band [-1.0, 1.0]) is derived by solving the crude-balance identity for the residual that closes it against the two calibration anchor weeks (+0.62 mb/d w/e Jul 10, +0.41 mb/d w/e Jul 17) — a thin, two-data-point basis; treat any single-week use of the rounded constant as provisional.

**Carried structural gaps, re-assessed for the new scope:**
- **Alpha (China demand/reserve split) — unsourced, RESOLVED as disclosed tension, band unchanged (Decisions §9 D4).** v1.0 modeled `china_reserve_draw` at 1.6 mb/d (midpoint alpha=0.5 × 3.2 mb/d import drop). The research doc surfaces **two external figures that disagree with each other, not only with the model**:
  - **Reuters/Clyde Russell column:** China tapping reserves at ~0.5 mb/d (May), rising to ~0.94 mb/d (June).
  - **IEA July OMR:** "~41 million barrels from reserves in June alone" ≈ 1.37 mb/d (June) — much closer to, though still below, the modeled 1.6 mb/d midpoint.

  The two June figures (0.94 vs. 1.37 mb/d) are themselves ~45% apart, which is the first-order finding: this is not "the model vs. one clean observed number," it is "the model vs. two press/aggregator-relayed estimates that do not agree with each other." **Plausible scope mismatch:** Reuters' figure may track visible/commercial tank-farm drawdown specifically, while the IEA figure may capture the fuller pool (state strategic reserve + commercial); `china_reserve_draw` in the model is not scoped identically to either. This does **not** license narrowing the alpha band or re-centering it on either observed pace — doing so would resolve a hidden parameter against a proxy figure of uncertain and possibly mismatched scope. **Resolution: disclosed tension, band unchanged** ([0.3, 0.7], midpoint 0.5). §5 adds a registered monthly China check (customs import level + IEA OMR reserve-draw commentary) as a repeatable, dated external observable so this tension accumulates a track record rather than remaining a single-snapshot flag; it does not, by itself, resolve alpha.
- **Trough gap (v1.0 C9/C12) — RETIRED for crisis-2.0, not transferred.** The v1.0 trough gap (MC [857, 1150] Mbbl vs EIA-implied [1,300, 1,400]) was diagnosed as a Q1–Q2 front-loaded-supply shortfall specific to the **benign conditioning scenario's** initial buffer trajectory (`docs/ARCHITECTURE.md`: "Do NOT extrapolate Q3 residual... that residual was specific to the post-MOU Cape supply pulse in the benign scenario"). Crisis-2.0 re-initializes `B_0` from the actual day-133 depleted state rather than re-running the same Q1–Q2 trajectory, so the mechanism that produced the v1.0 trough gap does not apply to a fresh crisis-2.0 run. **Rationale for retirement, not transfer:** the gap was a property of a specific historical trajectory (Feb–Jul 2026 under benign assumptions), not a standing structural defect in the buffer mechanism itself (`R_available` taper, M6, is DIRECTION-VALIDATED and carries forward unchanged). A *new* trough-dynamics validation test should be written against crisis-2.0's own re-initialized trajectory and EIA targets once those exist — it is a new test, not a resurrection of the old one with new numbers.

---

## 8. Build order

Sequenced, one-contained-task prompts. Each names its input/output contract and acceptance test, per the standing "build one module at a time" rule.

1. **Params file updates (no code).** Add all NEW rows from §3 to `params/params.yaml` with full metadata (value/unit/band/source/as_of/rationale/confidence/observability/market_priced). Update `iea_committed_stock`, mark Gulf shut-in path as time-varying inputs (new params for the piecewise path), add SPR params, export-pull params, WPSR anchor params, macro coefficient params, the `cape_remaining`/`new_loadings` ledger params (§2 Module 0), and the two dual-guard placeholder params (`max_historical_demand_destruction_frac`, `p_star_historical_max_real`, both `value: null`, per §2/§3 — do not source them in this step, that is step 2). CUT `eia_anchor_*`, `epsilon`, `a`, `eta_r`, `kappa`, `delta_D_base`, and the smoke-test placeholders per §4. Implement the config load-time validation guard (§2, "Config validation guard") in the same pass, since it depends on knowing the final param key set. **Acceptance test:** `python -m src.io` (or existing params-loader smoke test) parses the file with no missing-metadata errors; no `value` changed for any CARRY UNCHANGED param; a deliberately-malformed test config (referencing a CUT param, or `eia_steo` under `scenario: crisis2`) fails to load with a clear error.
   *Input: this spec §3, §4. Output: updated `params/params.yaml`, config loader validation logic, no other code changes.*

2. **Guard-anchor sourcing (small, standalone task — precedes all Module 2 work). DONE (2026-07-24).** Sourced `max_historical_demand_destruction_frac` = 0.05 [0.03, 0.08] (anchor: 1979–81 second oil shock, largest short-run price-driven global demand contraction on record) and `p_star_historical_max_real` = 222 USD/bbl 2026-real [205, 230] (anchor: 2008 Brent settlement peak $146.08, CPI-U-deflated to 2026 dollars). Placeholder `null` values and provisional bands from step 1 replaced with sourced value/band/source/as_of/rationale. **Acceptance test:** both params carry a primary or well-attributed secondary source and a non-null value before Module 2 (step 5) is built — confirmed; see `tests/test_io.py::test_dual_guard_anchors_sourced_and_within_band`.
   *Input: literature/EIA/historical-price research. Output: sourced `max_historical_demand_destruction_frac`, `p_star_historical_max_real` in `params/params.yaml`.*

3. **Module 1 — US balance block (`src/us_balance.py`, new).** Implement Module 1a (commercial stock state variable) and Module 1b (SPR ledger with the two-switch floor logic and deliverability taper) as a standalone, testable unit against Module 0's output contract (consumed as a given exogenous series in this step — stub/mock Module 0's output for unit testing). **Acceptance test:** `tests/test_us_balance.py` — SPR never draws below 252.4 Mbbl under Switch A; taper reduces effective withdrawal rate as SPR falls; commercial stock ledger has no SPR flow leakage (structurally separate state).
   *Input: params from step 1, a stub Module 0 output series. Output: `B_us(t)`, `SPR(t)`, `X_us(t)` (export-pull flow) time series.*

4. **Module 0 re-initialization (corrections applied).** Apply the three research corrections (§2) to the existing re-init checklist in `docs/ARCHITECTURE.md`: update `iea_committed_stock` to **~104 Mbbl** (124 Mbbl @ source date, rolled to the day-133 init epoch at 1.8 mb/d — §2 Init epoch / Correction 1), add the time-varying Gulf shut-in path, add the Bab-al-Mandab-blockade scenario branch to the bypass parameterization, implement the cape-routing in-flight exhausting ledger (§2 Module 0, D1 arithmetic: init `cape_remaining` ≈ 84.7 Mbbl, `new_loadings = 0` hard-coded), and perform the epoch-alignment roll for `B_0` and `china_reserve_stock` flagged in §3. This re-uses `src/recovery.py` / `src/buffer.py` with new inputs — no new module. **Acceptance test:** existing `tests/test_buffer.py` / `tests/test_recovery.py` pass unchanged (structural invariants hold); a new assertion confirms the time-varying shut-in path integrates to the IEA-reported cumulative shortfall within a stated tolerance; a new assertion confirms the cape ledger reaches exactly 0 at the window-end day and never goes negative.
   *Input: corrected params. Output: `G_resid(t)`, `R_available(t)`, `P_star_global(t)` — the Module 0→1 handoff contract.*

5. **Module 2 — isoelastic price block (`src/price.py`, extend).** Add the isoelastic demand-destruction form (eps_h reinterpreted as the P0-matched constant elasticity, §2) and the dual valid-range guard (using the sourced values from step 2) alongside — not replacing, until crisis-2.0 is the active scenario — the existing linear form. Re-source the `futures_implied` P_mkt anchors to the live term structure (front WTI low-to-mid $80s, Brent Sep ~$88.1, as_of 2026-07-17, per §3 P0/anchor row) — this task MUST ALSO re-index the anchors' `futures_anchor_day_*` values to the crisis-2.0 clock (day 0 = 2026-07-08), not just refresh the prices; the current anchors are day-indexed to the old benign clock (day 0 = 2026-02-25) and are rejected under `scenario: crisis2` by the stale-futures-anchor guard (`src/io.py:validate_config` check 1b, added 2026-07-24) until both the price refresh and the re-index are done and `futures_anchor_vintage.anchors_valid_for_scenario` in `params.yaml` is updated to cover `crisis2`. Wire Module 1's `B_us(t)` into P★_US. **Acceptance test:** `tests/test_price.py` — new isoelastic-form tests confirm the dual guard fires correctly (ordinal-only) whenever EITHER sourced threshold from step 2 is exceeded, and permits cardinal claims only when BOTH hold; existing linear-form tests (v1.0, frozen) remain green and untouched. Additionally, confirm the re-indexed anchors' day values are relative to the 2026-07-08 crisis-2.0 epoch (not the old 2026-02-25 clock) before updating `anchors_valid_for_scenario`.
   *Input: Module 1 outputs + isoelastic form + sourced guard anchors (step 2) + re-sourced futures anchors. Output: P★_US(t), scenario-conditional P★ bounds under the three named scenario sets.*

6. **Module 3 — Block D minimal (`src/macro.py`, new).** Implement the single aggregate GDP-transmission channel (WP2615 elasticity) and the single distributional-incidence channel (qualitative + AAA retail pass-through), reading Module 2's P★/P_mkt gap as input. **Acceptance test:** `tests/test_macro.py` — a 15%-disruption input reproduces the WP2615 ~0.3pp GDP figure within a stated tolerance (regression-style pin, not a live re-estimation); distributional channel asserts sign only (consumer burden negative, producer gain positive) since it is qualitative.
   *Input: Module 2's P★/P_mkt gap. Output: GDP-impact estimate, distributional direction.*

7. **Tests/validation sweep.** Run `validation/robustness.py` and `validation/sensitivity.py` against the new crisis-2.0 config (`scenario: crisis2` in `config.yaml`, new enum value, `benign` untouched). **Acceptance test:** sensitivity sweep over `T_ceiling × BP_now` (per `docs/ARCHITECTURE.md`'s existing instruction) plus the new export-pull elasticity and SPR taper parameters; no regression in `benign` scenario's frozen outputs.

8. **Figures.** Regenerate crisis-2.0 charts (buffer trajectory, SPR ledger, P★_US bounds) via `make run` under the new scenario. **Acceptance test:** deterministic regeneration (same seed, same output) confirmed by re-running `make run` twice and diffing outputs.

---

## 9. Decisions (resolved 2026-07-23)

### D1. Cape-routing mechanism: CUT or ZERO-OUT for crisis-2.0?

*Original framing:* The non-Iranian stranded-crude rerouting mechanism (`cape_routing_mbbl`, central 93 Mbbl, Kpler Jun 17 snapshot) was sized for the benign partial-reopening episode. A materially similar pattern (crude stranded inside the Gulf, rerouting via extended sea route) could plausibly recur if the Bab al-Mandab blockade forces new stranded-crude routing — but no sourced figure exists for a crisis-2.0-specific recurrence.

**RESOLVED: neither CUT nor ZERO-OUT.** Reclassified as an **in-flight exhausting ledger**: cargoes loaded pre-escalation continue arriving regardless of the blockade, because the crude was already in transit when the Jun 17 snapshot was taken. Initialize `cape_remaining` at the balance still outstanding from the original uniform-93-Mbbl pulse as of the crisis-2.0 init date, computed as:
- Arrival window: old-clock day 125–215 (90 days), uniform rate 93/90 = 1.0333 Mbbl/day.
- Crisis-2.0 init (2026-07-08) = old-clock day 133 → 8 days elapsed inside the window → 8 × 1.0333 ≈ 8.27 Mbbl already arrived.
- `cape_remaining` at init ≈ 93 − 8.27 ≈ **84.7 Mbbl**, continuing to arrive at the same rate until the ledger empties (~old-clock day 215, late Sep 2026).
- **New loadings = 0, hard-coded** — extrapolation beyond the Jun-17 Kpler snapshot remains prohibited per the standing rule; the ledger self-extinguishes and is not replenished.

Full arithmetic and mechanism spec: §2 Module 0. Reconciliation table row updated (§3); removed from the cut-list candidates (§4).

### D2. `eia_steo` mode: cut the code path entirely, or leave it dormant?

*Original framing:* §4 (prior draft) recommended cutting the STEO anchor *values* but leaving the mode's plumbing in place, since `docs/ARCHITECTURE.md` treats it as "void," not "broken."

**RESOLVED: CUT ENTIRELY**, mode plumbing and `eia_anchor_*` params both. **Rationale:** a dormant mode pointing at void anchors is a silent-failure footgun — nothing stops a future config from selecting `p_mkt_mode: eia_steo` under `scenario: crisis2` and running silently on data that assumed a ceasefire that collapsed months ago. Reinstatement cost is ~zero: the code is fully preserved at tag `v1.0-benign-wrap`, so nothing is lost by cutting it from the active tree. Cut list (§4) updated; the new config validation guard (§2) additionally rejects this combination defensively, belt-and-suspenders.

### D3. Isoelastic valid-range guard threshold

*Original framing:* §2 Module 2 proposed `ΔD(P★)/D_base > 0.15` as the new ordinal-only guard, replacing `P★ > 2×P0`. The number was unsourced — a placeholder analogous in spirit to the old guard, not a derived figure.

**RESOLVED: replace the single placeholder with a DUAL GUARD.** Cardinal claims are permitted only where **both** conditions hold:
1. Implied price-channel demand destruction ≤ `max_historical_demand_destruction_frac` × `D_base` — anchored to the 1979–81 second oil shock, the largest short-run price-driven global demand contraction on record (~5% order of magnitude).
2. P★ ≤ `p_star_historical_max_real` — the 2008 price peak expressed in 2026 real dollars.

Beyond either bound: ordinal only. Both anchors are named params.yaml entries (`max_historical_demand_destruction_frac`, `p_star_historical_max_real`) **sourced 2026-07-24** — values 0.05 and 222 USD/bbl 2026-real, bands [0.03, 0.08] and **[205, 230]** USD/bbl 2026-real respectively (narrowed 2026-07-24 from the placeholder [195, 235] once pinned — see §2/§3). Build order §8 step 2 complete. Full spec: §2 Module 2.

### D4. Alpha tension (§7): does the observed China reserve-draw pace warrant narrowing the alpha band?

*Original framing:* The Reuters/IEA figures may be measuring "China's total reserve drawdown" rather than specifically the `(1-alpha) × china_import_drop` quantity the model's `china_reserve_draw` represents.

**RESOLVED: disclosed tension, band unchanged** ([0.3, 0.7], midpoint 0.5 — not narrowed, not re-centered). Both observed figures are now recorded, and their *mutual* disagreement is the headline, not just their gap from the model: Reuters/Russell ~0.5 mb/d (May) → ~0.94 mb/d (June), vs. IEA July OMR "~41 Mbbl from reserves in June alone" ≈ 1.37 mb/d — the IEA figure sits much closer to the model's 1.6 mb/d than the Reuters figure does. Plausible scope mismatch flagged: Reuters' figure may track visible commercial tank-farm drawdown; IEA's may capture the fuller pool including state strategic reserves — neither obviously matches `china_reserve_draw`'s scope. Full writeup: §7. **New addition to the grading protocol (§5):** a registered **monthly China check** — customs import level + IEA OMR reserve-draw commentary, registered before each month's release — as a repeatable external observable on alpha. This does not resolve alpha; it builds a dated track record so the tension can be revisited with more than two data points.

### D5. Config structure: single `config.yaml` or per-scenario files?

*Original framing:* `config.yaml` currently has a single `scenario: benign` value; `docs/ARCHITECTURE.md` implies renaming to `adverse`; this spec's cut list implies a further `crisis2` value.

**RESOLVED: single `config.yaml`** with an expanded `scenario` enum (`benign | adverse | crisis2`), **plus a load-time validation guard** that fails loudly on inconsistent scenario/vintage combinations rather than allowing a silent misconfiguration. Four specific checks (void-anchor guard, removed-param guard, scope guard, cape-ledger guard) are specified in §2, "Config validation guard." Implementation lands with the params/config build task (§8, step 1).
