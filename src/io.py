"""Data loading with as_of / vintage discipline.

Implements data requirements from specs/01-equations-and-data.md § Data requirements.
"""

from __future__ import annotations

from typing import Any

# Config load-time validation guard (added 2026-07-24), per
# specs/06-us-crisis2-architecture.md §2 "Config validation guard" (Decisions §9 D5).
# Four named checks — each must fail LOUDLY at load time, not silently at run time.

# P_mkt modes CUT per specs/06 §4 (cut list) / §9 Decisions D2. 'sanguine' added
# 2026-07-24 per the flag-resolution pass (CONFLICT FLAGGED -> DEMOTED to test fixture,
# see tests/conftest.py:sanguine_series and the tombstone in src/price.py) — the
# production mode was removed; the frozen benign config never actually used it as its
# ACTIVE mode (it used 'eia_steo'), so no benign exemption gap opens here.
CUT_P_MKT_MODES: frozenset[str] = frozenset({"eia_steo", "converge", "sanguine"})

# Params CUT per specs/06 §4 (cut list). A scenario="crisis2" params.yaml must not
# contain any of these keys — catches stale param files pointing at deleted keys.
CUT_PARAMS: frozenset[str] = frozenset({
    "epsilon", "a", "eta_r", "kappa", "delta_D_base",
    "BP_ramp_days", "P_gulf_now", "P_gulf_ceiling", "P_gulf_ramp_days", "T_ramp_days",
    "eia_anchor_day_0", "eia_anchor_day_1", "eia_anchor_day_2", "eia_anchor_day_3",
    "eia_anchor_price_0", "eia_anchor_price_1", "eia_anchor_price_2", "eia_anchor_price_3",
    "P_mkt_converge_lag",
    "eia_adjustment_derived_jul17_mbd", "us_balance_prod_plus_adjustment_actual_jul24_mbd",
    "eia_adjustment_derived_jul10_mbd",
})

# The exact config.yaml key set frozen at git tag v1.0-benign-wrap. A scenario="benign"
# config must not carry any crisis-2.0-only key — the benign scenario must never silently
# pick up a crisis-2.0 mechanism (specs/06 §2 check 3).
BENIGN_ALLOWED_CONFIG_KEYS: frozenset[str] = frozenset({
    "T_cal", "dt", "seed", "scenario", "p_mkt_mode",
    "r_available_shape", "lag_form", "buffer_scope", "include_hidden_supply",
})


class ConfigValidationError(ValueError):
    """Raised by validate_config when a scenario/vintage combination is inconsistent.

    A ValueError subclass so existing `except ValueError` / `pytest.raises(ValueError)`
    call sites keep working without change.
    """


