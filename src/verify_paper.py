"""Independent checks of the paper's equations, propositions and hard-coded numbers.

Recomputes each claim from model.py (not from simulate.py's outputs) and compares it with the text.
Run after simulate.py. Exits with status 1 if any check fails.
"""
import copy, json, re, sys
from pathlib import Path
from model import *

from paths import PAPER, TABLES, RESULTS
TEX = (PAPER / 'main.tex').read_text()
MAC = dict(re.findall(r'\\newcommand\{\\(\w+)\}\{([^}]*)\}', (TABLES / 'macros.tex').read_text()))
EMP = json.load(open(RESULTS / 'empirics.json'))
ok, bad = 0, []

def check(name, cond, detail=''):
    global ok
    if cond:
        ok += 1
    else:
        bad.append(f'{name}: {detail}')

def close(name, a, b, tol):
    check(name, abs(a - b) <= tol, f'{a} vs {b} (tol {tol})')

def g(rows, y, k):
    return [r for r in rows if r['year'] == y][0][k]

def no_ai(sc):
    s = copy.deepcopy(sc); s['conv'] = [0] * 10; s['prem'] = [0] * 10; s['pgrowth'] = 0.015
    return s

res = {k: run(v) for k, v in SCEN.items()}
cf = {'A0': run(no_ai(SCEN['A'])), 'B0': run(no_ai(SCEN['B'])), 'D0': run(no_ai(SCEN['D']))}
base = {'A': 'A0', 'B': 'B0', 'C': 'B0', 'D': 'D0'}
eff = {k: {y: g(res[k], y, 'H') / g(cf[base[k]], y, 'H') - 1 for y in YEARS} for k in 'ABCD'}

# ---------- Units and calibration ----------
close('blocks per year', N_BLOCKS, 144 * 365, 0)
close('CCAF attack benchmark reproduced (USD bn)', 51 / 49 * 943e6 * K_ATTACK_2026 / 1e9, 24.58, 0.005)
close('other cash costs = 1/0.811 - 1', 1 / 0.811 - 1, OPEX_UPLIFT, 0.005)
close('U.S. start share = 35.6%', H_US0 / H0, 0.356, 1e-9)
r26 = res['C'][0]
close('revenue 2026 = N(s+f)P', r26['revenue'], 52560 * 3.145 * 60000, 1)
close('cost per TH/s-year, eq. (3)', r26['cost_th'], 15 * 8.76 * 0.95 * 45 / 1000 * 1.23 + 15 * crf(0.10, 4), 1e-9)
close('H* 2026 = theta R / c (EH/s)', r26['H_star'], 0.9 * r26['revenue'] / r26['cost_th'] / 1e6, 1e-9)
close('hashprice 2026 (USD/PH/day)', r26['hashprice'], r26['revenue'] / 365 / (1000 * 1000), 1e-6)
close('attack energy cost: watts x 24 x p / 1e6', r26['attack_flow_day'], 51 / 49 * 1000e6 * 15 * 24 * 45 / 1e6, 1)
check('min hashrate above the 50 EH/s floor', min(r['H'] for d in (res, cf) for rows in d.values() for r in rows) > 250)
for k, sc in SCEN.items():
    check(f'adjustment equation {k}', all(abs(sc_r['H'] - max(prev['H'] + KAPPA * (sc_r['H_star'] - prev['H']) - (1 - RHO) * sc_r['conv'], 50)) < 1e-9
                                           for prev, sc_r in zip(res[k], res[k][1:])))

# ---------- Propositions ----------
# P1: revenue identical across scenarios with identical prices and fees (B and C) and their counterfactual
check('P1 budget invariance B=C=B0', all(abs(g(res['B'], y, 'revenue') - g(res['C'], y, 'revenue')) < 1e-6 and
                                         abs(g(res['C'], y, 'revenue') - g(cf['B0'], y, 'revenue')) < 1e-6 for y in YEARS))
