"""Tests for src.model — the rationing-race integrator and main loop."""

import datetime
import inspect
import math
import re
from pathlib import Path

import pytest

from src.buffer import CHINA_DECOMP_PLACEHOLDER_REQUIRED, PLACEHOLDER_REQUIRED
from src.model import (
    IEA_DEPLETING_REQUIRED,
    MODULE1_PLACEHOLDER_REQUIRED,
    MODULE1_REQUIRED,
    REGISTRATION_SPR_PATHS,
    SCENARIO_BRANCHES,
    SIMULATION_REQUIRED,
    Module1Result,
    _format_dollar_tagged,
    _load_raw_params,
    _resolve_placeholders,
    _supply_config_tag,
    apply_scenario_branch,
    flat_price_series,
    generate_wpsr_registration_rows,
    hidden_supply_taper,
    load_config,
    load_params,
    main,
    run_module1_pipeline,
    run_simulation,
)
from src.recovery import bypass_BP, throughput_T
from src.us_balance import WPSRWeekRow
from tests.conftest import sanguine_series

# Calendar windows relative to crisis onset day 0 = 2026-02-25.
# Feb 25 + 3 days = Feb 28; +4 = Mar 1; +34 = Mar 31; +35 = Apr 1.
_Q1_DAYS = range(0, 35)    # Feb 25 – Mar 31 (partial first quarter)
_Q2_DAYS = range(35, 126)  # Apr 1  – Jun 30
_Q3_DAYS = range(126, 218) # Jul 1  – Sep 30
_Q4_DAYS = range(218, 310) # Oct 1  – Dec 31

ROOT = Path(__file__).resolve().parent.parent
PARAMS_PATH = ROOT / "params" / "params.yaml"
CONFIG_PATH = ROOT / "config.yaml"


@pytest.fixture
def params() -> dict[str, float]:
    raw = _load_raw_params(PARAMS_PATH)
    p = load_params(PARAMS_PATH, required=SIMULATION_REQUIRED)
    _resolve_placeholders(raw, p, set(PLACEHOLDER_REQUIRED))
    return p


@pytest.fixture
def params_china(params: dict[str, float]) -> dict[str, float]:
    """params dict with china decomp placeholders resolved to band midpoints."""
    raw = _load_raw_params(PARAMS_PATH)
    p = dict(params)
    _resolve_placeholders(raw, p, CHINA_DECOMP_PLACEHOLDER_REQUIRED)
    return p


@pytest.fixture
def config() -> dict:
    return load_config(CONFIG_PATH)


def test_baseline_balance_identity_holds(params: dict[str, float]) -> None:
    """P_und + P_gulf_prewar == D_base must still hold — price-elastic
    demand destruction does not touch this structural identity."""
    identity = params["P_und"] + params["P_gulf_prewar"]
    assert identity == pytest.approx(params["D_base"], rel=1e-6), (
        f"Baseline balance broken: P_und+P_gulf_prewar={identity:.2f} != D_base={params['D_base']:.2f}"
    )


def test_delta_d_price_carries_forward_from_init_under_sanguine_mode(params: dict[str, float], config: dict) -> None:
    """UPDATED (M2b, specs/06 §2 Module 2 part B, delta_D_price continuity fix):
    at P_mkt(0)=P0 (deterministic P0-flat price path,
    tests/conftest.py:sanguine_series — the demoted former 'sanguine' mode),
    the isoelastic target is 0 (no destruction at P0) — but delta_D_price(0)
    is NO LONGER 0 outright: the crisis-2.0 init epoch carries
    delta_D_price_init (0.3553 mb/d, 133 days of accumulated destruction)
    forward, and StepState records END-OF-DAY state (same convention as
    B/B_init — step0.B != B_init either, see test_crisis2_init.py), so
    step0.delta_D_price is delta_D_price_init advanced ONE lag_demand step
    toward the day-0 target (0, at P_mkt=P0) — decaying, not reset to 0."""
    T_cal = int(config["T_cal"])
    result = run_simulation(
        params, T_cal=T_cal, dt=float(config["dt"]),
        p_mkt_mode="exogenous", exogenous_p_mkt=sanguine_series(params["P0"], T_cal),
    )
    s0 = result.steps[0]
    assert s0.P_mkt == pytest.approx(params["P0"])
    expected_after_one_lag_step = params["delta_D_price_init"] + (0.0 - params["delta_D_price_init"]) / params["lag_demand"]
    assert s0.delta_D_price == pytest.approx(expected_after_one_lag_step)
    assert s0.delta_D_price != pytest.approx(0.0)
    assert s0.delta_D_price < params["delta_D_price_init"]  # decaying toward the P0 target


def test_fundamentals_mode_yields_zero_rationing_by_construction(
    params: dict[str, float], config: dict
) -> None:
    """Sanity check on the R7 solve itself: if delta_D_price catches its
    target in a single step (lag_demand == dt, removing the lag as a
    confound) and P_mkt = P_star always ('fundamentals' mode), then by the
    R7 construction G_resid == R_available exactly, so physical_rationing
    must be ~0 at every step. With the lag active (the default, larger
    lag_demand), 'fundamentals' mode does NOT guarantee zero rationing —
    that gap is the spec's own point: a slow-but-sufficient elasticity still
    lets rationing arrive first.
    """
    dt = float(config["dt"])
    no_lag_params = dict(params)
    no_lag_params["lag_demand"] = dt
    result = run_simulation(
        no_lag_params, T_cal=int(config["T_cal"]), dt=dt, p_mkt_mode="fundamentals"
    )
    for step in result.steps:
        assert step.P_mkt == pytest.approx(step.P_star)
        assert step.rationing_avoided is True
        assert step.physical_rationing == pytest.approx(0.0, abs=1e-6)


def test_run_simulation_produces_finite_steps(params: dict[str, float], config: dict) -> None:
    """Integrated smoke test: the full loop produces finite, well-typed
    output for every step, under a deterministic P0-flat price path
    (tests/conftest.py:sanguine_series, the demoted former 'sanguine' mode)."""
    T_cal = int(config["T_cal"])
    result = run_simulation(
        params, T_cal=T_cal, dt=float(config["dt"]),
        p_mkt_mode="exogenous", exogenous_p_mkt=sanguine_series(params["P0"], T_cal),
    )
    assert len(result.steps) == int(config["T_cal"]) + 1
    for step in result.steps:
        assert math.isfinite(step.B)
        assert math.isfinite(step.P_star)
        assert math.isfinite(step.P_mkt)
        assert step.physical_rationing >= 0
        assert step.mispricing_shortfall >= 0
        assert isinstance(step.rationing_avoided, bool)


# TOMBSTONE (2026-07-24): test_quarterly_draw_arrival_lag_validation removed.
# RETIRED for crisis-2.0, same category as the trough test (specs/06 §7): assertion (1)
# reconciled the model's "Q2" window (days 35-125, relative to t=0=2026-02-25) against the
# EIA's ACTUAL April-June 2026 draw rate (6.3 mb/d). Now that B_0 is re-initialized to the
# crisis-2.0 depleted state (day 133 = 2026-07-08, per params.yaml), the model's own
# day-35-125 window is a DIFFERENT calendar period (~Aug-Nov 2026) and no longer
# corresponds to the EIA data point this test compares it against — asserting the OLD
# target against a crisis-2.0 trajectory is the same category error the trough test
# retirement already documented. Assertion (2) (lag mechanism direction check) is
# structurally still valid, but was bundled into the same test as the now-invalid EIA
# reconciliation; splitting it out is left for the Module 0 re-init build (Build order §8
# step 4), which should write a NEW lag-mechanism-only test plus a crisis-2.0-scoped EIA/
# WPSR reconciliation check against the model's actual re-initialized calendar mapping.
# Full test preserved at git tag v1.0-benign-wrap.


