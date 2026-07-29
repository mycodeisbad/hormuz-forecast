"""Tests for Module 0 re-init, part A — crisis-2.0 state initialization and
continuity (specs/06-us-crisis2-architecture.md §2 Module 0, M0a build,
2026-07-24). SOLE init-state source: predictions/crisis2_init_state.json
(model_state_at_epoch + overrides blocks — never the provenance block).

Every expectation here is DERIVED from params.yaml / the snapshot at test
time, never a hardcoded literal copied from a prior run — per CLAUDE.md's
standing rule that retired benign tests are not templates. p_mkt_mode is
always 'exogenous' with a fixture series (never 'futures_implied') so these
tests do not depend on the deliberately-blocked stale-futures-anchor guard
(src/io.py check 1b) — `make run` stays expected-blocked; only these
explicit-fixture test runs exercise the crisis-2.0 engine.
"""

from __future__ import annotations

import datetime
from pathlib import Path

import pytest

from src.buffer import CHINA_DECOMP_PLACEHOLDER_REQUIRED, PLACEHOLDER_REQUIRED
from src.model import (
    IEA_DEPLETING_REQUIRED,
    SIMULATION_REQUIRED,
    _load_raw_params,
    _resolve_placeholders,
    load_params,
    run_simulation,
)
from src.rationing import available_drawdown_rate
from src.recovery import cape_ledger_step
from tests.conftest import sanguine_series

ROOT = Path(__file__).resolve().parent.parent
PARAMS_PATH = ROOT / "params" / "params.yaml"

# The registered crisis-2.0 init-state snapshot (predictions/crisis2_init_state.json,
# model_state_at_epoch + overrides — read-only reference values, never edited here).
SNAPSHOT = {
    "B_commercial_buffer_mbbl": 1228.9843631745218,
    "R_available_mbd": 2.493025733129741,
    "P_gulf_mbd": 5.459354838709676,
    "T_throughput_mbd": 12.212809562698162,
    "BP_bypass_mbd": 9.0,
    "iea_committed_remaining_override_mbbl": 104.0,
    "china_reserve_remaining_mbbl": 185.59999999999823,
    "cape_remaining_mbbl": 84.73333333333335,
    "R_max": 7.0,
}

# Calendar convention (pinned 2026-07-24, specs/06 §2 Init epoch subsection):
# crisis-2.0 simulated day t = 2026-07-09 + t. 2026-07-08 is the epoch's own
# reference date (the snapshot's CLOSING balance); day 0's simulated step is
# the first day of NEW flow acting on that balance, i.e. 2026-07-09.
CRISIS2_DAY0_CALENDAR_DATE = datetime.date(2026, 7, 9)


def crisis2_calendar_date(model_day: float) -> datetime.date:
    return CRISIS2_DAY0_CALENDAR_DATE + datetime.timedelta(days=round(model_day))


@pytest.fixture
def params() -> dict[str, float]:
    raw = _load_raw_params(PARAMS_PATH)
    p = load_params(PARAMS_PATH, required=SIMULATION_REQUIRED | IEA_DEPLETING_REQUIRED)
    _resolve_placeholders(raw, p, set(PLACEHOLDER_REQUIRED) | CHINA_DECOMP_PLACEHOLDER_REQUIRED)
    return p


def _sim_kwargs(params: dict[str, float], T_cal: int) -> dict:
    return dict(
        T_cal=T_cal, dt=1.0, p_mkt_mode="exogenous",
        exogenous_p_mkt=sanguine_series(params["P0"], T_cal),
    )


# --- Calendar convention ---


def test_day0_calendar_date_is_jul9() -> None:
    """Crisis-2.0 model day 0 must map to 2026-07-09, not 2026-07-08 (the
    epoch's own reference/closing-balance date) — pinned 2026-07-24,
    specs/06 §2 Init epoch subsection."""
    assert crisis2_calendar_date(0) == datetime.date(2026, 7, 9)
    assert crisis2_calendar_date(1) == datetime.date(2026, 7, 10)


# --- Item 1: fresh-buffer-trap param split ---


