# Corridor-coupling diagnostic — are Gulf shut-ins offtake-constrained?

**Read-only analysis.** No mechanism, param, or `src/` change. Question: is the current Gulf production shortfall consistent with barrels being held back because they physically cannot move (offtake-constrained), or is production independent of the corridor's own capacity?

---

## 1. The identity being tested

If shut-ins are offtake-driven and storage is saturated (i.e. every barrel that *could* physically leave is leaving, and the only thing capping production is "nowhere to put it"), then observed Gulf production should sit at, or just below, the maximum the corridor and bypass can carry together:

```
P_gulf(t) ≈ T(t) + BP(t)
```

where `T` is Hormuz corridor throughput and `BP` is bypass pipeline capacity (`src/buffer.py:106-114`'s `gulf_to_market = min(P_gulf, T+BP)` is the model's own encoding of this same ceiling). If instead `P_gulf` sits well **below** `T+BP`, production is not being held back by a lack of egress capacity — something else is capping it.

## 2. Evaluate at the day-0 (2026-07-08/09) point

All three quantities have a same-window sourced value:

| Quantity | Value | Source, as-of |
|---|---|---|
| `P_gulf_init` | 5.459 mb/d | crisis-2.0 init snapshot, `params.yaml:794-804`, as-of 2026-07-08 |
| `T_now_crisis2 × T_prewar` | 0.05 × 20.0 = **1.0 mb/d** | `params.yaml:841-851`, as-of 2026-06-30 |
| `BP_now` (ADCOP 1.8 + Yanbu 7.0) | **8.8 mb/d** | `params.yaml:1075-1085`, as-of 2026-07-02 |

```
T + BP = 1.0 + 8.8 = 9.8 mb/d
P_gulf  = 5.459 mb/d
discrepancy = 9.8 − 5.459 = 4.34 mb/d
```

**The identity fails, decisively.** At the sourced values, the corridor and bypass together could carry 4.34 mb/d more oil than is actually being produced. Bypass capacity alone (8.8) already exceeds observed production (5.459) — the corridor's own throughput isn't even needed to make this point. This matches `src/recovery.py:74`'s own comment that `min(P_gulf, T+BP)` is "production-binding at every T value exercised" — this diagnostic confirms that finding numerically rather than by code inspection alone, and extends it: production sits below egress capacity by a wide margin, not a narrow one.

## 3. Backing out the implied corridor capacity

Holding `T` at its sourced value (1.0 mb/d) and asking what `BP` *would have to be* for the identity to hold exactly:

```
BP_effective = P_gulf_init − T = 5.459 − 1.0 = 4.459 mb/d
```

**Decomposed against the parameterized legs:** `BP_now` is built from two components — ADCOP/Fujairah (1.8 mb/d, survives a Red Sea blockade intact, `params.yaml:1103-1112`) and the Yanbu/Petroline leg (7.0 mb/d baseline, `params.yaml:1114-1123`). If ADCOP is held at its own sourced value:

```
implied Yanbu-equivalent = BP_effective − BP_adcop_leg = 4.459 − 1.8 = 2.659 mb/d
                          ≈ 38% of the 7.0 mb/d pre-blockade Yanbu baseline
```

**Is 4.459 mb/d bracketed by [ADCOP alone (1.8), full BP (8.8)]?** Yes — it sits inside that range, closer to the ADCOP-alone floor than the full-BP ceiling. That bracketing is the identity's own weak corroboration of a *partial* Yanbu survival story, not a full closure (which would put `BP_effective` at 1.8) and not an unblockaded baseline (which would put it at 8.8).

**Robustness check, independent of where `T` sits in its own band:** `T_now_crisis2`'s full sourced band is [0.0, 0.35] × 20.0 = [0, 7.0] mb/d. Re-running the back-out at both ends:
- At `T = 0`: `BP_effective = 5.459 mb/d` — still below the sourced `BP_now` (8.8).
- At `T = 7.0` (band ceiling): `BP_effective = 5.459 − 7.0 = −1.54 mb/d` — **negative, physically impossible.** At the top of `T`'s own sourced band, corridor throughput *alone* already exceeds observed production; no bypass flow at all could make the identity hold.

So regardless of where the true `T` sits inside its own band, the identity never implies `BP_effective` at or near its literal sourced baseline (8.8) — some degree of bypass shortfall relative to the pre-blockade figure is implied at every point in `T`'s band, not just at its central value.

## 4. Cross-check against the event ledger

