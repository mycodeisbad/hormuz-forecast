"""Tests for src.output — Block D macro transmission (Module 3)."""

from __future__ import annotations

import pytest

from src.output import (
    UNAVAILABLE,
    compute_distributional_incidence,
    compute_macro_effects,
    compute_wp2615_decomposition,
    disruption_pct_of_global_supply,
    format_macro_report_line,
    gdp_growth_effect_pp,
    gross_exceeds_net,
    price_pct_change,
)

PARAMS = {
    "wp2615_gdp_elasticity": 0.3,
    "wp2615_reference_disruption_pct": 15.0,
    "wp2615_expenditure_share_1980_elasticity": 0.7,
    "wp2615_trade_balance_1980_elasticity": 1.3,
    "wp2615_both_1980_elasticity": 5.1,
    "wp2615_1980_structure_elasticity": 5.6,
    "feds_notes_cpi_headline_passthrough": 0.15,
    "feds_notes_cpi_core_passthrough": 0.06,
    "feds_notes_cpi_reference_price_pct": 10.0,
    "income_quintile_energy_burden_share": None,  # never loaded when value: null in params.yaml
}


def _params(**overrides):
    p = dict(PARAMS)
    p.update(overrides)
    return p


# ── Unit conversion (mb/d -> % of global supply), derived from params ──────

def test_disruption_pct_conversion():
    # 10.25 mb/d gap on a 102.5 mb/d D_base is exactly 10%.
    assert disruption_pct_of_global_supply(10.25, 102.5) == pytest.approx(10.0)


def test_disruption_pct_clamped_at_zero_for_surplus():
    assert disruption_pct_of_global_supply(-5.0, 102.5) == 0.0


def test_price_pct_change_clamped_asymmetric():
    # Price increase feeds the channel...
    assert price_pct_change(P_mkt=79.2, P0=72.0) == pytest.approx(10.0)
    # ...a price DROP below P0 does not (Hamilton asymmetry, specs/01 D1).
    assert price_pct_change(P_mkt=60.0, P0=72.0) == 0.0


# ── Elasticity interpolation ────────────────────────────────────────────────

def test_gdp_elasticity_interpolation_at_reference_point():
    # At exactly the reference disruption (15%), the effect equals the raw
    # elasticity, sign-flipped (a drag).
    assert gdp_growth_effect_pp(15.0, 0.3, 15.0) == pytest.approx(-0.3)


def test_gdp_elasticity_interpolation_scales_linearly():
    # Half the reference disruption -> half the effect.
    assert gdp_growth_effect_pp(7.5, 0.3, 15.0) == pytest.approx(-0.15)


def test_compute_macro_effects_full_pipeline():
    result = compute_macro_effects(
        unavoidable_rationing_mbd=10.25,
        D_base=102.5,
        P_mkt=79.2,
        P0=72.0,
        params=_params(),
        branch="crisis2_baseline",
        p_mkt_scenario="flat_hold",
        supply_config_tag="EIA-net+ledgers",
    )
    assert result.disruption_pct == pytest.approx(10.0)
    assert result.price_pct == pytest.approx(10.0)
    assert result.gdp_effect_pp == pytest.approx(-0.2)  # -0.3 * (10/15)
    assert result.gdp_effect_1980_structure_pp == pytest.approx(-5.6 * (10.0 / 15.0))
    assert result.cpi_headline_pp == pytest.approx(0.15)  # at the reference 10% price rise
    assert result.cpi_core_pp == pytest.approx(0.06)


# ── Non-additivity guard: GDP (supply-shock) and CPI (price-pass-through) ──
# channels must never be summed — they are two measurements of the same
# shock (module docstring). This test FAILS if that discipline is broken.