def test_B_init_and_B_taper_ref_are_distinct_params(params: dict[str, float]) -> None:
    """B_init (starting level, depleted) and B_taper_ref (taper denominator,
    pre-crisis full) must be DIFFERENT values — if they were ever
    accidentally set equal to the depleted level, that IS the fresh-buffer
    trap this split exists to prevent."""
    assert params["B_init"] == pytest.approx(SNAPSHOT["B_commercial_buffer_mbbl"])
    assert params["B_taper_ref"] == pytest.approx(1800.0)
    assert params["B_taper_ref"] > params["B_init"], (
        "B_taper_ref must exceed the depleted B_init — a full-tank reference "
        "cannot be smaller than the current depleted level"
    )


def test_R_available_at_init_avoids_fresh_buffer_trap(params: dict[str, float]) -> None:
    """THE fresh-buffer-trap regression guard: R_available computed with
    B_prev=B_init and B_ref=B_taper_ref must be close to the snapshot's
    documented ~2.49 mb/d — and, the substantive claim, nowhere NEAR
    R_max=7.0 (which is what a B_ref=B_init trap would silently produce,
    since it would read the depleted level as 100% of its own reference)."""
    R_avail = available_drawdown_rate(
        params["B_init"], params["B_floor_physical"] + params["political_reserve"],
        params["R_max"], params["cushion"],
        shape="linear", B_ref=params["B_taper_ref"],
    )
    # NOT 7 (R_max) — the fresh-buffer-trap failure mode.
    assert R_avail < 3.5, (
        f"R_available={R_avail:.4f} is suspiciously close to R_max={params['R_max']} "
        "— check B_ref is B_taper_ref (1800), not B_init (the depleted level)"
    )
    # Close to (not bit-identical to) the snapshot's 2.493025733129741: the
    # snapshot's R_available was computed using the OLD benign run's
    # old-clock-day-132 B_prev (one day's draw ABOVE B_init, since B_init IS
    # that run's day-133 CLOSING level) — so an exact match is not expected;
    # see this test module's docstring and specs/06 §2 for the day-alignment
    # discussion. Tolerance set from that explained mechanism, not fitted.
    assert R_avail == pytest.approx(SNAPSHOT["R_available_mbd"], abs=0.05)


def test_all_reserves_scope_unaffected_by_split(params: dict[str, float]) -> None:
    """apply_buffer_scope('all_reserves') must drop any leaked B_init/
    B_taper_ref keys so the all_reserves bracket's own single B_0_allreserves
    reference governs both roles, unaffected by the commercial-scope split."""
    from src.model import apply_buffer_scope

    scoped = apply_buffer_scope(params, "all_reserves")
    assert "B_init" not in scoped
    assert "B_taper_ref" not in scoped
    assert scoped["B_0"] == pytest.approx(params["B_0_allreserves"])


# --- Item 2: crisis-2.0 initial ledgers from the snapshot ---


def test_initial_ledger_values_match_snapshot(params: dict[str, float]) -> None:
    assert params["BL_stock_0"] == pytest.approx(0.0)
    assert params["iea_committed_stock"] == pytest.approx(
        SNAPSHOT["iea_committed_remaining_override_mbbl"]
    )
    assert params["china_reserve_stock"] == pytest.approx(
        SNAPSHOT["china_reserve_remaining_mbbl"], rel=1e-9
    )
    assert params["cape_remaining"] == pytest.approx(
        SNAPSHOT["cape_remaining_mbbl"], rel=1e-9
    )
    assert params["cape_new_loadings"] == pytest.approx(0.0)


def test_cape_ledger_self_extinguishes_never_negative(params: dict[str, float]) -> None:
    """cape_ledger_step, iterated daily from cape_remaining, must reach
    exactly 0 and never go negative, at the day derived from params (no
    hardcoded date)."""
    rate = params["cape_routing_mbbl"] / params["cape_arrival_duration_days"]
    expected_exhaustion_day = params["cape_remaining"] / rate

    remaining = params["cape_remaining"]
    day = 0
    seen_zero_day = None
    while day < 400:
        remaining, flow = cape_ledger_step(
            remaining, params["cape_routing_mbbl"], params["cape_arrival_duration_days"], 1.0
        )
        assert remaining >= 0.0
        if remaining == 0.0 and seen_zero_day is None:
            seen_zero_day = day + 1
            break
        day += 1

    assert seen_zero_day is not None, "cape ledger never reached exactly 0 within 400 days"
    assert seen_zero_day == pytest.approx(expected_exhaustion_day, abs=1.0)


