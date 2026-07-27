# Data Roadmap — Value-of-Information Analysis

**Scope: analysis and documentation only.** This file recommends nothing be
acquired, licensed, or wired in — it ranks *where new data would help most*,
using only evidence already in this repository (params.yaml, the escape
sensitivity sweep, the WPSR registration/amendment, `docs/event_ledger.yaml`).
No param, `src/`, or `data/` change is part of this task.

**Method, stated up front:** every number below is either read directly out
of `params/params.yaml`, or reproduced from an actual run already committed
to this repo (`validation/escape_sensitivity.py`, `predictions/2026-07-28-
wpsr-registration.md` + its amendment). Nothing is estimated from memory.
Ranking is by **finding-leverage** — does a param's uncertainty actually move
a registered claim or a gradeable band — not by band width alone. Section 1
shows why that distinction matters: several of the widest bands in
`params.yaml` belong to params that provably do not move any current
finding.

---

## 1. Param-side table, built from the repo

**Candidate set:** every `params.yaml` entry with `confidence` in
{low, medium} OR `observability` in {estimated, unobservable} — 88 of the
file's parameters. For each, this table joins: band width as % of central
value; whether it is one of `validation/escape_sensitivity.py`'s four swept
dimensions (`tau_fast`, `alpha`, `perm_loss`, `lag_arrival`) and the day/Mbbl
shift that sweep actually produced; whether it is a named contributor to the
registered WPSR band (`predictions/2026-07-28-wpsr-registration.md` §2b,
amended by `predictions/2026-07-26-wpsr-registration-amendment.md`) and its
share of that band's width; its watch-condition status per
`docs/event_ledger.yaml` / `tests/test_event_ledger.py` (`COVERED` = named
in a `watch_conditions` entry, `EXEMPT` = explicit exemption note,
`VIOLATION` = flagged gap, `untested-by-mechanism` = outside both the
watch-coverage test's own filter and the two finding-leverage mechanisms
below — not zero-leverage, just not measured by either instrument this repo
already runs).

### 1a. Finding-leverage-tested params (in the escape sweep or the WPSR band)

| Param | Conf/Obs | Band ±% of central | Escape-sweep shift | WPSR band share | Watch status | Conditions |
|---|---|---|---|---|---|---|
| `perm_loss` | low / estimated | ±1250% | **CATEGORICAL** — negligible day 0→0.4, then **prevents branch-d escape entirely within T_cal=365** at the band ceiling (5.0 mb/d); own params.yaml rationale already calls this "the escape finding's dominant STRUCTURAL risk" | — | COVERED (event_driven) | specs/06 §7 findings-in-waiting (escape sweep); every branch's P_gulf ceiling |
| `us_crude_exports_wow_volatility_mbd` | low / estimated | n/a (new, symmetric ±0.75) | — | **59.2%** of the amended, operative WPSR band (10.5 of 17.74 Mbbl) | VIOLATION | `predictions/2026-07-28-wpsr-registration.md` primary metric; amendment |
| `us_crude_exports_weekly` (+`_prior`) | medium / observable | ±90% / ±81% | — | supplies the LEVEL used for the point estimate (band itself now superseded by the volatility param above, per the amendment) | untested-by-mechanism | same registration; also the export-pull-contradiction diagnosis (specs/06 §7) |
| `tau_fast` | low / observable | ±100% | **116-day** escape-date range (day 190→306), the single largest of the four dimensions | — | untested-by-mechanism | specs/06 §7 escape sweep; only meaningful once a de-escalation event actually starts a recovery clock |
| `alpha` | low / **unobservable** | n/a (no point value) | **77-day** escape-date range (day 191→268); the M0b-2 "directional note" (specs/06 §7) already treats it as informative-but-unresolved | — | COVERED (monthly) | CLAIMS.md M5; specs/06 §7 China-decomposition tension + directional note; §5's registered monthly China check |
| `lag_arrival` | low / estimated | ±100% | **50-day** escape-date range (day 223→273) | — | VIOLATION | specs/06 §7 escape sweep; the "90-day physical floor" finding (demining_days + lag_arrival) |
| `us_crude_production_weekly` (+`_prior`) | medium / observable | ±4% / ±4% | — | 19.7% (amended) / 12.4% (original) | untested-by-mechanism | WPSR registration |
| `eia_adjustment_derived_jul10_mbd` / `_jul17_mbd` | low / estimated | n/a (point derivations) | — | jointly build the 9.25%-share "operational" adjustment band | EXEMPT | WPSR registration Step 2b |
| `us_refinery_crude_inputs` (+`_prior`) | high-conf. but band-narrow / observable | ±0.3% (not in table 1a threshold; included for WPSR completeness) | — | 7.89% (amended) / 5.0% (original) | untested-by-mechanism | WPSR registration; export-pull-contradiction diagnosis |
| `us_crude_imports_weekly` | high-conf, band-narrow | — | — | 3.95% (amended) / 2.5% (original) | untested-by-mechanism | WPSR registration |

**Reading this table correctly — the "wide band, inert param" warning:**
`perm_loss` has the *widest* band in the entire file (±1250% of its 0.4
central value) and it is also the single highest-leverage param in the
escape sweep — a rare case where band width and leverage agree. But that is
not the general pattern (§1b below).