# P2: one-time conversion C in t0 -> difference -(1-rho) C (1-kappa)^j
sc = no_ai(SCEN['B']); sc1 = copy.deepcopy(sc); sc1['conv'][3] = 100.0
d = [g(run(sc1), y, 'H') - g(run(sc), y, 'H') for y in YEARS]
check('P2 geometric decay', all(abs(d[3 + j] - (-(1 - RHO) * 100 * (1 - KAPPA) ** j)) < 1e-9 for j in range(7)), str(d))
# P3: steady-state rent per MW and independence from the BTC price
c, e = r26['cost_th'], r26['eff']
rent = (1 - THETA) / THETA * c * 1e6 / e
rev_ss = r26['revenue'] / (r26['H_star'] * 1e6) * 1e6 / e         # revenue per MW at H = H*
close('P3 rent = revenue - cost at H*', rent, rev_ss - c * 1e6 / e, 1e-6)
sc2 = copy.deepcopy(SCEN['C']); sc2['price'] = [2 * p for p in sc2['price']]
r2 = run(sc2)[0]
close('P3 rent unchanged when price doubles', (1 - THETA) / THETA * r2['cost_th'] * 1e6 / r2['eff'],
      r2['revenue'] / (r2['H_star'] * 1e6) * 1e6 / r2['eff'] - r2['cost_th'] * 1e6 / r2['eff'], 1e-6)
vai = ai_net_per_mw()
close('V_AI (USD m)', vai / 1e6, float(MAC['vai']), 0.005)
close('rent (USD k)', rent / 1e3, float(MAC['rentMW']), 0.5)
close('AI margin about four times the rent', vai / rent, 4.0, 0.15)
# Corollary: HP* > HP_ss iff V_AI > rent; equality of the two formulations
hp_ss = c * 1e3 / (365 * THETA)
hp_star = (vai + c * 1e6 / e) / (365 * 1000 / e)
check('Cor. 1 HP* > HP_ss when V_AI > rent', (hp_star > hp_ss) == (vai > rent))
close('Cor. 1 steady-state hashprice formula', hp_ss, r26['revenue'] / (r26['H_star'] * 1000) / 365, 1e-6)
check('hashprice below parity in every scenario-year', all(r['hashprice'] < r['hp_parity'] for rows in res.values() for r in rows))

# ---------- AI economics ----------
close('V_AI formula', vai, 140 * 12000 * 0.7 * 0.92 - 8e6 * 0.7 * crf(0.10, 15), 1e-6)
close('lease breakeven 95', 8e6 * crf(0.10, 15) / (12000 * 0.92), float(MAC['leaseBE']), 0.5)
close('lease breakeven capex 6', 6e6 * crf(0.10, 15) / (12000 * 0.92), float(MAC['leaseBElo']), 0.5)
close('lease breakeven capex 12', 12e6 * crf(0.10, 15) / (12000 * 0.92), float(MAC['leaseBEhi']), 0.5)
mw_rev = 29 * 365 * 1000 / 15; mw_cash = 8760 * 0.95 * 45 * 1.23; mw_cap = 15 * 1e6 / 15 * crf(0.10, 4)
close('mining MW economic margin', (mw_rev - mw_cash - mw_cap) / 1e6, -float(MAC['mwLoss']), 0.005)
c27 = g(res['C'], 2027, 'cost_th'); e27 = g(res['C'], 2027, 'eff')
hp27 = (vai + c27 * 1e6 / e27) / (365 * 1000 / e27)
close('parity hashprice 2027', hp27, float(MAC['hpCentral']), 0.05)
close('parity BTC price pre-halving (k)', hp27 * 1e6 / (144 * 3.145) / 1e3, float(MAC['pPre']), 0.5)
close('parity BTC price post-halving (k)', hp27 * 1e6 / (144 * 1.5925) / 1e3, float(MAC['pPost']), 0.5)

# ---------- Empirics ----------
km = EMP['restricted'][0]['kappa_m']; se = EMP['restricted'][0]['se']
close('annual kappa = 1-(1-km)^12', 1 - (1 - km) ** 12, KAPPA, 0.005)
close('kappa CI low', 1 - (1 - (km - 1.96 * se)) ** 12, float(MAC['kappaLo']), 0.005)
close('kappa CI high', 1 - (1 - (km + 1.96 * se)) ** 12, float(MAC['kappaHi']), 0.005)
close('t-stat = coef / se', km / se, float(MAC['kappaT']), 0.005)
check('ADF rejects unit root in differences', max(EMP['adf_diff_p'].values()) < 0.01)
check('ADF does not reject in levels', min(EMP['adf_levels_p'].values()) > 0.10)
check('Engle-Granger no cointegration', EMP['eg_p'] > 0.10)
check('log hashprice ADF p in (0.05, 0.10)', 0.05 < EMP['adf_x_ct_p'] < 0.10)
check('restricted kappa robust range', min(r['kappa_a'] for r in EMP['restricted']) >= 0.37 and max(r['kappa_a'] for r in EMP['restricted']) <= 0.48)