def test_cape_ledger_new_loadings_cannot_increase_it(params: dict[str, float]) -> None:
    """No mechanism in cape_ledger_step can raise cape_remaining — the
    'new loadings hard-zero' property, at the ledger level (the config
    validation guard, src/io.py check 4, enforces the same thing at the
    config layer)."""
    remaining = params["cape_remaining"]
    for _ in range(10):
        remaining, _ = cape_ledger_step(
            remaining, params["cape_routing_mbbl"], params["cape_arrival_duration_days"], 1.0
        )
    assert remaining <= params["cape_remaining"]


# --- Item 3: recovery/supply state at init ---


def test_recovery_onset_day_is_void_in_baseline(params: dict[str, float]) -> None:
    """The crisis-2.0 baseline must assume NO production recovery — the
    conservative default. recovery_onset_day must sit beyond the model
    horizon (T_cal from config, checked structurally: >> any plausible
    T_cal) so P_gulf's fast/slow recovery terms never activate."""
    assert params["recovery_onset_day"] > 365.0


def test_day0_supply_state_matches_snapshot(params: dict[str, float]) -> None:
    """A 1-day crisis-2.0 run's day-0 P_gulf must reproduce the snapshot
    EXACTLY — a direct day-0 anchor override (P_gulf_init), not a derived
    quantity. T and BP are checked SEPARATELY via T_init_mbd/BP_init (see
    test_T_split_continuity_vs_forward_looking and
    test_BP_split_continuity_vs_forward_looking below) — both splits correct
    the SAME class of evidence-hierarchy inversion (specs/06 §6):
    throughput_T's own forward-looking t=0 anchor is T_now_crisis2*T_prewar
    (sourced), and bypass_BP's is BP_now (8.8, sourced Yanbu+ADCOP) — NEITHER
    is the snapshot's model-state figure."""
    result = run_simulation(params, **_sim_kwargs(params, T_cal=0), include_cape_routing=True, cape_stateful=True)
    step0 = result.steps[0]
    assert step0.P_gulf == pytest.approx(SNAPSHOT["P_gulf_mbd"])


def test_T_split_continuity_vs_forward_looking(params: dict[str, float]) -> None:
    """T_init_mbd (continuity-only) must equal the snapshot's model-state T;
    T_now_crisis2*T_prewar (forward-looking, throughput_T's actual t=0
    anchor as of the 2026-07-29 evidence-hierarchy-inversion fix, specs/06
    §6) must be the SOURCED corridor-observation figure — the two are
    deliberately different values (~12x apart), not a bug."""
    assert params["T_init_mbd"] == pytest.approx(SNAPSHOT["T_throughput_mbd"])
    sourced_T = params["T_now_crisis2"] * params["T_prewar"]

    result = run_simulation(params, **_sim_kwargs(params, T_cal=0), include_cape_routing=True, cape_stateful=True)
    step0 = result.steps[0]
    assert step0.T == pytest.approx(sourced_T)
    assert step0.T != pytest.approx(params["T_init_mbd"])


def test_BP_split_continuity_vs_forward_looking(params: dict[str, float]) -> None:
    """BP_init (continuity-only) must equal the snapshot's model-state BP;
    BP_now (forward-looking, bypass_BP's actual t=0 anchor) must be the
    RESTORED sourced Yanbu+ADCOP figure — the two are deliberately
    different values, not a bug."""
    assert params["BP_init"] == pytest.approx(SNAPSHOT["BP_bypass_mbd"])
    assert params["BP_now"] == pytest.approx(8.8)

    result = run_simulation(params, **_sim_kwargs(params, T_cal=0), include_cape_routing=True, cape_stateful=True)
    step0 = result.steps[0]
    assert step0.BP == pytest.approx(params["BP_now"])
    assert step0.BP != pytest.approx(params["BP_init"])


# --- Item 5: THE CONTINUITY TEST (acceptance gate) ---


