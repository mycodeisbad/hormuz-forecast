"""US commercial crude balance (specs/06-us-crisis2-architecture.md §2 Module
1a) and the crude-export channel (Module 1c) — build adjudicated 2026-07-24.

SCOPE: CRUDE ONLY. Products (gasoline/distillate) are out of scope for this
balance ledger — see specs/06 §7 disclosed gap: product-level export-pull
tightness (record crack spreads) is unmodeled here.

DESIGN, per the 2026-07-24 adjudication:

- **Identity form** (replaces the original build-1b draft equation):
      production + transfers + imports - exports + adjustment
          = refinery_inputs + delta_C + delta_SPR
  equivalently:
      C(t+1) = C(t) + production + transfers + imports - exports - refinery_inputs
                - delta_SPR_supply + adjustment
  where `delta_SPR_supply` = SPR(t+1) - SPR(t) (a level change, negative
  during a draw), so "-delta_SPR_supply" adds the FULL magnitude of any SPR
  draw to commercial supply. This consumes src/spr.py's (Module 1a)
  `SPRStepState.realized_draw` directly and IN FULL — the M1a interface is
  UNCHANGED; the fractional `spr_to_commercial_transfer_frac` design from the
  original build-1b draft is tombstoned (params.yaml, specs/06 §7).

  **`transfers` (transfers to crude oil supply, EIA WPSR Table 1) — ADDED
  2026-07-29 (WPSR grade-addendum-2 pass), a structural fix, not a
  refinement.** The original build-1b identity omitted this line entirely,
  which meant `eia_adjustment_term`'s DERIVED residual (solving the 5-term
  identity for whatever closes it) was silently absorbing BOTH the real
  published EIA "Adjustment" line (Table 1, line 16) and this separate
  transfers line — two distinct, both-published quantities blended into
  one unexplained number. Discovered when a full week (2026-07-24) with
  every EIA Table 1 line independently available failed to close under the
  5-term identity by exactly the omitted transfers amount. `adjustment` is
  now a SOURCED param (params.yaml `eia_adjustment_term`), not a solved
  residual — see that param's own rationale for the re-tiering.

- **Crude exports are EXOGENOUS OBSERVED, not a signal-driven channel.** The
  original Module 1c design proposed a price-responsive
  `crude_exports(t) = baseline + coefficient * signal(t)` form, backed out
  from the Jan->Apr 2026 episode. The M1b calibration build found this
  CONTRADICTED by Jul-2026 data: exports FELL even as the global
  price-pressure signal stayed elevated (diagnosis: domestic refiners at
  record utilization/crack spreads outbid exporters for the marginal
  barrel — the crisis-driven pull rerouted into products, out of this
  crude-only ledger's scope). Exports here are a simple persistence
  forecast from the most recent two observed weekly levels
  (`us_crude_exports_weekly` / `_prior`) — see specs/06 §7.

- **Module 0 interface (`GlobalSignal`) — WIRED 2026-07-24 (M0b).**
  `global_signal_from_steps` builds the real daily `GlobalSignal` series from
  a live crisis-2.0 `run_simulation` result (specs/06 §8 build order step 4);
  `tests/test_us_balance.py`'s fixture-driven contract test stays as the
  fast-path shape/API check, and a companion integration test now runs it
  against actual Module 0 output. Exports remain exogenous-observed, not
  signal-driven (per above) — the wiring exists for whenever a future
  channel needs the live signal, not because export-pull consumes it yet.
"""

from __future__ import annotations

import datetime
from dataclasses import dataclass


@dataclass
class GlobalSignal:
    """Module 0's daily global-signal output, as it will eventually be
    consumed by the US block (specs/06 §2 "Module 1 output contract").
    Fixture-driven only in this build — wiring to the live engine lands with
    the Module 0 re-init build step (specs/06 §8)."""

    t: int
    G_resid: float  # global residual gap, mb/d
    price_pressure: float  # (P_mkt(t) - P0) / P0, dimensionless


