"""Block D — macro transmission and distributional incidence (Module 3).

Implements specs/06-us-crisis2-architecture.md §2 Module 3 — NOT
specs/01-equations-and-data.md's original Block D (that form's `eta_r`/`kappa`
placeholders are CUT, see params.yaml's TOMBSTONE above `P0`; superseded by
the two literature anchors below).

Reduced-form only, per specs/06 §2 Module 3 / §8 step 6: no estimation, no
fitted coefficients, no new econometrics. Every number here is either a
linear interpolation of a published literature elasticity, or an accounting
identity on existing model outputs.

THE CENTRAL DESIGN CONSTRAINT — partition, don't add (standing repo rule,
applied to macro): the supply-shock channel (Dallas Fed WP2615) and the
price-pass-through channel (FEDS Notes 2024-08-02-3) are TWO MEASUREMENTS OF
THE SAME SHOCK, not two independent shocks. WP2615's elasticity already
embeds the price rise as its own transmission mechanism; FEDS Notes measures
the same causal chain from the price end. Summing them double-counts.
`wp2615_gdp_elasticity` is therefore the sole PRIMARY GDP channel (it matches
the model's own mb/d gap in native quantity units); `feds_notes_cpi_*` is the
sole PRIMARY CPI channel (CPI has no quantity analogue) and is reported as a
separate line, never summed into a GDP figure. `MacroResult` below has no
"total" field for exactly this reason, and `compute_macro_effects` never
combines the two — see the module's own test for a behavioral guard
(varying one channel's params must not move the other channel's output).

THE RATIONING-CHANNEL LIMITATION (disclosed, not a footnote — specs/06 §7 has
the companion entry): WP2615's and FEDS Notes' elasticities are estimated on
historical episodes where the shock cleared largely through PRICE. This
repo's own central finding is that the crisis-2.0 gap clears largely OUTSIDE
the price mechanism — administrative/physical rationing abroad
(`unavoidable_rationing`, `physical_rationing`) — a demand-and-supply
adjustment path the literature's estimating sample does not contain. Applying
price-shock elasticities to a quantity-rationed world is a KNOWN
MIS-APPLICATION, and it is conservative in direction: a shock that clears
administratively abroad plausibly has a SMALLER US pass-through than one of
the same nominal size that clears entirely through price, so these estimates
should if anything overstate the US transmission. The US itself is not
physically rationed in this model (it is the net-exporter side of the shock,
per WP2615's own framing) — it transmits via price, export income, and
global demand contraction, which is exactly the mechanism WP2615/FEDS Notes
were estimated on; the mis-application risk is specific to using the global
DISRUPTION MAGNITUDE (which includes quantity-rationed episodes abroad) as
the elasticity's input, not to applying the elasticity to the US itself.

Outputs are scenario-conditional only (branch, P_mkt scenario, supply
configuration — same discipline as P_star's `p_star_tag`) and are NEVER a
GDP or CPI forecast: "under scenario X, the implied effect is Y."
"""

from __future__ import annotations

from dataclasses import dataclass

UNAVAILABLE = "UNAVAILABLE-PENDING-SOURCING"


def disruption_pct_of_global_supply(unavoidable_rationing_mbd: float, D_base: float) -> float:
    """Convert the model's own mb/d gap into WP2615's disruption units (% of
    global pre-war supply), per specs/06 §2 Module 3 item 1.

    D_base (global pre-war demand, ~102.5 mb/d) stands in for pre-war global
    supply — the baseline balance identity (P_und + P_gulf_prewar == D_base,
    asserted in src/model.py's main()) is what makes this substitution valid.
    Clamped at 0: a negative gap (surplus) implies no disruption, not a
    negative one.
    """
    if D_base <= 0:
        raise ValueError(f"D_base must be positive, got {D_base!r}")
    return max(unavoidable_rationing_mbd, 0.0) / D_base * 100.0


