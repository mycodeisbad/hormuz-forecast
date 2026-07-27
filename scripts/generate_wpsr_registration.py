"""Generate registration-format WPSR rows (specs/06 §5) for a given week,
off code rather than hand-computed — the entry point the weekly registration
cadence should run through (2026-07-27 Module 1 wiring pass).

Reproduces predictions/2026-07-28-wpsr-registration.md's methodology (commit
f19a91c) as corrected by predictions/2026-07-26-wpsr-registration-amendment.md
(commit b2087a4) — see src.model.generate_wpsr_registration_rows's docstring
for the exact band-construction rules this carries forward.

Usage:
    python -m scripts.generate_wpsr_registration --week-ending 2026-07-24
    python -m scripts.generate_wpsr_registration --week-ending 2026-07-24 --out outputs/wpsr_registration_rows.json

Per specs/06 §5: registrations are GENERATED then COMMITTED — the commit
hash this script ran under (best-effort: `git rev-parse HEAD` at run time)
is written into the output's `generating_commit` field, so the registration
file that eventually gets hand-assembled from this output can cite it,
per specs/06 §5's own requirement.
"""

from __future__ import annotations

import argparse
import datetime
import json
import subprocess
from pathlib import Path

from src.model import (
    REGISTRATION_SPR_PATHS,
    ROOT,
    _load_raw_params,
    generate_wpsr_registration_rows,
    load_params,
)

DEFAULT_OUTPUT_PATH = ROOT / "outputs" / "wpsr_registration_rows.json"


def _generating_commit() -> str | None:
    try:
        out = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True,
        )
        return out.stdout.strip()
    except Exception:
        return None


def build_registration(week_ending: datetime.date) -> dict:
    raw = _load_raw_params(ROOT / "params" / "params.yaml")
    params = load_params(ROOT / "params" / "params.yaml")
    rows_by_path = generate_wpsr_registration_rows(params, raw, week_ending)

    total_row = rows_by_path["spr_halt"][2]  # total_us_crude_delta_mbbl — SPR-path-independent by construction
    return {
        "week_ending": week_ending.isoformat(),
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "generating_commit": _generating_commit(),
        "primary_metric": {
            "name": "total_us_crude_stock_change_mbbl",
            "central": total_row.central,
            "band": list(total_row.band),
            "conditioning_scenario": None,
        },
        "secondary_metrics": [
            {
                "name": "commercial_crude_change_mbbl",
                "conditioning_scenario": path,
                "central": rows_by_path[path][0].central,
                "band": list(rows_by_path[path][0].band),
                "policy_input": True,
                "predicted": False,
            }
            for path in REGISTRATION_SPR_PATHS
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--week-ending", required=True, type=datetime.date.fromisoformat)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUTPUT_PATH)
    args = parser.parse_args()

    registration = build_registration(args.week_ending)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(registration, indent=2) + "\n", encoding="utf-8")
    print(f"Generated WPSR registration for week ending {args.week_ending} -> {args.out}")
    print(f"  total_us_crude_stock_change_mbbl: central={registration['primary_metric']['central']:.3f} "
          f"band={registration['primary_metric']['band']}")


if __name__ == "__main__":
    main()