def validate_config(config: dict[str, Any], raw_params: dict[str, Any]) -> None:
    """Fail loudly at config-load time on any inconsistent scenario/vintage
    combination, per specs/06-us-crisis2-architecture.md §2 "Config validation
    guard" (Decisions §9 D5). Four checks, each naming the spec section in its
    error message so a future session can trace WHY a config was rejected.

    `raw_params` is the *raw* params.yaml dict (as returned by
    src.model._load_raw_params), not the resolved runtime params dict — the
    removed-param guard checks for KEY PRESENCE, which only the raw dict
    preserves reliably for entries with value: null.
    """
    scenario = config.get("scenario")
    p_mkt_mode = config.get("p_mkt_mode")

    # 1. Void-anchor guard: eia_steo/converge modes are CUT for any NON-benign
    #    scenario (specs/06 §2 check 1: "under scenario: crisis2 (or any
    #    scenario dated after 2026-07-08)"). scenario="benign" is exempt — it
    #    is the frozen v1.0 reproduction, which legitimately used eia_steo.
    if scenario != "benign" and p_mkt_mode in CUT_P_MKT_MODES:
        raise ConfigValidationError(
            f"config.yaml p_mkt_mode={p_mkt_mode!r} is CUT for scenario={scenario!r} per "
            "specs/06-us-crisis2-architecture.md §4 (cut list) / §9 Decisions D2. "
            "Use 'futures_implied', 'fundamentals', or 'exogenous' instead. "
            "(scenario='benign' is exempt — the frozen v1.0 reproduction legitimately "
            "used eia_steo.)"
        )

    # 1b. Stale-futures-anchor guard: futures_anchor_day_*/price_* (specs/06 §2
    #     Module 2) were EIA-sourced under the frozen benign-scenario clock
    #     (day 0 = 2026-02-25) and have not been re-sourced or re-indexed to the
    #     crisis-2.0 clock (day 0 = 2026-07-08). Data-driven off the anchors'
    #     own futures_anchor_vintage.anchors_valid_for_scenario metadata in
    #     params.yaml, not a hardcoded scenario list, so re-sourcing the
    #     anchors and updating that field is what re-opens this mode.
    if scenario != "benign" and p_mkt_mode == "futures_implied":
        vintage = raw_params.get("futures_anchor_vintage") or {}
        valid_scenarios = vintage.get("anchors_valid_for_scenario") or []
        if scenario not in valid_scenarios:
            raise ConfigValidationError(
                "futures anchors are benign-vintage and old-clock day-indexed; "
                "re-source per specs/06 build order (Module 2 step) before "
                "running crisis2 with futures_implied."
            )

    # 1c. Linear-form guard (specs/06 §2 Module 2, build order §8 step 5):
    #     the linear demand-destruction form (and its P*>2xP0 guard) is
    #     retained ONLY for benign reproduction — crisis-2.0 runs must use
    #     the isoelastic form + dual guard. config.yaml's price_star_form
    #     defaults to 'isoelastic' when absent, so this only fires on an
    #     explicit, wrong override.
    if scenario != "benign" and config.get("price_star_form", "isoelastic") == "linear":
        raise ConfigValidationError(
            "config.yaml price_star_form='linear' is retained for benign reproduction "
            "only; scenario != 'benign' must use the isoelastic form + dual guard, per "
            "specs/06-us-crisis2-architecture.md §2 Module 2."
        )

    # 2. Removed-param guard: a scenario="crisis2" run must not be reading a
    #    params.yaml that still carries a CUT param key (stale file guard).
    if scenario == "crisis2":
        present_cut = CUT_PARAMS & set(raw_params.keys())
        if present_cut:
            raise ConfigValidationError(
                f"config.yaml scenario='crisis2' but params.yaml still contains CUT "
                f"param(s) {sorted(present_cut)!r}, removed per "
                "specs/06-us-crisis2-architecture.md §4 (cut list). "
                "This params.yaml is stale for crisis-2.0 — re-sync it."
            )

    # 3. Scope guard: scenario="benign" must stay on the exact frozen v1.0 key
    #    set — no crisis-2.0-only toggle may leak into the archived scenario.
    if scenario == "benign":
        extra = set(config.keys()) - BENIGN_ALLOWED_CONFIG_KEYS
        if extra:
            raise ConfigValidationError(
                f"config.yaml scenario='benign' but carries non-benign key(s) "
                f"{sorted(extra)!r}. The benign scenario is frozen at git tag "
                "v1.0-benign-wrap and must never combine with a crisis-2.0-only "
                "toggle, per specs/06-us-crisis2-architecture.md §2 "
                "'Config validation guard' check 3."
            )

    # 4. Cape-ledger guard: the in-flight cape-routing ledger's "no new
    #    loadings" rule is a hard-coded invariant, never an overridable default.
    if scenario == "crisis2":
        cape_new_loadings = float(config.get("cape_new_loadings", 0.0))
        if cape_new_loadings != 0.0:
            raise ConfigValidationError(
                f"config.yaml scenario='crisis2' sets cape_new_loadings="
                f"{cape_new_loadings!r}, but new Cape-routing loadings must stay "
                "hard-coded at 0.0 — extrapolating beyond the sourced 2026-06-17 "
                "Kpler snapshot is prohibited per the standing no-extrapolation rule "
                "(specs/06-us-crisis2-architecture.md §2 Module 0 / §9 Decisions D1, "
                "'Config validation guard' check 4)."
            )