### 1b. Everything else (77 params) — grouped, not exhaustive per-row

None of these 77 params appear in either finding-leverage mechanism
(`validation/escape_sensitivity.py`'s four dimensions, or the WPSR band
decomposition). That does not mean they carry zero leverage — it means this
repo has not yet run an instrument that measures it. Two are called out
individually because item 3 of this task's brief asks about their exact
observable class; the rest are tallied by watch status only.

| Param | Conf/Obs | Band ±% | Watch status | Why it is called out despite untested leverage |
|---|---|---|---|---|
| `T_now_crisis2` | low / observable | ±200% | COVERED (weekly) | **Wide band, ~ZERO leverage on the branch-d escape DATE** — `validation/escape_sweep.py`'s full T_ceiling×BP grid found the corridor axis genuinely inert for branch d (9/9 cells converge on the identical escape day; production, not the corridor, binds — specs/06 §7). It DOES have real leverage on the daily gap MAGNITUDE (`unavoidable_rationing`, M2b) in every branch, every day, since it feeds `S(t)` directly. This is the textbook instance of "wide band on an inert-for-one-finding param" the ranking rule in this brief exists to catch. |
| `BP_yanbu_leg` / `BP_yanbu_residual_blockade` | medium-low / observable-estimated | ±31% / ±200% | COVERED (event_driven) | Same corridor-inertness caveat as `T_now_crisis2` for the escape DATE (bab_al_mandab_closure branch shares the identical 9/9-cells finding); real leverage on that branch's own daily gap magnitude. |

**Watch-status tally, all 77:** `VIOLATION` 32 (of the earlier 34, two —
`us_crude_exports_wow_volatility_mbd` and `lag_arrival` — are already listed
in §1a), `EXEMPT` 12 (of 14; two already in §1a), `untested-by-mechanism` 31
(of 33; two already in §1a), `COVERED` 2 (of 7; the other five are already
in §1a or §1b's called-out rows — `perm_loss`, `alpha`, `T_now_crisis2`,
`BP_yanbu_leg`/`BP_yanbu_residual_blockade`, `P_und`, `iea_committed_stock`).
Full per-param detail is reproducible from `params/params.yaml` +
`docs/event_ledger.yaml` + `tests/test_event_ledger.py`'s
`EXEMPT_PARAMS`/`KNOWN_WATCH_COVERAGE_VIOLATIONS` constants directly — not
re-transcribed here row-by-row to keep this document a ranking tool, not a
second copy of `params.yaml`.

---

## 2. Ranked shortlist (top ~10, by finding-leverage)

Each entry: the OBSERVABLE (a physical quantity, never a vendor name), the
cadence needed to matter, the best free/public proxy and its limits, what a
commercial source adds over that proxy, and point-in-time/revision
properties (CLAUDE.md's data-discipline **rule 2** — "never revised data" —
governs every one of these; each entry states what vintage-capture that rule
would require of a new source).

### Two-tier acquisition split (amended 2026-07-27)

Every entry below is now additionally tagged **Tier A** (state-independent —
moves baseline outputs TODAY, under the live `crisis2_baseline` branch) or
**Tier B** (de-escalation-contingent — acts only once a de-escalation branch
c/d is actually running). This is not a re-ranking; it is a second, orthogonal
axis on top of the existing finding-leverage order — a param can be high-
leverage and still be Tier B (e.g. `perm_loss`, entry 1, is the escape
finding's dominant risk, but that risk is inert until a de-escalation branch
is the operative one).

**Why this split exists:** `crisis2_baseline` (the live default branch,
`src/model.py:apply_scenario_branch`) freezes production at the
`recovery_onset_day` sentinel (`9999.0`, `>>T_cal`) — the corridor/production
recovery mechanisms several top-10 params feed (`tau_fast`, `lag_arrival`,
`perm_loss`, `T_ceiling`, `P_fast`/`P_slow`) never execute their time-varying
branch under the baseline; they only matter once `throughput_recovery` or
`full_de_escalation` is the operative branch. Acquiring or re-sourcing these
NOW, while the baseline is what's actually running, buys nothing against
today's headline output — buys quite a lot the moment de-escalation starts,
when the escape-date sensitivity band (specs/06 §7) suddenly depends on them
directly.

**VERIFIED, not asserted:** every Tier-B param below was perturbed across its
full `params.yaml` band under the `crisis2_baseline` branch (`apply_scenario_
branch(params, "crisis2_baseline")`, the resolved crisis2 default config —
hidden-supply/IEA/China/cape all ON) and confirmed to produce **zero change**
in day-0 gap (`G_raw - R_available`), day-0 `unavoidable_rationing`, and the
day-364 buffer level, in every case:

| Param | Band swept | Baseline output (all four fixed at) |
|---|---|---|
| `perm_loss` | [0.0, 5.0] | gap=3.43405, unavoidable=3.07992, B(364)=933.944 |
| `tau_fast` | [45.0, 120.0] | same |
| `lag_arrival` | [30.0, 75.0] | same |
| `T_ceiling` | [0.70, 0.875] | same |
| `P_fast` | [9.5, 11.5] | same |
| `P_slow` | [0.5, 6.0] | same |