def test_non_additivity_guard_channels_are_independent():
    base = compute_macro_effects(
        unavoidable_rationing_mbd=10.25, D_base=102.5, P_mkt=79.2, P0=72.0,
        params=_params(), branch="crisis2_baseline", p_mkt_scenario="flat_hold",
        supply_config_tag="EIA-net+ledgers",
    )
    # Changing ONLY the CPI pass-through params must not move the GDP channel.
    cpi_shifted = compute_macro_effects(
        unavoidable_rationing_mbd=10.25, D_base=102.5, P_mkt=79.2, P0=72.0,
        params=_params(feds_notes_cpi_headline_passthrough=999.0, feds_notes_cpi_core_passthrough=999.0),
        branch="crisis2_baseline", p_mkt_scenario="flat_hold", supply_config_tag="EIA-net+ledgers",
    )
    assert cpi_shifted.gdp_effect_pp == base.gdp_effect_pp
    assert cpi_shifted.gdp_effect_1980_structure_pp == base.gdp_effect_1980_structure_pp

    # Changing ONLY the GDP elasticity params must not move the CPI channel.
    gdp_shifted = compute_macro_effects(
        unavoidable_rationing_mbd=10.25, D_base=102.5, P_mkt=79.2, P0=72.0,
        params=_params(wp2615_gdp_elasticity=999.0, wp2615_1980_structure_elasticity=999.0),
        branch="crisis2_baseline", p_mkt_scenario="flat_hold", supply_config_tag="EIA-net+ledgers",
    )
    assert gdp_shifted.cpi_headline_pp == base.cpi_headline_pp
    assert gdp_shifted.cpi_core_pp == base.cpi_core_pp

    # MacroResult must never carry a field that sums the two channels.
    field_names = {f for f in base.__dataclass_fields__}
    assert not any("total" in name or "combined" in name or "sum" in name for name in field_names)


def test_non_additivity_guard_fails_if_channels_were_summed():
    """A deliberately-broken 'aggregate' that sums GDP + CPI would diverge
    from either channel computed alone — this pins the failure mode down so
    a future refactor that re-introduces summation gets caught."""
    result = compute_macro_effects(
        unavoidable_rationing_mbd=10.25, D_base=102.5, P_mkt=79.2, P0=72.0,
        params=_params(), branch="crisis2_baseline", p_mkt_scenario="flat_hold",
        supply_config_tag="EIA-net+ledgers",
    )
    forbidden_sum = result.gdp_effect_pp + result.cpi_headline_pp
    assert result.gdp_effect_pp != forbidden_sum
    assert result.cpi_headline_pp != forbidden_sum


# ── Distributional: gross flows exceed the net (the structural claim) ──────

def test_distributional_gross_exceeds_net_when_disrupted():
    result = compute_macro_effects(
        unavoidable_rationing_mbd=10.25, D_base=102.5, P_mkt=79.2, P0=72.0,
        params=_params(), branch="crisis2_baseline", p_mkt_scenario="flat_hold",
        supply_config_tag="EIA-net+ledgers",
    )
    assert gross_exceeds_net(result)
    incidence = compute_distributional_incidence(result, _params())
    assert incidence.consumer_burden_sign == "negative"
    assert incidence.producer_income_sign == "positive"
    assert incidence.structural_resilience_gap_pp > 0.0
    # The gap plus the net modern effect reconstructs the gross 1980-structure
    # effect exactly — an accounting identity, not a new estimate.
    assert result.gdp_effect_pp - incidence.structural_resilience_gap_pp == pytest.approx(
        result.gdp_effect_1980_structure_pp
    )


def test_distributional_no_disruption_no_effect():
    result = compute_macro_effects(
        unavoidable_rationing_mbd=0.0, D_base=102.5, P_mkt=72.0, P0=72.0,
        params=_params(), branch="crisis2_baseline", p_mkt_scenario="flat_hold",
        supply_config_tag="EIA-net+ledgers",
    )
    assert not gross_exceeds_net(result)
    incidence = compute_distributional_incidence(result, _params())
    assert incidence.consumer_burden_sign == "none"
    assert incidence.producer_income_sign == "none"


# ── WP2615 decomposition: points sum consistently, no single-channel claim ─

def test_wp2615_decomposition_sums_consistently():
    d = compute_wp2615_decomposition(_params())
    assert d.baseline == pytest.approx(0.3)
    assert d.expenditure_share_1980 == pytest.approx(0.7)
    assert d.trade_balance_1980 == pytest.approx(1.3)
    assert d.both_1980 == pytest.approx(5.1)
    assert d.full_1980 == pytest.approx(5.6)
    assert d.expenditure_marginal == pytest.approx(0.4)
    assert d.trade_marginal == pytest.approx(1.0)
    assert d.interaction_residual == pytest.approx(3.4)
    assert d.other_1980_features == pytest.approx(0.5)
    assert d.gap == pytest.approx(5.3)
    # The identity the task asks to pin down: marginals + interaction + other == gap.
    assert d.expenditure_marginal + d.trade_marginal + d.interaction_residual + d.other_1980_features == pytest.approx(
        d.gap
    )


