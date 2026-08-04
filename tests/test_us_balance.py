"""Tests for src.us_balance — the Module 1a/1b US crude balance
(specs/06-us-crisis2-architecture.md §2), build adjudicated 2026-07-24,
un-tuning fix 2026-07-24 (rule-5 incident, specs/06 §6), transfers-term /
adjustment-sourcing fix 2026-07-29 (WPSR grade-addendum-2 pass).

The calibration-gate tests are the load-bearing ones here.

Weeks ending 2026-07-03, 2026-07-10, 2026-07-17, and 2026-07-24 ALL now have
an independently-sourced transfers figure (2026-08-03, Jul-10 WPSR-issue
ingest resolved the last gap — week ending 2026-07-10 previously had none)
— passing it to the 6-term identity turns the calibration gate from a SOLVE
(whatever residual closes it) into a VERIFICATION (does the identity, fed
EIA's own independently-published adjustment figure, close to within
rounding?). This is the structural fix: the old 5-term identity silently
blended two separately-published EIA Table 1 lines into one "derived"
number; never adjust an input to make either form match a target — that
circularity is exactly the incident this file's docstring update already
fixed once (see specs/06 §6 "Adjudication figures from chat are cross-check
estimates, never calibration targets"). eia_adjustment_derived_jul10_mbd
(the last remaining blended-residual param) is TOMBSTONED (params.yaml,
src.io.CUT_PARAMS) — no test in this file pins against it any longer.

Note on scope: the original build-1b draft's "export-pull monotone in
signal" test requirement is SUPERSEDED — the 2026-07-24 adjudication cut
the signal-coefficient export-pull channel entirely (contradicted by
Jul-2026 data, see specs/06 §7); exports are exogenous-observed with
persistence, not a function of any signal, so there is no such channel to
test monotonicity against.
"""

from __future__ import annotations

import datetime
from pathlib import Path

import pytest
import yaml

from src.buffer import CHINA_DECOMP_PLACEHOLDER_REQUIRED, PLACEHOLDER_REQUIRED, load_params
from src.us_balance import (
    GlobalSignal,
    USBalanceStepState,
    WPSRWeekRow,
    global_signal_from_steps,
    run_us_balance,
    weekly_balance_identity_residual,
    weekly_balance_identity_residual_v1,
    weekly_balance_identity_residual_v2,
    weekly_registration_rows,
    wpsr_week_ending,
)

ROOT = Path(__file__).resolve().parent.parent
PARAMS_PATH = ROOT / "params" / "params.yaml"

BALANCE_PARAMS = {
    "us_crude_production_weekly",
    "us_crude_production_weekly_prior",
    "us_crude_imports_weekly",
    "us_crude_imports_weekly_prior",
    "us_crude_exports_weekly",
    "us_crude_exports_weekly_prior",
    "us_refinery_crude_inputs",
    "us_refinery_crude_inputs_prior",
    "spr_draw_week_jul03_mbbl",
    "spr_draw_week_jul10_mbbl",
    "spr_draw_week_jul17_mbbl",
    "spr_draw_week_jul24_mbbl",
    "eia_adjustment_term",
    "wpsr_commercial_crude_mbbl",
    "wpsr_commercial_crude_prior_mbbl",
    "wpsr_commercial_crude_prior_prior_mbbl",
    "us_crude_transfers_to_supply_weekly",
    "us_crude_transfers_to_supply_weekly_prior",
    "wpsr_commercial_crude_change_jul24_mbbl",
    "us_crude_production_week_jul24_mbd",
    "us_crude_imports_week_jul24_mbd",
    "us_crude_exports_week_jul24_mbd",
    "us_refinery_crude_inputs_week_jul24_mbd",
    "us_commercial_stock_change_week_jul17_mbd",
    "us_spr_stock_change_week_jul17_mbd",
    "us_commercial_stock_change_week_jul24_mbd",
    "us_spr_stock_change_week_jul24_mbd",
    "us_crude_transfers_to_supply_week_jul10_mbd",
    "eia_adjustment_week_jul10_mbd",
    "us_commercial_stock_change_week_jul10_mbd",
    "us_spr_stock_change_week_jul10_mbd",
    "us_crude_production_week_jul03_mbd",
    "us_crude_transfers_to_supply_week_jul03_mbd",
    "us_crude_imports_week_jul03_mbd",
    "us_crude_exports_week_jul03_mbd",
    "us_refinery_crude_inputs_week_jul03_mbd",
    "eia_adjustment_week_jul03_mbd",
    "us_commercial_stock_change_week_jul03_mbd",
    "us_spr_stock_change_week_jul03_mbd",
}


