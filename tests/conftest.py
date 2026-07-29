"""Shared test-only infrastructure (not production code).

sanguine_series: DEMOTED test fixture (2026-07-24), per
specs/06-us-crisis2-architecture.md §4 cut-list resolution and the
CONFLICT FLAGGED writeup previously in src/price.py. The production
'sanguine' P_mkt mode (held P_mkt flat at P0 — an "actively misleading"
scenario narrative for crisis-2.0 reporting, per the original CUT rationale)
was removed from src/price.py's P_MKT_MODES enum entirely. Its deterministic
P_mkt=P0 behavior is retained HERE ONLY, as test infrastructure: ~15
mechanism tests across tests/test_*.py use it to hold price constant while
isolating an unrelated supply-side mechanism (China decomposition, IEA
depleting, hidden supply, buffer floors, recovery curves) from price-path
assumptions. Implemented via the surviving 'exogenous' P_mkt mode (a
supplied series), not a reintroduced special mode name — production
run_simulation() calls must never pass mode='exogenous' with this series
outside of a test.
"""

from __future__ import annotations

import matplotlib

# ponytail: force a headless backend for the whole test session — src/model.py's
# chart-generating tests otherwise inherit whatever interactive backend (TkAgg)
# is installed, which flakes under pytest's non-interactive Tk state. Must run
# before any test module imports matplotlib.pyplot.
matplotlib.use("Agg")


def sanguine_series(P0: float, T_cal: int) -> dict[int, float]:
    """A deterministic P_mkt(t) = P0 series for t in [0, T_cal] — the former
    p_mkt_sanguine behavior, now test-only (see module docstring). Pass as
    `run_simulation(..., p_mkt_mode="exogenous", exogenous_p_mkt=sanguine_series(P0, T_cal))`.
    """
    return {t: P0 for t in range(int(T_cal) + 1)}
