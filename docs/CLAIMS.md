# CLAIMS.md — Hormuz Reserve-Depletion Model v1.0 (benign)
**Frozen: 2026-07-08 | Commit: v1.0-benign-wrap**
**Scope: benign-scenario OECD commercial buffer, Feb 25 – Dec 31, 2026**
**Conditioning scenario: MOU holds, benign Hormuz recovery on EIA STEO timeline**

---

## Part I — Claims Register

Evidence tiers:
- **DIRECTION-VALIDATED**: holds across full calibrated parameter band; elasticity-independent
- **REGISTERED-PREDICTION**: pre-committed before data, graded against actuals
- **CONDITIONAL-CARDINAL**: $/bbl or mb/d point estimate; valid only within a stated subspace
- **ORDINAL-ONLY**: direction claim only; magnitude capped out of valid linear range (P★ > 2×P0)
- **DISCLOSED-GAP**: model produces a quantified miss; reported honestly with hypotheses
- **SUPERSEDED**: conditioning scenario voided; grading on hold

| # | Claim | Evidence tier | Supporting test / source | Notes |
|---|---|---|---|---|
| C1 | P★ > P_mkt on **all 92/92 Q3 days** across full eps_h band [0.008, 0.025] | **DIRECTION-VALIDATED** | `test_price.py`; P★ > $144 = 2×P0 on all Q3 steps; `p_star_out_of_valid_range` flag active every Q3 step | Elasticity-independent: even at max eps_h = 0.025, Q3 P★ >> P_mkt. Do not cite as $/bbl magnitude. |
| C2 | P★ > P_mkt on **87–90/92 Q4 days** across full eps_h band | **DIRECTION-VALIDATED** | `test_price.py`; eps_h ∈ {0.008, 0.015, 0.025} all show 87+ Q4 hits | Not elasticity-independent at exact band edges — minimum is 87/92, not 92/92. |
| C3 | Q4 cascading exhaustions contribute **+2.59 mb/d** to Q4 G_resid vs constant-IEA baseline | **CONDITIONAL-CARDINAL** | `validation/eia_reconciliation.py`; decomposition at midpoint params (alpha=0.5, central IEA) | Alpha unobservable; China arm carries high uncertainty. Value is mechanistically correct given params; do not present without the alpha caveat. |
| C4 | Q4 P★ shortfall: **97% ordinal-only** across N=1,000 MC draws; conditional cardinal median = **$13/bbl** (p5=$0, p95=$38) | **ORDINAL-ONLY (aggregate); CONDITIONAL-CARDINAL (3% subspace)** | `validation/isolate_mispricing.py` MC run; valid-range filter in Metrics | The 3% valid-range draws cluster at eps_h ≥ 0.018–0.020 + above-median B_0. Do not cite $38/bbl as the representative figure. |
| C5 | Price cleared ~26% of Q3 demand adjustment; administrative channels (~74%) dominated | **CONDITIONAL-CARDINAL** | EIA 2.3 mb/d total swing, three-channel decomposition: mandated 0.9, physical shortage 0.8, price-elastic 0.6 | Channel attribution depends on eps_h calibration and unmodeled_demand_rationing sourcing. Directionally robust; magnitudes carry ±30% channel-assignment uncertainty. |
| C6 | Q3 draw direction: EASING (Q3 < Q2) — registered Jul 7, graded WIN | **REGISTERED-PREDICTION → GRADED WIN** | `predictions/2026-07-07-registration.md`; graded `2026-07-08-steo-grading.md` | EIA revised Q3 from 7.6 ACCELERATING to 2.2 EASING. Model predicted sign correctly. |
| C7 | Q3 draw magnitude: 5.35 mb/d — registered Jul 7 | **REGISTERED-PREDICTION → MAGNITUDE MISS (+3.15)** | Same grading file | Miss partially explained by Cape Q3 supply (+0.71 residual after Kpler-sourced 93 Mbbl; see C11). |
| C8 | Q4 draw vs build (1.22 draw vs EIA +2.7 build) — registered Jul 7, grades Jan 2027 | **REGISTERED-PREDICTION → SUPERSEDED** | `predictions/2026-07-08-scenario-supersession.md` | MOU collapse voids conditioning. Grading resumes if de-escalation restores benign scenario within 30 days. |
| C9 | Buffer trough ~1,001 Mbbl at day ~312 — registered Jul 7 | **DISCLOSED-GAP → SUPERSEDED** | MC trough [857, 1150] p5–p95 (N=1,000); EIA target [1,300–1,400] | Open structural gap (Q1–Q2 supply undershoot); three hypotheses below. Superseded by escalation. |
| C10 | WPSR week ending Jul 3: **[3,13] Mbbl draw** | **REGISTERED-PREDICTION → MISS (contaminant triggered)** | `predictions/2026-07-08-wpsr-grade.md`; EIA WCESTUS1 Jul 3: 411,357 kbbl; WCRSTUS1 Jul 3: 730,846 kbbl | Actual commercial: **+3.0 Mbbl BUILD**. Grade: MISS. SPR contaminant pre-declared and triggered: SPR drew −6.2 Mbbl, inflating commercial +3.0 Mbbl. Underlying market-driven commercial draw (ex-SPR transfer) ≈ −0 to −3 Mbbl, near low end of registered band. Global draw direction CONTINUING (total incl. SPR: −3.2 Mbbl). |
| C11 | Q3 residual: +0.71 mb/d (July vintage + central 93 Mbbl Cape) | **DISCLOSED-GAP** | `params/params.yaml` cape_routing_mbbl rationale; MODEL_CARD trough dynamics | Lead hypothesis: post-MOU Cape-transit loadings not captured by Kpler June 17 snapshot (AIS-trackable, forward-looking). Reconciliation requires ~157 Mbbl vs sourced ceiling 93 Mbbl. |
| C12 | Trough gap: MC p5–p95 = [857, 1150] vs EIA [1,300–1,400] | **DISCLOSED-GAP** | `validation/isolate_mispricing.py`; MC with Cape [75, 93] band | Three hypotheses: (a) front-loaded Q1–Q2 supply (US SPR, additional non-Gulf OPEC); (b) B_0 understated; (c) dark_fleet upside in [0.5,1.5] band. Rate-limited buffer mechanism rules out Q3+ supply as explanation. |
| C13 | Calibration discipline: every re-sourced param revised downward | **DIRECTION-VALIDATED** | MODEL_CARD Finding #5 table | Five parameters, five downward revisions. Pattern is evidence of discipline, not suppression bias. |