def test_include_hidden_supply_offsets_effective_supply_and_gap(
    params: dict[str, float], config: dict
) -> None:
    """include_hidden_supply (default off) toggles S(t) += out_of_model_supply.

    With the offset off (default), behavior is unchanged from before this
    flag existed. With it on, S(t) at every step rises by exactly
    out_of_model_supply (constant curve), so G_resid (R4) falls by the same
    amount — this is the scope-reconciliation mechanism: a commercial-alone
    run vs a run that draws at the EIA's net-global rate.
    """
    sim_kwargs = dict(
        T_cal=int(config["T_cal"]),
        dt=float(config["dt"]),
        p_mkt_mode=str(config.get("p_mkt_mode", "futures_implied")),
        r_available_shape=str(config.get("r_available_shape", "linear")),
        lag_form=str(config.get("lag_form", "linear")),
    )
    result_off = run_simulation(params, **sim_kwargs)
    result_on = run_simulation(params, **sim_kwargs, include_hidden_supply=True)

    out_of_model = params["out_of_model_supply"]
    for s_off, s_on in zip(result_off.steps, result_on.steps):
        assert s_on.S == pytest.approx(s_off.S + out_of_model), (
            f"t={s_off.t}: S did not rise by out_of_model_supply when toggled on "
            f"(off={s_off.S:.3f}, on={s_on.S:.3f}, expected +{out_of_model:.2f})"
        )
        assert s_on.G == pytest.approx(s_off.G - out_of_model), (
            f"t={s_off.t}: G_resid did not fall by out_of_model_supply when toggled on "
            f"(off={s_off.G:.3f}, on={s_on.G:.3f}, expected -{out_of_model:.2f})"
        )


def test_hidden_supply_taper_curve_shape(params: dict[str, float]) -> None:
    """hidden_supply_taper declines linearly from out_of_model_supply to
    end_value between taper_start_day and taper_end_day, then holds flat —
    the 'strategic reserves deplete / dark fleet maxes out' hypothesis."""
    curve = hidden_supply_taper(
        params, end_value=3.5, taper_start_day=0.0, taper_end_day=126.0
    )
    assert curve(0.0) == pytest.approx(params["out_of_model_supply"])
    assert curve(63.0) == pytest.approx((params["out_of_model_supply"] + 3.5) / 2.0)
    assert curve(126.0) == pytest.approx(3.5)
    assert curve(365.0) == pytest.approx(3.5)  # holds flat past taper_end_day


# TOMBSTONE (2026-07-24): test_commercial_buffer_trough_dynamics_validation removed.
# RETIRED (not transferred) per specs/06-us-crisis2-architecture.md §7 "Disclosed gaps":
# the v1.0 trough gap (MC [857,1150] Mbbl vs EIA-implied [1300,1400]) was diagnosed as a
# Q1-Q2 front-loaded-supply shortfall specific to the BENIGN conditioning scenario's
# initial buffer trajectory (B_0=1800, day-0=2026-02-25). Crisis-2.0 re-initializes B_0
# from the actual day-133 depleted state (1228.98 Mbbl, see params.yaml) rather than
# re-running that Q1-Q2 trajectory, so the mechanism that produced this specific gap does
# not apply here — asserting the OLD EIA target (1300-1400 Mbbl @ day 279-309) against a
# crisis-2.0 run would be a category error (wrong starting state, wrong target scenario).
# The R_available taper mechanism itself (M6) is DIRECTION-VALIDATED and carries forward
# unchanged; a NEW trough-dynamics test against crisis-2.0's own re-initialized trajectory
# and target should be written once Module 0 re-initialization (Build order §8 step 4)
# and a crisis-2.0 EIA/WPSR target exist — this is a new test, not a resurrection of this
# one with new numbers. Full test preserved at git tag v1.0-benign-wrap.


def test_china_decomp_supply_arm_within_oom(params_china: dict[str, float], config: dict) -> None:
    """ASSERT: china_reserve_draw_rate <= out_of_model_supply (supply arm cannot
    exceed the hidden-supply pool it is carved from).

    Post-double-count fix: the demand arm is gone; only the supply arm remains.
    china_reserve_draw_rate = (1-alpha)*china_import_drop must be <= oom so that
    non_china_bg = oom - china_rd >= 0.  run_simulation enforces this at setup
    when include_china_decomposition=True and include_hidden_supply=True.
    """
    alpha = params_china["alpha"]
    drop = params_china["china_import_drop"]
    china_rd = (1.0 - alpha) * drop
    oom = params_china["out_of_model_supply"]
    non_china_bg = oom - china_rd
    assert non_china_bg >= 0, (
        f"china_reserve_draw ({china_rd:.2f}) exceeds out_of_model_supply ({oom:.2f}); "
        f"non_china_bg = {non_china_bg:.2f} < 0"
    )
    assert abs(china_rd + non_china_bg - oom) < 1e-9, (
        f"Three-way partition: {china_rd:.4f} + {non_china_bg:.4f} = "
        f"{china_rd+non_china_bg:.4f} != oom {oom:.4f}"
    )

    # run_simulation should succeed (no AssertionError) with valid midpoint params.
    T_cal = int(config["T_cal"])
    sim_kwargs = dict(
        T_cal=T_cal,
        dt=float(config["dt"]),
        p_mkt_mode="exogenous",
        exogenous_p_mkt=sanguine_series(params_china["P0"], T_cal),
    )
    result = run_simulation(
        params_china, **sim_kwargs,
        include_hidden_supply=True, include_china_decomposition=True,
    )
    assert len(result.steps) == int(config["T_cal"]) + 1


def test_china_decomp_supply_split_assert(params_china: dict[str, float]) -> None:
    """ASSERT (five-way partition, superseded 2026-07-06 four-way with
    us_export_surge, re-adjudicated 2026-07-25 M3 review):
    china_reserve_draw + iea_strategic_draw + non_gulf_opec + dark_fleet
    == out_of_model_supply, at the CURRENTLY-RESOLVED alpha (read from
    params_china, not a hardcoded literal — alpha is a band-midpoint
    placeholder [0.3, 0.7], so this is 0.5 today).

    STRUCTURAL FINDING: china_reserve_draw = (1-alpha)*china_import_drop is
    ALPHA-DEPENDENT, so this is NOT an alpha-invariant identity — it
    reproduces out_of_model_supply (4.7) only at alpha's band midpoint
    (0.5); at alpha=0.3 the four terms sum to 5.34, at alpha=0.7 to 4.06
    (asserted below). This test therefore checks params.yaml calibration
    consistency at the currently-resolved alpha, not a runtime invariant any
    src/ code path enforces for arbitrary alpha — see validation/
    eia_reconciliation.py ASSERT 1 and CLAUDE.md/params.yaml's
    out_of_model_supply rationale for the same caveat.

    Also asserts the reconciliation identity:
    out_of_model_supply + unmodeled_demand_rationing ≈ 5.5 mb/d (old residual), ±0.2.
    """
    alpha  = params_china["alpha"]
    iea    = params_china["iea_strategic_draw"]
    dark   = params_china["dark_fleet_supply"]
    ng     = params_china["non_gulf_opec"]
    drop   = params_china["china_import_drop"]
    oom    = params_china["out_of_model_supply"]
    udr    = params_china.get("unmodeled_demand_rationing", 0.0)

    def five_way_sum(a: float) -> float:
        return (1.0 - a) * drop + iea + dark + ng

    assert alpha == pytest.approx(0.5), (
        f"alpha resolved to {alpha}, not the expected band midpoint 0.5 — "
        "the five-way partition below is only exact at this value; if the "
        "band or its resolution changed, re-derive out_of_model_supply "
        "rather than loosening this assert's tolerance."
    )
    five_way = five_way_sum(alpha)
    assert abs(five_way - oom) < 0.02, (
        f"5-way partition at alpha={alpha:.2f}: china_reserve_draw({(1-alpha)*drop:.3f}) + "
        f"iea({iea:.2f}) + dark({dark:.2f}) + non_gulf({ng:.2f}) "
        f"= {five_way:.3f} != out_of_model_supply ({oom:.2f})"
    )

    # STRUCTURAL FINDING regression check: the identity does NOT hold away
    # from the midpoint — confirms this is a calibration coincidence at
    # alpha=0.5, not a structural invariant (do not "fix" by narrowing the
    # alpha band or patching this assert to pass at every alpha).
    assert abs(five_way_sum(0.3) - oom) > 0.5, "expected ~5.34 at alpha=0.3, a real divergence from oom=4.7"
    assert abs(five_way_sum(0.7) - oom) > 0.5, "expected ~4.06 at alpha=0.7, a real divergence from oom=4.7"

    OLD_RESIDUAL = 5.5
    RECONCILIATION_TOL = 0.2
    recon = oom + udr
    assert abs(recon - OLD_RESIDUAL) <= RECONCILIATION_TOL, (
        f"Reconciliation: out_of_model_supply ({oom:.2f}) + unmodeled_demand_rationing ({udr:.2f}) "
        f"= {recon:.2f}, not within {RECONCILIATION_TOL} of old residual {OLD_RESIDUAL:.2f}"
    )