def price_pct_change(P_mkt: float, P0: float) -> float:
    """Sustained price change vs the pre-war reference, Hamilton-asymmetric
    (specs/01 D1 convention, carried over): only price INCREASES feed the
    pass-through channel. Clamped at 0.
    """
    if P0 <= 0:
        raise ValueError(f"P0 must be positive, got {P0!r}")
    return max((P_mkt - P0) / P0 * 100.0, 0.0)


def gdp_growth_effect_pp(disruption_pct: float, elasticity_pp: float, reference_disruption_pct: float) -> float:
    """Linear interpolation of a WP2615-style elasticity: -elasticity_pp *
    (disruption_pct / reference_disruption_pct). Negative = GDP-growth drag.
    """
    if reference_disruption_pct <= 0:
        raise ValueError(f"reference_disruption_pct must be positive, got {reference_disruption_pct!r}")
    return -elasticity_pp * (disruption_pct / reference_disruption_pct)


def cpi_passthrough_effect_pp(price_pct: float, passthrough_pp: float, reference_price_pct: float) -> float:
    """Linear interpolation of a FEDS-Notes-style pass-through coefficient:
    passthrough_pp * (price_pct / reference_price_pct). Positive = CPI
    increase. `price_pct` should already be clamped at 0 (price_pct_change).
    """
    if reference_price_pct <= 0:
        raise ValueError(f"reference_price_pct must be positive, got {reference_price_pct!r}")
    return passthrough_pp * (price_pct / reference_price_pct)


@dataclass(frozen=True)
class MacroResult:
    """Scenario-conditional Module 3 output. Deliberately has NO field that
    sums `gdp_effect_pp` with either CPI figure — see the module docstring's
    non-additivity constraint. `gdp_effect_1980_structure_pp` is a framing
    contrast only, never cited as today's expected effect.
    """

    branch: str
    p_mkt_scenario: str
    supply_config_tag: str
    upstream_ordinal: bool  # True if the P_star/gap input this was computed from was ordinal-only

    disruption_pct: float
    price_pct: float

    gdp_effect_pp: float  # PRIMARY GDP channel (WP2615, native quantity units)
    gdp_effect_1980_structure_pp: float  # framing contrast only — NOT today's estimate

    cpi_headline_pp: float  # PRIMARY CPI channel (FEDS Notes), cross-check only, never summed with GDP
    cpi_core_pp: float


def compute_macro_effects(
    *,
    unavoidable_rationing_mbd: float,
    D_base: float,
    P_mkt: float,
    P0: float,
    params: dict[str, float],
    branch: str,
    p_mkt_scenario: str,
    supply_config_tag: str,
    upstream_ordinal: bool = False,
) -> MacroResult:
    """Compute the aggregate GDP and CPI channels for one scenario cell.

    Reads params.yaml's wp2615_*/feds_notes_cpi_* entries only — no
    estimation happens here, purely linear interpolation + unit conversion.
    """
    disruption_pct = disruption_pct_of_global_supply(unavoidable_rationing_mbd, D_base)
    price_pct = price_pct_change(P_mkt, P0)

    gdp_effect_pp = gdp_growth_effect_pp(
        disruption_pct, params["wp2615_gdp_elasticity"], params["wp2615_reference_disruption_pct"]
    )
    gdp_effect_1980_structure_pp = gdp_growth_effect_pp(
        disruption_pct, params["wp2615_1980_structure_elasticity"], params["wp2615_reference_disruption_pct"]
    )
    cpi_headline_pp = cpi_passthrough_effect_pp(
        price_pct, params["feds_notes_cpi_headline_passthrough"], params["feds_notes_cpi_reference_price_pct"]
    )
    cpi_core_pp = cpi_passthrough_effect_pp(
        price_pct, params["feds_notes_cpi_core_passthrough"], params["feds_notes_cpi_reference_price_pct"]
    )

    return MacroResult(
        branch=branch,
        p_mkt_scenario=p_mkt_scenario,
        supply_config_tag=supply_config_tag,
        upstream_ordinal=upstream_ordinal,
        disruption_pct=disruption_pct,
        price_pct=price_pct,
        gdp_effect_pp=gdp_effect_pp,
        gdp_effect_1980_structure_pp=gdp_effect_1980_structure_pp,
        cpi_headline_pp=cpi_headline_pp,
        cpi_core_pp=cpi_core_pp,
    )


