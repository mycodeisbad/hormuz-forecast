"""Tests for src.io — data loading with as_of discipline, and the crisis-2.0
config load-time validation guard (specs/06-us-crisis2-architecture.md §2
"Config validation guard", Decisions §9 D5).
"""

from pathlib import Path

import pytest
import yaml

from src.io import ConfigValidationError, validate_config

ROOT = Path(__file__).resolve().parent.parent
PARAMS_PATH = ROOT / "params" / "params.yaml"

# Fresh-marked futures_anchor_vintage fixture — for tests exercising checks
# other than the stale-futures-anchor guard (check 1b), so futures_implied
# passes that check and the test actually reaches the check under test.
FRESH_VINTAGE_RAW_PARAMS = {
    "futures_anchor_vintage": {"anchors_valid_for_scenario": ["benign", "crisis2"]},
}

# The nine metadata fields every params.yaml entry must carry, per that file's
# own header comment (value/unit/band/source/as_of/rationale/confidence, plus
# the two observability axes). observability_note is explicitly optional
# ("free text, only where the nuance matters") and is NOT required here.
REQUIRED_PARAM_FIELDS = {
    "value", "unit", "band", "source", "as_of",
    "rationale", "confidence", "observability", "market_priced",
}


@pytest.fixture
def raw_params() -> dict:
    with open(PARAMS_PATH, encoding="utf-8") as f:
        return yaml.safe_load(f)


# --- Guard check 1: void-anchor guard ---


def test_guard_rejects_eia_steo_mode() -> None:
    with pytest.raises(ConfigValidationError):
        validate_config({"scenario": "crisis2", "p_mkt_mode": "eia_steo"}, {})


def test_guard_rejects_converge_mode() -> None:
    with pytest.raises(ConfigValidationError):
        validate_config({"scenario": "crisis2", "p_mkt_mode": "converge"}, {})


def test_guard_rejects_sanguine_mode() -> None:
    """'sanguine' DEMOTED to test-only fixture 2026-07-24 (specs/06 §4 flag
    resolution) — CUT from production like eia_steo/converge, same guard."""
    with pytest.raises(ConfigValidationError):
        validate_config({"scenario": "crisis2", "p_mkt_mode": "sanguine"}, {})


def test_guard_accepts_futures_implied_mode() -> None:
    validate_config(
        {"scenario": "crisis2", "p_mkt_mode": "futures_implied", "cape_new_loadings": 0.0},
        FRESH_VINTAGE_RAW_PARAMS,
    )


# --- Guard check 1b: stale-futures-anchor guard ---


def test_guard_rejects_futures_implied_under_crisis2_with_stale_anchors() -> None:
    """futures_anchor_vintage.anchors_valid_for_scenario = ['benign'] (the live
    params.yaml state pending re-sourcing) must reject futures_implied under
    crisis2."""
    with pytest.raises(ConfigValidationError):
        validate_config(
            {"scenario": "crisis2", "p_mkt_mode": "futures_implied", "cape_new_loadings": 0.0},
            {"futures_anchor_vintage": {"anchors_valid_for_scenario": ["benign"]}},
        )


def test_guard_rejects_futures_implied_under_crisis2_with_missing_vintage_metadata() -> None:
    """Absent futures_anchor_vintage entry entirely must fail closed, not open."""
    with pytest.raises(ConfigValidationError):
        validate_config(
            {"scenario": "crisis2", "p_mkt_mode": "futures_implied", "cape_new_loadings": 0.0},
            {},
        )


def test_guard_accepts_futures_implied_under_benign_regardless_of_vintage() -> None:
    """The stale-futures-anchor guard is scoped like check 1 (non-benign only) —
    benign legitimately used futures_implied-shaped anchors at their native
    vintage, so it's exempt same as the void-anchor guard."""
    validate_config(
        {
            "T_cal": 365, "dt": 1, "seed": 42, "scenario": "benign",
            "p_mkt_mode": "futures_implied", "r_available_shape": "linear",
            "lag_form": "linear", "buffer_scope": "commercial",
            "include_hidden_supply": False,
        },
        {"futures_anchor_vintage": {"anchors_valid_for_scenario": ["benign"]}},
    )


def test_guard_accepts_futures_implied_under_crisis2_once_anchors_resourced() -> None:
    """Once a re-sourcing task updates anchors_valid_for_scenario to cover
    crisis2, the guard opens back up — data-driven, not a hardcoded scenario
    list."""
    validate_config(
        {"scenario": "crisis2", "p_mkt_mode": "futures_implied", "cape_new_loadings": 0.0},
        {"futures_anchor_vintage": {"anchors_valid_for_scenario": ["benign", "crisis2"]}},
    )


