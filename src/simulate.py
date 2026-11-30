"""Scenario simulations, counterfactuals, sensitivity, stress tests and Monte Carlo.

Writes results/sim.json, LaTeX tables in paper/tables and number macros in paper/tables/macros.tex,
so that every number quoted in the paper is produced by this script.
"""
import copy, json
from pathlib import Path
import numpy as np
from model import *

from paths import TABLES as TAB, RESULTS as RES
EMP = json.load(open(RES / 'empirics.json'))
K_LO, K_HI = round(EMP['restricted'][0]['lo'], 2), round(EMP['restricted'][0]['hi'], 2)   # rounded as reported (95% CI)

def g(rows, y, k):
    return [r for r in rows if r['year'] == y][0][k]

def no_ai(sc):
    s = copy.deepcopy(sc); s['conv'] = [0] * 10; s['prem'] = [0] * 10; s['pgrowth'] = 0.015
    return s

def scaled(sc, price=1.0, fee=1.0, prem=1.0):
    s = copy.deepcopy(sc)
    s['price'] = [p * (price ** (i / 9)) for i, p in enumerate(s['price'])]
    s['fee'] = [f * fee for f in s['fee']]
    s['prem'] = [x * prem for x in s['prem']]
    return s

res = {k: run(v) for k, v in SCEN.items()}
cf = {k + '0': run(no_ai(SCEN[k])) for k in 'ABD'}
base = {'A': 'A0', 'B': 'B0', 'C': 'B0', 'D': 'D0'}
src = lambda k: res[k] if k in res else cf[k]
effect = {k: {y: g(res[k], y, 'H') / g(cf[base[k]], y, 'H') - 1 for y in YEARS} for k in 'ABCD'}
effect_never = {k: g(run(SCEN[k], lam=1.0), 2033, 'H') / g(cf[base[k]], 2033, 'H') - 1 for k in 'ABCD'}

# Tornado on scenario C, hashrate 2035
bC = g(res['C'], 2035, 'H')
torn = [
    ('BTC price in 2035 ($-30\\%$ / $+30\\%$)', g(run(scaled(SCEN['C'], price=0.7)), 2035, 'H'), g(run(scaled(SCEN['C'], price=1.3)), 2035, 'H')),
    ('ASIC efficiency gain per year (3\\% / 9\\%)', g(run(SCEN['C'], e_improve=0.03), 2035, 'H'), g(run(SCEN['C'], e_improve=0.09), 2035, 'H')),
    ('Fees per block ($\\times 0$ / $\\times 4$)', g(run(scaled(SCEN['C'], fee=0.0)), 2035, 'H'), g(run(scaled(SCEN['C'], fee=4.0)), 2035, 'H')),
    ('Marginal power price 2026 (55 / 35 USD/MWh)', g(run(SCEN['C'], p0=55), 2035, 'H'), g(run(SCEN['C'], p0=35), 2035, 'H')),
    ('AI power premium ($\\times 2$ / 0)', g(run(scaled(SCEN['C'], prem=2.0)), 2035, 'H'), g(run(scaled(SCEN['C'], prem=0.0)), 2035, 'H')),
    ('Cost share $\\theta$ (0.85 / 0.95)', g(run(SCEN['C'], theta=0.85), 2035, 'H'), g(run(SCEN['C'], theta=0.95), 2035, 'H')),
    (f'Adjustment speed $\\kappa$ ({K_LO:.2f} / {K_HI:.2f})', g(run(SCEN['C'], kappa=K_LO), 2035, 'H'), g(run(SCEN['C'], kappa=K_HI), 2035, 'H')),
    ('Relocation share $\\rho$ (0.25 / 0.75)', g(run(SCEN['C'], rho=0.25), 2035, 'H'), g(run(SCEN['C'], rho=0.75), 2035, 'H')),
    ('Converted volume ($\\times 1.5$ / $\\times 0.5$)', g(run(SCEN['C'], conv_mult=1.5), 2035, 'H'), g(run(SCEN['C'], conv_mult=0.5), 2035, 'H')),
]
torn.sort(key=lambda t: -abs(t[2] - t[1]))
AI_ROWS = ('AI power premium', 'Converted volume')

