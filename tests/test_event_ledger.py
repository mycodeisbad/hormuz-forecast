"""Tests for docs/event_ledger.yaml and its renderer (scripts/render_event_ledger.py).

Qualitative event ledger: event -> param traceability + pre-registered watch
conditions (no src/ or params value changes — this ledger is a pointer/
adjudication record, never a source in its own right).
"""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path

import pytest
import yaml

from scripts.render_event_ledger import load_ledger, render
from src.io import CUT_PARAMS

ROOT = Path(__file__).resolve().parent.parent
LEDGER_PATH = ROOT / "docs" / "event_ledger.yaml"
PARAMS_PATH = ROOT / "params" / "params.yaml"
RENDERED_PATH = ROOT / "docs" / "EVENT_LEDGER.md"

EVENT_ID_RE = re.compile(r"^EV-\d{4}-\d{2}-\d{2}-\d{2}$")

# Explicit exemption notes (item 6): params with confidence low/medium AND
# observability estimated that do NOT need a pre-registered watch condition,
# with the reason stated inline. This list is deliberately small and
# reviewable — it is not a mechanism for silencing the coverage test, it is
# the "explicit exemption note" the task asks for, kept in code (not the
# ledger's own two-key schema) so it stays a reviewable allowlist rather than
# a third top-level ledger key.
EXEMPT_PARAMS: dict[str, str] = {
    "B_init": "Continuity-test echo of the registered crisis2_init_state.json snapshot, not an independently re-sourceable external observation (see the param's own rationale).",
    "B_taper_ref": "Fresh-buffer-trap split partner of B_init — same snapshot-echo status.",
    "P_gulf_init": "Snapshot-echo day-0 anchor (crisis2_init_state.json), not independently re-sourced.",
    "T_init_mbd": "Snapshot-echo day-0 anchor (crisis2_init_state.json), not independently re-sourced.",
    "BP_init": "Continuity-test-only value, explicitly never a forward-looking mechanism input per its own rationale.",
    "delta_D_price_init": "Snapshot-echo day-0 lagged-demand-destruction state (crisis2_init_state.json), same fresh-buffer-trap-family status as B_init/P_gulf_init/T_init_mbd/BP_init — not independently re-sourceable (its own disclosed gap is a re-derivation under the isoelastic form, not an external watch trigger).",
    "cpc_disruption_p_und_reduction_mbd": "Already covered by the existing P_und watch condition (same trigger, docs/event_ledger.yaml EV-2026-07-23-02) — this param IS the modeled magnitude of that watched event; a separate watch condition on it would duplicate P_und's.",
    "cape_remaining": "In-flight exhausting ledger initialized once from the sourced 2026-06-17 Kpler snapshot per the no-new-loadings rule (specs/06 D1) — not subject to ongoing re-sourcing by design.",
    "recovery_onset_day": "Sentinel modeling convention (>>T_cal, 'no recovery' baseline); scenario branches override it explicitly via a named branch, not via re-sourcing a watch condition.",
    "escape_date_band_central_day": "Model-derived sensitivity-sweep transcription (validation/escape_sensitivity.py), not an independently sourced external fact.",
    "cumulative_rationing_band_central_mbbl": "Model-derived sensitivity-sweep transcription — same status as escape_date_band_central_day.",
    "P_gulf_prewar_model": "Derived accounting composite, frozen ONCE from four already-watched params.yaml entries (P_gulf_init, P_fast, P_slow, perm_loss) — build C4 (fixes the C3 perm_loss-cancellation finding). Re-sourcing any of those four components already triggers their own existing watch conditions; a fifth, duplicate watch on this derived sum would just re-flag the same underlying evidence. Re-derive this frozen value by hand (params.yaml's own rationale shows the arithmetic) if any component moves materially — not a standing watch trigger in its own right.",
    "us_export_surge": "Identity-partner closure (2026-07-27): never independently read in src/*.py by grep — only the summed out_of_model_supply constant is a runtime input. Subsumed into that composite (OOM four-way split, a historical decomposition record, validation/eia_reconciliation.py's one-time assertion) — not a live channel to watch on its own. Moved here from KNOWN_WATCH_COVERAGE_VIOLATIONS's LEGACY-SCOPE category (same underlying fact, now dispositioned as EXEMPT for identity-partner consistency with non_gulf_opec/dark_fleet_supply below).",
    "non_gulf_opec": "Same disposition and same reason as us_export_surge above — never independently read in src/*.py, subsumed into the out_of_model_supply composite.",
    "dark_fleet_supply": "Same disposition and same reason as us_export_surge/non_gulf_opec above — never independently read in src/*.py, subsumed into the out_of_model_supply composite. (observability='unobservable' excluded it from the confidence/observability candidate filter entirely, so it was never even flagged in KNOWN_WATCH_COVERAGE_VIOLATIONS before this identity-partner closure pass.)",
}
# REMOVED 2026-07-29 (WPSR grade-addendum-2 pass), shrinking this dict as their
# underlying reasons stopped applying — not tombstoned in place, since an exemption
# note that no longer applies is just noise, not a historical record worth preserving
# the way a params.yaml TOMBSTONE comment is:
#   - eia_adjustment_derived_jul17_mbd: param REMOVED from params.yaml entirely
#     (superseded by directly-sourced data) — see src.io.CUT_PARAMS and the
#     params.yaml tombstone comment.
#   - eia_adjustment_term: UPGRADED from a derived residual to a directly-sourced
#     EIA-published figure (Table 1 line 16) — observability is now 'observable',
#     which excludes it from the watch-coverage candidate filter entirely; no
#     exemption needed.
#   - us_crude_exports_week_jul24_mbd: UPGRADED from a derived cross-check to a
#     directly-printed EIA figure — confidence is now 'high', excluding it from
#     the candidate filter.
#   - us_balance_prod_plus_adjustment_actual_jul24_mbd: param REMOVED from
#     params.yaml entirely (production and adjustment are both independently
#     sourced now, no combined stand-in needed) — see src.io.CUT_PARAMS.

