"""Robustness of the adjustment speed of hashrate (section 4) and of the main result to it.

1. ARDL bounds test for a long-run relation between ln H and ln R (Pesaran, Shin and Smith 2001),
   with and without break dummies (halvings, 2021 Chinese ban).
2. Theory-restricted error-correction model with alternative cost frontiers: linear trend,
   trend with slope breaks at each halving, natural cubic splines, and samples without 2021.
3. Unrestricted error-correction model with the same frontiers.
4. Event study: the 2021 Chinese ban as a natural experiment of sudden site removal.
5. Sensitivity of the AI effect to the adjustment speed.
Writes results/robustness.json.
"""
import json, warnings
warnings.filterwarnings('ignore')
from pathlib import Path
import numpy as np, pandas as pd
import statsmodels.api as sm
from statsmodels.tsa.ardl import UECM, ardl_select_order
from patsy import dmatrix

from paths import RESULTS, TABLES
m = pd.read_csv(RESULTS / 'monthly_series.csv', index_col=0, parse_dates=True)
m['x'] = m.lnR - m.lnH
m.index.freq = 'MS'
HALVINGS = ['2016-07-01', '2020-05-01', '2024-04-01']
china = pd.Series(((m.index >= '2021-06-01') & (m.index <= '2021-08-01')).astype(float), index=m.index)
out = {}

def annual(k):
    return 1 - (1 - k) ** 12

# ---------- 1. ARDL bounds test ----------
def bounds(extra=None, label=''):
    exog = m[['lnR']]
    fixed = None
    if extra is not None:
        fixed = extra
    sel = ardl_select_order(m.lnH, 6, exog, 6, trend='ct', ic='aic', fixed=fixed)
    p, q = sel.model.ardl_order[0], sel.model.ardl_order[1]
    p, q = max(p, 1), max(q, 1)
    u = UECM(m.lnH, p, exog, q, trend='ct', fixed=fixed).fit(cov_type='HAC', cov_kwds={'maxlags': 6})
    bt = u.bounds_test(case=5)
    cv = bt.critical_values
    speed = -float(u.params['lnH.L1'])
    lr_el = -float(u.params['lnR.L1']) / float(u.params['lnH.L1'])
    return dict(label=label, p=int(p), q=int(q), F=float(bt.statistic), F_p_upper=float(bt.pvalue['upper']),
                F_p_lower=float(bt.pvalue['lower']), crit=str(cv),
                speed_m=speed, speed_se=float(u.bse['lnH.L1']), speed_a=annual(speed), lr_elasticity=lr_el)

steps = pd.DataFrame({f'after_{h[:4]}': (m.index >= h).astype(float) for h in HALVINGS}, index=m.index)
dums = steps.copy(); dums['china'] = china
out['bounds'] = [bounds(None, 'no breaks'), bounds(dums, 'halving steps + China ban')]

# ---------- 2. restricted ECM with alternative frontiers ----------
def frontier(kind):
    t = m.trend.values
    if kind == 'linear':
        return pd.DataFrame({'t': t}, index=m.index)
    if kind == 'halving slopes':
        f = pd.DataFrame({'t': t}, index=m.index)
        for h in HALVINGS:
            th = m.trend[m.index >= h].iloc[0]
            f[f'slope_{h[:4]}'] = np.maximum(t - th, 0)
        return f
    if kind.startswith('spline'):
        df_ = int(kind.split()[1])
        X = dmatrix(f'cr(t, df={df_}) - 1', {'t': t}, return_type='dataframe')
        X.index = m.index
        X.columns = [f's{i}' for i in range(X.shape[1])]
        return X.iloc[:, 1:]   # drop one column (constant is added separately)
    raise ValueError(kind)

