# Hormuz Reserve-Depletion Model

A stock-flow "rationing race" model of the 2026 Strait of Hormuz closure: at every daily time step it asks whether effective oil supply recovers before the reserve buffer hits its operational floor, and maps the resulting shortfall to price and output. Falsifiable predictions were registered in git *before* each data release and graded against actual EIA figures as they landed, rather than fit after the fact.

## Headline finding

The post-spike calm in oil prices was purchased from a stack of finite buffers — floating storage, IEA releases, China's reserve drawdown, and OECD commercial inventories — each running down on its own clock, while the futures market priced the calm as if it were free and permanent. See [FINDINGS.md](FINDINGS.md) for the full writeup, evidence tiers, and figures.

## The prediction ledger (registered before data, wins and misses)

| Bet | Registered | Outcome |
|---|---|---|
| Q3 global draw **direction**: EASING (5.35 mb/d vs June STEO's 7.6 accelerating) | [`3068f8d`](../../commit/3068f8d), Jul 7 09:30 CT | **WIN** — July STEO revised to 2.2 mb/d, flipping to EASING (graded [`abe31bf`](../../commit/abe31bf)) |
| WPSR wk-ending Jul 3: commercial crude draw, band [3,13] Mbbl, central 8 | [`3068f8d`](../../commit/3068f8d), Jul 7 09:30 CT | **MISS** — actual was a +3.0 Mbbl build; a pre-declared SPR-transfer contaminant partly explains it (graded [`aca60dc`](../../commit/aca60dc)) |
| Buffer trough ~1,001 Mbbl @ day ~312 | [`3068f8d`](../../commit/3068f8d), Jul 7 09:30 CT | **DISCLOSED GAP → SUPERSEDED** — trough sits ~230–280 Mbbl below the EIA-implied range; three candidate explanations documented, none adopted by tuning |

Full ledger with all five bets in [FINDINGS.md](FINDINGS.md#2-the-prediction-ledger--registered-before-data-wins-and-misses); evidence tiers for every claim in [docs/CLAIMS.md](docs/CLAIMS.md).

## Quick start

Requires Python 3.11+; dependencies pinned in `requirements.lock`.

```bash
pip install -r requirements.lock
make run    # regenerate charts and reports from raw data + params
make test   # pytest tests/
```

`make test` reports **80 passing, 1 intentionally failing**: `test_commercial_buffer_trough_dynamics_validation` marks the disclosed trough gap (model trough ~230–280 Mbbl below the EIA-implied range) rather than hiding it behind a skip or a tuned parameter — see [FINDINGS.md's "disclosed gaps"](FINDINGS.md#4-what-this-model-does-not-claim) section.

## Repo map

- `specs/` — source-of-truth equation contracts; `src/` implements exactly what they say
- `src/` — model blocks (buffer, recovery, rationing, price) and the integrator
- `params/params.yaml` — every model constant with value/unit/band/source/rationale/confidence
- `predictions/` — dated, git-committed prediction registrations and grading writeups
- `docs/` — `CLAIMS.md` (evidence-tier ledger for every claim), `ARCHITECTURE.md`, figures
- `validation/` — holdout calibration, backtest harness, robustness/sensitivity runs

## Further reading

- [FINDINGS.md](FINDINGS.md) — public summary with figures
- [MODEL_CARD.md](MODEL_CARD.md) — assumptions, data sources, validation status
- [docs/CLAIMS.md](docs/CLAIMS.md) — every claim's evidence tier

## Scenario status

The benign scenario (Feb–Jul 2026) is frozen and archived at tag [`v1.0-benign-wrap`](../../releases/tag/v1.0-benign-wrap). It was superseded on 2026-07-08 when the ceasefire MOU collapsed; crisis-2.0 development continues on the `crisis2` branch.
