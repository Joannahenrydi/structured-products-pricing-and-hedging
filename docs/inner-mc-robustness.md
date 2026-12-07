# Inner Monte Carlo robustness

The [extended validation](validation-study.md) holds the 512-path inner
valuation bank fixed while changing the external market path. This experiment
holds the market path fixed while changing the inner bank.

## Experimental design

- Use the first 24 physical-measure paths of each of the four extended-study
  seeds, for 96 paths per product and setting. Each path is identical across
  all inner configurations and policies.
- Cross seeds `20261212`, `20261214` and `20261215` with inner path counts
  of 128, 512 and 1,024. The 512-path bank for seed `20261212` matches the
  extended-study bank. Within each seed, the smaller banks are prefixes of
  the larger ones.
- Hold the initial premium, contract terms, 5 bp trading cost, realized
  input paths and finite-difference bumps fixed. Re-estimate Greeks at
  inception, at the KO barrier before the first scheduled observation and
  just above the KI barrier.
- Compare target shares on the same live rebalance dates and compare
  terminal P&L path by path against seed `20261212` with 1,024 inner draws.
  The reference is a computational comparator. Policy-level P&L comparisons
  also use the common unhedged liability as an economic baseline.

The [machine-readable results](../results/inner_mc_robustness.json) include
Greek estimates and their conditional Monte Carlo standard errors, matched
target-share RMSE and maximum differences, paired P&L RMSE, policy-level
means and standard deviations, empirical 5th percentiles, and the 5th
percentiles of paired P&L differences. The latter measure is distinct from
the difference between two policy-level 5th percentiles.

## Results

Ranges below are the minimum and maximum across the three inner seeds on
the same 96 realized paths. Positive tail changes mean a higher empirical
5th percentile relative to the unhedged policy.

| Product | Inner paths | Inception Delta (shares) | Daily target-share RMSE vs reference | Daily paired P&L RMSE vs reference | Daily tail change vs unhedged | Five-day tail change vs unhedged |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Snowball | 128 | −0.77 to 3.92 | 1.36 to 1.71 | 13.23 to 18.48 | +5.88 to +8.93 | −3.62 to +3.41 |
| Snowball | 512 | 1.06 to 2.34 | 0.56 to 0.93 | 5.99 to 11.06 | +12.99 to +15.32 | +1.38 to +2.96 |
| Snowball | 1,024 | 1.35 to 2.21 | 0.00 to 0.74 | 0.00 to 9.50 | +12.84 to +17.02 | +2.89 to +3.29 |
| FCN | 128 | −0.91 to 3.24 | 1.15 to 1.44 | 11.16 to 15.57 | +5.25 to +8.13 | −2.64 to +3.75 |
| FCN | 512 | 0.72 to 1.86 | 0.47 to 0.79 | 5.01 to 9.27 | +11.65 to +13.65 | +0.73 to +2.36 |
| FCN | 1,024 | 0.99 to 1.77 | 0.00 to 0.62 | 0.00 to 8.03 | +11.27 to +15.72 | +3.05 to +3.56 |

The zero reference differences at 1,024 paths are the reference bank
compared with itself. On this subset, daily hedging reduced P&L standard
deviation and improved the empirical 5th percentile across all nine
configurations for both products. Five-day hedging could improve or worsen
the 5th percentile at 128 inner draws, depending on the seed.

The sign of near-KO Gamma still changed across 1,024-path banks. Its point
estimates ranged from −0.804 to +0.681 for the Snowball and −0.712 to +0.621
for the FCN at the fixed 1% spot bump. Smaller target-share deviations at
larger path counts do not establish convergence to a reference Greek or a
true optimal hedge.

## Reproduce

```sh
python -m unittest discover -s tests -v
python -m experiments.inner_mc --jobs 4
```

The 96-path sample is a controlled sensitivity check. At this sample size
the empirical 5th percentile is driven by only a handful of paths. The three
inner seeds show between-bank variation under the chosen inputs. They do not
support a calibrated interval for inner simulation error or a joint interval
for inner and outer uncertainty. The larger paired bootstrap remains
conditional on its one inner bank.