# TOMBSTONE (2026-07-24, M0a build): test_china_decomp_exhaustion_deepens_trough_vs_
# constant_offset removed. RETIRED (not transferred) per the SAME category as the v1.0
# trough-dynamics test above: its premise (a thinner supply cushion deepens the buffer
# trough) is FALSE under the crisis-2.0 baseline, discovered while building the fresh-
# buffer-trap fix (B_init/B_taper_ref split) and the "no production recovery" baseline
# (recovery_onset_day reset — see params.yaml). MECHANISM: with B_init=1228.98 (already
# depleted) and P_gulf_init/T_init_mbd frozen at their crisis-2.0 day-0 anchors with NO
# recovery ever in the baseline, the buffer is RATE-LIMITED (covered == R_available,
# physical_rationing > 0) from day 0 through day 365 continuously — confirmed by direct
# inspection of a full run's steps. R_available(t) is a function of B(t), B_floor_eff,
# B_taper_ref, and R_max ONLY (src/rationing.py) — it does not depend on G_resid or any
# supply-side offset. Once rate-limited, `covered = R_available` regardless of how large
# G_resid is, so B(t)'s entire trajectory becomes INVARIANT to china_reserve_draw_rate
# (or any other supply-side mechanism) as long as physical_rationing stays positive — which
# it does for the full crisis-2.0 baseline horizon. This is the M6 "rate-limited buffer"
# mechanism (HANDOFF.md, DIRECTION-VALIDATED) applying with full force to the whole
# crisis-2.0 trajectory rather than only part of it, not a bug in the china-decomposition
# mechanism itself. A NEW test validating china-decomposition's effect on some OTHER
# observable (e.g. G_resid or china_reserve_remaining's own exhaustion date, not the
# buffer trough) should be written once this rate-limited-baseline finding is disclosed
# and characterized (specs/06 §7) — not a resurrection of this one with a different
# target. Full test preserved at commit 898cb80 (pre-M0a).


def test_china_reserve_stock_exhaustion_stops_supply(
    params_china: dict[str, float], config: dict
) -> None:
    """Once china_reserve_stock exhausts, china_reserve_remaining reaches 0
    and the supply contribution from china_reserve_draw stops (no further draw).

    include_hidden_supply=True is required: the china reserve arm is carved from
    the out_of_model_supply pool and only runs when that pool is active.

    Verifies:
    (1) china_reserve_remaining starts at china_reserve_stock (initial value).
    (2) china_reserve_remaining monotonically decreases while > 0.
    (3) After depletion, china_reserve_remaining stays at 0 (no negative stock).
    """
    T_cal = int(config["T_cal"])
    sim_kwargs = dict(
        T_cal=T_cal,
        dt=float(config["dt"]),
        p_mkt_mode="exogenous",
        exogenous_p_mkt=sanguine_series(params_china["P0"], T_cal),
    )
    result = run_simulation(
        params_china, **sim_kwargs,
        include_hidden_supply=True, include_china_decomposition=True,
    )

    steps = result.steps
    initial_stock = params_china["china_reserve_stock"]

    # (1) First step starts at (or just below) the initial stock level.
    # After step 0, one dt of draw has occurred.
    alpha = params_china["alpha"]
    china_rd = (1.0 - alpha) * params_china["china_import_drop"]
    dt = float(config["dt"])
    expected_after_step0 = max(0.0, initial_stock - china_rd * dt)
    assert steps[0].china_reserve_remaining == pytest.approx(expected_after_step0, abs=1e-3), (
        f"Step 0 china_reserve_remaining={steps[0].china_reserve_remaining:.2f} "
        f"expected ~{expected_after_step0:.2f}"
    )

    # (2) Monotonically decreasing until 0.
    prev = initial_stock  # conceptual value BEFORE step 0
    for s in steps:
        assert s.china_reserve_remaining <= prev + 1e-9, (
            f"t={s.t}: china_reserve_remaining increased from {prev:.2f} to {s.china_reserve_remaining:.2f}"
        )
        prev = s.china_reserve_remaining

    # (3) Never negative.
    for s in steps:
        assert s.china_reserve_remaining >= -1e-9, (
            f"t={s.t}: china_reserve_remaining went negative: {s.china_reserve_remaining:.4f}"
        )


# TOMBSTONE (2026-07-24): test_china_reserve_exhaustion_deepens_q3_vs_q2 removed.
# RETIRED for crisis-2.0, same category as the trough test (specs/06 §7): this test
# asserted a Q3>Q2 flip in the OLD-CLOCK Q2/Q3 calendar windows (days 35-125 / 126-217,
# relative to t=0=2026-02-25), premised on china_reserve_stock starting FRESH (the old
# 400 Mbbl placeholder) and depleting partway through that Q2/Q3 boundary. china_reserve_
# stock is now re-initialized to the crisis-2.0 depleted state (185.6 Mbbl, already ~54%
# drawn, per params.yaml) — exhaustion now occurs around day 116 of the crisis-2.0 clock,
# which falls inside the OLD Q2 window used here, not "inside Q3" as the test assumed. The
# resulting EASING-not-ACCEL flip this test now observes is the CORRECT consequence of a
# properly re-initialized, already-depleted pool — not a mechanism regression. A new test
# scoped to crisis-2.0's own re-initialized trajectory (and, if the calendar-window
# framing is kept at all, re-derived quarter boundaries relative to the new t=0) belongs
# in the Module 0 re-init build (Build order §8 step 4). Full test preserved at git tag
# v1.0-benign-wrap.


# ── IEA depleting-flow tests ──────────────────────────────────────────────────

@pytest.fixture
def params_iea(params: dict[str, float]) -> dict[str, float]:
    """params dict with IEA depleting params loaded from params.yaml."""
    from src.model import IEA_DEPLETING_REQUIRED
    raw = _load_raw_params(PARAMS_PATH)
    p = dict(params)
    _resolve_placeholders(raw, p, set(PLACEHOLDER_REQUIRED))
    # IEA_DEPLETING_REQUIRED params must all have sourced values (not null).
    missing = [k for k in IEA_DEPLETING_REQUIRED if k not in p]
    if missing:
        raise ValueError(f"IEA depleting params missing: {missing}")
    return p