# Stress tests (variants of C)
s1 = copy.deepcopy(SCEN['C']); s1['price'] = [p * (0.5 if y >= 2028 else 1) for p, y in zip(s1['price'], YEARS)]
s2 = copy.deepcopy(SCEN['C']); s2['fee'] = [f if y < 2030 else 0.25 for f, y in zip(s2['fee'], YEARS)]
s3 = copy.deepcopy(SCEN['C']); s3['conv'] = [0, 40, 50, -30, -30, -30, 0, 0, 0, 0]; s3['prem'] = [0, 2, 4, 2, 0, 0, 0, 0, 0, 0]; s3['pgrowth'] = 0.015
stress = {'S1': ('Price halved from the 2028 halving onward', run(s1)),
          'S2': ('Fees of 0.25 BTC per block from 2030', run(s2)),
          'S3': ('AI correction: 90 EH/s of sites return to mining in 2029--2031', run(s3)),
          'S4a': ('No relocation of converted hashrate ($\\rho=0$)', run(SCEN['C'], rho=0.0)),
          'S4b': ('Full relocation ($\\rho=1$)', run(SCEN['C'], rho=1.0))}

# Monte Carlo: joint parameter uncertainty, scenario C vs its no-AI counterfactual B0 (same draws)
rng = np.random.default_rng(20261130)
N = 5000
draws = dict(theta=rng.uniform(0.85, 0.95, N), kappa=rng.uniform(K_LO, K_HI, N), rho=rng.uniform(0.25, 0.75, N),
             e_improve=rng.uniform(0.03, 0.09, N), k_decline=rng.uniform(0.02, 0.08, N), p0=rng.uniform(35, 55, N),
             prem=rng.uniform(0.0, 2.0, N), conv=rng.uniform(0.5, 1.5, N))
Hc, Hb, eff33, eff35, atk_c33, atk_b33 = [], [], [], [], [], []
eff33n, eff35n = [], []   # same draws, converted sites never replaceable (lambda = 1)
for i in range(N):
    kw = dict(theta=draws['theta'][i], kappa=draws['kappa'][i], rho=draws['rho'][i], e_improve=draws['e_improve'][i],
              k_decline=draws['k_decline'][i], p0=draws['p0'][i])
    rc = run(scaled(SCEN['C'], prem=draws['prem'][i]), conv_mult=draws['conv'][i], **kw)
    rb = run(no_ai(SCEN['B']), **kw)
    Hc.append([r['H'] for r in rc]); Hb.append([r['H'] for r in rb])
    eff33.append(g(rc, 2033, 'H') / g(rb, 2033, 'H') - 1); eff35.append(g(rc, 2035, 'H') / g(rb, 2035, 'H') - 1)
    atk_c33.append(g(rc, 2033, 'attack_capex')); atk_b33.append(g(rb, 2033, 'attack_capex'))
    rn = run(scaled(SCEN['C'], prem=draws['prem'][i]), conv_mult=draws['conv'][i], lam=1.0, **kw)
    eff33n.append(g(rn, 2033, 'H') / g(rb, 2033, 'H') - 1); eff35n.append(g(rn, 2035, 'H') / g(rb, 2035, 'H') - 1)