# Reviewed, explicit register of params that currently lack a watch condition
# and an exemption note (item 6's "report violations as a list" output),
# categorized by WHY (task brief, watch-register completion pass):
#
#   LEGACY-SCOPE              — confirmed UNREAD anywhere under crisis2 by
#                               direct grep of src/*.py, not merely
#                               deprioritized. A param claimed here must be
#                               demonstrably unread, not just unused by the
#                               current default config.
#   STATIC                    — live (read somewhere in src/), but a
#                               structural constant / one-time historical
#                               anchor / literature value with no plausible
#                               re-sourcing trigger, OR a documentation-only
#                               figure never independently read by any src/
#                               code path at all (only a summed/derived
#                               constant it feeds into is read).
#   NEEDS-SOURCING-NOT-WATCHING — value: null, a band-midpoint placeholder is
#                               used at runtime. A watch condition cannot fix
#                               an unsourced param; see specs/06 §7 disclosed
#                               gaps and the open-items list instead.
#   LIVE-UNRESOLVED            — the task brief's own suggested LEGACY-SCOPE
#                               grouping was WRONG for these: verified LIVE
#                               under crisis2 by direct grep/read-path check.
#                               A genuine, still-open coverage gap, reported
#                               here rather than silently miscategorized.
#
# This is NOT a mechanism to silence the coverage test by fabricating
# coverage — it is the honest, checked-in, CATEGORIZED record of the gap as
# of this ledger build, so the test fails loudly if a NEW gap opens while
# not blocking on the pre-existing, disclosed backlog. Shrink this dict as
# watch conditions or exemptions are added for these params in future work;
# do not grow it silently — a growing dict here is itself a regression worth
# noticing.
KNOWN_WATCH_COVERAGE_VIOLATIONS: dict[str, tuple[str, str]] = {
    "BP_rate": ("STATIC", "Pipeline capacity-ramp rate (CRS/Kpler-sourced); no plausible re-sourcing trigger absent a new capacity-expansion announcement."),
    "B_0": ("STATIC", "Fallback default for the B_init/B_taper_ref split (src/model.py: params.get('B_init', params['B_0'])); under crisis2 B_init always wins, so B_0's value is functionally inert despite being syntactically evaluated every run — same snapshot-echo status as the already-EXEMPT B_init."),
    "B_0_allreserves": ("LIVE-UNRESOLVED", "Task brief's LEGACY-SCOPE example is WRONG here: read via ALL_RESERVES_OVERRIDE_MAP whenever apply_buffer_scope(params,'all_reserves') runs, which src/model.py's main() does UNCONDITIONALLY every crisis2 run (the always-printed 'All-reserves upper bound' line) — confirmed live. Genuine gap, not fixed in this task."),
    "B_floor_allreserves": ("LIVE-UNRESOLVED", "Same correction and same status as B_0_allreserves — read via the same override map on the same always-computed run."),
    "B_floor_physical": ("STATIC", "JPMorgan-sourced operational-minimum figure; re-sourcing trigger would be a new analyst estimate — no standing cadence."),
    "B_floor_strategic_physical": ("STATIC", "Documentation component of B_floor_allreserves's derivation only; confirmed never independently read in src/*.py — only the summed B_floor_allreserves constant is a runtime input."),
    "P_slow_ramp_days": ("STATIC", "Damaged-facility restart time constant (ClearView-sourced); shares its re-sourcing trigger with the now-watched P_fast/P_slow/perm_loss split but is a ramp SHAPE parameter, not a split member — covered incidentally, not independently watched."),
    "R_max": ("STATIC", "Recalibrated 2026-07-02 against demonstrated Q2 net draw; a plausible-but-unrequested re-sourcing trigger exists (a new demonstrated net-draw rate) — not added to the watch register in this task, flagged as a future-watch candidate."),
    "R_max_allreserves": ("LIVE-UNRESOLVED", "Same correction and same status as B_0_allreserves/B_floor_allreserves — read via the same override map on the same always-computed run."),
    "cape_arrival_duration_days": ("STATIC", "Live (src/recovery.py:cape_ledger_step reads it in the crisis2 stateful path) but a one-time Kpler-snapshot-derived duration under the no-new-loadings hard invariant (specs/06 D1) — same rationale as the already-EXEMPT cape_remaining, just not yet folded into that list."),
    "cape_arrival_start_day": ("LEGACY-SCOPE", "Only consumed by the legacy pure-time-function cape_routing_flow; every crisis2 call site (src/model.py main(), all crisis2 validation/*.py runs) passes cape_stateful=True, which takes cape_ledger_step instead and never reads this param — confirmed by grep across every include_cape_routing=True call site."),
    "cape_routing_mbbl": ("STATIC", "Same status as cape_arrival_duration_days — live in the stateful path, one-time-snapshot invariant, no re-sourcing trigger."),
    "cushion": ("NEEDS-SOURCING-NOT-WATCHING", "value: null, band-midpoint used at runtime — a watch cannot fix an unsourced param; see specs/06 §7 disclosed gaps and the open-items list."),
    "demining_days": ("STATIC", "ClearView/GEF-sourced structural time constant; re-sourcing trigger would be a new demining-completion estimate — not added here, a future-watch candidate alongside T_ceiling's corridor-status watch."),
    "iea_taper_cushion": ("STATIC", "Estimated analogously to the commercial cushion param; own rationale states no public data exists on IEA member release-taper behavior to re-source against."),
    "jpmorgan_floor_cover_days": ("STATIC", "Documentation figure only (same JPMorgan source as B_floor_physical, expressed as days-of-cover) — confirmed never read by any src/*.py code path."),
    "lag_arrival": ("STATIC", "Live (src/model.py's arrival-lag mechanism); literature/STEO-sourced transit-time figure — a plausible-but-unrequested re-sourcing trigger exists (new AIS transit-time data), not added here."),
    "lag_demand": ("STATIC", "Baumeister & Peersman (2013 JAE) literature-sourced; re-sourcing trigger would be a new academic estimate — no standing cadence. Co-calibrated with the now-watched eps_h."),
    "max_historical_demand_destruction_frac": ("STATIC", "SOURCED 2026-07-24 from a single fixed historical episode (1979-81 second oil shock) — a historical anchor, not a live-tracking figure."),
    "max_withdrawal_rate": ("STATIC", "Reference upper-bound figure (global-aggregate SPR-analog ceiling) — confirmed never read by any src/*.py code path."),
    "out_of_model_supply": ("STATIC", "Live composite constant; its own non-rate split members (us_export_surge/non_gulf_opec/dark_fleet_supply) are now consistently EXEMPT_PARAMS (identity-partner closure, 2026-07-27) — no independent re-sourcing trigger for the composite itself beyond re-running that decomposition."),
    "release_rate": ("STATIC", "Analyst estimate for the floating-storage backlog, which is ALREADY EXHAUSTED at the crisis2 epoch (BL_stock_0=0.0, per the snapshot) — no live re-sourcing trigger remains within the crisis-2.0 window."),
    "shutin_peak_day": ("STATIC", "EIA STEO-sourced timing anchor for a peak (May 2026) that has already passed; still read by the ongoing deterioration-shape calc but on old-clock-relative timing — the SAME already-disclosed gap as specs/06 §7's P_gulf_init ongoing-shape entry, not a new one."),
    "spr_taper_ref_level": ("NEEDS-SOURCING-NOT-WATCHING", "value: null, band-midpoint used at runtime — same status as cushion; already a specs/06 §7 disclosed gap (SPR deliverability taper), cross-referenced there rather than duplicated."),
    "unmodeled_demand_rationing": ("STATIC", "EIA STEO-attributed demand-swing component; re-sourcing trigger would be a revised STEO attribution — tied to the same STEO-revision cadence the now-watched eps_h covers."),
    "us_crude_exports_wow_volatility_mbd": ("STATIC", "De facto covered by the weekly WPSR registration cadence (predictions/*.md, EV-2026-07-26-01) even though no dedicated watch_conditions entry names it; docs/DATA_ROADMAP.md's Tier A flags crude-export nowcasting as the WPSR band's dominant contributor — candidate for a formal weekly watch entry in a follow-up."),
    "us_crude_production_wow_volatility_mbd": ("STATIC", "Same disposition as us_crude_exports_wow_volatility_mbd above (2026-08-03 sibling, w/e 2026-07-31 registration's level-vs-change extension to production/imports/refinery/transfers) — de facto covered by the weekly WPSR registration cadence (predictions/2026-08-03-wpsr-registration.md, EV-2026-08-03-01), no dedicated watch_conditions entry names it yet."),
    "us_crude_imports_wow_volatility_mbd": ("STATIC", "Same disposition as us_crude_production_wow_volatility_mbd above — de facto covered by the weekly WPSR registration cadence."),
    "us_refinery_crude_inputs_wow_volatility_mbd": ("STATIC", "Same disposition as us_crude_production_wow_volatility_mbd above — de facto covered by the weekly WPSR registration cadence."),
    "us_crude_transfers_wow_volatility_mbd": ("STATIC", "Same disposition as us_crude_production_wow_volatility_mbd above — de facto covered by the weekly WPSR registration cadence. Additionally the THINNEST-evidence param in the w/e 2026-07-31 registration (n=1 WoW observation, not n=2 — see the param's own rationale), flagged in the registration prose itself, not just here."),
}