# ---------- Hard-coded claims in the text ----------
check('effects 10-20% in migration scenarios (2033)', 0.09 <= -eff['B'][2033] and -eff['D'][2033] <= 0.21)
check('effects 10-20% in migration scenarios (2035)', 0.09 <= -eff['B'][2035] and -eff['D'][2035] <= 0.21)
d33 = 1 - g(res['D'], 2033, 'H') / 1000; d0 = 1 - g(cf['D0'], 2033, 'H') / 1000
close('AI adds about seven points in D', (d33 - d0) * 100, 7, 0.6)
atk = [g(res[k], 2033, 'attack_capex') / 1e9 for k in 'ABC']
check('attack cost 9 to 14 bn in A-C (2033)', 9 <= min(atk) and max(atk) < 14.5, str(atk))
check('attack/mcap < 0.5% in all scenarios 2033', all(g(res[k], 2033, 'attack_capex_mcap') < 0.005 for k in 'ABCD') and g(cf['B0'], 2033, 'attack_capex_mcap') < 0.005)
check('fees 16% of revenue in 2035 only in A', round(g(res['A'], 2035, 'fee_share') * 100) == 16 and all(g(res[k], 2035, 'fee_share') < 0.10 for k in 'BCD'))
check('no scenario recovers 17 bn', max(r['revenue'] for rows in res.values() for r in rows) < 17e9)
close('subsidy constant in USD needs ~19%/yr', 2 ** 0.25 - 1, 0.19, 0.005)
check('budget/mcap 2033 between 20 and 22 bp', all(19.5 <= g(res[k], 2033, 'budget_mcap_bps') < 22.5 for k in 'ABCD'))
check('conversions at most 260', max(sum(sc['conv']) for sc in SCEN.values()) == 260)
check('premium 5 in B and 10 in C, D', max(SCEN['B']['prem']) == 5 and max(SCEN['C']['prem']) == 10 == max(SCEN['D']['prem']))
check('price growth ~15% A, 10% B/C', all(abs(SCEN['A']['price'][i + 1] / SCEN['A']['price'][i] - 1.15) < 0.002 for i in range(1, 9)) and
      all(abs(SCEN['B']['price'][i + 1] / SCEN['B']['price'][i] - 1.10) < 0.002 for i in range(1, 9)))
check('D falls to 45k in 2029 then +5%/yr', SCEN['D']['price'][3] == 45000 and all(abs(SCEN['D']['price'][i + 1] / SCEN['D']['price'][i] - 1.05) < 0.001 for i in range(3, 9)))
check('S1 close to D in 2033', abs(json.load(open(RESULTS / 'sim.json'))['stress']['S1'][7]['H'] - g(res['D'], 2033, 'H')) < 25)
H958 = EMP['H_last']
for lim, pct in ((730, 24), (457, 52), (345, 64)):
    close(f'Lim rebased {lim}', (1 - lim / H958) * 100, pct, 0.5)
close('Q4 China share = 65.4 - US - RU', 65.4 - 35.6 - 18.1, 11.7, 1e-9)
close('US share change over 2026', 35.6 - 37.8, -2.2, 1e-9)
close('Russia share change over 2026', 18.1 - 15.5, 2.6, 1e-9)
close('31,000 BTC = 69 days of issuance', 31000 / 450, 69, 0.5)
contracts = 24 + 20.3 + 19 + 16.6 + 38 + 26.6 + 6.6 + 4.7 + 2.9
check('announced contracts > 150 bn', contracts > 150, str(contracts))
it_mw = 590 + 1151 + 949 + 526 + (102 + 336 + 401)
close('about 4 GW contracted by five firms', it_mw / 1000, 4.0, 0.1)
close('about 0.75 GW operational', (485 + 102 + 133 + 25) / 1000, 0.75, 0.01)
close('Helios IT ratio about 0.7', 133 / 200, 0.7, 0.04)
close('H100 index +44%', 2.88 / 2.00 - 1, 0.44, 0.001)

# ---------- Text uses macros, not stale numbers ----------
check('author is Cyphertux', '\\author{Cyphertux' in TEX)
for stale in ('more than offsetting', 'within two to three years', 'about a third to', 'capped at 260', 'rent per gross megawatt'):
    check(f'no stale phrase "{stale}"', stale not in TEX)