Hc, Hb, eff33, eff35 = map(np.array, (Hc, Hb, eff33, eff35))
q = lambda a, p: float(np.percentile(a, p))
mc = dict(N=N, Hc_q=[[q(Hc[:, j], p) for p in (5, 50, 95)] for j in range(10)],
          Hb_q=[[q(Hb[:, j], p) for p in (5, 50, 95)] for j in range(10)],
          eff33_q=[q(eff33, p) for p in (5, 50, 95)], eff35_q=[q(eff35, p) for p in (5, 50, 95)],
          p_eff33_below_m10=float((eff33 < -0.10).mean()), p_eff33_below_m25=float((eff33 < -0.25).mean()),
          p_eff35_above_0=float((eff35 > 0).mean()), eff35_hist=eff35.tolist(),
          eff33n_q=[q(np.array(eff33n), p) for p in (5, 50, 95)], eff35n_q=[q(np.array(eff35n), p) for p in (5, 50, 95)])

# Steady-state rent vs AI margin (Proposition 3), 2026 values
c26 = g(res['C'], 2026, 'cost_th'); e26 = g(res['C'], 2026, 'eff')
cost_mw = c26 * 1e6 / e26
rent_mw = cost_mw * (1 - THETA) / THETA
vai = ai_net_per_mw()
lease_be = AI['capex_it'] * 1e6 * crf(AI['r'], AI['n']) / (12000 * (1 - AI['opex']))
lease_be_lo = 6e6 * crf(AI['r'], AI['n']) / (12000 * (1 - AI['opex'])); lease_be_hi = 12e6 * crf(AI['r'], AI['n']) / (12000 * (1 - AI['opex']))
lease_be_rlo = AI['capex_it'] * 1e6 * crf(0.08, AI['n']) / (12000 * (1 - AI['opex'])); lease_be_rhi = AI['capex_it'] * 1e6 * crf(0.12, AI['n']) / (12000 * (1 - AI['opex']))

# Per-MW economics (Table 7): mining at the observed hashprice of 29 USD/PH/day, AI lease at central parameters
HP_OBS = 29.0
mw_rev = HP_OBS * 365 * 1000 / E0
mw_cash = 8760 * UPTIME * 45.0 * (1 + OPEX_UPLIFT)
mw_capex = K0 * 1e6 / E0 * CRF_ASIC
ai_rev = AI['lease'] * 12000 * AI['it_ratio']; ai_cash = ai_rev * AI['opex']
ai_capex = AI['capex_it'] * 1e6 * AI['it_ratio'] * crf(AI['r'], AI['n'])
permw = [('Mining: 15 J/TH, hashprice 29 USD/PH/day, power 45 USD/MWh', mw_rev, mw_cash, mw_capex),
         ('AI lease: 140 USD/kW IT/month, 0.7 MW IT per MW', ai_rev, ai_cash, ai_capex)]

# Decomposition of the AI effect in scenario C (vs B0): conversions only, power price only, faster growth only
def variant(conv=True, prem=True, growth=True):
    s = copy.deepcopy(SCEN['C'])
    if not conv: s['conv'] = [0] * 10
    if not prem: s['prem'] = [0] * 10
    if not growth: s['pgrowth'] = 0.015
    return run(s)
dec = {}
for y in (2033, 2035):
    b = g(cf['B0'], y, 'H')
    dec[y] = dict(conv=g(variant(prem=False, growth=False), y, 'H') / b - 1,
                  power=g(variant(conv=False), y, 'H') / b - 1,
                  growth=g(variant(conv=False, prem=False), y, 'H') / b - 1)

# Threshold matrix 2027 (scenario C row)
c27 = [r for r in res['C'] if r['year'] == 2027][0]
thr = []
for lease in (100, 140, 180):
    row = []
    for capex in (6, 8, 12):
        p = dict(AI); p['lease'] = lease; p['capex_it'] = capex
        v = ai_net_per_mw(p)
        row.append((v + c27['cost_th'] * 1e6 / c27['eff']) / (365 * 1000 / c27['eff']))
    thr.append((lease, row))
hp_central = thr[1][1][1]
p_pre = hp_central * 1e6 / (144 * 3.145); p_post = hp_central * 1e6 / (144 * 1.5925)
hp_all = [r['hashprice'] for k in 'ABCD' for r in res[k]]
hpp_all = [r['hp_parity'] for k in 'ABCD' for r in res[k]]