VALID_VIOLATION_CATEGORIES = {"LEGACY-SCOPE", "STATIC", "NEEDS-SOURCING-NOT-WATCHING", "LIVE-UNRESOLVED"}


def test_watch_coverage_violation_categories_are_valid() -> None:
    for name, (category, reason) in KNOWN_WATCH_COVERAGE_VIOLATIONS.items():
        assert category in VALID_VIOLATION_CATEGORIES, f"{name}: unknown category {category!r}"
        assert reason and reason.strip(), f"{name}: empty reason"


# --- item 2: identity-partner coverage — code-enforced identities/partitions
# in params.yaml whose members should share a watch disposition. Named from
# actual code paths (src/model.py's asserted identities, recovery.py's
# three-way shut-in split, the stock/rate pairs each exhaustion clock
# depends on) — not invented; see each partition's own comment.
IDENTITY_PARTITIONS: dict[str, frozenset[str]] = {
    # validation/eia_reconciliation.py's asserted four-way sum == out_of_model_supply.
    # iea_strategic_draw is DELIBERATELY EXCLUDED from this partition (fixed
    # 2026-07-27, identity-partner closure pass): it plays two genuinely
    # DIFFERENT roles — one of the four historical addends that sum to
    # out_of_model_supply (this partition's original scope), and the IEA
    # depleting ledger's own independently-read draw rate (a different
    # mechanism, its own partition below, "IEA stock/rate exhaustion pair").
    # Bundling both roles into one partition manufactured a false
    # inconsistency (WATCHED via the ledger role vs EXEMPT via the other
    # three composite-only members) — splitting them is the correct fix,
    # not a loosened check. This partition now covers only the three
    # composite members that are NEVER independently read at runtime.
    "OOM composite members (out_of_model_supply, excl. iea_strategic_draw)": frozenset(
        {"us_export_surge", "non_gulf_opec", "dark_fleet_supply"}
    ),
    # china_reserve_draw = (1 - alpha) x china_import_drop (src/model.py).
    "China demand/reserve split (alpha partition)": frozenset({"alpha", "china_import_drop"}),
    # The stock the split rate above actually drains — same exhaustion clock.
    "China stock/rate exhaustion pair": frozenset({"china_reserve_stock", "alpha", "china_import_drop"}),
    # iea_committed_stock drained by iea_strategic_draw (src/model.py IEA depleting ledger).
    "IEA stock/rate exhaustion pair": frozenset({"iea_committed_stock", "iea_strategic_draw"}),
    # recovery.py:production_P_gulf's three-way partition of the ~12.2 mb/d shut-in aggregate.
    "Shut-in three-way split (P_fast/P_slow/perm_loss)": frozenset({"P_fast", "P_slow", "perm_loss"}),
    # cape_remaining drained at cape_routing_mbbl / cape_arrival_duration_days (src/recovery.py:cape_ledger_step).
    "Cape stock/rate ledger (one-time Kpler snapshot)": frozenset(
        {"cape_remaining", "cape_routing_mbbl", "cape_arrival_duration_days"}
    ),
}