---

## Part II — Mechanism Inventory

| # | Mechanism | What it represents | Why structured this way | What miss it explains | Evidence tier |
|---|---|---|---|---|---|
| M1 | **Bypass-as-transit-capacity** (`gulf_to_market = min(P_gulf, T+BP)`) | Yanbu (Saudi) + ADCOP (UAE) overland pipeline capacity — physically delivers crude to the Red Sea / Mediterranean WITHOUT transiting Hormuz | BP is a routing constraint on P_gulf, not an independent supply source. Bypass = capacity ceiling inside `min()`, so it only matters when T is insufficient. Adding it as a parallel supply source would create phantom supply (prior bug, fixed). | Stabilises Gulf supply at crisis onset without inflating the balance; prevents phantom 9 mb/d bypass supply from erasing the rationing signal | DIRECTION-VALIDATED (logical identity, not empirical) |
| M2 | **Backlog release** (BL_stock_0=20 Mbbl, release_rate=2.5 mb/d) | Floating-storage excess at Hormuz onset — tankers already loaded and waiting to deliver when the crisis began | One-time finite pulse; depletes in ~8 days. Not a sustainable flow. Modeled as a separate stock so it exhausts rather than persisting as a background rate. | Q1 draw-rate peak: without backlog, day-0 draw is steeper; backlog softens the opening week before it exhausts | CONDITIONAL-CARDINAL (small term, well-sourced) |
| M3 | **Cape routing pulse** (`cape_routing_flow(t, params)`, central 93 Mbbl over days 125–215) | Non-Iranian crude stranded inside the Gulf at partial reopening, arriving at refineries via extended sea route with lag. Sourced: Kpler, Jun 17, 2026 (Saudi 42.5 + UAE 18.4 + Iraq 15 + others = 93 Mbbl AIS-tracked non-Iranian). | Observable, AIS-tracked, non-Iranian only (Iranian 72 Mbbl excluded: already accounted for in dark_fleet_supply 1.0 mb/d ongoing rate). Added to S(t) as a uniform daily flow over the arrival window. Cape supply is DISTINCT from OOM/dark_fleet — non-overlapping by origin and accounting scope. | Q3 magnitude miss (+0.71 mb/d at central 93 Mbbl). Lead hypothesis for the remaining residual: additional post-MOU loadings not in the June 17 Kpler snapshot, estimated at ~157 Mbbl for full reconciliation. Rate-limited buffer means Cape has no trough effect. | DISCLOSED-GAP (partial; see C11) |
| M4 | **IEA committed-stock depleting ledger** (400 Mbbl, 1.8 mb/d, taper onset day ~188) | IEA coordinated strategic release from member stockpiles, publicly announced Mar 11, 2026. Modeled as finite stock depleting at 1.8 mb/d with proportional taper as stock approaches zero. Second release (iea_recommitment_stock=0) not assumed in base case. | Converts a constant supply background into an exhausting flow so the Q3/Q4 cascade is explicit. Pre-exhaustion total = OOM (no double-count). Taper-onset triggers the Q4 first acceleration. | Q4 +1.55 mb/d contribution to G_resid vs constant-IEA baseline; explains part of Q4 draw when EIA built "restocking" narrative | CONDITIONAL-CARDINAL (400 Mbbl stock sourced from IEA announcement; draw pace sourced) |
| M5 | **China reserve depleting ledger** (~1.6 mb/d at midpoint alpha=0.5, exhaustion day ~249) | China domestic reserve substitution offsetting import reduction. Unobservable `alpha` splits china_import_drop (3.2 mb/d) into demand-destruction (alpha=0.5) and reserve-draw ((1-alpha)=0.5) fractions. | China cannot substitute endlessly — the reserve is finite. Modeled as exhausting stock carved from OOM so pre-exhaustion total = OOM. At exhaustion, China returns to global market as demand source (re-import reversal). Wired on supply side only; demand destruction already captured by eps_h calibration. | Q4 +1.04 mb/d contribution to G_resid; Q4 re-import reversal demand source. Jointly drives the Q4 second acceleration with IEA taper. | ORDINAL-ONLY (alpha unobservable, band [0.3, 0.7]) |
| M6 | **R_available taper** (R_max × (B − B_floor_eff)/(B_0 − B_floor_eff)) | OECD commercial inventory drawdown rate scales linearly from R_max at full inventory to zero at effective floor. Rate-limits physical rationing when B is low. | Inventories near the floor physically cannot sustain the same delivery rate as full stocks (pipeline pressure, port logistics, minimum operating stock constraints). Full-range form (not just floor-cushion) was validated against EIA-implied Q2 draw rate (~6.45 mb/d). | Rate-limited buffer finding: Q3 Cape supply cannot improve the trough because R_available ≈ 0.7 mb/d at B ≈ 1,000 Mbbl, regardless of G_resid. Troughs determined by Q1–Q2 supply, not Q3 volume. | DIRECTION-VALIDATED (structural; validated by R_max recalibration) |
| M7 | **Demand channels (three-way decomposition)** | (1) Price-elastic demand destruction (eps_h=0.015, lag=90d): 0.6 mb/d of the 2.3 mb/d total swing. (2) Government-mandated rationing (unmodeled_demand_rationing=0.9 mb/d): wired on effective_D_base, not via price. (3) Physical shortage (G > R_available): handled by the rationing-race outcome. | Three distinct clearing mechanisms with different observability and stickiness. Conflating them into eps_h alone inflates eps_h 3×, which makes P★ softer and masks the ordinal finding. Channel decomposition is the finding: price cleared ~26% of Q3 adjustment. | Prior eps_h=0.04 over-attributed the full 2.3 mb/d swing to price; revised to 0.015 after channel decomposition. Over-stated eps_h would have suppressed P★ above P_mkt finding. | CONDITIONAL-CARDINAL (calibration depends on channel boundaries) |

