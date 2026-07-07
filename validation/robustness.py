"""Mandatory robustness checks for the rationing-race mechanism.

specs/hormuz-rationing-race-spec.md requires two "don't debate the shape,
measure it" checks, reported rather than assumed:
  (1) R5 R_available taper shape: linear vs step vs convex.
  (2) R3 demand-adjustment lag response form: linear-approach vs exponential.

GUARD — single-metric robustness checks are FORBIDDEN here. A prior version
of this script reported only rationing-onset-date sensitivity. Onset
saturates at day 0 whenever the day-0 raw gap exceeds R_max (the
rate-limited regime fires before the R_available taper ever engages), which
makes onset structurally blind to the taper shape — it can show "0 spread,
immaterial" while cumulative rationing diverges by tens of percent
underneath it. That exact failure happened: onset said immaterial while
cumulative_physical_rationing differed by ~38% between "step" and "linear".
So every check below records a FULL metric set, and every metric gets its
own verdict — never a single pass/fail collapsed across metrics.

Read-only: does not modify src/, params.yaml, or any equation.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from src.buffer import PLACEHOLDER_REQUIRED
from src.model import (
    ROOT,
    SIMULATION_REQUIRED,
    _load_raw_params,
    _resolve_placeholders,
    load_config,
    load_params,
    run_simulation,
)
from src.rationing import effective_floor

PARAMS_PATH = ROOT / "params" / "params.yaml"
CONFIG_PATH = ROOT / "config.yaml"
MATERIALITY_THRESHOLD_PCT = 10.0
FLOOR_TOL = 1e-6

METRIC_NAMES = [
    "rationing_onset",
    "cumulative_physical_rationing",
    "peak_physical_rationing",
    "days_at_floor",
    "B_end",
    "regime_switch_day",
]


@dataclass
class Metrics:
    rationing_onset: float | None
    cumulative_physical_rationing: float
    peak_physical_rationing: float
    days_at_floor: int
    B_end: float
    regime_switch_day: float | None

    def as_dict(self) -> dict[str, float | None]:
        return {name: getattr(self, name) for name in METRIC_NAMES}


def _prepared_params() -> tuple[dict[str, float], dict[str, float | str], int, float]:
    raw = _load_raw_params(PARAMS_PATH)
    params = load_params(PARAMS_PATH, required=SIMULATION_REQUIRED)
    _resolve_placeholders(raw, params, set(PLACEHOLDER_REQUIRED))
    config = load_config(CONFIG_PATH)
    return params, config, int(config["T_cal"]), float(config["dt"])


def _compute_metrics(result, params: dict[str, float], dt: float) -> Metrics:
    steps = result.steps
    B_floor_eff = effective_floor(params["B_floor_physical"], params["political_reserve"])
    R_max = params["R_max"]

    cumulative_physical_rationing = sum(s.physical_rationing * dt for s in steps)
    days_at_floor = sum(1 for s in steps if s.B <= B_floor_eff + FLOOR_TOL)
    regime_switch_day = next(
        (s.t for s in steps if s.R_available < R_max - 1e-6), None
    )

    return Metrics(
        rationing_onset=result.outcome.rationing_onset,
        cumulative_physical_rationing=cumulative_physical_rationing,
        peak_physical_rationing=result.outcome.peak_physical_rationing,
        days_at_floor=days_at_floor,
        B_end=steps[-1].B,
        regime_switch_day=regime_switch_day,
    )


def _run_variants(
    variants: list[str],
    *,
    vary: str,
) -> dict[str, Metrics]:
    """vary='shape' sweeps r_available_shape; vary='lag_form' sweeps lag_form."""
    params, config, T_cal, dt = _prepared_params()
    p_mkt_mode = str(config.get("p_mkt_mode", "sanguine"))
    fixed_shape = str(config.get("r_available_shape", "linear"))
    fixed_lag_form = str(config.get("lag_form", "linear"))

    out: dict[str, Metrics] = {}
    for variant in variants:
        kwargs = {
            "p_mkt_mode": p_mkt_mode,
            "r_available_shape": variant if vary == "shape" else fixed_shape,
            "lag_form": variant if vary == "lag_form" else fixed_lag_form,
        }
        result = run_simulation(params, T_cal=T_cal, dt=dt, **kwargs)
        out[variant] = _compute_metrics(result, params, dt)
    return out


def _spread(values: list[float | None]) -> float | None:
    present = [v for v in values if v is not None]
    if len(present) < 2:
        return None
    return max(present) - min(present)


def _verdict(spread: float | None, baseline: float | None) -> str:
    if spread is None:
        return "N/A (metric undefined for >=1 variant)"
    if baseline is None or baseline == 0:
        return f"N/A (baseline=0/None; absolute spread={spread:.3g})"
    pct = abs(spread) / abs(baseline) * 100.0
    if pct < MATERIALITY_THRESHOLD_PCT:
        return f"immaterial (spread={pct:.1f}% of baseline, < {MATERIALITY_THRESHOLD_PCT:.0f}%)"
    return f"MATERIAL — spread={pct:.1f}% of baseline (>= {MATERIALITY_THRESHOLD_PCT:.0f}%)"


def _report_check(label: str, baseline_key: str, metrics_by_variant: dict[str, Metrics]) -> None:
    print(f"--- {label} ---")

    header = f"{'metric':<32}" + "".join(f"{v:>16}" for v in metrics_by_variant)
    print(header)
    for name in METRIC_NAMES:
        row = f"{name:<32}"
        for variant in metrics_by_variant:
            val = metrics_by_variant[variant].as_dict()[name]
            row += f"{('-' if val is None else (f'{val:.2f}' if isinstance(val, float) else str(val))):>16}"
        print(row)
    print()

    baseline_metrics = metrics_by_variant[baseline_key].as_dict()
    print(f"  per-metric spread and verdict (baseline = {baseline_key!r}):")
    masking_flags: list[str] = []
    onset_verdict_immaterial = None
    for name in METRIC_NAMES:
        values = [m.as_dict()[name] for m in metrics_by_variant.values()]
        spread = _spread(values)
        verdict = _verdict(spread, baseline_metrics[name])
        print(f"    {name:<32} spread={spread!r:<10} -> {verdict}")
        if name == "rationing_onset":
            onset_verdict_immaterial = verdict.startswith("immaterial") or verdict.startswith("N/A")
        elif onset_verdict_immaterial and verdict.startswith("MATERIAL"):
            masking_flags.append(name)

    print()
    if onset_verdict_immaterial and masking_flags:
        print(
            f"  SATURATION MASKING DETECTED: rationing_onset reads immaterial/N/A while "
            f"{', '.join(masking_flags)} read MATERIAL. Onset alone would have hidden this "
            f"— do not trust a single-metric verdict here."
        )
    elif onset_verdict_immaterial:
        print("  No masking detected for this sweep: onset and all other metrics agree (immaterial).")
    else:
        print("  Onset itself is material here — no masking question applies.")
    print()


def main() -> None:
    print("=" * 100)
    print("Rationing-race mandatory robustness checks — full metric set, per-metric verdicts")
    print(
        f"(materiality threshold: spread >= {MATERIALITY_THRESHOLD_PCT:.0f}% of the 'linear' baseline value; "
        "single-metric checks are forbidden — see module docstring)"
    )
    print("=" * 100)

    shape_metrics = _run_variants(["linear", "step", "convex"], vary="shape")
    _report_check("R5 R_available taper shape (linear / step / convex)", "linear", shape_metrics)

    lag_metrics = _run_variants(["linear", "exponential"], vary="lag_form")
    _report_check("R3 demand-adjustment lag response form (linear / exponential)", "linear", lag_metrics)

    print("=" * 100)
    print("Shape recommendation:")
    print(
        "  'step' is the least physically realistic R_available taper — real deliverability "
        "does not go full-rate to zero instantaneously. 'linear' or 'convex' (which agree closely "
        "above) are the defensible base case; the linear-vs-convex spread belongs in the error "
        "bars/band, not swept under an 'immaterial' label derived from onset alone."
    )


if __name__ == "__main__":
    main()