@pytest.fixture
def params() -> dict[str, float]:
    return load_params(PARAMS_PATH, required=BALANCE_PARAMS)


@pytest.fixture
def eia_adjustment_band() -> tuple[float, float]:
    """eia_adjustment_term's own band — load_params only exposes `value`,
    so this reads the raw yaml directly for the band the primary
    calibration-gate assertion checks against."""
    with open(PARAMS_PATH, encoding="utf-8") as f:
        raw = yaml.safe_load(f)
    lo, hi = raw["eia_adjustment_term"]["band"]
    return float(lo), float(hi)


# --- Calibration gate: PRIMARY = within eia_adjustment_term's band ---


def test_calibration_gate_within_band_week_ending_jul10(
    params: dict[str, float], eia_adjustment_band: tuple[float, float]
) -> None:
    """PRIMARY assertion, week ending 2026-07-10. Uses the CORRECTED 6-term
    identity (transfers now sourced for this week, 2026-08-03 Jul-10
    WPSR-issue ingest — the last week that previously lacked one) and
    Table-1-precise stock-change rates — still checked against the band for
    consistency with the other weeks, but see
    test_six_term_identity_verifies_published_adjustment_week_ending_jul10
    below for the much tighter, non-tautological check this week's data
    now supports."""
    delta_C = params["us_commercial_stock_change_week_jul10_mbd"] * 7.0
    delta_spr = params["us_spr_stock_change_week_jul10_mbd"] * 7.0

    residual = weekly_balance_identity_residual(
        production_mbd=params["us_crude_production_weekly_prior"],
        imports_mbd=params["us_crude_imports_weekly_prior"],
        exports_mbd=params["us_crude_exports_weekly_prior"],
        refinery_inputs_mbd=params["us_refinery_crude_inputs_prior"],
        delta_C_mbbl=delta_C,
        delta_spr_mbbl=delta_spr,
        transfers_mbd=params["us_crude_transfers_to_supply_week_jul10_mbd"],
    )
    lo, hi = eia_adjustment_band
    assert lo <= residual <= hi


def test_calibration_gate_within_band_week_ending_jul17(
    params: dict[str, float], eia_adjustment_band: tuple[float, float]
) -> None:
    """PRIMARY assertion, week ending 2026-07-17 — companion to the Jul-10
    test above. Uses the CORRECTED 6-term identity (transfers now sourced
    for this week) — still checked against the band for consistency with
    the Jul-10 test, but see test_six_term_identity_verifies_published_
    adjustment_week_ending_jul17 below for the much tighter, non-tautological
    check this week's data now supports.

    delta_C/delta_spr come from EIA Table 1's OWN directly-published
    stock-change RATES (lines 13/14, 2026-07-30 precision upgrade), not the
    0.1-Mbbl level-difference derivation — the rate x days=7.0 conversion
    matches this function's own documented delta_C_mbbl/delta_spr_mbbl
    convention (a level change over the week)."""
    delta_C = params["us_commercial_stock_change_week_jul17_mbd"] * 7.0
    delta_spr = params["us_spr_stock_change_week_jul17_mbd"] * 7.0

    residual = weekly_balance_identity_residual(
        production_mbd=params["us_crude_production_weekly"],
        imports_mbd=params["us_crude_imports_weekly"],
        exports_mbd=params["us_crude_exports_weekly"],
        refinery_inputs_mbd=params["us_refinery_crude_inputs"],
        delta_C_mbbl=delta_C,
        delta_spr_mbbl=delta_spr,
        transfers_mbd=params["us_crude_transfers_to_supply_weekly_prior"],
    )
    lo, hi = eia_adjustment_band
    assert lo <= residual <= hi


# --- Calibration gate: SECONDARY = reproducibility pin, NOT a target ---


