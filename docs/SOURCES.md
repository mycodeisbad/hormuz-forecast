# Sources registry — reliability tiers, failure modes, and lookup indexes

**Method.** Every entry below was extracted from this repo's own record — `params/params.yaml`'s `source`/`rationale`/`as_of` fields (190 sourced params, programmatically scanned), `docs/event_ledger.yaml` (39 events, which already carries its own `source_tier: primary|press|relay` taxonomy — adopted here rather than re-invented), `predictions/*.md`, and `docs/research/`. Nothing below is sourced from general knowledge of what EIA/IEA/Kpler *usually* publish — only what this repo has actually cited.

**Tiers** (four, extending the event ledger's own three-way primary/press/relay split with a fourth for AIS/commercial-data vendors, which this repo cites constantly but which are a distinct reliability class from either a government release or a news wire):

- **primary** — the issuing institution's own release (EIA, IEA, OPEC, DOE, GAO, Federal Reserve, an academic paper, a statute).
- **press-relay** — a news outlet or market-data aggregator reporting a number it did not itself measure (Barchart, Forbes Advisor, Fortune, OilPrice, Trading Economics, Oil & Gas 360, wire reporting).
- **commercial-vendor-via-press** — a paid tracking/analytics vendor (Kpler, Vortexa, VesselTracker, Lloyd's List, Barclays research), almost always encountered in this repo already relayed through a press article or bank note, not a direct data-feed subscription.
- **internal** — this repo's own prior output (the crisis-2.0 init-state snapshot, an in-repo arithmetic derivation, a cross-reference to another already-sourced param) or an explicitly unsourced placeholder.

---

## 1. Source registry

| Source | Tier | Supplies | Citing params | `as_of` dates observed |
|---|---|---|---|---|
| **EIA WPSR** (Weekly Petroleum Status Report) — Table 1 lines 1/4/9/12/13/14/15/16/17, `WCESTUS1`/`WCSSTUS1`/`WCRSTUS1` | primary | US weekly production, imports, exports, refinery inputs, adjustment, transfers, commercial/SPR/total stock changes | 72 | weekly, 2026-07-03 through 2026-07-27 (plus a 2025-07-11 year-ago comparison column) |
| **EIA Table 11** (spot Brent, EIA-calculated from daily prints) | primary | Daily spot Brent | 5 | 2026-07-06 through 2026-07-10 |
| **EIA STEO** (Short-Term Energy Outlook) | primary | Demand-swing decomposition, OECD inventory projections, Gulf shut-in aggregate, transit-lag estimate | 12 | 2026-06-29 through 2026-07-23 |
| **IEA OMR** (Oil Market Report) | primary | IEA committed-release balance, Gulf shut-in aggregate (conflicts with EIA STEO on the same month — see §2) | 4 | 2026-07-01, 2026-07-02, 2026-07-10 |
| **OPEC MOMR** (Monthly Oil Market Report) | primary | Pre-war Hormuz-region Gulf production baseline, non-Gulf OPEC incremental production | 2 | 2026-06-24, 2026-07-02 |
| **DOE** (SPR FAQ, "Statutory Authority for an SPR Drawdown" page, Office of Petroleum Reserves presentation) | primary | SPR nominal deliverability, statutory floors, per-site drawdown rates and authorized capacities | 10 | 2025-04-01 through 2026-07-24 |
| **EPCA** (Energy Policy and Conservation Act §161(h)/§161(d), via the DOE pages above) | primary | The two SPR legal-floor switches | 2 | 2026-07-23 |
| **GAO-26-106918** | primary | SPR effective-withdrawal-capability haircut (~61% of nominal design) | 3 | 2025-12-01, 2026-07-28 |
| **BLS** (CPI-U release) | primary | Inflation deflator for the $222 historical price ceiling | 2 | 2026-07-24 |
| **Federal Reserve Board, FEDS Notes 2024-08-02-3** (Presno & Prestipino) | primary | CPI pass-through coefficients (headline/core, per 10% oil-price rise) | 5 | 2024-08-02 |
| **Dallas Fed Working Paper 2615** (Kilian, Plante, Richter) | primary | GDP-growth elasticity, modern vs. 1980-structure decomposition | 7 | 2026-06, 2026-06-23 |
| **Baumeister & Peersman (2013 JAE)** | primary | Short-run demand-elasticity horizon (lag_demand) | 2 | 2026-07-02, 2026-07-06 |
| **Caldara, Cavallo & Iacoviello (2016, Fed IFDP 1173)** | primary | Medium-run elasticity literature comparison | 2 | 2026-07-02, 2026-07-06 |
| **Brookings** (BLS-era 1979-83 demand data) | primary | Historical demand-destruction ceiling, 1979-81 episode | 1 | 2026-07-24 |
| **IMF F&D** (Sep-2013) | primary | 1979-81 demand-shock decomposition | 3 | 2026-07-02, 2026-07-06, 2026-07-24 |
| **Dean Witter Reynolds via UPI** | press-relay | 1979-81 free-world demand figures | 1 | 2026-07-24 |
| **China customs (GACC)** | primary | China total crude-import-reduction envelope | 2 | 2026-06-30, 2026-07-02 |
| **Kpler** (incl. one Kpler-authored article, and Kpler-via-Al-Jazeera) | commercial-vendor-via-press | Dark-fleet supply, Cape-routing pulse size, Yanbu June volume (conflicts with VesselTracker — see §2) | 14 | 2026-06-17 through 2026-07-24 |
| **Vortexa** | commercial-vendor-via-press | Corroborates Kpler dark-fleet estimate | 1 | 2026-07-02 |
| **VesselTracker** | commercial-vendor-via-press | Gulf export volume, AIS-based (June 2026 re-source) | 1 | 2026-06-30 |
| **Lloyd's List** | commercial-vendor-via-press | Shadow-fleet dominance narrative, corridor transit reads | 1 | 2026-07-02 |
| **Barclays** (research notes, citing Kpler charts) | commercial-vendor-via-press | Bypass-pipeline leg decomposition (ADCOP/Yanbu), Hormuz-direct flow | 5 | 2026-06-24, 2026-07-02 |
| **Morgan Stanley** | commercial-vendor-via-press | Commercial-hub inventory triangulation | 2 | 2026-02-01, 2026-06-29 |
| **JPMorgan** (Natasha Kaneva) | commercial-vendor-via-press | OECD commercial operational-minimum floor | 3 | 2026-04-03, 2026-06-29 |
| **TotalEnergies** (CEO Q1 2026 earnings call) | commercial-vendor-via-press | All-reserves drawdown-rate corroboration | 2 | 2026-07-01, 2026-07-02 |
| **ClearView / GEF** | commercial-vendor-via-press | Demining timeline, production-restart shape | 6 | 2026-06-29, 2026-06-30 |
| **CRS** (Congressional Research Service) | primary | Bypass pipeline engineering capacity | 3 | 2026-07-03 |
| **UANI** (United Against Nuclear Iran) | commercial-vendor-via-press | Shadow-fleet monitoring, corroborates Kpler | 1 | 2026-07-02 |
| **Macquarie** | commercial-vendor-via-press | Pre-release export forecast (cited only as a missed-forecast comparison) | 1 | 2026-07-17 |
| **Wire/press reporting** (unnamed agency) | press-relay | Event-ledger background, CPC/Kazakhstan disruption, blockade declarations | 1 in params (many more in the event ledger) | 2026-07-24 |
| **Barchart** (market wrap) | press-relay | Intraday/settlement Brent cross-checks, corrected tanker-attack date | 2 | 2026-07-23, 2026-07-24 |
| **Forbes Advisor** | press-relay | Brent futures settlement quotes, 2008 all-time-high reference | 2 | 2026-07-24, 2026-07-27 |
| **Fortune** | press-relay | Competing same-day Brent quote (conflicts with Forbes — see §2) | 1 | 2026-07-27 |
| **OilPrice** | press-relay | SPR operational-minimum press relay, pre-primary SPR draw figures | 3 | 2026-07-24, 2026-07-28 |
| **Trading Economics** | press-relay | Pre-primary commercial-crude-change cross-check | 2 | 2026-07-24 |
| **Oil & Gas 360** | press-relay | Refinery-inputs WoW-direction disagreement (see §2) | 1 | 2026-07-24 |
| **Euronews** | press-relay | IEA 400 Mbbl collective-release announcement | 1 | 2026-06-29 |
| **Al Jazeera** | press-relay | Relays the conflicting Kpler Yanbu figure; June recovery route-substitution reporting (demining-gate falsification, `EV-2026-07-09-01`) | 1 | 2026-06-30, 2026-07-09 |
| **Energy Aspects** (Richard Bronze) | commercial-vendor-via-press | Post-blockade Yanbu loadings (`BP_yanbu_residual_blockade` re-source, `EV-2026-08-05-01`) | 1 | 2026-08-05 |
| **Reuters** (news wire, relaying vendor/agency figures) | press-relay | Vehicle for Energy Aspects, Kpler, Vortexa, and KPC figures in the Pass-1 MOU natural-experiment ingest (`docs/research/2026-08-06-gulf-production-response-hormuz-reopening.md`) | 2 | 2026-06-03, 2026-08-05 |
| **Wikipedia** | aggregator | China total-reserves order-of-magnitude estimate | 1 | 2026-06-29 |
| **"analyst"** (unnamed) | unnamed/lowest-tier | Backlog release-rate horizon | 2 | 2026-06-17 |
| **This repo's own crisis-2.0 init-state snapshot** (`predictions/crisis2_init_state.json`) | internal | Day-0 anchors for the buffer, Gulf production, throughput, bypass, cape ledger, lagged demand-destruction state | 11 | 2026-07-08, 2026-07-10, 2026-07-24 |
| **In-repo derivation** (arithmetic from other already-sourced params, cross-references, calendar convention) | internal | WoW-volatility bands, identity residuals, unit conversions | 57 | spans the full project timeline |
| **Explicitly unsourced** (`value: null`, band-midpoint placeholder) | internal/none | `political_reserve`, `cushion`, `alpha`, `T_ceiling`, `demining_days`, `P_slow`, `perm_loss`, `income_quintile_energy_burden_share` | 8 | n/a |

*(Counts are from a programmatic scan and can overlap — many `source` fields cite more than one organization in the same sentence, e.g. a WPSR figure cross-checked against a press relay.)*

<details>
<summary>Machine-readable registry (consumed by <code>tests/test_sources.py</code>)</summary>

```yaml
# Canonical source list + substring match keys. A params.yaml `source:` field
# "resolves" if it contains (case-insensitive) at least one match string from
# at least one entry below. This is deliberately a flat substring match, not
# an NLP/fuzzy match — precise enough for this repo's actual citation prose,
# and any params.yaml source string that changes wording enough to stop
# matching should be caught by the test, not silently tolerated.
sources:
  - id: eia_wpsr
    tier: primary
    match: ["EIA WPSR", "EIA Weekly Petroleum Status", "WCESTUS1", "WCSSTUS1", "WCRSTUS1", "EIA Table 1"]
  - id: eia_table11
    tier: primary
    match: ["EIA Table 11"]
  - id: eia_steo
    tier: primary
    match: ["EIA STEO", "EIA June 2026 STEO", "EIA July STEO", "Short-Term Energy Outlook", "EIA June STEO"]
  - id: eia_generic
    tier: primary
    match: ["EIA"]
  - id: iea_omr
    tier: primary
    match: ["IEA OMR", "IEA Oil Market Report", "IEA July 2026 OMR", "IEA on-land", "IEA:"]
  - id: iea_generic
    tier: primary
    match: ["IEA", "iea.org"]
  - id: opec_momr
    tier: primary
    match: ["OPEC MOMR", "IEA/OPEC OMR"]
  - id: doe
    tier: primary
    match: ["DOE ", "DOE'", "DOE SPR FAQ", "DOE Office of Petroleum Reserves", "DOE 'Statutory"]
  - id: epca
    tier: primary
    match: ["EPCA"]
  - id: gao
    tier: primary
    match: ["GAO-26-106918", "GAO"]
  - id: bls
    tier: primary
    match: ["BLS", "BLS-era"]
  - id: fed_feds_notes
    tier: primary
    match: ["FEDS Notes", "Federal Reserve Board", "Presno", "Prestipino"]
  - id: dallas_fed_wp2615
    tier: primary
    match: ["Dallas Fed", "WP2615", "Kilian, Plante, Richter"]
  - id: baumeister_peersman
    tier: primary
    match: ["Baumeister", "Peersman"]
  - id: caldara_et_al
    tier: primary
    match: ["Caldara", "Cavallo", "Iacoviello", "Fed IFDP"]
  - id: brookings
    tier: primary
    match: ["Brookings"]
  - id: imf
    tier: primary
    match: ["IMF F&D", "IMF WEO", "IMF"]
  - id: dean_witter_upi
    tier: press-relay
    match: ["Dean Witter Reynolds", "UPI"]
  - id: china_customs
    tier: primary
    match: ["customs", "GACC"]
  - id: kpler
    tier: commercial-vendor-via-press
    match: ["Kpler"]
  - id: vortexa
    tier: commercial-vendor-via-press
    match: ["Vortexa"]
  - id: vesseltracker
    tier: commercial-vendor-via-press
    match: ["VesselTracker"]
  - id: lloyds_list
    tier: commercial-vendor-via-press
    match: ["Lloyd's List"]
  - id: barclays
    tier: commercial-vendor-via-press
    match: ["Barclays"]
  - id: morgan_stanley
    tier: commercial-vendor-via-press
    match: ["Morgan Stanley"]
  - id: jpmorgan
    tier: commercial-vendor-via-press
    match: ["JPMorgan", "Natasha Kaneva"]
  - id: totalenergies
    tier: commercial-vendor-via-press
    match: ["TotalEnergies"]
  - id: clearview_gef
    tier: commercial-vendor-via-press
    match: ["ClearView", "GEF"]
  - id: crs
    tier: primary
    match: ["CRS"]
  - id: uani
    tier: commercial-vendor-via-press
    match: ["UANI"]
  - id: macquarie
    tier: commercial-vendor-via-press
    match: ["Macquarie"]
  - id: wire_press_generic
    tier: press-relay
    match: ["Wire reporting", "wire/press", "Wire/press"]
  - id: barchart
    tier: press-relay
    match: ["Barchart"]
  - id: forbes_advisor
    tier: press-relay
    match: ["Forbes Advisor", "Forbes"]
  - id: fortune
    tier: press-relay
    match: ["Fortune"]
  - id: oilprice
    tier: press-relay
    match: ["OilPrice"]
  - id: trading_economics
    tier: press-relay
    match: ["Trading Economics", "Trading-Economics"]
  - id: oil_and_gas_360
    tier: press-relay
    match: ["Oil & Gas 360"]
  - id: euronews
    tier: press-relay
    match: ["Euronews", "euronews"]
  - id: al_jazeera
    tier: press-relay
    match: ["Al Jazeera"]
  - id: energy_aspects
    tier: commercial-vendor-via-press
    match: ["Energy Aspects", "Richard Bronze"]
  - id: reuters
    tier: press-relay
    match: ["Reuters"]
  - id: wikipedia
    tier: aggregator
    match: ["Wikipedia"]
  - id: analyst_generic
    tier: unnamed
    match: ["analyst"]
  - id: internal_crisis2_snapshot
    tier: internal
    match: ["crisis2_init_state.json", "CRISIS-2.0 RE-INIT", "CRISIS2"]
  - id: internal_repo_derivation
    tier: internal
    match: ["Derived", "Model clock convention", "specs/06", "validation/escape_sensitivity.py",
            "This task's own diff", "Research doc", "observed WoW change"]
  - id: unsourced
    tier: internal
    match: ["UNSOURCED", "NOT RETRIEVABLE", "S1 refinement"]
```

</details>

---

## 2. Failure modes actually encountered

Only incidents this repo actually hit, each citing the record and the commit that resolved (or disclosed) it.

| # | What went wrong | How it was caught | The check that catches it next time |
|---|---|---|---|
| **1. Authentic source, wrong vintage** | `EV-2026-07-25-04` cited a real, correctly-quoted Jerusalem Post article for "two Saudi VLCCs attacked; Saudi Arabia suspends Bab al-Mandab shipments" — the citation was genuine, but the article was published **2018-08-02**, describing a structurally identical earlier incident, not a 2026 event. | Caught during a later ledger-discipline pass (commit `5a00420`, 2026-07-29) when the date was re-checked against the article's own publication date, not just its content. | New standing rule added the same commit: *"source authenticity ≠ source recency — check the publication date, not just the plausibility of the content, before treating a source as contemporaneous."* Filed as a dated correction (`EV-2026-07-29-01`); the original entry was never edited, per the ledger's append-only discipline. |
| **2. A standing disclosure misread as an event marker** | Two grade files (`predictions/2026-07-29-wpsr-grade.md`, its addendum-2) treated EIA's boilerplate release note — *"data for the week ending July 24 reflect benchmarking to the June Petroleum Supply Monthly containing April data"* — as a plausible structural explanation specific to that week's unusual -468 kb/d adjustment swing. | The Jul-10 WPSR issue (ingested 2026-08-02) turned out to carry the **identical** note on its own release, covering a +400 kb/d week — a print 868 kb/d apart in the opposite direction. One disclosure appearing on two prints that differ this much cannot be doing week-specific explanatory work. | Commit `2de7c7b` (2026-08-02) retracted the finding and added `specs/06 §6`'s standing rule: *"a hypothesis proposed in chat is a cross-check, not a finding — verify against a second observation before recording it as a lesson."* A single-observation pattern-match should be labeled provisional at the moment it is first recorded. |
| **3. Count-vs-volume ambiguity in AIS-derived transit figures** | `T_now_crisis2`'s own `observability_note` (`params.yaml`) discloses that Lloyd's List-style vessel-**count** reads were used as a stand-in for transit **volume**, with the gap covered only by a widened band, not a real volume measurement. | Disclosed at the param's own re-sourcing (commit `402e9a3`, `EV-2026-07-27-02`), not caught after the fact — flagged proactively when VesselTracker's volume-based read replaced the earlier count-based estimate. | Any AIS-derived throughput/volume param must state explicitly whether the underlying tracker reports vessel counts or barrel volumes — a vessel count is not a volume proxy without an assumed per-vessel cargo size, which is itself an added source of error the band must carry. |
| **4a. Vendor conflict recorded, not averaged (transit volume)** | VesselTracker's June 2026 Yanbu-terminal read (2.39 mb/d) and Kpler's (via Al Jazeera) read for the same terminal/month (~4.1 mb/d) disagree by ~70%. | Both trackers were checked against each other directly when `T_now_crisis2` was re-sourced (commit `402e9a3`). Averaging was explicitly rejected: *"substituting Kpler's ~4.1 mb/d Yanbu figure... is NEGATIVE — physically impossible — meaning VesselTracker's Gulf-export total and Kpler's Yanbu figure are not composable."* | When two vendor reads of the same quantity disagree, check whether averaging them is even physically coherent (it can produce an impossible composite) before defaulting to a mean; if not composable, widen the band and record both figures, never blend them into an unreported number. |
| **4b. Vendor conflict recorded, not averaged (Brent print)** | Forbes Advisor ($90.83) and Fortune ($90.43) reported different same-morning (2026-07-27) Brent quotes, neither tied to a named exchange settlement print. | Both were on record from the same data-gathering pass (commit `5a00420`). | `futures_anchor_price_4`'s band is set to `[90.43, 90.83]` — both readings, not a single averaged number invented by this repo. |
| **5a. Press relay superseded by primary (SPR draw)** | `spr_draw_week_jul24_mbbl` was first recorded at -3.7 Mbbl from an OilPrice press relay. | EIA's own WPSR Table 1 for the same week published -3.794 Mbbl (rounds to 3.8), a ~0.1 Mbbl correction. | Commit `2252a7d` (2026-07-29) replaced the relay figure with the primary Table 1 print — "a genuine correction from relay to primary tier, not merely a confirmation" (the two were close, but not identical, and the primary print won regardless of magnitude). |
| **5b. Press relay superseded by primary (Brent path)** | The `futures_implied` price path flat-backfilled days 0-5 from a press-relayed Sep-futures settlement price (day 6, $84.95) because no earlier anchor existed — days 0-5 ran ~$10.50 (~14%) high. | Flagged when a primary EIA Table 11 spot-Brent read for day 0/1 ($74.46/$74.34) was ingested and compared against the relay-backfilled level. | Commit `2de7c7b` (2026-08-02) added the two EIA-spot anchors, replacing the flat-backfill for the affected window. General check: **a flat-backfilled anchor is not itself a source** — the moment a primary reading becomes available for the backfilled window, it supersedes the extrapolation, not just extends it. |
| **6. Instrument mismatch inside one anchor series** | The `futures_implied` anchor set mixes two different instruments end to end: days 0-1 are EIA **spot** Brent (Table 11); days 6+ are Sep-2026 **futures settlement** prices, relayed via Forbes Advisor/Fortune/Barchart. `_piecewise_linear_price_path` treats the whole set as one continuous interpolated series regardless. | Disclosed at the same commit that added the spot anchors (`2de7c7b`), not discovered later — the params.yaml rationale for `futures_anchor_price_5` states the mismatch explicitly rather than blending the two instruments silently. | **Not resolved, only disclosed.** Any future work relying on the shape of the price path between day 1 and day 6 should know it is interpolating between a spot price and a futures settlement, two economically distinct quantities that need not move together. |
| **7. Conflict C1 — "confirmed" figure vs. all-route aggregate mistaken for a bypass share** | Kpler's ~4.8 mb/d "confirmed oil shipments through Hormuz since the 06-18 deal" (via CNBC, 2026-06-24) sits far below IEA's ~12 mb/d "total flows" for early June (IEA June OMR). The two are not comparable: IEA's is all-route Gulf exports (crude+condensate+products+LPG, including bypass volumes); Kpler's is Hormuz-only *and* restricted to cargoes it can confirm in a theatre with active AIS spoofing. | Flagged by the Pass-1 MOU natural-experiment ingest (`docs/research/2026-08-06-gulf-production-response-hormuz-reopening.md` §2.3, its own conflict C1), 2026-08-09. | **The ratio between a "confirmed Hormuz" figure and an "all-route Gulf" figure is not a bypass share and must never be computed as one** — the two numerator/denominator objects differ in both route scope and confirmation threshold simultaneously. Not resolved by this repo; no param currently keys off this ratio. |
| **8. Conflict C2 — pre-war Hormuz transit baseline, four incompatible values** | Published pre-war Hormuz vessel-count baselines: ~130/day and ~88/day (straits.live, citing PortWatch chokepoint6, one-year window), ~73/day (straits.live, different page), ~100/day (Al Jazeera), >3,000/month ≈100/day (Lloyd's List). A ~1.8x spread on the SAME quantity. | Flagged by the Pass-1 ingest (§2.4, conflict C2), 2026-08-09. | **Any `×prewar` figure derived through `T_now_crisis2` or `T_ceiling` inherits ~±30% baseline uncertainty** on top of that param's own disclosed band — caveat added directly to both params' `rationale` fields (2026-08-09) rather than left implicit in this table alone. |
| **9. Conflict C3 — sign conflict on Saudi Arabia's largest June producer move** | For Saudi Arabia, June 2026: IEA reports **+0.90 mb/d**, EIA-implied **+0.64 mb/d** — both institutions report an INCREASE — while OPEC's secondary sources (relayed by Peak Oil Barrel, itself an unverified blog relay of the MOMR) report a **decrease** of −0.099 mb/d. The sign differs on the single largest producer in the sample, not merely the magnitude. | Flagged by the Pass-1 ingest (§3.3, conflict C3, its own "load-bearing" conflict), 2026-08-09. | **Not averaged, not resolved.** Any calibration keying off "Saudi production rose in June" is resting on a two-of-three vote (IEA, EIA vs. OPEC-relay), not a settled fact — and the OPEC figure itself is only a blog relay of the MOMR, never independently verified against the primary document (§10 of the Pass-1 report ranks direct MOMR retrieval as an acquisition target). |
| **10. Conflict C5 — Kuwait June production, four sources spanning a 1.8x range** | Kuwait June 2026 crude production: IEA 1.37 mb/d (primary); EIA-implied 0.91 mb/d (derived from EIA STEO Table 1); OPEC-implied ~1.62 mb/d (derived, blog relay); Reuters "about 1.65 million b/d" (press, source-based). Four figures for one country-month, spanning 0.91 to 1.65 mb/d. | Flagged by the Pass-1 ingest (§3.4, conflict C5), 2026-08-09. | Kuwait is the single worst-instrumented Gulf producer in the current source set — no param in this repo currently keys off a specific Kuwait production figure narrower than this spread would support; flagged here so a future Kuwait-specific calibration checks this table first rather than picking one of the four values by convenience. |

**A pattern across all seven incidents:** in every case, the fix was to **add a new, better-sourced entry and record the conflict or correction explicitly**, never to silently overwrite the old figure or paper over a disagreement with an average. The one recurring exception worth naming honestly: two of the `futures_anchor_price_*` entries (index 0 and 1, corresponding to crisis-2.0 clock days 6 and 8) cite no source organization at all — just "Sep-2026 Brent futures settlement, 2026-07-15" and "Close, 2026-07-17, post-Kuwait-strike" — a genuine, previously undocumented gap surfaced by building this registry (see §5, test violations).

---

## 3. Per-quantity source preference

For each quantity the model needs on an ongoing basis, in preference order, with the specific table/series named where one exists.

**US weekly balance terms** (production, imports, exports, refinery inputs, adjustment, transfers, commercial/SPR/total stock changes)
1. **EIA WPSR Table 1**, lines 1 (production) / 4 (imports) / 9 (exports) / 12 (refinery inputs) / 16 (adjustment) / 17 (transfers to crude oil supply), and lines 13/14/15 (commercial/SPR/total stock-change rates) — primary, weekly, exact kb/d.
2. **The same table's own week-ago column**, when the target week's issue was not separately retrieved (used to backfill Jul-3/Jul-10 from the Jul-15 issue) — still primary, a different retrieval path, not a lower tier.
3. Press relays (Trading Economics, OilPrice, Oil & Gas 360) — used only as pre-release or same-day cross-checks; always superseded once the primary Table 1 print lands (§2, incident 5a).

**SPR level**
1. **EIA WPSR Table 1** lines 13/14/15, and `WCSSTUS1` — primary, weekly, for the level and weekly draw.
2. **DOE** SPR statutory-authority/FAQ pages and the Office of Petroleum Reserves presentation — primary, for the floors and per-site deliverability (a different sub-quantity than the level itself).
3. Press relays (OilPrice) — pre-release only, always superseded (§2, incident 5a).

**Brent price path**
1. **EIA Table 11** (spot Brent) — primary, daily, for the SPOT leg only (currently sourced for crisis-2.0 clock days 0-1).
2. **⚠ NO PRIMARY SOURCE for the futures-settlement leg.** Every futures-settlement anchor in the current path (days 6, 8, 14, 15, 18) is sourced via press relay (Forbes Advisor, Fortune, Barchart) or, for two anchors, no named source at all (§2). This repo has never sourced a Sep-Brent settlement print directly from an exchange (ICE) or a data vendor with exchange-attributed pricing.
3. Where relays disagree (Forbes vs. Fortune), both are recorded, not averaged (§2, incident 4b).

**Hormuz throughput**
1. **⚠ NO PRIMARY SOURCE.** No government or exchange body publishes a Hormuz transit-volume figure. Best available: **VesselTracker** AIS-based volume tracking (currently preferred, since the 2026-07-27 re-source moved away from vessel-count toward a volume read).
2. **Kpler** — conflicts with VesselTracker specifically on Yanbu-leg volume (§2, incident 4a); recorded as a disclosed conflict, not resolved.
3. **Lloyd's List** vessel-COUNT reads — the oldest, count-only estimate, superseded wherever a volume-based figure exists, per the count-vs-volume disclosure (§2, incident 3).

**Gulf shut-ins**
1. **IEA OMR** (monthly) — primary, for the aggregate shortfall vs. pre-war (does not publish a fast/slow/permanent-loss split).
2. **EIA STEO** (monthly) — primary, but **disagrees with IEA by ~3 mb/d for the same month** (June 2026: IEA implies ~11.4 mb/d below pre-war; EIA STEO reports 8.3 mb/d average) — recorded as an open, unresolved disagreement (see `docs/analysis/corridor_coupling_diagnostic.md` §6), not averaged.
3. **ClearView** and press facility-damage assessments — used only to estimate the P_fast/P_slow/perm_loss split, since neither primary source publishes it.

**China imports and reserve draw**
1. **China customs (GACC)** — primary, monthly, for the total import-reduction envelope (`china_import_drop`) only.
2. **Kpler** AIS-tracked Chinese port arrivals — commercial-vendor-via-press, corroborates the customs total at finer granularity.
3. **⚠ NO SOURCE OF ANY TIER for the reserve-vs-demand-destruction split (`alpha`).** Genuinely unobservable from any publicly available data this repo has found — band-midpoint placeholder only. The single highest-leverage true unobservable in the model (`docs/DATA_ROADMAP.md` §2 entry 4; `docs/MODEL_LOGIC.md` §9).

**IEA release balance** (`iea_committed_stock`, `iea_strategic_draw`)
1. **IEA/DOE collective-action announcements** (dated, official) — primary, and preferred over the OMR's own commentary where both exist, because an announcement is a *lead-time* observable (resolves before the weekly spine needs it), not merely a retrospective read.
2. **IEA OMR** monthly release-pace commentary — primary, used to roll the committed-stock figure forward between announcements (the `iea_committed_stock` external-override arithmetic, §1).

**OECD stocks** (absolute barrel count, global/OECD-wide — distinct from the US-specific `WCESTUS1` level, which **is** primary-sourced under "US weekly balance terms" above)
1. **⚠ NO PRIMARY SOURCE.** Only a May 2026 aggregator approximation (~2,626 Mbbl) and an EIA STEO year-end **projection** (<2.3 Bbbl by Dec 2026) exist — no primary-confirmed *current* absolute figure (`specs/06 §7` disclosed gap, carried forward here unchanged).

---

## 4. Inverse index — research question → params touched → findings, sorted by leverage

Built by joining `docs/event_ledger.yaml`'s 16 `watch_conditions`, `params.yaml`'s own metadata, and the sensitivity evidence in `validation/` (`escape_sensitivity.py`'s four swept dimensions, `docs/DATA_ROADMAP.md`'s WPSR-band-share decomposition, and this task line's own corridor-coupling diagnostic).

| Research question | Params touched | Findings that depend on it | Leverage |
|---|---|---|---|
| What is China's demand-vs-reserve import split? | `alpha`, `china_reserve_stock`, `china_import_drop` | China reserve-exhaustion date (~day 115 of the crisis2 clock); 77-day escape-date range in the sweep; the single highest-leverage true unobservable in the repo | **Highest** — no proxy resolves it even in principle |
| What is the pre-war Brent reference price? | `P0` | Rescales every isoelastic price-side output in the model (`P_star`, `gap_price_clearable`, `delta_D_price`) simultaneously | **High, now MEASURED and RESOLVED (2026-08-13)** — adjudicated to $66.60 (EIA WPSR Table 11, Jan 2026, clean pre-war month), `specs/06 §7`; a direct day-0/30/90 re-run across the three candidate anchors found `gap_price_clearable` moves only ~0.12 mb/d (~3-4%, smaller than the uncertainty it already carries from `R_available`) while `delta_D_price` moves up to ~20% by day 90 — leverage is real but concentrated in the demand-destruction channel, not the guard's cardinal/ordinal classification (which is P0-invariant in this regime) |
| What fraction of Gulf shut-ins is permanent vs. recoverable? | `perm_loss`, `P_fast`, `P_slow`, `tau_fast` | At `perm_loss`'s band ceiling, prevents the `full_de_escalation` branch's escape entirely within the model horizon; `tau_fast` alone produces a 116-day escape-date range, the largest of the four swept dimensions | **High, but gated (Tier B)** — verified zero effect on today's baseline output, since `recovery_onset_day` freezes the mechanism that reads these params |
| How much of the Yanbu bypass leg survives the blockade? | `BP_yanbu_leg`, `BP_yanbu_residual_blockade`, `BP_now` | The corridor-coupling diagnostic's back-out implies ~38% Yanbu survival — above the model's own blockade-residual band ceiling; feeds the `bab_al_mandab_closure` branch's own escape sensitivity | **Medium-high** — a live, unresolved tension surfaced by this task's own diagnostic, not yet reconciled |
| What is the price-elasticity of demand destruction? | `eps_h` | Governs both the isoelastic form's `P0`-matched slope and the dual guard's condition (i); CLAUDE.md/MODEL_CARD name this "the model's single most decisive parameter" | **High** |
| What is actual Hormuz corridor throughput volume? | `T_now_crisis2` | Real leverage on the daily gap magnitude (`unavoidable_rationing`) every day, every branch; **zero** leverage on the branch-d escape date (9/9 grid cells converge — corridor never binds, production does) | **Medium, narrow** — the textbook "wide band, inert-for-one-finding" case (`docs/DATA_ROADMAP.md` §1b) |
| What shipping/arrival lag applies from Gulf production to refinery delivery? | `lag_arrival` | 50-day escape-date range in the sweep | **Medium, gated (Tier B)** — verified zero effect on frozen-baseline output (a time-shift on a constant curve changes nothing) |
| What is the IEA's committed-release remaining balance and pace? | `iea_committed_stock`, `iea_strategic_draw` | IEA practical-exhaustion date (~day 158); the ledger-cascade report's own quarterly breakdown | **Medium** — real for the cascade report, but the commercial buffer's own trough is invariant to it (rate-limited every day regardless of which ledger empties when) |
| What is the SPR's physical (cavern) operational minimum? | `spr_operational_minimum` | Determines whether the emergency-authority switch (Switch B) unlocks any barrels beyond the statutory switch — and only in the narrow [250, 252.4) Mbbl sliver of its own band | **Low, narrow** — press-relay sourced only (OilPrice); a DOE/GAO primary figure would resolve it directly but the resolution's own impact is small |
| What are the US weekly balance terms (production/imports/exports/refinery/adjustment)? | `us_crude_*_weekly*`, `eia_adjustment_term`, `us_crude_transfers_to_supply_weekly` | The entire weekly WPSR grading spine; exports' own WoW-volatility band has historically dominated the registered band's width | **High for weekly grading; near-zero for the global rationing-race findings** — the model's own disclosed "two-cadence" design (`specs/06 §7`), never mix the two |
| What is the absolute OECD commercial inventory level? | *(none — no param carries this; it is a disclosed gap)* | Would sharpen the `B_taper_ref`/`B_0_allreserves` provenance | **Unmeasured** — no primary source exists to even attempt sourcing it (§3) |

---

## 5. Verification

`tests/test_sources.py` loads `params/params.yaml`, extracts every non-null `source` field, and asserts each one contains at least one match string from the registry's fenced YAML block (§1). Run at the time this file was written, three params.yaml `source` fields do **not** resolve — reported here as findings, not silently patched by loosening the match rules:

- `max_withdrawal_rate` — `"US SPR max drawdown ~4.4 mb/d (lower bound); global aggregate higher but logistically bounded (upper bound)"`. Almost certainly the same DOE-sourced 4.4 mb/d figure `spr_deliverability_nominal` cites explicitly, but this (legacy, Block-A-sensitivity-only — see `validation/sensitivity.py`) param's own field never names DOE.
- `futures_anchor_price_0` — `"Sep-2026 Brent futures settlement, 2026-07-15."` — no source organization named at all.
- `futures_anchor_price_1` — `"Close, 2026-07-17, post-Kuwait-strike."` — no source organization named at all.

These are citation-hygiene gaps (the underlying facts likely trace to a named source that simply isn't written into the field). None are fixed here — fixing `params.yaml` source fields is out of this task's docs-only scope.

**RESOLVED 2026-08-13**: `P0` — formerly `"pre-crisis Brent"`, the substantive open-adjudication anchor tracked here (§4) and in `specs/06 §7`/`docs/MODEL_LOGIC.md §9` — is no longer in this unresolved list. It was re-sourced to `"EIA WPSR Table 11 (spot Brent, EIA-calculated from daily prints), January 2026 monthly average"` (adjudicated against the Feb 2026 and prior-$72 candidates; full comparison in `P0`'s own params.yaml rationale), which now resolves against the `eia_wpsr` registry entry (§1) — `tests/test_sources.py`'s `KNOWN_UNRESOLVED_SOURCES` pin was removed for `P0` accordingly.

Added 2026-08-11 (coupling build C2, specs/06 §10 items 1/3), two more citation-hygiene gaps of the same kind as the first three above:

- `restart_onset_days` — cites `docs/research/2026-08-06-gulf-production-response-hormuz-reopening.md §4.1` (the Pass-1 research doc) directly, without also naming the underlying primary/press organization the doc itself draws the "no sub-monthly production series exists" observation from — the same citation-hygiene gap as `max_withdrawal_rate` above, just against an internal synthesis doc instead of a params.yaml sibling.
- `shutdown_lag_days` — cites `docs/event_ledger.yaml` (Kuwait's force-majeure timing) without naming the press/wire organization that reported it — same gap class as `futures_anchor_price_0`/`_1` above.

Neither is fixed here — genuinely thin, single-episode provenance (both feed coupling build C2's production-restart mechanism, disclosed as wide-band/single-calibration-point in their own params.yaml rationale fields), not silently patched by loosening the registry's match rules.