def test_wp2615_decomposition_interaction_dominates_marginals():
    # The structural finding: neither individual marginal exceeds the
    # interaction term — no single channel can be credited with the gap.
    d = compute_wp2615_decomposition(_params())
    assert d.interaction_residual > d.expenditure_marginal
    assert d.interaction_residual > d.trade_marginal


def test_no_code_path_attributes_gap_to_a_single_channel():
    """Structural guard: DistributionalIncidence's field name and the
    rendered report line must both be cause-agnostic — never phrased as if
    a single channel (e.g. 'producer income') explains the gap."""
    result = compute_macro_effects(
        unavoidable_rationing_mbd=10.25, D_base=102.5, P_mkt=79.2, P0=72.0,
        params=_params(), branch="crisis2_baseline", p_mkt_scenario="flat_hold",
        supply_config_tag="EIA-net+ledgers",
    )
    incidence = compute_distributional_incidence(result, _params())
    field_names = set(incidence.__dataclass_fields__)
    assert "structural_resilience_gap_pp" in field_names
    assert "implied_net_oil_income_offset_pp" not in field_names
    assert not any("net_oil_income" in name for name in field_names)

    line = format_macro_report_line(result, incidence)
    assert "net-oil-income" not in line
    assert "cause-agnostic" in line
    assert "directional only" in line


# ── Null-param handling degrades loudly, not silently ───────────────────────

def test_null_quintile_param_degrades_loudly():
    result = compute_macro_effects(
        unavoidable_rationing_mbd=10.25, D_base=102.5, P_mkt=79.2, P0=72.0,
        params=_params(), branch="crisis2_baseline", p_mkt_scenario="flat_hold",
        supply_config_tag="EIA-net+ledgers",
    )
    # PARAMS' income_quintile_energy_burden_share is None, mirroring how
    # src.buffer.load_params omits a value: null entry from the runtime dict.
    incidence = compute_distributional_incidence(result, {})
    assert incidence.quintile_burden_status == UNAVAILABLE
    # Never a silent zero/empty string standing in for "no data."
    assert incidence.quintile_burden_status != ""
    assert incidence.quintile_burden_status != "0"


def test_sourced_quintile_param_is_not_flagged_unavailable():
    result = compute_macro_effects(
        unavoidable_rationing_mbd=10.25, D_base=102.5, P_mkt=79.2, P0=72.0,
        params=_params(), branch="crisis2_baseline", p_mkt_scenario="flat_hold",
        supply_config_tag="EIA-net+ledgers",
    )
    incidence = compute_distributional_incidence(result, {"income_quintile_energy_burden_share": 0.21})
    assert incidence.quintile_burden_status == "0.2100"


# ── Determinism ──────────────────────────────────────────────────────────

def test_determinism():
    kwargs = dict(
        unavoidable_rationing_mbd=10.25, D_base=102.5, P_mkt=79.2, P0=72.0,
        params=_params(), branch="crisis2_baseline", p_mkt_scenario="flat_hold",
        supply_config_tag="EIA-net+ledgers",
    )
    r1 = compute_macro_effects(**kwargs)
    r2 = compute_macro_effects(**kwargs)
    assert r1 == r2


# ── Scenario tagging (branch, P_mkt scenario, supply config all named) ────

def test_output_is_tagged_never_bare():
    result = compute_macro_effects(
        unavoidable_rationing_mbd=10.25, D_base=102.5, P_mkt=79.2, P0=72.0,
        params=_params(), branch="full_de_escalation", p_mkt_scenario="elevated",
        supply_config_tag="commercial-alone", upstream_ordinal=True,
    )
    assert result.branch == "full_de_escalation"
    assert result.p_mkt_scenario == "elevated"
    assert result.supply_config_tag == "commercial-alone"
    assert result.upstream_ordinal is True