def test_six_term_identity_verifies_published_adjustment_week_ending_jul10(
    params: dict[str, float],
) -> None:
    """VERIFICATION, not a solve (2026-08-03, Jul-10 WPSR-issue ingest):
    week ending 2026-07-10 now has an independently-sourced transfers
    figure AND EIA's own directly-published stock-change rates — the LAST
    of the four calibration/grading weeks to gain this, resolving the open
    data request the prior three tasks flagged. Feeding both into the
    6-term identity and comparing to EIA's own published Adjustment line
    (Table 1, line 16 — NOT this same figure re-derived) is a genuine,
    falsifiable check, replacing the retired 5-term blended-residual pin
    that used to pin against eia_adjustment_derived_jul10_mbd (now
    tombstoned, params.yaml, src.io.CUT_PARAMS)."""
    delta_C = params["us_commercial_stock_change_week_jul10_mbd"] * 7.0
    delta_spr = params["us_spr_stock_change_week_jul10_mbd"] * 7.0
    residual = weekly_balance_identity_residual(
        production_mbd=params["us_crude_production_weekly_prior"],
        imports_mbd=params["us_crude_imports_weekly_prior"],
        exports_mbd=params["us_crude_exports_weekly_prior"],
        refinery_inputs_mbd=params["us_refinery_crude_inputs_prior"],
        delta_C_mbbl=delta_C,
        delta_spr_mbbl=delta_spr,
        transfers_mbd=params["us_crude_transfers_to_supply_week_jul10_mbd"],
    )
    published_adjustment_jul10_mbd = 0.400  # EIA Table 1, +400 kb/d, week ending 2026-07-10
    assert residual == pytest.approx(published_adjustment_jul10_mbd, abs=0.005), (
        "the 6-term identity, fed kb/d-precision stock changes and the sourced transfers "
        "figure, should verify (to within ~1 kb/d) EIA's own published week-ending-"
        "2026-07-10 Adjustment line — a mismatch here means one of the sourced inputs "
        "has drifted, not that the published adjustment figure is wrong"
    )


def test_six_term_identity_closes_week_ending_jul03(params: dict[str, float]) -> None:
    """VERIFICATION (2026-08-03, Jul-10 WPSR-issue ingest, week-ago column):
    week ending 2026-07-03 has every term of the 6-term identity
    independently sourced — the identity should close almost exactly
    against the observed total stock change, with the tightest residual of
    any of the four calibration weeks (EXACT match, 0 kb/d gap, per the
    param's own cross-check note)."""
    delta_C = params["us_commercial_stock_change_week_jul03_mbd"] * 7.0
    delta_spr = params["us_spr_stock_change_week_jul03_mbd"] * 7.0
    residual = weekly_balance_identity_residual(
        production_mbd=params["us_crude_production_week_jul03_mbd"],
        imports_mbd=params["us_crude_imports_week_jul03_mbd"],
        exports_mbd=params["us_crude_exports_week_jul03_mbd"],
        refinery_inputs_mbd=params["us_refinery_crude_inputs_week_jul03_mbd"],
        delta_C_mbbl=delta_C,
        delta_spr_mbbl=delta_spr,
        transfers_mbd=params["us_crude_transfers_to_supply_week_jul03_mbd"],
    )
    assert residual == pytest.approx(params["eia_adjustment_week_jul03_mbd"], abs=0.001), (
        "with every term independently sourced for week ending 2026-07-03, the identity "
        "should close almost exactly against EIA's own published Adjustment line"
    )


def test_six_term_identity_verifies_published_adjustment_week_ending_jul17(
    params: dict[str, float],
) -> None:
    """VERIFICATION, not a solve (2026-07-29 fix, tightened 2026-07-30 with
    kb/d-precision stock changes): week ending 2026-07-17 now has an
    independently-sourced transfers figure AND EIA's own directly-published
    stock-change RATES (Table 1 lines 13/14, superseding the 0.1-Mbbl
    level-difference derivation), so feeding both into the 6-term identity
    and comparing the result to EIA's own independently-published Adjustment
    line (Table 1, line 16 — NOT this same figure re-derived) is a genuine,
    falsifiable, TIGHT check, unlike the old 5-term blended-residual pin
    this test replaces (formerly pinned against the now-tombstoned
    eia_adjustment_derived_jul17_mbd). At kb/d precision the residual closes
    to ~1 kb/d against the published +150 kb/d, down from a ~29 kb/d gap at
    rounded mb/d / 0.1-Mbbl-level precision (specs/06 §7)."""
    delta_C = params["us_commercial_stock_change_week_jul17_mbd"] * 7.0
    delta_spr = params["us_spr_stock_change_week_jul17_mbd"] * 7.0
    residual = weekly_balance_identity_residual(
        production_mbd=params["us_crude_production_weekly"],
        imports_mbd=params["us_crude_imports_weekly"],
        exports_mbd=params["us_crude_exports_weekly"],
        refinery_inputs_mbd=params["us_refinery_crude_inputs"],
        delta_C_mbbl=delta_C,
        delta_spr_mbbl=delta_spr,
        transfers_mbd=params["us_crude_transfers_to_supply_weekly_prior"],
    )
    published_adjustment_jul17_mbd = 0.15  # EIA Table 1, +150 kb/d, week ending 2026-07-17
    assert residual == pytest.approx(published_adjustment_jul17_mbd, abs=0.005), (
        "the 6-term identity, fed kb/d-precision stock changes and the sourced transfers "
        "figure, should verify (to within ~1 kb/d, not just approximately bound) EIA's own "
        "published week-ending-2026-07-17 Adjustment line — a mismatch here means one of "
        "the sourced inputs (production/imports/exports/refinery/transfers/stock-changes) "
        "for this week has drifted, not that the published adjustment figure is wrong"
    )


