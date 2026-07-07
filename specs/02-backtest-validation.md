# Hormuz Model — Backtest & Validation Spec

*How to test whether the depletion model corresponds to reality, given that there is exactly one crisis to test against. The goal is not to prove the model "predicts oil crises" — it is to show the model is calibrated, tracks data it never saw, and reports an honest, sized account of where it's wrong. Companion to the equations-and-data spec.*

---

## The core problem (read first)

You have **one event, not a sample.** A normal backtest earns trust through repetition — right across many cases. You don't have many cases; you have a single, still-unfolding crisis. So the central trap is this: **if you tune the model until it reproduces the Feb–June path, you have *fit*, not *validated*** — drawn the target around the arrow. A model can replay a history it was calibrated on and have zero predictive power.

The reframed, achievable goal is three narrower things:
1. **Calibration** — do the physical relationships produce sane magnitudes?
2. **Tracking** — does it reproduce *held-out* months it was not fit on?
3. **Error decomposition** — when it misses, was it the *structure* or an *input*? (This is where the value is, and where hidden variables get recovered.)

---

## 1. The holdout discipline (the one non-negotiable)

- **Freeze date `T_cal`.** Pick an early point in the crisis (suggested: ~March 15, 2026, ~2 weeks after onset). Calibrate **every** parameter using only information available as of `T_cal`. Then run forward and test against April/May/June, which the model never saw.
- **Vintage data, not revised data.** Use inputs *as they were reported at `T_cal`*, not as later revised. Production and demand figures get revised months later; feeding the revised number is silent look-ahead bias. Store every input with its `as_of` date.
- **No peeking, no re-tuning.** Once `T_cal` parameters are set, they don't change during the holdout run.

---

## 2. Two tests — they isolate different errors

Run both; together they separate structural error from input error.

**Test A — Engine validation (is the physics right?).** Feed the model the **actual observed inputs** over the holdout window — real throughput (AIS), real production (inferred from exports), real demand proxies — and check whether the model's internal relationships reproduce the **actual buffer levels and prices**.
- Passes ⇒ the equations are sound given correct inputs.
- Fails ⇒ either the equations are wrong **or** an unobserved variable is at work (→ the residual instrument, §3).

**Test B — Forecast validation (were the assumptions right?).** Feed only the recovery-curve assumptions set at `T_cal` (the projected throughput/production paths) and check whether the full forecast tracks reality.
- Test A passes but B fails ⇒ the engine is fine; the `T_cal` assumptions were off (an input-projection error, §4).

*Inputs:* held-out actuals (Test A) or `T_cal`-frozen assumptions (Test B). *Outputs:* predicted vs actual trajectories for buffer, price, output; per-step residuals.

---

## 3. Residual-as-instrument — recovering the hidden buffers (the key method)

This is how you handle "China's hidden SPR" and everything like it. **Run Test A with every observable input wired in correctly. The remaining error is, by construction, the work being done by what you cannot see.**

- Define `resid_price(t) = P_actual(t) − P_model(t)` and `resid_inv(t) = Inv_actual(t) − Inv_model(t)`.
- **Interpretation:** because all *observable* supply and demand are already in the model, a persistent residual must come from *unobservable* supply/demand. A systematic pattern of *actual prices softer than predicted* + *smaller inventory draws than predicted* = something absorbed the shock that you didn't see: a stealth drawdown (China), dark-fleet flows, or over-counted demand.
- **Sizing it:** integrate the inventory residual — the mb/d by which actual draws ran below the model's prediction *is* an estimate of the unmodeled supply/resilience. The invisible variable becomes visible as the thing the model otherwise can't explain.
- *Output:* a sized estimate of unexplained resilience, e.g. "**±X mb/d of buffer the model can't see, historically consistent with stealth inventory behavior**" — calibrated to exactly what the consensus got wrong the first time.

---

## 4. The diagnostic — input error vs structural gap (the decision rule)

For each systematic residual, ask one question, and act accordingly:

- **Is it attributable to a *measurable flow* you failed to include** (a producer like Nigeria/Venezuela ramping, a route, a dark-fleet lane)? → **INPUT ERROR.** Fix by *wiring in the feed* — `P_und` should be measured from export/AIS data, not forecast, so a real ramp shows up automatically. The model is structurally immune to this once supply is *observed, not assumed.* Lesson: anywhere the model reads supply from observation it's robust; anywhere it relies on a forecasted supply number it's fragile.
- **Is it an *unobservable stock or behavior*** (hidden SPR, undisclosed drawdown, shadow demand)? → **STRUCTURAL GAP.** Either (a) add a term *if* you now understand and can proxy the mechanism, or (b) — usually better — **leave it as an explicit, sized uncertainty band** (§3). That band is not a weakness; it's the most honest and useful output, because it's calibrated to the thing the consensus missed.

---

## 5. Walk-forward — squeezing pseudo-repetition from one event

You can partially recover the "sample" you lack by slicing the single timeline into sequential folds:
- Calibrate at `T_cal = March 15` → test April.
- Re-calibrate at `April 15` → test May.
- Re-calibrate at `May 15` → test June.

Each is a mini out-of-sample test. Consistent tracking across folds is much stronger evidence than one holdout, and divergence in a particular fold localizes *when* the model breaks (e.g., the moment a hidden buffer kicked in). This expanding-window scheme is the closest thing to repetition available from a single crisis.

---

## 6. Over-fitting guardrails (the way to fool yourself)

- **Evaluate on holdout fit, never in-sample fit.** Report held-out error; in-sample error is decoration.
- **Cap and justify free parameters.** Track a complexity-vs-holdout curve: if a parameter improves in-sample but not holdout, **reject it** — it's fitting noise.
- **Prefer a simple model with a visible, sized error over a complex model with none.** Only the former tells you how wrong you might be next time, and the error band is the deliverable.
- **Protect the residual signal.** Don't over-parameterize until the residual vanishes — that absorbs the hidden-buffer signal you wanted into noise.

---

## 7. Acceptance criteria (the validation bar)

The model "corresponds to reality" — not perfectly, but credibly — if **all** hold:
1. **Engine (Test A)** reproduces held-out inventory and price within stated bands when fed true inputs.
2. **Residuals are coherent** — a structured, interpretable signal (e.g. a persistent resilience term), not random or exploding (which would mean broken structure).
3. **Forecast (Test B)** tracks the holdout within bands, *or* its misses are fully attributable to identified input-projection errors — not structural failure.
4. **Walk-forward** tracking is consistent across folds.
5. The model ships an **explicit, sized uncertainty band** recovered from the residuals.
6. **Parsimony** — holdout performance doesn't require an unreasonable parameter count.

The target is *not* "reproduces the crisis" (too easy, proves nothing) but "**calibrated through `T_cal`, tracks held-out data within stated bands, and its residual behaves like a coherent hidden-buffer signal rather than random structural failure.**"

---

## 8. Additions this requires in the model build

- **Residual-tracking layer.** At each step log `predicted − actual` for price and inventory; compute rolling residual statistics; flag persistent (non-zero-mean) residuals automatically.
- **Vintage data store.** Every input tagged with its `as_of` report date; the calibration harness pulls only data `as_of ≤ T_cal`.
- **Freeze-date calibration harness + walk-forward runner.** Parameterize `T_cal` so the expanding-window folds run from one config.
- **Observed-vs-forecast input switch.** A flag to run the engine on true inputs (Test A) or `T_cal` assumptions (Test B).

---

## Output: the validation report

Per test and per walk-forward fold: predicted-vs-actual charts (buffer, price, output) with bands; held-out error metrics; the residual series and its interpretation; the sized unexplained-resilience band; and a per-residual classification (input error → which feed to add; structural gap → kept as band). This report is the evidence the model corresponds to reality — and the honest, public-facing account of where it doesn't.
