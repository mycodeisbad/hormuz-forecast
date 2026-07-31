"""Generate the w/e 2026-07-31 WPSR registration's numbers (specs/06 §5,
the flow-balance-ex-adjustment primary-metric structure) off code, per the
standing "registrations are GENERATED then COMMITTED" rule — the same rule
scripts/generate_wpsr_registration.py implements for the OLD (total-
including-adjustment) structure.

This is a SEPARATE script, not a flag on the old one, because the two
structures differ in what "primary" even means (ex-adjustment flow balance
vs. total including adjustment) — see predictions/2026-08-03-wpsr-
registration.md Step 0 for the full rationale. Reuses
src.us_balance.weekly_registration_rows (the same build-1 entry point the
old script uses) unmodified: passing adjustment=(0.0, 0.0, 0.0) makes its
`total_us_crude_delta_mbbl` output exactly the ex-adjustment flow balance
(production + transfers + imports - exports - refinery_inputs), since that
row is SPR-policy-independent by construction and the adjustment tuple's
central/lo/hi all cancel to zero. No src/ mechanism change was needed.

Usage:
    python -m scripts.generate_wpsr_registration_ex_adjustment
"""

from __future__ import annotations

import datetime
import json
import subprocess

from src.model import ROOT, _load_raw_params
from src.buffer import load_params
from src.spr import SPR_SCENARIOS  # noqa: F401  (documents the ledger-level enum this registration does NOT use)
from src.us_balance import weekly_registration_rows

WEEK_ENDING = datetime.date(2026, 7, 31)

REQUIRED = {
    "us_crude_production_week_jul24_mbd", "us_crude_production_wow_volatility_mbd",
    "us_crude_imports_week_jul24_mbd", "us_crude_imports_wow_volatility_mbd",
    "us_crude_exports_week_jul24_mbd", "us_crude_exports_wow_volatility_mbd",
    "us_refinery_crude_inputs_week_jul24_mbd", "us_refinery_crude_inputs_wow_volatility_mbd",
    "us_crude_transfers_to_supply_weekly", "us_crude_transfers_wow_volatility_mbd",
    "eia_adjustment_4wk_avg_mbd",
    "spr_current_pace", "spr_draw_week_jul03_mbbl",
}


def _generating_commit() -> str | None:
    try:
        out = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True,
        )
        return out.stdout.strip()
    except Exception:
        return None


def _generating_commit_date(commit: str | None) -> str | None:
    """The actual commit date of `commit` (YYYY-MM-DD, local to the commit's
    own author date) — added 2026-08-03 (amendment to predictions/2026-08-03-
    wpsr-registration.md) after that registration's hand-assembled `registered:`
    frontmatter field (2026-08-03) didn't match its generating commit's real
    date (4f8745c landed 2026-07-30) — the second such date-label mismatch.
    Whoever hand-assembles the .md registration from this script's output
    should copy THIS field into `registered:`, not a supplied/guessed date."""
    if commit is None:
        return None
    try:
        out = subprocess.run(
            ["git", "log", "-1", "--format=%ad", "--date=short", commit],
            cwd=ROOT, capture_output=True, text=True, check=True,
        )
        return out.stdout.strip()
    except Exception:
        return None


def _band(params: dict, raw: dict, central_key: str, vol_key: str) -> tuple[float, float, float]:
    """(central, lo, hi) for a term whose CENTRAL is a persistence value and
    whose BAND is a WoW-change-volatility param (central 0.0, symmetric)."""
    central = params[central_key]
    lo, hi = raw[vol_key]["band"]
    return central, central + float(lo), central + float(hi)