The Yanbu/Petroline leg's Red Sea outlet is under a declared Houthi naval blockade as of **2026-07-20** (`EV-2026-07-20-01`), with the first tanker diversions away from that route reported **2026-07-22** (`EV-2026-07-22-02`), and — per the corrected record — an actual missile/drone attack on two Saudi tankers in the Red Sea on **2026-07-23** (`EV-2026-07-29-01` corrects the originally-mis-sourced `EV-2026-07-25-04`), followed by a Windward assessment that Bab al-Mandab was "effectively closed" by **2026-07-28** (`EV-2026-07-28-01`).

**Is the implied `BP_effective` (4.459, or ~38% Yanbu survival) consistent with partial rerouting rather than full closure?** Directionally, yes — it sits between "nothing survives" and "nothing changed," which is the qualitative shape the ledger's own diversion/interception reporting describes (diversions reported, not a confirmed full stop). But two things complicate a clean read:

- **`BP_yanbu_residual_blockade`, the model's own currently-sourced blockade-residual estimate, is centered at 1.0 mb/d (band [0.0, 2.0])** (`params.yaml:1125-1134`) — the identity-implied Yanbu-equivalent (2.659 mb/d) sits **above that band's own ceiling**. If the offtake-constrained hypothesis is right, the model's existing blockade-residual scenario input may itself be too pessimistic (too low) relative to what the production identity implies is actually getting out.
- **`BP_now` (8.8, the literal default baseline value `main()` actually uses) is dated 2026-07-02 — before the blockade declaration (07-20).** The default, non-branch configuration has not been revised downward to reflect the blockade at all; only the separate `bab_al_mandab_closure` *scenario branch* carries a blockade-adjusted figure, and that branch is not what the identity check above used (deliberately — §2 used the literal sourced baseline to test the identity against what the model's primary configuration actually assumes).

**What would confirm or refute partial rerouting specifically:** a post-blockade AIS-confirmed steady-state Yanbu-bound departure volume. `BP_yanbu_residual_blockade`'s own params.yaml rationale already states this does not yet exist ("no post-blockade AIS-confirmed steady-state Yanbu volume published as of 2026-07-24") — this diagnostic did not find one either. The identity's back-out is a lower-bound-style inference from a production figure, not a direct measurement of Yanbu throughput, and should not be read as a substitute for one.

## 5. Three candidate explanations — reported, not adjudicated

| # | Explanation | What it implies for the model | What would distinguish it |
|---|---|---|---|
| **(a)** | **`BP` is overstated** — Yanbu-loaded barrels reach the terminal but cannot *leave* the region (blockade holding cargo at berth, war-risk insurers declining coverage, convoy/escort delays) | The literal default `BP_now` (8.8, dated pre-blockade) is stale and should already reflect the blockade's bite, not just the separate scenario-branch residual. If true, the model's *primary* (non-branch) configuration is currently overstating bypass capacity by several mb/d. | A post-blockade AIS-confirmed steady-state Yanbu departure volume (§4) — directly measures what's actually leaving, resolving this without inference. |
| **(b)** | **`T` is overstated** — actual Hormuz throughput lower than the sourced central (0.05 × 20 = 1.0 mb/d) | Would deepen the identity's failure (an even smaller `T` makes the corridor+bypass ceiling even further above production), not resolve it — `T` is already the smaller of the two terms and BP alone already exceeds `P_gulf`. `T` being wrong in either direction barely moves the qualitative verdict unless `BP` is *simultaneously* revised down substantially. | A genuine volume-based (not vessel-count) Hormuz-specific transit read — the model already has an open, unresolved conflict between VesselTracker and Kpler's Yanbu-volume figures (`EV-2026-07-27-02`) that would need resolving first before `T` itself could be trusted at higher precision. |
| **(c)** | **Shut-ins are NOT offtake-driven at all** — they're damage, insurance, or personnel-driven (force majeure declarations, damaged facilities, war-risk transit refusals, crew/evacuation constraints), independent of whether the corridor has spare capacity | Reallocates how the ~12.2 mb/d shut-in aggregate is split across `P_fast` (fast-recoverable), `P_slow` (slow-recoverable), and `perm_loss` (never recoverable) — `perm_loss` (currently 0.4 mb/d) may be understated if some of what's coded as "fast-recoverable, just can't currently move" is actually structurally/legally unable to restart regardless of corridor status. | The same confirmed facility-damage assessment the repo's own `perm_loss`/`P_fast` watch conditions already call for (`docs/event_ledger.yaml`) — not an attack report, a damage assessment. `EV-2026-07-25-03` (an intercepted strike, no confirmed damage) explicitly did **not** meet this bar. |

No adjudication is made here between (a), (b), and (c) — the identity's failure is consistent with any of the three, and the model currently has no mechanism that would let one explanation move a param without also implicitly ruling out the others (per `docs/event_ledger.yaml`'s own note on `P_fast`/`P_slow`/`perm_loss`: "the SAME confirmed-strike evidence... necessarily moves this three-way split's other members").

