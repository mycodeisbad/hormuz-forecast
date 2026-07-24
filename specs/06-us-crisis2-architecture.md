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

This is `docs/ARCHITECTURE.md`'s re-initialization, not a new module. Restated here as the upstream contract the US block consumes, with three corrections from the July 23 research doc folded in.

**Inputs (re-sourced initial state, per `docs/ARCHITECTURE.md` + research corrections):**
- `B_0`, `BL_stock_0`, `iea_committed_stock`, `china_reserve_stock`, `P0`, `T_now`, `T_ceiling`, `BP_now`, P_gulf recovery curve — all re-sourced from crisis-2.0 day 0 (2026-07-08) per the existing checklist.
- **Correction 1 — IEA remaining stock.** `docs/ARCHITECTURE.md` used ~161 Mbbl remaining (133 days × 1.8 mb/d from the 400 Mbbl committed total). The July 2026 OMR (publ. Jul 10) states ~276 Mbbl had been released as of that report, leaving **~124 Mbbl** remaining. **Vintage discrepancy, recorded not silently overwritten:** the 161 figure was a model-computed drawdown at the announced 1.8 mb/d rate; the 124 figure is IEA's own reported remaining balance and is the newer, primary-sourced vintage. Adjudication: **use 124 Mbbl** as `iea_committed_stock` at crisis-2.0 day 0 — it is the directly-reported figure, not a rate-derived inference, and postdates the 161 estimate by ~2 weeks of real releases. The 37 Mbbl gap between the two (161 vs 124) implies an effective draw pace somewhat above the modeled 1.8 mb/d during that window; this is noted as an open reconciliation item in §7, not resolved by tuning the rate.
- **Correction 2 — Gulf shut-ins, now time-varying.** `docs/ARCHITECTURE.md` treated Gulf shut-ins as inheriting the existing (effectively static) recovery-curve parameterization. The research doc shows shut-ins were **never flat**: IEA April OMR ~12.8 mb/d (peak, matches the model's prior ~12.2 static assumption), IEA May OMR >14 mb/d (true peak), IEA July OMR ~11.4 mb/d for June (EIA STEO: 8.3 mb/d average June, peaking 11.2 mb/d in May). **Action: replace the static 12.2 mb/d shut-in assumption with an explicit time-varying path** — piecewise: ramp to peak ~12–14 mb/d (Apr–May), step down to ~8–11 mb/d (June), with a **discrete post-Jul-8 re-escalation step-up as a named scenario branch** (not baseline — no post-escalation figure has been published as of Jul 23). This is a shape change to the existing Block B shut-in input, not a new mechanism.
- **Correction 3 — Bab al-Mandab / bypass status.** `docs/ARCHITECTURE.md`'s `BP_now` treatment assumed bypass (Yanbu/ADCOP overland routing) as a live, if degraded, capacity. The research doc confirms Bab al-Mandab traffic (~7.4 mb/d in June) was real and Yanbu-fed, but on **2026-07-20 the Houthis formally declared a naval blockade of Saudi Arabia**, and by Jul 22 tankers had begun diverting. **Action: Bab al-Mandab/Yanbu bypass moves from "degraded but live" (baseline) to a DECLARED BLOCKADE.** The Yanbu-contingent bypass path is now a **live scenario branch** (bypass degrades toward zero if the blockade holds) rather than the baseline assumption; baseline should use the pre-blockade `BP_now` as of Jul 19 with the blockade scenario as the explicit downside branch, since no post-blockade AIS-tracked bypass volume has been published as of Jul 23.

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

**New valid-range guard:** the linear guard (`P★ > 2×P0` ⇒ ordinal-only) was a proxy for "outside the region where the linear Taylor approximation of the isoelastic curve is trustworthy." Under the isoelastic form directly, the guard becomes: **ordinal-only whenever the implied demand destruction at P★ would exceed a physically plausible fraction of `D_base`** (recommend retaining a numeric ceiling — e.g., `ΔD(P★)/D_base > 0.15` — as the new guard; exact threshold is a DECISION NEEDED, see §9 item 3). The `2×P0` linear guard is **superseded**, not deleted from history — CLAIMS.md's existing C1–C4 ordinal findings stand as-is (they were computed under the linear form and are frozen v1.0 results); the new guard applies only to crisis-2.0 Module 2 runs.

**P_mkt stays exogenous.** No mode change in kind: `futures_implied` remains the live mode (piecewise-linear through observed front-month Brent/WTI term structure), re-anchored to the current curve (mid-July: WTI Aug ~$82.5, Brent Sep ~$88.1). `eia_steo` mode stays available structurally but its current anchors are void (June/July STEO assumed MOU held) — this is unchanged from `docs/ARCHITECTURE.md`'s existing "do NOT re-use eia_steo mode" instruction.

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

---

## 3. Reconciliation table

| Param | Old value/treatment | New value/treatment | Source + as_of | Action |
|---|---|---|---|---|
| `iea_committed_stock` | ~161 Mbbl remaining (rate-derived: 400 − 133d×1.8) | **~124 Mbbl remaining** | IEA July 2026 OMR (publ. 2026-07-10); ~276 Mbbl of 400 released | UPDATE (vintage conflict recorded, see §2 Correction 1) |
| Gulf shut-in path | Static ~12.2 mb/d | Time-varying: ramp to peak 12–14 mb/d (Apr–May) → 8–11 mb/d (June); post-Jul-8 step-up as scenario branch | IEA Apr/May/Jul OMR; EIA July STEO | MAKE TIME-VARYING |
| `us_export_surge` | 0.0 (reclassified into `P_und`, band [0.0, 0.5]) | Price-responsive export-pull channel: central ~1.5 mb/d crude + ~1 mb/d products (~2.5–3 mb/d total observable delta), function of global-minus-US price spread | EIA STEO, DOE export data, Kpler; as_of 2026-07-23 | UPDATE (mechanism change: fixed constant → price-responsive flow; new param, see below) |
| BP/Yanbu treatment | `BP_now`: degraded-but-live bypass capacity | Baseline: pre-blockade `BP_now` (as of ~Jul 19). Declared-blockade degradation: **live scenario branch**, not baseline | Houthi blockade declaration, 2026-07-20; Kpler tanker diversions, Jul 22 | UPDATE + NEW scenario branch |
| `cape_routing_mbbl` / cape mechanism | Central 93 Mbbl (non-Iranian, Kpler Jun 17 snapshot), band [75, 93] | **CARRY UNCHANGED — do not extrapolate.** Extrapolation prohibited per standing rule (no sourced post-Jun-17 loading figure exists); v1.0's Q3 residual (+0.71 mb/d) explicitly does not transfer to crisis-2.0 (`docs/ARCHITECTURE.md`, "What Not to Do") | Kpler, 2026-06-17 | CARRY UNCHANGED (mechanism itself likely CUT for crisis-2.0 — see §4) |
| `china_import_drop` | 3.2 mb/d (band [2.5, 4.0]) | **CARRY UNCHANGED — corroborated.** China customs: 11.6→7.1–7.8 mb/d (May/June 2026) matches ~3.0–3.5 mb/d drop | China customs data, released 2026-07-14 | CARRY UNCHANGED (corroboration strengthens confidence, does not change value) |
| `alpha` (China demand/reserve split) | null, midpoint 0.5, band [0.3, 0.7]; implies `china_reserve_draw` = 1.6 mb/d at midpoint | **TENSION FLAGGED, not resolved.** Reuters/IEA-sourced observed pace: ~0.5 mb/d (May) → ~0.94 mb/d (June) — both below the modeled 1.6 mb/d midpoint-implied draw | Reuters (Clyde Russell column); IEA July OMR ("~41 Mbbl in June alone" ≈ 1.37 mb/d) | CARRY UNCHANGED, flag tension (see §7; do not tune alpha to match observed pace — that would be reverse-engineering a hidden parameter from a proxy figure of uncertain scope) |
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
| `sanguine` P_mkt mode | **CUT** | A "market held near P0" narrative mode; the current crisis (spiking, backwardated, actively re-escalating) makes this scenario assumption actively misleading rather than merely unused. |
| `converge` P_mkt mode | **CUT** | Depends on `P_mkt_converge_lag`, itself flagged UNSOURCED in params.yaml with no real-world counterpart series ("even the 'estimated' tag is generous"). No data path exists to calibrate it for crisis-2.0 either. |
| `eia_steo` P_mkt mode (June/July STEO anchors specifically) | **CUT (anchors only; mode plumbing may stay)** | `docs/ARCHITECTURE.md` already states "do NOT re-use eia_steo mode" — both STEO vintages assumed MOU held, now void. The mode's code path can stay dormant (harmless), but the anchor *values* should be removed from the default config, not silently left pointing at void data. |
| Benign scenario configs (`config.yaml scenario: benign` and its params) | **ZERO-OUT (keep, do not delete)** | The benign scenario is the frozen, tagged (`v1.0-benign-wrap`), publicly-cited historical run (FINDINGS.md, CLAIMS.md). Deleting its config would break reproducibility of a published result. Keep the config path; crisis-2.0 runs use `scenario: adverse` / a new `scenario: crisis2` value, never overwriting `benign`. |
| `july_vintage.py` | **CUT** | Purpose-built one-shot comparison script for the June-vs-July STEO vintage question, specific to the benign-scenario Q3 residual investigation (now closed, disclosed-gap C11). Superseded by the general principle that crisis-2.0 uses `futures_implied`, not STEO vintages, at all. |
| Backlog mechanism (`BL_stock_0`, floating-storage pulse) | **ZERO-OUT** | Exhausted in v1.0 (day ~8) and confirmed still at 0 Mbbl at crisis-2.0 day 0 (`docs/ARCHITECTURE.md`). But a new floating-storage buildup under an active blockade (tankers backing up at a closed corridor) is physically plausible in crisis-2.0 and would reuse this exact mechanism — keep the general stock-and-release structure, set initial value to 0, do not delete the mechanism. |
| `all_reserves` bracket (`buffer_scope: all_reserves`, `B_0_allreserves`, `R_max_allreserves`, `B_floor_allreserves`, `B_floor_strategic_physical`, `political_reserve_strategic`) | **ZERO-OUT** | Upper-bound bracket scenario, not the primary case, but structurally still a valid sensitivity bracket for a crisis-2.0 run (the commercial/strategic/China split doesn't change in kind). Keep the mechanism; re-source the China sub-component figures if the bracket is actually run (do not carry the old China figures forward uncritically — see §7 alpha tension). |
| Cape routing mechanism (`cape_routing_mbbl`, `cape_arrival_start_day`, `cape_arrival_duration_days`) | **See DECISIONS_NEEDED #1** | Genuinely ambiguous: the mechanism (non-Iranian stranded crude rerouting) is scenario-specific to the benign partial-reopening episode that produced it, but a materially similar rerouting could recur if the Bab al-Mandab blockade forces a new stranded-crude pattern. Put in DECISIONS_NEEDED rather than choosing. |
| Block D placeholder params (`eta_r`, `kappa`) | **CUT** | Both null, `source: "Hamilton-type literature"` / `"Kilian"` with no as_of and no wiring — generic placeholders for a Block D that this spec now defines concretely (§2 Module 3, anchored to WP2615/FEDS Notes instead). Superseded by the new Module 3 spec, not merely unused. |
| Smoke-test placeholders (`BP_ramp_days`, `P_gulf_now`, `P_gulf_ceiling`, `P_gulf_ramp_days`, `T_ramp_days`) | **CUT** | params.yaml already marks these "superseded by Block B... Block A smoke-test only," unused by the main run in v1.0 and with no role in the new US-focused stack. |
| `delta_D_base` (flat EIA demand-swing haircut) | **CUT** | params.yaml already documents this as "NOT WIRED INTO THE ACTIVE RATIONING-RACE MECHANISM," kept only for a legacy Block-B curve. The isoelastic Module 2 form fully replaces this channel's role for crisis-2.0. |
| EIA-inversion task (reverse-engineer B_0/supply params from EIA trough target) | **Already CUT** (CLAIMS.md, MODEL_CARD.md) | Restated here only for completeness: the conditioning scenario that motivated it (benign recovery) is dead; do not resurrect for crisis-2.0 without a new named target. |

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

---

## 6. Integrity constraints (carried forward + new)

**Carried forward verbatim from CLAIMS.md / MODEL_CARD.md:**
- Never tune parameters to improve in-sample fit or make a backtest pass.
- Do not cite an ordinal-only P★ value as a $/bbl magnitude or market-price forecast.
- Do not present the blended/aggregate hidden-supply figure as a hidden-information edge without the observable/unobservable split.
- Chart-read and aggregator-relayed figures are banded, not point-cited, until confirmed against a primary source.

**New, specific to crisis-2.0 US block:**
- **No P_mkt forecasts anywhere, including the Module 4 signal stub.** The signal layer may flag a *divergence* between P★ and P_mkt; it may never assert what P_mkt will do next.
- **New isoelastic guard (§2 Module 2)** replaces the `P★ > 2×P0` linear guard for crisis-2.0 runs; the old guard's historical outputs (CLAIMS.md C1–C4) are not retroactively reinterpreted under the new guard — they remain v1.0, linear-form, frozen results.
- **SPR draws are never presented as model predictions**, under any framing — not "the model anticipated the SPR drawdown," not as a component of a graded forecast. SPR is scenario input, full stop (§1b, §5).
- **Press/aggregator relays** (IEA OMR relays via news outlets, third-party SPR trackers like the OilPriceAPI mirror cited in the research doc) **may seed bands but not point values** without primary (EIA/DOE/GAO/IEA-direct) confirmation. Example already flagged in the research doc: the 311.4 Mbbl SPR tracker figure (Jul 22) is a relay and must not be cited as a point value ahead of the next EIA primary print.

---

## 7. Disclosed gaps

**Imported from the research doc's unresolved list:**
- **Days-of-supply** (SPR and commercial) as single published EIA figures — not retrieved; computable from stocks ÷ products-supplied but not sourced as a direct EIA statistic. Treat any days-of-supply figure used downstream as derived, not quoted.
- **Income-quintile gasoline/energy-burden figures** (EIA RECS) — not retrieved. Module 3's distributional-incidence channel stays qualitative-only until sourced.
- **CFTC NYMEX WTI managed-money net length** — only ICE Futures Europe fragments retrieved (net-short), not the clean NYMEX disaggregated figure. Do not cite a NYMEX managed-money number; the ICE fragment may be noted as directional color only.
- **OECD commercial inventories, absolute barrel count** — only a May 2026 aggregator approximation (~2,626 Mbbl) plus an EIA year-end STEO projection (<2.3 Bbbl by Dec 2026); no primary-confirmed current absolute figure.
- **2026-specific "rockets and feathers" (asymmetric retail pass-through) quantitative estimate** — the qualitative phenomenon is well-established in the literature; no 2026-specific coefficient was retrieved. Module 3's gasoline pass-through stays a literature-anchored rule of thumb, not a fitted 2026 estimate.

**Carried structural gaps, re-assessed for the new scope:**
- **Alpha (China demand/reserve split) — unsourced, now with an observed-pace tension.** v1.0 modeled `china_reserve_draw` at 1.6 mb/d (midpoint alpha=0.5 × 3.2 mb/d import drop). The research doc's observed pace (Reuters: ~0.5 mb/d in May, ~0.94 mb/d in June; IEA: ~41 Mbbl in June ≈ 1.37 mb/d) sits below the modeled 1.6 mb/d central estimate. This does **not** license silently narrowing the alpha band or re-centering it on the observed pace — the observed figures are themselves press-relayed estimates of uncertain scope (reserve draw vs. total import-shortfall coverage may not be measuring the same thing `china_reserve_draw` measures). **Recorded as an open tension** (§3 table); resolution requires a primary Chinese-customs-adjacent source disaggregating reserve draw specifically, not a re-tuning of alpha to fit the Reuters number.
- **Trough gap (v1.0 C9/C12) — RETIRED for crisis-2.0, not transferred.** The v1.0 trough gap (MC [857, 1150] Mbbl vs EIA-implied [1,300, 1,400]) was diagnosed as a Q1–Q2 front-loaded-supply shortfall specific to the **benign conditioning scenario's** initial buffer trajectory (`docs/ARCHITECTURE.md`: "Do NOT extrapolate Q3 residual... that residual was specific to the post-MOU Cape supply pulse in the benign scenario"). Crisis-2.0 re-initializes `B_0` from the actual day-133 depleted state rather than re-running the same Q1–Q2 trajectory, so the mechanism that produced the v1.0 trough gap does not apply to a fresh crisis-2.0 run. **Rationale for retirement, not transfer:** the gap was a property of a specific historical trajectory (Feb–Jul 2026 under benign assumptions), not a standing structural defect in the buffer mechanism itself (`R_available` taper, M6, is DIRECTION-VALIDATED and carries forward unchanged). A *new* trough-dynamics validation test should be written against crisis-2.0's own re-initialized trajectory and EIA targets once those exist — it is a new test, not a resurrection of the old one with new numbers.

---

## 8. Build order

Sequenced, one-contained-task prompts. Each names its input/output contract and acceptance test, per the standing "build one module at a time" rule.

1. **Params file updates (no code).** Add all NEW rows from §3 to `params/params.yaml` with full metadata (value/unit/band/source/as_of/rationale/confidence/observability/market_priced). Update `iea_committed_stock`, mark Gulf shut-in path as time-varying inputs (new params for the piecewise path), add SPR params, export-pull params, WPSR anchor params, macro coefficient params. **Acceptance test:** `python -m src.io` (or existing params-loader smoke test) parses the file with no missing-metadata errors; no `value` changed for any CARRY UNCHANGED param.
   *Input: this spec §3. Output: updated `params/params.yaml`, no code changes.*

2. **Module 1 — US balance block (`src/us_balance.py`, new).** Implement Module 1a (commercial stock state variable) and Module 1b (SPR ledger with the two-switch floor logic and deliverability taper) as a standalone, testable unit against Module 0's output contract (consumed as a given exogenous series in this step — stub/mock Module 0's output for unit testing). **Acceptance test:** `tests/test_us_balance.py` — SPR never draws below 252.4 Mbbl under Switch A; taper reduces effective withdrawal rate as SPR falls; commercial stock ledger has no SPR flow leakage (structurally separate state).
   *Input: params from step 1, a stub Module 0 output series. Output: `B_us(t)`, `SPR(t)`, `X_us(t)` (export-pull flow) time series.*

3. **Module 0 re-initialization (corrections applied).** Apply the three corrections (§2) to the existing re-init checklist in `docs/ARCHITECTURE.md`: update `iea_committed_stock` to 124, add the time-varying Gulf shut-in path, add the Bab-al-Mandab-blockade scenario branch to the bypass parameterization. This re-uses `src/recovery.py` / `src/buffer.py` with new inputs — no new module.  **Acceptance test:** existing `tests/test_buffer.py` / `tests/test_recovery.py` pass unchanged (structural invariants hold); a new assertion confirms the time-varying shut-in path integrates to the IEA-reported cumulative shortfall within a stated tolerance.
   *Input: corrected params. Output: `G_resid(t)`, `R_available(t)`, `P_star_global(t)` — the Module 0→1 handoff contract.*

4. **Module 2 — isoelastic price block (`src/price.py`, extend).** Add the isoelastic demand-destruction form and the new valid-range guard alongside (not replacing, until crisis-2.0 is the active scenario) the existing linear form. Wire Module 1's `B_us(t)` into P★_US. **Acceptance test:** `tests/test_price.py` — new isoelastic-form tests confirm the guard fires correctly at the DECISIONS_NEEDED #3 threshold; existing linear-form tests (v1.0, frozen) remain green and untouched.
   *Input: Module 1 outputs + isoelastic form. Output: P★_US(t), scenario-conditional P★ bounds under the three named scenario sets.*

5. **Module 3 — Block D minimal (`src/macro.py`, new).** Implement the single aggregate GDP-transmission channel (WP2615 elasticity) and the single distributional-incidence channel (qualitative + AAA retail pass-through), reading Module 2's P★/P_mkt gap as input. **Acceptance test:** `tests/test_macro.py` — a 15%-disruption input reproduces the WP2615 ~0.3pp GDP figure within a stated tolerance (regression-style pin, not a live re-estimation); distributional channel asserts sign only (consumer burden negative, producer gain positive) since it is qualitative.
   *Input: Module 2's P★/P_mkt gap. Output: GDP-impact estimate, distributional direction.*

6. **Tests/validation sweep.** Run `validation/robustness.py` and `validation/sensitivity.py` against the new crisis-2.0 config (`scenario: crisis2` in `config.yaml`, new value, `benign` untouched). **Acceptance test:** sensitivity sweep over `T_ceiling × BP_now` (per `docs/ARCHITECTURE.md`'s existing instruction) plus the new export-pull elasticity and SPR taper parameters; no regression in `benign` scenario's frozen outputs.

7. **Figures.** Regenerate crisis-2.0 charts (buffer trajectory, SPR ledger, P★_US bounds) via `make run` under the new scenario. **Acceptance test:** deterministic regeneration (same seed, same output) confirmed by re-running `make run` twice and diffing outputs.

---

## 9. DECISIONS_NEEDED

1. **Cape-routing mechanism: CUT or ZERO-OUT for crisis-2.0?**
   The non-Iranian stranded-crude rerouting mechanism (`cape_routing_mbbl`, central 93 Mbbl, Kpler Jun 17 snapshot) was sized for the benign partial-reopening episode. A materially similar pattern (crude stranded inside the Gulf, rerouting via extended sea route) could plausibly recur if the Bab al-Mandab blockade forces new stranded-crude routing — but no sourced figure exists for a crisis-2.0-specific recurrence.
   **Recommendation: ZERO-OUT** (keep the mechanism, set the flow to 0 pending a new sourced figure) rather than CUT, because the *mechanism* (a finite, dated, AIS-trackable arrival pulse) is reusable machinery, not a benign-scenario-specific assumption — only the 93 Mbbl figure is scenario-specific.
   **Case for the alternative (CUT):** the mechanism's entire calibration provenance (Kpler snapshot, arrival-window dates) is benign-scenario-specific; keeping dead code with a zeroed parameter risks a future session re-populating it with an untested figure under time pressure. A clean CUT with a note in this spec is more honest about the fact that a crisis-2.0 stranded-crude pulse would need its own from-scratch sourcing anyway.

2. **`eia_steo` mode: cut the code path entirely, or leave it dormant?**
   §4 recommends cutting the STEO anchor *values* (June/July 2026 STEO) but leaving the mode's plumbing (`p_mkt_eia_steo` function, `P_MKT_MODES` entry) in place, since `docs/ARCHITECTURE.md` treats it as "void," not "broken."
   **Recommendation:** leave the code path dormant (do nothing this build cycle) — it costs nothing to keep and a future benign-adjacent scenario (e.g., a genuine de-escalation with a fresh STEO) could reuse it with new anchors.
   **Case for the alternative:** dead, misleadingly-named code paths accumulate; if `eia_steo` mode is never going to be used again in this project's remaining life, cutting it now is one less thing to explain to a future session.

3. **Isoelastic valid-range guard threshold.**
   §2 Module 2 proposes `ΔD(P★)/D_base > 0.15` as the new ordinal-only guard, replacing `P★ > 2×P0`. This number is not sourced from anywhere in the research doc or existing specs — it is a placeholder analogous in spirit to the old guard, not a derived figure.
   **Recommendation:** do not accept 0.15 as final; this needs either (a) a literature anchor for "physically implausible demand destruction fraction," or (b) an explicit judgment call sized to the isoelastic curve's own behavior (e.g., picking the P★ at which the isoelastic and linear forms diverge by more than X%, tying the new guard back to the old one's original intent). Flagging for your judgment rather than picking a number and burying the arbitrariness in a rationale field.
   **Case for the alternative (just port `2×P0` unchanged):** simplicity, and direct comparability with v1.0's frozen guard — but it would silently import a linear-form threshold into a nonlinear demand curve where its statistical meaning ("edge of Taylor-approximation validity") no longer applies literally.

4. **Alpha tension (§7): does the observed China reserve-draw pace (0.5–0.94 mb/d) warrant narrowing the alpha band, or is it a different measurement entirely?**
   The Reuters/IEA figures may be measuring "China's total reserve drawdown" (state + commercial reserves combined) rather than specifically the `(1-alpha) × china_import_drop` quantity the model's `china_reserve_draw` represents — these are not obviously the same denominator.
   **Recommendation:** do not narrow the alpha band from this figure alone; treat it as a disclosed tension (as done in §7) pending a source that clarifies whether the Reuters/IEA pace is scoped the same way as the model's `china_reserve_draw`.
   **Case for the alternative:** if the scopes genuinely match, the current alpha band [0.3, 0.7] (midpoint 1.6 mb/d) is measurably too high, and continuing to use it uncritically could reintroduce exactly the kind of un-reconciled-residual problem the v1.0 trough gap (C9/C12) already illustrated. If you have grounds to believe the scopes match, this should be resolved before Module 0's re-init (build step 3) rather than after.

5. **Should `benign` and `crisis2` scenario configs live in one `config.yaml` with a `scenario` switch, or should crisis-2.0 get its own config file?**
   `config.yaml` currently has a single `scenario: benign` value. `docs/ARCHITECTURE.md`'s checklist implies renaming this to `scenario: adverse`; this spec's cut list (§4) implies a `scenario: crisis2` value distinct from both.
   **Recommendation:** keep one `config.yaml` with an expanded scenario enum (`benign | adverse | crisis2` or similar), since `T_cal`, `dt`, `seed` and most mechanism switches (`r_available_shape`, `lag_form`) are scenario-independent — a separate file would duplicate those.
   **Case for the alternative:** a separate `config.crisis2.yaml` makes it structurally impossible to accidentally re-run `benign` with a crisis-2.0-only param leaking in, at the cost of some duplication. Worth your call given how much you weight "impossible to misconfigure" vs. "one source of truth for shared settings."
