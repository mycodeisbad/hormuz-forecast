# Hormuz Reserve-Depletion Model

A stock-flow model that races **buffer-to-floor** against **supply-to-recovery** under a benign Hormuz scenario, then maps the resulting shortfall to oil price and output.

## What it does

The model answers: does effective supply recover before the reserve buffer hits its operational floor, and what does the path imply for oil price and output?

See `specs/` for the full equation contracts and `MODEL_CARD.md` for assumptions, data, and validation status.

## Quick start

```bash
# Install dependencies (requires Python 3.11+)
pip install -r requirements.lock

# Run the model (one-command rebuild)
make run

# Run tests
make test
```

## Layout

| Path | Purpose |
|---|---|
| `specs/` | Source-of-truth contracts (read-only) |
| `params/params.yaml` | All model constants with provenance |
| `config.yaml` | Run settings (`T_cal`, `dt`, `seed`, `scenario`) |
| `src/` | Model blocks A–D and integrator |
| `validation/` | Holdout calibration and backtest harness |
| `data/` | Raw snapshots and vintage slices (see `data/README.md`) |
| `outputs/` | Generated charts and validation reports |

## Reproducibility

- Pinned dependencies in `requirements.lock`
- Seeded RNG (`seed` in `config.yaml`)
- Immutable, `as_of`-tagged data in `data/raw/`
- `make run` regenerates outputs from raw data + params
