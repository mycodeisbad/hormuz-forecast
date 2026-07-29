---
addendum_id: WPSR-2026-07-24-GRADE-ADDENDUM-1
addends: predictions/2026-07-29-wpsr-grade.md   # commit 916d415, registered/graded 2026-07-29
week_ending: 2026-07-24
registered: 2026-07-29
immutable: true
hit_margin:
  band_edge: -11.850
  actual_precise: -10.867
  margin_mbbl: 0.983
  band_width_mbbl: 17.741
  margin_pct_of_width: 5.5
spr_operational_minimum:
  prior_band: [0.0, 100.0]
  prior_status: UNSOURCED_GUESS
  new_band: [250.0, 300.0]
  new_source_tier: press-relay
  value: null
  consequence: "conditional on band, not asserted — see table below"
open_data_requests:
  - us_crude_production_week_jul24_mbd (EIA WPSR, week ending 2026-07-24)
  - primary EIA SPR level, week ending 2026-07-24 (WCSSTUS1 or equivalent primary table; currently only a press relay, OilPrice, is on record)
---

# Addendum to WPSR Grade — Week Ending 2026-07-24

**Addends:** `predictions/2026-07-29-wpsr-grade.md` (commit `916d415`, registered/graded 2026-07-29).
**This file is a dated addition, per specs/06 §5 rule 3 — the grade file is NOT edited.** Everything below is new content.

---

## 1. HIT margin — record margin-to-edge, not just inside/outside

The primary metric's grade (`HIT`, Step 2 of the grade file) reported only the binary verdict. Recorded here explicitly:

```
amended band floor:  -11.850 Mbbl
actual (precise):    -10.867 Mbbl   (Trading-Economics-precision commercial + relay SPR)
margin to the nearer edge: |-10.867 - (-11.850)| = 0.983 Mbbl
band width: 5.891 - (-11.850) = 17.741 Mbbl
margin as % of band width: 0.983 / 17.741 = 5.5%
```

**This HIT carried a margin of only 0.98 Mbbl on a 17.7 Mbbl band — 5.5% of the band's width.** An identical-magnitude miss next week, without a matching widening of that week's band, would already fall outside it. This is not a hypothetical: the grade file's own Step 3 found the week's dominant error source (the unresolved production+adjustment residual, -5.727 Mbbl) had NO dedicated uncertainty allowance in the registered band at all — a slightly larger version of exactly the same kind of miss would not have been a HIT.

**Rule, stated for future registrations and grades:** **verdicts must record margin-to-edge (Mbbl and % of band width), not just inside/outside.** A HIT with a large margin and a HIT with a razor-thin margin are different findings about how well-calibrated the band was, even though both grade identically as HIT/HIT. Report the margin every time, regardless of verdict.

---

## 2. SPR operational minimum — band correction and honest re-tiering

**`spr_operational_minimum`'s prior band `[0, 100]` Mbbl was an UNSOURCED GUESS** — labeled as such at the time (`params.yaml`'s own source field called it "an order-of-magnitude guess only"), but an unsourced guess nonetheless, not a placeholder awaiting confirmation of a roughly-correct range.

**Press reporting (OilPrice, 2026-07-28) cites a "generally accepted" SPR operational minimum of 250-300 Mbbl.** `params.yaml` updated:

| Field | Old | New |
|---|---|---|
| `value` | `null` | `null` (unchanged — a press relay is not a primary point value) |
| `band` | `[0.0, 100.0]` | `[250.0, 300.0]` |
| `confidence` | low | low (unchanged) |
| source tier | unsourced guess | **press-relay** (OilPrice, 2026-07-28) — explicitly NOT primary |

**Watch condition added** (`docs/event_ledger.yaml`): trigger = a DOE or GAO statement of minimum operating inventory; resource_action = replace the press relay with a primary figure and re-run the threshold table below.

### Consequence — conditional on the new band, not asserted (value is still null)

The new band `[250, 300]` sits **at or above** the statutory limited-drawdown floor (`spr_floor_limited_drawdown` = 252.4 Mbbl, EPCA §161(h)) across nearly its entire range. Under the standing band-midpoint placeholder convention (275 Mbbl), Switch B's "no statutory floor" emergency drawdown authority would clip **higher** than the statutory floor itself — meaning the emergency path, designed to permit MORE drawdown in a severe supply interruption, would in practice permit **little to no additional physical drawdown** beyond what the ordinary statutory-floor path (Switch A) already allows. This is the opposite of the mechanism's intended purpose, and is exactly the kind of finding a re-sourced band should surface rather than paper over.

### Revised SPR threshold table (all four `SPR_SCENARIOS`, OLD vs NEW — report only, `src.spr.run_spr_ledger`/`spr_threshold_crossings`, no mechanism change)

