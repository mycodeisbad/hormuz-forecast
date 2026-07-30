"""Tests for src.spr — the Module 1a SPR policy ledger
(specs/06-us-crisis2-architecture.md §2 Module 1, subsection 1b).

Threshold-date and other magnitude expectations are re-derived from
params.yaml inside each test (never hardcoded literals lifted from a run) —
per the standing rule that retired benign-scenario tests are not templates
and every expectation traces back to the crisis-2.0 init state
(params.yaml's spr_level_at_epoch etc., CLAUDE.md).
"""

from __future__ import annotations

import datetime
from pathlib import Path

import pytest

from src.buffer import load_params
from src.model import _load_raw_params, _resolve_placeholders
from src.spr import (
    CRISIS2_DAY0,
    SPR_SCENARIOS,
    SPR_TAPER_SHAPES,
    run_spr_ledger,
    spr_clip_draw,
    spr_day_to_crisis2_day,
    spr_deliverability,
    spr_requested_draw,
    spr_threshold_crossings,
)

ROOT = Path(__file__).resolve().parent.parent
PARAMS_PATH = ROOT / "params" / "params.yaml"

# Params sourced (non-null) in params.yaml — safe to load directly.
SPR_SOURCED = {
    "spr_level_at_epoch",
    "spr_deliverability_nominal",
    "spr_deliverability_capability_haircut",
    "spr_floor_limited_drawdown",
    "spr_current_pace",
    "spr_switch_b_emergency_no_floor",
}
# Disclosed-gap params (value: null) — resolved to their own band midpoint,
# same convention as src.model._resolve_placeholders uses for every other
# unsourced-but-required param in this codebase.
SPR_PLACEHOLDERS = {
    "spr_taper_ref_level",
    "spr_operational_minimum",
}


@pytest.fixture
def params() -> dict[str, float]:
    raw = _load_raw_params(PARAMS_PATH)
    p = load_params(PARAMS_PATH, required=SPR_SOURCED)
    _resolve_placeholders(raw, p, SPR_PLACEHOLDERS)
    return p


# --- Dispatcher validation ---


def test_unknown_scenario_raises() -> None:
    with pytest.raises(ValueError):
        spr_requested_draw("not_a_real_scenario", 1.0, 0.7)


def test_unknown_taper_shape_raises() -> None:
    with pytest.raises(ValueError):
        spr_deliverability(300.0, 700.0, 4.4, 0.61, shape="not_a_real_shape")


def test_run_spr_ledger_rejects_unknown_scenario(params: dict[str, float]) -> None:
    with pytest.raises(ValueError):
        run_spr_ledger(
            10, 1.0, params["spr_level_at_epoch"], "not_a_real_scenario",
            spr_deliverability_nominal=params["spr_deliverability_nominal"],
            spr_deliverability_capability_haircut=params["spr_deliverability_capability_haircut"],
            spr_taper_ref_level=params["spr_taper_ref_level"],
            spr_floor_limited_drawdown=params["spr_floor_limited_drawdown"],
            spr_operational_minimum=params["spr_operational_minimum"],
        )


# --- Deliverability taper ---


def test_taper_monotonic_in_L() -> None:
    """R_spr(L) must be non-decreasing in L, for every shape — more oil in
    the reserve never means LESS deliverable rate."""
    ref = 700.0
    levels = [0.0, 50.0, 150.0, 300.0, 450.0, 600.0, 700.0, 800.0]  # last exceeds ref, must clamp
    for shape in sorted(SPR_TAPER_SHAPES):
        rates = [spr_deliverability(L, ref, 4.4, 0.61, shape=shape) for L in levels]
        assert rates == sorted(rates), f"R_spr not monotonic in L under shape={shape}: {rates}"


def test_haircut_and_taper_compose_correctly() -> None:
    """R_spr(L) = nominal x haircut x g(L) — exact multiplicative composition,
    each factor independently checkable."""
    nominal, haircut, ref = 4.4, 0.61, 700.0
    L = 350.0  # exactly half of ref
    g_linear = L / ref
    assert spr_deliverability(L, ref, nominal, haircut, shape="linear") == pytest.approx(
        nominal * haircut * g_linear
    )
    g_convex = (L / ref) ** 2
    assert spr_deliverability(L, ref, nominal, haircut, shape="convex") == pytest.approx(
        nominal * haircut * g_convex
    )
    # step: frac=0.5 < 1.0 -> g=0 -> R_spr=0 regardless of nominal/haircut.
    assert spr_deliverability(L, ref, nominal, haircut, shape="step") == pytest.approx(0.0)
    # step: at/above ref -> g=1 -> full nominal x haircut.
    assert spr_deliverability(ref, ref, nominal, haircut, shape="step") == pytest.approx(
        nominal * haircut
    )


