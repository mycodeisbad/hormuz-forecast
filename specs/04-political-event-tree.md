# Hormuz Political Event-Tree — Spec (agent build brief)

*The political fuse, formalized. A chain of conditional events — Israel refuses Lebanon demands → settlement collapses → Iran acts at Hormuz — propagated into an explicit compound probability that feeds the capability contest and the depletion model. Companion to the depletion-model and capability-contest specs.*

**Flexibility contract (same as the other specs):** each gate fixes its *purpose, requirements, and I/O*; the *method* (probability representation, propagation, added sub-branches) is the agent's call, provided the contracts compose and the discipline holds — subjective estimates carry bands and provenance, and the reasoning behind each number is documented, not buried.

---

## What this models, and why it's necessary

Your gut gave a chain of "greater-than-50%" links. The tree prevents two specific failures. First, the **conjunction fallacy**: chained conditionals *multiply*, so three 0.6 links yield ~0.22, not >0.5 — people systematically overestimate compound likelihoods, and a forecast staked on the chain firing needs the real number. Second, **marginal-vs-conditional confusion**: each link's probability is conditional on the prior link resolving, not its standalone likelihood. The tree makes both explicit and inspectable — and shows where to spend research effort (the most uncertain, most decision-relevant gate).

The fourth node — capability — is deliberately *not* in this document. It isn't a probability; it sets magnitude, and lives in the companion capability-contest spec.

---

## The chain (three gates)

### Gate 1 — Israel refuses Iran's demands (won't exit southern Lebanon)
- **Purpose / chain-link:** the trigger; everything downstream is conditional on this.
- **Estimate:** high, and evidence-supported — Israel has reiterated it won't withdraw from its southern-Lebanon security zone even under US pressure, and the base rate for reversing a stated security-zone position under pressure is low. This may be your *firmest* link, not merely >0.5.
- **Observable sub-conditions:** official withdrawal statements; troop posture in the zone; US pressure and the Israeli response to it.
- **Output:** P(G1), high.

### Gate 2 — this torpedoes the post-MOU settlement | G1
- **Purpose / chain-link:** couples the Lebanon front to the Hormuz/nuclear track. This is the **most uncertain and most decision-relevant** link — scrutinize it hardest.
- **Estimate:** genuinely uncertain, **plausibly below 0.5 even if G1 ≈ 1.** Both principals have strong incentives to firewall the tracks (Iran wants sanctions relief and its frozen funds; the US wants the strait open and prices down), and a settlement surviving a Lebanon flare-up is precisely what they're trying to engineer. Don't inherit your Gate-1 confidence here.
- **Observable sub-conditions:** does the technical/nuclear track reconvene after a Lebanon incident? do both sides verbally decouple the tracks? explicit linkage statements from either capital?
- **Output:** P(G2|G1) — the swing parameter of the whole tree.

### Gate 3 — settlement breakdown precipitates Iranian action at Hormuz | G2
- **Purpose / chain-link:** from collapse to coercion — **graduated, not binary.** Iran's rational move is calibrated coercion (harassment, selective permissioning, re-declaration), *not* all-out closure, which invites the US response that already hurt it. This gate is "action of some kind"; the magnitude is the capability spec's job.
- **Estimate:** conditional on G2, moderately high — Iran treats Hormuz as a retained lever — but resolve this as *some action*, with magnitude passed downstream.
- **Observable sub-conditions:** re-declarations; harassment incidents; permissioning changes; renewed mine activity.
- **Output:** P(G3|G2); routes to the capability node for magnitude.

---

## The compound (the discipline)

**P(scenario-2 triggered) = P(G1) × P(G2|G1) × P(G3|G2)** — the product, not the average. Worked intuition: 0.7 × 0.45 × 0.7 ≈ **0.22**. Your scenario-2 trigger is likely *less* probable than any single link suggests — exactly the thing to know before staking a forecast on it. And because Gate 2 dominates the uncertainty, that's where reducing your uncertainty buys the most.

---

## The benign branch is not "normalization" (your S1 refinement)

Even if the chain does **not** fire, the benign terminal state is *not* full pre-war normalization. Iran retains a structural incentive to keep *some* control over Hormuz — it will not simply surrender its leverage — and that sustains a persistent uncertainty premium that deters shipping in the short-to-medium term. So the benign leaf carries a **residual-leverage parameter, not θ = 0**, which the capability spec converts into a θ-floor and a sub-pre-war throughput ceiling. Implication downstream: the depletion model's S1 throttle is that benign θ-floor, not zero.

---

## Requirements / I/O

- **Requirements:** represent each gate as a probability with a band; propagate the product; output the compound *and* the per-branch leaf states (including the benign residual-leverage leaf).
- **Inputs:** event/news monitoring per sub-condition; analyst priors; market-implied probabilities (for benchmarking the terminal node).
- **Outputs:** P(scenario-2 triggered) with band; the branch structure feeding the capability node and the depletion model's scenario weights.
- **Possible approach (flexible):** Monte-Carlo with each gate drawn from a Beta (or similar) distribution; propagate. The agent may add gates or sub-branches if the situation warrants.

---

## Plain-language: why it's a product, not an average

Picture a series circuit — current flows only if *every* gate conducts. Each gate is a filter on the one before it, so the chance all conduct is the chance the first does, times the chance the second does *given* the first, and so on. Multiplication shrinks fast: three "more likely than not" gates can easily yield "unlikely overall." That isn't pessimism about any single link; it's arithmetic about the chain.

---

## Disciplines

- These are **subjective** probabilities — elicited judgments, not frequencies. The deliverable is transparent reasoning plus a sensitivity analysis across the estimates, never false precision.
- Decompose each gate into the observable sub-conditions above and update as they resolve.
- **Benchmark the terminal node against the market** — option-implied and prediction-market probabilities give an external price for "re-closure." Where your tree disagrees with the market is the finding.
- Keep Gate 3 graduated. The binary "blockade or not" is where alarmism enters; the object is a distribution over action levels, handed to the capability spec.