def test_continuity_day0_reproduces_snapshot_state(params: dict[str, float]) -> None:
    """ACCEPTANCE GATE: a crisis-2.0 run at t=0 must reproduce the snapshot
    state: B, R_available (NOT R_max=7 — the fresh-buffer trap), and every
    initial ledger balance, all in one place as the single load-bearing
    continuity check for this build."""
    result = run_simulation(
        params, **_sim_kwargs(params, T_cal=0),
        include_hidden_supply=True, include_iea_depleting=True,
        include_china_decomposition=True, include_cape_routing=True, cape_stateful=True,
    )
    step0 = result.steps[0]

    # R_available: NOT R_max (the trap), close to (not identical to, see
    # test_R_available_at_init_avoids_fresh_buffer_trap for the explained gap).
    assert step0.R_available < params["R_max"] - 3.0
    assert step0.R_available == pytest.approx(SNAPSHOT["R_available_mbd"], abs=0.05)

    # Ledger balances: opening levels this run started from.
    assert params["B_init"] == pytest.approx(SNAPSHOT["B_commercial_buffer_mbbl"])
    assert params["BL_stock_0"] == pytest.approx(0.0)
    assert params["iea_committed_stock"] == pytest.approx(104.0)
    assert params["china_reserve_stock"] == pytest.approx(185.6, abs=0.01)
    assert params["cape_remaining"] == pytest.approx(84.7333, abs=0.001)

    # Supply-state day-0 anchors, exact.
    assert step0.P_gulf == pytest.approx(SNAPSHOT["P_gulf_mbd"])
    # T and BP: continuity reads T_init_mbd/BP_init (the snapshot's
    # model-state figures) directly from params, NOT from the simulated
    # step — throughput_T's/bypass_BP's own forward-looking t=0 anchors are
    # the sourced T_now_crisis2*T_prewar and BP_now (8.8) respectively,
    # deliberately different values after the T split (2026-07-29) and BP
    # split (2026-07-24), both specs/06 §6 evidence-hierarchy-inversion
    # fixes. See test_T_split_continuity_vs_forward_looking and
    # test_BP_split_continuity_vs_forward_looking for the dedicated checks.
    assert params["T_init_mbd"] == pytest.approx(SNAPSHOT["T_throughput_mbd"])
    assert params["BP_init"] == pytest.approx(SNAPSHOT["BP_bypass_mbd"])


# --- Conservation: every ledger integrates draws to level change; no negative stocks ---


def test_no_negative_stocks_across_all_ledgers(params: dict[str, float]) -> None:
    result = run_simulation(
        params, **_sim_kwargs(params, T_cal=200),
        include_hidden_supply=True, include_iea_depleting=True,
        include_china_decomposition=True, include_cape_routing=True, cape_stateful=True,
    )
    for s in result.steps:
        assert s.B >= 0.0
        assert s.BL_stock >= 0.0
        assert s.iea_committed_remaining >= 0.0
        assert s.china_reserve_remaining >= 0.0
        assert s.cape_remaining >= 0.0


def test_iea_ledger_conservation(params: dict[str, float]) -> None:
    """Cumulative IEA flow drawn must equal the level change (no leakage)."""
    result = run_simulation(
        params, **_sim_kwargs(params, T_cal=100),
        include_hidden_supply=True, include_iea_depleting=True,
    )
    remaining_series = [params["iea_committed_stock"]] + [s.iea_committed_remaining for s in result.steps]
    level_change = remaining_series[0] - remaining_series[-1]
    # Reconstruct daily draws from consecutive remaining differences (dt=1).
    total_drawn = sum(remaining_series[i] - remaining_series[i + 1] for i in range(len(remaining_series) - 1))
    assert total_drawn == pytest.approx(level_change, abs=1e-6)


def test_china_ledger_conservation(params: dict[str, float]) -> None:
    result = run_simulation(
        params, **_sim_kwargs(params, T_cal=100),
        include_hidden_supply=True, include_china_decomposition=True,
    )
    remaining_series = [params["china_reserve_stock"]] + [s.china_reserve_remaining for s in result.steps]
    level_change = remaining_series[0] - remaining_series[-1]
    total_drawn = sum(remaining_series[i] - remaining_series[i + 1] for i in range(len(remaining_series) - 1))
    assert total_drawn == pytest.approx(level_change, abs=1e-6)