def test_iea_depleting_no_double_count_at_t0(params_iea: dict[str, float], config: dict) -> None:
    """At t=0, total hidden supply with IEA depleting must equal out_of_model_supply.

    non_iea_bg + iea_flow_t0 = (oom - iea_draw) + iea_draw = oom.
    The constant baseline is REPLACED not layered.
    """
    result = run_simulation(
        params_iea,
        T_cal=5,
        dt=float(config["dt"]),
        p_mkt_mode="exogenous",
        exogenous_p_mkt=sanguine_series(params_iea["P0"], 5),
        include_hidden_supply=True,
        include_iea_depleting=True,
    )
    s0 = result.steps[0]
    # At t=0 the IEA ledger is full (remaining >> taper_cushion), so full rate flows.
    # Supply = commercial_supply + non_iea_bg + iea_strategic_draw = commercial + oom.
    # Supply without depleting: commercial_supply + oom.
    result_const = run_simulation(
        params_iea,
        T_cal=5,
        dt=float(config["dt"]),
        p_mkt_mode="exogenous",
        exogenous_p_mkt=sanguine_series(params_iea["P0"], 5),
        include_hidden_supply=True,
    )
    s0_const = result_const.steps[0]
    assert s0.S == pytest.approx(s0_const.S, abs=1e-6), (
        f"t=0 supply mismatch: IEA depleting S={s0.S:.4f} vs constant S={s0_const.S:.4f}. "
        "No-double-count requires these to be equal when ledger is full."
    )


def test_iea_committed_remaining_starts_at_stock(params_iea: dict[str, float], config: dict) -> None:
    """iea_committed_remaining at step 0 should be strictly less than iea_committed_stock
    by exactly one step's worth of draw (ledger depletes in the loop)."""
    result = run_simulation(
        params_iea,
        T_cal=5,
        dt=float(config["dt"]),
        p_mkt_mode="exogenous",
        exogenous_p_mkt=sanguine_series(params_iea["P0"], 5),
        include_hidden_supply=True,
        include_iea_depleting=True,
    )
    dt = float(config["dt"])
    expected_after_step0 = params_iea["iea_committed_stock"] - params_iea["iea_strategic_draw"] * dt
    assert result.steps[0].iea_committed_remaining == pytest.approx(expected_after_step0, abs=1e-4), (
        f"After step 0: iea_committed_remaining={result.steps[0].iea_committed_remaining:.4f}, "
        f"expected ~{expected_after_step0:.4f} (stock minus one full-rate step)"
    )


def test_iea_committed_remaining_monotone_nonneg(params_iea: dict[str, float], config: dict) -> None:
    """iea_committed_remaining must be monotonically non-increasing and never negative."""
    T_cal = int(config["T_cal"])
    result = run_simulation(
        params_iea,
        T_cal=T_cal,
        dt=float(config["dt"]),
        p_mkt_mode="exogenous",
        exogenous_p_mkt=sanguine_series(params_iea["P0"], T_cal),
        include_hidden_supply=True,
        include_iea_depleting=True,
    )
    prev = params_iea["iea_committed_stock"]
    for s in result.steps:
        assert s.iea_committed_remaining <= prev + 1e-9, (
            f"t={s.t}: iea_committed_remaining increased: {prev:.2f} → {s.iea_committed_remaining:.2f}"
        )
        assert s.iea_committed_remaining >= -1e-9, (
            f"t={s.t}: iea_committed_remaining negative: {s.iea_committed_remaining:.4f}"
        )
        prev = s.iea_committed_remaining


def test_iea_supply_lower_than_constant_after_exhaustion(
    params_iea: dict[str, float], config: dict
) -> None:
    """After the IEA committed stock exhausts, effective supply is strictly lower
    than the constant-offset run (by iea_strategic_draw mb/d).  This drives the
    Q4 step-down / second acceleration in the net draw.
    """
    T = int(config["T_cal"])
    sim_kwargs = dict(
        dt=float(config["dt"]), p_mkt_mode="exogenous",
        exogenous_p_mkt=sanguine_series(params_iea["P0"], T),
    )
    result_dep = run_simulation(
        params_iea, T_cal=T, include_hidden_supply=True, include_iea_depleting=True,
        **sim_kwargs,
    )
    result_const = run_simulation(
        params_iea, T_cal=T, include_hidden_supply=True,
        **sim_kwargs,
    )
    # Find first day where IEA ledger is effectively empty (<1 Mbbl)
    exh_day = next(
        (int(s.t) for s in result_dep.steps if s.iea_committed_remaining < 1.0),
        None,
    )
    assert exh_day is not None, "IEA committed stock did not exhaust within T_cal=365 days"

    # After exhaustion, depleting-run supply should be consistently < constant-run supply
    days_after = [s for s in result_dep.steps if s.t > exh_day + 10]
    const_by_day = {int(s.t): s.S for s in result_const.steps}
    for s in days_after[:30]:  # check first 30 post-exhaustion days
        s_const = const_by_day.get(int(s.t), float("nan"))
        assert s.S < s_const - 0.5, (
            f"t={s.t}: depleting S={s.S:.3f} not < constant S={s_const:.3f} "
            "after IEA exhaustion — supply reduction not propagating"
        )


# TOMBSTONE (2026-07-24, M0a build): test_iea_depleting_deepens_trough_vs_constant
# removed. RETIRED for the SAME reason as test_china_decomp_exhaustion_deepens_trough_vs_
# constant_offset above (see that tombstone for the full mechanism explanation): the
# crisis-2.0 baseline buffer is rate-limited (covered == R_available) continuously from
# day 0, making B(t)'s trajectory invariant to the IEA-depleting-vs-constant supply-side
# difference. Full test preserved at commit 898cb80 (pre-M0a).


def test_iea_and_china_decomp_run_together(params_iea: dict[str, float], config: dict) -> None:
    """With resized china_import_drop=3.2 (china_rd=1.6 at alpha=0.5) AND iea=1.8,
    both exhausting components fit within out_of_model_supply (4.7):
      non_china_non_iea_bg = 4.7 - 1.8 - 1.6 = 1.3 >= 0
    run_simulation must SUCCEED (no AssertionError) with both flags True.
    The old mutual-exclusivity guard is removed; this test replaces it.
    """
    from src.buffer import CHINA_DECOMP_PLACEHOLDER_REQUIRED
    from src.model import _resolve_placeholders, _load_raw_params
    raw = _load_raw_params(PARAMS_PATH)
    p = dict(params_iea)
    _resolve_placeholders(raw, p, CHINA_DECOMP_PLACEHOLDER_REQUIRED)
    T_cal = int(config["T_cal"])
    result = run_simulation(
        p,
        T_cal=T_cal,
        dt=float(config["dt"]),
        p_mkt_mode="exogenous",
        exogenous_p_mkt=sanguine_series(p["P0"], T_cal),
        include_hidden_supply=True,
        include_iea_depleting=True,
        include_china_decomposition=True,
    )
    assert len(result.steps) == int(config["T_cal"]) + 1
    # At t=0, total hidden supply must equal out_of_model_supply (no double-count).
    # non_china_non_iea_bg + china_step + iea_step = 1.3 + 1.6 + 1.8 = 4.7
    s0_unified = result.steps[0]
    assert math.isfinite(s0_unified.S)
    assert s0_unified.iea_committed_remaining < p["iea_committed_stock"] + 1e-6
    assert s0_unified.china_reserve_remaining < p["china_reserve_stock"] + 1e-6


