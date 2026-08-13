"""Tests for docs/SOURCES.md's source registry.

Every params.yaml `source:` field should resolve to a registered source in
docs/SOURCES.md's fenced YAML registry (substring match, case-insensitive).
Known, already-investigated gaps are pinned in KNOWN_UNRESOLVED_SOURCES
(docs/SOURCES.md §5) rather than silently passed or auto-added — if one gets
fixed (a source field is edited to name its organization), this test fails
until the pin is removed, so the registry and the pin list never drift apart.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
PARAMS_PATH = ROOT / "params" / "params.yaml"
SOURCES_PATH = ROOT / "docs" / "SOURCES.md"

FENCED_YAML_RE = re.compile(r"```yaml\n(.*?)\n```", re.DOTALL)

# Params whose source: field is known, as of this writing, NOT to resolve
# against the registry — each with the reason, per docs/SOURCES.md §5. Do not
# add a new entry here to silence a failure without also adding the same
# param + reason to that section of the doc; the two must stay in sync.
KNOWN_UNRESOLVED_SOURCES: dict[str, str] = {
    "max_withdrawal_rate": "Almost certainly the same DOE-sourced 4.4 mb/d figure spr_deliverability_nominal cites explicitly, but this legacy (Block-A-sensitivity-only, validation/sensitivity.py) param's own field never names DOE.",
    "futures_anchor_price_0": "No source organization named at all ('Sep-2026 Brent futures settlement, 2026-07-15.') — a citation-hygiene gap surfaced by building the registry.",
    "futures_anchor_price_1": "No source organization named at all ('Close, 2026-07-17, post-Kuwait-strike.') — a citation-hygiene gap surfaced by building the registry.",
    "P0": "'pre-crisis Brent' — the open-adjudication anchor (specs/06 §7); genuinely unresolved, not merely under-cited.",
    "restart_onset_days": "Cites the Pass-1 research doc (docs/research/2026-08-06-gulf-production-response-hormuz-reopening.md) directly without also naming the underlying primary/press organization — coupling build C2, specs/06 §10 item 3.",
    "shutdown_lag_days": "Cites docs/event_ledger.yaml (Kuwait force-majeure timing) without naming the press/wire organization that reported it — coupling build C2, specs/06 §10 item 3.",
}


@pytest.fixture
def raw_params() -> dict:
    with open(PARAMS_PATH, encoding="utf-8") as f:
        return yaml.safe_load(f)


@pytest.fixture
def source_registry() -> list[dict]:
    text = SOURCES_PATH.read_text(encoding="utf-8")
    match = FENCED_YAML_RE.search(text)
    assert match, "docs/SOURCES.md must contain a fenced ```yaml registry block"
    parsed = yaml.safe_load(match.group(1))
    return parsed["sources"]


def _resolves(source_text: str, registry: list[dict]) -> bool:
    lowered = source_text.lower()
    return any(m.lower() in lowered for entry in registry for m in entry["match"])


def test_registry_entries_are_well_formed(source_registry: list[dict]) -> None:
    ids = [entry["id"] for entry in source_registry]
    assert len(ids) == len(set(ids)), "duplicate source ids in the registry"
    for entry in source_registry:
        assert entry.get("tier"), f"source {entry.get('id')!r} missing a tier"
        assert entry.get("match"), f"source {entry.get('id')!r} has no match strings"


def test_every_params_source_resolves_or_is_a_known_gap(
    raw_params: dict, source_registry: list[dict]
) -> None:
    violations: list[tuple[str, str]] = []
    for name, entry in raw_params.items():
        if not isinstance(entry, dict):
            continue
        source_text = entry.get("source")
        if source_text is None:
            continue
        source_text = str(source_text)
        if _resolves(source_text, source_registry):
            continue
        if name in KNOWN_UNRESOLVED_SOURCES:
            continue
        violations.append((name, source_text[:200]))

    assert not violations, (
        "params.yaml source field(s) do not resolve to any docs/SOURCES.md "
        "registry entry and are not pinned in KNOWN_UNRESOLVED_SOURCES — "
        "either the source field needs a named organization, or the "
        "registry's match keys need widening (never both silently):\n"
        + "\n".join(f"  - {name}: {text!r}" for name, text in violations)
    )


def test_known_unresolved_sources_still_exist_and_are_still_unresolved(
    raw_params: dict, source_registry: list[dict]
) -> None:
    """Guards the pin list itself: every pinned param must still exist and
    must still genuinely fail to resolve — otherwise the pin is stale (either
    the param was removed, or its source field was fixed) and should be
    deleted from KNOWN_UNRESOLVED_SOURCES and docs/SOURCES.md §5 together."""
    stale: list[str] = []
    for name in KNOWN_UNRESOLVED_SOURCES:
        entry = raw_params.get(name)
        if entry is None:
            stale.append(f"{name}: no longer present in params.yaml")
            continue
        source_text = entry.get("source")
        if source_text is None:
            stale.append(f"{name}: source field is now null")
            continue
        if _resolves(str(source_text), source_registry):
            stale.append(f"{name}: source field now resolves — remove the pin")

    assert not stale, "Stale entries in KNOWN_UNRESOLVED_SOURCES:\n" + "\n".join(
        f"  - {s}" for s in stale
    )
