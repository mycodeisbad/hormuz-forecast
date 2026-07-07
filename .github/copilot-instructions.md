# Hormuz Reserve-Depletion Model — Copilot Instructions

## Commands

```bash
make run           # python -m src.model  (regenerates all outputs/)
make test          # pytest tests/
make lock          # regenerate requirements.lock from pyproject.toml
pytest tests/test_buffer.py -k <name>   # single test
```

Validation scripts run as modules:
```bash
python -m validation.robustness
python -m validation.sensitivity
python -m validation.eia_reconciliation
python -m validation.isolate_mispricing
```

Requires Python 3.11+. Dependencies pinned in `requirements.lock`; a `.venv/` is present.

## Architecture

Stock-flow "rationing race": does effective supply recover before the buffer hits its floor, and what does the shortfall imply for price and output?

| File | Block | Responsibility |
|------|-------|---------------|
| `src/buffer.py` | A | Buffer stock, demand, effective supply, net draw |
| `src/recovery.py` | B | Throughput, bypass, Gulf production |
| `src/rationing.py` | — | Race outcome, floors, drawdown rates |
| `src/price.py` | C | P_mkt modes, mispricing shortfall, elastic demand destruction |
| `src/output.py`, `src/io.py` | D | Output and I/O |
| `src/model.py` | — | Integrator and main loop; orchestrates all blocks |

**`specs/` is the source of truth.** Each `src/` module implements a spec. If code must deviate from a spec, stop and flag the conflict — do not deviate silently.

**`params/params.yaml`** holds every model constant with full metadata: `value`, `unit`, `band`, `source`, `as_of`, `rationale`, `confidence`, `observability`, `market_priced`. Never hardcode a magic number — add it to `params.yaml` with all fields populated.

**`config.yaml`** holds run settings (`T_cal`, `dt`, `seed`, `scenario`) and pluggable mechanism choices (`p_mkt_mode`, `r_available_shape`, `lag_form`, `buffer_scope`, `include_hidden_supply`).

## Critical Invariants

**Baseline balance identity — must always hold:**
```
P_und + P_gulf_prewar == D_base
84.5  + 18.0          == 102.5
```
Assert this in code so violations fail loudly.

**Bypass definition:** Bypass (BP) is transit _capacity_ inside `gulf_to_market = min(P_gulf, T+BP)` — it is NOT an independent supply source and must not appear in the balance identity. Breaking this reintroduces a phantom-supply bug.

## Conventions

- **Build one module at a time**, only the one requested. Preserve each module's input/output contract so blocks compose.
- **Tests must fail loudly** on spec invariant violations: negative stocks, supply above capacity ceilings, elasticity out of range.
- **`data/raw/` is immutable and `as_of`-tagged.** For pre-freeze calibration, use only data reported `as_of <=` the freeze date — never revised data.
- **Reproducibility:** seeded RNG (`seed` in `config.yaml`), pinned deps, `make run` must regenerate outputs deterministically.

## Hard Rules

- **Never tune parameters to improve in-sample fit or make a backtest pass.** Parameters come only from `params.yaml`. Report held-out error honestly, even when bad. The human grades validation.
- **Never hardcode a constant.** If a value is missing from `params.yaml`, add it there with full metadata and flag it.
- **Flag spec conflicts instead of resolving them silently.** Stop and surface the conflict.

## Reference Docs

- `specs/hormuz-rationing-race-spec.md` — main equation contracts and block structure
- `MODEL_CARD.md` — assumptions, data sources, validation status
- `build-protocol.md` — build process and module sequencing
- `build-log/` — per-module build history