json.dump(dict(res=res, cf=cf, effect=effect, torn=torn, bC=bC, mc={k: v for k, v in mc.items() if k != 'eff35_hist'},
               stress={k: v[1] for k, v in stress.items()}, thr=thr), open(RES / 'sim.json', 'w'), indent=1)
np.save(RES / 'mc_eff35.npy', eff35); np.save(RES / 'mc_eff33.npy', eff33)
np.save(RES / 'mc_Hc.npy', Hc); np.save(RES / 'mc_Hb.npy', Hb)

# ---------------- LaTeX number macros ----------------
def pct(x, d=0):
    return f"{x * 100:.{d}f}"
M = {}
def mac(name, val):
    M[name] = val
mac('kappaHat', f"{EMP['restricted'][0]['kappa_a']:.2f}")
mac('kappaLo', f"{K_LO:.2f}"); mac('kappaHi', f"{K_HI:.2f}")
mac('kappaMonthly', f"{EMP['restricted'][0]['kappa_m']:.3f}"); mac('kappaT', f"{EMP['restricted'][0]['t']:.2f}")
mac('kappaRobLo', f"{min(r['kappa_a'] for r in EMP['restricted']):.2f}"); mac('kappaRobHi', f"{max(r['kappa_a'] for r in EMP['restricted']):.2f}")
mac('nMonths', str(EMP['n_months'])); mac('egP', f"{EMP['eg_p']:.2f}"); mac('lrB', f"{EMP['lr_b']:.2f}"); mac('lrBse', f"{EMP['lr_b_se']:.2f}")
mac('adfXp', f"{EMP['adf_x_ct_p']:.3f}")
mac('kappaU', f"{EMP['kappa_annual']:.2f}"); mac('kappaUlo', f"{EMP['kappa_annual_ci'][0]:.2f}"); mac('kappaUhi', f"{EMP['kappa_annual_ci'][1]:.2f}")
mac('Hlast', f"{EMP['H_last']:.0f}")
mac('feeShareMean', pct(EMP['fee_share_mean'], 1)); mac('feeShareMax', pct(EMP['fee_share_max'], 0))
mac('feeMonthsFive', str(EMP['fee_share_months_above_5pct']))
mac('revMcapFirst', pct(EMP['rev_mcap_first'], 1)); mac('revMcapLast', pct(EMP['rev_mcap_last'], 2))
for k in 'ABCD':
    for y, w in ((2029, 'twentynine'), (2033, 'thirtythree'), (2035, 'thirtyfive')):
        mac(f'eff{k}{w}', pct(-effect[k][y], 1))
    mac(f'H{k}thirtythree', f"{g(res[k], 2033, 'H'):.0f}"); mac(f'H{k}thirtyfive', f"{g(res[k], 2035, 'H'):.0f}")
    mac(f'drop{k}thirtytwo', pct(1 - g(res[k], 2032, 'H') / 1000, 0))
    mac(f'drop{k}thirtythree', pct(1 - g(res[k], 2033, 'H') / 1000, 0))
    mac(f'atk{k}thirtythree', f"{g(res[k], 2033, 'attack_capex') / 1e9:.1f}")
    mac(f'us{k}thirtyfive', pct(g(res[k], 2035, 'us_share'), 0))
    mac(f'fee{k}thirtyfive', pct(g(res[k], 2035, 'fee_share'), 1))
    mac(f'rev{k}thirtythree', f"{g(res[k], 2033, 'revenue') / 1e9:.1f}")
