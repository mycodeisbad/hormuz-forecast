"""Tests for src.rationing — R5 (available drawdown rate) and R6 (inventory
draw / physical rationing), per specs/hormuz-rationing-race-spec.md.
"""

from pathlib import Path

import pytest

from src.buffer import PLACEHOLDER_REQUIRED
from src.model import SIMULATION_REQUIRED, _load_raw_params, _resolve_placeholders, load_config, load_params, run_simulation
from src.rationing import (
    RaceOutcome,
    available_drawdown_rate,
    classify_regime,
    compute_race_outcome,
    draw_inventory,
    effective_floor,
)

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
def simulation(params: dict[str, float]):
    config = load_config(CONFIG_PATH)
    return run_simulation(
        params,
        T_cal=int(config["T_cal"]),
        dt=float(config["dt"]),
        p_mkt_mode=str(config.get("p_mkt_mode", "futures_implied")),
    )


# --- R5: available_drawdown_rate ---


def test_r_available_full_rate_above_cushion() -> None:
    """Comfortably above the floor (more than `cushion` Mbbl of headroom),
    R_available == R_max regardless of shape."""
    for shape in ("linear", "step", "convex"):
        rate = available_drawdown_rate(B_prev=1000.0, B_floor_eff=500.0, R_max=11.0, cushion=200.0, shape=shape)
        assert rate == pytest.approx(11.0), f"shape={shape} should deliver full R_max above the cushion"


def test_r_available_zero_below_floor() -> None:
    """At or below B_floor_eff, R_available == 0 regardless of shape."""
    for shape in ("linear", "step", "convex"):
        rate = available_drawdown_rate(B_prev=500.0, B_floor_eff=500.0, R_max=11.0, cushion=200.0, shape=shape)
        assert rate == pytest.approx(0.0), f"shape={shape} should deliver zero at the floor"


def test_r_available_linear_taper_midpoint() -> None:
    """Linear shape: at exactly half the cushion above the floor, rate is
    exactly half of R_max."""
    rate = available_drawdown_rate(B_prev=600.0, B_floor_eff=500.0, R_max=11.0, cushion=200.0, shape="linear")
    assert rate == pytest.approx(5.5)


def test_r_available_convex_taper_below_linear_near_floor() -> None:
    """Convex (frac**2) shape holds up better than linear away from the
    floor but collapses faster near it — at the same midpoint, convex <
    linear (since frac=0.5 -> frac**2=0.25 < 0.5)."""
    linear_rate = available_drawdown_rate(B_prev=600.0, B_floor_eff=500.0, R_max=11.0, cushion=200.0, shape="linear")
    convex_rate = available_drawdown_rate(B_prev=600.0, B_floor_eff=500.0, R_max=11.0, cushion=200.0, shape="convex")
    assert convex_rate < linear_rate


def test_r_available_unknown_shape_raises() -> None:
    with pytest.raises(ValueError):
        available_drawdown_rate(B_prev=600.0, B_floor_eff=500.0, R_max=11.0, cushion=200.0, shape="triangular")


# --- Full-range inventory-proportional mode (B_ref provided) ---


def test_r_available_full_range_at_b_ref_returns_r_max() -> None:
    """At B_prev = B_ref (full inventory), R_available must equal R_max — the
    ceiling is only reached at full inventory, never exceeded."""
    for shape in ("linear", "step", "convex"):
        rate = available_drawdown_rate(
            B_prev=1800.0, B_floor_eff=900.0, R_max=12.0, cushion=0.0,
            shape=shape, B_ref=1800.0,
        )
        assert rate == pytest.approx(12.0), (
            f"shape={shape}: at B=B_ref, R_available should be R_max=12"
        )


def test_r_available_full_range_at_floor_returns_zero() -> None:
    """At B_prev = B_floor_eff (the floor), R_available must be 0."""
    for shape in ("linear", "step", "convex"):
        rate = available_drawdown_rate(
            B_prev=900.0, B_floor_eff=900.0, R_max=12.0, cushion=0.0,
            shape=shape, B_ref=1800.0,
        )
        assert rate == pytest.approx(0.0), (
            f"shape={shape}: at B=B_floor_eff, R_available should be 0"
        )


def test_r_available_full_range_linear_midpoint() -> None:
    """Full-range linear: at exactly mid-way between floor and B_ref,
    R_available = R_max / 2."""
    rate = available_drawdown_rate(
        B_prev=1350.0, B_floor_eff=900.0, R_max=12.0, cushion=0.0,
        shape="linear", B_ref=1800.0,
    )
    assert rate == pytest.approx(6.0)


def test_r_available_full_range_independent_of_cushion() -> None:
    """When B_ref is provided, the cushion parameter is ignored — passing
    different cushion values must produce the same R_available."""
    kwargs = dict(B_prev=1500.0, B_floor_eff=900.0, R_max=12.0, B_ref=1800.0, shape="linear")
    rate_small_cushion = available_drawdown_rate(**kwargs, cushion=10.0)
    rate_large_cushion = available_drawdown_rate(**kwargs, cushion=500.0)
    assert rate_small_cushion == pytest.approx(rate_large_cushion)