# Categories that mean "reviewed, no watch needed" for disposition-consistency
# purposes — STATIC and EXEMPT are the same status under different bookkeeping
# (one lives in EXEMPT_PARAMS, one in KNOWN_WATCH_COVERAGE_VIOLATIONS), so a
# partition mixing the two is NOT an inconsistency.
_NO_WATCH_NEEDED_CATEGORIES = {"STATIC"}


def _watch_disposition(param: str, watched: set[str]) -> str:
    if param in watched:
        return "WATCHED"
    if param in EXEMPT_PARAMS:
        return "EXEMPT"
    if param in KNOWN_WATCH_COVERAGE_VIOLATIONS:
        category = KNOWN_WATCH_COVERAGE_VIOLATIONS[param][0]
        return "EXEMPT" if category in _NO_WATCH_NEEDED_CATEGORIES else category
    return "MISSING"


# Reviewed backlog of identity partitions whose members currently have an
# INCONSISTENT watch disposition (item 2: "report violations as a list; do
# not auto-create entries to silence it"). Each entry states why, and
# whether it's expected to be fixed in a follow-up or is a structural
# non-issue (e.g. only one member of a "split" is ever independently read).
#
# EMPTY as of 2026-07-27 (identity-partner closure pass) — both entries
# that were here are now genuinely resolved, not just re-explained:
#   - "OOM four-way split": iea_strategic_draw split out into its own
#     correct partition (IEA stock/rate exhaustion pair, below); the
#     remaining three composite-only members are now all EXEMPT_PARAMS.
#   - "China stock/rate exhaustion pair": china_reserve_stock now has its
#     own watch condition (docs/event_ledger.yaml), consistent with its
#     rate-side partners alpha/china_import_drop.
KNOWN_IDENTITY_PARTNER_VIOLATIONS: dict[str, str] = {}


