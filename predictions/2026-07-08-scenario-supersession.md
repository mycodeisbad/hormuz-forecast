# Scenario Supersession Filing — 2026-07-08
**Filed:** 2026-07-08 | **Model:** Hormuz Reserve-Depletion v1.0 (benign)
**Registration reference:** commit `3068f8d` (2026-07-07T09:30-05:00)
**This file is append-only. Registration file is never edited.**

---

## 1. Outstanding Q4 Amendment — Pre-Filed Disposition

### Q4 registered bet: +1.22 mb/d draw (June-vintage, frozen at `3068f8d`)

**The registered Q4 call stands as filed.** No mechanism-level change has occurred
that would invalidate the registration. Two subsequent events modified context only:

**Event A — July STEO revision (Jul 7, 2026):**
The EIA revised Q4 from an implied ~3–4 mb/d draw (June STEO) to a +2.7 mb/d BUILD
(July STEO), crossing the model. This is an EIA revision to its OWN conditioning
scenario, not a model parameter change. The model's Q4 = +1.22 draw was NOT adjusted.
The registered bet is model vs actual outturn (Jan 2027), not model vs EIA July STEO.

**Event B — July-vintage re-anchor (Jul 7 grading file):**
July-vintage in-memory re-run: OOM = 6.176 mb/d, Q4 G_resid = −0.05 mb/d (slight
build). This re-anchor reflects the EIA's July OOM revision, NOT a model mechanism
change. The July-vintage result (-0.05) is logged in `july_vintage.py` as a parallel
vintage; the registered central Q4 = +1.22 draw (June-vintage) STANDS as filed.

**Event C — Cape routing term (Jul 7 commit `5b046b8`):**
Cape routing pulse (93 Mbbl, Q3 days 125–215) added to Block B. Cape arrivals complete
by day 215. Net effect on Q4 (days 218–309): zero. The registered Q4 = +1.22 draw is
unchanged by the Cape term.

**Summary:** The June-vintage +1.22 draw bet is the registered prediction. The July-
vintage −0.05 is an alternative-vintage diagnostic, not an amendment. Cape term is Q3
supply only. No parameter-level mechanism change has occurred. Q4 grades Jan 12, 2027.

---

## 2. Supersession Note — Conditioning Scenario Voided

**Dated: 2026-07-08. Pre-declared, not post-hoc.**

The MOU governing the partial re-opening of the Hormuz corridor has collapsed.
Escalation is underway as of this filing. WTI is spiking.

**BOTH the model's Q4 grading lines AND the EIA's July STEO Q4 build assumed the MOU
held as a conditioning scenario.**

- The model (Q4 = +1.22 draw) assumed benign recovery: Gulf production recovering on
  the EIA STEO timeline (recovery onset day 125, tau_fast=75d), P_mkt following the
  EIA STEO path ($89 Q4 2026). Both conditions required MOU continuation.
- The EIA July STEO (+2.7 build) assumed "restocking strategic and commercial reserves
  will attenuate this decline in price" — a narrative that required orderly re-supply
  from reopening Gulf flows. That conditioning is also void.

**Disposition of registered bets under supersession:**

| Prediction | Original grading date | Supersession status |
|---|---|---|
| Q3 draw direction (EASING) | Jul 7, 2026 | **GRADED WIN** — unaffected; Q3 was in-sample by Jul 7 |
| Q3 draw magnitude | Jul 7, 2026 | **GRADED — magnitude miss (+0.71 mb/d at Kpler-sourced 93 Mbbl Cape)** |
| Q4 draw vs build | Jan 12, 2027 | **SCENARIO SUPERSEDED** — see below |
| Buffer trough (Mbbl) | Jan 12, 2027 | **SCENARIO SUPERSEDED** — see below |
| OECD days of cover | Jan 12, 2027 | **SCENARIO SUPERSEDED** — see below |
| WPSR [3,13] draw | Jul 8, 2026 (today) | **GRADING PENDING** — realized data, scenario-independent |

**"Scenario superseded" means:** The Q4 bet was calibrated to a specific physical
scenario (benign Hormuz recovery, MOU holds). If that scenario does not obtain, the
bet resolves as VOID (not WIN, not LOSS) — the hypothesis was not tested, it was
pre-empted. This is the honest disposition.

If de-escalation restores a credible MOU and Gulf flows re-stabilize within the
original benign timeline, Q4 grading resumes on the Jan 12, 2027 schedule. The
threshold for de-escalation restoring the bet: Gulf throughput returns to >6 mb/d
(Kpler weekly AIS average) within 30 days of this filing.

**The model predicted the depleted-cushion state, not the trigger.** The model did
not predict MOU collapse. It predicted that a shock arriving in Q3–Q4 2026 would
encounter a depleted inventory cushion (R_available ≈ 0.7 mb/d, IEA stock taper
active, China reserve ~3 months from exhaustion). The WTI spike is consistent with
that mechanism — the buffer that was 1,800 Mbbl at crisis onset is now drawing toward
1,000-1,100 Mbbl — but consistency is not confirmation. Post-hoc attribution is not
claimed here.

---

## 3. WPSR Grade — Scenario-Independent

The WPSR registered prediction ([3,13] Mbbl draw, week ending Jul 3, 2026) grades on
the EIA print regardless of scenario, because:
- It is a realized observation, not a conditional forecast
- The week-ending Jul 3 reporting window closed before MOU collapse
- The draw is a mechanical function of commercial inventory flows already in the data

**WPSR grade status:** PENDING as of this filing (Jul 8, 10:30am ET release).
