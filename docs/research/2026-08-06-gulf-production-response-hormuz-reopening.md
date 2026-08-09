# Did Gulf production respond to the 18 June 2026 partial reopening of the Strait of Hormuz, and how fast?

**Prepared:** 2026-08-06 · **Retrieval window:** 2026-08-06 · **Intended path:** `docs/research/`
**Scope:** Hormuz throughput and Gulf production/exports, 2026-06-01 → 2026-07-15, plus the post-collapse tail through end-July.

---

## §0 — How to read this document

**Tier definitions** (every figure below carries one):

| Tier | Meaning |
|---|---|
| **P** | Primary. The publishing institution's own document, retrieved and read directly. |
| **PR** | Press relay. A news organisation reporting a figure attributed to an agency, company, or named official. The underlying document was not retrieved. |
| **V** | Vendor-via-press. A commercial tanker-tracking or broking firm's estimate (Kpler, Vortexa, LSEG, BRS, Energy Aspects, Signal Ocean) reaching the record only through press. No vendor methodology was retrievable. |
| **D** | Derived. Arithmetic performed in this document from tiered inputs. The derivation is shown inline. Not a sourced figure. |

**Rules applied.** Conflicting figures are recorded side by side and never averaged, never silently reconciled, and never resolved by preferring the more convenient value. Where a series does not exist at the requested resolution, that is stated as a finding rather than filled by interpolation.

**One structural caveat that colours everything below.** IMF PortWatch — the only free daily-resolution transit source — publishes this warning on its own chokepoint page: *"Due to the ongoing conflict in the region, there are reports of GPS jamming, AIS spoofing, and vessels going dark. Please use the data with care"* (P: `portwatch.imf.org/pages/chokepoint6`, as_of 2026-08-06). Al Jazeera independently notes that since the MOU *"many ships have switched on their public AIS tracking transponders, but others have not — which makes it difficult to estimate the complete volume of shipments through the strait"* (PR: Al Jazeera, 2026-07-09). Every throughput figure in §2 rests on AIS in a theatre where AIS is being actively degraded. Treat all of them as having an unquantified, one-directional downward bias.

---

## §1 — Timeline spine

| Date | Event | Source / tier |
|---|---|---|
| 2026-02-28 | US–Israel strikes on Iran begin (Operation Epic Fury); strait effectively closes | Britannica, Wikipedia (PR); EIA July STEO states *"effectively closed since February 28 when the conflict began"* (P) |
| 2026-03-02 → 03-17 | Force majeure cascade: QatarEnergy (LNG, 03-04), KPC (03-07), Bapco, Iraq "all oilfields developed by foreign oil companies" (03-17) | Wikipedia timeline (PR) |
| 2026-03-03 | Iraq shuts Rumaila **for lack of storage space** | Wikipedia (PR) |
| 2026-04-08 | Two-week ceasefire; strait nominally reopens, does not | Multiple (PR) |
| 2026-04-13 | US naval blockade of Iranian ports begins | Wikipedia (PR) |
| 2026-04-28 | **UAE announces exit from OPEC and OPEC+, effective 2026-05-01** | Emirates News Agency via Enerdata, CFR, Al Jazeera (PR) |
| 2026-05 | Trough month. Global supply 94.5 mb/d, 13.6 mb/d below pre-conflict | IEA June OMR (P) |
| ~2026-06-08 | Partial Iran–Israel halt; **flows begin rising pre-MOU** | IEA June OMR (P); CNBC (PR) |
| 2026-06-17 | MOU signed at Versailles by Trump and Pezeshkian ("Islamabad MOU") | NBC, Britannica, Al Jazeera (PR) |
| **2026-06-18** | MOU takes effect; US lifts naval blockade; 60-day toll-free passage window opens | EIA July STEO dates the signing 06-18 (P); Al Jazeera dates effect 06-18 (PR) |
| 2026-06-22 → 06-28 | 98 tankers cross the strait, ~14/day, highest since the conflict began | BRS via Reuters (V) |
| 2026-06-25, 06-27 | Vessels *Ever Lovely*, *Kiku* attacked; US strikes Iranian coastal cities | Al Jazeera (PR) |
| 2026-07-06 → 07-07 | Three vessels attacked (*Al Rekayyat*, *Wedyan*, *M/T Cyprus Prosperity*) | Al Jazeera (PR) |
| **2026-07-07 → 07-08** | **Ceasefire breached.** IEA: *"the ceasefire agreement was breached on 7-8 July"* | IEA July OMR (P) |
| 2026-07-20 | Houthis declare naval blockade of Saudi Arabia — **second chokepoint opens** | Multiple (PR) |
| 2026-07-23 | Saudi-owned tanker *Encelia* struck in Red Sea | (PR) |
| 2026-07-25 | Aramco Jizan refinery ablaze; ballistic missiles at Yanbu intercepted | (PR) |
| 2026-07-27 | Planet Labs satellite imagery shows **smoke rising from Abqaiq** | Planet Labs via AP, in BNN Bloomberg (PR) |
| 2026-08-04 | Aramco Q2 results; Nasser restart statements | BNN Bloomberg, The National (PR) |

> **Repo cross-check — flagged, not asserted.** `PROJECT_HANDOFF.md` §0 correction #1 pins crisis onset day 0 = **2026-02-25** and states "there is no Feb 28 variant anywhere in the repo." Every external source retrieved dates the war's start to **2026-02-28**, including EIA's own STEO text. If Feb 25 is a deliberate modelling convention (pre-positioning, Iran's 02-15→02-20 export surge, etc.) this is fine and should be documented as such. If it was intended to track the conflict start, every day-indexed anchor carries a **3-day offset**. Worth resolving before any calendar-mapped claim is published.

---

## §2 — (a) Hormuz throughput in volume terms, 1 June – 15 July

### 2.1 The headline finding: the weekly volume series does not exist

**There is no public series of Hormuz throughput in volume terms at weekly or finer resolution for this window.** What exists is three distinct families of measurement, none of which is the requested series:

1. **Monthly, volume, but not Hormuz** — IEA publishes *Gulf oil exports across all routes including bypass*. This is a superset of Hormuz.
2. **Daily, Hormuz, but not volume** — IMF PortWatch publishes daily *transit call counts*. PortWatch also publishes an AIS/capacity-derived "transit trade volume estimate," which is a modelled inference from vessel class and draught, not measured cargo.
3. **Sub-monthly, volume, but vendor-proprietary and released only as fragments** — Kpler and Vortexa hold daily cargo-level data and release half-month or month aggregates through press. No continuous weekly series was published.