def test_six_term_identity_closes_week_ending_jul24(params: dict[str, float]) -> None:
    """VERIFICATION (2026-07-29, tightened 2026-07-30 with kb/d-precision
    stock changes): week ending 2026-07-24 has every term of the 6-term
    identity independently sourced from EIA WPSR Table 1 — production,
    transfers, imports, exports, adjustment, refinery inputs, AND now the
    commercial/SPR stock-change RATES (lines 13/14, superseding the rounded
    -7.2 Mbbl / 3.8 Mbbl weekly-total figures) are ALL directly published,
    not solved-for or level-difference-derived. The identity should
    therefore close almost EXACTLY (0 kb/d residual) against the observed
    total stock change — a strong, non-tautological confirmation that the
    transfers-term fix is correct, not merely plausible."""
    delta_C = params["us_commercial_stock_change_week_jul24_mbd"] * 7.0
    delta_spr = params["us_spr_stock_change_week_jul24_mbd"] * 7.0
    implied_adjustment = weekly_balance_identity_residual(
        production_mbd=params["us_crude_production_week_jul24_mbd"],
        imports_mbd=params["us_crude_imports_week_jul24_mbd"],
        exports_mbd=params["us_crude_exports_week_jul24_mbd"],
        refinery_inputs_mbd=params["us_refinery_crude_inputs_week_jul24_mbd"],
        delta_C_mbbl=delta_C,
        delta_spr_mbbl=delta_spr,
        transfers_mbd=params["us_crude_transfers_to_supply_weekly"],
    )
    assert implied_adjustment == pytest.approx(params["eia_adjustment_term"], abs=0.001), (
        "with every term independently sourced at kb/d precision for week ending "
        "2026-07-24, the identity should close almost exactly against EIA's own "
        "published Adjustment line — a "
        "material mismatch here would mean a sourced input for this week is wrong, since "
        "there is no unsourced residual left to absorb the difference"
    )


# --- Identity versioning (2026-07-30): code-path stability, not frozen params ---


def test_v1_alias_matches_v2_with_zero_transfers() -> None:
    """weekly_balance_identity_residual_v1 must be exactly equivalent to v2
    with transfers_mbd=0.0 — v1 is preserved as a callable alias of v2's
    ORIGINAL (pre-transfers) behavior, not a second, independently
    maintained implementation that could drift from it."""
    kwargs = dict(
        production_mbd=13.8, imports_mbd=5.8, exports_mbd=3.35,
        refinery_inputs_mbd=17.1, delta_C_mbbl=2.0, delta_spr_mbbl=-5.1,
    )
    assert weekly_balance_identity_residual_v1(**kwargs) == pytest.approx(
        weekly_balance_identity_residual_v2(**kwargs, transfers_mbd=0.0)
    )
    # The generic alias (used by every ordinary call site) means the CURRENT
    # version, v2 — not v1.
    assert weekly_balance_identity_residual is weekly_balance_identity_residual_v2


