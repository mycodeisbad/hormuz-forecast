"""Render docs/event_ledger.yaml (data, append-only) into docs/EVENT_LEDGER.md
(generated, tracked, regenerable) — deterministic, byte-identical on re-run.

Usage: python -m scripts.render_event_ledger
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent.parent
LEDGER_PATH = ROOT / "docs" / "event_ledger.yaml"
OUTPUT_PATH = ROOT / "docs" / "EVENT_LEDGER.md"


def load_ledger(path: Path | str = LEDGER_PATH) -> dict[str, Any]:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def _md_escape(text: Any) -> str:
    """Escape a value for a markdown table cell: pipes and newlines only."""
    return str(text).replace("|", "\\|").replace("\n", " ")


def _render_events(events: list[dict[str, Any]]) -> str:
    lines = [
        "## Events (chronological)",
        "",
        "| ID | Date | Headline | Tier | Affects | Adjudication | Commit |",
        "|---|---|---|---|---|---|---|",
    ]
    for ev in sorted(events, key=lambda e: (e["date_occurred"], e["id"])):
        affects = ", ".join(ev.get("affects") or []) or "—"
        commit = ev.get("commit") or "—"
        backfilled = " (backfilled)" if ev.get("backfilled") else ""
        date_cell = f"{ev['date_occurred']}{backfilled}"
        lines.append(
            f"| {ev['id']} | {date_cell} | {_md_escape(ev['headline'])} | "
            f"{ev['source_tier']} | {_md_escape(affects)} | {ev['adjudication']} | {commit} |"
        )
    return "\n".join(lines)


def _render_watch_table(watch_conditions: list[dict[str, Any]]) -> str:
    lines = [
        "## Watch conditions (sorted by next review)",
        "",
        "| Param | Next review | Cadence | Trigger | Expected direction | Resource action |",
        "|---|---|---|---|---|---|",
    ]
    for w in sorted(watch_conditions, key=lambda w: (w["next_review"], w["param"])):
        lines.append(
            f"| {w['param']} | {w['next_review']} | {w['cadence']} | "
            f"{_md_escape(w['trigger'])} | {_md_escape(w['expected_direction'])} | "
            f"{_md_escape(w['resource_action'])} |"
        )
    return "\n".join(lines)


def render(ledger: dict[str, Any]) -> str:
    events = ledger.get("events") or []
    watch_conditions = ledger.get("watch_conditions") or []
    parts = [
        "# Event Ledger",
        "",
        "GENERATED FILE — do not hand-edit. Regenerate with "
        "`python -m scripts.render_event_ledger` from `docs/event_ledger.yaml` "
        "(the source of record; this file is a rendering, never a source).",
        "",
        _render_events(events),
        "",
        _render_watch_table(watch_conditions),
        "",
    ]
    return "\n".join(parts)


def main() -> None:
    ledger = load_ledger()
    OUTPUT_PATH.write_text(render(ledger), encoding="utf-8", newline="\n")
    print(f"Rendered {len(ledger.get('events') or [])} events, "
          f"{len(ledger.get('watch_conditions') or [])} watch conditions -> {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