Any weekly Hormuz volume series in the model must therefore be labelled as constructed, not retrieved.

### 2.2 What is published — Gulf oil exports, all routes (IEA)

| Period | Value | Unit | Source | as_of | Tier |
|---|---|---|---|---|---|
| May 2026 (monthly avg) | 9.6 | mb/d | IEA June OMR | 2026-06-17 | P |
| Early June 2026 | ~12 | mb/d | IEA June OMR | 2026-06-17 | P |
| June 2026 (monthly avg) | 16.1 | mb/d | IEA July OMR | 2026-07-10 | P |
| June change m/m | +6.5 | mb/d | IEA July OMR | 2026-07-10 | P |
| Pre-war average | 24 | mb/d | IEA July OMR | 2026-07-10 | P |

**Internal consistency check (D):** 16.1 − 6.5 = 9.6, matching the June OMR's May figure exactly. This confirms the two OMR editions describe the *same series*: total Gulf oil exports across all routes, crude + condensate + products + LPG, **including volumes that bypass the strait**. The "9.6 mb/d May low" is therefore **not** a Hormuz throughput figure and must not be used as one. This is the single most common misreading available in the published record.

### 2.3 What is published — Hormuz-specific throughput

| Measure | Value | Unit | Period | Source | as_of | Tier |
|---|---|---|---|---|---|---|
| Confirmed oil shipments through Hormuz | ~4.8 | mb/d | since 06-18 deal | Kpler via CNBC | 2026-06-24 | V |
| Pre-war oil exiting the strait | 15 | mb/d | pre-2026-02-28 | Kpler via CNBC | 2026-06-24 | V |
| Total oil transiting (crude+condensate+products) | ~20 / 20.3 / 20.9 | mb/d | 2022–1Q25 baselines | EIA/Vortexa; Apollo deck | 2023–2026 | P |
| Floating storage in strait, peak | 96 | mb | late April 2026 | Kpler via Reuters | 2026-07-03 | V |
| Floating storage remaining to transit | ~23 | mb | early July 2026 | Kpler via Reuters | 2026-07-03 | V |
| Iranian crude exiting Hormuz | ~21 | mb (cumulative) | June 2026 | Kpler via CNBC | 2026-06-24 | V |
| Cargo exiting Hormuz, loaded since late April | 51 | mb (cumulative) | June 2026 | Kpler via CNBC | 2026-06-24 | V |

> **CONFLICT C1 — unresolved.** Kpler's ~4.8 mb/d "confirmed oil shipments through Hormuz" (2026-06-24) sits far below IEA's ~12 mb/d "total flows" for early June. These are not comparable: IEA's is all-route Gulf exports; Kpler's is Hormuz-only *and* restricted to cargoes it can confirm. The word "confirmed" is doing unquantified work in a theatre with active AIS spoofing. **The ratio between them is not a bypass share and must not be used as one.** No reconciliation is possible from published material.

### 2.4 Vessel counts — the only daily-resolution Hormuz series

| Measure | Value | Period | Source | as_of | Tier |
|---|---|---|---|---|---|
| Total transits | 513 ships / 18 days = **28/day** | 06-18 → 07-05 | IMF PortWatch via Al Jazeera | 2026-07-09 | PR of P |
| Tanker crossings | 98 / 7 days = **14/day** (47 laden outbound, 41 ballast inbound) | 06-22 → 06-28 | BRS via Reuters | 2026-07-03 | V |
| Tankers exiting in one day | 35 | ~2026-07-02 | Morgan Stanley via Bloomberg | 2026-07-02 | V |
| Daily transits | **10** | 2026-07-23 | IMF PortWatch | 2026-07-28 | P |
| Analyst projection | ~12 tanker entries/day (~50% of pre-war) within 30 days of formal reopening | — | Discovery Alert relay | 2026-07 | V |