def global_signal_from_steps(steps: list, P0: float) -> list[GlobalSignal]:
    """Module 0 -> Module 1 signal contract, WIRED to a real crisis-2.0 run
    (M0b, 2026-07-24, specs/06 §2 Module 0 output contract). Takes any
    StepState-like sequence (duck-typed on `.t`, `.G`, `.P_mkt` — matches
    src.buffer.StepState without importing src.model, avoiding a
    model<->us_balance import cycle) and P0 (the run's own reference price)
    and derives the two-field GlobalSignal series:
      - G_resid: src.buffer.StepState.G (R4's post-price-destruction gap)
      - price_pressure: (P_mkt(t) - P0) / P0, dimensionless

    This is the ONLY place price_pressure is derived from P_mkt — Module 1
    itself never reads P_mkt directly, per specs/06 §2's "Module 1 consumes
    this as an exogenous price/pressure signal" contract.
    """
    return [
        GlobalSignal(t=int(s.t), G_resid=s.G, price_pressure=(s.P_mkt - P0) / P0)
        for s in steps
    ]


@dataclass
class USBalanceStepState:
    """One day's US commercial crude balance state."""

    t: int
    C: float  # end-of-day commercial crude level, Mbbl
    production: float  # mb/d
    transfers: float  # mb/d — transfers to crude oil supply (EIA WPSR Table 1), added 2026-07-29
    imports: float  # mb/d
    exports: float  # mb/d
    refinery_inputs: float  # mb/d
    delta_spr_supply: float  # M1a realized SPR draw entering supply this day, mb/d (>= 0)
    adjustment: float  # mb/d


def run_us_balance(
    T_cal: int,
    dt: float,
    C_0: float,
    *,
    production_mbd: float,
    imports_mbd: float,
    exports_mbd: float,
    refinery_inputs_mbd: float,
    adjustment_mbd: float,
    transfers_mbd: float = 0.0,
    spr_realized_draws_mbd: list[float] | None = None,
) -> list[USBalanceStepState]:
    """Daily crude-balance ledger for T_cal+1 days (t=0..T_cal, matching
    src/model.py's `for day in range(T_cal + 1)` convention).

    `transfers_mbd` (transfers to crude oil supply, EIA WPSR Table 1) is a
    genuine supply-side flow, additive like `production`/`imports` — added
    2026-07-29 after a full week's Table 1 data revealed the original
    5-term identity was silently short by exactly this omitted line (see
    module docstring). Defaults to 0.0 for callers that predate this fix or
    do not have a sourced transfers figure.

    `spr_realized_draws_mbd[t]`, if given, is the M1a ledger's realized SPR
    draw (mb/d) on day t (src/spr.py's `SPRStepState.realized_draw`) — this
    enters commercial supply IN FULL, per the adjudicated identity form.
    None => no SPR flow (0.0 every day).
    """
    steps: list[USBalanceStepState] = []
    C = C_0
    for day in range(T_cal + 1):
        spr_draw = (
            spr_realized_draws_mbd[day] if spr_realized_draws_mbd is not None else 0.0
        )
        net_rate = (
            production_mbd + transfers_mbd + imports_mbd - exports_mbd - refinery_inputs_mbd
            + spr_draw + adjustment_mbd
        )
        C = max(C + net_rate * dt, 0.0)
        steps.append(
            USBalanceStepState(
                t=day,
                C=C,
                production=production_mbd,
                transfers=transfers_mbd,
                imports=imports_mbd,
                exports=exports_mbd,
                refinery_inputs=refinery_inputs_mbd,
                delta_spr_supply=spr_draw,
                adjustment=adjustment_mbd,
            )
        )
    return steps


# --- Identity versioning (2026-07-30) ---
#
# The crude-balance identity has been used in two forms. Both are kept
# CALLABLE under explicit version names so a registration generated under
# either form stays reproducible by version, not just by param — params
# move (that's expected, specs/06 §6); the ARITHMETIC a given registration
# used must not silently move out from under it.
#
# v1 (SUPERSEDED-BUT-PRESERVED, 2026-07-24 adjudication): five-term identity,
#   production + imports - exports + adjustment = refinery_inputs + delta_C + delta_spr
#   No transfers term. This is the EXACT form that generated
#   predictions/2026-07-28-wpsr-registration.md (commit f19a91c) and its
#   amendment predictions/2026-07-26-wpsr-registration-amendment.md (commit
#   b2087a4), both for week ending 2026-07-24.
#
# v2 (CURRENT, 2026-07-29 WPSR grade-addendum-2 fix): six-term identity,
#   adding `transfers` (transfers to crude oil supply, EIA WPSR Table 1) as
#   its own additive term — see module docstring for why (v1 silently
#   blended transfers into the "adjustment" residual). Every registration
#   from week ending 2026-07-24's grading onward uses v2.
IDENTITY_VERSION_CURRENT = "v2"