---

## Part III — Disclosed Gaps (verbatim from MODEL_CARD)

### Gap 1: Q3 Residual — +0.71 mb/d at central Cape

**Miss:** July vintage Q3 = 2.91 mb/d vs EIA 2.2 mb/d at Kpler-sourced central (93 Mbbl Cape).
Reconciliation requires ~157 Mbbl — 64 Mbbl above the non-double-counted band ceiling.

**Lead hypothesis (AIS-trackable, forward-looking):** Post-MOU Cape-transit loadings
not captured by the Kpler June 17 snapshot. The article says "at least 153 mb of
non-Iranian supplies expected to reach market June–August" — this language suggests the
June 17 in-water figure (93 Mbbl) understates the total because subsequent loadings
were still departing. If an additional ~64 Mbbl loaded after the June 17 snapshot
(which is plausible given the STS surge: 303 kbd Apr → 772 kbd May → 2,000 kbd Jun),
the full Q3 supply pulse reaches ~157 Mbbl and reconciles. This hypothesis is
AIS-trackable from Kpler data post-June 17 and is the model's preferred next check.

**Why not tuned:** Central Cape = 93 Mbbl is the Kpler-measured, independently-sourced
figure as of the measurement date. The tuning prohibition (params.yaml hard rule) bars
increasing the central to match the EIA. The miss is disclosed honestly.

