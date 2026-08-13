"""Block A — state and balance (stock-flow core).

Implements specs/01-equations-and-data.md § Block A — State & balance (A1-A4)
and specs/hormuz-rationing-race-spec.md § R1, R4 for the gap. The buffer/
floor/rationing mechanism (old A5/A5a/A6) has moved to src/rationing.py; the
price-driven demand destruction (old flat delta_D) has moved to src/price.py.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass
class StepState:
    """State and flows at one time step (rationing-race mechanism)."""

    t: int
    B: float
    BL_stock: float
    S: float
    D: float
    G_raw: float
    G: float  # G_resid: the gap after price-elastic demand destruction (R4)
    BL: float
    P_gulf: float
    T: float
    BP: float
    delta_D_price: float
    P_mkt: float
    P_star: float
    R_available: float
    covered: float
    physical_rationing: float
    mispricing_shortfall: float
    rationing_avoided: bool
    days_of_cover: float  # derived output: B(t) / D(t), EIA-native units
    china_reserve_remaining: float = 0.0  # Mbbl remaining in China's reserve stock (0 when not decomposing)
    iea_committed_remaining: float = 0.0  # Mbbl remaining in IEA committed release ledger (0 when not depleting)
    cape_remaining: float = 0.0  # Mbbl remaining in the crisis-2.0 in-flight cape ledger (0 when not stateful-cape)
    p_star_tag: str = "cardinal"  # 'cardinal' | 'ordinal' — dual guard (specs/06 §2 Module 2, §9 D3)
    gap_price_clearable: float = 0.0  # mb/d, the citable cardinal quantity when p_star_tag == 'ordinal'
    f_implied: float = 0.0  # implied demand-destruction fraction (G_raw-R_available)/D_base — dual guard condition (i) input
    unavoidable_rationing: float = 0.0  # mb/d, gap(t) - R_available(t) - delta_D_price(t) = G_resid - R_available (quantity-space headline, specs/06 §2 Module 2 M2b)
    FS_remaining: float = 0.0  # Mbbl remaining in the floating-storage passthrough ledger (0 when not include_floating_storage) — specs/06 §10 item 4
    corridor_stage: str = "flat"  # 'flat' | 'stage1' | 'stage2' — two-stage corridor recovery label, specs/06 §10 item 2 (report-formatting only)
    P_capacity: float = 0.0  # mb/d, production coupling's ceiling (P_gulf_prewar_model - perm_loss - damage_shutin), 0 when not coupled-production — specs/06 §10 item 3
    offtake: float = 0.0  # mb/d, T(t)+BP_effective(t) (UNLAGGED), the corridor-capacity arm of target=min(P_capacity, offtake) — 0 when not coupled-production
    production_direction: str = "n/a"  # 'neutral' | 'restart' | 'shutdown' — production_ramp_step's own carried state, 'n/a' when not coupled-production
    production_binding_arm: str = "n/a"  # 'capacity' | 'offtake' — which arm of min(P_capacity, offtake) sets target, 'n/a' when not coupled-production


def load_params(
    path: Path | str,
    *,
    required: set[str] | None = None,
) -> dict[str, float]:
    """Load numeric values from params.yaml (value field only).

    Entries with value: null are skipped unless listed in ``required``,
    in which case a ValueError is raised.
    """
    with open(path, encoding="utf-8") as f:
        raw: dict[str, Any] = yaml.safe_load(f)
    params: dict[str, float] = {}
    missing_required: list[str] = []
    for key, entry in raw.items():
        value = entry.get("value")
        if value is None:
            if required and key in required:
                missing_required.append(key)
            continue
        params[key] = float(value)
    if missing_required:
        raise ValueError(
            f"params.yaml missing required value(s): {', '.join(sorted(missing_required))}"
        )
    return params


BLOCK_A_REQUIRED = {
    "B_floor_physical",
    "B_0",
    "D_base",
    "P_und",
    "T_prewar",
    "BL_stock_0",
    "release_rate",
    "R_max",
}

# Required but unsourced (value: null in params.yaml) — resolved to a band
# midpoint placeholder at runtime by src.model._resolve_placeholders, and
# flagged in every report. Never silently treated as if they were sourced.
PLACEHOLDER_REQUIRED = {
    "political_reserve",
    "cushion",
    "eps_h",
    "lag_demand",
}

# Additional placeholders required when include_china_decomposition=True.
# Both are null/unobservable; resolved to band midpoints (alpha=0.5,
# china_reserve_stock=400 Mbbl) so the exhaustion mechanism can execute.
CHINA_DECOMP_PLACEHOLDER_REQUIRED = frozenset({"alpha", "china_reserve_stock"})


def gulf_to_market(P_gulf: float, T: float, BP: float) -> float:
    """A1 helper: Gulf crude actually reaching market.

    Bypass is a ROUTE around the strait, not an independent production
    source — the same barrels reach market via the strait (capacity T) or
    around it (capacity BP), but never more than what was produced (P_gulf)
    nor more than total corridor capacity (T + BP) can carry.
    """
    return min(P_gulf, T + BP)


def effective_supply(
    P_und: float,
    P_gulf: float,
    T: float,
    BP: float,
    BL: float,
) -> float:
    """A1: S(t) = P_und + gulf_to_market(t) + BL(t),
    where gulf_to_market(t) = min(P_gulf(t), T(t) + BP(t)).
    """
    return P_und + gulf_to_market(P_gulf, T, BP) + BL


def demand(D_base: float, delta_D: float) -> float:
    """A2: D(t) = D_base − ΔD(t)."""
    return D_base - delta_D


def net_draw(D: float, S: float) -> float:
    """A3: G(t) = D(t) − S(t)."""
    return D - S


def backlog_step(
    BL_stock_prev: float,
    release_rate: float,
    dt: float,
) -> tuple[float, float]:
    """A4: BL release while stock remains; update BL_stock.

    Returns (BL(t), BL_stock(t)).
    """
    if BL_stock_prev <= 0:
        return 0.0, 0.0
    BL = release_rate
    BL_stock = BL_stock_prev - BL * dt
    if BL_stock < 0:
        BL = BL_stock_prev / dt
        BL_stock = 0.0
    return BL, BL_stock


def supply_capacity_ceiling(
    P_und: float,
    T: float,
    BP: float,
    BP_ceiling: float,
    BL: float,
    release_rate: float,
) -> float:
    """Maximum admissible S given throughput and component ceilings."""
    BP_bounded = min(BP, BP_ceiling)
    BL_bounded = min(BL, release_rate)
    return P_und + T + BP_bounded + BL_bounded
