# ARCHITECTURE.md — Handoff for Crisis-2.0 Re-Use
**Frozen: 2026-07-08 | Model: Hormuz Reserve-Depletion v1.0 (benign)**
**Target audience: operator re-initialising the engine for the adverse escalation branch**

---

## One-Sentence Summary

Swap the scenario (depleted initial state, adversarial corridor, live spike path);
keep the engine (Block A/B/C structure, exhaustion ledgers, R_available taper,
demand-channel decomposition).

---

## What Has Changed at Escalation (Day ~133, Jul 8, 2026)

The benign scenario assumed: MOU holds, Gulf throughput recovering toward pre-war
levels on the EIA STEO timeline, P_mkt following the June/July STEO path ($89 Q4).
All three assumptions are void.

**Current model state at escalation (day ~133):**

| State variable | Benign initial (day 0) | Day-133 remaining | Change |
|---|---|---|---|
| OECD commercial buffer B | 1,800 Mbbl | ~1,207 Mbbl (drawing at ~6 mb/d) | −593 Mbbl (−33%) |
| Floating-storage backlog BL | 20 Mbbl | **0 Mbbl** — exhausted ~day 8 | Gone |
| IEA committed stock | 400 Mbbl | ~161 Mbbl (133 days × 1.8 mb/d = 239 drawn) | 161 Mbbl remaining; taper onset day 188 = 55 days away |
| China reserve stock | ~400 Mbbl (placeholder) | ~187 Mbbl (133 days × 1.6 mb/d = 213 drawn) | ~117 days from exhaustion at crisis-2.0 day 0 |
| R_available | ~7.0 mb/d (full inventory) | ~2.3 mb/d (at B≈1,207, B_floor=917, R_max=7) | Delivery rate 67% degraded |
| P0 (Brent pre-spike) | $72 | WTI spiking; Brent TBD | Re-source from live market |
| Gulf throughput T | ~0.45×21 = 9.45 mb/d benign | Partially re-opened, now re-closing | Re-source from Kpler AIS |

---

## Params: Re-Source vs Carry Over

### Must Re-Source (scenario-specific)

| Param | Benign value | Crisis-2.0 action | Why |
|---|---|---|---|
| `B_0` | 1,800 Mbbl | **Set to ~1,207 Mbbl** (model day-133 state) | Crisis-2.0 starts from a depleted buffer, not the pre-war level |
| `BL_stock_0` | 20 Mbbl | **Set to 0** | Backlog exhausted ~day 8 of crisis-1.0; no new floating storage has accumulated |
| `iea_committed_stock` | 400 Mbbl | **Set to ~161 Mbbl** (remaining balance) | 239 Mbbl already drawn; re-initialize from current remaining |
| `china_reserve_stock` | 400 Mbbl (placeholder) | **Set to ~187 Mbbl** (estimated remaining at midpoint alpha) | ~213 Mbbl drawn over 133 days at 1.6 mb/d |
| `P0` | $72 | **Re-source: live Brent/WTI spot at crisis-2.0 onset** | P★ ceiling = min(150, 2×P0); wrong P0 corrupts the valid-range guard |
| `T_now` | 0.45 (45% of prewar) | **Re-source from Kpler AIS** — post-MOU collapse, throughput may have fallen back toward 0 | The corridor may have re-closed; don't assume the partial-reopening level |
| `T_ceiling` | 21 mb/d (previously non-binding) | **Now potentially binding** — adverse branch = corridor finally constrains; T_rate and tau_fast become decisive | In benign, T recovery was well below ceiling; in adverse, ceiling is the model |
| `BP_now` | 8.8 mb/d | **Re-source: Saudi Yanbu + UAE ADCOP post-escalation status** | If conflict extends to land infrastructure, bypass capacity may degrade |
| `P_gulf` recovery curve | tau_fast=75d, onset=day 125 | **Re-derive from crisis-2.0 day 0** | Recovery timeline restarts from MOU collapse; prior onset (day 125) was from crisis-1.0 |
| EIA STEO anchors (eia_steo mode) | June/July STEO ($105→$89→$79) | **VOID** — July STEO assumed MOU held; do not use | Switch p_mkt_mode to `futures_implied` with current term structure |
| Futures anchors | Jul 6 Brent spot ($73.63 day 121) | **Replace with live spike-path term structure** | The forward strip has re-priced; re-source from current EIA weekly or exchange data |
| `out_of_model_supply` | 4.7 mb/d | **Re-evaluate**: dark_fleet band [0.5,1.5] — adversarial scenario may disrupt Iranian shadow routes | US export surge (reclassified to P_und) may re-emerge as distinct term under adversarial P_und drop |

### Carry Over (structural, scenario-independent)

