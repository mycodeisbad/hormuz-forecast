# Hormuz Model — Repo Scaffold & Build Protocol

*Turns the specs into something you can `git init` and build against this week. The directory layout, the parameter-provenance schema, the persistent agent-rules file, the per-module review gate, and the model card. The disciplines (provenance, holdout validation, agent-resistance, reproducibility) live in this structure — so the agent inherits them automatically rather than needing them re-stated every prompt.*

---

## 1. Directory layout

```
hormuz-model/
├── README.md                 # what it is, how to run, one-command rebuild
├── MODEL_CARD.md             # living provenance + assumptions + limits (§5)
├── .cursor/rules/            # persistent agent instructions (§3)  [or .cursorrules at root]
│   └── project.mdc
├── pyproject.toml            # pinned deps (uv/poetry) + lockfile committed
├── config.yaml               # run settings: T_cal, dt, seed, scenario
├── specs/                    # THE CONTRACTS — source of truth, committed first
│   ├── 01-equations-and-data.md
│   ├── 02-backtest-validation.md
│   ├── 03-depletion-model.md
│   ├── 04-political-event-tree.md
│   └── 05-capability-contest.md
├── params/
│   └── params.yaml           # single source of truth for ALL numbers (§2)
├── data/
│   ├── raw/                  # immutable snapshots, filename-tagged by as_of
│   ├── vintage/              # organized by as_of date (backtest no-peek)
│   └── README.md             # source + as_of conventions per series
├── src/
│   ├── io.py                 # data loading WITH as_of discipline
│   ├── buffer.py             # Block A — state & balance
│   ├── recovery.py           # Block B — recovery curves
│   ├── price.py              # Block C — shock → price
│   ├── output.py             # Block D — price → output
│   └── model.py              # the integrator / main loop
├── validation/
│   ├── harness.py            # freeze-date calibration + walk-forward runner
│   ├── residuals.py          # residual-as-instrument (hidden-buffer recovery)
│   └── report.py             # validation report generation
├── tests/                    # sanity-check assertions, one file per module
├── build-log/                # agent session transcripts, one per module
├── notebooks/                # exploratory only — never imported by src/
└── outputs/                  # charts, validation reports
```

Two rules this layout enforces: **`specs/` is read-only truth** (code conforms to it, not vice versa), and **`notebooks/` never feeds `src/`** (exploration stays out of the model).

---

## 2. `params/params.yaml` — the provenance schema

Every number the model uses lives here. **No magic numbers in `src/`.** Each entry:

```yaml
B_floor:
  value: 20.0
  unit: Mbbl
  band: [15.0, 25.0]
  source: "EIA WPSR; Cushing operational-minimum convention"
  as_of: 2026-06-19
  rationale: "line-fill + tank-bottoms estimate; refine from pipeline data"
  confidence: low          # low | medium | high

epsilon:                   # short-run price elasticity of demand
  value: 0.05
  band: [0.02, 0.10]
  source: "literature"
  as_of: null
  rationale: "drives the price convexity; band wide"
  confidence: medium

T_ceiling:                 # benign throughput ceiling (< pre-war)
  value: 0.875
  unit: fraction_of_prewar
  band: [0.80, 0.90]
  source: "S1 refinement — Iran retains leverage"
  as_of: 2026-06-24
  rationale: "no full normalization; uncertainty premium persists"
  confidence: medium
```

The `confidence` and `band` fields are what later drive the Monte-Carlo and the honesty of every published number. A missing value is *added here with provenance and flagged* — never hardcoded in passing.

---

## 3. `.cursor/rules/project.mdc` — the persistent agent instructions

This is the highest-leverage setup step: it gives the agent standing context so you don't re-state the disciplines every prompt. (Cursor's rules convention has shifted across versions — a root `.cursorrules` or `.cursor/rules/*.mdc`; confirm the current form in Cursor's docs. The *content* is what matters.)