@dataclass(frozen=True)
class DistributionalIncidence:
    """The novel half (specs/06 §2 Module 3 item 3): decompose the small net
    aggregate GDP number into the two large, opposing gross flows WP2615
    identifies as its own explanation for why the modern number is small.

    `implied_net_oil_income_offset_pp` = gdp_effect_pp - gdp_effect_1980_
    structure_pp (both from the SAME MacroResult; both are <= 0 drags, and
    the modern figure is less negative) — the pp of GDP-growth drag the
    net-exporter transition offsets, per WP2615's own before/after
    comparison. This is an accounting identity on two already-computed
    literature-anchored numbers, not a new estimate.

    Sign fields are qualitative-only (specs/06 §8 step 6 acceptance test:
    "distributional channel asserts sign only") — no household-level dollar
    figure is computed; `quintile_burden_status` names why.
    """

    consumer_burden_sign: str  # "negative" | "none"
    producer_income_sign: str  # "positive" | "none"
    implied_net_oil_income_offset_pp: float  # >= 0
    quintile_burden_status: str


def compute_distributional_incidence(
    result: MacroResult, params: dict[str, float]
) -> DistributionalIncidence:
    disrupted = result.disruption_pct > 0.0
    offset_pp = result.gdp_effect_pp - result.gdp_effect_1980_structure_pp

    quintile_share = params.get("income_quintile_energy_burden_share")
    quintile_status = UNAVAILABLE if quintile_share is None else f"{quintile_share:.4f}"

    return DistributionalIncidence(
        consumer_burden_sign="negative" if disrupted else "none",
        producer_income_sign="positive" if disrupted else "none",
        implied_net_oil_income_offset_pp=offset_pp,
        quintile_burden_status=quintile_status,
    )


def gross_exceeds_net(result: MacroResult) -> bool:
    """The structural claim (task item 3 / specs/06 §2 Module 3): the small
    net (modern, net-exporter) GDP number is smaller in magnitude than the
    gross (1980-structure, no-offset) number whenever there IS a disruption —
    the aggregate is a net of two larger opposing flows landing on different
    people, not evidence the shock is small.
    """
    if result.disruption_pct <= 0.0:
        return False
    return abs(result.gdp_effect_1980_structure_pp) > abs(result.gdp_effect_pp)


def format_macro_report_line(result: MacroResult, incidence: DistributionalIncidence) -> str:
    """One tagged, human-readable line — same citation discipline as P_star:
    always names branch / P_mkt scenario / supply configuration, and inherits
    the ordinal tag from its input rather than silently dropping it."""
    ordinal_note = " [INPUT ORDINAL — see p_star_tag upstream]" if result.upstream_ordinal else ""
    return (
        f"branch={result.branch} p_mkt={result.p_mkt_scenario} supply={result.supply_config_tag}: "
        f"disruption={result.disruption_pct:.2f}% of global supply -> "
        f"GDP growth {result.gdp_effect_pp:+.3f}pp (1980-structure contrast {result.gdp_effect_1980_structure_pp:+.3f}pp, "
        f"never summed with CPI below); "
        f"price {result.price_pct:.2f}% -> CPI headline {result.cpi_headline_pp:+.3f}pp / core {result.cpi_core_pp:+.3f}pp "
        f"(cross-check only, not added to GDP); "
        f"distributional: consumer={incidence.consumer_burden_sign} producer={incidence.producer_income_sign} "
        f"implied net-oil-income offset={incidence.implied_net_oil_income_offset_pp:+.3f}pp "
        f"quintile-burden={incidence.quintile_burden_status}{ordinal_note}"
    )