def test_identity_partner_watch_disposition_is_consistent(ledger: dict) -> None:
    """Item 2: for each code-enforced identity/partition in params.yaml, its
    members should share a watch disposition (all watched, or all explicitly
    exempt/static with a shared rationale) — a partition mixing a watched
    member with an uncovered one means the watch condition is unactionable:
    watching a split's rate all you like does nothing if its envelope (or its
    stock, or its partner split-member) silently drifts unwatched. Reports
    inconsistent partitions as a list; does not auto-create ledger entries or
    exemptions just to silence a finding."""
    watched = {w["param"] for w in ledger["watch_conditions"]}
    found_inconsistent = {
        name
        for name, members in IDENTITY_PARTITIONS.items()
        if len({_watch_disposition(p, watched) for p in members}) > 1
    }
    unexpected_new = sorted(found_inconsistent - set(KNOWN_IDENTITY_PARTNER_VIOLATIONS))
    now_consistent = sorted(set(KNOWN_IDENTITY_PARTNER_VIOLATIONS) - found_inconsistent)
    assert not unexpected_new, (
        f"{len(unexpected_new)} identity partition(s) newly have inconsistent watch disposition "
        f"among their members (not in the reviewed KNOWN_IDENTITY_PARTNER_VIOLATIONS backlog): "
        f"{unexpected_new}"
    )
    assert not now_consistent, (
        f"{len(now_consistent)} identity partition(s) in KNOWN_IDENTITY_PARTNER_VIOLATIONS are now "
        f"consistent — shrink the backlog: {now_consistent}"
    )