| Path | OLD (L₀=317.357 Mbbl @ 2026-07-08, pace=0.725 mb/d, op_min=50 midpoint of old [0,100]) | NEW (L₀=307.7 Mbbl @ 2026-07-24 observed, pace=0.643 mb/d re-derived §3, op_min=275 midpoint of new [250,300]) | Taper-dependent? |
|---|---|---|---|
| `spr_halt` | never | never | No |
| `spr_current_pace` | day 89 → 2026-10-05 | day 86 (from 07-24) → **2026-10-18** | No — invariant across the whole `spr_taper_ref_level` band [500, 713.5], confirmed by direct sweep |
| `spr_to_floor_max_rate` (Switch A) | day 51 → 2026-08-28 | day 44 (from 07-24) → **2026-09-06** | **Yes** — ranges day 36 to day 52 across the unsourced `spr_taper_ref_level` band |
| `spr_emergency` (Switch B) | day 51 → 2026-08-28 (continues to old op_min=50) | **NEVER reaches 252.4** — stops at 275, 22.6 Mbbl short of the statutory floor | **Yes**, on both `spr_taper_ref_level` and `spr_operational_minimum` |

**`spr_emergency` sensitivity across the new band's own edges** (same starting point/pace held fixed): at the FLOOR (250, itself still below 252.4) it crosses on day 44 — identical to Switch A, since the operational floor barely binds ahead of the statutory one. At the CEILING (300) it never approaches 252.4 at all. **The entire practical range — from "delivers nothing beyond Switch A" to "delivers marginally more" — sits inside this one still-unsourced band**, which is why the value stays `null` rather than being adopted as a working assumption anywhere outside this report.

Full writeup, including the counterintuitive later-in-calendar-time `spr_to_floor_max_rate` result (smaller Mbbl distance remaining but a later absolute crossing date, because the OLD row is a pure day-0 hypothetical that never happened while the NEW row anchors on 16 real, already-elapsed days): specs/06 §7.

---

## 3. SPR anchors and re-derivation

Updated in this pass (`params.yaml`):

- `spr_level_at_epoch` — unchanged (2026-07-08 anchor, historical).
- New realized levels/draws already on record from the grade file: 307.7 Mbbl @ 2026-07-24 (`spr_level_jul24_mbbl`, press relay — **flagged pending primary EIA confirmation**, see the open data request below); weekly draws 5.1 Mbbl (w/e 2026-07-17, `spr_draw_week_jul17_mbbl`, primary) and 3.7 Mbbl (w/e 2026-07-24, `spr_draw_week_jul24_mbbl`, press relay pending primary confirmation).
- `spr_current_pace` **re-derived**: from 0.725 mb/d (a longer "since crisis onset" average) to **0.642857 mb/d** — the four-week mean of the now-four realized weekly draws (6.2, 3.0, 5.1, 3.7 Mbbl/week), resolving the disclosed tension the prior value carried (a 3-week mean already sat below the old band floor). Band widened from `[0.7, 0.75]` to `[0.43, 0.89]` — the actual observed weekly-print range, not a narrow band scoped to the old central estimate.

The 252.4 Mbbl crossing-date re-derivation under "observed pace rather than the older 0.725 mb/d assumption" is the table in §2 above — `spr_current_pace`'s own crossing date moved from 2026-10-05 (old) to 2026-10-18 (new, from the 07-24 observed level), a net LATER date despite the slower re-derived pace, because the starting point (307.7, already 16 days and ~10 Mbbl into the depletion path) more than offsets the modestly slower assumed rate. `spr_current_pace`'s crossing date is **taper-independent** (see §2); `spr_to_floor_max_rate` and `spr_emergency` are **taper-dependent** (both draw at the deliverability-determined rate, which depends on the still-null `spr_taper_ref_level`).

---

## 4. Open data request — flagged, not fabricated

The grade file's dominant error contributor (the -5.727 Mbbl unresolved production+adjustment residual, 66.5% of the total miss) cannot be split further without two EIA-published figures not supplied for the original grade:

1. **Weekly domestic crude production, week ending 2026-07-24** (EIA WPSR) — would let the residual split cleanly into a production error and an adjustment error, rather than remaining one combined bucket.
2. **Primary EIA SPR level, week ending 2026-07-24** (WCSSTUS1 or the primary WPSR SPR table) — the currently-used 307.7 Mbbl figure (`spr_level_jul24_mbbl`) is a press relay (OilPrice), internally consistent with the last primary-confirmed level (311.4 - 3.7 = 307.7) but not itself primary-confirmed. This also underlies `spr_draw_week_jul24_mbbl` and, through it, the re-derived `spr_current_pace`.

**Both figures are in the WPSR release already used for this grade — they were not retrieved/supplied for this pass.** Listed here as an open request so the decomposition can be completed, and the SPR anchors upgraded from relay to primary tier, once supplied. No value is assumed for either in the meantime.

---

## 5. Structural-claim falsifiability rule

Added to specs/06 §5 (Grading rules, new rule 5): **a registered structural claim must be falsifiable independently of the point forecast; a claim mechanically derivable from the same arithmetic as the central estimate is a restatement, not a separately-scored thing.** This grade (`predictions/2026-07-29-wpsr-grade.md` Step 4) is cited there as the instance: the week-ending-2026-07-24 structural claim's literal falsification test was frozen at the forecast's own central `net_flow` value (2.282 Mbbl) and registered a literal FALSIFICATION purely because the point forecast itself missed badly — not because the underlying accounting identity broke. See specs/06 §5 for the full rule text.