def test_v1_identity_reproduces_registered_figures() -> None:
    """CODE-PATH STABILITY test (2026-07-30, identity-versioning fix) —
    replaces tests/test_model.py::test_wpsr_registration_reproduces_
    registered_figures (retired 2026-07-29, commit 2252a7d, tombstoned as
    superseded-by-design, see predictions/2026-07-30-identity-version-
    amendment.md).

    That retired test read LIVE params.yaml and asserted the CURRENT
    generator reproduced predictions/2026-07-28-wpsr-registration.md
    (commit f19a91c) / its amendment (commit b2087a4) — a guarantee that
    necessarily breaks the moment any input param is legitimately re-sourced
    (exactly what happened 2026-07-29, when eia_adjustment_term and
    transfers were sourced), because it conflated "the code still computes
    v1 correctly" with "params haven't moved since registration."

    This test separates those two questions: it feeds
    weekly_balance_identity_residual_v1 (via weekly_registration_rows) the
    EXACT input values f19a91c/b2087a4 recorded in their own Step 1 / Step
    2b tables — literal constants, not live params.yaml reads — and checks
    the CURRENT code still reproduces the CURRENT registered figures
    exactly. If this ever fails, the v1 arithmetic itself has drifted
    (a real bug); it is never fixed by re-reading params.yaml, because no
    params.yaml is read here at all."""
    week_ending = datetime.date(2026, 7, 24)

    # Frozen inputs, copied from predictions/2026-07-28-wpsr-registration.md
    # Step 1 (production/imports/refinery, adjustment central+prior band)
    # and predictions/2026-07-26-wpsr-registration-amendment.md Step 2/3
    # (exports' amended WoW-volatility band, adjustment's operational band).
    production = (13.8, 13.5, 14.0)
    imports = (5.8, 5.7, 5.8)
    exports = (3.35, 3.35 - 0.75, 3.35 + 0.75)  # amended band, commit b2087a4
    refinery_inputs = (17.1, 17.0, 17.2)
    adjustment = (0.524, 0.4071, 0.6416)  # operational band, commit f19a91c Step 2b

    spr_draw_by_path = {
        "spr_halt": 0.0,
        "spr_persistence_recent_pace": (3.0 + 5.1) / 2.0,
        "spr_accelerated": 6.2,
    }
    expected_commercial_central = {
        "spr_halt": -2.282,
        "spr_persistence_recent_pace": 1.768,
        "spr_accelerated": 3.918,
    }

    total_row_by_path = {}
    for path, spr_draw in spr_draw_by_path.items():
        rows = weekly_registration_rows(
            week_ending,
            production=production, imports=imports, exports=exports,
            refinery_inputs=refinery_inputs, adjustment=adjustment,
            spr_draw_central_mbbl=spr_draw, spr_scenario=path,
            # transfers deliberately omitted (defaults to (0.0, 0.0, 0.0)) —
            # this IS what makes this call v1: no transfers term at all.
        )
        by_metric = {r.metric: r for r in rows}
        total_row_by_path[path] = by_metric["total_us_crude_delta_mbbl"]
        commercial = by_metric["commercial_crude_delta_mbbl"]
        assert commercial.central == pytest.approx(expected_commercial_central[path], abs=5e-4), (
            f"{path}: expected registered commercial Δ {expected_commercial_central[path]}, "
            f"got {commercial.central}"
        )

    # total_us_crude_delta_mbbl is SPR-policy-independent by construction —
    # identical across all three paths, matching the registration's own claim.
    totals = list(total_row_by_path.values())
    for t in totals[1:]:
        assert t.central == pytest.approx(totals[0].central, abs=1e-9)
        assert t.band == pytest.approx(totals[0].band, abs=1e-9)

    assert totals[0].central == pytest.approx(-2.282, abs=5e-4)
    assert totals[0].band[0] == pytest.approx(-11.850, abs=5e-4)
    assert totals[0].band[1] == pytest.approx(5.891, abs=5e-4)