def test_identity_partition_members_exist_or_are_known_removed(raw_params: dict) -> None:
    """Guards the IDENTITY_PARTITIONS table itself against a stale param name."""
    live_params = set(raw_params.keys())
    known_removed = set(CUT_PARAMS)
    for name, members in IDENTITY_PARTITIONS.items():
        stale = sorted(members - live_params - known_removed)
        assert not stale, f"{name}: unknown param(s) {stale}"


@pytest.fixture
def ledger() -> dict:
    return load_ledger()


@pytest.fixture
def raw_params() -> dict:
    with open(PARAMS_PATH, encoding="utf-8") as f:
        return yaml.safe_load(f)


# --- Schema shape ---


def test_ledger_has_exactly_two_top_level_keys(ledger: dict) -> None:
    assert set(ledger.keys()) == {"events", "watch_conditions"}


REQUIRED_EVENT_FIELDS = {
    "id", "date_occurred", "date_logged", "backfilled", "headline", "source",
    "source_tier", "affects", "adjudication", "adjudication_rationale", "commit",
}

REQUIRED_WATCH_FIELDS = {
    "param", "trigger", "expected_direction", "cadence", "next_review", "resource_action",
}

VALID_ADJUDICATIONS = {"UPDATED", "NO-CHANGE", "WATCH", "SUPERSEDED"}
VALID_SOURCE_TIERS = {"primary", "press", "relay"}
VALID_CADENCES = {"weekly", "monthly", "event_driven"}


def test_every_event_has_required_fields(ledger: dict) -> None:
    for ev in ledger["events"]:
        missing = REQUIRED_EVENT_FIELDS - set(ev.keys())
        assert not missing, f"{ev.get('id')} missing fields: {missing}"


def test_every_watch_condition_has_required_fields(ledger: dict) -> None:
    for w in ledger["watch_conditions"]:
        missing = REQUIRED_WATCH_FIELDS - set(w.keys())
        assert not missing, f"{w.get('param')} missing fields: {missing}"