```md
# Project: Hormuz reserve-depletion model

## Source of truth
- `specs/` defines this model. Implement what the specs say; do not deviate
  from a spec without stopping and flagging the conflict.
- Build ONE module at a time, only the module requested. No scope creep into
  other blocks. Preserve each module's input/output contract so modules compose.

## Numbers
- ALL constants come from `params/params.yaml`. Never hardcode a magic number.
- If a needed value is missing, add it to params.yaml with
  value/unit/band/source/as_of/rationale/confidence, and flag that you did.

## Tests & structure
- Write the spec's sanity-check assertions as tests that FAIL LOUDLY
  (negative stocks, supply above capacity ceilings, elasticity out of range).
- Small, documented functions, each traceable to a spec section.
- Don't add dependencies without noting them in the commit.

## Data discipline
- Use the as_of / vintage convention. For any pre-freeze calibration, never
  use revised data — only data reported as_of <= the freeze date.

## Validation — hard rules (do not violate)
- NEVER tune parameters to improve in-sample fit or to "make the backtest pass."
- Parameters come only from params.yaml.
- Report held-out error honestly, even when it is bad.
- You run the validation; you do not grade it. Surface results; the human judges.
```

That last block is the agent-resistance rule made standing policy — it's the one an agent will otherwise quietly break.

---

## 4. Per-module definition of done (the review gate)

A module isn't merged until all hold:

- [ ] Implements the named spec section exactly (commit message cites which §).
- [ ] Every constant read from `params.yaml`; zero literals in code.
- [ ] Sanity-check assertions written as tests, passing.
- [ ] I/O matches the contract; downstream composes unchanged.
- [ ] Diff reviewed by you against the spec — not skimmed, read.
- [ ] Agent session transcript saved to `build-log/<date>-<module>.md`.
- [ ] Small commit; `MODEL_CARD.md` updated if assumptions/limits changed.

---

## 5. Build sequence (dependency order)

0. **Scaffold + env + `params.yaml` skeleton + rules file.** (Cursor can scaffold this from this doc as task zero; you review.)
1. **Block A — buffer & balance.** Deterministic run, placeholder params, buffer draining/recovering on a chart. Nothing downstream is trustworthy until this is clean.
2. **Block B — recovery curves.**
3. **Blocks C/D — price, then output.**
4. **`io.py` — data layer** with the as_of discipline.
5. **Validation harness** — Test A (engine), then Test B (forecast), then residuals, then walk-forward.
6. **Model card** finalized; reproducibility check (one-command rebuild reproduces results).

---

## 6. Reproducibility (from day one, not bolted on)

- Pinned dependencies + committed lockfile (uv or poetry).
- Seeded RNG, seed in `config.yaml`.
- Immutable, as_of-tagged data snapshots in `data/raw/`.
- One-command rebuild (a `Makefile` or `run.sh`) that regenerates every output from raw data + params.
- Anyone who clones the repo and runs one command gets the same numbers. This is the armor for a contrarian finding — it can't be dismissed as rigged if it re-runs identically.

---

## 7. `MODEL_CARD.md` template (living doc)

```md
# Model Card — Hormuz Reserve-Depletion Model

## Purpose
What it answers; what it does NOT claim.

## Structure
The blocks (A–D) and what each computes. Link to specs/.

## Parameters
Pointer to params.yaml. Note the loosest (production-restart, epsilon) and
their bands.

## Data
Series, sources, frequency, as_of conventions; the must-construct gaps
(global net draw, China stocks, war-risk premium).

## Validation
Holdout protocol, Test A/B results, walk-forward tracking, the residual-derived
unexplained-resilience band, known input vs structural errors.

## Limitations
Single event; benign-scenario MVP; what's deliberately excluded; where the
honest uncertainty concentrates.

## Build provenance
Which parts were human-specified vs agent-implemented; pointer to build-log/
and the git history.
```

---

*Net: the structure carries the discipline. Commit `specs/`, `params.yaml`, and the rules file first; then every build prompt is small, spec-anchored, and reviewable — and the model's provenance is reconstructable from the specs, the params file, the commits, and the build log.*