# --- Guard check 1c: linear-form guard (Module 2) ---


def test_guard_rejects_linear_price_star_form_under_crisis2() -> None:
    with pytest.raises(ConfigValidationError):
        validate_config(
            {
                "scenario": "crisis2", "p_mkt_mode": "futures_implied",
                "cape_new_loadings": 0.0, "price_star_form": "linear",
            },
            FRESH_VINTAGE_RAW_PARAMS,
        )


def test_guard_accepts_isoelastic_price_star_form_under_crisis2() -> None:
    validate_config(
        {
            "scenario": "crisis2", "p_mkt_mode": "futures_implied",
            "cape_new_loadings": 0.0, "price_star_form": "isoelastic",
        },
        FRESH_VINTAGE_RAW_PARAMS,
    )


def test_guard_defaults_price_star_form_to_isoelastic_when_absent() -> None:
    """A crisis2 config that omits price_star_form entirely must not be
    rejected — the guard's default (isoelastic) is the safe value."""
    validate_config(
        {"scenario": "crisis2", "p_mkt_mode": "futures_implied", "cape_new_loadings": 0.0},
        FRESH_VINTAGE_RAW_PARAMS,
    )


def test_guard_check_1c_exempts_benign_scenario() -> None:
    """The linear-form guard is scoped like checks 1/1b (non-benign only) —
    the frozen v1.0-benign-wrap config never carries a price_star_form key at
    all (scope guard, check 3, already rejects any extra benign key), so this
    just confirms check 1c itself never fires for scenario='benign'."""
    validate_config(
        {
            "T_cal": 365, "dt": 1, "seed": 42, "scenario": "benign",
            "p_mkt_mode": "eia_steo", "r_available_shape": "linear",
            "lag_form": "linear", "buffer_scope": "commercial",
            "include_hidden_supply": False,
        },
        {},
    )


# --- Guard check 2: removed-param guard ---


def test_guard_rejects_cut_param_under_crisis2() -> None:
    with pytest.raises(ConfigValidationError):
        validate_config(
            {"scenario": "crisis2", "p_mkt_mode": "futures_implied", "cape_new_loadings": 0.0},
            {**FRESH_VINTAGE_RAW_PARAMS, "epsilon": {"value": 0.05}},
        )


def test_guard_ignores_cut_param_under_benign() -> None:
    """The removed-param guard is crisis2-scoped only — a benign params.yaml
    snapshot (e.g. checked out at the tag) legitimately still has these keys."""
    validate_config(
        {
            "T_cal": 365, "dt": 1, "seed": 42, "scenario": "benign",
            "p_mkt_mode": "eia_steo", "r_available_shape": "linear",
            "lag_form": "linear", "buffer_scope": "commercial",
            "include_hidden_supply": False,
        },
        {"epsilon": {"value": 0.05}},
    )


# --- Guard check 3: scope guard ---


def test_guard_rejects_crisis2_key_under_benign_scenario() -> None:
    with pytest.raises(ConfigValidationError):
        validate_config(
            {
                "T_cal": 365, "dt": 1, "seed": 42, "scenario": "benign",
                "p_mkt_mode": "eia_steo", "r_available_shape": "linear",
                "lag_form": "linear", "buffer_scope": "commercial",
                "include_hidden_supply": False,
                "cape_new_loadings": 0.0,  # crisis-2.0-only key — must not leak into benign
            },
            {},
        )


def test_guard_accepts_exact_frozen_benign_config() -> None:
    """The exact 9-key config.yaml frozen at git tag v1.0-benign-wrap must load clean."""
    validate_config(
        {
            "T_cal": 365, "dt": 1, "seed": 42, "scenario": "benign",
            "p_mkt_mode": "eia_steo", "r_available_shape": "linear",
            "lag_form": "linear", "buffer_scope": "commercial",
            "include_hidden_supply": False,
        },
        {},
    )


# --- Guard check 4: cape-ledger guard ---


def test_guard_rejects_nonzero_cape_new_loadings() -> None:
    with pytest.raises(ConfigValidationError):
        validate_config(
            {"scenario": "crisis2", "p_mkt_mode": "futures_implied", "cape_new_loadings": 5.0},
            FRESH_VINTAGE_RAW_PARAMS,
        )


def test_guard_accepts_zero_cape_new_loadings() -> None:
    validate_config(
        {"scenario": "crisis2", "p_mkt_mode": "futures_implied", "cape_new_loadings": 0.0},
        FRESH_VINTAGE_RAW_PARAMS,
    )


def test_guard_defaults_cape_new_loadings_to_zero_when_absent() -> None:
    """A crisis2 config that omits cape_new_loadings entirely must not be
    rejected — the guard's default (0.0) is the safe value, not a footgun."""
    validate_config(
        {"scenario": "crisis2", "p_mkt_mode": "futures_implied"}, FRESH_VINTAGE_RAW_PARAMS
    )


