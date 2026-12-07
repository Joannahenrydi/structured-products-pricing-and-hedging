# Q-Quant Research | Structured Products Pricing and Hedging

A quantitative research project for risk-neutral valuation and hedge analysis of
Snowballs and Fixed Coupon Notes (FCNs). Phase 1 establishes the European vanilla
benchmark used to validate later pricing extensions.

## Phase 1 baseline

- `qquant/vanilla.py` defines the European contract inputs and Black–Scholes call and put prices.
- `qquant/gbm.py` implements exact lognormal and Euler terminal simulation.
- `qquant/monte_carlo.py` estimates discounted payoffs and 95% confidence intervals.
- `tests/` checks analytical references, dividend parity, deterministic limits,
  coupled time grids, antithetic standard errors, and benchmark agreement.
- `experiments/phase1.json` records the synthetic assumptions and run settings.

## Reproduce

The recorded run used Python 3.13.3 and NumPy 2.5.3. Run from the repository root.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python -m unittest discover -s tests -v
python -m experiments.phase1
```

## Methodology

Under the risk-neutral measure, spot has drift `r − q` and diffusion coefficient
`σS`. Exact steps multiply spot by
`exp[(r − q − σ²/2)Δt + σ√Δt Z]`. Euler steps multiply by
`1 + (r − q)Δt + σ√Δt Z`. The terminal call or put payoff is discounted at
the flat continuously compounded rate.

The antithetic estimator treats the average of the payoffs for `Z` and `−Z`
as one independent observation. The control variate uses discounted terminal
spot and fits its coefficient on an independent pilot included in the path
budget. Its mean is `S₀ exp(−qT)` under exact sampling and the expectation of
the Euler recursion under Euler sampling. Intervals use the sample standard
error and a normal approximation. They quantify simulation uncertainty under
the chosen scheme.

The sampling study uses 32 replications per setting. The time-grid study
couples each coarse Euler simulation with the exact terminal simulation via
the same Brownian increments. The paired price difference estimates Euler
discretization bias. Exact GBM gives the same terminal spot across these coupled
grids, up to rounding. Euler can produce negative spots on coarse grids.

## Verified synthetic results

The scenario uses spot and strike of 100, one year to expiry, a 4% rate, a 2%
dividend yield, and 30% volatility. Black–Scholes prices are 12.567697 for the
call and 10.626774 for the put. All results use synthetic parameters and
simulated draws. No employer or market data were used.

| RMSE at 16,384 payoff evaluations per replication | Call | Put |
| --- | ---: | ---: |
| Plain | 0.19569 | 0.10760 |
| Antithetic | 0.15599 | 0.07718 |
| Control variate | 0.07467 | 0.07194 |

In the coupled grid study, call bias was −0.08486 at one step, +0.07364 at two
steps, and +0.01209 at 32 steps. The put's corresponding biases were −0.06066,
+0.08741, and +0.01150. The sampling study observed interval coverage from 84.4%
to 100% across settings, with 32 replications per setting. The full
[results CSV](results/phase1.csv) preserves every reported setting. The test
suite passed and a second run reproduced the CSV byte for byte in the same
environment.

## Under Development

Phase 1 covers European vanilla pricing and Monte Carlo benchmarks under
constant-parameter GBM. The following project goals are pending:

- Configurable Snowball and FCN contracts, payoffs, and barrier monitoring
- Greeks and sensitivity analysis
- Heston pricing and implied-volatility calibration
- Dynamic hedging and PnL attribution
- Independent structured-product model validation and stress testing