def test_cape_ledger_conservation_in_full_run(params: dict[str, float]) -> None:
    result = run_simulation(
        params, **_sim_kwargs(params, T_cal=200),
        include_cape_routing=True, cape_stateful=True,
    )
    remaining_series = [params["cape_remaining"]] + [s.cape_remaining for s in result.steps]
    level_change = remaining_series[0] - remaining_series[-1]
    total_drawn = sum(remaining_series[i] - remaining_series[i + 1] for i in range(len(remaining_series) - 1))
    assert total_drawn == pytest.approx(level_change, abs=1e-6)


# --- Item 4: exhaustion clocks, RE-DERIVED from params, no hardcoded dates ---


def test_china_exhaustion_day_derived_and_simulated(params: dict[str, float]) -> None:
    """China exhaustion ~day 116 (185.6 / 1.6, band via alpha). China's
    depleting mechanism has NO taper (unlike IEA), so the simulated
    exhaustion day should closely match the naive division."""
    china_reserve_draw_rate = (1.0 - params["alpha"]) * params["china_import_drop"]
    naive_day = params["china_reserve_stock"] / china_reserve_draw_rate

    result = run_simulation(
        params, **_sim_kwargs(params, T_cal=200),
        include_hidden_supply=True, include_china_decomposition=True,
    )
    exhaustion_day = next(
        (s.t for s in result.steps if s.china_reserve_remaining <= 0.0), None
    )
    assert exhaustion_day is not None, "china ledger never exhausted within 200 days"
    assert exhaustion_day == pytest.approx(naive_day, abs=2.0)
    # Calendar date, per the 2026-07-09+t convention — ~2026-11-02.
    assert crisis2_calendar_date(naive_day) == datetime.date(2026, 11, 2)


def test_iea_naive_exhaustion_day_derived(params: dict[str, float]) -> None:
    """IEA naive exhaustion ~day 58 (104 / 1.8), BEFORE taper-cushion
    effects — derived from params, not hardcoded. This is a REFERENCE
    figure only; see test_iea_taper_extends_exhaustion_beyond_naive_estimate
    for why the model's actual simulated exhaustion is later."""
    naive_day = params["iea_committed_stock"] / params["iea_strategic_draw"]
    assert naive_day == pytest.approx(104.0 / 1.8)
    assert 50.0 < naive_day < 65.0  # sanity band around the documented ~58
    # Calendar date, per the 2026-07-09+t convention — ~2026-09-05.
    assert crisis2_calendar_date(naive_day) == datetime.date(2026, 9, 5)


def test_iea_taper_extends_exhaustion_beyond_naive_estimate(params: dict[str, float]) -> None:
    """IEA's taper (taper_frac = remaining/iea_taper_cushion once remaining
    < iea_taper_cushion) means the ledger has NOT actually reached zero by
    the naive pre-taper day (~58) — the taper slows the final approach.
    This is the substantive claim behind item 4's 'before taper-cushion
    effects' caveat: the naive division is a reference, not a simulated
    outcome."""
    naive_day = params["iea_committed_stock"] / params["iea_strategic_draw"]
    result = run_simulation(
        params, **_sim_kwargs(params, T_cal=int(naive_day) + 5),
        include_hidden_supply=True, include_iea_depleting=True,
    )
    remaining_at_naive_day = result.steps[int(naive_day)].iea_committed_remaining
    assert remaining_at_naive_day > 0.0, (
        f"IEA ledger already exhausted by the naive day {naive_day:.1f} "
        "(remaining={remaining_at_naive_day}) — taper should have slowed "
        "the final approach, extending exhaustion beyond the naive estimate"
    )


def test_cape_end_day_derived_and_matches_82(params: dict[str, float]) -> None:
    """Cape end ~day 82, derived from cape_remaining / (cape_routing_mbbl /
    cape_arrival_duration_days) — not hardcoded."""
    rate = params["cape_routing_mbbl"] / params["cape_arrival_duration_days"]
    day = params["cape_remaining"] / rate
    assert day == pytest.approx(82.0, abs=0.5)
    # Calendar date, per the 2026-07-09+t convention — ~2026-09-29.
    assert crisis2_calendar_date(day) == datetime.date(2026, 9, 29)