mac('dropDzerothirtythree', pct(1 - g(cf['D0'], 2033, 'H') / 1000, 0))
mac('atkBzerothirtythree', f"{g(cf['B0'], 2033, 'attack_capex') / 1e9:.1f}")
mac('usBzerothirtyfive', pct(g(cf['B0'], 2035, 'us_share'), 0))
mac('atkStart', f"{g(res['C'], 2026, 'attack_capex') / 1e9:.1f}")
mac('atkMcapStart', pct(g(res['C'], 2026, 'attack_capex_mcap'), 2))
mac('atkGapC', f"{(g(cf['B0'], 2033, 'attack_capex') - g(res['C'], 2033, 'attack_capex')) / 1e9:.1f}")
mac('atkGapCpct', pct(1 - g(res['C'], 2033, 'attack_capex') / g(cf['B0'], 2033, 'attack_capex'), 0))
mac('atkDropBzero', pct(1 - g(cf['B0'], 2033, 'attack_capex') / g(res['C'], 2026, 'attack_capex'), 0))
mac('budgetBpsStart', f"{g(res['C'], 2026, 'budget_mcap_bps'):.0f}")
mac('budgetBpsLo', f"{min(g(res[k], 2033, 'budget_mcap_bps') for k in 'ABCD'):.0f}")
mac('budgetBpsHi', f"{max(g(res[k], 2033, 'budget_mcap_bps') for k in 'ABCD'):.0f}")
mac('Hstar', f"{g(res['C'], 2026, 'H_star'):.0f}")
mac('torPriceLo', f"{pct(torn[0][1] / bC - 1, 0)}"); mac('torPriceHi', f"{pct(torn[0][2] / bC - 1, 0)}")
conv_row = [t for t in torn if t[0].startswith('Converted volume')][0]
mac('torConvSpread', f"{pct((conv_row[2] - conv_row[1]) / bC / 2, 0)}")
conv_dev = max(abs(conv_row[1] / bC - 1), abs(conv_row[2] / bC - 1))
mac('torConvMax', pct(conv_dev, 1))
mac('torRatio', f"{(torn[0][2] - torn[0][1]) / (conv_row[2] - conv_row[1]):.0f}")
mac('Hbase', f"{bC:.0f}")
mac('mcEffMed', pct(-mc['eff33_q'][1], 1)); mac('mcEffLo', pct(-mc['eff33_q'][2], 1)); mac('mcEffHi', pct(-mc['eff33_q'][0], 1))
mac('mcEffFiveMed', pct(-mc['eff35_q'][1], 1)); mac('mcEffFiveLo', pct(-mc['eff35_q'][2], 1)); mac('mcEffFiveHi', pct(-mc['eff35_q'][0], 1))
mac('mcNeverMed', pct(-mc['eff33n_q'][1], 1)); mac('mcNeverLo', pct(-mc['eff33n_q'][2], 1)); mac('mcNeverHi', pct(-mc['eff33n_q'][0], 1))
mac('mcPten', pct(mc['p_eff33_below_m10'], 0)); mac('mcPtwentyfive', pct(mc['p_eff33_below_m25'], 0)); mac('mcN', f"{N:,}".replace(',', '{,}'))
mac('vai', f"{vai / 1e6:.2f}"); mac('rentMW', f"{rent_mw / 1e3:.0f}"); mac('costMW', f"{cost_mw / 1e6:.2f}")
mac('leaseBE', f"{lease_be:.0f}"); mac('leaseBElo', f"{lease_be_lo:.0f}"); mac('leaseBEhi', f"{lease_be_hi:.0f}")
mac('leaseBErLo', f"{lease_be_rlo:.0f}"); mac('leaseBErHi', f"{lease_be_rhi:.0f}")
mac('hpCentral', f"{hp_central:.1f}"); mac('hpLo', f"{min(min(r) for _, r in thr):.0f}"); mac('hpHi', f"{max(max(r) for _, r in thr):.0f}")
mac('pPre', f"{p_pre / 1e3:.0f}"); mac('pPost', f"{p_post / 1e3:.0f}")
mac('hpEqLo', f"{min(hp_all):.0f}"); mac('hpEqHi', f"{max(hp_all):.0f}"); mac('hpParLo', f"{min(hpp_all):.0f}"); mac('hpParHi', f"{max(hpp_all):.0f}")
mac('Sone', f"{g(stress['S1'][1], 2033, 'H'):.0f}"); mac('Stwo', f"{g(stress['S2'][1], 2033, 'H'):.0f}")
mac('Sthree', f"{g(stress['S3'][1], 2033, 'H'):.0f}"); mac('StwoFee', pct(g(stress['S2'][1], 2033, 'fee_share'), 0))
mac('StwoOffset', pct((g(stress['S2'][1], 2033, 'H') - g(res['C'], 2033, 'H')) / (g(cf['B0'], 2033, 'H') - g(res['C'], 2033, 'H')), 0))
s3_catch = min(y for y in YEARS if y > 2028 and g(stress['S3'][1], y, 'H') >= g(cf['B0'], y, 'H') - 0.5)
mac('SthreeCatch', str(s3_catch))
mac('hpRatioMax', pct(max(r['hashprice'] / r['hp_parity'] for k in 'ABCD' for r in res[k]), 0))
mac('usStart', pct(H_US0 / H0, 1))
mac('decConvThirtythree', pct(-dec[2033]['conv'], 1)); mac('decPowThirtythree', pct(-dec[2033]['power'], 1))
mac('decGrowthThirtythree', pct(-dec[2033]['growth'], 1)); mac('decConvThirtyfive', pct(-dec[2035]['conv'], 1))
mac('decPowThirtyfive', pct(-dec[2035]['power'], 1))
mac('mwLoss', f"{-(mw_rev - mw_cash - mw_capex) / 1e6:.2f}")
mac('StwoGain', pct(g(stress['S2'][1], 2033, 'H') / g(res['C'], 2033, 'H') - 1, 0))
for k in 'ABCD':
    mac(f'effNever{k}', pct(-effect_never[k], 1))