def test_deliverability_clamped_above_ref_level() -> None:
    """L above the taper reference level must not deliver MORE than
    nominal x haircut — g(L) clamps at 1.0, it does not extrapolate."""
    ref, nominal, haircut = 700.0, 4.4, 0.61
    assert spr_deliverability(2 * ref, ref, nominal, haircut, shape="linear") == pytest.approx(
        nominal * haircut
    )


# --- Floor clipping ---


def test_floor_clipping_exact_at_statutory_floor(params: dict[str, float]) -> None:
    """spr_to_floor_max_rate under Switch A must clip EXACTLY at
    effective_floor = max(spr_floor_limited_drawdown, spr_operational_minimum)
    (2026-07-29 floor-logic correction — the physical operational minimum is
    a PHYSICAL constraint binding Switch A too, not just the statutory
    252.4 Mbbl floor) — never below, and level must flatten once reached."""
    statutory_floor = params["spr_floor_limited_drawdown"]
    op_min = params["spr_operational_minimum"]
    floor = max(statutory_floor, op_min)
    steps = run_spr_ledger(
        400, 1.0, params["spr_level_at_epoch"], "spr_to_floor_max_rate",
        spr_deliverability_nominal=params["spr_deliverability_nominal"],
        spr_deliverability_capability_haircut=params["spr_deliverability_capability_haircut"],
        spr_taper_ref_level=params["spr_taper_ref_level"],
        spr_floor_limited_drawdown=statutory_floor,
        spr_operational_minimum=op_min,
        switch_b_emergency=False,
    )
    levels = [s.L for s in steps]
    assert min(levels) == pytest.approx(floor, abs=1e-6)
    assert all(L >= floor - 1e-9 for L in levels)
    # Once the floor is reached it must stay flat (no drift below).
    floor_idx = next(i for i, L in enumerate(levels) if L == pytest.approx(floor, abs=1e-6))
    assert all(L == pytest.approx(floor, abs=1e-6) for L in levels[floor_idx:])


def test_switch_a_also_clips_at_physical_minimum_when_it_exceeds_statutory_floor() -> None:
    """MECHANISM capability test (2026-07-29 floor-logic correction): Switch A
    must clip at the physical operational minimum, not just the statutory
    floor, whenever the physical minimum sits ABOVE the statutory floor —
    using an explicit synthetic op_min so this assertion doesn't silently
    flip meaning every time spr_operational_minimum's band is re-sourced."""
    statutory_floor = 252.4
    synthetic_op_min = 275.0  # explicit, above the statutory floor
    steps = run_spr_ledger(
        400, 1.0, 317.357143, "spr_to_floor_max_rate",
        spr_deliverability_nominal=4.4,
        spr_deliverability_capability_haircut=0.61,
        spr_taper_ref_level=700.0,
        spr_floor_limited_drawdown=statutory_floor,
        spr_operational_minimum=synthetic_op_min,
        switch_b_emergency=False,
    )
    levels = [s.L for s in steps]
    assert min(levels) == pytest.approx(synthetic_op_min, abs=1e-6)
    assert all(L >= synthetic_op_min - 1e-9 for L in levels), (
        "Switch A drew below the physical operational minimum — the physical "
        "constraint must bind both paths, not just the statutory one"
    )