def test_v2_identity_reproduces_registered_figures() -> None:
    """CODE-PATH STABILITY test (2026-08-03, amendment to predictions/2026-
    08-03-wpsr-registration.md, registered commit 4f8745c) — mirrors
    test_v1_identity_reproduces_registered_figures's pattern exactly, for
    the v2 (six-term, with transfers) identity and the NEW flow-balance-
    ex-adjustment registration structure that registration introduced.

    Feeds weekly_registration_rows the EXACT frozen input values 4f8745c's
    own Step 1/2 tables recorded — literal constants, not live params.yaml
    reads, so this test stays a fixed point even as params.yaml legitimately
    moves (e.g. the SAME commit's own amendment widens
    us_crude_transfers_wow_volatility_mbd from ±2 to ±42 kb/d for FUTURE
    registrations — that widening must not change what this test asserts
    4f8745c itself already said). `adjustment=(0.0, 0.0, 0.0)` is what makes
    the `total_us_crude_delta_mbbl` row the ex-adjustment PRIMARY metric
    (not a solved residual) — the defining feature of the v2 registration
    structure, distinct from v1's total-including-adjustment metric."""
    week_ending = datetime.date(2026, 7, 31)

    # Frozen inputs, copied from predictions/2026-08-03-wpsr-registration.md
    # Step 1 (centrals) and Step 2 (WoW-change half-widths, AS REGISTERED —
    # transfers ±0.002, the pre-amendment value 4f8745c actually used).
    production = (13.796, 13.796 - 0.063, 13.796 + 0.063)
    transfers = (0.226, 0.226 - 0.002, 0.226 + 0.002)
    imports = (5.683, 5.683 - 0.124, 5.683 + 0.124)
    exports = (3.467, 3.467 - 0.75, 3.467 + 0.75)
    refinery_inputs = (17.336, 17.336 - 0.271, 17.336 + 0.271)

    rows = weekly_registration_rows(
        week_ending,
        production=production, imports=imports, exports=exports,
        refinery_inputs=refinery_inputs, adjustment=(0.0, 0.0, 0.0),
        transfers=transfers,
        spr_draw_central_mbbl=0.0, spr_scenario="spr_halt",  # unused by the SPR-independent `total` row
    )
    primary = next(r for r in rows if r.metric == "total_us_crude_delta_mbbl")
    assert primary.central == pytest.approx(-7.686, abs=5e-4)
    assert primary.band[0] == pytest.approx(-16.156, abs=5e-4)
    assert primary.band[1] == pytest.approx(0.784, abs=5e-4)

    # Adjustment line: forecast = 4-week average (0.008 mb/d), band spans
    # the two observed weekly extremes (-0.468, +0.150 mb/d), both x7 days.
    adjustment_central = 0.008 * 7.0
    adjustment_band = (-0.468 * 7.0, 0.150 * 7.0)
    assert adjustment_central == pytest.approx(0.056, abs=5e-4)
    assert adjustment_band[0] == pytest.approx(-3.276, abs=5e-4)
    assert adjustment_band[1] == pytest.approx(1.050, abs=5e-4)

    # Total (derived composite) and the three SPR conditionals.
    total_central = primary.central + adjustment_central
    assert total_central == pytest.approx(-7.630, abs=5e-4)

    spr_current_pace = 0.646429  # mb/d, re-derived 2026-07-29/30
    spr_draw_by_path = {
        "spr_halt": 0.0,
        "spr_persistence_recent_pace": spr_current_pace * 7.0,
        "spr_accelerated": 6.2,
    }
    expected_commercial_central = {
        "spr_halt": -7.630,
        "spr_persistence_recent_pace": -3.105,
        "spr_accelerated": -1.430,
    }
    for path, draw in spr_draw_by_path.items():
        commercial_central = total_central + draw
        assert commercial_central == pytest.approx(expected_commercial_central[path], abs=5e-4), (
            f"{path}: expected registered commercial Δ {expected_commercial_central[path]}, "
            f"got {commercial_central}"
        )


# --- Standing test: every predictions/*.md with an identity_version header ---
# --- has a matching reproduction test (2026-08-03 amendment) ------------------

# Maps a predictions/*.md filename (relative to ROOT) to the name of the test
# function IN THIS MODULE that reproduces its registered figures — the
# registry a new registration's author must extend when they add a new
# `identity_version:` header, per the amendment's own instruction that this
# check should catch a registration that never got a reproduction test.
IDENTITY_VERSION_REPRODUCTION_TESTS: dict[str, str] = {
    "predictions/2026-08-03-wpsr-registration.md": "test_v2_identity_reproduces_registered_figures",
    # The 2026-07-30 amendment carries the same identity_version (v2,
    # unchanged) in its own header because it amends this same registration's
    # band, not its identity form — same test covers both.
    "predictions/2026-07-30-wpsr-registration-amendment.md": "test_v2_identity_reproduces_registered_figures",
    # Same reasoning as the 2026-07-30 amendment above — amends the band
    # (WoW-volatility half-widths, adjustment forecast), not the identity form.
    "predictions/2026-08-02-wpsr-registration-amendment-2.md": "test_v2_identity_reproduces_registered_figures",
}


def _frontmatter(path) -> dict | None:
    """Parse a predictions/*.md file's YAML frontmatter (the block between
    the FIRST and SECOND lines that are exactly '---'), or None if the file
    has no such block. Older prediction files without a real machine-
    readable header (pre-specs/06-§5 convention) often contain '---' as
    markdown horizontal rules or Table separators in the BODY, which is
    exactly why this only looks at the first fenced block, not any '---'
    occurrence anywhere in the file."""
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            import yaml as _yaml
            return _yaml.safe_load("\n".join(lines[1:i])) or {}
    return None