### Gap 2: Buffer Trough — [857, 1150] Mbbl p5–p95, EIA target [1,300–1,400] Mbbl

**Structural limitation:** Rate-limited buffer mechanism confirms Q3+ supply cannot
close this gap. The 230-280 Mbbl shortfall must come from Q1–Q2 supply.

**Three named hypotheses:**
1. **Q1–Q2 front-loaded supply** not in OOM: US SPR releases directed to commercial
   (not captured in iea_strategic_draw), additional non-Gulf OPEC ramp-up in April–May.
   These would reduce G_resid in the high-draw early weeks and directly reduce the trough.
2. **B_0 understated**: EIA's 1,300–1,400 Mbbl trough implies starting stocks > 1,800 Mbbl
   unless their recovery timeline is faster. Band [1,650–1,950] brackets some trough
   improvement; MC at top of band reaches ~1,180 Mbbl, still short of [1,300,1,400].
3. **dark_fleet upside**: band [0.5, 1.5] mb/d; at 1.5 mb/d for 90 days = 135 Mbbl
   additional supply vs central. This partially closes the gap but requires dark_fleet
   at the very top of its band.

**CUT: EIA-inversion task** — originally designed to reverse-engineer B_0 and supply
params from the EIA trough target. Task is cut because the conditioning scenario
(benign Hormuz recovery, MOU holds) has been superseded by escalation. The inversion
would produce params for a scenario that no longer exists.

---

# CLAIMS.md addendum — Crisis-2.0 (v2, coupled corridor-production model)

**Added: 2026-08-29 | v2.0-crisis2 freeze | Scope: crisis-2.0 US-focused build, `specs/06-us-crisis2-architecture.md`**