def test_iea_depleting_q3_q4_acceleration(params_iea: dict[str, float], config: dict) -> None:
    """With resized china_import_drop=3.2, China exhausts at ~day 250 (Q4), not Q3.
    IEA taper begins ~day 188 (inside Q3). The net effect:
    - Q3>Q2 is NOT guaranteed from either mechanism alone in absolute terms
      (supply recovery dominates in Q3).
    - Q4 draw must be HIGHER in the IEA-depleting run than in the constant-IEA run
      (the second-acceleration signal, delta +1.5 mb/d).
    - IDENTIFICATION: IEA-only Q3>Q2 compared to unified Q3>Q2 to confirm both
      mechanisms jointly drive Q4, not Q3.
    """
    from src.buffer import CHINA_DECOMP_PLACEHOLDER_REQUIRED
    from src.model import _resolve_placeholders, _load_raw_params
    raw = _load_raw_params(PARAMS_PATH)

    sim_kw = dict(
        T_cal=int(config["T_cal"]),
        dt=float(config["dt"]),
        p_mkt_mode=str(config.get("p_mkt_mode", "futures_implied")),
        r_available_shape=str(config.get("r_available_shape", "linear")),
        lag_form=str(config.get("lag_form", "linear")),
        include_hidden_supply=True,
    )

    # Unified run (China + IEA)
    p_uni = dict(params_iea)
    _resolve_placeholders(raw, p_uni, CHINA_DECOMP_PLACEHOLDER_REQUIRED)
    res_uni  = run_simulation(p_uni, include_china_decomposition=True, include_iea_depleting=True, **sim_kw)
    # IEA-only (no China)
    res_iea  = run_simulation(params_iea, include_iea_depleting=True, **sim_kw)
    # Constant (no exhaustion)
    res_const = run_simulation(params_iea, **sim_kw)

    def avg_G(steps, qr: range) -> float:
        bd = {int(s.t): s.G for s in steps}
        v = [bd[d] for d in qr if d in bd]
        return sum(v)/len(v) if v else float("nan")

    # Q4 delta: depleting runs must draw MORE than constant (second acceleration)
    gq4_uni  = avg_G(res_uni.steps, _Q4_DAYS)
    gq4_iea  = avg_G(res_iea.steps, _Q4_DAYS)
    gq4_const = avg_G(res_const.steps, _Q4_DAYS)
    assert gq4_uni  > gq4_const, (
        f"Unified Q4 draw ({gq4_uni:.2f}) should exceed constant Q4 draw ({gq4_const:.2f})"
    )
    assert gq4_iea  > gq4_const, (
        f"IEA-only Q4 draw ({gq4_iea:.2f}) should exceed constant Q4 draw ({gq4_const:.2f})"
    )

    # Identification: IEA effect shows as DELTA vs constant (supply recovery
    # dominates absolute Q4 in EIA STEO path).
    gq3_iea = avg_G(res_iea.steps, _Q3_DAYS)
    gq2_iea = avg_G(res_iea.steps, _Q2_DAYS)
    gq4_iea_v   = avg_G(res_iea.steps,   _Q4_DAYS)
    gq4_const_v = avg_G(res_const.steps, _Q4_DAYS)
    assert gq4_iea_v > gq4_const_v, (
        f"IEA-only Q4 depleting ({gq4_iea_v:.2f}) should exceed constant Q4 "
        f"({gq4_const_v:.2f}): IEA exhaustion raises Q4 draw vs perpetual-IEA baseline."
    )
    assert math.isfinite(gq3_iea) and math.isfinite(gq2_iea)


def test_unified_no_double_count_at_t0(params_iea: dict[str, float], config: dict) -> None:
    """At t=0, unified run S must equal constant-IEA run S (both mechanisms full-rate,
    total hidden supply = out_of_model_supply in both cases)."""
    from src.buffer import CHINA_DECOMP_PLACEHOLDER_REQUIRED
    from src.model import _resolve_placeholders, _load_raw_params
    raw = _load_raw_params(PARAMS_PATH)
    p_uni = dict(params_iea)
    _resolve_placeholders(raw, p_uni, CHINA_DECOMP_PLACEHOLDER_REQUIRED)
    res_uni   = run_simulation(p_uni, T_cal=5, dt=1.0, p_mkt_mode="exogenous",
                               exogenous_p_mkt=sanguine_series(p_uni["P0"], 5),
                               include_hidden_supply=True,
                               include_china_decomposition=True,
                               include_iea_depleting=True)
    res_const = run_simulation(params_iea, T_cal=5, dt=1.0, p_mkt_mode="exogenous",
                               exogenous_p_mkt=sanguine_series(params_iea["P0"], 5),
                               include_hidden_supply=True)
    assert res_uni.steps[0].S == pytest.approx(res_const.steps[0].S, abs=1e-4), (
        f"Unified t=0 S={res_uni.steps[0].S:.4f} != constant S={res_const.steps[0].S:.4f}. "
        "Unified partition must equal out_of_model_supply at full rate."
    )


# TOMBSTONE (2026-07-24): test_china_exhaustion_moves_to_q4 removed. RETIRED for
# crisis-2.0, same category and same root cause as test_china_reserve_exhaustion_deepens_
# q3_vs_q2 above: this test asserted china_reserve_remaining stays positive throughout the
# OLD-CLOCK Q3 window (days 126-217), which held for the FRESH 400 Mbbl placeholder pool
# (exhaustion ~day 250) but does not hold for the crisis-2.0 re-initialized pool (185.6
# Mbbl, already ~54% drawn — exhaustion ~day 116, per params.yaml's china_reserve_stock
# rationale). Full test preserved at git tag v1.0-benign-wrap.


# --- M0b: scenario branches (specs/06 §2 Module 0 Corrections 2/3) ---


def test_apply_scenario_branch_rejects_unknown_branch(params: dict[str, float]) -> None:
    with pytest.raises(ValueError):
        apply_scenario_branch(params, "not_a_real_branch")


def test_apply_scenario_branch_does_not_mutate_input(params: dict[str, float]) -> None:
    original = dict(params)
    for branch in SCENARIO_BRANCHES:
        apply_scenario_branch(params, branch)
    assert params == original


def test_crisis2_baseline_T_holds_flat_at_T_now_crisis2(params: dict[str, float]) -> None:
    """crisis2_baseline: T must equal T_now_crisis2*T_prewar at t=0 AND stay
    exactly there for the whole run (demining_days overlaid to the
    recovery_onset_day sentinel — no old-clock deterioration/recovery curve,
    per the M0b baseline simplification, specs/06 §7)."""
    branch_params = apply_scenario_branch(params, "crisis2_baseline")
    expected_T = params["T_now_crisis2"] * params["T_prewar"]
    assert branch_params["T_init_mbd"] == pytest.approx(expected_T)
    for t in [0.0, 1.0, 100.0, 365.0]:
        assert throughput_T(t, branch_params) == pytest.approx(expected_T)


# TOMBSTONE (2026-08-11, coupling build C1, specs/06 §10): throughput_recovery
# (branch c) is RETIRED — see src/model.py:SCENARIO_BRANCHES's own tombstone
# comment and validation/escape_sweep.py's module docstring. The rejection is
# tested in tests/test_coupling_c1.py::test_throughput_recovery_branch_retired_raises.


def test_bab_al_mandab_closure_BP_holds_flat_at_residual(params: dict[str, float]) -> None:
    """bab_al_mandab_closure: BP must equal BP_adcop_leg + BP_yanbu_residual_blockade
    at t=0 AND stay there — the blockade HOLDS (BP does not ramp back toward
    the pre-blockade BP_ceiling=9.0), per specs/06 §2 Correction 3."""
    branch_params = apply_scenario_branch(params, "bab_al_mandab_closure")
    expected_BP = params["BP_adcop_leg"] + params["BP_yanbu_residual_blockade"]
    assert branch_params["BP_now"] == pytest.approx(expected_BP)
    for t in [0.0, 1.0, 100.0, 365.0]:
        assert bypass_BP(t, branch_params) == pytest.approx(expected_BP)