def test_adjudication_values_are_valid(ledger: dict) -> None:
    for ev in ledger["events"]:
        assert ev["adjudication"] in VALID_ADJUDICATIONS, ev["id"]


def test_source_tier_values_are_valid(ledger: dict) -> None:
    for ev in ledger["events"]:
        assert ev["source_tier"] in VALID_SOURCE_TIERS, ev["id"]


def test_cadence_values_are_valid(ledger: dict) -> None:
    for w in ledger["watch_conditions"]:
        assert w["cadence"] in VALID_CADENCES, w["param"]


# --- Event id well-formedness and uniqueness ---


def test_event_ids_well_formed(ledger: dict) -> None:
    for ev in ledger["events"]:
        assert EVENT_ID_RE.match(ev["id"]), f"malformed id: {ev['id']!r}"


def test_event_ids_unique(ledger: dict) -> None:
    ids = [ev["id"] for ev in ledger["events"]]
    assert len(ids) == len(set(ids)), "duplicate event id(s)"


def test_event_id_date_matches_date_occurred(ledger: dict) -> None:
    """The id's embedded date must match date_occurred — the id isn't a free label."""
    for ev in ledger["events"]:
        id_date = ev["id"][3:13]  # "EV-YYYY-MM-DD-NN" -> "YYYY-MM-DD"
        assert id_date == str(ev["date_occurred"]), f"{ev['id']}: id date != date_occurred ({ev['date_occurred']})"


# --- date_logged >= date_occurred unless backfilled ---


def test_date_logged_not_before_date_occurred_unless_backfilled(ledger: dict) -> None:
    for ev in ledger["events"]:
        occurred, logged = ev["date_occurred"], ev["date_logged"]
        if not ev["backfilled"]:
            assert logged >= occurred, f"{ev['id']}: date_logged {logged} < date_occurred {occurred} but not flagged backfilled"


def test_initial_batch_events_are_flagged_backfilled_honestly(ledger: dict) -> None:
    """Every event in the initial ledger build (dated on or before 2026-07-24,
    the ledger's own construction date) is a retrospective reconstruction —
    all must be flagged backfilled: true. Events registered contemporaneously
    afterward (e.g. a WPSR pre-registration committed the same day it is
    dated) may legitimately be backfilled: false — see
    test_non_backfilled_events_are_logged_same_day below."""
    cutoff = date(2026, 7, 24)
    for ev in ledger["events"]:
        if ev["date_occurred"] <= cutoff:
            assert ev["backfilled"] is True, f"{ev['id']}: expected backfilled=True for the initial ledger build"


def test_non_backfilled_events_are_logged_same_day(ledger: dict) -> None:
    """A non-backfilled event claims to be a contemporaneous registration —
    date_logged must equal date_occurred (same-day), not a later reconstruction
    wearing a False flag."""
    for ev in ledger["events"]:
        if not ev["backfilled"]:
            assert ev["date_logged"] == ev["date_occurred"], (
                f"{ev['id']}: backfilled=False but date_logged != date_occurred"
            )


# --- affects: every param must exist in params.yaml or be a known-removed param ---


def test_affects_params_exist_or_are_known_removed(ledger: dict, raw_params: dict) -> None:
    live_params = set(raw_params.keys())
    known_removed = set(CUT_PARAMS)
    for ev in ledger["events"]:
        for p in ev["affects"]:
            assert p in live_params or p in known_removed, (
                f"{ev['id']}: affects param {p!r} is neither in params.yaml "
                "nor in src.io.CUT_PARAMS (known-removed)"
            )


def test_watch_condition_params_exist_or_are_known_removed(ledger: dict, raw_params: dict) -> None:
    live_params = set(raw_params.keys())
    known_removed = set(CUT_PARAMS)
    for w in ledger["watch_conditions"]:
        assert w["param"] in live_params or w["param"] in known_removed, (
            f"watch condition on {w['param']!r} names neither a live nor a known-removed param"
        )