## 6. Does the identity hold at earlier (May, June) points?

**May: cannot be evaluated — flagged as a data gap, not interpolated.** IEA's May OMR reports **>14 mb/d shut in** (`docs/research/2026-07-23_us_extension_research.md:92`), but no `T` or `BP` estimate dated to May exists anywhere in `params.yaml` — the earliest dated throughput figure (`T_now`, legacy/non-crisis2 param) is as-of 2026-06-24, and the earliest dated bypass figure (`BP_now`) is as-of 2026-07-02. There is nothing to test the identity against for May; no value is assumed or interpolated to fill the gap.

**June: an approximate check only, with real caveats.** IEA's July OMR reports Gulf production "remained **11.4 mb/d below pre-war**" in June (same source line). Using the model's own `P_gulf_prewar` = 18.0 mb/d as the pre-war reference (itself specifically the Hormuz-transiting portion of Gulf production, `params.yaml:782-792` — a scope match with IEA's own June figure is assumed, not confirmed):

```
P_gulf_implied(June) ≈ 18.0 − 11.4 = 6.6 mb/d   [approximate, scope-unconfirmed]
```

The only dated June throughput figure is the legacy `T_now` param — 0.45 × 20.0 = 9.0 mb/d on a fraction basis, or 10–12 mb/d directly per its own source text ("Hormuz-DIRECT flow ~10-12 mb/d (7dma) by mid-June," `params.yaml:829-839`, as-of 2026-06-24). No June-dated `BP` figure exists; using the only available point estimate (`BP_now` = 8.8, dated 2026-07-02 — **not contemporaneous with June**) as a placeholder:

```
T + BP ≈ 9.0 to 12.8 + 8.8 = 17.8 to 20.8 mb/d
discrepancy ≈ 11.2 to 14.2 mb/d
```

**Same direction, larger in absolute terms — but not a clean comparison.** The June discrepancy is bigger than the day-0 discrepancy (4.34 mb/d), which would suggest a *widening* gap between capacity and production over time. But this comparison mixes vintages that don't line up (`T` is June-dated on the pre-crisis-2.0 clock convention; `BP` is a non-contemporaneous July value; `P_gulf` is derived from an IEA shortfall figure, not the same registered quantity as `P_gulf_init`) — **the trend should be read as "consistent in direction, not confirmed with clean date-matched inputs."**

**A further complication, not resolved here:** IEA and EIA disagree materially about the same June point. IEA's July OMR implies Gulf production ~11.4 mb/d below pre-war in June; EIA's July STEO instead reports Gulf shut-ins averaging only 8.3 mb/d in June, down from an 11.2 mb/d May peak (`docs/research/2026-07-23_us_extension_research.md:92,113`) — roughly a 3 mb/d disagreement about the same month from two primary agencies. This diagnostic does not adjudicate which is right; it means the June check above is itself sensitive to a ~3 mb/d source disagreement that predates and is independent of the corridor-coupling question.

---

## Summary

The offtake-constrained identity (`P_gulf ≈ T + BP`) **fails at the one point where all three quantities have a genuinely contemporaneous sourced value (day 0)**, by 4.34 mb/d, and appears to fail by a larger (but less cleanly comparable) margin at an approximate June check. Backing out the corridor capacity the identity would require, holding throughput at its sourced value, implies a bypass capacity (4.459 mb/d) that sits between full closure and the pre-blockade baseline — loosely consistent with a partial Yanbu-leg survival story, but the specific implied magnitude (~38% of pre-blockade Yanbu capacity) exceeds what the model's own blockade-residual scenario parameter currently assumes (band ceiling 2.0 mb/d ≈ 29%). Three explanations remain open and undistinguished by anything in this repo's current data: bypass capacity is overstated, throughput is overstated (a secondary effect at best), or shut-ins are not offtake-driven at all and `perm_loss` is understated. Each points to a different, specific piece of evidence that would resolve it; none of that evidence is currently on hand.
