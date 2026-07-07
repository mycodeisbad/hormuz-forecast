"""One-at-a-time (OFAT) sensitivity sweep for the benign-scenario depletion model.

For each banded Block A/B parameter, runs the existing simulation three times
— band LOW, baseline, band HIGH — holding every other parameter at baseline,
and reports the swing in TWO outcome metrics:
  - min_margin: Mbbl above B_floor at the trough.
  - peak_unmet_shortfall (mb/d) and its duration (days > 0): the A5a
    rationing-despite-reserves signal. A parameter can be inert for min_margin
    but decisive for rationing (max_withdrawal_rate is the clear case — it
    gates how much of a gap spike reserves can physically absorb before any
    of it shows up as B drainage at all).

LIMITATION: this is a one-factor-at-a-time sweep. It isolates each parameter's
individual leverage on the outcome but does NOT capture interactions between
parameters (e.g. P_fast low + T_rate high compounding worse than either alone).
Interaction effects are left to a future Monte-Carlo sweep over the full
parameter-band space.

Read-only: does not modify src/, params.yaml, or any equation. Block A/B scope,
benign scenario only (uses the Block B recovery curves the main model runs).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import yaml

from src.buffer import load_params
from src.model import SIMULATION_REQUIRED, load_config, run_simulation

ROOT = Path(__file__).resolve().parent.parent
PARAMS_PATH = ROOT / "params" / "params.yaml"
CONFIG_PATH = ROOT / "config.yaml"
CHART_PATH_MIN_MARGIN = ROOT / "validation" / "sensitivity_tornado_min_margin.png"
CHART_PATH_SHORTFALL = ROOT / "validation" / "sensitivity_tornado_unmet_shortfall.png"

# Block C/D params — out of scope for this Block A/B sweep, even though some
# carry non-null bands (epsilon, P0).
BLOCK_CD_EXCLUDED = {"epsilon", "eta_r", "kappa", "a", "P0"}

# Smoke-test placeholders, superseded by Block B curves, unused by the main run.
PLACEHOLDER_EXCLUDED = {
    "BP_ramp_days",
    "P_gulf_now",
    "P_gulf_ceiling",
    "P_gulf_ramp_days",
    "T_ramp_days",
}

# Derived values are not swept independently — re-derived inside coupled runs.
DERIVED_EXCLUDED = {"P_und"}

# Sweeping either of these must re-derive P_und = D_base - P_gulf_prewar so
# the baseline balance identity (P_und + P_gulf_prewar == D_base) still holds
# inside that run, instead of silently reintroducing a baseline residual.
COUPLED_TO_P_UND = {"D_base", "P_gulf_prewar"}


@dataclass
class SweepOutcome:
    min_margin: float
    breach: bool
    time_to_floor: int | None
    time_to_recovery: int | None
    peak_unmet_shortfall: float
    shortfall_duration: int


def _load_raw(path: Path) -> dict[str, Any]:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def _run(params: dict[str, float], T_cal: int, dt: float) -> SweepOutcome:
    result = run_simulation(params, T_cal=T_cal, dt=dt)
    o = result.outcome
    shortfalls = [s.unmet_shortfall for s in result.steps]
    return SweepOutcome(
        min_margin=o.min_margin,
        breach=o.breach,
        time_to_floor=o.time_to_floor,
        time_to_recovery=o.time_to_recovery,
        peak_unmet_shortfall=max(shortfalls),
        shortfall_duration=sum(1 for v in shortfalls if v > 0),
    )


def _params_with_override(
    baseline: dict[str, float], name: str, value: float
) -> dict[str, float]:
    params = dict(baseline)
    params[name] = value
    if name in COUPLED_TO_P_UND:
        params["P_und"] = params["D_base"] - params["P_gulf_prewar"]
    return params


def run_sweep() -> tuple[list[dict[str, Any]], SweepOutcome]:
    """Run the OFAT sweep. Returns (rows, baseline outcome)."""
    raw = _load_raw(PARAMS_PATH)
    baseline = load_params(PARAMS_PATH, required=SIMULATION_REQUIRED)
    config = load_config(CONFIG_PATH)
    T_cal = int(config["T_cal"])
    dt = float(config["dt"])

    baseline_outcome = _run(baseline, T_cal, dt)

    rows: list[dict[str, Any]] = []
    for name, entry in raw.items():
        if name in PLACEHOLDER_EXCLUDED or name in BLOCK_CD_EXCLUDED or name in DERIVED_EXCLUDED:
            continue
        band = entry.get("band")
        if band is None:
            continue
        baseline_value = baseline.get(name)
        if baseline_value is None:
            continue

        low, high = float(band[0]), float(band[1])

        out_low = _run(_params_with_override(baseline, name, low), T_cal, dt)
        out_high = _run(_params_with_override(baseline, name, high), T_cal, dt)
        out_base = baseline_outcome

        # --- min_margin metric ---
        margins = [out_low.min_margin, out_base.min_margin, out_high.min_margin]
        breaches = [out_low.breach, out_base.breach, out_high.breach]
        swing_min_margin = max(margins) - min(margins)
        breach_flips = len(set(breaches)) > 1

        if out_low.min_margin < out_high.min_margin:
            direction_toward_breach = "low"
        elif out_high.min_margin < out_low.min_margin:
            direction_toward_breach = "high"
        else:
            direction_toward_breach = "none"

        # --- unmet_shortfall metric ---
        shortfalls = [
            out_low.peak_unmet_shortfall,
            out_base.peak_unmet_shortfall,
            out_high.peak_unmet_shortfall,
        ]
        swing_shortfall = max(shortfalls) - min(shortfalls)
        rationing_states = [v > 0 for v in shortfalls]
        rationing_flips = len(set(rationing_states)) > 1

        if out_low.peak_unmet_shortfall > out_high.peak_unmet_shortfall:
            direction_toward_rationing = "low"
        elif out_high.peak_unmet_shortfall > out_low.peak_unmet_shortfall:
            direction_toward_rationing = "high"
        else:
            direction_toward_rationing = "none"

        rows.append(
            {
                "param": name,
                "baseline": baseline_value,
                "band_low": low,
                "band_high": high,
                "min_margin_low": out_low.min_margin,
                "min_margin_base": out_base.min_margin,
                "min_margin_high": out_high.min_margin,
                "swing_min_margin": swing_min_margin,
                "breach_flips": breach_flips,
                "direction_toward_breach": direction_toward_breach,
                "shortfall_low": out_low.peak_unmet_shortfall,
                "shortfall_base": out_base.peak_unmet_shortfall,
                "shortfall_high": out_high.peak_unmet_shortfall,
                "duration_low": out_low.shortfall_duration,
                "duration_base": out_base.shortfall_duration,
                "duration_high": out_high.shortfall_duration,
                "swing_shortfall": swing_shortfall,
                "rationing_flips": rationing_flips,
                "direction_toward_rationing": direction_toward_rationing,
                "coupled_to_P_und": name in COUPLED_TO_P_UND,
            }
        )

    return rows, baseline_outcome


def print_min_margin_table(rows: list[dict[str, Any]], baseline_outcome: SweepOutcome) -> None:
    ordered = sorted(rows, key=lambda r: r["swing_min_margin"], reverse=True)
    print("=" * 110)
    print("TABLE 1 — min_margin sensitivity (Mbbl above B_floor at the trough)")
    print(
        f"Baseline: min_margin={baseline_outcome.min_margin:.1f} Mbbl  breach={baseline_outcome.breach}  "
        f"time_to_floor={baseline_outcome.time_to_floor}  time_to_recovery={baseline_outcome.time_to_recovery}"
    )
    print("=" * 110)
    header = (
        f"{'param':<20} {'baseline':>10} {'band':>18} {'mm_low':>10} {'mm_base':>10} "
        f"{'mm_high':>10} {'swing':>10} {'breach_flips':>13} {'dir->breach':>12}"
    )
    print(header)
    print("-" * len(header))
    for r in ordered:
        band_str = f"[{r['band_low']:.2f}, {r['band_high']:.2f}]"
        coupled = " (couples P_und)" if r["coupled_to_P_und"] else ""
        print(
            f"{r['param']:<20} {r['baseline']:>10.3f} {band_str:>18} "
            f"{r['min_margin_low']:>10.1f} {r['min_margin_base']:>10.1f} {r['min_margin_high']:>10.1f} "
            f"{r['swing_min_margin']:>10.1f} {str(r['breach_flips']):>13} {r['direction_toward_breach']:>12}{coupled}"
        )
    print("=" * 110)


def print_shortfall_table(rows: list[dict[str, Any]], baseline_outcome: SweepOutcome) -> None:
    ordered = sorted(rows, key=lambda r: r["swing_shortfall"], reverse=True)
    print()
    print("=" * 110)
    print("TABLE 2 — peak unmet_shortfall sensitivity (mb/d, rationing-despite-reserves)")
    print(
        f"Baseline: peak_unmet_shortfall={baseline_outcome.peak_unmet_shortfall:.2f} mb/d  "
        f"duration={baseline_outcome.shortfall_duration} days"
    )
    print("=" * 110)
    header = (
        f"{'param':<20} {'baseline':>10} {'band':>18} {'sf_low':>8} {'sf_base':>8} {'sf_high':>8} "
        f"{'dur_low':>8} {'dur_base':>9} {'dur_high':>9} {'swing':>8} {'ration_flips':>13} {'dir->ration':>12}"
    )
    print(header)
    print("-" * len(header))
    for r in ordered:
        band_str = f"[{r['band_low']:.2f}, {r['band_high']:.2f}]"
        coupled = " (couples P_und)" if r["coupled_to_P_und"] else ""
        print(
            f"{r['param']:<20} {r['baseline']:>10.3f} {band_str:>18} "
            f"{r['shortfall_low']:>8.2f} {r['shortfall_base']:>8.2f} {r['shortfall_high']:>8.2f} "
            f"{r['duration_low']:>8} {r['duration_base']:>9} {r['duration_high']:>9} "
            f"{r['swing_shortfall']:>8.2f} {str(r['rationing_flips']):>13} {r['direction_toward_rationing']:>12}{coupled}"
        )
    print("=" * 110)


def print_summary(rows: list[dict[str, Any]]) -> None:
    by_min_margin = sorted(rows, key=lambda r: r["swing_min_margin"], reverse=True)
    by_shortfall = sorted(rows, key=lambda r: r["swing_shortfall"], reverse=True)

    breach_flip_rows = [r for r in rows if r["breach_flips"]]
    rationing_flip_rows = [r for r in rows if r["rationing_flips"]]

    print()
    print("Params where breach_flips=TRUE (alone can flip min_margin across the floor):")
    if breach_flip_rows:
        for r in breach_flip_rows:
            print(
                f"  - {r['param']}: band=[{r['band_low']:.2f}, {r['band_high']:.2f}] "
                f"pushes toward breach at the {r['direction_toward_breach']} end"
            )
    else:
        print("  (none)")

    print()
    print("Params where rationing_flips=TRUE (alone can turn rationing on/off):")
    if rationing_flip_rows:
        for r in rationing_flip_rows:
            print(
                f"  - {r['param']}: band=[{r['band_low']:.2f}, {r['band_high']:.2f}] "
                f"sf_low={r['shortfall_low']:.2f} sf_base={r['shortfall_base']:.2f} "
                f"sf_high={r['shortfall_high']:.2f} (pushes toward rationing at the "
                f"{r['direction_toward_rationing']} end)"
            )
    else:
        print("  (none)")

    print()
    print("Top 5 by min_margin swing (sourcing priorities for breach risk):")
    for r in by_min_margin[:5]:
        print(f"  {r['param']:<20} swing={r['swing_min_margin']:.1f} Mbbl")

    print()
    print("Top 5 by unmet_shortfall swing (sourcing priorities for rationing risk):")
    for r in by_shortfall[:5]:
        print(
            f"  {r['param']:<20} swing={r['swing_shortfall']:.2f} mb/d  "
            f"(duration {r['duration_low']}/{r['duration_base']}/{r['duration_high']} days)"
        )

    mwr = next((r for r in rows if r["param"] == "max_withdrawal_rate"), None)
    if mwr is not None:
        print()
        print("max_withdrawal_rate explicit check (A5a cap — now wired, previously a no-op):")
        print(
            f"  band=[{mwr['band_low']:.2f}, {mwr['band_high']:.2f}]  "
            f"min_margin: low={mwr['min_margin_low']:.1f} base={mwr['min_margin_base']:.1f} high={mwr['min_margin_high']:.1f}  "
            f"(swing={mwr['swing_min_margin']:.1f})"
        )
        print(
            f"  peak_unmet_shortfall: low={mwr['shortfall_low']:.2f} base={mwr['shortfall_base']:.2f} "
            f"high={mwr['shortfall_high']:.2f}  (swing={mwr['swing_shortfall']:.2f})  "
            f"rationing_flips={mwr['rationing_flips']}"
        )


def _plot_tornado(
    rows: list[dict[str, Any]],
    *,
    swing_key: str,
    flip_key: str,
    xlabel: str,
    title: str,
    ref_value: float,
    ref_label: str,
    out_path: Path,
) -> None:
    ordered = sorted(rows, key=lambda r: r[swing_key])  # ascending -> largest at top via barh order
    names = [r["param"] for r in ordered]
    swings = [r[swing_key] for r in ordered]
    colors = ["crimson" if r[flip_key] else "gray" for r in ordered]

    fig, ax = plt.subplots(figsize=(10, max(4, 0.35 * len(ordered))))
    ax.barh(names, swings, color=colors)
    ax.axvline(
        ref_value,
        color="steelblue",
        linestyle="--",
        linewidth=1.5,
        label=ref_label,
    )
    ax.set_xlabel(xlabel)
    ax.set_title(title)
    ax.legend(loc="lower right")
    ax.grid(True, axis="x", alpha=0.3)
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def plot_tornado_min_margin(rows: list[dict[str, Any]], baseline_outcome: SweepOutcome) -> None:
    _plot_tornado(
        rows,
        swing_key="swing_min_margin",
        flip_key="breach_flips",
        xlabel="Swing in min_margin (Mbbl) across [band_low, baseline, band_high]",
        title="One-at-a-time sensitivity — min_margin swing by parameter\n(red = breach_flips True)",
        ref_value=baseline_outcome.min_margin,
        ref_label=f"baseline min_margin ({baseline_outcome.min_margin:.0f} Mbbl)",
        out_path=CHART_PATH_MIN_MARGIN,
    )


def plot_tornado_shortfall(rows: list[dict[str, Any]], baseline_outcome: SweepOutcome) -> None:
    _plot_tornado(
        rows,
        swing_key="swing_shortfall",
        flip_key="rationing_flips",
        xlabel="Swing in peak unmet_shortfall (mb/d) across [band_low, baseline, band_high]",
        title="One-at-a-time sensitivity — peak unmet_shortfall swing by parameter\n(red = rationing_flips True)",
        ref_value=baseline_outcome.peak_unmet_shortfall,
        ref_label=f"baseline peak_unmet_shortfall ({baseline_outcome.peak_unmet_shortfall:.1f} mb/d)",
        out_path=CHART_PATH_SHORTFALL,
    )


def main() -> None:
    rows, baseline_outcome = run_sweep()
    print_min_margin_table(rows, baseline_outcome)
    print_shortfall_table(rows, baseline_outcome)
    print_summary(rows)
    plot_tornado_min_margin(rows, baseline_outcome)
    plot_tornado_shortfall(rows, baseline_outcome)
    print()
    print(f"tornado chart (min_margin) -> {CHART_PATH_MIN_MARGIN}")
    print(f"tornado chart (unmet_shortfall) -> {CHART_PATH_SHORTFALL}")


if __name__ == "__main__":
    main()