# ---------- Review extensions (robustness, replacement, geography, scenario matrix) ----------
ROB = json.load(open(RESULTS / 'robustness.json'))
EXT = json.load(open(RESULTS / 'extensions.json'))
MAC.update(dict(re.findall(r'\\newcommand\{\\(\w+)\}\{([^}]*)\}', (TABLES / 'macros_rob.tex').read_text())))
MAC.update(dict(re.findall(r'\\newcommand\{\\(\w+)\}\{([^}]*)\}', (TABLES / 'macros_ext.tex').read_text())))
b0 = ROB['bounds'][0]
check('bounds F above the 0.1% upper critical value', b0['F'] > 9.565 and b0['F_p_upper'] < 0.001)
check('bounds with breaks also rejects', ROB['bounds'][1]['F'] > 9.565)
check('ARDL long-run elasticity close to one', 0.85 < b0['lr_elasticity'] < 1.2 and 0.85 < ROB['bounds'][1]['lr_elasticity'] < 1.2)
close('ARDL speed = 1-(1-speed_m)^12', 1 - (1 - b0['speed_m']) ** 12, b0['speed_a'], 1e-12)
uf = {r['frontier']: r for r in ROB['unrestricted_frontiers']}
close('one-step unrestricted kappa equals restricted (0.38)', uf['linear']['kappa_a'], KAPPA, 0.01)
close('one-step unrestricted elasticity 1.07', uf['linear']['lr_elasticity'], float(MAC['uEl']), 0.005)
rf = [r for r in ROB['restricted_frontiers'] if not r['drop_2021'] and r['frontier'] != 'linear']
check('flexible frontiers give faster adjustment', all(r['kappa_a'] > KAPPA for r in rf))
ce = ROB['china_event']
check('China ban: half recovery in 2 months, full in 5', ce['months_to_half'] == 2 and ce['months_to_full'] == 5)
close('China ban drop 38%', ce['drop_pct'] * 100, 38, 0.5)
rl = ROB['rolling']
check('rolling: last two windows not significant at 5%', abs(rl[-1]['t']) < 1.96 and abs(rl[-2]['t']) < 1.96)
ks = {r['kappa']: r for r in ROB['kappa_sensitivity']}
close('kappa sensitivity at 0.38 equals central effect', -ks[0.38]['C2033'] * 100, float(MAC['effCthirtythree']), 0.05)
check('kappa sensitivity range 14.8-17.0', min(-r['C2033'] for r in ROB['kappa_sensitivity']) > 0.14 and max(-r['C2033'] for r in ROB['kappa_sensitivity']) < 0.171)
# Proposition 2 generalised: D_{t0+j} = -(1-rho) C [lam + (1-lam)(1-kappa)^j]
for lam in (0.0, 0.5, 1.0):
    sc = no_ai(SCEN['B']); sc1 = copy.deepcopy(sc); sc1['conv'][3] = 100.0
    d = [g(run(sc1, lam=lam), y, 'H') - g(run(sc, lam=lam), y, 'H') for y in YEARS]
    check(f'P2 generalised, lambda={lam}', all(abs(d[3 + j] + (1 - RHO) * 100 * (lam + (1 - lam) * (1 - KAPPA) ** j)) < 1e-9 for j in range(7)))