def restricted(kind, drop_2021=False, start=None, unrestricted=False):
    F = frontier(kind)
    base = pd.DataFrame({'dlnH': m.lnH.diff(), 'x_l1': m.x.shift(1), 'lnR_l1': m.lnR.shift(1), 'lnH_l1': m.lnH.shift(1),
                         'dlnH_l1': m.lnH.diff().shift(1), 'dlnH_l2': m.lnH.diff().shift(2),
                         'dlnR_l1': m.lnR.diff().shift(1), 'china': china}, index=m.index)
    d = pd.concat([base, F], axis=1).dropna()
    if start:
        d = d[d.index >= start]
    if drop_2021:
        d = d[(d.index < '2021-05-01') | (d.index > '2021-12-01')]
    lev = ['lnH_l1', 'lnR_l1'] if unrestricted else ['x_l1']
    cols = lev + ['dlnH_l1', 'dlnH_l2', 'dlnR_l1'] + ([] if drop_2021 else ['china']) + list(F.columns)
    r = sm.OLS(d.dlnH, sm.add_constant(d[cols])).fit(cov_type='HAC', cov_kwds={'maxlags': 6})
    if unrestricted:
        k, se = -float(r.params['lnH_l1']), float(r.bse['lnH_l1'])
        el = float(r.params['lnR_l1']) / k
    else:
        k, se = float(r.params['x_l1']), float(r.bse['x_l1'])
        el = 1.0
    return dict(frontier=kind, drop_2021=drop_2021, start=start, unrestricted=unrestricted, n=int(r.nobs),
                kappa_m=k, se=se, t=k / se, kappa_a=annual(k), lo=annual(k - 1.96 * se), hi=annual(k + 1.96 * se),
                lr_elasticity=el)

specs = []
for kind in ('linear', 'halving slopes', 'spline 5', 'spline 7'):
    specs.append(restricted(kind))
specs.append(restricted('linear', drop_2021=True))
specs.append(restricted('halving slopes', drop_2021=True))
out['restricted_frontiers'] = specs
out['unrestricted_frontiers'] = [restricted(k, unrestricted=True) for k in ('linear', 'halving slopes', 'spline 5', 'spline 7')]

# rolling six-year windows, linear frontier
roll = []
for start in pd.date_range('2014-01-01', '2020-05-01', freq='12MS'):
    end = start + pd.DateOffset(years=6)
    sub = m[(m.index >= start) & (m.index < end)]
    d = pd.DataFrame({'dlnH': sub.lnH.diff(), 'x_l1': sub.x.shift(1), 't': sub.trend,
                      'dlnH_l1': sub.lnH.diff().shift(1), 'dlnH_l2': sub.lnH.diff().shift(2),
                      'dlnR_l1': sub.lnR.diff().shift(1), 'china': china[sub.index]}).dropna()
    cols = ['x_l1', 't', 'dlnH_l1', 'dlnH_l2', 'dlnR_l1'] + (['china'] if d.china.sum() > 0 else [])
    r = sm.OLS(d.dlnH, sm.add_constant(d[cols])).fit(cov_type='HAC', cov_kwds={'maxlags': 6})
    k = float(r.params['x_l1'])
    roll.append(dict(start=str(start.date())[:7], end=str((end - pd.DateOffset(months=1)).date())[:7], kappa_a=annual(k),
                     t=k / float(r.bse['x_l1'])))
out['rolling'] = roll

# ---------- 4. event study: 2021 Chinese ban ----------
H = m.H_EH
pre = H['2021-05-01']; trough_month = H['2021-05-01':'2021-12-01'].idxmin(); trough = H[trough_month]
drop = pre - trough
rec = H[H.index > trough_month]
half = rec[rec >= trough + drop / 2].index.min()
full = rec[rec >= pre].index.min()
months_half = (half.year - trough_month.year) * 12 + half.month - trough_month.month
months_full = (full.year - trough_month.year) * 12 + full.month - trough_month.month
out['china_event'] = dict(pre_month='2021-05', pre_EH=float(pre), trough_month=str(trough_month.date())[:7], trough_EH=float(trough),
                          drop_pct=float(drop / pre), half_recovery_month=str(half.date())[:7], months_to_half=int(months_half),
                          full_recovery_month=str(full.date())[:7], months_to_full=int(months_full),
                          implied_monthly_closure=float(1 - 0.5 ** (1 / months_half)),
                          implied_annual_closure=float(annual(1 - 0.5 ** (1 / months_half))))

# ---------- 5. sensitivity of the AI effect to kappa ----------
from model import run, SCEN
import copy
def no_ai(sc):
    s = copy.deepcopy(sc); s['conv'] = [0] * 10; s['prem'] = [0] * 10; s['pgrowth'] = 0.015
    return s
def g(rows, y, k):
    return [r for r in rows if r['year'] == y][0][k]