> **CONFLICT C2 — pre-war baseline, four values.** ~130/day and ~88/day (straits.live, citing PortWatch chokepoint6, one-year window 2025-02-28→2026-02-27); ~73/day (straits.live, different page, same site); ~100/day (Al Jazeera); >3,000/month ≈ 100/day (Lloyd's List, relayed). **Any "% of pre-war" corridor-throughput figure inherits a baseline uncertainty of roughly ±30%.** This directly affects `T_now_crisis2` and `T_ceiling`, both of which are expressed as ×prewar.

> **Consistency note for `T_now_crisis2` (D).** The repo carries `T_now_crisis2` = 0.15 ×prewar, as_of 2026-07-20. PortWatch's 2026-07-23 reading of 10 transits/day against its own ~88/day baseline gives **11.4%**. Against a 73/day baseline it gives 13.7%; against 100/day, 10.0%. The parameter is within the plausible band on a *vessel-count* basis for late July. It has **not** been validated on a *volume* basis, because no volume series exists at that resolution. If `T` is meant to be a volume ratio, the vessel-count agreement is coincidental, not confirmatory.

### 2.5 The shape of the June ramp

Three sourced points and one derivation:

- May monthly avg: **9.6 mb/d** (P)
- Early June: **~12 mb/d** (P) — **before the MOU**
- June monthly avg: **16.1 mb/d** (P)

**(D)** For a monthly average of 16.1 to be reached from a ~12 starting level, the second half of June must have run materially above 16.1 mb/d. This is qualitatively corroborated by BRS's "highest since the conflict began" for 06-22→06-28 (V) and Morgan Stanley's 35 tankers exiting on ~07-02, described as *"the first time the level had returned to within the range typical of pre-war levels"* (V). The profile is: **slow ramp from ~08 June, sharp acceleration after 18 June, peak in the last week of June through the first days of July.**

---

## §3 — (b) Gulf production and exports by country, finest published resolution

### 3.1 Resolution ceiling

**Production by country is published monthly, by three institutions, with no finer resolution and no weekly series.** JODI is monthly with a two-month lag. IEA OMR, OPEC MOMR, and EIA STEO are monthly. There is no daily or weekly national production series for any Gulf producer. Exports are tracked daily by vendors but released as monthly or half-month aggregates.

**July 2026 production by country is not yet published.** As of 2026-08-06 the IEA August OMR, OPEC August MOMR, and EIA August STEO have all not been released. §5 works around this with export proxies and one single-country leak.

### 3.2 Crude production, June 2026 — three institutions, side by side

**IEA, OPEC+ crude oil production table** (P: IEA July OMR, published 2026-07-10, mb/d):

| Country | May 2026 | Jun 2026 | Δ | Sustainable capacity |
|---|---|---|---|---|
| Saudi Arabia | 6.44 | 7.34 | **+0.90** | 12.11 |
| Iraq | 1.48 | 1.96 | **+0.48** | 4.87 |
| Kuwait | 0.74 | 1.37 | **+0.63** | 2.88 |
| Iran | 2.30 | 2.30 | **0.00** | 3.80 |
| Oman | 0.82 | 0.85 | +0.03 | 0.90 |
| Total OPEC-8 | 11.65 | 13.71 | +2.06 | 22.83 |
| Total OPEC | 16.36 | 18.39 | +2.03 | 28.91 |

> **UAE is absent from this table.** The listed rows sum to 13.71 for June and 11.66 for May, matching the printed OPEC-8 totals to rounding — so this is not an extraction artefact. The cause is structural: **the UAE left OPEC and OPEC+ effective 2026-05-01** (PR: Emirates News Agency via Enerdata, 2026-04-28). The largest single contributor to the June recovery therefore does not appear in IEA's OPEC+ table at all. Anyone reading Gulf recovery off this table alone will understate it by roughly 1.1–1.6 mb/d.

**EIA, estimated Hormuz-closure-related crude production shut-ins** (P: EIA July 2026 STEO Table 1, modelling completed 2026-07-01, published 2026-07-07, thousand b/d):

| Country | Production Feb-26 | Mar | Apr | May | **Jun** |
|---|---|---|---|---|---|
| Kuwait | 2,560 | 1,400 | 2,000 | 2,030 | **1,650** |
| UAE | 3,600 | 1,450 | 1,100 | 1,250 | **150** |
| Iran | 3,390 | 130 | 230 | 780 | **580** |
| Iraq | 4,400 | 2,840 | 3,080 | 3,190 | **2,650** |
| Qatar | 557 | 450 | 500 | 500 | **450** |
| Bahrain | 193 | 120 | 150 | 150 | **150** |
| Saudi Arabia | 10,500 | 2,500 | 3,340 | 3,300 | **2,660** |
| **Total** | **25,200** | **8,890** | **10,400** | **11,200** | **8,290** |

Forecast aggregate shut-ins: 3Q26 5,427 kb/d; 4Q26 1,440 kb/d. EIA notes in-table: *"We only forecast aggregate disruptions for future months."* Column sums verified (D): June 8,290 ✓, May 11,200 ✓, Feb baseline 25,200 ✓.

**EIA-implied June crude production (D)** = Feb baseline − June shut-in:
Saudi 7,840 · UAE 3,450 · Iran 2,810 · Iraq 1,750 · Kuwait 910 · Qatar 107 · Bahrain 43 kb/d.

**OPEC MOMR July 2026, secondary sources** (relayed by Peak Oil Barrel, ~2026-07; **tier: blog relay of P — not independently verified against the MOMR itself**), May→June change, kb/d:

| Country | Δ May→Jun |
|---|---|
| UAE | **+1,642** |
| Kuwait | **+880** |
| Iraq | **+446** |
| Iran | **+155** |
| **Saudi Arabia** | **−99** |
| Libya | +22 |
| OPEC-12 total | +3,051 |

### 3.3 Three-way comparison of the June move

| Country | IEA Δ | EIA-implied Δ (D) | OPEC Δ | Verdict |
|---|---|---|---|---|
| Iraq | +0.48 | +0.54 | +0.45 | **Converged.** Spread 0.09 mb/d. |
| Kuwait | +0.63 | +0.38 | +0.88 | **Diverged.** Spread 0.50 mb/d — larger than the smallest estimate. |
| Iran | 0.00 | +0.20 | +0.16 | Mild divergence; IEA flat, others up. |
| UAE | *not covered* | +1.10 | +1.64 | **Coverage gap + 0.54 mb/d spread.** |
| **Saudi Arabia** | **+0.90** | **+0.64** | **−0.099** | **SIGN CONFLICT.** |

> **CONFLICT C3 — the load-bearing one.** For **Saudi Arabia in June 2026**, IEA and EIA both report a substantial increase (+0.90 and +0.64 mb/d) while OPEC's secondary sources report a small **decrease** (−0.099 mb/d). This is not a magnitude disagreement; the sign differs on the largest producer in the sample. Not averaged. Not resolved. Candidate explanations, none verifiable from public material: (i) OPEC secondary sources may treat Yanbu/East-West pipeline volumes differently from Gulf-terminal volumes; (ii) OPEC's May base may already embed the pipeline ramp that IEA/EIA book in June; (iii) direct-communication vs secondary-source divergence, chronic for Saudi Arabia even in peacetime. **Any model calibration that keys off "Saudi production rose in June" is resting on a two-of-three vote, not a fact.**

### 3.4 Exports by country — June and July

| Measure | Value | Unit | Period | Source | as_of | Tier |
|---|---|---|---|---|---|---|
| Gulf crude+condensate exports (SA, UAE, KW, IQ, IR) | 10.07 | mb/d | June | Kpler via Reuters | 2026-07-03 | V |
| Same aggregate | 10.2 | mb/d | June | Vortexa via Reuters | 2026-07-03 | V |
| Same aggregate | 7 | mb/d | May | Vortexa via Reuters | 2026-07-03 | V |
| Same aggregate, year earlier | 16.5 | mb/d | June 2025 | Vortexa via Reuters | 2026-07-03 | V |
| Same aggregate | **10.7** | mb/d | **July** | Kpler via Reuters | 2026-08-05 | V |
| Same aggregate, first half of July | 12–13 | mb/d | 07-01→~07-15 | Kpler & Vortexa via Reuters | 2026-08-05 | V |
| Same aggregate, first half of July | 13.06 | mb/d | 07-01→~07-15 | Vortexa via Reuters | ~2026-07-16 | V |
| UAE exports | 3.7–3.8 (record) | mb/d | June | Kpler, Vortexa, LSEG via Reuters | 2026-07-03 | V |
| Saudi crude exports | 4.52 (+0.768 m/m) | mb/d | June | Kpler via Reuters | 2026-07-03 | V |
| Saudi exports, one week | ~6.3 | mb/d | w/e ~2026-06-28 | Kpler via Reuters | 2026-07-03 | V |
| Iraq exports | ~0.8 | mb/d | June | Vortexa via Reuters | 2026-07-03 | V |
| Kuwait exports | ~0.8 | mb/d | June | Vortexa via Reuters | 2026-07-03 | V |
| Yanbu loadings | 4.7 (record) | mb/d | ~2026-07-13 | Signal Ocean via press | 2026-07-25 | V |
| Yanbu loadings | 3.8 | mb/d | April–June avg | Energy Aspects via Reuters | 2026-08-05 | V |
| Yanbu loadings | 3.0 | mb/d | after 2026-07-20 | Energy Aspects via Reuters | 2026-08-05 | V |
| Yanbu share of Saudi seaborne crude exports | 92% | % | June | Kpler via AFP | 2026-07-25 | V |

> **CONFLICT C4.** Signal Ocean's 4.7 mb/d Yanbu peak (~07-13) sits above Energy Aspects' 3.8 mb/d April–June *average*, which is compatible, but Kpler-via-AFP's "Yanbu = 92% of Saudi seaborne crude exports in June" is hard to reconcile with Reuters' contemporaneous report that Saudi June export gains came from *"Riyadh boosting loadings from Ras Tanura."* If Yanbu was 92% of June seaborne exports, Ras Tanura cannot have driven the June increase. One of these is wrong, or "seaborne crude" excludes something material. Unresolved.

> **CONFLICT C5.** Kuwait June crude production: IEA 1.37 mb/d (P); EIA-implied 0.91 mb/d (D from P); OPEC-implied ~1.62 (D, from +0.88 on a ~0.74 May base); Reuters "about 1.65 million in June" (PR); a separate relay cites "roughly 0.58 mb/d in May (Reuters-aligned) or 0.74 mb/d (IEA)." **Four incompatible values for one country-month, spanning 0.91 to 1.65 mb/d — a 1.8× range.** Kuwait is the single worst-instrumented producer in this dataset.

---

## §4 — (c) Lag between the MOU and observable production increase

### 4.1 The lag cannot be measured, and the question is partly ill-posed

**Three findings, in order of importance.**

**(1) The recovery started before the MOU.** IEA's June OMR — published 2026-06-17, i.e. before the MOU took effect — states that *"Shipments through the Strait were already rising sharply in early June, supported by ship-to-ship transfers in the Gulf of Oman, lifting total flows from a May low of 9.6 mb/d to around 12 mb/d"* (P). By the day the MOU took effect, roughly **2.4 mb/d of the eventual 6.5 mb/d June increase had already occurred** (D: (12 − 9.6) / 6.5 ≈ 37%). The trigger for that pre-MOU ramp was the ~08 June partial Iran–Israel halt plus US security support for non-Iranian shipments, which IEA's July OMR describes as already in place: *"With the United States temporarily lifting restrictions on Iranian exports and providing security support for non-Iranian shipments, tankers stuck in the Strait rushed to exit"* (P). **Attributing the full June move to the 18 June MOU overstates its effect by roughly a third.**

**(2) The export response was days; the production response is unmeasurable below monthly.**

| Response | Latency from 06-18 | Evidence | Tier |
|---|---|---|---|
| Stranded tankers exiting | ≤6 days | 20+ tankers with 35 mb exited by 06-24 | V (Kpler via CNBC) |
| Confirmed Hormuz shipments | ≤6 days | ~4.8 mb/d "since the deal" as of 06-24 | V |
| Tanker transits at conflict high | 4–10 days | 98 crossings 06-22→06-28 | V (BRS) |
| Transits back in pre-war range | ~14 days | 35 tankers exiting on ~07-02 | V (Morgan Stanley/Bloomberg) |
| **Gulf production increase** | **not datable** | Only a monthly aggregate exists: +3.5 mb/d for June as a whole | P (IEA) |

**There is no published sub-monthly production series for any Gulf producer.** The lag between the MOU and an observable production increase is therefore bounded only as *"within the 13 days from 18 June to month-end, superimposed on a ramp that began ~10 days earlier."* It cannot be resolved further from public data, and no amount of additional press retrieval will change this — the underlying national production statistics are not collected at that frequency.

**(3) Most of the June export surge was not production.** IEA July OMR (P): exports +6.5 mb/d, of which *"Crude and condensates accounted for 85% of the monthly increase, helped by a drawdown of floating storage and onshore inventories that had been filled to the brim. As a result, Gulf production rose by a more modest — but still significant — 3.5 mb/d."*

**(D)** Export increase 6.5 − production increase 3.5 = **~3.0 mb/d of the June export surge was inventory liquidation, not new production.** Corroborated by the inventory side of the same report: oil on water **+117 mb** in June against onshore draws of **−96 mb**, for a net global observed build of **+21 mb** — the first build in four months (P).

> **This is the most directly useful number in the report for corridor-coupling calibration.** The corridor reopening produced an export response roughly **1.86×** the production response in the same month, with the wedge financed entirely by destocking. The wedge is exhaustible: Kpler put remaining floating storage awaiting transit at ~23 mb in early July against a 96 mb late-April peak (V). At the June clearance rate the buffer was largely spent within the month. **A corridor-coupling mechanism calibrated on June exports will overstate the production coupling by a factor near two, and will do so only for as long as the storage buffer lasts.**

### 4.2 Operator and agency statements on restart speed

| Source | Role | Statement | Date | Object | Tier |
|---|---|---|---|---|---|
| Amin Nasser | Aramco CEO | Output can return to pre-conflict levels **"within days"**; max sustained capacity 12 mb/d **"within three weeks if requested"** — *"But it all depends on things normalising in the Strait of Hormuz"* | 2026-08-04 (Q2 call) | Production | PR (BNN Bloomberg, The National) |
| Saudi Aramco | Company | Could restore production **"within days"** of the strait reopening | 2026-03 (FY25 results) and 2026-04-17 | Production | PR (MarketScreener, WSJ roundup) |
| Shaikh Khaled Ahmad Al-Sabah | KPC MD, international marketing | **~70% of normal production in 6–8 weeks**; remaining 30% ~a further month (**10–12 weeks total**). Refineries to normal in **2–3 weeks** (1.4 mb/d capacity) | 2026-06-03, S&P Global Energy ME conference | Production | PR (Reuters via BOE Report, Zawya) |
| Philippe Khoury | ADNOC EVP sales & trading | **Full transits could take until mid-2027** to recover to pre-war levels | 2026-06-02 | **Transits, not production** | PR (Reuters) |
| Toril Bosoni | IEA Head of Oil | Recovery could take **6–8 months** in the best case | 2026-06 | Recovery (unspecified) | PR (Reuters) |
| Amin Nasser | Aramco CEO | World has lost **>2.6 bn barrels**; rebuilding inventories ~**18 months at 2.1 mb/d** even if Hormuz reopened immediately | 2026-08-04 | Inventories | PR |

> **These statements are not comparable and should not be placed on one axis.** Aramco's "days" is about *wellhead restart conditional on the corridor already working*. ADNOC's "mid-2027" is about *corridor transits*, the very precondition Aramco assumes away. KPC's 6–8 weeks is about *its own production given a reopening*. Bosoni's 6–8 months is about system recovery. The apparent order-of-magnitude disagreement is largely a category difference, though a real disagreement about corridor recovery speed also exists between ADNOC and IEA.

**Two of these are testable against outturn (D):**

- **KPC — broadly vindicated.** Baseline 2,560 kb/d (EIA Feb). July outturn 1,971 kb/d (PR: Reuters, source-based) = **77% of baseline**, reached ~6 weeks after 18 June. KPC said 70% in 6–8 weeks. **On schedule, slightly ahead.**
- **Aramco — not testable, and unfalsified only because its precondition never held.** Saudi June production rose 0.64–0.90 mb/d (IEA/EIA) or fell 0.10 (OPEC), against a 2,660 kb/d June shut-in. Nothing resembling a return to pre-conflict levels occurred in "days." But Nasser's condition — *"it all depends on things normalising in the Strait of Hormuz"* — was never satisfied, so the claim is untested rather than refuted. **Treat "within days" as an unfalsifiable conditional, not as evidence for a fast `tau_fast`.**

> **Repo implication for `demining_days` = 45.** The handoff describes a 90-day physical floor (`demining_days` 45 + `lag_arrival` 45) gating *any* corridor or production recovery. **June contradicts the demining gate.** Throughput recovered to ~28 transits/day and Gulf exports to 16.1 mb/d **with the mines still in place**. Al Jazeera (PR, 2026-07-09): vessels *"are sailing out of the Gulf via two corridors: one through Iranian waters and another through Omani waters under US oversight. The central section of the strait — where the seabed is believed to be most mined — remains largely unused."* Recovery was achieved by **route substitution around the minefield**, not by clearing it. A hard demining gate before any corridor recovery is empirically wrong for the June episode. Whether it binds for *full* corridor recovery is untested.

---

## §5 — (d) What happened after the 7–8 July collapse

### 5.1 What can be said

**Production: not yet published.** No July 2026 country-level production data exists from IEA, OPEC, or EIA as of 2026-08-06. The one leak:

| Country | July 2026 crude production | vs June | Source | Tier |
|---|---|---|---|---|
| Kuwait | 1.971 mb/d | **up** from ~1.65 | Reuters, "source says" | PR |

**Kuwait's production rose through July.** Whatever the collapse did, it did not reverse Kuwaiti restart within the month.

**Exports: fell, sharply, in the second half of July.**

| Measure | Value | Period | Source | Tier |
|---|---|---|---|---|
| Gulf crude+condensate exports | 12–13 mb/d (Kpler); 13.06 (Vortexa) | first half July | Kpler, Vortexa via Reuters | V |
| Gulf crude+condensate exports | 10.7 mb/d (+2% m/m) | July full month | Kpler via Reuters | V |
| **Implied second half of July (D)** | **~8.3–8.9 mb/d** | ~07-16→07-31 | derived: 2 × 10.7 − H1 | **D** |

**(D) Derivation and its limits.** Taking H1 = 12.5 (Kpler midpoint): H2 ≈ 2(10.7) − 12.5 = **8.9 mb/d**. Taking H1 = 13.06 (Vortexa): H2 ≈ **8.34 mb/d**. So the second-half level fell roughly **3.6–4.7 mb/d** below the first-half level. **This assumes the "first half" is exactly half the month and equally weighted; neither is stated by the source.** The derivation is directionally robust — both vendors and Reuters describe a marked slowdown — but the magnitude carries an unquantified weighting error and should not be treated as a measured decline.

Corroborating: at least **14 vessels reported attacks to the IMO in July, against 8 in June** (PR: Reuters). Vortexa's George Morris: *"flows through Hormuz have slowed as fighting escalates"* (V).

### 5.2 The identification problem — the collapse is not cleanly identified

**A second, independent shock hit the same series 12 days after the collapse.** On 2026-07-20 the Houthis declared a naval blockade of Saudi Arabia; on 07-23 the tanker *Encelia* was struck in the Red Sea; on 07-25 the Jizan refinery was set ablaze and missiles were fired at Yanbu; on 07-27 Planet Labs imagery showed smoke at Abqaiq.

The Red Sea shock hits **exactly the route that had been substituting for Hormuz**:

| Measure | Value | Period | Source | Tier |
|---|---|---|---|---|
| Yanbu loadings | 3.8 mb/d | April–June avg | Energy Aspects via Reuters | V |
| Yanbu loadings | 3.0 mb/d | after 2026-07-20 | Energy Aspects via Reuters | V |

Reuters also reports July export composition moving *against* a simple Hormuz story: **Iraq doubled exports from June** (nine additional VLCC loadings) with Kuwait and Iran also up, while **Saudi Arabia and the UAE declined** (V). Iraq and Kuwait are the two producers with *no* bypass option and total Hormuz dependence; Saudi and UAE are the two with bypass. If the July decline were driven purely by the Hormuz MOU collapse, the Hormuz-dependent producers should have fallen hardest. **The opposite happened.** The pattern is consistent with the Red Sea/Bab el-Mandeb shock binding on the bypass routes while Hormuz-dependent flows continued clearing a backlog.

> **Consequence for the model.** The July decline **cannot be attributed to the Hormuz corridor closing** without separating the Bab el-Mandeb shock. The handoff already carries a `bab_al_mandeb_closure` scenario branch (branch b), which is now not a hypothetical: it is a partially realised state co-occurring with the corridor collapse. **Branch a (`crisis2_baseline`) and branch b are not cleanly separable in the July data.** Any parameter fitted to the July decline will be a composite of both corridors.

### 5.3 The `perm_loss` trigger fired

The handoff (§5, §6 finding 5) flags `perm_loss` = 0.4 mb/d [0, 5.0] as the dominant structural risk, to be **re-sourced on major strike events (facility/export-terminal destruction), not on a cadence**, noting that at the band ceiling escape becomes structurally impossible within `T_cal` = 365 days.

**Three qualifying events post-date the handoff's verification commit (`eaa14f7`, 2026-07-25):**

1. **Jizan refinery** — satellite imagery showed fires spreading, 2026-07-25 (PR).
2. **Yanbu** — two ballistic missiles at oil installations, intercepted by a Patriot battery, 2026-07-25 (PR).
3. **Abqaiq** — Planet Labs imagery, 2026-07-27, showing smoke rising from the Aramco processing facility (PR, via AP in BNN Bloomberg).

**Counter-evidence on severity, from the operator, 2026-08-04** (PR): Nasser said recent attacks *"had caused some production interruptions"* but he was *"confident Aramco could restore operations quickly"*; that Aramco can restore damaged facilities *"six times faster than the industry average"* on third-party verification; and that *"production, exports and domestic fuel supplies remain intact,"* with no draw on strategic reserves.

> **This is a live re-sourcing trigger, not a resolved value.** Abqaiq is the highest-consequence single node in the global crude system. The public record contains a confirmed strike image and an operator assurance, and nothing in between — no damage assessment, no throughput figure, no downtime estimate. `perm_loss` should be **flagged as trigger-fired and awaiting evidence**, not incremented. This is also the top-ranked `docs/DATA_ROADMAP.md` acquisition target (confirmed physical damage state at named Gulf facilities), and the trigger event that would justify pursuing it has now occurred.

**Context figures for the same period** (PR: Aramco Q2 2026 results, 2026-08-04): Aramco total hydrocarbon production **9.46–9.5 mboe/d in Q2 2026**, against **12.61 mboe/d in Q1 2026** and **12.8 mboe/d in Q2 2025**. Q2 net income $32.7 bn, up 42% y/y, as price offset volume.

---

## §6 — (e) Why IEA and EIA disagree by ~3 mb/d

### 6.1 The two figures and the exact gap

| Agency | Statement | Value | as_of | Tier |
|---|---|---|---|---|
| IEA | "Gulf production rose by… 3.5 mb/d, putting it **11.4 mb/d below pre-war levels**" (June) | 11.4 mb/d | 2026-07-10 | P |
| EIA | "production shut-ins averaged **8.3 million b/d in June** after peaking at 11.2 million b/d in May" | 8.29 mb/d | 2026-07-07 (modelled to 07-01) | P |

**Gap = 3.11 mb/d (D).**

### 6.2 The decisive test: do they disagree about crude?

**No.** Comparing the four producers both agencies cover with a crude figure (D):

| Country | IEA June crude (mb/d) | EIA-implied June crude (mb/d) | Difference |
|---|---|---|---|
| Saudi Arabia | 7.34 | 7.84 | EIA +0.50 |
| Iraq | 1.96 | 1.75 | IEA +0.21 |
| Kuwait | 1.37 | 0.91 | IEA +0.46 |
| Iran | 2.30 | 2.81 | EIA +0.51 |
| **Sum** | **12.97** | **13.31** | **EIA +0.34** |

Country-level disagreements are substantial (0.21–0.51 mb/d) but run in **both directions and largely net out**. In aggregate the two agencies differ by **0.34 mb/d** on how much crude the big four pumped in June — **roughly a ninth of the 3.11 mb/d headline gap.**

> **Conclusion: the ~3 mb/d gap is almost entirely definitional, not an empirical disagreement about barrels.** The two institutions are measuring different objects and calling both of them a number about Gulf production.

### 6.3 The four candidate mechanisms, tested

**(i) Product coverage — crude-only vs total liquids. Largest identified contributor.**

EIA's Table 1 is explicitly titled *"Estimated Strait of Hormuz closure-related disruptions in **crude oil** production."* Condensate and NGLs are outside it by construction. IEA's OMR supply accounting is total oil supply, and IEA's own footnote to the OPEC+ table confirms the broader convention: *"Includes condensates reported by OPEC countries, oil from non-conventional sources… and non-oil inputs to Saudi Arabian MTBE"* (P).

**Qatar makes this arithmetically demonstrable (D), using EIA's own Table 3b:**

| Qatar, total liquids | Value |
|---|---|
| 2025 quarterly average | ~1.88 mb/d |
| 2026 Q2 actual | 0.35 mb/d |
| **Total liquids loss** | **~1.53 mb/d** |
| EIA Table 1 Qatar **crude** shut-in, June | 0.45 mb/d |
| **Non-crude loss invisible to EIA's shut-in table** | **~1.08 mb/d** |

Qatar's disruption is overwhelmingly gas-condensate and NGL, following the QatarEnergy LNG halt (2026-03-02) and force majeure (2026-03-04). **Roughly 1.08 mb/d — about 35% of the 3.11 mb/d gap — comes from Qatar alone**, purely because one agency counts condensate and the other does not. Comparable but smaller wedges will exist for Saudi, UAE, and Iranian NGLs; they cannot be sized from public data.

**(ii) Producer coverage. Material, unquantifiable.**

EIA's seven: Kuwait, UAE, Iran, Iraq, Qatar, Bahrain, Saudi Arabia. **IEA does not publish its "Gulf" aggregate's country list in the free version of the OMR.** Oman (0.85 mb/d in June, barely disrupted) is geographically Gulf-adjacent and absent from EIA's seven. Whether IEA includes Oman, Neutral Zone volumes, or Iranian condensate separately is not determinable without the paid OMR. **This mechanism is real but cannot be sized from public sources.**

The UAE's OPEC exit (effective 2026-05-01) does **not** create a gap between the two headline figures — EIA's Table 1 retains UAE — but it does mean IEA's *OPEC+ table* omits UAE, so an analyst reconciling the headline against that table will find a spurious ~3.45 mb/d hole. This is a trap, not a cause.

**(iii) Baseline definition. Real, direction ambiguous.**

EIA's baseline is explicit and fixed: **actual February 2026 production**, 25,200 kb/d across the seven. IEA's phrase is *"below pre-war levels,"* undefined in the public text. If IEA benchmarks against a multi-month pre-war average or a capacity-like notion rather than the single month of February 2026, the gap widens.

**A complication that cuts the other way (PR: Wikipedia, sourced to OilPrice):** between 15 and 20 February 2026, Iran tripled its export rate and drew down storage ahead of the anticipated strike, and Saudi Arabia attempted similar moves. **February 2026 production may therefore be elevated relative to a normal pre-war month.** If so, EIA's baseline is *too high*, which would make EIA's shut-in estimate *larger*, not smaller — widening rather than explaining the gap. The net direction is indeterminate.

**(iv) "Do barrels into storage count as produced?" — the mechanism is real but is answering a different question.**

Both agencies count a barrel lifted to storage as produced; neither runs a sales-based definition. So this cannot explain the IEA–EIA gap.

More importantly, **the storage channel had already closed by June.** Iraq shut Rumaila on 2026-03-03 *"due to a lack of storage space"* (PR); IEA describes June inventories as having been *"filled to the brim"* (P). By June, production was constrained at the wellhead, not by tankage. Producing into storage was a March–April phenomenon.

> **There are two different ~3 mb/d numbers in this problem and they are easy to conflate.**
> - **3.11 mb/d** = the IEA-vs-EIA gap. Cause: **definitional coverage** (condensate/NGL, producer set, baseline). Storage is not involved.
> - **~3.0 mb/d** = the June **export-minus-production** wedge (6.5 − 3.5). Cause: **destocking**. This is where storage matters.
>
> The question as posed folds the storage hypothesis into the wrong one of the two. The storage intuition is correct — it is just an explanation for the export/production wedge in §4.1(3), not for the agency gap.

### 6.4 Methodology definitions actually retrieved

| Definition | Text | Source | Tier |
|---|---|---|---|
| EIA scope | "Estimated Strait of Hormuz closure-related disruptions in **crude oil** production" | July 2026 STEO Table 1 | P |
| EIA producer set | Seven: Kuwait, UAE, Iran, Iraq, Qatar, Bahrain, Saudi Arabia | July 2026 STEO Table 1 | P |
| EIA baseline | Column headed "Production Feb-26," 25,200 kb/d total | July 2026 STEO Table 1 | P |
| EIA forecast caveat | "We only forecast aggregate disruptions for future months" | July 2026 STEO Table 1 | P |
| EIA epistemic status | *"we know that the closure is forcing production to shut in, but we can only estimate these outages"* — Administrator Tristan Abbey | EIA press release 586, 2026-04-07 | P |
| EIA liquids definition | "Includes crude oil, lease condensate, natural gas plant liquids, other liquids, refinery processing gain, and other unaccounted-for liquids" (Table 3b, *not* Table 1) | July 2026 STEO | P |
| EIA OPEC membership | "OPEC = Algeria, Congo, Equatorial Guinea, Gabon, Iran, Iraq, Kuwait, Libya, Nigeria, Saudi Arabia, and Venezuela" — **UAE absent** | July 2026 STEO Tables 3b–3d | P |
| IEA condensate treatment | "Includes condensates reported by OPEC countries, oil from non-conventional sources… and non-oil inputs to Saudi Arabian MTBE" | April 2026 OMR footnote | P |
| IEA capacity definition | "Capacity levels can be reached within 90 days and sustained for an extended period" | July 2026 OMR table footnote 2 | P |
| IEA spare-capacity caveat | "Excludes shut in Iranian, Russian crude" | July 2026 OMR footnote 3 | P |
| **IEA "Gulf production" country set** | **NOT PUBLISHED in the free version** | — | — |
| **IEA "pre-war levels" baseline** | **NOT DEFINED in the free version** | — | — |

> **The two definitions that would close the reconciliation are precisely the two that are paywalled.** A full IEA OMR subscription (€3,450/yr, 1 user) is the only route to the Gulf-aggregate country list and the pre-war baseline definition. Everything else needed is public.

---

## §7 — Conflicts register

| ID | Subject | Conflicting values | Status |
|---|---|---|---|
| C1 | Hormuz throughput, June | Kpler ~4.8 mb/d "confirmed" (V) vs IEA ~12 mb/d "total flows" (P) — different objects, ratio is not a bypass share | Not comparable; unresolved |
| C2 | Pre-war transit baseline | ~130, ~100, ~88, ~73 vessels/day | Unresolved; ±30% on all ×prewar figures |
| C3 | **Saudi June production change** | IEA **+0.90** / EIA-implied **+0.64** / OPEC **−0.099** mb/d | **Sign conflict.** Not averaged |
| C4 | Saudi June export terminal mix | Kpler-via-AFP "Yanbu = 92%" vs Reuters "gains from Ras Tanura" | Mutually inconsistent; unresolved |
| C5 | Kuwait June production | 0.91 / 1.37 / ~1.62 / 1.65 mb/d | 1.8× range across four sources |
| C6 | Kuwait May production | 0.58 (Reuters-aligned) vs 0.74 (IEA) mb/d | Unresolved |
| C7 | Yanbu loadings | Signal Ocean 4.7 mb/d peak (~07-13) vs Energy Aspects 3.8 mb/d Apr–Jun avg / 3.0 post-07-20 | Possibly compatible (peak vs average); unverified |
| C8 | June Gulf export aggregate | Kpler 10.07 vs Vortexa 10.2 mb/d | Minor; both V; same 5-country basket |
| C9 | Crisis onset date | Repo 2026-02-25 vs all external sources 2026-02-28 | **Flagged for repo resolution** |
| C10 | MOU date | Signed 06-17 (Versailles) vs effective/signed 06-18 (EIA, Al Jazeera) | Both correct at different stages; use 06-18 for effect |

---

## §8 — Resolution gaps: what does not exist

Stated rather than interpolated.

1. **Weekly or finer Hormuz throughput in volume terms.** Does not exist publicly for any part of the window. Daily *vessel counts* exist (PortWatch); daily *volumes* are vendor-proprietary and were released only as monthly and one half-month aggregate.
2. **Weekly production by country.** Does not exist for any Gulf producer, in any period, from any institution. The finest published production resolution is **monthly**.
3. **July 2026 production by country.** Not yet published by IEA, OPEC, or EIA as of 2026-08-06. Only Kuwait has leaked (1.971 mb/d, PR).
4. **A sub-monthly production series bracketing 18 June.** Does not exist. The MOU-to-production lag is therefore unmeasurable below monthly resolution — permanently, not pending release.
5. **IEA's "Gulf" country set and "pre-war" baseline.** Paywalled.
6. **Vendor methodologies.** No Kpler, Vortexa, LSEG, BRS, Energy Aspects, or Signal Ocean methodology document was retrievable. Every V-tier figure is an unaudited black box, and the vendors disagree with each other by 0.1–0.6 mb/d on identical baskets.
7. **Damage assessment for Jizan, Yanbu, Abqaiq.** Strike confirmation and operator reassurance exist; nothing quantitative in between.
8. **Bypass-vs-Hormuz split of Gulf exports, monthly.** IEA publishes the combined figure only. April OMR gives one historical anchor (bypass routes rose to 7.2 mb/d from <4 mb/d pre-war, P) but no June or July update.

---

## §9 — What the evidence can and cannot distinguish

### Can distinguish

**1. That the corridor reopening produced a real but partial production response, and that the export response was roughly twice as large.** Exports +6.5 mb/d, production +3.5 mb/d, June, IEA (P). The wedge is destocking, corroborated independently by the +117 mb oil-on-water build. This is a clean, single-source, primary-tier decomposition and the strongest quantitative finding available.

**2. That the June recovery began before the MOU.** ~37% of the June export increase had occurred by 17 June (D from two IEA editions, both P). The MOU accelerated an existing ramp; it did not initiate one.

**3. That mine clearance was not a binding gate on June's corridor recovery.** Recovery came via route substitution around the mined central channel, with mines in place (PR). The `demining_days` hard gate is contradicted for partial recovery.

**4. That the IEA–EIA gap is definitional, not empirical.** The two agencies differ by 0.34 mb/d on big-four crude but 3.11 mb/d on the headline (D from two P sources). Qatar's condensate/NGL alone accounts for ~1.08 mb/d, or ~35%.

**5. That Gulf exports fell materially in the second half of July.** Direction is unambiguous across two vendors and Reuters; magnitude ~3.6–4.7 mb/d is derived and weighting-sensitive.

**6. That KPC's stated restart schedule was met and Aramco's was not tested.** Kuwait at 77% of baseline ~6 weeks post-MOU against a stated 70%-in-6-8-weeks.

### Cannot distinguish

**1. The lag between the MOU and the production response.** No sub-monthly production data exists. This is a permanent limit of the statistical system, not a retrieval failure. Any `lag_arrival` or `tau_fast` calibration against the June episode is fitting a monthly aggregate to a daily parameter.

**2. Whether the July decline was caused by the Hormuz collapse or the Bab el-Mandeb shock.** The two shocks are 12 days apart in a monthly series, and the *cross-sectional* pattern points the wrong way for a pure-Hormuz story: the two producers with no bypass (Iraq, Kuwait) **increased** exports in July while the two with bypass (Saudi, UAE) **decreased**. Branches a and b of the scenario overlay are not separable in this data.

**3. Whether Saudi Arabia increased or decreased production in June.** Two sources say up by 0.64–0.90 mb/d; one says down by 0.10. Not resolvable, not averageable.

**4. Whether the corridor or production restoration is the binding constraint.** June is *consistent* with the repo's escape-sweep finding #2 (corridor reopened, production responded only half as much, and the difference came from an exhaustible buffer) — but one month of a partially-reopened corridor with a large storage overhang cannot separate "corridor is not the constraint" from "corridor was not reopened enough or long enough to tell." **June is weak corroboration, not a test.**

**5. Any permanent-capacity loss.** `perm_loss` is trigger-fired (Jizan, Yanbu, Abqaiq) with zero quantitative evidence on either side. The band [0, 5.0] is not narrowed by anything retrieved here, and the handoff's own finding — that at 5.0 escape is structurally impossible within 365 days — means this remains the dominant unresolved risk.

**6. True throughput levels, at any resolution.** Active GPS jamming, AIS spoofing, and dark transits are documented by PortWatch itself, by Al Jazeera, and by Energy Aspects (tankers loading at Yanbu with transponders off). All throughput figures carry an unquantified downward bias. PortWatch has one acknowledged data hole in-window-adjacent: *"SoH estimates for July 24–26 are currently under review."*

---

## §10 — Ranked acquisition targets

1. **IEA OMR subscription** (€3,450/yr, 1 user). Sole route to the Gulf-aggregate country set and the "pre-war" baseline definition — the two facts that would close §6 completely. Highest leverage per euro in this report.
2. **IMF PortWatch chokepoint API** (`portwatch.imf.org/pages/data-and-methodology`, free, daily, updated Tuesdays 09:00 ET, ~2-day lag). Gives a genuine daily Hormuz series back to January 2019, plus a documented methodology and a stable pre-crisis baseline window — which would retire conflict C2. Counts, and a modelled volume estimate; not measured cargo.
3. **OPEC MOMR July 2026, direct.** The §3.2 OPEC figures are a blog relay and drive the sign conflict C3. Verify against the MOMR before citing.
4. **Damage assessment for Abqaiq / Jizan / Yanbu.** The `perm_loss` re-sourcing trigger has fired; this is already `DATA_ROADMAP.md`'s top-ranked target.
5. **August releases, imminent.** EIA STEO ~2026-08-11; OPEC MOMR ~2026-08-12; IEA OMR ~2026-08-13. All three will carry the first July country-level production data and will make §5 answerable.
6. **JODI monthly.** Officially reported, two-month lag; the December-equivalent release will give a fourth, government-reported view of June.

---

## §11 — Source ledger

**Primary (P)**
- IEA, *Oil Market Report – July 2026*, published 2026-07-10, `iea.org/reports/oil-market-report-july-2026` (public summary + OPEC+ table)
- IEA, *Oil Market Report – June 2026*, published 2026-06-17, `iea.org/reports/oil-market-report-june-2026`
- IEA, *Oil Market Report – April 2026*, published 2026-04-14 (footnotes, bypass anchor)
- EIA, *Short-Term Energy Outlook, July 2026*, modelling completed 2026-07-01, published 2026-07-07, `eia.gov/outlooks/steo/pdf/steo_full.pdf` (Table 1, Tables 3a–3d)
- EIA press release 590, 2026-07-07; press release 586, 2026-04-07
- IMF PortWatch, chokepoint6 page and data-and-methodology page, retrieved 2026-08-06

**Press relay (PR)** — Reuters (via BOE Report, Business Recorder, Investing.com, Yahoo Finance, MarineLink, Zawya, EnergyNow); Al Jazeera; CNBC; BNN Bloomberg; The National; Britannica; Wikipedia, *2026 Strait of Hormuz crisis*; Enerdata; CFR; Khaleej Times; Rigzone; MarketScreener; Peak Oil Barrel (relaying OPEC MOMR — **unverified**)

**Vendor-via-press (V)** — Kpler (Johannes Rauball); Vortexa (George Morris); LSEG; BRS; Energy Aspects (Richard Bronze); Signal Ocean; Morgan Stanley via Bloomberg; QuantCube (Alan Lemangnen)

**Not retrieved / paywalled** — IEA OMR full PDF; OPEC MOMR July 2026 primary; all vendor methodologies; JODI June 2026

---

*Every figure above carries a tier. Derived figures (D) show their arithmetic and are not sourced values. Conflicts are recorded, not resolved. Where a series does not exist at the requested resolution, §8 says so.*
