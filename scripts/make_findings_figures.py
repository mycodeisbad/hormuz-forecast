"""Generate the four FINDINGS.md figures from the frozen benign run.

Deterministic: central parameters only (no sampling; config seed 42 unused but
honored), pinned deps (requirements.lock). Re-running produces byte-identical
PNGs. No parameter differs from the frozen benign configuration:
  - Cascade figure: eia_steo mode, unified ledger (the registered-prediction run)
  - Race figure: futures_implied mode, unified ledger (the MODEL_CARD mispricing run)
  - Mechanism / discipline figures: documented values from MODEL_CARD.md / CLAIMS.md

Run: python scripts/make_findings_figures.py
Output: docs/figures/*.png (150 dpi)
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.buffer import CHINA_DECOMP_PLACEHOLDER_REQUIRED, PLACEHOLDER_REQUIRED
from src.model import (
    SIMULATION_REQUIRED,
    _load_raw_params,
    _resolve_placeholders,
    apply_buffer_scope,
    load_config,
    load_params,
    run_simulation,
)

FIG_DIR = ROOT / "docs" / "figures"
DPI = 150

STYLE = {
    "figure.figsize": (10, 5.5),
    "font.size": 10,
    "axes.titlesize": 12,
    "axes.titleweight": "bold",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "grid.linewidth": 0.6,
    "legend.frameon": False,
    "savefig.dpi": DPI,
    "savefig.bbox": "tight",
}

BLUE = "#2B6CB0"
RED = "#C53030"
GRAY = "#4A5568"
ORANGE = "#DD6B20"
GREEN = "#2F855A"
SHADE = "#FED7D7"


def frozen_run(p_mkt_mode: str):
    """The frozen benign unified-ledger run (China + IEA ledgers, hidden supply)."""
    raw = _load_raw_params(ROOT / "params" / "params.yaml")
    params = load_params(ROOT / "params" / "params.yaml", required=SIMULATION_REQUIRED)
    _resolve_placeholders(raw, params, set(PLACEHOLDER_REQUIRED) | CHINA_DECOMP_PLACEHOLDER_REQUIRED)
    config = load_config(ROOT / "config.yaml")
    commercial = apply_buffer_scope(params, "commercial")
    result = run_simulation(
        commercial,
        T_cal=int(config["T_cal"]),
        dt=float(config["dt"]),
        p_mkt_mode=p_mkt_mode,
        r_available_shape=str(config.get("r_available_shape", "linear")),
        lag_form=str(config.get("lag_form", "linear")),
        include_hidden_supply=True,
        include_china_decomposition=True,
        include_iea_depleting=True,
    )
    return result, commercial


def first_day(steps, pred) -> int | None:
    for s in steps:
        if pred(s):
            return int(s.t)
    return None


def source_note(fig, text: str, y: float = 0.01) -> None:
    fig.text(0.01, y, text, fontsize=7.5, color=GRAY, va="top" if y < 0 else "bottom")


def fig_cascade() -> None:
    result, params = frozen_run("eia_steo")
    steps = result.steps
    t = [s.t for s in steps]
    B = [s.B for s in steps]

    backlog_day = first_day(steps, lambda s: s.BL_stock <= 1e-9)
    taper_day = first_day(steps, lambda s: s.iea_committed_remaining < params["iea_taper_cushion"])
    china_day = first_day(steps, lambda s: s.china_reserve_remaining <= 1e-9)
    # Taper decays asymptotically — "effectively exhausted" below 5 Mbbl (~day 323 per docs).
    iea_zero_day = first_day(steps, lambda s: s.iea_committed_remaining < 5.0)
    trough_step = min(steps, key=lambda s: s.B)
    b133 = next(s.B for s in steps if s.t >= 133)

    fig, ax = plt.subplots()
    ax.plot(t, B, color=BLUE, lw=2, label="OECD commercial inventory B(t)")

    def clock(day, label, y_frac):
        if day is None:
            return
        ax.axvline(day, color=GRAY, lw=0.9, ls="--", alpha=0.7)
        ax.annotate(f"{label}\n(day ~{day})", xy=(day, min(B) + y_frac * (max(B) - min(B))),
                    fontsize=8, color=GRAY, ha="left", xytext=(day + 4, min(B) + y_frac * (max(B) - min(B))))

    clock(backlog_day, "floating-storage\nbacklog exhausted", 0.92)
    clock(taper_day, "IEA release\ntaper begins", 0.70)
    clock(china_day, "China reserve\nexhausts", 0.50)
    clock(iea_zero_day, "IEA release\neffectively exhausted", 0.30)

    ax.plot(trough_step.t, trough_step.B, "o", color=BLUE, ms=6)
    ax.annotate(f"trough ≈ {trough_step.B:,.0f} Mbbl\n(day {int(trough_step.t)})",
                xy=(trough_step.t, trough_step.B), xytext=(trough_step.t - 78, trough_step.B - 8),
                fontsize=8.5, color=BLUE)

    ax.axvline(133, color=RED, lw=1.4)
    pct_down = (1.0 - b133 / steps[0].B) * 100.0
    ax.annotate(f"escalation: MOU collapse (Jul 8, day 133)\nbuffer already down to ≈ {b133:,.0f} Mbbl (−{pct_down:.0f}%)",
                xy=(133, b133), xytext=(140, b133 + 60), fontsize=8.5, color=RED,
                arrowprops=dict(arrowstyle="->", color=RED, lw=0.9))

    ax.set_title("The cascade: each buffer runs down on its own clock")
    ax.set_xlabel("Days since crisis onset (day 0 = Feb 25, 2026)")
    ax.set_ylabel("OECD commercial inventory (Mbbl)")
    ax.legend(loc="lower left")
    source_note(fig, "Frozen benign run, unified ledger, EIA-STEO price path (make run configuration). "
                     "Central parameters; MC trough band [857, 1150] Mbbl p5–p95 (docs/CLAIMS.md C12).")
    fig.savefig(FIG_DIR / "fig_a_cascade.png")
    plt.close(fig)


def fig_race() -> None:
    result, params = frozen_run("futures_implied")
    steps = result.steps
    P0 = params.get("P0", 72.0)
    ceiling = min(150.0, 2.0 * P0)
    t = [s.t for s in steps]
    p_star = [s.P_star for s in steps]
    p_mkt = [s.P_mkt for s in steps]

    fig, ax = plt.subplots()

    # Shade contiguous intervals where P_star exceeds the valid-range guard.
    above = [s.P_star > ceiling for s in steps]
    start = None
    shaded = False
    for i, flag in enumerate(above + [False]):
        if flag and start is None:
            start = t[i]
        elif not flag and start is not None:
            ax.axvspan(start, t[min(i, len(t) - 1)], color=SHADE, alpha=0.55,
                       label=None if shaded else "P★ above valid range —\nordinal only, magnitude not interpretable")
            shaded = True
            start = None

    ax.plot(t, p_star, color=RED, lw=1.8, label="P★ rationing-avoidance price (solved)")
    ax.plot(t, p_mkt, color=BLUE, lw=1.8, label="P_mkt market price (futures-implied input)")
    ax.axhline(ceiling, color=GRAY, lw=1, ls=":")
    ax.annotate(f"linear-elasticity validity ceiling = 2×P0 = ${ceiling:.0f}",
                xy=(280, ceiling), xytext=(268, ceiling - 22), fontsize=8, color=GRAY)

    ax.axvline(121, color=GREEN, lw=1.2)
    ax.annotate("day 121 (Jun 26): futures curve near contango —\nmarket's 'all clear', 5 days before Q3",
                xy=(121, 76), xytext=(3, 205), fontsize=8.5, color=GREEN,
                arrowprops=dict(arrowstyle="->", color=GREEN, lw=0.9))
    for day, lbl in ((188, "IEA taper\n(day ~188)"), (249, "China exhausts\n(day ~249)")):
        ax.axvline(day, color=GRAY, lw=0.9, ls="--", alpha=0.7)
        ax.annotate(lbl, xy=(day, 30), fontsize=8, color=GRAY, xytext=(day + 3, 22))

    ax.set_title("The race: required price vs market price — direction, not magnitude")
    ax.set_xlabel("Days since crisis onset (day 0 = Feb 25, 2026)")
    ax.set_ylabel("Price ($/bbl)")
    ax.legend(loc="upper right", fontsize=8.5)
    source_note(fig, "Frozen benign run, unified ledger, futures_implied P_mkt (EIA weekly Brent anchors). "
                     "Shaded: p_star_out_of_valid_range guard active (src/price.py) — direction citable, $ level not.")
    fig.savefig(FIG_DIR / "fig_b_race.png")
    plt.close(fig)


def fig_mechanism() -> None:
    channels = [
        ("Government-mandated rationing", 0.9, GRAY),
        ("Physical shortage", 0.8, ORANGE),
        ("Price-elastic response", 0.6, BLUE),
    ]
    fig, ax = plt.subplots(figsize=(10, 3.2))
    left = 0.0
    for name, val, color in channels:
        ax.barh(0, val, left=left, color=color, height=0.5)
        ax.text(left + val / 2, 0, f"{name}\n{val} mb/d", ha="center", va="center",
                fontsize=9, color="white", fontweight="bold")
        left += val

    ax.text(2.3, 0.42, "price cleared ~26% of the adjustment — the rest happened outside the price system",
            ha="right", fontsize=9.5, color=GRAY, style="italic")
    ax.set_title("The mechanism: how the 2.3 mb/d demand adjustment actually cleared (Q2–Q3 2026)")
    ax.set_xlabel("Demand adjustment (mb/d)")
    ax.set_xlim(0, 2.45)
    ax.set_yticks([])
    ax.grid(False)
    source_note(fig, "EIA June 2026 STEO total demand swing (2.3 mb/d), channel decomposition per "
                     "MODEL_CARD.md / docs/CLAIMS.md C5. Channel boundaries carry ±30% assignment uncertainty.",
                y=-0.08)
    fig.savefig(FIG_DIR / "fig_c_mechanism.png")
    plt.close(fig)


def fig_discipline() -> None:
    # (label, placeholder value, sourced value, unit) — MODEL_CARD Finding #5 + Cape correction.
    rows = [
        ("Cape routing pulse", 290.0, 93.0, "Mbbl"),
        ("Out-of-model supply (total)", 5.5, 4.7, "mb/d"),
        ("Dark-fleet supply", 2.0, 1.0, "mb/d"),
        ("China reserve draw", 3.0, 1.6, "mb/d"),
        ("IEA strategic draw", 3.5, 1.8, "mb/d"),
        ("Price elasticity eps_h", 0.04, 0.015, ""),
    ]
    fig, ax = plt.subplots(figsize=(10, 4.6))
    y = list(range(len(rows)))[::-1]
    for yi, (label, before, after, unit) in zip(y, rows):
        pct = after / before * 100.0
        ax.barh(yi, 100.0, color="#CBD5E0", height=0.55)
        ax.barh(yi, pct, color=BLUE, height=0.55)
        ax.text(101.5, yi, f"{before:g} → {after:g} {unit}  (−{100 - pct:.0f}%)",
                va="center", fontsize=9, color=GRAY)
        ax.text(-2, yi, label, va="center", ha="right", fontsize=9.5)

    ax.set_title("The discipline: every re-sourced parameter revised downward — direction findings survived all of them")
    ax.set_xlabel("Sourced value as % of initial placeholder")
    ax.set_xlim(0, 160)
    ax.set_yticks([])
    ax.grid(axis="y", visible=False)
    source_note(fig, "MODEL_CARD.md Headline Finding #5 (placeholder → sourced values) plus the Cape-routing "
                     "correction (params.yaml, Kpler June 17 2026). eps_h literature medium-run range: 0.08–0.12.",
                y=-0.05)
    fig.savefig(FIG_DIR / "fig_d_discipline.png")
    plt.close(fig)


def main() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update(STYLE)
    fig_cascade()
    fig_race()
    fig_mechanism()
    fig_discipline()
    for f in sorted(FIG_DIR.glob("*.png")):
        print(f"wrote {f.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