If any Tier-B param HAD moved baseline output, that would mean the tiering
itself is wrong and the param belongs in Tier A instead — none did, at
either band edge, for any of the six.

**Tier A (acquire now)** — at minimum: `alpha`/`china_reserve_stock` (entry
4 — China exhaustion at ~day 116 of the crisis2 clock drives the baseline
cascade's own second step, specs/06 §2 Module 0 exhaustion-clock reference
table), `P_und` disruption tracking (new entry 11 below — the CPC/Kazakhstan
overlay is quantified in-repo at **+1.15 mb/d** day-0 gap and **+59 days**
on the branch-d escape date, `validation/price_feedback.py:cpc_overlay_row()`
— an open WATCH, docs/event_ledger.yaml, not yet confirmed), and crude
export nowcasting (entry 2 — the dominant contributor, 59.2%, to the
operative registered WPSR band).

**Tier B (pre-register the trigger, acquire on fire)** — `perm_loss` (entry
1), `tau_fast` (entry 3), `lag_arrival` (entry 5), and the three new entries
below: `T_ceiling`, `P_fast`, `P_slow`. Each carries an explicit acquisition
trigger, in the same falsifiable form as a `docs/event_ledger.yaml` watch
condition — see each entry's own **Tier B acquisition trigger** line.

### 1. `perm_loss` — permanently lost Gulf production/export capacity

**Tier: B** (de-escalation-contingent — verified zero effect on baseline
output across its full band under `crisis2_baseline`; see the Tier-B
verification table above).
**Tier B acquisition trigger:** a credible ceasefire/de-escalation
announcement, OR `full_de_escalation`/`throughput_recovery` becoming the
operative branch for any other reason. Expected significance on fire: this
is the escape finding's dominant structural risk (specs/06 §7) — at its own
band ceiling, branch d's escape is not delayed but PREVENTED ENTIRELY within
the model horizon. Acquire/re-source `perm_loss` (and its P_fast/P_slow
partners) the moment the trigger fires, not before.

- **Observable:** confirmed physical damage state (destroyed/shut/operating)
  at named Gulf production and export-terminal facilities.
- **Cadence:** event-driven, but must resolve **faster than the weekly WPSR
  spine** to matter for grading — a facility strike's damage assessment
  should land within days, not the following Wednesday, since `perm_loss`
  gates whether `full_de_escalation` can escape at all within the model
  horizon. **GRADEABLE** if resolved within the week; otherwise
  INFORMATIVE-BUT-NOT-GRADEABLE against that week's registration.
