---
amendment_id: WPSR-2026-07-31-AMEND-1
amends: predictions/2026-08-03-wpsr-registration.md
amends_commit: 4f8745c5e43cf99450ad3c11b0a1950bfcc26677
week_ending: 2026-07-31
registered: 2026-07-30
deadline: 2026-08-04   # API print — unchanged from the original registration
immutable: true
no_new_data: true
identity_version: v2   # unchanged — this amendment does not touch the identity form
generating_commit: 38193b7ea724ae23bcebec83339f36822c60ff53
generator: scripts/generate_wpsr_registration_ex_adjustment.py
primary_metric:
  name: flow_balance_ex_adjustment_mbbl
  original_central: -7.686
  original_band: [-16.156, 0.784]
  amended_central: -7.686   # UNCHANGED — only the band moves
  amended_band: [-16.436, 1.064]
  operative_band_for_grading: amended
band_revision_rule:
  term: exports
  applies_from: predictions/2026-08-06-wpsr-grade.md   # the grade this week's print produces
  drop_widening_if: "exports contributes <15% of total error for a SECOND consecutive week"
  retain_widening_if: "exports contributes >40% of total error"
  pre_committed: true
  pre_committed_on: 2026-07-30
---

# Amendment to WPSR Registration — Week Ending 2026-07-31

