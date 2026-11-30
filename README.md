# Powered Land and Proof-of-Work

**AI compute demand, miner migration, and Bitcoin's security budget, 2027–2035**

Cyphertux · version 1.0.0 · 30 November 2026

Between 2024 and 2026 the largest listed Bitcoin miners signed contracts to host AI and
high-performance computing on their power sites, with stated values above USD 150 billion.
This repository asks whether that reallocation threatens the economic foundations of Bitcoin's
security, and contains everything needed to check the answer: the paper, the code, the data,
an Excel version of the model and a French companion report.

- Paper (27 pages): [`paper/powered-land-proof-of-work.pdf`](paper/powered-land-proof-of-work.pdf)
- French report for a general audience: [`report-fr/report-fr.pdf`](report-fr/report-fr.pdf)
- Excel model with editable inputs: [`workbook/bitcoin_ai_mining_model_2027_2035.xlsx`](workbook/bitcoin_ai_mining_model_2027_2035.xlsx)

> **Read before quoting a number.** Projections for 2027–2035 are outputs of a model under
> explicit assumptions, not forecasts. The BTC price and fees are scenario assumptions.
> Differences between scenarios are more robust than absolute levels. Nothing here is
> financial advice.

## Key results

1. **The security budget in dollars does not depend on AI.** Miner revenue is set by the
   protocol, the BTC price and fees. AI changes how much hashrate that budget buys.
2. **AI lowers hashrate by roughly 10–20% relative to a world without AI** in the migration
   scenarios, if converted sites can be replaced (2033: −1.0%, −9.9%, −17.0% and −20.1% in
   scenarios A to D). If they cannot, the effect roughly doubles (−4.4%, −20.0%, −31.9% and
   −46.7%) until scarcity brings mining back to parity with AI. Which regime prevails is the
   main open empirical question.
3. **Uncertainty.** Over 5,000 Monte Carlo draws, the AI effect on hashrate in 2033 in the
   massive-migration scenario has a median of 16.6% (90% interval 8.1–24.8%) with replaceable
   sites, and 29.1% (15.7–48.9%) without replacement.
4. **The BTC price path dominates.** In a 216-combination scenario matrix, the price explains
   78% of the variance of log hashrate in 2033, against 7% for power prices, 5% for
   conversions, 4% for fees and 3% for replacement.
5. **Systemic risk needs a conjunction.** The capital-cost benchmark for a majority attack falls
   below USD 5 billion in 31 of the 216 combinations, all with a flat or falling price and none
   without AI. At a USD 10 billion threshold this no longer holds: 147 combinations fall below
   it, and half of the price-and-fee cells do so even without AI.
6. **Hashrate adjusts slowly.** A restricted error-correction model on monthly data for
   2014–2026 gives an adjustment speed of κ = 0.38 per year (95% CI 0.17–0.54). An ARDL bounds
   test supports a long-run relation (F = 10.05, above the 0.1% upper bound of 9.57), with a
   revenue elasticity of 1.12 (95% CI 0.47–1.76).
7. **Mining moves away from the United States**, from 35.6% of hashrate today to 10–19% in 2035
   in the migration scenarios, towards less transparent jurisdictions.

## Repository layout