# TOMBSTONE (2026-08-11, coupling build C2, specs/06 §10 item 3):
# recovery_onset_day's full_de_escalation override is RETIRED —
# apply_scenario_branch no longer sets it; production restart timing now
# emerges from src.recovery.production_ramp_step's own corridor-state
# crossing detection (see tests/test_coupling_c2.py), not a scheduled day.
# demining_days itself is UNTOUCHED (sourced value) — it still gates stage 2
# of the two-stage corridor mechanism (throughput_T_two_stage), per C1
# (specs/06 §10), unaffected by C2's production-coupling change.
def test_full_de_escalation_does_not_override_recovery_onset_day(params: dict[str, float]) -> None:
    """full_de_escalation's overlay must NOT touch recovery_onset_day —
    the coupled-production mechanism (marker-driven, src.model.run_simulation)
    never reads it for a crisis2 branch; it stays at whatever params.yaml
    sourced (the >>T_cal sentinel, unused by this branch's own mechanism)."""
    branch_params = apply_scenario_branch(params, "full_de_escalation")
    assert branch_params["recovery_onset_day"] == pytest.approx(params["recovery_onset_day"])
    assert branch_params["demining_days"] == pytest.approx(params["demining_days"])


def test_bab_al_mandab_leg_decomposition_sums_to_BP_now(params: dict[str, float]) -> None:
    """BP_adcop_leg (Asia-robust, blockade-survives) + BP_yanbu_leg
    (pre-blockade, blockade-contingent) must sum EXACTLY to BP_now (8.8) —
    the decomposition partitions the sourced total, it doesn't invent one."""
    assert params["BP_adcop_leg"] + params["BP_yanbu_leg"] == pytest.approx(params["BP_now"])


def test_scenario_branches_pass_config_guard(params: dict[str, float]) -> None:
    """Every M0b scenario branch's overlay must still validate cleanly under
    the crisis-2.0 config guard (src.io.validate_config) — new params.yaml
    entries must not accidentally trip the removed-param guard, and the
    branches themselves carry no config-level keys the guard rejects."""
    from src.io import validate_config

    raw = _load_raw_params(PARAMS_PATH)
    base_config = load_config(CONFIG_PATH)
    for branch in SCENARIO_BRANCHES:
        overlaid = apply_scenario_branch(params, branch)
        assert overlaid  # overlay succeeded (no exception) for this branch
        config = dict(base_config)
        config["scenario_branch"] = branch
        config["p_mkt_mode"] = "exogenous"  # avoid the unrelated stale-futures-anchor guard
        validate_config(config, raw)  # must not raise


# --- Module 2: re-sourced crisis-2.0 futures anchors (specs/06 §2 Module 2, §8 step 5) ---


def test_futures_anchors_from_params_are_crisis2_clock(params: dict[str, float]) -> None:
    """The live params.yaml anchors must be the seven re-sourced crisis-2.0-clock
    points (day 0/1/6/8/14/15/18), sorted ascending, not the old benign-clock set.
    Day 0/1 (indices 5/6, added 2026-08-02) are PRIMARY EIA SPOT anchors,
    superseding the flat backfill from day 6 that used to run days 0-5 at
    the day-6 FUTURES-settlement price — see futures_anchor_price_5's own
    params.yaml rationale for the instrument-mismatch disclosure."""
    from src.model import futures_implied_anchors_from_params

    anchors = futures_implied_anchors_from_params(params)
    days = [a[0] for a in anchors]
    assert days == sorted(days)
    assert days == [0.0, 1.0, 6.0, 8.0, 14.0, 15.0, 18.0]
    assert anchors[0][1] == pytest.approx(74.46)
    assert anchors[-1][1] == pytest.approx(90.83)


def test_futures_anchors_flat_backfill_before_first_anchor(params: dict[str, float]) -> None:
    """Before day 0 (the crisis-2.0 init epoch itself, and now the FIRST real
    anchor — 2026-08-02 fix), the interpolator flat-backfills from that
    anchor's price (documented clamp behavior of
    src.price._piecewise_linear_price_path). t=0 IS the first anchor now, so
    this only tests the clamp trivially at the boundary; the meaningful
    former gap (days 0-5 flat-backfilling from day 6's $84.95) no longer
    exists — see test_futures_anchors_from_params_are_crisis2_clock."""
    from src.model import futures_implied_anchors_from_params
    from src.price import compute_p_mkt

    anchors = futures_implied_anchors_from_params(params)
    p_mkt_day0 = compute_p_mkt("futures_implied", 0, params["P0"], 0.0, params["P0"], 0.0, futures_anchors=anchors)
    assert p_mkt_day0 == pytest.approx(74.46)
    p_mkt_before_day0 = compute_p_mkt("futures_implied", -5, params["P0"], 0.0, params["P0"], 0.0, futures_anchors=anchors)
    assert p_mkt_before_day0 == pytest.approx(74.46)


def test_futures_anchors_flat_hold_beyond_last_anchor(params: dict[str, float]) -> None:
    """After day 18 (the most recent sourced anchor, as_of 2026-07-27), the
    interpolator flat-holds the last price — STALE-BEYOND that date until the
    next weekly re-source."""
    from src.model import futures_implied_anchors_from_params
    from src.price import compute_p_mkt

    anchors = futures_implied_anchors_from_params(params)
    p_mkt_day100 = compute_p_mkt("futures_implied", 100, params["P0"], 0.0, params["P0"], 0.0, futures_anchors=anchors)
    assert p_mkt_day100 == pytest.approx(90.83)


def test_live_config_price_star_form_is_isoelastic() -> None:
    """The live config.yaml must default to the crisis-2.0 isoelastic form,
    not the linear form retained for benign reproduction only."""
    config = load_config(CONFIG_PATH)
    assert config.get("price_star_form", "isoelastic") == "isoelastic"


# --- M2b: delta_D_price continuity (fresh-buffer-trap family, specs/06 §2 Module 2) ---


def test_delta_d_price_continuity_at_day_zero(params: dict[str, float], config: dict) -> None:
    """The crisis-2.0 init epoch carries 133 days of accumulated price-elastic
    demand destruction (delta_D_price_init, params.yaml, sourced from
    predictions/crisis2_init_state.json) — day 0 must evolve FROM there, not
    from a discontinuous 0.0 (same fresh-buffer-trap family as
    B_init/B_taper_ref). StepState records END-OF-DAY state (same convention
    as B: step0.B != B_init either — test_crisis2_init.py), so step0's exact
    value is delta_D_price_init advanced one lag_demand step, not the raw
    param itself; the key continuity property is that it is CLOSE to the
    init value and nowhere near 0."""
    result = run_simulation(
        params, T_cal=int(config["T_cal"]), dt=float(config["dt"]),
        p_mkt_mode="exogenous", exogenous_p_mkt=sanguine_series(params["P0"], int(config["T_cal"])),
    )
    s0 = result.steps[0]
    assert s0.delta_D_price != pytest.approx(0.0)
    assert s0.delta_D_price == pytest.approx(params["delta_D_price_init"], rel=0.05)


def test_delta_d_price_initially_converges_monotonically_toward_isoelastic_target(params: dict[str, float]) -> None:
    """At the live futures-implied day-0 price (~$84.95), the isoelastic
    demand-destruction target sits ABOVE the carried-forward init state
    (0.3553 mb/d) — UPDATED 2026-08-13 (P0 adjudication, $72 -> $66.60):
    a lower P0 widens the P_mkt/P0 ratio for the same P_mkt, raising the
    isoelastic target above where it sat under the old anchor and flipping
    this test's direction from decay to rise. The mechanism under test is
    unchanged (linear-approach-to-target, src/price.py:
    price_elastic_demand_destruction) — only which direction it approaches
    from moved, since delta_D_price_init is an independently-sourced
    snapshot echo (predictions/crisis2_init_state.json, computed under the
    old linear form/eia_steo price path) with no designed relationship to
    the live isoelastic target under any particular P0."""
    from src.price import price_elastic_demand_target

    effective_D_base = params["D_base"] - params.get("unmodeled_demand_rationing", 0.0)
    day0_p_mkt = 84.95
    target = price_elastic_demand_target(
        day0_p_mkt, params["P0"], effective_D_base, params["eps_h"], form="isoelastic"
    )
    assert target > params["delta_D_price_init"], (
        f"expected day-0 isoelastic target ({target:.4f}) above the carried init state "
        f"({params['delta_D_price_init']:.4f}) so the series rises initially"
    )

    T_cal = 10
    series = flat_price_series(day0_p_mkt, T_cal)
    result = run_simulation(
        params, T_cal=T_cal, dt=1.0,
        p_mkt_mode="exogenous", exogenous_p_mkt=series,
    )
    values = [s.delta_D_price for s in result.steps]
    expected_day0 = params["delta_D_price_init"] + (target - params["delta_D_price_init"]) / params["lag_demand"]
    assert values[0] == pytest.approx(expected_day0)
    assert values[0] > params["delta_D_price_init"], "already rising by the end of day 0"
    assert all(b >= a - 1e-12 for a, b in zip(values, values[1:])), "delta_D_price must rise monotonically toward the higher target over this short horizon"