# --- Live-config sanity check ---


def test_live_config_yaml_passes_the_guard() -> None:
    """RESOLVED 2026-07-24 (Build order §8 step 5, Module 2): the repo's actual
    config.yaml (scenario=crisis2, p_mkt_mode=futures_implied, price_star_form=
    isoelastic) now passes the config validation guard — futures_anchor_day_*/
    price_* in params.yaml were re-sourced and re-indexed to the crisis-2.0
    clock, and futures_anchor_vintage.anchors_valid_for_scenario now covers
    'crisis2'. `make run` is unblocked."""
    with open(ROOT / "config.yaml", encoding="utf-8") as f:
        config = yaml.safe_load(f)
    with open(PARAMS_PATH, encoding="utf-8") as f:
        raw_params = yaml.safe_load(f)
    validate_config(config, raw_params)  # must not raise


# --- Metadata completeness ---


def test_params_metadata_completeness(raw_params: dict) -> None:
    """Every params.yaml entry must carry all nine required metadata fields
    (value/unit/band/source/as_of/rationale/confidence + both observability
    axes) per that file's own header discipline. Keys may be null (e.g. an
    unsourced placeholder) but must be PRESENT — a missing key is a silent
    provenance gap, a null value is an honestly-disclosed one."""
    missing_by_param: dict[str, set[str]] = {}
    for name, entry in raw_params.items():
        if not isinstance(entry, dict):
            continue  # skip any non-param top-level YAML key, if ever added
        missing = REQUIRED_PARAM_FIELDS - set(entry.keys())
        if missing:
            missing_by_param[name] = missing
    assert not missing_by_param, (
        f"params.yaml entries missing required metadata fields: {missing_by_param}"
    )


def test_params_metadata_completeness_covers_new_us_block_params(raw_params: dict) -> None:
    """Spot-check that the crisis-2.0 US-block params added in this build step
    are actually present (guards against a silent typo dropping one out of
    the metadata-completeness sweep above)."""
    expected_new_params = {
        "cape_remaining", "cape_new_loadings",
        "spr_level_at_epoch", "spr_floor_limited_drawdown",
        "spr_switch_b_emergency_no_floor", "spr_deliverability_nominal",
        "spr_deliverability_capability_haircut", "spr_deliverability_effective",
        "spr_site_rate_bryan_mound", "spr_site_rate_big_hill",
        "spr_site_rate_west_hackberry", "spr_site_rate_bayou_choctaw",
        "spr_site_west_hackberry_brine_refill_cap",
        "us_export_pull_crude_mbd", "us_export_pull_total_petroleum_mbd",
        "wpsr_commercial_crude_mbbl", "wpsr_commercial_crude_prior_mbbl",
        "wpsr_refinery_utilization_pct", "wpsr_crude_imports_mbd",
        "macro_wp2615_gdp_sensitivity_pp_per_15pct_disruption",
        "macro_feds_cpi_headline_pp_per_10pct_oil", "macro_feds_cpi_core_pp_per_10pct_oil",
        "max_historical_demand_destruction_frac", "p_star_historical_max_real",
    }
    missing = expected_new_params - set(raw_params.keys())
    assert not missing, f"expected new US-block params missing from params.yaml: {missing}"


def test_dual_guard_anchors_sourced_and_within_band(raw_params: dict) -> None:
    """The Module 2 dual-guard anchors (specs/06 §2, Build order §8 step 2)
    must stay non-null and inside their own sourced band under scenario
    crisis2 — a future edit that accidentally re-nulls one (or drifts the
    value outside its band) must fail loudly here rather than silently
    forcing Module 2 back into ordinal-only mode or citing a value the
    band itself disclaims."""
    for name in ("max_historical_demand_destruction_frac", "p_star_historical_max_real"):
        entry = raw_params[name]
        value = entry.get("value")
        band = entry.get("band")
        assert value is not None, f"{name} must not be null under scenario crisis2"
        assert band is not None, f"{name} must carry a band"
        lo, hi = band
        assert lo <= float(value) <= hi, (
            f"{name} value {value} outside its own band [{lo}, {hi}]"
        )


def test_cut_params_are_actually_gone(raw_params: dict) -> None:
    """Companion to the removed-param guard: confirm the CUT list from
    specs/06-us-crisis2-architecture.md §4 is actually gone from the live
    params.yaml, not just guarded against in a hypothetical stale file."""
    from src.io import CUT_PARAMS

    present = CUT_PARAMS & set(raw_params.keys())
    assert not present, f"CUT params still present in params.yaml: {present}"