def test_r_available_full_range_below_b_ref_less_than_r_max() -> None:
    """Anywhere below B_ref (and above the floor), R_available is strictly
    less than R_max — inventory level determines deliverable rate."""
    rate = available_drawdown_rate(
        B_prev=1799.9, B_floor_eff=900.0, R_max=12.0, cushion=0.0,
        shape="linear", B_ref=1800.0,
    )
    assert rate < 12.0
    assert rate > 0.0


# --- R6: draw_inventory ---


def test_draw_inventory_covers_gap_when_below_r_available() -> None:
    """When the residual gap is within R_available, it's covered in full —
    no physical rationing."""
    B_new, covered, physical_rationing = draw_inventory(B_prev=1000.0, G_resid=4.0, dt=1.0, R_available=11.0)
    assert covered == pytest.approx(4.0)
    assert physical_rationing == pytest.approx(0.0)
    assert B_new == pytest.approx(996.0)


def test_draw_inventory_rations_excess_above_r_available() -> None:
    """When the residual gap exceeds R_available, the excess is physical
    rationing, and B only drains by R_available — not the full gap (the
    rate-limited regime)."""
    B_new, covered, physical_rationing = draw_inventory(B_prev=1000.0, G_resid=15.0, dt=1.0, R_available=11.0)
    assert covered == pytest.approx(11.0)
    assert physical_rationing == pytest.approx(4.0)
    assert physical_rationing >= 0
    assert B_new == pytest.approx(989.0)


def test_draw_inventory_refills_uncapped() -> None:
    """G_resid <= 0 (refill) is applied to B in full, uncapped by
    R_available, and produces zero physical rationing."""
    B_new, covered, physical_rationing = draw_inventory(B_prev=1000.0, G_resid=-20.0, dt=1.0, R_available=0.0)
    assert B_new == pytest.approx(1020.0), "Refill should be uncapped even when R_available is 0"
    assert covered == pytest.approx(-20.0)
    assert physical_rationing == 0.0


def test_classify_regime() -> None:
    assert classify_regime(R_available=11.0, R_max=11.0) == "rate-limited"
    assert classify_regime(R_available=3.0, R_max=11.0) == "stock-exhausted"


def test_physical_rationing_never_negative(simulation) -> None:
    """Spec assertion: physical_rationing >= 0 at every step."""
    for step in simulation.steps:
        assert step.physical_rationing >= 0, (
            f"physical_rationing negative at t={step.t}: {step.physical_rationing}"
        )


# --- compute_race_outcome ---


class _FakeStep:
    def __init__(self, t: int, physical_rationing: float, mispricing_shortfall: float, R_available: float) -> None:
        self.t = t
        self.physical_rationing = physical_rationing
        self.mispricing_shortfall = mispricing_shortfall
        self.R_available = R_available


def test_compute_race_outcome_requires_sustained_rationing() -> None:
    """A single one-day blip of rationing should NOT register as onset; a
    sustained run should."""
    steps = [
        _FakeStep(0, 5.0, 10.0, 11.0),  # one-day blip
        _FakeStep(1, 0.0, 0.0, 11.0),
        _FakeStep(2, 0.0, 0.0, 11.0),
        _FakeStep(3, 2.0, 4.0, 3.0),  # sustained run starts here
        _FakeStep(4, 2.0, 4.0, 3.0),
        _FakeStep(5, 2.0, 4.0, 3.0),
    ]
    outcome = compute_race_outcome(steps, R_max=11.0, sustained_days=3)
    assert outcome.rationing_onset == 3
    assert outcome.onset_regime == "stock-exhausted"
    assert outcome.peak_physical_rationing == pytest.approx(5.0)
    assert outcome.peak_mispricing_shortfall == pytest.approx(10.0)


def test_compute_race_outcome_inherits_ordinal_tag() -> None:
    """peak_mispricing_shortfall must carry the p_star_tag of the step that
    produced it — structural inheritance (M3 review), not a bare float that
    forgets whether the number behind it was ever a valid $/bbl figure."""
    steps = [
        _FakeStep(0, 0.0, 5.0, 11.0),
        _FakeStep(1, 2.0, 50000.0, 3.0),  # the peak — must carry its own tag
    ]
    steps[0].p_star_tag = "cardinal"
    steps[1].p_star_tag = "ordinal"
    outcome = compute_race_outcome(steps, R_max=11.0, sustained_days=1)
    assert outcome.peak_mispricing_shortfall == pytest.approx(50000.0)
    assert outcome.peak_mispricing_shortfall_tag == "ordinal"


def test_compute_race_outcome_defaults_cardinal_without_tag() -> None:
    """Step doubles that predate the dual guard (no p_star_tag attribute)
    must not be silently treated as ordinal — default is cardinal."""
    steps = [_FakeStep(0, 1.0, 10.0, 11.0)]
    outcome = compute_race_outcome(steps, R_max=11.0, sustained_days=1)
    assert outcome.peak_mispricing_shortfall_tag == "cardinal"
