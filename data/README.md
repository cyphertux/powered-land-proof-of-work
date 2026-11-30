# Data

## raw/

`btc.csv`: Coin Metrics Community Network Data for Bitcoin, daily. Not committed; run
`make data` (or `python src/download_data.py`). It stays under Coin Metrics' licence.
`src/empirics.py` aggregates it to a monthly series (January 2014 to April 2026), written to
`results/monthly_series.csv` (also not committed, since it is derived from that file).

## observed/

Facts collected for this study between 24 and 28 November 2026. Each row carries the URL of its
source. These files are inputs to the calibration and to the descriptive tables of the paper.

| File | Content |
|---|---|
| `network_indicators_2026.csv` | Hashrate, hashprice, fees, miner revenue, attack-cost benchmark, pool concentration, hashrate by country, GPU rental index, ERCOT large-load queue. Columns: `indicator, value, unit, date, source_url`. |
| `listed_miners_ai_2026q3.csv` | AI and HPC commitments of ten listed miners at the end of Q3 2026. Columns: `company, ai_hpc_contracted, announced_value, most_advanced_stage, bitcoin_mining, source_url`. Contract values are company announcements, not recognised revenue. |

## generated/

Written by `src/export_csv.py` from `results/scenario_summary.json`. Do not edit by hand.

| File | Content |
|---|---|
| `annual_scenarios.csv` | One row per scenario and year, 2026–2035: scenarios A–D and the no-AI counterfactuals A0, B0, D0. Price, fees, revenue, costs, equilibrium and actual hashrate, U.S. share, hashprice, AI parity hashprice and BTC price, market cap, attack capital and energy costs. |
| `sensitivity_scenario_c_2035.csv` | One-at-a-time sensitivity of scenario C hashrate in 2035 to nine parameters. |
| `stress_tests.csv` | Stress tests S1–S4b (variants of scenario C), one row per test and year. |
| `parity_thresholds_2027.csv` | Parity hashprice and parity BTC price in 2027 for a grid of AI rents and conversion capex. |

Units are in the column names (`_usd`, `_eh_s`, `_usd_mwh`, `_bp`); shares are fractions.
These files reproduce the central case of the paper (converted sites replaceable). The paper's
own tables in `paper/tables/` come from `src/simulate.py` and `src/extensions.py`, which use the
same model.
