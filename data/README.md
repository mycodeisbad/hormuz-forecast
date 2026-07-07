# Data conventions

## as_of discipline

Every raw snapshot in `data/raw/` is **immutable** once written. Filenames must
include the `as_of` date the data was known/reported, not the observation date:

```
data/raw/<series>_<as_of>.csv
```

Example: `eia_wpsr_commercial_crude_2026-06-19.csv` — the EIA WPSR release
as of 19 June 2026.

## Vintage slices (backtest no-peek)

`data/vintage/` holds organized slices keyed by freeze date. For any
pre-freeze calibration or holdout run, use **only** data whose `as_of` is
on or before the freeze date — never revised figures that post-date the freeze.

```
data/vintage/<freeze_date>/<series>.csv
```

## Series inventory

| Variable | Series | Primary source | Frequency | Notes |
|---|---|---|---|---|
| Buffer (US) | Commercial crude, SPR, Cushing | EIA WPSR | weekly | ~5-day lag |
| Buffer (global) | OECD/commercial stocks | IEA OMR | monthly | lagged |
| Buffer + balance | Production, demand, stocks | JODI | monthly | free |
| Throughput `T` | Hormuz transits & barrels | Kpler / AIS | daily | paid tiers |
| Backlog `BL` | Floating storage | Kpler / Vortexa | near-real-time | paid |
| Production `P_gulf` | Gulf output | OPEC MOMR, IEA, EIA STEO | monthly | nowcast from exports |
| Bypass `BP` | Petroline/ADCOP utilization | Kpler, Platts Fujairah | weekly-ish | paid |
| Demand `D` | US products supplied | EIA WPSR | weekly | free proxy |
| Price | Brent/WTI spot + futures | ICE/CME, FRED | daily | free |
| Freight (risk proxy) | TD3C VLCC | Baltic Exchange | daily | partly paid |

## Must-construct gaps (no clean feed)

- **Global net draw `G(t)`** — nowcast from balance; validate against lagged stocks.
- **China reserves** — no official SPR; estimate from satellite/Kpler-implied.
- **War-risk insurance premium** — use JWC Listed-Areas + trade-press quotes; TD3C as free proxy.
- **Operational floor `B_floor`** — engineering estimate, not reported.
- **Near-real-time production** — infer from AIS exports plus domestic consumption.

See `specs/01-equations-and-data.md` § Data requirements for full detail.