- **Free/public proxy:** EIA/press facility-damage reporting (already the
  param's own source — "ME cut >11 mb/d May (EIA); facility damage
  assessments"). Cannot resolve: real-time confirmation of a SPECIFIC
  strike's magnitude before the next EIA STEO/press cycle; UNVERIFIED
  whether any free near-daily thermal/fire-detection feed (e.g. NASA
  FIRMS-class thermal-anomaly data) reliably distinguishes an oil-facility
  fire from background flaring or other heat sources — this repo has no
  evidence either way (§6).
- **Commercial add-on:** a facility-damage assessment service (insurance/
  energy-security consultancies already do this) would shorten the
  press-reporting lag and give a production-capacity-loss ESTIMATE rather
  than a qualitative "damaged" report.
- **Point-in-time:** facility-damage assessments are typically revised
  UPWARD as inspection access improves (initial reports understate). Rule-2
  vintage capture: snapshot the assessment AS OF the date used, note it as
  preliminary, and treat any later revision as a new, separately dated event
  (same discipline `docs/event_ledger.yaml` already applies).

### 2. `us_crude_exports_wow_volatility_mbd` (+ `us_crude_exports_weekly`) — crude export level & week-over-week volatility

**Tier: A** (state-independent — the weekly WPSR grading spine runs
regardless of which scenario branch is operative; this is its dominant band
contributor today, per §1a below).

- **Observable:** cargo-level crude loadings at US export terminals (barrels
  loaded, by week).
- **Cadence:** **weekly, matching the WPSR spine exactly** — GRADEABLE by
  construction, since this is the dominant contributor (59.2%) to the
  registered total-crude band.
- **Free/public proxy:** EIA's own weekly export figure (already the
  param's source) — a *national aggregate*, cannot resolve which SPECIFIC
  cargoes/destinations drove a given week's move, which is exactly the
  open question in the export-pull-contradiction diagnosis (are crude
  exports falling because of domestic refiner bidding, or a shift to
  products?). US Census trade data corroborates but is monthly and ~6 weeks
  lagged — too slow for the weekly spine (INFORMATIVE-BUT-NOT-GRADEABLE
  used alone).
- **Commercial add-on:** cargo-level AIS + bill-of-lading tracking gives a
  WEEKLY NOWCAST of loadings before the official EIA print, and a
  destination breakdown that could directly test the export-pull-contradiction
  hypothesis.
- **Point-in-time:** EIA weekly export figures DO revise in later STEO/WPSR
  vintages. Rule-2 vintage capture: any nowcast used for a Wednesday
  registration must be dated and never silently replaced by the following
  week's revised EIA figure — the registration stays keyed to the vintage
  available at registration time (exactly the WPSR registration's own
  existing discipline).

### 3. `tau_fast` — Gulf production restart time-constant

**Tier: B** (de-escalation-contingent — this entry's own text already notes
"INFORMATIVE-BUT-NOT-GRADEABLE today" for exactly the reason this amendment
formalizes: `recovery_onset_day` is held at the sentinel under
`crisis2_baseline`, so there is nothing for `tau_fast` to move; verified
zero baseline-output change across its full band, see the verification
table above).
**Tier B acquisition trigger:** a real de-escalation event starting an
actual restart clock (same trigger as `perm_loss`/`T_ceiling`/`P_fast`/
`P_slow` below). Expected significance on fire: governs the RESTART SHAPE
(mb/d/week), directly setting how fast branch d's escape actually arrives
once production restoration begins.

- **Observable:** Gulf wellhead/terminal-loading production RECOVERY RATE
  following a de-escalation trigger (mb/d restored per week since the
  trigger date).
- **Cadence:** **INFORMATIVE-BUT-NOT-GRADEABLE today** — the crisis-2.0
  baseline has `recovery_onset_day` held at the >>T_cal sentinel (no
  recovery assumed), so there is currently NOTHING to observe; this becomes
  gradeable only once a real de-escalation event starts a restart clock,
  at which point weekly production data would resolve it fast enough to
  matter.
- **Free/public proxy:** OPEC MOMR / EIA STEO production series (monthly) —
  cannot resolve a RESTART SHAPE at weekly resolution; the v1.0 tau_fast=75d
  anchor was itself back-derived from a now-void EIA STEO restoration
  narrative (specs/06 §4 cut list), which is precisely the failure mode a
  live weekly production series would avoid repeating.
- **Commercial add-on:** near-real-time terminal-loading/pipeline-flow data
  (already the same category `T_now_crisis2`/`BP_now` draw on) would give
  a WEEKLY restart curve directly, rather than waiting for a monthly
  institutional print.
- **Point-in-time:** production data revises (EIA/OPEC both). Rule-2:
  any restart-curve re-derivation must cite the AS-OF vintage of each
  weekly print used, not a smoothed/later-revised series.

### 4. `alpha` (+ `china_reserve_stock`) — China demand-destruction vs. reserve-draw split

**Tier: A** (state-independent — the China reserve-exhaustion cascade
(~day 116 of the crisis2 clock, specs/06 §2 Module 0) is part of the
`crisis2_baseline` trajectory itself, not gated behind any de-escalation
branch).

- **Observable:** physical fill-level CHANGE at named Chinese strategic and
  major commercial crude storage sites, cross-checked against China customs
  import volumes for the same period.
- **Cadence:** monthly (matches specs/06 §5's already-registered monthly
  China check) — **not** weekly-gradeable; correctly labeled
  INFORMATIVE-BUT-NOT-GRADEABLE against the weekly spine, gradeable against
  its own monthly registration.
- **Free/public proxy:** China customs headline import level (monthly,
  free, already cited) + IEA OMR's China reserve-draw COMMENTARY
  (press/aggregator-relayed, per specs/06 §6's relay rule — bands, not
  point values). Cannot resolve: the customs TOTAL cannot by itself
  separate demand destruction from reserve substitution — that is
  precisely what `alpha` is and why it stays the single highest-leverage
  TRUE unobservable in this repo (unlike every other top-10 entry, no
  currently-named free proxy resolves it even in principle; only a fill-
  level observation could).
- **Commercial add-on:** satellite-derived tank-farm fill-level tracking at
  named Chinese sites is the ONLY candidate in this whole list that could
  convert `alpha` from a genuinely unobservable partition coefficient into
  a measured one — a materially different category from every other entry
  here, which mostly sharpen an already-partially-observable param.
- **Point-in-time:** satellite fill estimates are not "revised" the way a
  government statistic is, but the EXTRACTION ALGORITHM (shadow-based
  volume estimation) can change version-to-version, which is its own kind
  of vintage risk. Rule-2 vintage capture: pin the algorithm version alongside
  the observation date, not just the date.

### 5. `lag_arrival` — shipping/arrival lag, Gulf production to refinery delivery

**Tier: B** (de-escalation-contingent — verified zero baseline-output
change across its full band under `crisis2_baseline`, see the verification
table above: a time-shift applied to a CONSTANT/frozen production curve has
no effect, since `t - lag_arrival` fed into a flat function returns the
same flat value regardless of the shift).
**Tier B acquisition trigger:** same as `tau_fast`/`perm_loss` — a real
de-escalation event. Expected significance on fire: once Gulf
production/throughput actually starts time-varying again (branches c/d),
this lag directly governs when recovered supply reaches the market,
compounding with `demining_days` as the 90-day physical floor before any
escape is even possible (specs/06 §7).

- **Observable:** vessel-level transit time from Gulf loading to discharge
  port, for Gulf-origin crude cargoes.
- **Cadence:** weekly aggregation would suffice; the parameter itself
  changes slowly (a structural shipping-lane property), so weekly is more
  than adequate cadence, not a binding constraint.
- **Free/public proxy:** none currently cited in this repo for this
  specific param — UNVERIFIED whether a free public AIS aggregator resolves
  port-call timestamps at sufficient granularity (§6).
- **Commercial add-on:** AIS port-call data (departure/arrival timestamps)
  at cargo level would directly measure this lag rather than carrying the
  current sourced-but-generic [30, 75]-day band.
- **Point-in-time:** AIS pings themselves are not revised after the fact
  (fixed transponder history); a DERIVED "average lag" statistic could be
  recomputed as more voyages complete. Rule-2: date-stamp which voyages
  were in-sample for any lag estimate used in a registration.

### 6. `T_now_crisis2` (+ `BP_yanbu_leg`/`BP_yanbu_residual_blockade`) — chokepoint transit volume

**Tier: A** (state-independent — current corridor throughput feeds `S(t)`
directly under `crisis2_baseline` today; already has its own weekly watch
condition, `docs/event_ledger.yaml`).

- **Observable:** Hormuz / Bab al-Mandab transit VOLUME (barrels/day), not
  vessel count.
- **Cadence:** weekly (matches the already-registered re-source cadence in
  `docs/event_ledger.yaml`'s watch condition).
- **Free/public proxy:** public AIS-aggregator vessel-DENSITY maps (count
  only) — **cannot resolve volume**; this is the exact gap already flagged
  in `T_now_crisis2`'s own params.yaml rationale ("Lloyd's List reports
  transit COUNT... not barrels; the 0.15 central assumes an average
  per-vessel volume... which understates the true uncertainty"). This repo
  has already identified this exact free-vs-paid gap for this exact param —
  it is not a new finding, it is confirmation that the gap is real and
  already load-bearing.
- **Commercial add-on:** volume-weighted transit tracking (cargo size ×
  vessel, not just a vessel count) would close the count-to-volume gap
  directly.
- **Point-in-time:** vessel transit COUNTS are not revised; volume ESTIMATES
  derived from vessel class/draft ARE model outputs that can change as the
  underlying vessel-classification model improves. Rule-2: same
  algorithm-version pinning as the `alpha` satellite case.
- **Leverage caveat (repeated from §1b):** real leverage on the daily gap
  magnitude in every branch; ~zero leverage on the branch-d escape DATE
  specifically (already demonstrated inert in the T_ceiling×BP grid).

### 7. IEA/SPR policy-path bundle (`iea_committed_stock`, `iea_recommitment_stock`, `spr_current_pace`)

**Tier: A** (state-independent — the IEA committed-stock exhaustion clock
is part of the `crisis2_baseline` cascade itself, not gated behind
de-escalation; `iea_committed_stock` and its rate partner `iea_strategic_draw`
both now carry watch conditions, `docs/event_ledger.yaml`).

- **Observable:** an announced/solicited strategic-reserve sale or purchase
  action, dated BEFORE its physical execution shows up in weekly stock
  data.
- **Cadence:** event-driven, but the entire point is that it is a
  LEAD-TIME observable — if it worked, it would resolve BEFORE the weekly
  spine needs it, converting an unknown policy input into a known one
  ahead of time rather than merely reading it off the WPSR after the fact.
- **Free/public proxy:** DOE's own SPR solicitation/notice-of-sale
  publications (official, free) and IEA press releases announcing
  collective action — both already partially used (`iea_committed_stock`'s
  own March-11 announcement, the WPSR registration's `spr_draw_week_*`
  params). Cannot resolve: whether a SECOND coordinated release or SPR
  action is coming BEFORE it is announced — that is a genuine future
  policy decision, not a measurement gap; `iea_recommitment_stock`'s base
  case of 0.0 is correctly not assumable from any data source, free or
  paid.
- **Commercial add-on:** none identified — this is a case where the FREE
  primary source (DOE/IEA's own announcements) already IS the highest-value
  observable; a commercial source would only add earlier awareness of the
  same public filing, a monitoring-speed improvement, not new information.
- **Point-in-time:** solicitation notices are not revised (they are
  point-in-time announcements of intent); the REALIZED draw/release amount
  can differ from the solicited amount and is separately tracked via WPSR/
  IEA OMR. Rule-2: log the solicitation date and the realized-execution
  date as two distinct dated facts, never merged into one.

### 8. `china_import_drop` — China's total observable import-reduction envelope

**Tier: A** (state-independent — same reasoning as entry 4: feeds the
`crisis2_baseline` China cascade directly, now watched alongside `alpha`,
`docs/event_ledger.yaml`).

- **Observable:** China crude import volume (aggregate), the total this
  param anchors before the (separately unobservable) `alpha` split.
- **Cadence:** monthly (China customs release cadence) — same
  INFORMATIVE-BUT-NOT-GRADEABLE-against-the-weekly-spine status as `alpha`,
  gradeable against the monthly China check.
- **Free/public proxy:** China customs (GACC) headline import level +
  JODI's crude-oil supply/demand database (free, government-reported,
  monthly) — already the param's cited source for the TOTAL. Cannot
  resolve the demand-vs-reserve split (that is `alpha`, entry 4).
- **Commercial add-on:** AIS-tracked Chinese port arrivals (Kpler-class)
  would corroborate the customs total at finer time resolution and flag
  data-reporting anomalies faster than the monthly customs cycle.
- **Point-in-time:** customs/JODI statistics are subject to the general
  EM-trade-data revision risk (restatements, methodology changes) —
  UNVERIFIED how large or frequent for this specific series (§6). Rule-2:
  capture the release vintage used, same as any other monthly registration.

### 9. `us_refinery_crude_inputs` (+ `_prior`) — refinery crude throughput

**Tier: A** (state-independent — weekly WPSR-spine grading runs regardless
of scenario branch).

- **Observable:** US refinery crude-runs volume and unplanned-outage status
  at named refineries.
- **Cadence:** weekly, matching the spine — this param's EIA source is
  already weekly; the leverage question is GRANULARITY (which refinery,
  planned vs. unplanned), not cadence.
- **Free/public proxy:** EIA WPSR refinery utilization/crude-inputs
  aggregate (already the param's source) — cannot resolve unit-level or
  named-refinery outage detail, which is exactly what the export-pull-
  contradiction diagnosis would need to confirm ("domestic refiners
  outbidding exporters for the marginal barrel" — which refiners,
  specifically, and is it capacity-constrained or price-driven?).
- **Commercial add-on:** named-refinery/unit-level unplanned-outage
  tracking (a standard commercial-data-terminal product category) would
  let the export-pull-contradiction diagnosis be tested directly rather
  than inferred from the aggregate utilization number.
- **Point-in-time:** EIA weekly refinery data revises in later prints, same
  discipline as the export figures above.

### 11. `P_und` disruption tracking (new, Tier A, added 2026-07-27)

**Tier: A** (state-independent — a non-Gulf supply disruption changes
`S(t)` immediately under `crisis2_baseline`, no de-escalation branch
required).

- **Observable:** confirmed non-Gulf crude-export disruptions (the live
  instance: CPC/Kazakhstan Black Sea terminal loadings suspended,
  `docs/event_ledger.yaml` EV-2026-07-23-02) and their duration/volume/
  offset-route status.
- **Cadence:** event-driven; must resolve fast enough to matter for the
  weekly WPSR spine and for the day-0 gap headline, since `P_und` is a
  direct additive term in `S(t) = P_und + gulf_to_market + BL`.
- **Quantified in-repo (VERIFIED, not estimated):** the CPC/Kazakhstan
  disruption overlay (`cpc_disruption_p_und_reduction_mbd`, applied via
  `src/model.py:apply_cpc_disruption_overlay`) moves the branch-d
  central-cell day-0 gap from 3.434 to 4.584 mb/d (**+1.15 mb/d exactly**)
  and shifts that branch's escape day from 240 to 299 (**+59 days**) —
  `validation/price_feedback.py:cpc_overlay_row()`, reproduced directly for
  this entry. This is an OPEN WATCH (`docs/event_ledger.yaml`'s `P_und`
  condition), not yet confirmed — duration, exact volume, and whether
  alternate Kazakh export routes (rail, Baku-Tbilisi-Ceyhan) offset any of
  the loss are all unconfirmed as of the watch's own logging.
- **Free/public proxy:** wire/press reporting on the suspension (already
  the watch condition's own trigger) + CPC's own operator statements.
  Cannot resolve: a volume-tracked, dated confirmation of WHEN/whether
  loadings resume, or whether rail/BTC alternate routing is absorbing part
  of the loss — both are exactly what would move `P_und` off its current
  84.5 mb/d point estimate.
- **Commercial add-on:** cargo/pipeline-flow tracking at the CPC terminal
  and the alternate rail/BTC routes would convert this from a qualitative
  "suspended" report into a volume-tracked, dated confirmation — directly
  actionable against the open `P_und` watch condition.
- **Point-in-time:** same discipline as every other event-driven entry —
  do not adjust `P_und` on the initial disruption report alone (already the
  watch condition's own explicit rule); confirm duration/volume/offset
  first.

### 12. `T_ceiling` — corridor throughput recovery ceiling (new, Tier B, added 2026-07-27)

**Tier: B** (de-escalation-contingent — verified zero baseline-output
change across its full band under `crisis2_baseline`, see the verification
table above: `demining_days` is overlaid to the `recovery_onset_day`
sentinel in this branch, so `throughput_T` never leaves `T_start` and the
ramp target `T_ceiling` is never reached regardless of its value).
**Tier B acquisition trigger:** confirmed corridor-status reporting showing
a sustained change in maximum achievable Hormuz throughput, OR
`throughput_recovery`/`full_de_escalation` becoming the operative branch
(same trigger form as this param's new `docs/event_ledger.yaml` watch
condition). Expected significance on fire: structurally BINDING the moment
a de-escalation branch is live (specs/06 §2/§7) — determines whether
corridor-only reopening (branch c) can ever matter at all, since branch c
never escapes in any sourced-band grid cell precisely because `P_gulf`
(not the corridor) is what actually constrains supply.

- **Observable:** AIS/Kpler/Lloyd's List Hormuz transit-volume data showing
  a SUSTAINED capacity change (not a single week's noise), or an official
  corridor-reopening/re-closure announcement.
- **Cadence:** event-driven under the baseline (nothing to observe while
  frozen); would need to resolve at the same weekly cadence as
  `T_now_crisis2` once a de-escalation branch starts ramping.
- **Free/public proxy:** the same Lloyd's List/Kpler transit reads already
  cited for `T_now_crisis2` — cannot resolve a CEILING (maximum achievable
  capacity) from a CURRENT-level read; a ceiling requires either a
  historical-maximum benchmark or an explicit capacity assessment.
- **Commercial add-on:** a corridor-capacity engineering assessment (pipeline/
  terminal nameplate throughput under a specific security posture) would
  directly measure the ceiling rather than inferring it from current-level
  transit data.
- **Point-in-time:** same AIS-count-vs-volume caveat as `T_now_crisis2`;
  date-stamp any capacity assessment used, since corridor security posture
  can itself change without a data revision.

### 13. `P_fast` / `P_slow` — Gulf production three-way shut-in split, magnitude members (new, Tier B, added 2026-07-27)

**Tier: B** (de-escalation-contingent — verified zero baseline-output
change across their full bands under `crisis2_baseline`, see the
verification table above: `recovery_onset_day` held at the sentinel means
`t_rec = 0` for the whole run, so the `fast`/`slow` recovery terms in
`recovery.py:production_P_gulf` never activate regardless of `P_fast`/
`P_slow`'s values).
**Tier B acquisition trigger:** same trigger as `perm_loss` — a confirmed
strike materially damaging Gulf export/production infrastructure (a
facility-damage assessment, not merely an attack report), per the new
`docs/event_ledger.yaml` watch conditions on both params. Expected
significance on fire: `P_fast`, `P_slow`, and `perm_loss` partition one
fixed observed aggregate (the ~12.2 mb/d shut-in figure) — any triggering
event re-splits all three together, never one member in isolation.
- **Observable / proxy / commercial add-on / point-in-time:** identical to
  entry 1 (`perm_loss`) — same facility-damage assessment resolves all
  three split members at once; see that entry, not duplicated here.

### 14. CFTC Commitment of Traders — explicitly OUT OF SCOPE for this model

- Per the task brief: CFTC COT (futures positioning) is a **Module 4
  signal-layer** input only (specs/06 §2 Module 4, STUB ONLY, not built).
  It has no bearing on any Module 0-3 param in this table — including it
  in the ranked list above would misstate what it is for. Flagged here,
  not ranked, so a future Module 4 build has a placeholder to start from.

---

## 3. Free-tier-first: what could be added at zero cost, before any commercial evaluation

Ordered by the same leverage ranking, restricted to sources this repo
already treats as free/public in kind (whether or not the specific vendor
relationship is verified — see §6):

1. **DOE SPR solicitation notices + IEA collective-action press releases**
   (entry 7) — free, official, and the single case above where the free
   source is already the ceiling, not a floor to build on. Zero commercial
   upside identified.
2. **China customs (GACC) + JODI** (entries 4 and 8) — free, monthly,
   already partially cited; formalizing the specs/06 §5 monthly China check
   into a dated, repeatable registration (rather than an ad hoc note) costs
   nothing and is process discipline, not data acquisition.
3. **EIA refinery/export/production WPSR series at their existing weekly
   cadence** (entries 2, 9) — already the model's primary source; the
   free-tier action here is DISCIPLINE (capturing the as-of vintage used in
   each weekly registration, per rule 2), not a new source.
4. **Public AIS vessel-count aggregators** (entry 6) — free, but explicitly
   flagged as NOT resolving the count-to-volume gap already disclosed in
   `T_now_crisis2`'s own rationale; free-tier value here is corroborating
   the DIRECTION of a transit-count change (e.g., "did the count keep
   falling this week") between the current Lloyd's List-sourced weekly
   re-source points, not a substitute for volume data.
5. **Free/low-cost satellite imagery (e.g., public Sentinel/Copernicus
   feeds) as raw input to a home-built fill-level or thermal-anomaly
   pipeline** (entries 1 and 4) — the imagery itself can be free; the
   fill-level/thermal-classification ALGORITHM is where the commercial
   value-add concentrates (§2, entries 1 and 4). Free-tier-first here means
   the raw pixels are attainable at zero license cost; building a usable
   signal from them is an engineering project this repo has not scoped or
   attempted, and this document does not recommend attempting it.

**Not free-tier-eligible in any form identified:** cargo-level export
tracking, refinery unit-level outage detail, and vessel-level lag/volume
data (entries 2, 5, 9's granular add-ons) — no free public source for these
specific granularities was identified; see §6 for what would need external
verification before concluding they are unavailable at any price point
below a full commercial terminal subscription.

---

## 4. Hard separation: what the model uses today vs. what it would use given access

**Why this section exists:** the task brief cites a "Post-1 AIS-claim
retraction" as the motivating incident for keeping these two lists
explicitly separate. No item labeled "Post-1" was found in this repo's
history (`predictions/`, `docs/CLAIMS.md`, `docs/event_ledger.yaml`,
`docs/research/`) — flagged here rather than invented. The identical risk IS
already on the record in this repo, though, in a form worth citing directly:
`T_now_crisis2`'s own rationale (§1b/§2 entry 6 above) already had to
disclose that a vessel-COUNT figure was being used as a stand-in for a
volume figure, with an explicitly widened band to cover the gap. That is the
same failure class a retracted AIS volume claim would be — a count
presented as, or silently treated as, a volume. This section exists so no
future writing repeats that conflation at the SOURCE level (this document)
rather than only at the PARAM level (where `T_now_crisis2` already caught
it).

### What the model uses today (verified: every item below is a live params.yaml source field)

- EIA: STEO (historical/frozen at v1.0), WPSR (`WCESTUS1`/`WCSSTUS1`,
  weekly, the live crisis-2.0 grading spine), weekly production/imports/
  exports/refinery series (M1b), refinery utilization.
- IEA: OMR commentary (press/aggregator-relayed per the relay rule),
  the March-11 400 Mbbl collective-action announcement.
- OPEC MOMR: non-Gulf OPEC production, Hormuz-region production baseline.
- Kpler / Lloyd's List (as cited in specific param sourcing, e.g.
  `T_now_crisis2`, `dark_fleet_supply`, `cape_routing_mbbl`) — vessel-COUNT
  and some AIS-tracked flow estimates, each with its own disclosed
  count-to-volume or coverage caveat.
- Barclays research notes (`BP_now`, `BP_prewar`, `T_now` sourcing).
- Wire/press reporting (the majority of `docs/event_ledger.yaml`'s
  backfilled events).
- Brent futures settlement data (`futures_anchor_day_*/price_*`).
- Published academic elasticity estimates (Baumeister & Peersman,
  Caldara et al. — `eps_h`, `lag_demand`).
- Dallas Fed / FEDS Notes macro coefficients (Module 3).

### What it would use, given access to every source assessed in §2 (hypothetical, not a recommendation to acquire)

- Cargo-level AIS + bill-of-lading crude export tracking (replaces the
  national-aggregate EIA export figure with a weekly nowcast + destination
  breakdown).
- Volume-weighted (not count-only) Hormuz/Bab al-Mandab transit tracking
  (closes `T_now_crisis2`/`BP_yanbu_leg`'s own disclosed gap).
- Satellite-derived tank-farm fill-level tracking at named Chinese storage
  sites (the only identified path to making `alpha` observable at all).
- Facility-level thermal/damage-assessment data for Gulf production/export
  infrastructure (sharpens `perm_loss` faster than press-cycle latency).
- Named-refinery/unit-level unplanned-outage tracking (tests the
  export-pull-contradiction diagnosis directly).
- Vessel-level port-call timestamp data (measures `lag_arrival` instead of
  carrying its generic band).
- A live DOE-solicitation/IEA-announcement monitor (converts SPR/IEA policy
  from a WPSR-lagging read into a lead-time observable).

**No item may move from the second list to the first without a params.yaml
entry carrying full value/unit/band/source/as_of/rationale/confidence
metadata, exactly as CLAUDE.md already requires for every param in this
repo.** This document does not perform that step for any item above.

---

## 5. What this analysis cannot determine from inside the repo

Flagged as external-verification items, not filled in with an assumed
answer:

- **Vendor coverage.** Whether Kpler, Lloyd's List, or any named commercial
  provider actually covers the SPECIFIC chokepoints/cargo lanes/refineries
  this model needs, at the granularity §2 describes. This repo's existing
  citations show these vendors provide SOME relevant data (they are already
  sourced), not that they provide ALL of it at the resolution assumed above.
- **Licensing terms and cost.** No pricing, contract, or entitlement
  information exists in this repo for any commercial source named or
  implied above.
- **Actual latency.** Whether a given free or commercial feed's PUBLISHED
  cadence (e.g., "weekly") matches its ACTUAL availability lag in practice
  (processing delay, embargo periods). Several proxies above are graded
  "weekly, matches the spine" on the assumption that the nominal cadence
  holds; this repo has no evidence of measured, real-world latency for any
  of them.
- **Historical/vintage retrievability.** Whether any of these sources
  expose an as-of/point-in-time history API (so a past registration could
  be re-verified against exactly what was knowable on its registration
  date, per CLAUDE.md rule 2) or only a current, possibly-revised snapshot.
  This is the single most important unverified property for keeping this
  project's own discipline intact, and it is explicitly NOT assumed true
  for any source above.
- **Whether the satellite/thermal candidates (entries 1, 4, and the §3
  free-tier note) are methodologically sound for THIS use case at all** —
  distinguishing an oil-facility strike from background noise, or a tank
  farm's true fill level from imagery, are nontrivial signal-processing
  problems this repo has not attempted and cannot validate from its own
  contents.

---

## 6. Cross-references

- `specs/06-us-crisis2-architecture.md` §7 (Disclosed gaps) — pointer added
  to this document.
- `docs/event_ledger.yaml` — a `NO-CHANGE` event logs this analysis (no
  param/src/data change), per the ledger's own "NO-CHANGE entries are
  required" discipline rule.