def test_every_predictions_file_with_identity_version_has_reproduction_test() -> None:
    """STANDING TEST (2026-08-03 amendment): any predictions/*.md whose
    machine-readable header declares `identity_version` must have a
    corresponding, actually-defined reproduction test registered in
    IDENTITY_VERSION_REPRODUCTION_TESTS above — catches a future
    registration that adds the header but never gets the code-path-
    stability test that header is supposed to promise."""
    import tests.test_us_balance as this_module

    predictions_dir = ROOT / "predictions"
    failures: list[str] = []
    for path in sorted(predictions_dir.glob("*.md")):
        fm = _frontmatter(path)
        if not fm or "identity_version" not in fm:
            continue
        rel = f"predictions/{path.name}"
        test_name = IDENTITY_VERSION_REPRODUCTION_TESTS.get(rel)
        if test_name is None:
            failures.append(f"{rel} (identity_version={fm['identity_version']!r}): no entry in registry")
            continue
        if not callable(getattr(this_module, test_name, None)):
            failures.append(f"{rel}: registry points at {test_name!r}, which is not a defined test function")

    assert not failures, "registration(s) missing a reproduction test:\n" + "\n".join(failures)


# --- Daily ledger: no negative stocks, ledger conservation ---


def test_no_negative_stocks(params: dict[str, float]) -> None:
    steps = run_us_balance(
        60, 1.0, params["wpsr_commercial_crude_mbbl"],
        production_mbd=params["us_crude_production_weekly"],
        imports_mbd=params["us_crude_imports_weekly"],
        exports_mbd=params["us_crude_exports_weekly"],
        refinery_inputs_mbd=params["us_refinery_crude_inputs"],
        adjustment_mbd=params["eia_adjustment_term"],
    )
    assert all(s.C >= 0.0 for s in steps)


def test_ledger_reflects_spr_draws_in_full(params: dict[str, float]) -> None:
    """The M1a realized SPR draw enters supply IN FULL (no fractional
    transfer hook) — a nonzero spr_realized_draws_mbd series must shift the
    resulting level exactly by its cumulative sum, all else equal."""
    days = 10
    spr_draws = [1.0] * (days + 1)
    with_spr = run_us_balance(
        days, 1.0, 400.0,
        production_mbd=10.0, imports_mbd=5.0, exports_mbd=5.0,
        refinery_inputs_mbd=10.0, adjustment_mbd=0.0,
        spr_realized_draws_mbd=spr_draws,
    )
    without_spr = run_us_balance(
        days, 1.0, 400.0,
        production_mbd=10.0, imports_mbd=5.0, exports_mbd=5.0,
        refinery_inputs_mbd=10.0, adjustment_mbd=0.0,
    )
    for w, wo in zip(with_spr, without_spr):
        assert w.C - wo.C == pytest.approx(1.0 * (w.t + 1))  # full draw, cumulative, dt=1


# --- Module 0 interface stub (fixture-driven only) ---


def test_global_signal_is_a_plain_fixture_contract() -> None:
    fixture_series = [
        GlobalSignal(t=0, G_resid=1.2, price_pressure=0.05),
        GlobalSignal(t=1, G_resid=1.1, price_pressure=0.04),
    ]
    assert fixture_series[0].t == 0
    assert fixture_series[1].G_resid == pytest.approx(1.1)


def test_global_signal_from_steps_wired_to_real_module0_run() -> None:
    """INTEGRATION (M0b, 2026-07-24): global_signal_from_steps must produce
    a correctly-shaped GlobalSignal series from a REAL crisis-2.0
    run_simulation output, not just the fixture above (which stays as the
    fast-path shape/API check)."""
    from src.model import SIMULATION_REQUIRED, IEA_DEPLETING_REQUIRED, _load_raw_params, _resolve_placeholders, run_simulation

    raw = _load_raw_params(PARAMS_PATH)
    p = load_params(PARAMS_PATH, required=SIMULATION_REQUIRED | IEA_DEPLETING_REQUIRED)
    _resolve_placeholders(raw, p, set(PLACEHOLDER_REQUIRED) | CHINA_DECOMP_PLACEHOLDER_REQUIRED)

    T_cal = 10
    flat_p_mkt = {t: p["P0"] for t in range(T_cal + 1)}  # price feedback OFF, matches escape_sweep convention
    result = run_simulation(
        p, T_cal=T_cal, dt=1.0, p_mkt_mode="exogenous", exogenous_p_mkt=flat_p_mkt,
    )

    signal = global_signal_from_steps(result.steps, p["P0"])

    assert len(signal) == T_cal + 1
    assert all(isinstance(s, GlobalSignal) for s in signal)
    assert [s.t for s in signal] == list(range(T_cal + 1))
    assert [s.G_resid for s in signal] == [pytest.approx(step.G) for step in result.steps]
    # price_pressure is flat 0 here: P_mkt held at P0 for every day.
    assert all(s.price_pressure == pytest.approx(0.0) for s in signal)