kap = []
for kv in (0.10, 0.21, 0.38, 0.54, 0.80):
    row = dict(kappa=kv)
    for k, b in (('B', 'B'), ('C', 'B'), ('D', 'D')):
        for y in (2029, 2033, 2035):
            row[f'{k}{y}'] = g(run(SCEN[k], kappa=kv), y, 'H') / g(run(no_ai(SCEN[b]), kappa=kv), y, 'H') - 1
    kap.append(row)
out['kappa_sensitivity'] = kap

json.dump(out, open(RESULTS / 'robustness.json', 'w'), indent=1)
print(json.dumps({k: v for k, v in out.items() if k != 'rolling'}, indent=1))
print('rolling', [(r['start'], round(r['kappa_a'], 2), round(r['t'], 1)) for r in roll])

# ---------- 6. diagnostics (review round 2) ----------
from statsmodels.stats.diagnostic import acorr_breusch_godfrey, acorr_ljungbox, breaks_cusumolsresid
from statsmodels.stats.stattools import jarque_bera
dd = pd.DataFrame({'dlnH': m.lnH.diff(), 'x_l1': m.x.shift(1), 't': m.trend, 'dlnH_l1': m.lnH.diff().shift(1),
                   'dlnH_l2': m.lnH.diff().shift(2), 'dlnR_l1': m.lnR.diff().shift(1), 'china': china}).dropna()
Xd = sm.add_constant(dd.drop(columns='dlnH'))
ols = sm.OLS(dd.dlnH, Xd).fit()
diag = dict(bg12_p=float(acorr_breusch_godfrey(ols, nlags=12)[1]), lb12_p=float(acorr_ljungbox(ols.resid, lags=[12]).iloc[0, 1]),
            cusum_p=float(breaks_cusumolsresid(ols.resid, ddof=Xd.shape[1])[1]), jb_p=float(jarque_bera(ols.resid)[1]))
brk = []
for b, lab in (('2016-07-01', 'July 2016 halving'), ('2020-05-01', 'May 2020 halving'), ('2024-04-01', 'April 2024 halving')):
    post = (dd.index >= b).astype(float); d3 = dd.copy(); d3['x_post'] = d3.x_l1 * post; d3['post'] = post
    o3 = sm.OLS(d3.dlnH, sm.add_constant(d3.drop(columns='dlnH'))).fit(cov_type='HAC', cov_kwds={'maxlags': 6})
    brk.append(dict(label=lab, pre=annual(float(o3.params['x_l1'])), post=annual(float(o3.params['x_l1'] + o3.params['x_post'])),
                    p=float(o3.pvalues['x_post'])))
diag['breaks'] = brk
grid_l = []
for p_ in range(1, 5):
    for q_ in range(1, 5):
        u_ = UECM(m.lnH, p_, m[['lnR']], q_, trend='ct').fit(cov_type='HAC', cov_kwds={'maxlags': 6})
        bt_ = u_.bounds_test(case=5)
        grid_l.append(dict(p=p_, q=q_, F=float(bt_.statistic), speed_a=annual(-float(u_.params['lnH.L1'])),
                           el=-float(u_.params['lnR.L1']) / float(u_.params['lnH.L1']),
                           lb12_p=float(acorr_ljungbox(u_.resid, lags=[12]).iloc[0, 1]),
                           lo5=float(bt_.critical_values.loc[95.0, 'lower']), up5=float(bt_.critical_values.loc[95.0, 'upper'])))
diag['lag_grid'] = grid_l
diag['aic_order'] = list(ardl_select_order(m.lnH, 6, m[['lnR']], 6, trend='ct', ic='aic').model.ardl_order)
diag['bic_order'] = list(ardl_select_order(m.lnH, 6, m[['lnR']], 6, trend='ct', ic='bic').model.ardl_order)
u22 = UECM(m.lnH, 2, m[['lnR']], 2, trend='ct').fit(cov_type='HAC', cov_kwds={'maxlags': 6})
bh, br = float(u22.params['lnH.L1']), float(u22.params['lnR.L1'])
gv = np.array([br / bh ** 2, -1 / bh]); V = u22.cov_params().loc[['lnH.L1', 'lnR.L1'], ['lnH.L1', 'lnR.L1']].values
el_se = float(np.sqrt(gv @ V @ gv))
diag['el22'] = -br / bh; diag['el22_lo'] = -br / bh - 1.96 * el_se; diag['el22_hi'] = -br / bh + 1.96 * el_se
diag['ardl22_lb12_p'] = float(acorr_ljungbox(u22.resid, lags=[12]).iloc[0, 1]); diag['ardl22_jb_p'] = float(jarque_bera(u22.resid)[1])
out['diagnostics'] = diag
json.dump(out, open(RESULTS / 'robustness.json', 'w'), indent=1)

