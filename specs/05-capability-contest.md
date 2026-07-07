# Hormuz Capability Contest — Spec (agent build brief)

*Resolves the throttle magnitude θ — the input the depletion model needs. Not a probability: an opposed-capability contest between Iran's disruption menu and US/coalition keep-open capability, gated by the mine reality, producing a range for θ. Companion to the event-tree and depletion-model specs.*

**Flexibility contract:** the contract — Iran's menu, the US capability set, the mine gate, and the θ output — is fixed; the *contest model* used to turn capabilities into a θ range is the agent's call, bounded by the Tanker War calibration and the bypass ceiling, with every parameter banded and sourced.

---

## What this models, and why

The event tree says *whether* Iran acts; this says *how hard* — the magnitude of throughput disruption θ, conditional on action. It's a capability contest, not a coin flip, and it's where Wright's "the US has contained Iran's leverage" claim gets tested against physics instead of assumed. The output θ is the throttle that feeds the depletion model's Monte-Carlo.

---

## Iran's disruption menu (effectiveness × escalation-cost)

Not binary — a menu, each option with different reach and cost:

- **Sea mines — the dominant variable.** Cheap, indiscriminate, *already laid*, slow to clear. Highest disruption-per-cost, and it degrades the central channel *regardless of escort presence*.
- **Anti-ship missiles.** High reach, higher escalation-cost — the threat escorts are built to counter.
- **Fast-attack craft / drones.** Harassment and swarming; raises risk premia and slows traffic without firing the opening shot of a war.
- **Selective permissioning.** The political tool: routing ships through Iran's approved corridor — which the current recovery already depends on — i.e., control without firing at all.

---

## US / coalition keep-open capability

- **Escort / coordination.** Protects against missiles and craft; resource-bounded (sustaining escorts for months is finite); **does not clear mines.**
- **Bypass pipelines.** Ceiling ~9 mb/d against ~20 normal — partial relief behind a hard cap, and the Gulf spare capacity it would draw on is itself stranded behind the chokepoint.
- **De-mining.** The *only* thing that reopens the central channel; ~40–50 days for ~80 mines, **not yet underway**, and itself disruptable.

---

## The pivotal asymmetry (your point, and Wright's error)

Escorts stop a missile; they do not clear a mine. Until de-mining happens, the keep-open capability has a **floor it cannot exceed** — the central channel stays degraded and ships reroute at reduced throughput (trackers project ~50% of pre-war within 30 days). So "the US has contained Iran's leverage" is contradicted on exactly the axis you named: absent de-mining, Iran retains a *hard* capacity to keep the channel degraded. And the current partial flows run substantially through Iran's *own permitted route* — evidence that the keep-open capability presently depends on Iran's permission, not US force. The honest read favors your skepticism: partial flows yes, full restoration no — so a determined throttle in the breakdown branch is meaningfully effective.

---

## θ-floor — even the benign branch (your S1 refinement)

Because Iran will not surrender its leverage, θ has a **floor even without active conflict.** It will retain some permissioning/control, and residual uncertainty deters shipping, so throughput stays below pre-war in the short-to-medium term. Output a **θ-floor > 0 for the benign branch** and a sub-pre-war throughput ceiling driven by the persistent uncertainty premium. This is the depletion model's corrected S1 input — throttle is not zero in the calm case.

---

## Calibration: the Tanker War (1984–88)

The historical base rate, and the right anchor for θ. Iran and Iraq attacked Gulf shipping with mines and missiles; the US reflagged Kuwaiti tankers and escorted them (Operation Earnest Will). Outcome: shipping was disrupted and premia spiked, but **the strait was never fully closed** — partial flows continued at elevated risk and cost, and escorts helped but could not fully secure against mines. Use it to bound θ: *meaningful disruption plus elevated premia is the central case; full closure is a genuine but minority tail; escorts reduce, not eliminate.*

---

## Requirements / I/O

- **Requirements:** given an action-level (from the event tree), produce θ as a *range/distribution* — Iran's achievable disruption net of countermeasures, gated by the de-mining timeline — plus the benign θ-floor.
- **Inputs:** open-source capability/order-of-battle assessments; mine counts and de-mining timelines/tooling; escort capacity; bypass capacities; Tanker War analog data; current routing data.
- **Outputs:** θ distribution per action-level; θ-floor (benign); the de-mining timeline as the dominant gate → feeds the depletion model's Monte-Carlo.
- **Possible approach (flexible):** effectiveness-net-of-countermeasures per menu option, enveloped into a θ range, with the de-mining timeline as a hard gate on the upper recovery; Tanker War as calibration. The agent may use a richer contest model if it preserves the gate and the output.

---

## Plain-language: a tug-of-war, not a switch

Iran pulls the rope (mines, missiles, permissioning); the US pulls back (escorts, bypass, de-mining). Where the rope sits is θ. The decisive fact: the mines are a grip the US cannot pry loose for ~6 weeks no matter how hard it pulls — so the rope physically can't reach "fully open" until de-mining, regardless of escort strength. That is why "we control Hormuz" is overstated, and why even the calm case keeps θ above zero.

---

## Disciplines

- θ is a **range**, sensitivity-tested — keep it graduated; full closure is a tail, not the center (the Tanker War base rate).
- **Test, don't assume,** the "US controls it" claim — bound it by the mine reality and the bypass ceiling, and weigh the routing evidence.
- Couples forward: the θ distribution feeds the depletion model; the θ-floor corrects the depletion model's S1.