check('lambda=0 reproduces the central model', all(abs(a['H'] - b['H']) < 1e-12 for a, b in zip(run(SCEN['C'], lam=0.0), res['C'])))
rep = {(x['scen'], x['variant']): x for x in EXT['replacement']}
cn = rep[('C', 'never replaceable')]
close('C never replaceable: effect 2033', -cn['eff33'] * 100, float(MAC['repCNeverEffthirtythree']), 0.05)
check('C never replaceable: about a third', 0.30 < -cn['eff33'] < 0.35 and 0.30 < -cn['eff35'] < 0.35)
check('C never replaceable: parity reached in 2034', cn['first_parity_year'] == 2034)
cs = rep[('C', 'never replaceable, conversions stop at parity')]
check('stop-at-parity changes 2035 effect by < 0.5 pt', abs(cs['eff35'] - cn['eff35']) < 0.005)
check('free replacement row equals central results', abs(rep[('C', 'free replacement (central)')]['eff33'] - eff['C'][2033]) < 1e-12)
check('effect roughly doubles without replacement (C)', 1.7 < cn['eff33'] / eff['C'][2033] < 2.1)
check('no-replacement range 20-47% (B to D, 2033)', round(-rep[('B', 'never replaceable')]['eff33'] * 100, 1) == float(MAC['repBNeverEffthirtythree']) and round(-rep[('D', 'never replaceable')]['eff33'] * 100, 1) == float(MAC['repDNeverEffthirtythree']))
grid = EXT['grid']
check('scenario matrix has 216 combinations', len(grid) == 4 * 3 * 3 * 3 * 2 == 216)
sh = EXT['anova_H33']
check('ANOVA shares sum to one', abs(sum(sh.values()) - 1) < 1e-9)
check('price path explains the most variance', sh['price'] == max(v for k, v in sh.items() if k != 'interactions'))
stress = [x for x in grid if x['atk33'] < 5e9]
check('31 stress combinations', len(stress) == int(MAC['stressTotal']) == 31)
check('stress only with flat or falling price', all(x['price'] in ('bear', 'stagnant') for x in stress))
PRICE = {'bear': SCEN['D']['price'], 'stagnant': [60000] * 10, 'moderate': SCEN['B']['price'], 'bull': SCEN['A']['price']}
FEES = {'near zero': [0.02] + [0.005] * 9, 'moderate': SCEN['B']['fee'], 'high': [f if y < 2030 else 0.25 for f, y in zip(SCEN['B']['fee'], YEARS)]}
noai = [g(run(dict(price=PRICE[p], fee=FEES[f], conv=[0] * 10, pgrowth=0.015, prem=[0] * 10)), 2033, 'attack_capex') for p in PRICE for f in FEES]
check('no stress combination without AI', min(noai) >= 5e9, str(min(noai)))
check('5 bn is about a fifth of the CCAF benchmark', abs(24.58 / 5 - 5) < 0.2)
check('all simulated hashrates above the 50 EH/s floor', min(x['Hmin'] for x in grid) > 50 and float(MAC['minHall']) > 50)
geo = EXT['geo']
check('US share 2035 in C: 0-19%', round(min(x['C'] for x in geo) * 100) == 0 and round(max(x['C'] for x in geo) * 100) == 19)
check('US share falls in every allocation rule', all(x['B'] < x['B0'] and x['C'] < x['B'] for x in geo))
for stale in ('the lowest simulated value is about 255', 'by about a third when they cannot,'):
    check(f'no stale phrase "{stale}"', stale not in TEX)


# ---------- Review round 2: diagnostics, two regimes, thresholds ----------
ROB = json.load(open(RESULTS / 'robustness.json')); EXT = json.load(open(RESULTS / 'extensions.json'))
SIM = json.load(open(RESULTS / 'sim.json'))
dg = ROB['diagnostics']
check('no residual autocorrelation (BG, LB)', dg['bg12_p'] > 0.05 and dg['lb12_p'] > 0.05)
check('CUSUM: no instability', dg['cusum_p'] > 0.05)
check('residuals not normal (stated)', dg['jb_p'] < 0.05)
check('AIC (2,2), BIC (2,1)', dg['aic_order'] == [2, 2] and dg['bic_order'] == [2, 1])
check('one-lag orders autocorrelated', all(r['lb12_p'] < 0.001 for r in dg['lag_grid'] if r['p'] == 1))
okg = [r for r in dg['lag_grid'] if r['p'] >= 2]
check('lag grid: 9 reject at 5%, 3 inconclusive with p=4', sum(r['F'] > r['up5'] for r in okg) == 9 and
      [(r['p']) for r in okg if r['lo5'] < r['F'] <= r['up5']] == [4, 4, 4])
check('elasticity CI contains one', dg['el22_lo'] < 1 < dg['el22_hi'] and dg['el22_hi'] - dg['el22_lo'] > 1)
check('speed lower after each halving, none significant at 5%', all(b['post'] < b['pre'] and b['p'] > 0.05 for b in dg['breaks']))
close('no-replacement effect in results table = replacement section', float(MAC['effNeverC']), float(MAC['repCNeverEffthirtythree']), 1e-9)
q = SIM['mc']['eff33n_q']
check('MC without replacement: ordered quantiles, median above free case', q[0] < q[1] < q[2] < 0 and -q[1] > -SIM['mc']['eff33_q'][1])
thr = {round(r['thr'] / 1e9): r for r in EXT['thresholds']}
check('3 and 5 bn: only flat/falling prices, none without AI', all(thr[t]['rising'] == 0 and thr[t]['noai'] == 0 for t in (3, 5)))
check('10 bn: half the cells without AI, 39 rising', thr[10]['noai'] == 6 and thr[10]['rising'] == 39)
close('5 bn ~ one year of 2033 miner revenue in B and C', g(res['C'], 2033, 'revenue') / 1e9, 5, 0.25)
check('abstract: variance of the logarithm', 'variance of the logarithm of 2033 hashrate' in TEX and 'variance of 2033 hashrate' not in TEX)
check('no stale phrase "biased by the omitted dynamics"', 'biased by the omitted dynamics' not in TEX)

print(f'{ok} checks passed, {len(bad)} failed')
for b in bad:
    print('FAIL', b)
sys.exit(1 if bad else 0)