# --- M2b: quantity-space headline decomposition (specs/06 §2 Module 2 part B) ---


def test_unavoidable_rationing_decomposition_sums_to_gap(params: dict[str, float], config: dict) -> None:
    """unavoidable_rationing(t) = gap(t) - R_available(t) - delta_D_price(t) must be
    an EXACT algebraic identity (no clipping): R_available + delta_D_price +
    unavoidable_rationing == G_raw, on every day."""
    result = run_simulation(
        params, T_cal=int(config["T_cal"]), dt=float(config["dt"]),
        p_mkt_mode="exogenous", exogenous_p_mkt=sanguine_series(params["P0"], int(config["T_cal"])),
    )
    for s in result.steps:
        assert s.R_available + s.delta_D_price + s.unavoidable_rationing == pytest.approx(s.G_raw, abs=1e-9)


# --- Hidden-supply configuration resolution (CLAUDE.md 2026-07-25) ---


def test_crisis2_config_defaults_hidden_supply_true(config: dict) -> None:
    """config.yaml's crisis2 default must be include_hidden_supply=true — the
    depleting ledgers are load-bearing, not an opt-in stress overlay."""
    assert config["scenario"] == "crisis2"
    assert config["include_hidden_supply"] is True


def test_supply_config_tag_names_the_configuration() -> None:
    """Every human-facing report line must be able to say which supply
    configuration produced it — the tag text must distinguish ON from OFF
    unambiguously (never a bare boolean or blank string)."""
    on_tag, off_tag = _supply_config_tag(True), _supply_config_tag(False)
    assert on_tag != off_tag
    assert "ON" in on_tag and "OFF" in off_tag


def test_hidden_supply_toggle_materially_changes_day0_gap(
    params_china: dict[str, float], config: dict,
) -> None:
    """Sanity check for the resolution: the ON and OFF configurations must
    not silently collapse to the same physical gap — if they ever did, the
    resolved default would be a no-op and the whole citation-labeling
    requirement moot."""
    T_cal = int(config["T_cal"])
    common = dict(
        T_cal=T_cal, dt=float(config["dt"]), p_mkt_mode="futures_implied",
        price_star_form="isoelastic",
    )
    result_off = run_simulation(params_china, include_hidden_supply=False, **common)
    result_on = run_simulation(
        params_china, include_hidden_supply=True, include_iea_depleting=True,
        include_china_decomposition=True, include_cape_routing=True, cape_stateful=True,
        **common,
    )
    gap_off = result_off.steps[0].G_raw - result_off.steps[0].R_available
    gap_on = result_on.steps[0].G_raw - result_on.steps[0].R_available
    assert gap_off != pytest.approx(gap_on), (
        "hidden_supply ON/OFF must produce materially different day-0 gaps"
    )


# --- Module 1 wiring (2026-07-27): SPR ledger + US balance, live pipeline ---


@pytest.fixture
def module1_params() -> dict[str, float]:
    """params with both Block A (cushion/political_reserve) and MODULE1
    (spr_taper_ref_level, spr_operational_minimum) null placeholders
    resolved to their band midpoints — mirrors main()'s own resolution,
    never a hardcoded stand-in value."""
    raw = _load_raw_params(PARAMS_PATH)
    p = load_params(PARAMS_PATH, required=SIMULATION_REQUIRED)
    _resolve_placeholders(raw, p, set(PLACEHOLDER_REQUIRED) | MODULE1_PLACEHOLDER_REQUIRED)
    return p


@pytest.fixture
def raw_params() -> dict:
    return _load_raw_params(PARAMS_PATH)


def test_module1_functions_reachable_from_src_model() -> None:
    """The 2026-07-27 latent-bug-grep finding: src.spr.run_spr_ledger and
    src.us_balance.run_us_balance were fully built and tested but reachable
    only from their own test files — src/model.py neither imported nor
    called either. Confirms the fix by inspecting src.model's own source for
    both call sites (a direct, literal reachability check, not just a
    behavioral proxy)."""
    import src.model as model_module

    source = inspect.getsource(model_module)
    assert "run_spr_ledger(" in source, "src.spr.run_spr_ledger is not called from src/model.py"
    assert "run_us_balance(" in source, "src.us_balance.run_us_balance is not called from src/model.py"
    assert "global_signal_from_steps(" in source, "src.us_balance.global_signal_from_steps is not called from src/model.py"


def test_run_module1_pipeline_wires_spr_into_us_balance(
    module1_params: dict[str, float], config: dict,
) -> None:
    """Functional companion to the reachability check above: SPR realized
    draws must actually reach the US balance ledger (src/us_balance.py's own
    identity form, 'IN FULL'), not merely be computed alongside it."""
    T_cal = 30
    dt = 1.0
    module0 = run_simulation(module1_params, T_cal=T_cal, dt=dt, p_mkt_mode="futures_implied")
    result = run_module1_pipeline(module1_params, module0, T_cal, dt, spr_scenario="spr_to_floor_max_rate")

    assert isinstance(result, Module1Result)
    assert len(result.spr_steps) == T_cal + 1
    assert len(result.us_balance_steps) == T_cal + 1
    assert len(result.global_signal) == T_cal + 1

    # spr_to_floor_max_rate draws at the full deliverable rate every day —
    # realized_draw must be > 0 and must show up in us_balance's own
    # delta_spr_supply field on the same day, unchanged.
    assert result.spr_steps[0].realized_draw > 0.0
    assert result.us_balance_steps[0].delta_spr_supply == pytest.approx(result.spr_steps[0].realized_draw)


def test_module1_global_signal_is_exposed_but_unconsumed(
    module1_params: dict[str, float],
) -> None:
    """Module 0's global_signal must be computed and exposed (the Module 4 /
    future-product-block interface), but us_balance_steps must NOT vary with
    it — the export-pull channel that would have consumed it was falsified
    and cut (specs/06 §7). Two Module-0 runs with materially different price
    paths (hence different global_signal) must produce IDENTICAL us_balance
    output, since exports/imports/production/refinery/adjustment are all
    exogenous constants independent of P_mkt."""
    T_cal = 30
    dt = 1.0
    calm = run_simulation(
        module1_params, T_cal=T_cal, dt=dt, p_mkt_mode="exogenous",
        exogenous_p_mkt=sanguine_series(module1_params["P0"], T_cal),
    )
    hot = run_simulation(
        module1_params, T_cal=T_cal, dt=dt, p_mkt_mode="exogenous",
        exogenous_p_mkt=flat_price_series(module1_params["P0"] * 3, T_cal),
    )
    result_calm = run_module1_pipeline(module1_params, calm, T_cal, dt)
    result_hot = run_module1_pipeline(module1_params, hot, T_cal, dt)

    assert any(
        a.price_pressure != pytest.approx(b.price_pressure)
        for a, b in zip(result_calm.global_signal, result_hot.global_signal)
    ), "test setup must actually produce different global_signal series"
    assert [s.C for s in result_calm.us_balance_steps] == [s.C for s in result_hot.us_balance_steps], (
        "us_balance output must be invariant to Module 0's global_signal — "
        "the export-pull channel that would consume it was cut (specs/06 §7)"
    )


