"""Empirical section: long-run relation and error-correction speed between hashrate and miner revenue.

Data: Coin Metrics Community Network Data (github.com/coinmetrics/data, csv/btc.csv), daily, 2014-01 to 2026-04.
Outputs: results/empirics.json and results/monthly_series.csv.
"""
import json
import warnings
warnings.filterwarnings("ignore", category=FutureWarning)
from pathlib import Path
import numpy as np, pandas as pd
import statsmodels.api as sm
from statsmodels.tsa.stattools import coint, adfuller

from paths import RAW, RESULTS

df = pd.read_csv(RAW / 'btc.csv',
                 usecols=['time', 'HashRate', 'IssTotUSD', 'FeeTotNtv', 'PriceUSD', 'CapMrktCurUSD'], parse_dates=['time'])
df = df.dropna(subset=['HashRate', 'PriceUSD', 'IssTotUSD', 'FeeTotNtv'])
df['fee_usd'] = df.FeeTotNtv * df.PriceUSD
df['rev_usd'] = df.IssTotUSD + df.fee_usd
df = df[(df.time >= '2014-01-01') & (df.time < '2026-05-01')].set_index('time')

m = pd.DataFrame({
    'H_EH': df.HashRate.resample('MS').mean() / 1e6,          # TH/s -> EH/s
    'rev_usd_day': df.rev_usd.resample('MS').mean(),
    'fee_share': df.fee_usd.resample('MS').sum() / df.rev_usd.resample('MS').sum(),
    'mcap': df.CapMrktCurUSD.resample('MS').mean(),
    'price': df.PriceUSD.resample('MS').mean(),
})
m['rev_mcap_annual'] = m.rev_usd_day * 365 / m.mcap
m['lnH'] = np.log(m.H_EH)
m['lnR'] = np.log(m.rev_usd_day)
m['trend'] = np.arange(len(m)) / 12.0                  # years
m.to_csv(RESULTS / 'monthly_series.csv')

# 1. Unit-root checks (ADF with constant and trend)
adf = {v: adfuller(m[v], regression='ct', autolag='AIC')[1] for v in ('lnH', 'lnR')}
adf_d = {v: adfuller(m[v].diff().dropna(), regression='c', autolag='AIC')[1] for v in ('lnH', 'lnR')}

# 2. Long-run relation: lnH = a + b lnR + g t  (Engle-Granger, MacKinnon p-values)
X = sm.add_constant(m[['lnR', 'trend']])
lr = sm.OLS(m.lnH, X).fit(cov_type='HAC', cov_kwds={'maxlags': 12})
eg_stat, eg_p, _ = coint(m.lnH, m[['lnR']], trend='ct', autolag='aic')
m['ecm'] = lr.resid

# 3. Error-correction model, monthly
china = ((m.index >= '2021-06-01') & (m.index <= '2021-08-01')).astype(float)
d = pd.DataFrame({'dlnH': m.lnH.diff(), 'ecm_l1': m.ecm.shift(1),
                  'dlnH_l1': m.lnH.diff().shift(1), 'dlnH_l2': m.lnH.diff().shift(2),
                  'dlnR_l1': m.lnR.diff().shift(1), 'dlnR_l2': m.lnR.diff().shift(2),
                  'china_ban': china}, index=m.index).dropna()
ecm = sm.OLS(d.dlnH, sm.add_constant(d.drop(columns='dlnH'))).fit(cov_type='HAC', cov_kwds={'maxlags': 6})
k_m = -ecm.params['ecm_l1']; se = ecm.bse['ecm_l1']
k_a = 1 - (1 - k_m) ** 12
k_a_lo = 1 - (1 - (k_m - 1.96 * se)) ** 12
k_a_hi = 1 - (1 - (k_m + 1.96 * se)) ** 12

# Sub-sample robustness: 2018-2026
d2 = d[d.index >= '2018-01-01']
ecm2 = sm.OLS(d2.dlnH, sm.add_constant(d2.drop(columns='dlnH'))).fit(cov_type='HAC', cov_kwds={'maxlags': 6})
k_m2 = -ecm2.params['ecm_l1']