def test_emergency_switch_can_draw_past_statutory_floor_mechanism(
    params: dict[str, float],
) -> None:
    """MECHANISM capability test: spr_emergency (Switch B) must be ABLE to
    draw below the statutory 252.4 floor when the physical operational
    minimum actually sits below it — decoupled from the live params.yaml
    spr_operational_minimum band (see the sibling test below for what the
    CURRENTLY sourced band implies), using an explicit synthetic op_min so
    this code-capability assertion doesn't silently flip meaning every time
    the band is re-sourced."""
    statutory_floor = params["spr_floor_limited_drawdown"]
    synthetic_op_min = 50.0  # explicit, well below the statutory floor
    steps = run_spr_ledger(
        1500, 1.0, params["spr_level_at_epoch"], "spr_emergency",
        spr_deliverability_nominal=params["spr_deliverability_nominal"],
        spr_deliverability_capability_haircut=params["spr_deliverability_capability_haircut"],
        spr_taper_ref_level=params["spr_taper_ref_level"],
        spr_floor_limited_drawdown=statutory_floor,
        spr_operational_minimum=synthetic_op_min,
    )
    levels = [s.L for s in steps]
    assert min(levels) < statutory_floor, "emergency switch should draw past the statutory floor"
    assert min(levels) >= synthetic_op_min - 1e-9, "emergency switch must still respect the operational minimum"


def test_emergency_switch_yields_little_additional_drawdown_under_current_band(
    params: dict[str, float],
) -> None:
    """FINDING, not a mechanism assumption (specs/06 §7, 2026-07-29 addendum):
    under the CURRENTLY sourced spr_operational_minimum band ([250, 300],
    press-relay, still unsourced/null — resolved here to its band midpoint
    like any other placeholder), the physical operational minimum sits
    ABOVE the statutory limited-drawdown floor (252.4 Mbbl) — so Switch B's
    'no statutory floor' emergency path delivers LITTLE OR NO additional
    drawdown beyond Switch A, the opposite of its intended purpose. This
    locks in that finding as a regression check: if spr_operational_minimum
    is ever re-sourced to a primary figure BELOW 252.4, this test should
    start failing and be revisited, not silently keep passing on a stale
    assumption."""
    statutory_floor = params["spr_floor_limited_drawdown"]
    op_min = params["spr_operational_minimum"]
    assert op_min >= statutory_floor, (
        "this test documents the current (2026-07-29) finding that the placeholder-"
        "resolved operational minimum sits at/above the statutory floor — if this "
        "assertion now fails, spr_operational_minimum has been re-sourced below the "
        "floor and the specs/06 §7 finding should be revisited, not this test patched"
    )
    steps = run_spr_ledger(
        1500, 1.0, params["spr_level_at_epoch"], "spr_emergency",
        spr_deliverability_nominal=params["spr_deliverability_nominal"],
        spr_deliverability_capability_haircut=params["spr_deliverability_capability_haircut"],
        spr_taper_ref_level=params["spr_taper_ref_level"],
        spr_floor_limited_drawdown=statutory_floor,
        spr_operational_minimum=op_min,
    )
    levels = [s.L for s in steps]
    assert min(levels) >= statutory_floor - 1e-9, (
        "under the current op_min band, emergency should NOT draw past the statutory "
        "floor — if it does, the band or the mechanism has changed and this finding "
        "no longer holds"
    )
    assert min(levels) == pytest.approx(op_min, abs=1e-6)


def test_spr_halt_never_draws(params: dict[str, float]) -> None:
    steps = run_spr_ledger(
        100, 1.0, params["spr_level_at_epoch"], "spr_halt",
        spr_deliverability_nominal=params["spr_deliverability_nominal"],
        spr_deliverability_capability_haircut=params["spr_deliverability_capability_haircut"],
        spr_taper_ref_level=params["spr_taper_ref_level"],
        spr_floor_limited_drawdown=params["spr_floor_limited_drawdown"],
        spr_operational_minimum=params["spr_operational_minimum"],
    )
    assert all(s.realized_draw == 0.0 for s in steps)
    assert all(s.L == pytest.approx(params["spr_level_at_epoch"]) for s in steps)


# --- No negative levels, ever ---


def test_no_negative_levels_across_scenarios_and_shapes(params: dict[str, float]) -> None:
    for scenario in sorted(SPR_SCENARIOS):
        for shape in sorted(SPR_TAPER_SHAPES):
            steps = run_spr_ledger(
                1500, 1.0, params["spr_level_at_epoch"], scenario,
                spr_deliverability_nominal=params["spr_deliverability_nominal"],
                spr_deliverability_capability_haircut=params["spr_deliverability_capability_haircut"],
                spr_taper_ref_level=params["spr_taper_ref_level"],
                spr_floor_limited_drawdown=params["spr_floor_limited_drawdown"],
                spr_operational_minimum=params["spr_operational_minimum"],
                spr_current_pace=params["spr_current_pace"],
                taper_shape=shape,
            )
            assert all(s.L >= 0.0 for s in steps), f"negative level under scenario={scenario} shape={shape}"