| Param | Value | Rationale |
|---|---|---|
| `eps_h` | 0.015 | Demand elasticity is a property of consumers, not the scenario |
| `lag_demand` | 90d | Baumeister & Peersman estimate; behavioural lag unchanged |
| `B_floor_physical` | 842 Mbbl | Physical minimum operating stock; structural property of the OECD system |
| `political_reserve` | null (band [0, 150]) | Structural policy parameter; band unchanged |
| `cushion` | null (band [50, 200]) | Infrastructure minimum; structural |
| `R_max` | 7.0 | Peak delivery rate; structural property of pipeline/port infrastructure |
| `D_base` | 102.5 mb/d | Global demand; escalation may suppress demand but P_und is the supply offset |
| `unmodeled_demand_rationing` | 0.9 mb/d | Government mandate channel; if anything HIGHER in adversarial scenario |
| `alpha` | null (midpoint 0.5) | Structural: China demand/reserve split doesn't change with scenario |
| `dark_fleet_supply` | 1.0 mb/d (band [0.5, 1.5]) | Carry over central; re-evaluate upper band if escalation disrupts Iranian shadow routes |
| `iea_taper_cushion` | 60 Mbbl | IEA operational parameter; structural |
| `non_gulf_opec` | 0.3 mb/d | Carry over; adversarial scenario may increase this if non-Gulf OPEC ramps further |
| Block B shape params (tau_fast, tau_slow, perm_loss) | Central values | Shape of recovery curve carries over; onset day re-derives from crisis-2.0 start |

---

## Key Structural Change: T_ceiling Goes From Inert to Decisive

In the benign scenario, throughput T(t) recovered toward pre-war levels with T_ceiling
(21 mb/d) never binding — T was always below ceiling, so the ceiling was inert.

In the adverse branch (corridor re-closes or corridor-constraining conflict), T_ceiling
becomes the binding constraint on Gulf-to-market flow. Consequences:

1. `tau_fast` and `T_rate` shift from descriptive (recovery pace in unconstrained
   channel) to decisive (how quickly throughput approaches the binding ceiling)
2. `BP_now` and `BP_ceiling` become critical: if bypass is degraded, T+BP ceiling drops
   and P_gulf cannot be routed to market even if produced
3. The `gulf_to_market = min(P_gulf, T+BP)` identity remains correct; its output changes
   sign from "T+BP >> P_gulf" (benign) to "T+BP < P_gulf" (adverse — production-constrained
   by corridor, not by well capacity)

Run a sensitivity sweep over T_ceiling × BP_now in the first adverse run.
`CAPE_ROUTING_REQUIRED` and `BLOCK_B_REQUIRED` frozensets enforce all needed keys are present.

---

## Adverse Branch Initialization Checklist

```
# Crisis-2.0 day 0 = 2026-07-08 (MOU collapse date)
# All values sourced as of this date unless noted

config:
  scenario: adverse          # rename from benign
  p_mkt_mode: futures_implied  # NOT eia_steo (STEO void)
  seed: 42                   # keep for reproducibility

params to update:
  B_0: ~1207.0              # model day-133 commercial buffer state
  BL_stock_0: 0.0           # backlog exhausted
  iea_committed_stock: ~161.0  # remaining (re-source from IEA member reporting)
  china_reserve_stock: ~187.0  # estimated remaining at alpha=0.5
  P0: [re-source live Brent]
  T_now: [re-source Kpler AIS, post-MOU]
  BP_now: [re-source Yanbu/ADCOP status]
  recovery_onset_day: 0.0   # recovery clock restarts from crisis-2.0 day 0
  # EIA STEO anchors: replace with live term structure
  # futures_anchor_price_N: re-source from EIA weekly or exchange
```

## What Not to Do

- **Do NOT re-use eia_steo mode** with June or July STEO anchors. Both assumed MOU held.
- **Do NOT treat B_0=1,207 as a benign starting point.** The buffer is already 33%
  depleted, R_available is already 2.3 mb/d (vs 7.0 at crisis-1.0 onset). The adverse
  scenario starts with a spent buffer, not a full one.
- **Do NOT tune any carry-over params** to make crisis-2.0 fit a prior EIA estimate.
  The tuning prohibition applies with equal force to the adverse branch.
- **Do NOT extrapolate Q3 residual (+0.71 mb/d) to the adverse branch** — that residual
  was specific to the post-MOU Cape supply pulse in the benign scenario.

---

## Block D (GDP/macro) — Still Not Built

P_star and physical_rationing_rate are available as outputs from the crisis-2.0 run.
Plugging them into a downstream elasticity model (Block D) remains open work.
The architecture is designed so Block D receives those two signals as inputs; the
missing block does not invalidate Blocks A–C outputs.