def build_registration() -> dict:
    raw = _load_raw_params(ROOT / "params" / "params.yaml")
    params = load_params(ROOT / "params" / "params.yaml", required=REQUIRED)

    production = _band(params, raw, "us_crude_production_week_jul24_mbd", "us_crude_production_wow_volatility_mbd")
    imports = _band(params, raw, "us_crude_imports_week_jul24_mbd", "us_crude_imports_wow_volatility_mbd")
    exports = _band(params, raw, "us_crude_exports_week_jul24_mbd", "us_crude_exports_wow_volatility_mbd")
    refinery_inputs = _band(
        params, raw, "us_refinery_crude_inputs_week_jul24_mbd", "us_refinery_crude_inputs_wow_volatility_mbd"
    )
    transfers = _band(params, raw, "us_crude_transfers_to_supply_weekly", "us_crude_transfers_wow_volatility_mbd")

    # PRIMARY (ex-adjustment): adjustment=(0,0,0) makes weekly_registration_rows'
    # total_us_crude_delta_mbbl row exactly the ex-adjustment flow balance.
    primary_rows = weekly_registration_rows(
        WEEK_ENDING,
        production=production, imports=imports, exports=exports,
        refinery_inputs=refinery_inputs, adjustment=(0.0, 0.0, 0.0), transfers=transfers,
        spr_draw_central_mbbl=0.0, spr_scenario="spr_halt",  # SPR-independent row; scenario/draw unused by `total`
    )
    primary = next(r for r in primary_rows if r.metric == "total_us_crude_delta_mbbl")

    adj_central = params["eia_adjustment_4wk_avg_mbd"]
    adj_lo, adj_hi = raw["eia_adjustment_4wk_avg_mbd"]["band"]
    adj_lo, adj_hi = float(adj_lo) * 7.0, float(adj_hi) * 7.0
    adj_central_mbbl = adj_central * 7.0

    composite_central = primary.central + adj_central_mbbl
    composite_lo = primary.band[0] + adj_lo
    composite_hi = primary.band[1] + adj_hi

    spr_draw_by_path = {
        "spr_halt": 0.0,
        "spr_persistence_recent_pace": params["spr_current_pace"] * 7.0,
        "spr_accelerated": params["spr_draw_week_jul03_mbbl"],
    }
    commercial_by_path = {
        path: primary.central + adj_central_mbbl + draw
        for path, draw in spr_draw_by_path.items()
    }

    generating_commit = _generating_commit()
    return {
        "week_ending": WEEK_ENDING.isoformat(),
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "generating_commit": generating_commit,
        # The commit's ACTUAL date — copy this into the .md's `registered:`
        # frontmatter field, not a separately supplied/guessed date. See
        # _generating_commit_date's docstring for why this field exists.
        "registered_date": _generating_commit_date(generating_commit),
        "primary_metric": {
            "name": "flow_balance_ex_adjustment_mbbl",
            "central": primary.central,
            "band": list(primary.band),
        },
        "adjustment_line": {
            "name": "adjustment_mbbl",
            "central": adj_central_mbbl,
            "band": [adj_lo, adj_hi],
        },
        "total_derived_composite": {
            "name": "total_us_crude_change_mbbl",
            "central": composite_central,
            "band": [composite_lo, composite_hi],
        },
        "commercial_conditionals_mbbl": commercial_by_path,
        "spr_draw_by_path_mbbl": spr_draw_by_path,
    }


def main() -> None:
    reg = build_registration()
    out_path = ROOT / "outputs" / "wpsr_registration_ex_adjustment_2026-07-31.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(reg, indent=2) + "\n", encoding="utf-8")
    print(f"Generated w/e {reg['week_ending']} ex-adjustment registration -> {out_path}")
    print(f"  generating_commit: {reg['generating_commit']} (dated {reg['registered_date']})")
    print(f"  primary (ex-adjustment): central={reg['primary_metric']['central']:.3f} "
          f"band={[round(x, 3) for x in reg['primary_metric']['band']]}")
    print(f"  adjustment line: central={reg['adjustment_line']['central']:.3f} "
          f"band={[round(x, 3) for x in reg['adjustment_line']['band']]}")
    print(f"  total (derived composite): central={reg['total_derived_composite']['central']:.3f} "
          f"band={[round(x, 3) for x in reg['total_derived_composite']['band']]}")
    for path, central in reg["commercial_conditionals_mbbl"].items():
        print(f"  commercial[{path}]: {central:.3f} Mbbl (spr_draw={reg['spr_draw_by_path_mbbl'][path]:.3f})")


if __name__ == "__main__":
    main()