# --- Ledger conservation ---


def test_ledger_conservation(params: dict[str, float]) -> None:
    """Integrated realized draws must exactly account for the level change —
    no leakage, no phantom draws (mirrors the standing depletion-ledger
    discipline used by the IEA/China exhausting-supply ledgers)."""
    dt = 1.0
    steps = run_spr_ledger(
        200, dt, params["spr_level_at_epoch"], "spr_current_pace",
        spr_deliverability_nominal=params["spr_deliverability_nominal"],
        spr_deliverability_capability_haircut=params["spr_deliverability_capability_haircut"],
        spr_taper_ref_level=params["spr_taper_ref_level"],
        spr_floor_limited_drawdown=params["spr_floor_limited_drawdown"],
        spr_operational_minimum=params["spr_operational_minimum"],
        spr_current_pace=params["spr_current_pace"],
    )
    total_drawn = sum(s.realized_draw * dt for s in steps)
    level_change = params["spr_level_at_epoch"] - steps[-1].L
    assert total_drawn == pytest.approx(level_change, abs=1e-6)


# --- Requested-vs-realized shortfall (finding channel) ---


def test_shortfall_positive_when_deliverability_binds(params: dict[str, float]) -> None:
    """A requested pace above what the (heavily-tapered, depleted-reserve)
    deliverability curve allows must register a positive shortfall — this is
    the FINDING channel, not an error path."""
    realized, shortfall = spr_clip_draw(
        requested=10.0,  # far above any deliverable rate at a depleted level
        R_spr_t=1.0,
        L_prev=300.0,
        floor=252.4,
        dt=1.0,
    )
    assert shortfall == pytest.approx(9.0)
    assert realized == pytest.approx(1.0)


def test_spr_to_commercial_hook_proportional(params: dict[str, float]) -> None:
    transfer_frac = 0.6
    steps = run_spr_ledger(
        30, 1.0, params["spr_level_at_epoch"], "spr_current_pace",
        spr_deliverability_nominal=params["spr_deliverability_nominal"],
        spr_deliverability_capability_haircut=params["spr_deliverability_capability_haircut"],
        spr_taper_ref_level=params["spr_taper_ref_level"],
        spr_floor_limited_drawdown=params["spr_floor_limited_drawdown"],
        spr_operational_minimum=params["spr_operational_minimum"],
        spr_current_pace=params["spr_current_pace"],
        spr_to_commercial_transfer_frac=transfer_frac,
    )
    for s in steps:
        assert s.spr_to_commercial_mbbl == pytest.approx(s.realized_draw * 1.0 * transfer_frac)


# --- Threshold-crossing ledger ---


def test_threshold_crossings_self_consistent(params: dict[str, float]) -> None:
    """Cross-check spr_threshold_crossings' output against an independently
    written scan over the same step list — catches an off-by-one or
    inequality-direction bug without hardcoding any expected day number."""
    steps = run_spr_ledger(
        365, 1.0, params["spr_level_at_epoch"], "spr_to_floor_max_rate",
        spr_deliverability_nominal=params["spr_deliverability_nominal"],
        spr_deliverability_capability_haircut=params["spr_deliverability_capability_haircut"],
        spr_taper_ref_level=params["spr_taper_ref_level"],
        spr_floor_limited_drawdown=params["spr_floor_limited_drawdown"],
        spr_operational_minimum=params["spr_operational_minimum"],
    )
    th = spr_threshold_crossings(steps, params["spr_floor_limited_drawdown"])

    expected_floor_day = next(
        (s.t for s in steps if s.L <= params["spr_floor_limited_drawdown"] + 1e-9), None
    )
    expected_r2 = next((s.t for s in steps if s.R_spr < 2.0), None)
    expected_r15 = next((s.t for s in steps if s.R_spr < 1.5), None)
    expected_r1 = next((s.t for s in steps if s.R_spr < 1.0), None)

    assert th.floor_crossing_day == expected_floor_day
    assert th.r_spr_below_2_0_day == expected_r2
    assert th.r_spr_below_1_5_day == expected_r15
    assert th.r_spr_below_1_0_day == expected_r1