# ---------- LaTeX outputs ----------
EMP = json.load(open(RESULTS / 'empirics.json'))
TAB = TABLES
def ci(k, se):
    return annual(k - 1.96 * se), annual(k + 1.96 * se)
rows = []
rf = {(r['frontier'], r['drop_2021']): r for r in out['restricted_frontiers']}
uf = {r['frontier']: r for r in out['unrestricted_frontiers']}
def add(label, k_a, lo, hi, el, n, note=''):
    rows.append((label, k_a, lo, hi, el, n, note))
for key, lab in ((('linear', False), 'Linear trend (baseline)'), (('halving slopes', False), 'Trend with slope breaks at halvings'),
                 (('spline 5', False), 'Cubic spline, 5 degrees of freedom'), (('spline 7', False), 'Cubic spline, 7 degrees of freedom'),
                 (('linear', True), 'Linear trend, May--Dec 2021 excluded')):
    r = rf[key]; add(lab, r['kappa_a'], r['lo'], r['hi'], None, r['n'])
u = uf['linear']; add('Unrestricted, one step, linear trend', u['kappa_a'], u['lo'], u['hi'], u['lr_elasticity'], u['n'])
for b in out['bounds']:
    lo, hi = ci(b['speed_m'], b['speed_se'])
    add(f"ARDL({b['p']},{b['q']}), {'no break dummies' if b['label'] == 'no breaks' else 'halving steps and 2021 dummy'}",
        b['speed_a'], lo, hi, b['lr_elasticity'], 145 if b['label'] == 'no breaks' else 145, f"$F={b['F']:.2f}$")
lo, hi = EMP['kappa_annual_ci']
add('Two-step Engle--Granger', EMP['kappa_annual'], lo, hi, EMP['lr_b'], EMP['ecm_n'])
with open(TAB / 'robust.tex', 'w') as f:
    for i, (lab, k, lo, hi, el, n, note) in enumerate(rows):
        if i == 0:
            f.write('\\multicolumn{5}{l}{\\textit{Unit elasticity imposed (\\cref{eq:ecm}), alternative cost frontiers}} \\\\\n')
        if i == 5:
            f.write('\\addlinespace\n\\multicolumn{5}{l}{\\textit{Long-run elasticity estimated, linear trend}} \\\\\n')
        els = 'imposed' if el is None else f'{el:.2f}'
        f.write((f"{lab} & {k:.2f} & [{lo:.2f}, {hi:.2f}] & {els} & {note} \\\\\n").replace("[-", "[$-$"))
