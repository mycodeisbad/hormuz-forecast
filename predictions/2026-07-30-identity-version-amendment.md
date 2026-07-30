---
amendment_id: WPSR-2026-07-24-IDENTITY-VERSION-BACKFILL
amends: predictions/2026-07-28-wpsr-registration.md
amends_commit: f19a91c
also_covers: predictions/2026-07-26-wpsr-registration-amendment.md
also_covers_commit: b2087a4
week_ending: 2026-07-24
registered: 2026-07-30
immutable: true
no_new_data: true
identity_version_declared: v1
---

# Identity-Version Backfill — Registration and Amendment, Week Ending 2026-07-24

**Registered: 2026-07-30. Backfills a field, not a number.** Neither
`predictions/2026-07-28-wpsr-registration.md` (commit `f19a91c`) nor
`predictions/2026-07-26-wpsr-registration-amendment.md` (commit `b2087a4`)
is edited by this note — both are preserved byte-identical, exactly as
their own seals require. This is a dated addition (specs/06 §5 rule 3),
declaring metadata those files predate, not a correction to their content.

---

## Why this backfill exists

specs/06 §5 now requires every registration's machine-readable header to
declare `identity_version` — which form of the crude-balance identity
(`src/us_balance.py`) generated its figures. That field did not exist when
`f19a91c` (2026-07-25) or `b2087a4` (2026-07-26) were registered, because
the identity had only one form at the time. The identity gained a second
form on 2026-07-29 (`weekly_balance_identity_residual_v2`, adding the
`transfers` term — see `predictions/2026-07-29-wpsr-grade-addendum-2.md`
§2), which is when the retroactive question "which form did the ORIGINAL
registration use" first became answerable in more than one way.

## Declaration

**Both `f19a91c` and `b2087a4` used `identity_version: v1`** — the original
five-term identity (`production + imports - exports + adjustment =
refinery_inputs + delta_C + delta_spr`, no `transfers` term). This is
directly verifiable from their own Step 2a/Step 3 arithmetic: neither file's
computation includes a transfers line at all, because `transfers_to_crude_
supply` had not yet been identified as a separately-published, omitted EIA
Table 1 line (that finding came three days later, in the addendum-2 pass).

`src/us_balance.py:weekly_balance_identity_residual_v1` is the exact,
still-callable code path preserving this form (SUPERSEDED-BUT-PRESERVED,
not deleted) — see its own docstring, which names these two commits
directly.

## Reproducibility restored, not abandoned

`tests/test_model.py::test_wpsr_registration_reproduces_registered_figures`
(retired 2026-07-29, commit `2252a7d`) was tombstoned because the LIVE
generator (`generate_wpsr_registration_rows`, always v2 as of that commit)
stopped reproducing these two files once `eia_adjustment_term` and
`transfers` were sourced — a correct, intentional divergence, not a
regression. That tombstone's own text explains the divergence but does not,
by itself, restore a reproducibility guarantee for these two files.

**This amendment is the other half of that fix.** A new test,
`tests/test_us_balance.py::test_v1_identity_reproduces_registered_figures`,
calls `weekly_balance_identity_residual_v1`/`weekly_registration_rows`
directly with the exact frozen input values `f19a91c`/`b2087a4` recorded in
their own Step 1/Step 2b tables (production 13.8, imports 5.8, exports 3.35
with the amended [2.60, 4.10] WoW-volatility band, refinery 17.1,
adjustment 0.524 with band [0.4071, 0.6416], SPR draws 0.0/4.05/6.2 across
the three named paths) and asserts the CURRENT code reproduces the
registered central (-2.282 Mbbl), the amended band ([-11.850, +5.891]
Mbbl), and all three commercial-crude centrals (-2.282, 1.768, 3.918)
exactly. This is a **code-path stability test**, not a frozen-params test:
it does not care whether `params.yaml`'s live values have moved (they have
— see the Jul-17 precision upgrade, 2026-07-29/30), only whether the `v1`
arithmetic itself, given the values it was fed at registration time, still
produces the same output. **Reproducibility was restored by explicit
versioning, not abandoned when the frozen-params test was retired** — a
future reader finding that test gone should find this note and the new
`_v1` test before concluding the guarantee was quietly dropped.

---

## Amendment seal

```
Backfills:   predictions/2026-07-28-wpsr-registration.md (commit f19a91c)
             predictions/2026-07-26-wpsr-registration-amendment.md (commit b2087a4)
Registered:  2026-07-30
No new data: confirmed — this note adds a version label to existing, unchanged figures
Declares:    identity_version: v1 for both files above
Restores:    reproducibility, via src/us_balance.py:weekly_balance_identity_residual_v1
             and tests/test_us_balance.py::test_v1_identity_reproduces_registered_figures
```

*This file is never edited after the commit below, exactly like the files it backfills.
A further correction would be yet another new, separately dated file.*