def test_shape_robustness_threshold_ordering(params: dict[str, float]) -> None:
    """Sign/ordering-level robustness across taper shapes (specs/06 §7
    disclosed gap: shape is unsourced): convex tapers MORE aggressively than
    linear at any given fractional level (frac**2 <= frac for frac in
    [0,1]), so it must reach the statutory floor no sooner than linear.
    step's g(L) is 0 everywhere the depleted reserve currently sits (L is
    always far below the taper reference level in this regime), so it must
    never reach the floor at all within the run.

    Uses a synthetic op_min of 0.0 (below the statutory floor) rather than
    the live params.yaml spr_operational_minimum, so this taper-shape check
    stays about SHAPE ordering, not about which of the two floor constraints
    (2026-07-29 correction: Switch A's effective_floor = max(statutory,
    operational)) happens to bind under the currently-sourced band."""
    floor = params["spr_floor_limited_drawdown"]
    crossing_days: dict[str, int | None] = {}
    for shape in ("linear", "convex", "step"):
        steps = run_spr_ledger(
            365, 1.0, params["spr_level_at_epoch"], "spr_to_floor_max_rate",
            spr_deliverability_nominal=params["spr_deliverability_nominal"],
            spr_deliverability_capability_haircut=params["spr_deliverability_capability_haircut"],
            spr_taper_ref_level=params["spr_taper_ref_level"],
            spr_floor_limited_drawdown=floor,
            spr_operational_minimum=0.0,
            taper_shape=shape,
        )
        th = spr_threshold_crossings(steps, floor)
        crossing_days[shape] = th.floor_crossing_day

    assert crossing_days["linear"] is not None
    assert crossing_days["convex"] is not None
    assert crossing_days["linear"] <= crossing_days["convex"]
    assert crossing_days["step"] is None


# --- Crisis-2.0 clock convention (2026-07-29 clock-offset fix) ---


def test_crisis2_day0_is_pinned_to_jul_9() -> None:
    """The pinned crisis-2.0 clock anchor (specs/06 §2 Module 0 'Calendar
    convention', CLAUDE.md, params.yaml's futures_anchor_vintage) — day 0 =
    2026-07-09. Locks the constant so a future edit to it is a deliberate,
    reviewed change, not a silent drift."""
    assert CRISIS2_DAY0 == datetime.date(2026, 7, 9)


def test_spr_day_to_crisis2_day_matches_worked_example() -> None:
    """specs/06 §7's SPR threshold-table re-derivation anchors its own ledger
    on the observed 2026-07-24 level (L_0=307.7 Mbbl), not crisis-2.0 day 0,
    and reports 'day 86 (from 07-24)' for the spr_current_pace 252.4 Mbbl
    crossing. On the ledger's own (unconverted) clock that reads as day 86 —
    but compared against the crisis-2.0 exhaustion clocks reported elsewhere
    (e.g. src/model.py's _crisis2_date, anchored at CRISIS2_DAY0), the same
    crossing is crisis-2.0 day 101 (2026-10-18), not 86 — a 15-day offset
    (2026-07-24 minus 2026-07-09 = 15 days)."""
    ledger_day = 86
    ledger_anchor = datetime.date(2026, 7, 24)
    crisis2_day = spr_day_to_crisis2_day(ledger_day, ledger_anchor)
    assert crisis2_day == 101
    assert CRISIS2_DAY0 + datetime.timedelta(days=crisis2_day) == datetime.date(2026, 10, 18)


def test_spr_day_to_crisis2_day_is_identity_when_anchored_at_day0() -> None:
    """A ledger run anchored AT crisis-2.0 day 0 itself (e.g. the wired-in
    src/model.py:run_module1_pipeline path, which starts from
    spr_level_at_epoch) needs no offset — this is the degenerate case that
    guards against an off-by-one in the offset arithmetic."""
    assert spr_day_to_crisis2_day(0, CRISIS2_DAY0) == 0
    assert spr_day_to_crisis2_day(42, CRISIS2_DAY0) == 42
