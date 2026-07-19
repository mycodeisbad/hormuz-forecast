# CLEANUP_REPORT.md — Pre-publication audit
**Date: 2026-07-19 | Auditor: Claude Code | Scope: all tracked files at HEAD (aca60dc), full history (8 commits)**

Constraints honored: no history rewrite; nothing deleted or modified in predictions/, specs/, docs/, params/, data/raw/, tests/, MODEL_CARD.md, CLAUDE.md; the intentionally-red trough-dynamics test untouched.

---

## Step 1 — Preconditions

- `git status`: working tree clean at audit start (one untracked file, `HANDOFF.md`, created in a prior session — see CANDIDATE C5).
- Tag `v1.0-benign-wrap` exists: *"Hormuz benign-scenario model complete. Superseded by MOU collapse 2026-07-08. Claims frozen. Architecture handed off for crisis-2.0."* Points at commit `c069920` (the wrap commit; HEAD `aca60dc` is the subsequent WPSR grading commit).

## Step 2 — Tracked-file categorization (61 files)

### KEEP (57 files)
| Group | Files | Reason |
|---|---|---|
| Evidence (protected) | predictions/ (4), specs/ (6), docs/ (3), params/params.yaml, MODEL_CARD.md, CLAUDE.md, data/README.md, data/raw/.gitkeep, data/vintage/.gitkeep | Registered-prediction evidence and source-of-truth |
| Code | src/ (8), tests/ (10), validation/*.py (7), july_vintage.py | Live model, tests, validation harness. `july_vintage.py` is referenced by `predictions/2026-07-08-scenario-supersession.md` line 24 (evidence-adjacent — do not remove) |
| Build/meta | Makefile, pyproject.toml, requirements.lock, config.yaml, README.md, build-protocol.md, build-log/.gitkeep, .gitignore, notebooks/.gitkeep, outputs/.gitkeep | Reproducibility per hard rules |
| Assistant config | .cursor/rules/project.mdc, .github/copilot-instructions.md | Project instructions; no secrets, no personal data |

### JUNK — removed from tracking this commit (1 file)
- `.claude/settings.local.json` — machine-local permission allowlist containing absolute Windows paths under the local user profile. Removed via `git rm --cached` (local copy kept) and added to .gitignore. See FLAG F1 for the history residue.

No other junk was tracked: `.venv/`, `__pycache__/`, `*.pyc`, `.pytest_cache/`, `.DS_Store`, and editor swap files were never committed (verified against `git ls-files`; largest tracked file is params.yaml at ~101 KB).

### CANDIDATE — needs owner approval (nothing done)

- **C1. `validation/sensitivity_tornado.png`, `validation/sensitivity_tornado_min_margin.png`, `validation/sensitivity_tornado_unmet_shortfall.png`** (~90 KB each) — generated charts, produced by `validation/sensitivity.py`. The only committed binary artifacts in the repo. Options: keep as convenient rendered results, or untrack and let `python -m validation.sensitivity` regenerate them. Not junk (they may serve as the rendered record of the frozen sensitivity run).
- **C2. Legacy Block C params in `params/params.yaml`: `epsilon`, `eta_r`, `kappa`, `a`** — not read by any `src/` module; explicitly excluded via `BLOCK_CD_EXCLUDED` in `validation/sensitivity.py:43`. Dead weight, but they live in protected `params/` — cannot be touched under the audit constraints; listed for a future, separately-approved commit only.
- **C3. `max_withdrawal_rate` param in `params/params.yaml`** — its own rationale says "RETIRED — not read by src/rationing.py; kept as a historical cross-reference." Note: `validation/sensitivity.py:285-288` still contains an explicit check referencing it — resolve that reference before any removal. Protected file; flag only.
- **C4. `outputs/report.py` and `outputs/run_report.py`** — two real scripts (report generators) stranded inside the ignored `outputs/` directory; untracked, so they will be silently absent from the public repo even though `outputs/report.py` appears to be how report artifacts were produced. Decide: promote into `validation/` (tracked) or accept they stay unpublished.
- **C5. `HANDOFF.md`** (untracked, repo root) — project-transport summary written 2026-07-19. Decide whether it should be published (committed) or kept local. Not included in the cleanup commit pending your call.

### FLAG — possible rights / privacy issues (nothing changed)

- **F1. `.claude/settings.local.json` remains in git history** (commits prior to this cleanup). Content: local absolute paths exposing the Windows username `kunal` and OneDrive path "OneDrive - Indiana University" (institutional affiliation). No credentials. Removing it from tracking does NOT remove it from history, and history rewrite is prohibited by the audit constraints. If this exposure is unacceptable for public push, the options are (a) accept it, or (b) revisit the no-rewrite constraint explicitly — your decision, not taken here.
- **F2. Commercial/analyst-sourced figures embedded in `params/params.yaml` metadata** — the repo contains no raw data files (see Step 6), but params.yaml `source:` fields quote specific figures and chart reads from proprietary research: Kpler AIS data (T_now, cape_routing_mbbl incl. a June 17, 2026 Kpler article by named analyst Muyu Xu; china_import_drop; dark_fleet_supply), JPMorgan / Natasha Kaneva (B_floor_physical 842 Mbbl), Barclays figures 1–3 (BP_now, BL_stock_0), Morgan Stanley triangulation (B_0). These are attributed single facts/quotations in a research context (typically fair-use territory), not redistributed datasets — but they are drawn from paywalled commercial research, and params.yaml's own header says "Chart-read values: confirm from the underlying Barclays/MS tables before any published number." Recommend a quick rights sanity-check before public push. Same figures also appear in MODEL_CARD.md and docs/ (protected, unmodified).
- **F3. File size**: no tracked or untracked file exceeds 50 MB (largest tracked: params.yaml ~101 KB; largest untracked non-.venv: outputs/report_chart.png ~419 KB). No LFS need.

## Step 3 — Tracking removals performed
- `git rm --cached .claude/settings.local.json` (only unambiguous junk that was tracked). Local copy preserved. Nothing else touched.

## Step 4 — .gitignore
Pre-existing .gitignore already covered `.venv/`, `__pycache__/`, `*.py[cod]`, `.DS_Store`, swap files, and `outputs/*` (with `!outputs/.gitkeep`). Added: `.pytest_cache/` and `.claude/settings.local.json`.

**outputs/ exception check (required before ignoring):** all current outputs/ contents are already untracked. Inspected each: `buffer_*.png`, `rationing_race_report*.{txt,png}`, `report_brief.txt`, `report_chart.png` (regenerable run artifacts, dated Jun 27–Jul 6, pre-registration); `mc_output.txt` (a garbled UTF-16 PowerShell *error traceback*, not an MC result); plus the two scripts in CANDIDATE C4. **No registered-prediction artifact and no crisis-2.0 init snapshot lives in outputs/** — no predictions/, docs/, or MODEL_CARD file references any `outputs/` path (verified by grep), and the crisis-2.0 day-133 state is recorded in `docs/ARCHITECTURE.md`, not as an outputs file. Therefore no `git mv` into predictions/ was needed.

## Step 5 — Secrets scan
- Working tree (all tracked files): `git grep -iE "api_key|apikey|token|secret|password"` → **no hits**.
- Full history: the same grep run against **every commit tree (8 commits total — the "last 20" covers the entire history)** → **no hits**.
- No .env files tracked; no credentials in `.claude/settings.local.json` (paths only, see F1). Git author identity is the pseudonymous `Hormuz Model <model@hormuz.local>` on all commits — no personal email in history.

## Step 6 — data/raw/ inspection
`data/raw/` contains **only `.gitkeep`** (both tracked and on disk); `data/vintage/` likewise. **No raw data files were ever committed** — all external figures (EIA public series, and the commercial Kpler/JPMorgan/Barclays/Morgan Stanley reads) were hand-transcribed into params.yaml metadata with `as_of` tags rather than stored as files. Consequences: (a) nothing to flag file-by-file; (b) the proprietary-data exposure is limited to the quoted figures in F2; (c) no file >50 MB. Note for reproducibility: a public user cannot re-derive params from raw inputs since data/raw/ ships empty — this matches the "as_of-tagged, immutable" discipline but is worth a README sentence.

## Step 7 — Dead-code candidates (nothing deleted)

| Path | What it is | Why it looks dead |
|---|---|---|
| `params/params.yaml` → `epsilon`, `eta_r`, `kappa`, `a` | Legacy Block C scarcity-premium params | Zero references in src/; excluded by name in `validation/sensitivity.py:43` (`BLOCK_CD_EXCLUDED`); Block C never built (MODEL_CARD limitations). Protected file — review only. |
| `params/params.yaml` → `max_withdrawal_rate` | Superseded R_max precursor | Self-declared "RETIRED — not read by src/rationing.py". Caveat: still name-checked in `validation/sensitivity.py:285-288`. |
| `outputs/report.py`, `outputs/run_report.py` | Report-generation scripts | Live in the ignored outputs/ dir, untracked, imported by nothing; orphaned from the packaging perspective (see C4). |
| `validation/sensitivity_tornado*.png` (3) | Generated charts | Regenerable by `validation/sensitivity.py`; only binaries in the repo (see C1). |
| EIA-inversion exercise / `eia_implied_params` | CUT task | **Already gone** — grep finds no `eia_implied`/inversion code or config anywhere; only the CUT notices in docs/CLAIMS.md and MODEL_CARD.md (which stay). Nothing to remove. |
| `july_vintage.py` | July STEO vintage comparison run | **NOT dead — keep.** Referenced as evidence by `predictions/2026-07-08-scenario-supersession.md`. Listed here only to pre-empt its deletion. |

`P_mkt_converge_lag` was checked and is **live** (read by `src/model.py:369` for the `converge` P_mkt mode) — not a dead-code candidate.

## Step 9 — Commit
This report, the .gitignore additions, and the single `--cached` removal are committed together as:
`chore: pre-publication cleanup (tracked junk removed, report generated)`
No predictions/ moves were needed (Step 4). History untouched; new commit only.