def weekly_balance_identity_residual_v2(
    production_mbd: float,
    imports_mbd: float,
    exports_mbd: float,
    refinery_inputs_mbd: float,
    delta_C_mbbl: float,
    delta_spr_mbbl: float,
    days: float = 7.0,
    transfers_mbd: float = 0.0,
) -> float:
    """CURRENT identity version (v2). Solve the weekly crude-balance
    identity for the residual term that closes it:

        production + transfers + imports - exports + residual
            = refinery_inputs + delta_C/days + delta_spr/days   (as mb/d rates)

    `delta_C_mbbl` and `delta_spr_mbbl` are LEVEL CHANGES over the week
    (new level - old level; `delta_spr_mbbl` is negative during an SPR
    draw) — the same convention src/spr.py uses for its own level state.

    `transfers_mbd` defaults to 0.0 (the v1 behavior — see
    `weekly_balance_identity_residual_v1`): when the transfers line isn't
    independently known, the returned residual is a BLENDED figure — EIA's
    own published "Adjustment" line PLUS transfers, not adjustment alone
    (this is exactly what went unnoticed for the week-ending-2026-07-10
    calibration anchor, still undecomposed as of this fix — see
    params.yaml eia_adjustment_derived_jul10_mbd). When a real
    `transfers_mbd` figure IS supplied (weeks ending 2026-07-17 and
    2026-07-24), this function returns the TRUE adjustment residual net of
    the known transfers flow — which should now equal EIA's own published
    Adjustment line almost exactly, since that line is independently
    sourced (params.yaml eia_adjustment_term), turning this from a solve
    into a verification.
    """
    net_flow_mbbl = (production_mbd + transfers_mbd + imports_mbd - exports_mbd - refinery_inputs_mbd) * days
    adjustment_mbbl = delta_C_mbbl + delta_spr_mbbl - net_flow_mbbl
    return adjustment_mbbl / days


def weekly_balance_identity_residual_v1(
    production_mbd: float,
    imports_mbd: float,
    exports_mbd: float,
    refinery_inputs_mbd: float,
    delta_C_mbbl: float,
    delta_spr_mbbl: float,
    days: float = 7.0,
) -> float:
    """SUPERSEDED-BUT-PRESERVED (2026-07-29, WPSR grade-addendum-2 pass).
    The ORIGINAL five-term identity — no transfers term at all — that
    generated predictions/2026-07-28-wpsr-registration.md (commit
    `f19a91c`, registered 2026-07-25) and its amendment
    predictions/2026-07-26-wpsr-registration-amendment.md (commit
    `b2087a4`, registered 2026-07-26), both for week ending 2026-07-24.

    Kept callable, not deleted: a registration that declares
    `identity_version: v1` in its machine-readable header (specs/06 §5)
    must stay reproducible by the code, not just describable in prose. Do
    NOT use this for any new registration — see `IDENTITY_VERSION_CURRENT`
    and `weekly_balance_identity_residual_v2` for the current form.
    """
    return weekly_balance_identity_residual_v2(
        production_mbd, imports_mbd, exports_mbd, refinery_inputs_mbd,
        delta_C_mbbl, delta_spr_mbbl, days=days, transfers_mbd=0.0,
    )


# Backward-compatible name: every existing call site (src/model.py,
# tests/test_us_balance.py) uses this name to mean "the current version" —
# kept as a plain alias rather than rewriting every call site to spell out
# `_v2`, since spelling out the version only matters where a registration's
# DECLARED version must be pinned (weekly_registration_rows below, and the
# reproduction test), not at every ordinary call site.
weekly_balance_identity_residual = weekly_balance_identity_residual_v2


def wpsr_week_ending(d: datetime.date) -> datetime.date:
    """The WPSR reporting week (Saturday-Friday, per EIA convention) that
    date `d` falls into, returned as that week's ending Friday. A Saturday
    (or any non-Friday day) lands in the NEXT Friday, not the preceding one —
    e.g. a draw on Saturday belongs to the FOLLOWING week's report."""
    FRIDAY = 4  # datetime.date.weekday(): Monday=0 .. Sunday=6
    days_ahead = (FRIDAY - d.weekday()) % 7
    return d + datetime.timedelta(days=days_ahead)