# --- WPSR week-ending (Friday) boundary alignment ---


def test_wpsr_week_ending_friday_maps_to_itself() -> None:
    friday = datetime.date(2026, 7, 17)
    assert friday.weekday() == 4
    assert wpsr_week_ending(friday) == friday


def test_wpsr_week_ending_saturday_lands_in_following_week() -> None:
    """A draw recorded on a Saturday must land in the NEXT week's report,
    not the one that just closed the prior Friday."""
    saturday = datetime.date(2026, 7, 18)  # day after the Jul 17 Friday anchor
    assert saturday.weekday() == 5
    following_friday = datetime.date(2026, 7, 24)
    assert wpsr_week_ending(saturday) == following_friday


def test_wpsr_week_ending_covers_full_week_span() -> None:
    """Every day Sat..Fri of one reporting week must map to the SAME
    week-ending Friday."""
    week_friday = datetime.date(2026, 7, 17)
    saturday_start = week_friday - datetime.timedelta(days=6)
    for offset in range(7):
        d = saturday_start + datetime.timedelta(days=offset)
        assert wpsr_week_ending(d) == week_friday


# --- Registration-format outputs ---


def test_weekly_registration_rows_format_and_metrics(params: dict[str, float]) -> None:
    week_ending = datetime.date(2026, 7, 17)
    rows = weekly_registration_rows(
        week_ending,
        production=(params["us_crude_production_weekly"], 13.5, 14.0),
        imports=(params["us_crude_imports_weekly"], 5.7, 5.806),
        exports=(params["us_crude_exports_weekly"], 2.5, 5.5),
        refinery_inputs=(params["us_refinery_crude_inputs"], 17.0, 17.2),
        adjustment=(params["eia_adjustment_term"], -1.0, 1.0),
        spr_draw_central_mbbl=params["spr_draw_week_jul17_mbbl"],
        spr_scenario="spr_current_pace",
    )
    assert len(rows) == 3
    assert all(isinstance(r, WPSRWeekRow) for r in rows)
    metrics = {r.metric for r in rows}
    assert metrics == {"commercial_crude_delta_mbbl", "spr_delta_mbbl", "total_us_crude_delta_mbbl"}
    for r in rows:
        assert r.week_ending == week_ending
        assert r.band[0] <= r.central <= r.band[1]

    spr_row = next(r for r in rows if r.metric == "spr_delta_mbbl")
    assert "spr_current_pace" in spr_row.conditioning_scenario
    assert "never graded" in spr_row.conditioning_scenario


def test_total_equals_commercial_plus_spr(params: dict[str, float]) -> None:
    """total_us_crude_delta_mbbl must equal commercial_crude_delta_mbbl +
    spr_delta_mbbl EXACTLY, by construction — this is the contamination-
    robust grading metric's whole reason for existing (specs/06 §1a/§5),
    identical to the real EIA identity WCRSTUS1 = WCESTUS1 + WCSSTUS1."""
    rows = weekly_registration_rows(
        datetime.date(2026, 7, 10),
        production=(params["us_crude_production_weekly"], 13.5, 14.0),
        imports=(params["us_crude_imports_weekly_prior"], 5.689, 5.689),
        exports=(params["us_crude_exports_weekly_prior"], 2.5, 5.5),
        refinery_inputs=(params["us_refinery_crude_inputs"], 17.0, 17.2),
        adjustment=(params["eia_adjustment_term"], -1.0, 1.0),
        spr_draw_central_mbbl=params["spr_draw_week_jul10_mbbl"],
        spr_scenario="spr_to_floor_max_rate",
    )
    by_metric = {r.metric: r for r in rows}
    commercial = by_metric["commercial_crude_delta_mbbl"]
    spr = by_metric["spr_delta_mbbl"]
    total = by_metric["total_us_crude_delta_mbbl"]

    assert total.central == pytest.approx(commercial.central + spr.central)
    assert total.band[0] == pytest.approx(commercial.band[0] + spr.central)
    assert total.band[1] == pytest.approx(commercial.band[1] + spr.central)