```
paper/                 English paper (LaTeX source, generated tables and figures, PDF)
  main.tex, references.bib
  tables/              LaTeX tables and number macros written by the code
  figures/             Vector figures written by the code
src/                   Python code
  paths.py             Shared directory paths
  download_data.py     Downloads the Coin Metrics data into data/raw/
  empirics.py          Error-correction estimates of the adjustment speed (section 4)
  robustness.py        ARDL bounds test, alternative cost frontiers, residual diagnostics
  model.py             Annual model 2026–2035 and the four scenarios (sections 5 and 6)
  simulate.py          Scenarios, counterfactuals, sensitivity, stress tests, Monte Carlo
  extensions.py        Non-replaceable sites, geography, 216-combination scenario matrix
  figures.py           Paper figures
  scenario_summary.py  Scenario summary used by the CSV files, the workbook and the report
  export_csv.py        Writes data/generated/
  build_workbook.py    Writes the Excel workbook (live formulas)
  verify_paper.py      123 independent checks of the paper's equations and numbers
  verify_report_fr.py  181 checks of the figures quoted in the French report
data/
  raw/                 Coin Metrics btc.csv (downloaded, not redistributed)
  observed/            Network indicators and listed-miner AI contracts, with a source URL per row
  generated/           Annual projections, sensitivity, stress tests, parity thresholds
results/               Model and estimation outputs (JSON)
workbook/              Excel model
report-fr/             French companion report (Markdown, PDF, figures)
```

## Reproduce

Python 3.13 (tested). LaTeX is only needed to rebuild the PDF.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
make all        # download data, run the pipeline, compile the paper, run both verifiers
```

Or step by step:

```bash
make data       # data/raw/btc.csv from Coin Metrics
make results    # Python pipeline: estimates, scenarios, Monte Carlo, tables, figures, CSV files
make workbook   # Excel workbook (live formulas, recalculated by Excel on opening)
make verify     # expect "123 checks passed, 0 failed" and "181/181 figures match"
make paper      # paper/main.pdf (latexmk)
make arxiv      # dist/arxiv-source.tar.gz, compiles with pdflatex alone
```

Every number the paper quotes from the model or the estimates is written by the code into
`paper/tables/` (tables and LaTeX macros); none is typed by hand. A clean rebuild from the raw
data reproduces the committed tables, results, CSV files, figures and paper exactly. The workbook formulas match the Python model to
within 1e-14 (relative).

## The model in brief

- Miner revenue: R = N (s + f) P, with N blocks per year, subsidy s, fees per block f, price P.
- Full cost of the marginal entrant per TH/s and year: c = e · 8.76 · u · p / 1000 · (1 + o) + k · CRF.
- Free-entry equilibrium: H* = θ R / c. Hashrate closes a share κ of its gap to H* each year,
  minus sites converted to AI, of which a share ρ is relocated.
- AI acts through two channels: the removal of sites (a transitory shock if sites are
  replaceable) and a higher power price for the marginal miner (a lasting effect).
- The attack metric is a replacement-cost benchmark calibrated on the Cambridge Centre for
  Alternative Finance (USD 24.58 billion on 4 October 2026), not the price of an actual attack.

## Data provenance

- **Coin Metrics Community Network Data** (`btc.csv`), daily, January 2014 to April 2026, used
  for the estimates in section 4. Downloaded by `src/download_data.py`; it remains under Coin
  Metrics' licence and is not included here.
- **Observed indicators** in `data/observed/` were collected between 24 and 28 November 2026 from
  company filings and results, the Cambridge Centre for Alternative Finance, Hashrate Index and
  other sources; each row carries its source URL. Contract values are company announcements,
  not recognised revenue.

See [`data/README.md`](data/README.md) for each file.

## Main limitations

- One representative marginal miner; no country-level supply curve.
- Hashrate at the end of 2026 is above the equilibrium implied at USD 60,000, so every path starts
  with a decline.
- Pool strategy and block-template production are not modelled; geography follows simple
  allocation rules, tested in the paper.

## Citation

See [`CITATION.cff`](CITATION.cff). Suggested form:

> Cyphertux (2026). *Powered Land and Proof-of-Work: AI Compute Demand, Miner Migration, and
> Bitcoin's Security Budget, 2027–2035.* Version 1.0.0.
> https://github.com/cyphertux/powered-land-proof-of-work

## Licence

Code (`src/`, `Makefile`): MIT, see [`LICENSE`](LICENSE).
Paper, report, figures, tables, workbook and the data compiled for this study: CC BY 4.0, see
[`LICENSE-CONTENT`](LICENSE-CONTENT). Third-party data keep their own licences.