Everything in Parts I–III above is the FROZEN v1.0 benign-scenario register (tag `v1.0-benign-wrap`) — untouched, not superseded, a different conditioning scenario that this addendum does not reinterpret. This addendum registers the crisis-2.0 findings that exist as of the v2.0-crisis2 freeze, in the same evidence-tier discipline. See `specs/06-us-crisis2-architecture.md` §7/§10 and `docs/MODEL_LOGIC.md`'s "What the model found" section for the full narrative and derivation chains; this table is the register, not a duplicate of either.

## Part IV — Crisis-2.0 Claims Register

| # | Claim | Evidence tier | Supporting test / source | Notes |
|---|---|---|---|---|
| D1 | Sustained-escape date (branch `full_de_escalation`, central cell): **day 93 (2026-10-10)**, band **[67, 144]** days (calendar [2026-09-14, 2026-11-30]) | **CONDITIONAL-CARDINAL** (model-derived sensitivity band) | `params/params.yaml:escape_date_band_central_day`; `validation/escape_sweep.py`/`escape_sensitivity.py` | Supersedes day-259 (2027-03-25, pre-M2b), day-240 (2027-03-06, feedback-on single-gate), and day-94 (2026-10-11, build C3/C4, stale-P0) — all three preserved as history, never cite as current. Corridor-width-inert across the full sourced band (0/9 cells escape under corridor-only reopening; 9/9 escape once production is coupled to corridor state). |
| D2 | Cumulative rationing to sustained escape (same cell): central **261.33 Mbbl**, band [177.03, 492.51] Mbbl | **CONDITIONAL-CARDINAL** | `params/params.yaml:cumulative_rationing_band_central_mbbl` | Companion metric to D1, same sweep, same staleness-fix history. |
| D3 | At `perm_loss`=5.0 (band ceiling, permanent Gulf production loss), escape does NOT occur within `T_cal`=365 days — structurally impossible, not merely delayed, confirmed even with every other sensitivity dimension at its own most-favorable end | **DIRECTION-VALIDATED** | `tests/test_escape_sensitivity.py::test_perm_loss_ceiling_blocks_sustained_escape`, `::test_perm_loss_ceiling_blocks_escape_even_at_every_other_favorable_end`; `tests/test_coupling_c2.py::test_perm_loss_uncancels_capacity_by_exactly_its_own_delta` | Full chain: (1) original pre-coupling finding; (2) build C3 discovered `perm_loss` was algebraically CANCELED in the coupled production-capacity ceiling formula (`P_gulf_prewar_model` re-derived inline from a live `perm_loss`, then subtracted back out) — every `perm_loss` draw produced the identical escape day, a bug, not a finding that damage doesn't matter; (3) build C4 (commit `cef01ec`) fixed it by freezing `P_gulf_prewar_model` as its own params.yaml constant; (4) re-test restored the original finding across 10 co-dimensions instead of 3. P0-independent — unaffected by the D1/D2 staleness fix. `docs/event_ledger.yaml` `EV-2026-08-13-01`/`EV-2026-08-13-02`. |
| D4 | Production restoration, not corridor reopening, gates relief: corridor-only reopening (`throughput_recovery` branch, production frozen) escapes in 0/9 grid cells across the full sourced band; coupling production to corridor state (`full_de_escalation`) escapes in 9/9 cells at the identical grid points, on the identical day regardless of corridor width | **DIRECTION-VALIDATED** | `validation/escape_sweep.py` full T_ceiling×BP grid | Gulf production stays far below even a narrowed corridor's carrying capacity throughout — corridor width is not the binding constraint under current sourced numbers. |
| D5 | Price cannot close the crisis-2.0 gap, and the shortfall widens over time: raw physical gap 3.43 mb/d (day 0) → 7.46 mb/d (day 90); price-clearable ceiling (at the $222 2026-real historical guard) 4.29 mb/d (day 0) → 3.03 mb/d (day 90) | **CONDITIONAL-CARDINAL** — configuration-dependent, cite with hidden-supply config and P_mkt mode named (CLAUDE.md citation rule) | `make run`'s "Module 2 (isoelastic P_star, dual guard)" section; `validation/price_feedback.py` | P★ itself is ORDINAL-ONLY at every day/eps_h tested under crisis-2.0 baseline gaps (guard condition (ii), the $222 price-level ceiling, binds before condition (i)) — never cite a raw crisis-2.0 P★ number; cite `gap_price_clearable` instead. Configuration-independent citable ceiling figures: ≈1.79 mb/d max price-clearable at $222, vs. ≈0.57 mb/d actually cleared at the $97 flat_hold scenario (re-derived 2026-08-13 after the P0 adjudication; prior figures ≈1.70/≈0.45 mb/d under the superseded $72 P0 anchor). |
| D6 | Corridor-production coupling (`P_gulf(t) = min(P_capacity(t), offtake(t) + storage_absorption(t))`, `offtake = T + BP_effective`) reproduces day-0 continuity (5.459 ≈ T 1.0 + BP_effective ≈4.8) to within 0.35 mb/d | **DIRECTION-VALIDATED** | `docs/analysis/corridor_coupling_diagnostic.md` (2026-08-06); `tests/test_coupling_c2.py` | `BP_effective` (≈4.8 mb/d: ADCOP 1.8 + Yanbu ~3.0, Energy Aspects/Reuters 2026-08-05) supersedes the LEGACY `BP_now` nameplate (8.8 mb/d, Barclays/Kpler pre-blockade) for the coupled mechanism's own offtake term — the two are not in conflict; `BP_now`=8.8 remains correct for the legacy exogenous-`P_gulf` path, `BP_effective`≈4.8 is the post-blockade observed bypass actually available to the coupled mechanism. |
| D7 | A live floating-storage state (`FS(t)`, init 23 Mbbl, cap 96 Mbbl, drain rate-capped at 1.2 mb/d) is now load-bearing in the coupled mechanism, closing a structural gap (no such state existed pre-coupling) | **DIRECTION-VALIDATED** | `src/recovery.py:floating_storage_step`; `tests/test_coupling_c2.py::test_june_replay_production_rise_shape` | Kpler-observed clearance: 96→23 Mbbl, late-April to early-July 2026 (Reuters/CNBC). Financed ~3.0 of June's 6.5 mb/d Gulf export surge (IEA July OMR) — an export/production wedge that, uncapped, let a transient FS-drain spike register as a false early "escape" (build C2's "day-10 bug", see docs/MODEL_LOGIC.md "Findings that didn't survive"); the rate cap (build C3) and the arrival-lag fix (also C3) together close it. |
| D8 | The June 2026 Hormuz corridor recovery (throughput to ~28 transits/day, Gulf exports to 16.1 mb/d) occurred via ROUTE SUBSTITUTION around the still-mined central channel, not demining — falsifying the model's prior single-gate assumption that any corridor recovery requires `demining_days`+`lag_arrival` (90 days) to elapse first | **DIRECTION-VALIDATED**, external falsification | Al Jazeera 2026-07-09 (reporting IMF PortWatch); IEA July OMR; `docs/event_ledger.yaml` `EV-2026-07-09-01` | This falsification is what motivated the two-stage recovery rebuild (coupling builds C1–C4) that produced D1–D7 above. The 90-day floor survives for a DIFFERENT reason post-rebuild (arrival lag on coupled production/FS flows), not the original demining-gate reason. |

**Grading status:** none of D1–D8 have yet been through a full registration-and-grading cycle against external data (unlike v1.0's C6–C10 above) — the crisis-2.0 weekly WPSR spine grades the US crude-balance ledger (Module 1b), a different, faster-cadence question than these global rationing-race findings (see `specs/06-us-crisis2-architecture.md` §7, "Module 0 cadence disclosure"). D1/D2's own band-midpoint sensitivity re-derivation (this freeze) is itself the closest thing to a grading event so far: a stale-input catch, not an external data comparison.