with open(TAB / 'macros.tex', 'w') as f:
    f.write('% Auto-generated by src/simulate.py -- do not edit by hand\n')
    for k, v in M.items():
        f.write(f'\\newcommand{{\\{k}}}{{{v}}}\n')

# ---------------- LaTeX tables ----------------
NAMES = {'A': 'A Coexistence', 'B': 'B Partial migration', 'C': 'C Massive migration', 'D': 'D Systemic stress'}
def us_fmt(x):
    return '$<1$' if x < 0.01 else pct(x, 0)
def fmt(x, d=0):
    return f"{x:,.{d}f}".replace(',', '{,}')

with open(TAB / 'scenarios_assumptions.tex', 'w') as f:
    for k in 'ABCD':
        sc = SCEN[k]
        f.write(f"{NAMES[k]} & {fmt(sc['price'][1])} & {fmt(sc['price'][-1])} & {sc['fee'][1]:.3f} & {sc['fee'][-1]:.3f} & "
                f"{sum(sc['conv']):.0f} & {g(res[k], 2035, 'power_price'):.0f} \\\\\n")

with open(TAB / 'scenarios_results.tex', 'w') as f:
    for k in 'ABCD':
        f.write(f"{NAMES[k]} & {fmt(g(res[k], 2029, 'H'))} & {fmt(g(res[k], 2033, 'H'))} & {fmt(g(res[k], 2035, 'H'))} & "
                f"$-{pct(-effect[k][2033], 1)}$ & $-{pct(-effect_never[k], 1)}$ & {g(res[k], 2033, 'revenue') / 1e9:.1f} & {pct(g(res[k], 2035, 'fee_share'), 1)} & "
                f"{us_fmt(g(res[k], 2035, 'us_share'))} \\\\\n")
    f.write('\\midrule\n')
    for k, lab in (('B0', 'B0 (no AI)'), ('D0', 'D0 (no AI)')):
        f.write(f"{lab} & {fmt(g(cf[k], 2029, 'H'))} & {fmt(g(cf[k], 2033, 'H'))} & {fmt(g(cf[k], 2035, 'H'))} & -- & -- & "
                f"{g(cf[k], 2033, 'revenue') / 1e9:.1f} & {pct(g(cf[k], 2035, 'fee_share'), 1)} & {pct(g(cf[k], 2035, 'us_share'), 0)} \\\\\n")