**Registered: 2026-07-30 | BEFORE the 2026-08-04 API print.**
**This file is immutable once committed, exactly like the registration it
amends. `predictions/2026-08-03-wpsr-registration.md` (commit `4f8745c`) is
NOT edited by this amendment — it is preserved byte-identical. This file is
a dated ADDITION, per specs/06 §5 rule 3 ("Registrations are never
edited... a correction is a dated addition, never a rewrite").**

**GENERATED, not hand-computed.** The recomputed band below was produced by
the same `scripts/generate_wpsr_registration_ex_adjustment.py` the original
registration used, run at commit `38193b7ea724ae23bcebec83339f36822c60ff53`
(see frontmatter `generating_commit`) after widening
`us_crude_transfers_wow_volatility_mbd` in `params.yaml`.

---

## Step 0 — This is a correction, not a re-forecast

**No new WPSR data exists as of this amendment.** The week-ending-2026-07-31
release is still six days out (2026-08-05); the API print is four days out
(2026-08-04). Nothing below uses any observation unavailable to the
original 2026-08-03 registration — this amendment corrects how the
ORIGINAL evidence (a single observed transfers WoW delta) was used, in
light of a SECOND piece of evidence (EIA Table 1's own 4-week-average
column) that was already available at registration time but not checked
against the n=1 band before now.

---

## Step 1 — Transfers band: n=1 contradicted by Table 1's own 4-week average

The original registration's transfers WoW-volatility band
(`us_crude_transfers_wow_volatility_mbd`, ±2 kb/d) was built from exactly
ONE observed week-to-week delta: week ending 2026-07-17 → 2026-07-24,
228 → 226 kb/d. Flagged at the time as the registration's thinnest-evidence
band (Step 2 of the original file), but not, until now, checked against
any OTHER available evidence.

**EIA WPSR Table 1 also publishes a 4-week-average column for the same
transfers line: 268 kb/d**, versus the current (most recent) week's 226
kb/d — a **42 kb/d gap**. A 4-week average sitting 42 kb/d above the
current week, when the only observed week-to-week delta on record is just
2 kb/d, is only arithmetically possible if some OTHER week inside that
4-week window moved by considerably more than 2 kb/d. This is direct
evidence that the single-delta band understated transfers' true one-week
volatility — not a new observation about next week, but a re-check of
what the EXISTING data already implied.

**Widened to ±42 kb/d** (`us_crude_transfers_wow_volatility_mbd`,
`params.yaml`) — the current-vs-4-week-average gap, the minimum defensible
correction per this amendment's own instruction ("widen to at least 42
kb/d"). New anchor param `us_crude_transfers_4wk_avg_mbd` (268 kb/d)
records the sourced 4-week-average figure this correction rests on.
**Stated explicitly: 42 kb/d is a FLOOR, not a calibrated estimate** — it is
inferred from an average-vs-point comparison, not a second directly
observed week-to-week delta. The Jul-10 transfers/adjustment split (open
data request, `docs/event_ledger.yaml`, registered 2026-07-30) would supply
a genuine second delta and remains the correct long-run fix; this widening
is a defensible interim floor, not a substitute for resolving that request.

---

## Step 2 — Recomputed primary band: old vs. new

**Point estimate is UNCHANGED at -7.686 Mbbl.** Only the uncertainty
statement (the band) is corrected — this is not a re-forecast of the
central value, exactly as the 2026-07-26 amendment to the prior week's
registration established as the pattern for this kind of correction.

```
OLD (transfers half-width 2 kb/d = 0.002 mb/d):
  max: 0.112 mb/d x 7 = +0.784 Mbbl
  min: -2.308 mb/d x 7 = -16.156 Mbbl
  -> [-16.156, +0.784] Mbbl, width 16.940 Mbbl

NEW (transfers half-width 42 kb/d = 0.042 mb/d, all else unchanged):
  max: (13.796+0.063) + (0.226+0.042) + (5.683+0.124) - (3.467-0.75) - (17.336-0.271)
     = 13.859 + 0.268 + 5.807 - 2.717 - 17.065 = 0.152 mb/d x 7 = +1.064 Mbbl
  min: (13.796-0.063) + (0.226-0.042) + (5.683-0.124) - (3.467+0.75) - (17.336+0.271)
     = 13.733 + 0.184 + 5.559 - 4.217 - 17.607 = -2.348 mb/d x 7 = -16.436 Mbbl
  -> [-16.436, +1.064] Mbbl, width 17.500 Mbbl
```

| | Original (registered 2026-08-03, commit `4f8745c`) | Amended (this file, operative for grading) |
|---|---|---|
| Central | -7.686 Mbbl | -7.686 Mbbl (**unchanged**) |
| Band | **[-16.156, +0.784] Mbbl** | **[-16.436, +1.064] Mbbl** |
| Band width | 16.940 Mbbl | 17.500 Mbbl (+0.560, i.e. +3.3%) |
| Transfers half-width | ±2 kb/d (n=1, uncorrected) | ±42 kb/d (floor from 4-week-avg cross-check) |
| Status | **Preserved, never edited** — stands as the historical record of what was originally registered | **Operative for grading** — this is the band the release is graded against |

Both band edges shift by exactly ∓0.28 Mbbl (the transfers half-width's
+0.04 mb/d increase × 7 days) — a small, mechanical, single-term
correction, not a re-derivation of any other term.

---

## Step 3 — V2 identity reproduction test

`tests/test_us_balance.py::test_v2_identity_reproduces_registered_figures`
(new, mirrors the existing `_v1` test's pattern): feeds
`weekly_balance_identity_residual_v2` (via `weekly_registration_rows`) the
EXACT frozen input values `4f8745c`'s own Step 1/2 tables recorded —
**including the ORIGINAL ±2 kb/d transfers band, not this amendment's
widened ±42 kb/d** — and asserts the current code reproduces:

- Primary central **-7.686 Mbbl**, band **[-16.156, +0.784] Mbbl** ✓
- Adjustment line central **+0.056 Mbbl**, band **[-3.276, +1.050] Mbbl** ✓
- Total (derived composite) central **-7.630 Mbbl** ✓
- Commercial conditionals: halt **-7.630**, persistence **-3.105**,
  accelerated **-1.430** Mbbl ✓

**Result: PASSED.** All figures reproduce exactly (`pytest.approx`, abs
tolerance 5e-4 Mbbl). This test intentionally does NOT read this
amendment's widened transfers band from live `params.yaml` — it pins
`4f8745c`'s own historical record, which does not and must not change
because a LATER amendment widened an input for FUTURE registrations.

---

## Step 4 — Standing test: predictions/ identity_version coverage

`tests/test_us_balance.py::test_every_predictions_file_with_identity_version_has_reproduction_test`
(new): scans every `predictions/*.md` file's machine-readable frontmatter
for an `identity_version` key and asserts a matching, actually-defined
reproduction test exists in the `IDENTITY_VERSION_REPRODUCTION_TESTS`
registry.

**Report: one file currently declares `identity_version`** —
`predictions/2026-08-03-wpsr-registration.md` (`v2`), mapped to
`test_v2_identity_reproduces_registered_figures` above. **No registration
fails this check.** (`predictions/2026-07-28-wpsr-registration.md` and its
amendment predate the `identity_version` header convention and do not carry
that literal field — their `v1` reproducibility is instead documented via
`predictions/2026-07-30-identity-version-amendment.md`'s
`identity_version_declared` backfill field and
`test_v1_identity_reproduces_registered_figures`; the standing test does
not — and should not — retroactively demand a field on files that predate
and cannot carry it.) This amendment file itself carries `identity_version:
v2` in its own frontmatter (unchanged from the file it amends) and is
covered by the same registry entry, since it does not introduce a new
identity form.

---

## Step 5 — Pre-committed band-revision rule for exports (specs/06 §5 rule 6)

**Registered NOW, before the print, so the eventual decision to keep or
drop the discretionary exports widening cannot be shaped by already
knowing which choice looks better in hindsight** (specs/06 §5 rule 6,
added by this amendment).

Exports' WoW-volatility half-width was deliberately RETAINED at 750 kb/d in
the original registration (Step 2 of `4f8745c`), wider than the 368 kb/d a
mechanical max-observed-|WoW-change| derivation would give, because the
data week ending 2026-07-31 contains the Brent collapse (~$102 → $83.95)
— a plausible Brent-WTI arb regime break, exports' own pre-declared
contaminant (a).

**Two-sided rule, both stated now:**
- **If exports contributes <15% of total error for a SECOND consecutive
  week** (i.e. also held true, or nearly so, in a prior week's grade — the
  w/e 2026-07-24 grade already found exports at 9.4%, well under 15%), the
  discretionary widening is DROPPED for the following registration: the
  export half-width reverts to the mechanical max-observed-|WoW-change|
  result, with no further discretion applied absent a new, separately
  stated reason.
- **If exports contributes >40% of total error**, the widening is judged
  JUSTIFIED and RETAINED — the regime-break concern was real, and the
  wider band should stay in place (and be re-examined for further
  widening, not narrowing) until error attribution says otherwise.
- Between 15% and 40%: no rule fires automatically; a human judgment call
  is required at that point, stated as such rather than silently defaulting
  either way.

This rule applies starting with `predictions/2026-08-06-wpsr-grade.md`
(the grade this week's print produces) and its consequence for the
FOLLOWING registration, not retroactively to this one.

---

## Step 6 — Housekeeping: date-label mismatch (noted here, not filed separately)

**`predictions/2026-08-03-wpsr-registration.md`'s frontmatter records
`registered: 2026-08-03`, but the commit that actually landed it
(`4f8745c`) has a real git author date of 2026-07-30** — a supplied
narrative date that did not match the actual commit timestamp. **This is
the second such date-label mismatch** (per this task's own framing).
Substance is unaffected, and arguably strengthened: registering before a
data week even closes is a STRONGER commitment than registering after —
the mismatch is a labeling discipline issue, not a look-ahead or
data-leakage issue.

**Fix applied:** `scripts/generate_wpsr_registration_ex_adjustment.py` now
emits a `registered_date` field — the ACTUAL git commit date of whichever
commit `generating_commit` names (`git log -1 --format=%ad --date=short`),
not a separately supplied or guessed date. Whoever hand-assembles a future
`predictions/*.md` registration from this script's output should copy that
field directly into `registered:`, not type in a value from the ambient
task-narrative date.

**Applied to this amendment, honestly:** this file's own `registered:`
field is `2026-07-30` — the real date, taken from the corresponding
`generating_commit`'s own git-reported date, exactly as the fix above
prescribes. **This produces a visibly odd artifact, disclosed rather than
hidden:** an amendment dated 2026-07-30 formally amends a registration
dated 2026-08-03, i.e. the amendment's own registered date PRECEDES the
date of the file it amends. That inversion is itself downstream evidence
of the same underlying mismatch, not a new error introduced by this
amendment — the amendment is dated correctly (per the fix); the file it
amends is the one carrying the stale, narrative-supplied date, and per
specs/06 §5 rule 3, `4f8745c` cannot be edited to correct it.

---

## Amendment seal

```
Amends:            predictions/2026-08-03-wpsr-registration.md (commit 4f8745c, registered 2026-08-03)
Amendment registered: 2026-07-30 (actual git commit date — see Step 6)
Before:             2026-08-04 API print [NOT YET READ]
                     August 5 2026 WPSR release (week ending July 31 2026) [NOT YET READ]
No new data:        confirmed — see Step 0
Parameters:         us_crude_transfers_wow_volatility_mbd WIDENED (+/-2 -> +/-42 kb/d);
                     us_crude_transfers_4wk_avg_mbd ADDED (268 kb/d, sourced cross-check anchor);
                     no other param values changed
Identity version:   v2 (unchanged)
Generating commit:  38193b7ea724ae23bcebec83339f36822c60ff53
New tests:          test_v2_identity_reproduces_registered_figures (PASSED);
                     test_every_predictions_file_with_identity_version_has_reproduction_test (PASSED, 0 failures)
Band-revision rule: exports half-width — drop if <15% error share for 2nd consecutive week,
                     retain if >40% — pre-committed 2026-07-30, applies from predictions/2026-08-06-wpsr-grade.md
Grading:            predictions/2026-08-06-wpsr-grade.md (written AFTER the release — NOT created here);
                     grades against the AMENDED band per Step 2
```

*This file is never edited after the commit below, exactly like the
registration it amends. A further correction would be yet another new,
separately dated file — never a rewrite of this one or the original.*