# --- watch conditions: expected_direction non-empty ---


def test_every_watch_condition_has_nonempty_expected_direction(ledger: dict) -> None:
    for w in ledger["watch_conditions"]:
        assert w["expected_direction"] and w["expected_direction"].strip(), (
            f"watch condition on {w['param']!r} has an empty expected_direction"
        )


# --- renderer determinism ---


def test_renderer_is_deterministic(ledger: dict) -> None:
    first = render(ledger)
    second = render(ledger)
    assert first == second


def test_rendered_file_matches_current_render(ledger: dict) -> None:
    """docs/EVENT_LEDGER.md is generated and tracked — it must match what the
    renderer currently produces from docs/event_ledger.yaml (regenerate with
    `python -m scripts.render_event_ledger` if this fails after an edit)."""
    on_disk = RENDERED_PATH.read_text(encoding="utf-8")
    assert on_disk == render(ledger)


def test_renderer_output_has_two_sections(ledger: dict) -> None:
    text = render(ledger)
    assert "## Events (chronological)" in text
    assert "## Watch conditions (sorted by next review)" in text
    assert text.index("## Events") < text.index("## Watch conditions")


def test_watch_table_is_sorted_by_next_review(ledger: dict) -> None:
    text = render(ledger)
    table = text.split("## Watch conditions (sorted by next review)")[1]
    rows = [line for line in table.splitlines() if line.startswith("|") and "Next review" not in line and "---" not in line]
    dates = []
    for row in rows:
        cells = [c.strip() for c in row.strip("|").split("|")]
        dates.append(cells[1])
    assert dates == sorted(dates)


# --- item 6: watch coverage completeness (report violations, don't silence) ---


def test_watch_coverage_for_low_medium_confidence_estimated_params(ledger: dict, raw_params: dict) -> None:
    """Every params.yaml entry with confidence in {low, medium} AND
    observability == estimated must have either a pre-registered watch
    condition or an explicit exemption note (EXEMPT_PARAMS above).

    Per the task brief: report violations as a list, do not auto-create
    ledger entries just to make this test pass.
    """
    watched = {w["param"] for w in ledger["watch_conditions"]}
    candidates = {
        name
        for name, entry in raw_params.items()
        if isinstance(entry, dict)
        and entry.get("confidence") in ("low", "medium")
        and entry.get("observability") == "estimated"
    }
    violations = set(candidates - watched - set(EXEMPT_PARAMS))
    known_violations = set(KNOWN_WATCH_COVERAGE_VIOLATIONS)
    unexpected_new = sorted(violations - known_violations)
    now_covered = sorted(known_violations - violations)
    assert not unexpected_new, (
        f"{len(unexpected_new)} param(s) newly lack both a watch condition and an "
        f"explicit exemption note (not in the reviewed KNOWN_WATCH_COVERAGE_VIOLATIONS "
        f"backlog — add a watch condition, an exemption note, or add to that backlog "
        f"deliberately): {unexpected_new}"
    )
    assert not now_covered, (
        f"{len(now_covered)} param(s) in KNOWN_WATCH_COVERAGE_VIOLATIONS are now covered "
        f"by a watch condition or exemption — shrink the backlog list: {now_covered}"
    )


def test_exempt_params_are_not_also_watched(ledger: dict) -> None:
    """An exemption and a watch condition are mutually exclusive statuses for
    the same param — overlap would mean a stale exemption note."""
    watched = {w["param"] for w in ledger["watch_conditions"]}
    overlap = watched & set(EXEMPT_PARAMS)
    assert not overlap, f"params both watched and exempted: {overlap}"


def test_exempt_params_still_exist_in_params_yaml(raw_params: dict) -> None:
    """Guards against a stale exemption note surviving a param rename/removal."""
    live_params = set(raw_params.keys())
    stale = sorted(set(EXEMPT_PARAMS) - live_params)
    assert stale == [], f"exempted param(s) no longer in params.yaml: {stale}"