with open(TAB / 'attack.tex', 'w') as f:
    for k, lab in [(k, NAMES[k]) for k in 'ABCD'] + [('B0', 'B0 (no AI)')]:
        r = src(k)
        f.write(f"{lab} & {g(r, 2029, 'attack_capex') / 1e9:.1f} & {g(r, 2033, 'attack_capex') / 1e9:.1f} & "
                f"{pct(g(r, 2033, 'attack_capex_mcap'), 2)} & {g(r, 2033, 'attack_flow_day') / 1e6:.1f} & {g(r, 2033, 'budget_mcap_bps'):.0f} \\\\\n")

with open(TAB / 'thresholds.tex', 'w') as f:
    for lease, row in thr:
        f.write(f"{lease} & " + ' & '.join(f"{v:.1f}" for v in row) + ' \\\\\n')

with open(TAB / 'stress.tex', 'w') as f:
    f.write(f"Reference: scenario C & {g(res['C'], 2033, 'H'):.0f} & {g(res['C'], 2033, 'revenue') / 1e9:.1f} & {g(res['C'], 2033, 'attack_capex') / 1e9:.1f} \\\\\n")
    for k, (lab, r) in stress.items():
        f.write(f"{k}: {lab} & {g(r, 2033, 'H'):.0f} & {g(r, 2033, 'revenue') / 1e9:.1f} & {g(r, 2033, 'attack_capex') / 1e9:.1f} \\\\\n")

with open(TAB / 'permw.tex', 'w') as f:
    for lab, rev, cash, cap in permw:
        m = rev - cash - cap
        f.write(f"{lab} & {rev / 1e6:.2f} & {cash / 1e6:.2f} & {(rev - cash) / 1e6:.2f} & {cap / 1e6:.2f} & ${'+' if m >= 0 else '-'}{abs(m) / 1e6:.2f}$ \\\\\n")

with open(TAB / 'ecm.tex', 'w') as f:
    for r in EMP['restricted']:
        f.write(f"{r['spec']} & {r['kappa_m']:.4f} & ({r['se']:.4f}) & {r['t']:.2f} & {r['kappa_a']:.2f} & [{r['lo']:.2f}, {r['hi']:.2f}] & {r['n']} \\\\\n")

with open(TAB / 'annual_C_B0.tex', 'w') as f:
    for y in YEARS:
        rc, rb = [r for r in res['C'] if r['year'] == y][0], [r for r in cf['B0'] if r['year'] == y][0]
        f.write(f"{y} & {fmt(rc['price'])} & {rc['subsidy']:.3f} & {rc['fee']:.3f} & {rc['revenue'] / 1e9:.2f} & {rc['power_price']:.1f} & "
                f"{rc['cost_th']:.2f} & {rc['conv']:.0f} & {rc['H']:.0f} & {rb['H']:.0f} & {rc['hashprice']:.1f} & {rc['hp_parity']:.1f} & "
                f"{rc['attack_capex'] / 1e9:.1f} \\\\\n")
print('macros:', len(M)); print('MC eff33 q', mc['eff33_q'], 'eff35 q', mc['eff35_q'], 'P<-10%', mc['p_eff33_below_m10'], 'P<-25%', mc['p_eff33_below_m25'])
print({k: M[k] for k in ( 'dropDthirtythree', 'dropDzerothirtythree', 'atkDthirtythree', 'usBthirtyfive', 'usCthirtyfive', 'torRatio', 'torPriceLo', 'torPriceHi', 'torConvSpread', 'Hbase', 'leaseBE', 'hpCentral', 'pPre', 'pPost', 'rentMW', 'vai', 'hpEqLo', 'hpEqHi', 'hpParLo', 'hpParHi')})