@dataclass
class WPSRWeekRow:
    """One machine-readable registration row (specs/06 §5 registration
    protocol)."""

    week_ending: datetime.date
    metric: str
    central: float
    band: tuple[float, float]
    conditioning_scenario: str


def weekly_registration_rows(
    week_ending: datetime.date,
    *,
    production: tuple[float, float, float],
    imports: tuple[float, float, float],
    exports: tuple[float, float, float],
    refinery_inputs: tuple[float, float, float],
    adjustment: tuple[float, float, float],
    spr_draw_central_mbbl: float,
    spr_scenario: str,
    days: float = 7.0,
    transfers: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> list[WPSRWeekRow]:
    """Build the three registration rows for one WPSR week (specs/06 §5):

    1. commercial_crude_delta_mbbl — GRADEABLE model prediction (registered
       pre-release, graded against WCESTUS1 post-release).
    2. spr_delta_mbbl — SCENARIO-CONDITIONING INPUT, never graded as a model
       output (specs/06 §1b/§6) — tagged with the M1a scenario that produced
       spr_draw_central_mbbl.
    3. total_us_crude_delta_mbbl — commercial + SPR, the contamination-robust
       grading metric (specs/06 §1a/§5): identical to the real EIA identity
       WCRSTUS1 = WCESTUS1 + WCSSTUS1, so total delta = commercial delta +
       SPR delta ALWAYS, by construction — insulated from SPR-transfer
       contamination the way a commercial-only grade is not (the C10
       lesson).

    `transfers` (transfers to crude oil supply, EIA WPSR Table 1) defaults
    to (0.0, 0.0, 0.0) for callers that predate the 2026-07-29 identity fix
    (src/us_balance.py module docstring) — a real, sourced figure should be
    passed for any week where one exists (params.yaml
    us_crude_transfers_to_supply_weekly).

    Each `(central, lo, hi)` tuple is a param's own (value, band_lo,
    band_hi) — bands are propagated via interval arithmetic: an ADDED term's
    own [lo, hi] maps directly; a SUBTRACTED term's hi edge pulls the
    OUTPUT's low edge (and vice versa).
    """
    prod_c, prod_lo, prod_hi = production
    imp_c, imp_lo, imp_hi = imports
    exp_c, exp_lo, exp_hi = exports
    ref_c, ref_lo, ref_hi = refinery_inputs
    adj_c, adj_lo, adj_hi = adjustment
    tr_c, tr_lo, tr_hi = transfers

    central_rate = prod_c + tr_c + imp_c - exp_c - ref_c + adj_c
    lo_rate = prod_lo + tr_lo + imp_lo - exp_hi - ref_hi + adj_lo
    hi_rate = prod_hi + tr_hi + imp_hi - exp_lo - ref_lo + adj_hi

    commercial_central = central_rate * days + spr_draw_central_mbbl
    commercial_lo = lo_rate * days + spr_draw_central_mbbl
    commercial_hi = hi_rate * days + spr_draw_central_mbbl

    spr_delta_central = -spr_draw_central_mbbl  # level change: draw => negative

    total_central = commercial_central + spr_delta_central
    total_lo = commercial_lo + spr_delta_central
    total_hi = commercial_hi + spr_delta_central

    return [
        WPSRWeekRow(
            week_ending=week_ending,
            metric="commercial_crude_delta_mbbl",
            central=commercial_central,
            band=(commercial_lo, commercial_hi),
            conditioning_scenario="none (GRADEABLE model prediction, specs/06 §5)",
        ),
        WPSRWeekRow(
            week_ending=week_ending,
            metric="spr_delta_mbbl",
            central=spr_delta_central,
            band=(spr_delta_central, spr_delta_central),
            conditioning_scenario=f"{spr_scenario} (SCENARIO-CONDITIONING INPUT, never graded — specs/06 §1b/§6)",
        ),
        WPSRWeekRow(
            week_ending=week_ending,
            metric="total_us_crude_delta_mbbl",
            central=total_central,
            band=(total_lo, total_hi),
            conditioning_scenario=f"{spr_scenario} (contamination-robust grading metric, specs/06 §1a/§5)",
        ),
    ]
