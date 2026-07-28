"""The rationing block (R5, R6) — inventory drawdown and physical rationing.

Implements specs/hormuz-rationing-race-spec.md § R5, R6, and the effective
political floor. Shares eps_h's sibling parameters with src/price.py (R3, R7)
by design — the rationing and price blocks are built together but kept in
separate modules so each composes cleanly.
"""

from __future__ import annotations

from dataclasses import dataclass


def effective_floor(B_floor_physical: float, political_reserve: float) -> float:
    """B_floor_eff = B_floor_physical + political_reserve.

    Governments stop drawing well short of the physical operational minimum;
    modeling that reluctance as an elevated floor (not a behavioral model)
    makes rationing/price effects bind earlier than a pure-physical floor
    would, which is the realistic direction of the error.
    """
    return B_floor_physical + political_reserve


def available_drawdown_rate(
    B_prev: float,
    B_floor_eff: float,
    R_max: float,
    cushion: float,
    shape: str = "linear",
    B_ref: float | None = None,
) -> float:
    """R5: available drawdown rate, scaled with inventory headroom.

    Two operating modes selected by whether `B_ref` is provided:

    FULL-RANGE MODE (B_ref provided — default in run_simulation):
      R_available = R_max × f( (B_prev − B_floor_eff) / (B_ref − B_floor_eff) )
      where f is the shape function below. Deliverable rate scales smoothly
      from 0 (at the floor) to R_max (at full inventory B_ref = B_0). This
      restores inventory-level sensitivity: full tanks surge harder, rate
      degrades as working inventory depletes — a logistics-physics model of
      distributed tank-farm / terminal throughput. The `cushion` parameter is
      ignored in this mode (the full range IS the taper region).

    CUSHION-ONLY MODE (B_ref=None — backward-compatible legacy form):
      R_available is flat at R_max above B_floor_eff + cushion, then tapers
      to 0 over the last `cushion` Mbbl. This was the prior implementation;
      it produced inventory-level insensitivity (trough unaffected by B_0 or
      by the hidden-supply offset) and is retained only for backward compat /
      unit-test isolation.

    `shape` selects the functional form (mandatory robustness check —
    see validation/robustness.py):
      - "linear" (default): taper proportional to headroom fraction.
      - "step": full rate until headroom exhausted, then 0 (no taper).
      - "convex": frac**2 — holds up near R_max longer, collapses near floor.
    """
    if B_ref is not None:
        # Full-range inventory-proportional mode.
        headroom_total = B_ref - B_floor_eff
        if headroom_total <= 0:
            return 0.0
        frac = (B_prev - B_floor_eff) / headroom_total
        frac = min(max(frac, 0.0), 1.0)
    else:
        # Legacy cushion-only mode.
        if cushion <= 0:
            return R_max if B_prev > B_floor_eff else 0.0
        frac = (B_prev - B_floor_eff) / cushion
        frac = min(max(frac, 0.0), 1.0)

    if shape == "linear":
        taper = frac
    elif shape == "step":
        taper = 1.0 if frac >= 1.0 else 0.0
    elif shape == "convex":
        taper = frac**2
    else:
        raise ValueError(f"Unknown R_available taper shape: {shape!r}")

    return R_max * taper


def draw_inventory(
    B_prev: float,
    G_resid: float,
    dt: float,
    R_available: float,
) -> tuple[float, float, float]:
    """R6: draw inventory to cover the residual gap, up to R_available.

    Returns (B_new, covered, physical_rationing).
    - G_resid > 0 (net draw): covered = min(G_resid, R_available); anything
      above that is physical_rationing — shortage regardless of willingness
      to pay.
    - G_resid <= 0 (refill): applied to B in full, uncapped; no rationing.
    """
    if G_resid <= 0:
        return B_prev - G_resid * dt, G_resid, 0.0

    covered = min(G_resid, R_available)
    physical_rationing = G_resid - covered
    B_new = B_prev - covered * dt
    return B_new, covered, physical_rationing


def classify_regime(R_available: float, R_max: float, tol: float = 1e-6) -> str:
    """Which regime is binding at this step: rate-limited (R_available is
    still at R_max — the gap itself exceeds R_max) vs stock-exhausted
    (R_available has tapered below R_max — B(t) is near the floor)."""
    if R_available < R_max - tol:
        return "stock-exhausted"
    return "rate-limited"


@dataclass
class RaceOutcome:
    """Headline race-verdict metrics accumulated over a simulation."""

    rationing_onset: int | None = None
    onset_regime: str | None = None
    peak_physical_rationing: float = 0.0
    peak_mispricing_shortfall: float = 0.0
    # Tag travels WITH the value (categorical inheritance, M3 review) — set
    # together with peak_mispricing_shortfall below, never independently, so
    # it always reflects the p_star_tag of the step that produced the peak.
    peak_mispricing_shortfall_tag: str = "cardinal"


def compute_race_outcome(
    steps: list,
    R_max: float,
    *,
    sustained_days: int = 3,
    tol: float = 1e-9,
) -> RaceOutcome:
    """Post-process a full run's steps into the headline RaceOutcome.

    rationing_onset is the first day t where physical_rationing(t) > 0 for at
    least `sustained_days` consecutive days (a reporting convention to avoid
    flagging a single noisy blip — not a physical assumption).
    """
    outcome = RaceOutcome()
    for i, s in enumerate(steps):
        outcome.peak_physical_rationing = max(outcome.peak_physical_rationing, s.physical_rationing)
        if s.mispricing_shortfall > outcome.peak_mispricing_shortfall:
            outcome.peak_mispricing_shortfall = s.mispricing_shortfall
            # p_star_tag defaults to "cardinal" for step doubles that predate
            # the dual guard (e.g. test fixtures) — never invented here.
            outcome.peak_mispricing_shortfall_tag = getattr(s, "p_star_tag", "cardinal")

        if outcome.rationing_onset is None and s.physical_rationing > tol:
            window = steps[i : i + sustained_days]
            if len(window) == sustained_days and all(w.physical_rationing > tol for w in window):
                outcome.rationing_onset = s.t
                outcome.onset_regime = classify_regime(s.R_available, R_max)

    return outcome