M = {}
b0, b1 = out['bounds']
M['bdF'] = f"{b0['F']:.2f}"; M['bdUpperNineNineNine'] = '9.57' if abs(float(b0['crit'].split('99.9')[1].split()[1]) - 9.565425) < 1e-3 else 'X'
M['bdUpperNineNineNine'] = f"{float(b0['crit'].split('99.9')[1].split()[1]):.2f}"
M['bdEl'] = f"{b0['lr_elasticity']:.2f}"; M['bdSpeed'] = f"{b0['speed_a']:.2f}"
M['bdFb'] = f"{b1['F']:.2f}"; M['bdElb'] = f"{b1['lr_elasticity']:.2f}"; M['bdSpeedb'] = f"{b1['speed_a']:.2f}"
M['uEl'] = f"{u['lr_elasticity']:.2f}"; M['uKappa'] = f"{u['kappa_a']:.2f}"
fl = [rf[(k, False)]['kappa_a'] for k in ('halving slopes', 'spline 5', 'spline 7')]
M['flexLo'] = f"{min(fl):.2f}"; M['flexHi'] = f"{max(fl):.2f}"
M['noTwentyOne'] = f"{rf[('linear', True)]['kappa_a']:.2f}"
ufl = [uf[k]['lr_elasticity'] for k in ('halving slopes', 'spline 5', 'spline 7')]
M['uflexElLo'] = f"{min(ufl):.2f}"; M['uflexElHi'] = f"{max(ufl):.2f}"
rl = out['rolling']
M['rollFirst'] = f"{rl[0]['kappa_a']:.2f}"; M['rollLast'] = f"{rl[-1]['kappa_a']:.2f}"; M['rollLastT'] = f"{rl[-1]['t']:.1f}"
M['rollPenult'] = f"{rl[-2]['kappa_a']:.2f}"; M['rollPenultT'] = f"{rl[-2]['t']:.1f}"
M['rollLastStart'] = rl[-1]['start'][:4]; M['rollFirstStart'] = rl[0]['start'][:4]
ce = out['china_event']
M['chinaDrop'] = f"{ce['drop_pct'] * 100:.0f}"; M['chinaHalf'] = str(ce['months_to_half']); M['chinaFull'] = str(ce['months_to_full'])
M['chinaPre'] = f"{ce['pre_EH']:.0f}"; M['chinaTrough'] = f"{ce['trough_EH']:.0f}"
ks = {r['kappa']: r for r in out['kappa_sensitivity']}
M['kSensLo'] = f"{-max(r['C2033'] for r in out['kappa_sensitivity']) * 100:.1f}"
M['kSensHi'] = f"{-min(r['C2033'] for r in out['kappa_sensitivity']) * 100:.1f}"
M['kSensTwoOne'] = f"{-ks[0.21]['C2033'] * 100:.1f}"; M['kSensOneZero'] = f"{-ks[0.10]['C2033'] * 100:.1f}"
M['kSensEightZero'] = f"{-ks[0.80]['C2033'] * 100:.1f}"
dg = out['diagnostics']
M['bgP'] = f"{dg['bg12_p']:.2f}"; M['lbP'] = f"{dg['lb12_p']:.2f}"; M['cusumP'] = f"{dg['cusum_p']:.2f}"
M['ardlLbP'] = f"{dg['ardl22_lb12_p']:.2f}"
M['elLo'] = f"{dg['el22_lo']:.2f}"; M['elHi'] = f"{dg['el22_hi']:.2f}"
ok_orders = [r for r in dg['lag_grid'] if r['p'] >= 2]
M['gridSpeedLo'] = f"{min(r['speed_a'] for r in ok_orders):.2f}"; M['gridSpeedHi'] = f"{max(r['speed_a'] for r in ok_orders):.2f}"
M['gridElLo'] = f"{min(r['el'] for r in ok_orders):.2f}"; M['gridElHi'] = f"{max(r['el'] for r in ok_orders):.2f}"
M['gridFLo'] = f"{min(r['F'] for r in ok_orders):.2f}"; M['gridFHi'] = f"{max(r['F'] for r in ok_orders):.2f}"
M['upFive'] = f"{dg['lag_grid'][0]['up5']:.2f}"; M['loFive'] = f"{dg['lag_grid'][0]['lo5']:.2f}"
M['nRejFive'] = str(sum(r['F'] > r['up5'] for r in ok_orders)); M['nOrders'] = str(len(ok_orders))
M['nInconclusive'] = str(sum(r['lo5'] < r['F'] <= r['up5'] for r in ok_orders))
M['pOneLbMax'] = f"{max(r['lb12_p'] for r in dg['lag_grid'] if r['p'] == 1):.3f}"
M['aicOrder'] = f"({dg['aic_order'][0]},{dg['aic_order'][1]})"; M['bicOrder'] = f"({dg['bic_order'][0]},{dg['bic_order'][1]})"
for i, b in enumerate(dg['breaks']):
    tag = ['One', 'Two', 'Three'][i]
    M[f'brk{tag}Pre'] = f"{b['pre']:.2f}"; M[f'brk{tag}Post'] = f"{b['post']:.2f}"; M[f'brk{tag}P'] = f"{b['p']:.2f}"
with open(TAB / 'diag_lags.tex', 'w') as f:
    for r in dg['lag_grid']:
        f.write(f"({r['p']},{r['q']}) & {r['F']:.2f} & {r['speed_a']:.2f} & {r['el']:.2f} & {r['lb12_p']:.2f} \\\\\n")
with open(TAB / 'macros_rob.tex', 'w') as f:
    f.write('% Auto-generated by src/robustness.py -- do not edit by hand\n')
    for k, v in M.items():
        f.write(f'\\newcommand{{\\{k}}}{{{v}}}\n')
