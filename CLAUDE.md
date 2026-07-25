# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Scenario status (2026-07-24)

**`crisis2` is the live scenario and this branch's active `config.yaml` default.** The benign scenario (Feb–Jul 2026, MOU-holds conditioning) is FROZEN and archived at git tag `v1.0-benign-wrap` — reproduce it only via `git checkout v1.0-benign-wrap`, never by hand-editing this branch's `config.yaml` back toward it. `specs/06-us-crisis2-architecture.md` is the source of truth for the crisis-2.0 US-focused build (module contracts, cut list, reconciliation table, build order, integrity constraints) — it governs alongside, and does not replace, `specs/hormuz-rationing-race-spec.md` and the other numbered specs. `predictions/crisis2_init_state.json` is the SOLE legitimate source for crisis-2.0 initial-state values (`B_0`, `iea_committed_stock`, `china_reserve_stock`, `cape_remaining`, etc.) — it is registered evidence, never edited after commit; corrections are new, separately dated files.

**Standing discipline rules below carry forward verbatim** to crisis-2.0 work — nothing in the pivot relaxes them.

**Prohibited citations (crisis-2.0 addendum):** `predictions/crisis2_init_state.json`'s `P_star` ($282.12), `P_mkt` ($104.09), and `mispricing_shortfall` ($178.04) fields were computed under the now-CUT `eia_steo` P_mkt path (the frozen config at the time the snapshot was generated) and are out-of-valid-range ordinal-only under the OLD linear guard (`P★ > 2×P0`) — never cite any of these three fields as a $/bbl figure anywhere, in any framing, including by proximity-to-$175 confusion with the v1.0 CLAIMS.md C4 headline (Q4 conditional-cardinal median $13/bbl, unrelated). Module 2's dual guard (specs/06 §2, §9 Decisions D3) is now built and sourced, and a fresh crisis-2.0 P★ run under `futures_implied` is available (`make run`'s "Module 2 (isoelastic P_star, dual guard)" report section) — use that fresh run's `p_star_tag`-qualified output, never the three prohibited fields above, for any crisis-2.0 P★ citation.

**Prohibited citations addendum (M2b, 2026-07-25):** any RAW crisis-2.0 P★ numeric value — e.g. the isoelastic-form day-0 figure (~$39,375, `make run`'s `s0.P_star`) — is prohibited from human-facing output alongside the snapshot's $282.12/$178.04 above, for the same reason: at crisis-2.0 baseline gaps, P★ is ordinal-only under the dual guard (condition (ii), the price-level ceiling, binds first at every eps_h in the sourced band), so the raw number is not a $/bbl figure at all. `src/model.py`'s `main()`, every rendered report table, and any future output surface must print `"P_star: ordinal (exceeds historical-experience range)"` plus the guard-binding reason (`_format_p_star_for_humans`) — **never** the numeric value — whenever `StepState.p_star_tag == "ordinal"`. The number itself stays in `StepState`/data structures (tagged, for downstream analysis that needs it with its caveat attached); this rule governs human-facing text only.

**Spec/codebase conflict RESOLVED (2026-07-24):** the `sanguine` P_mkt mode conflict flagged on 2026-07-24 (production CUT per `specs/06-us-crisis2-architecture.md` §4 vs. load-bearing test infrastructure for ~15 tests) is closed. `p_mkt_sanguine` is DEMOTED — removed from `src/price.py`'s production `P_MKT_MODES` entirely (selecting `p_mkt_mode: sanguine` now fails loudly, both at config-load time via `src.io.validate_config` and inside `src.price.compute_p_mkt`) — and its deterministic P_mkt=P0 behavior is retained ONLY as test infrastructure in `tests/conftest.py:sanguine_series`, consumed by dependent tests via the surviving `exogenous` mode (a supplied series), not a reintroduced mode name.

**`make run` UNBLOCKED (RESOLVED 2026-07-24, Module 2 build, specs/06 §8 step 5):** the prior EXPECTED-BLOCKED state (stale-futures-anchor guard, check 1b, rejecting `scenario: crisis2` + `p_mkt_mode: futures_implied`) is resolved. `params/params.yaml`'s `futures_anchor_day_*`/`price_*` were re-sourced and re-indexed to the crisis-2.0 clock (day 0 = 2026-07-09, per specs/06 §2 Module 0 "Calendar convention") — four anchors, day 6 ($84.95, 2026-07-15) through day 15 ($97.00, 2026-07-24) — and `futures_anchor_vintage.anchors_valid_for_scenario` now covers `crisis2`. `make run` / `python -m src.model` executes the crisis-2.0 baseline end to end. Alongside this, Module 2's isoelastic demand-destruction form (`src/price.py`, `form="isoelastic"`) plus its dual valid-range guard (specs/06 §2, §9 D3 — `max_historical_demand_destruction_frac`=0.05, `p_star_historical_max_real`=$222) replaced the linear form as the crisis-2.0 default (`config.yaml`'s `price_star_form: isoelastic`; `linear` is retained for benign reproduction only and is rejected under any other scenario by `src.io.validate_config` check 1c). Under the live crisis-2.0 baseline gaps (~9-10 mb/d), P★ is ordinal-only (guard condition (ii), the price-level ceiling, binds before condition (i) at every eps_h in the sourced band) — the citable cardinal quantity is `gap_price_clearable(t)`, not P★ itself; never cite a crisis-2.0 P★ as a $/bbl figure when its `p_star_tag` is `ordinal`. Re-source the futures anchors weekly, alongside the EIA WPSR release cadence — this anchor set is a dated snapshot, not a standing feed.

**Hidden-supply configuration RESOLVED (2026-07-25):** `config.yaml`'s `include_hidden_supply` now defaults **true** for crisis2 (previously `false`, silently inconsistent with the depleting-ledger infrastructure `validation/escape_sweep.py`, `validation/price_feedback.py`, and `src/model.py`'s own `result_unified`/`result_iea` runs already treated as load-bearing). The `iea_committed_stock`/`china_reserve_stock` depleting ledgers and the cape in-flight pulse are gated behind this one flag (inert when it is false) and are initialized from the registered `predictions/crisis2_init_state.json` snapshot — their exhaustion clocks are registered findings, not an optional stress overlay, so defaulting to `false` understated the primary/citable `make run` output by several mb/d at day 0. `include_hidden_supply: false` remains available ONLY as an explicit, separately-labeled commercial-alone stress case (`src/model.py`'s `result_stress`) — `main()` now prints an inline `_supply_config_tag` on every headline/trough/report line so no two configurations are ever silently mixed in one report. See `specs/06-us-crisis2-architecture.md` §2 (end of Module 2) for the full resolution and the companion citation rule below. The benign scenario's frozen default (`false`, at git tag `v1.0-benign-wrap`) is untouched — this resolution is crisis2-only.

**Citation rule (2026-07-25 addendum):** a percentage of gap cleared by price (`delta_D_price`, `unavoidable_rationing`) is CONFIGURATION-DEPENDENT — always name both the supply configuration (hidden-supply ON/OFF) and the P_mkt scenario/mode alongside it, never cited bare. The configuration-independent citable quantities are `gap_price_clearable`'s mb/d figures: **≈1.70 mb/d** max price-clearable at the $222 historical ceiling, vs. **≈0.45 mb/d** actually cleared at the $97 flat_hold scenario (branch a, `validation/price_feedback.py`) — cite these as mb/d, never converted to a "% of gap" without naming the configuration they were computed under (they still depend on `R_available`, hence on the hidden-supply configuration, even though they don't depend on `P_mkt`).

## Workflow: clean-tree check before every task

Every task begins by running `git status`. If the working tree is dirty, STOP and report what's dirty before doing anything else — do not fold pre-existing unrelated changes into the task's own commit. When staging, scope `git add` to the task's own files/hunks; never blanket-add a file that might carry an unrelated in-flight edit alongside the task's change.

**Why:** commit `da1d12e` (2026-07-24) ran `git add params/params.yaml` for the stale-futures-anchor guard task, which also swept in a hand-edit to the Module 2 dual-guard anchor params that a separate, still-in-flight task (build step 2) had staged but not yet committed — the two unrelated changes ended up commingled in one commit instead of two clean ones (caught and documented in commit `f852e5e`, not fixed by rewriting history).

## Commands

```bash
make run           # run the model: python -m src.model
make test          # pytest tests/
pytest tests/test_buffer.py -k name   # single test
make lock          # regenerate requirements.lock from pyproject.toml
```

Validation scripts run as modules, e.g. `python -m validation.robustness`, `python -m validation.sensitivity`, `python -m validation.eia_reconciliation`, `python -m validation.isolate_mispricing`. Requires Python 3.11+; deps pinned in `requirements.lock` (there is a `.venv/`).

## Architecture

Stock-flow "rationing race" model: does effective supply recover before the oil reserve buffer hits its operational floor, and what does the shortfall imply for price and output?

- `specs/` — **source of truth**. Each `src/` module implements a spec (equation contracts, block A–D structure, `hormuz-rationing-race-spec.md`). Implement what the specs say; if code must deviate, stop and flag the conflict instead of deviating silently.
- `src/model.py` — integrator and main loop; orchestrates the other blocks:
  - `buffer.py` (Block A: buffer stock, demand, effective supply, net draw)
  - `recovery.py` (Block B: throughput, bypass, Gulf production)
  - `rationing.py` (race outcome, floors, drawdown rates)
  - `price.py` (P_mkt modes, mispricing shortfall, elastic demand destruction)
  - `output.py`, `io.py` (data loading; also the crisis-2.0 config load-time validation guard, `src.io.validate_config` — called from `main()` before params load, per `specs/06-us-crisis2-architecture.md` §2 "Config validation guard")
- `params/params.yaml` — every model constant, each with value/unit/band/source/as_of/rationale/confidence plus two observability axes (`observability`, `market_priced`). **Never hardcode a magic number**; if a value is missing, add it there with full metadata and flag it.
- `config.yaml` — run settings (`T_cal`, `dt`, `seed`, `scenario`) and pluggable mechanism choices (`p_mkt_mode`, `r_available_shape`, `lag_form`, `buffer_scope`, `include_hidden_supply`).
- `validation/` — holdout calibration, backtest harness, robustness/sensitivity runs. `tests/` mirrors `src/` plus harness/report/residual tests.
- `outputs/` — regenerated by `make run` from raw data + params (charts, reports).
- Baseline balance identity (asserted in code, must hold): `P_und + P_gulf_prewar == D_base` (84.5 + 18.0 == 102.5). Bypass is transit capacity inside `min(P_gulf, T+BP)`, not a supply source — breaking this reintroduces a phantom-supply bug.

## Hard rules

- **Never tune parameters to improve in-sample fit or make a backtest pass.** Parameters come only from `params.yaml`. Report held-out error honestly, even when bad. You run validation; the human grades it.
- Data discipline: `data/raw/` is immutable and `as_of`-tagged. For pre-freeze calibration, only use data reported `as_of <=` the freeze date — never revised data.
- Build one module at a time, only the one requested; preserve each module's input/output contract so blocks compose.
- Write the specs' sanity-check assertions as tests that fail loudly (negative stocks, supply above capacity ceilings, elasticity out of range).
- Reproducibility: seeded RNG (`seed` in config), pinned deps, `make run` must regenerate outputs deterministically.

See `MODEL_CARD.md` for assumptions, data sources, and validation status; `build-protocol.md` and `build-log/` for the build process.