out = dict(sample=[str(m.index.min().date()), str(m.index.max().date())], n_months=int(len(m)),
           adf_levels_p=adf, adf_diff_p=adf_d,
           lr_b=float(lr.params['lnR']), lr_b_se=float(lr.bse['lnR']), lr_g=float(lr.params['trend']),
           lr_g_se=float(lr.bse['trend']), lr_r2=float(lr.rsquared),
           eg_stat=float(eg_stat), eg_p=float(eg_p),
           ecm_kappa_m=float(k_m), ecm_kappa_m_se=float(se), ecm_kappa_m_t=float(k_m / se), ecm_n=int(ecm.nobs),
           ecm_r2=float(ecm.rsquared), kappa_annual=float(k_a), kappa_annual_ci=[float(k_a_lo), float(k_a_hi)],
           ecm_china=float(ecm.params['china_ban']), ecm_china_se=float(ecm.bse['china_ban']),
           ecm_dlnR_l1=float(ecm.params['dlnR_l1']), ecm_dlnR_l1_se=float(ecm.bse['dlnR_l1']),
           kappa_m_2018=float(k_m2), kappa_m_2018_se=float(ecm2.bse['ecm_l1']), kappa_annual_2018=float(1 - (1 - k_m2) ** 12),
           fee_share_mean=float(m.fee_share.mean()), fee_share_max=float(m.fee_share.max()),
           fee_share_max_month=str(m.fee_share.idxmax().date()),
           fee_share_months_above_5pct=int((m.fee_share > 0.05).sum()),
           rev_mcap_first=float(m.rev_mcap_annual.iloc[0]), rev_mcap_last=float(m.rev_mcap_annual.iloc[-1]),
           H_last=float(m.H_EH.iloc[-1]), rev_last=float(m.rev_usd_day.iloc[-1]))
# 4. Theory-consistent ECM: long-run elasticity restricted to one (H* proportional to R / c, ln c trending)
m['x'] = m.lnR - m.lnH
m['t2'] = m.trend ** 2
def restricted(quad=False, start=None):
    dd = pd.DataFrame({'dlnH': m.lnH.diff(), 'x_l1': m.x.shift(1), 't': m.trend, 't2': m.t2,
                       'dlnH_l1': m.lnH.diff().shift(1), 'dlnH_l2': m.lnH.diff().shift(2),
                       'dlnR_l1': m.lnR.diff().shift(1), 'china_ban': china}).dropna()
    if start: dd = dd[dd.index >= start]
    cols = ['x_l1', 't', 'dlnH_l1', 'dlnH_l2', 'dlnR_l1', 'china_ban'] + (['t2'] if quad else [])
    r = sm.OLS(dd.dlnH, sm.add_constant(dd[cols])).fit(cov_type='HAC', cov_kwds={'maxlags': 6})
    k, se = float(r.params['x_l1']), float(r.bse['x_l1'])
    return dict(spec=('quadratic' if quad else 'linear') + ' trend, ' + (start[:4] + '--2026' if start else '2014--2026'),
                kappa_m=k, se=se, t=k / se, n=int(r.nobs), r2=float(r.rsquared),
                kappa_a=1 - (1 - k) ** 12, lo=1 - (1 - (k - 1.96 * se)) ** 12, hi=1 - (1 - (k + 1.96 * se)) ** 12,
                dlnR_l1=float(r.params['dlnR_l1']), dlnH_l1=float(r.params['dlnH_l1']))
out['restricted'] = [restricted(False), restricted(True), restricted(False, '2016-01-01'), restricted(False, '2018-01-01')]
out['adf_x_ct_p'] = float(adfuller(m.x, regression='ct', autolag='AIC')[1])
json.dump(out, open(RESULTS / 'empirics.json', 'w'), indent=1)
print(json.dumps(out['restricted'], indent=1))
print(lr.summary().tables[1]); print(ecm.summary().tables[1])