def test_run_module1_pipeline_deterministic(module1_params: dict[str, float]) -> None:
    T_cal = 60
    dt = 1.0
    module0 = run_simulation(module1_params, T_cal=T_cal, dt=dt, p_mkt_mode="futures_implied")
    r1 = run_module1_pipeline(module1_params, module0, T_cal, dt)
    r2 = run_module1_pipeline(module1_params, module0, T_cal, dt)
    assert [s.L for s in r1.spr_steps] == [s.L for s in r2.spr_steps]
    assert [s.C for s in r1.us_balance_steps] == [s.C for s in r2.us_balance_steps]


# --- Item 3 (the centerpiece): reproduce the registered WPSR w/e 2026-07-24 ---


# TOMBSTONE (2026-07-29, WPSR grade-addendum-2 pass): test_wpsr_registration_reproduces_
# registered_figures RETIRED, not patched. Its premise — that generate_wpsr_registration_
# rows would reproduce predictions/2026-07-28-wpsr-registration.md (f19a91c) /
# predictions/2026-07-26-wpsr-registration-amendment.md (b2087a4) bit-for-bit, forever —
# assumed params.yaml would stay frozen after that registration was committed. It does
# not: eia_adjustment_term was upgraded from a derived two-week-average residual to a
# directly-sourced EIA figure, and transfers_to_crude_supply was added as its own
# identity term (src/us_balance.py), both legitimate, sourced fixes discovered from the
# week-ending-2026-07-24 primary data. Per the test's OWN stated instruction ("a mismatch
# means the two were computed from different inputs, which is itself a finding needing
# adjudication") — this IS that adjudication: the frozen .md files are correctly
# untouched (specs/06 §5 rule 3); the generator now correctly uses better inputs than
# were available when that registration was made, and its output for that past week is
# expected, deliberately, to no longer match. See test_wpsr_registration_rows_format/
# test_wpsr_registration_rows_are_deterministic below for what remains load-bearing
# (shape/determinism, not frozen historical values) about this function.

# UPDATE (2026-07-30, identity-versioning fix): this test's underlying guarantee --
# that the two registered files stay reproducible by code, not just describable in
# prose -- is RESTORED, not abandoned, by src/us_balance.py's identity versioning
# (weekly_balance_identity_residual_v1/_v2, IDENTITY_VERSION_CURRENT) plus
# tests/test_us_balance.py::test_v1_identity_reproduces_registered_figures. The
# retired test's mistake was pinning the CURRENT generator (always the latest
# identity version, reading LIVE params.yaml) against a PAST registration's frozen
# figures -- two things that were never guaranteed to stay in sync once params could
# legitimately move. The replacement test pins the EXPLICIT v1 code path against the
# registration's own frozen INPUT VALUES (literal constants copied from the .md
# files, not live params.yaml) -- a code-path stability test, which the old test
# never actually was, despite reading as one. See predictions/2026-07-30-identity-
# version-amendment.md for the full restoration writeup and the backfilled
# identity_version: v1 declaration for f19a91c/b2087a4.


def test_wpsr_registration_rows_are_deterministic(
    module1_params: dict[str, float], raw_params: dict,
) -> None:
    week_ending = datetime.date(2026, 7, 24)
    first = generate_wpsr_registration_rows(module1_params, raw_params, week_ending)
    second = generate_wpsr_registration_rows(module1_params, raw_params, week_ending)
    for path in REGISTRATION_SPR_PATHS:
        assert [(r.metric, r.central, r.band) for r in first[path]] == [
            (r.metric, r.central, r.band) for r in second[path]
        ]


def test_wpsr_registration_rows_format(module1_params: dict[str, float], raw_params: dict) -> None:
    rows_by_path = generate_wpsr_registration_rows(module1_params, raw_params, datetime.date(2026, 7, 24))
    for path, rows in rows_by_path.items():
        assert len(rows) == 3
        assert all(isinstance(r, WPSRWeekRow) for r in rows)
        metrics = {r.metric for r in rows}
        assert metrics == {"commercial_crude_delta_mbbl", "spr_delta_mbbl", "total_us_crude_delta_mbbl"}
        for r in rows:
            assert r.band[0] <= r.central <= r.band[1]
            assert r.week_ending == datetime.date(2026, 7, 24)


# --- All-reserves bracket gated to scenario="benign" only ---


def test_all_reserves_unavailable_under_crisis2(capsys: pytest.CaptureFixture) -> None:
    """LIVE-UNRESOLVED fix (2026-07-27): the all_reserves bracket
    (B_0_allreserves=3800 etc., a benign-era construct never epoch-aligned
    to crisis-2.0) must NOT print a stale figure under the live crisis2
    config — it must print an explicit UNAVAILABLE line instead."""
    main()
    out = capsys.readouterr().out
    assert "All-reserves upper bound:    UNAVAILABLE under scenario='crisis2'" in out
    assert "epoch-aligned" in out
    # Confirms no stale B(end)=... figure sneaks onto the same report line.
    all_reserves_line = next(line for line in out.splitlines() if "All-reserves upper bound" in line)
    assert "B(end)=" not in all_reserves_line


def test_all_reserves_still_runs_under_benign_scenario(module1_params: dict[str, float]) -> None:
    """The gate gates the REPORT, not the mechanism: apply_buffer_scope's
    'all_reserves' branch (and the params it needs) must still work — this
    is what would run under scenario='benign', confirming the gate is a
    scenario check in main(), not a removal of the mechanism itself."""
    from src.model import ALL_RESERVES_OVERRIDE_MAP, apply_buffer_scope

    all_reserves_params = apply_buffer_scope(module1_params, "all_reserves")
    for commercial_key, allreserves_key in ALL_RESERVES_OVERRIDE_MAP.items():
        assert all_reserves_params[commercial_key] == module1_params[allreserves_key]
    result = run_simulation(all_reserves_params, T_cal=30, dt=1.0, p_mkt_mode="futures_implied")
    assert len(result.steps) == 31


# --- P_star tag inheritance: no numeric $/bbl figure when tag is ordinal ---


def test_format_dollar_tagged_never_numeric_when_ordinal() -> None:
    """Structural print gate (M3 review): the tag alone decides whether a
    number can appear — no per-call-site suppression logic to get wrong."""
    ordinal_text = _format_dollar_tagged(98307.41, "ordinal")
    assert not re.search(r"\$[\d,]+\.\d\d", ordinal_text)
    assert _format_dollar_tagged(12.34, "cardinal") == "$12.34"


def test_main_never_prints_numeric_shortfall_when_ordinal(capsys: pytest.CaptureFixture) -> None:
    """FAILS if any human-facing output emits a numeric $/bbl figure for a
    P_star-derived quantity whose tag is ordinal. Exercises the real
    production path (main(), not a synthetic case): under the live crisis2
    baseline, P_star is ordinal at every reported day (CLAUDE.md prohibited
    citations), so peak_mispricing_shortfall and the Q3 shortfall lines must
    all come back as the 'ordinal (...)' text, never a $-figure — this is
    the exact bug (peak_mispricing_shortfall=$98307.41) this test guards."""
    main()
    out = capsys.readouterr().out
    peak_line = next(l for l in out.splitlines() if "peak_mispricing_shortfall=" in l)
    assert not re.search(r"peak_mispricing_shortfall=\$[\d,]+\.\d\d", peak_line)
    assert not re.search(r"Q3 (avg|peak) mispricing shortfall.*\$[\d,]+\.\d\d/bbl", out)
    assert not re.search(r"Q3 avg P_star.*:\s*\$[\d,]+\.\d\d\s*\[cardinal\]", out)
