"""Scenario summary used by the CSV exports, the Excel workbook and the French report.

Runs the four scenarios and their no-AI counterfactuals, the one-at-a-time sensitivity of
scenario C and the stress tests, prints a short summary and writes results/scenario_summary.json.
The paper's own tables come from simulate.py, which uses the same model.
"""
import copy, json
from model import *

def no_ai(sc):
    s = copy.deepcopy(sc); s['conv'] = [0] * 10; s['prem'] = [0] * 10; s['pgrowth'] = 0.015
    return s

res = {k: run(v) for k, v in SCEN.items()}
cf = {'B0': run(no_ai(SCEN['B'])), 'D0': run(no_ai(SCEN['D'])), 'A0': run(no_ai(SCEN['A']))}

def g(rows, y, k):
    return [r for r in rows if r['year'] == y][0][k]

print('AI margin per gross MW (USD per year):', round(ai_net_per_mw()))
lease_be = AI['capex_it'] * 1e6 * crf(AI['r'], AI['n']) / (12 * 1000 * (1 - AI['opex']))
print('AI break-even rent (USD/kW IT/month):', round(lease_be, 1))
for cap in (6, 8, 12):
    print('  capex', cap, '->', round(cap * 1e6 * crf(0.10, 15) / (12000 * 0.92), 1), '| r=8%:', round(cap * 1e6 * crf(0.08, 15) / (12000 * 0.92), 1))

print('\nSummary by scenario')
for k, rows in {**res, **cf}.items():
    Hmin = min(r['H'] for r in rows[1:]); ymin = [r['year'] for r in rows if r['H'] == Hmin][0]
    print(k, 'H2029', round(g(rows, 2029, 'H')), 'H2033', round(g(rows, 2033, 'H')), 'H2035', round(g(rows, 2035, 'H')),
          'Hmin', round(Hmin), ymin, 'US%2035', round(g(rows, 2035, 'us_share') * 100, 1),
          'R2033 $bn', round(g(rows, 2033, 'revenue') / 1e9, 2), 'atk2033 $bn', round(g(rows, 2033, 'attack_capex') / 1e9, 1),
          'cumconv', sum(r['conv'] for r in rows))

print('\nAI effect (vs the no-AI counterfactual with the same prices and fees)')
for k, base in (('B', 'B0'), ('C', 'B0'), ('D', 'D0'), ('A', 'A0')):
    for y in (2029, 2031, 2033, 2035):
        print(k, y, 'H', round(g(res[k], y, 'H')), 'vs', round(g(cf[base], y, 'H')), f"{(g(res[k], y, 'H') / g(cf[base], y, 'H') - 1) * 100:+.1f}%")

# One-at-a-time sensitivity on scenario C, hashrate in 2035
def runC(**kw):
    return run(SCEN['C'], **kw)
b35 = g(runC(), 2035, 'H')
tests = [
 ('Cost share θ (0.85 / 0.95)', dict(theta=0.85), dict(theta=0.95)),
 ('Adjustment speed κ (0.17 / 0.54)', dict(kappa=0.17), dict(kappa=0.54)),
 ('Relocation share ρ (0.25 / 0.75)', dict(rho=0.25), dict(rho=0.75)),
 ('ASIC efficiency gain per year (3% / 9%)', dict(e_improve=0.03), dict(e_improve=0.09)),
 ('Power price 2026 (55 / 35 USD/MWh)', dict(p0=55), dict(p0=35)),
 ('Converted volume (×1.5 / ×0.5)', dict(conv_mult=1.5), dict(conv_mult=0.5)),
]
def price_scaled(m, feem=1.0):
    s = copy.deepcopy(SCEN['C'])
    s['price'] = [p * (m ** (i / 9)) for i, p in enumerate(s['price'])]
    s['fee'] = [f * feem for f in s['fee']]
    return s
torn = []
for name, lo, hi in tests:
    torn.append((name, g(runC(**lo), 2035, 'H'), g(runC(**hi), 2035, 'H')))
torn.append(('BTC price in 2035 (−30% / +30%)', g(run(price_scaled(0.7)), 2035, 'H'), g(run(price_scaled(1.3)), 2035, 'H')))
torn.append(('Fees per block (×0 / ×4)', g(run(price_scaled(1.0, 0.0)), 2035, 'H'), g(run(price_scaled(1.0, 4.0)), 2035, 'H')))
def prem_scaled(m):
    s = copy.deepcopy(SCEN['C']); s['prem'] = [x * m for x in s['prem']]; return s
torn.append(('AI power premium (×2 / 0)', g(run(prem_scaled(2.0)), 2035, 'H'), g(run(prem_scaled(0.0)), 2035, 'H')))
print('\nSensitivity, scenario C, hashrate 2035; central value', round(b35))
for n, a, b in sorted(torn, key=lambda t: -abs(t[2] - t[1])):
    print(f"{n:45s} {a:6.0f} {b:6.0f}  ({(a / b35 - 1) * 100:+.0f}% / {(b / b35 - 1) * 100:+.0f}%)")

# Stress tests (variants of scenario C)
print('\nStress tests')
s1 = copy.deepcopy(SCEN['C']); s1['price'] = [p * (0.5 if y >= 2028 else 1) for p, y in zip(s1['price'], YEARS)]
r1 = run(s1)
s2 = copy.deepcopy(SCEN['C']); s2['fee'] = [f if y < 2030 else 0.25 for f, y in zip(s2['fee'], YEARS)]
r2 = run(s2)
s3 = copy.deepcopy(SCEN['C']); s3['conv'] = [0, 40, 50, -30, -30, -30, 0, 0, 0, 0]; s3['prem'] = [0, 2, 4, 2, 0, 0, 0, 0, 0, 0]; s3['pgrowth'] = 0.015
r3 = run(s3)
r4a = run(SCEN['C'], rho=0.0); r4b = run(SCEN['C'], rho=1.0)
for nm, rr in (('S1 price halved from 2028 (C)', r1), ('S2 fees 0.25 BTC/block from 2030 (C)', r2), ('S3 AI correction 2029-2031 (C)', r3),
               ('S4a rho=0', r4a), ('S4b rho=1', r4b)):
    Hmin = min(r['H'] for r in rr[1:])
    print(nm, 'H2029', round(g(rr, 2029, 'H')), 'H2033', round(g(rr, 2033, 'H')), 'H2035', round(g(rr, 2035, 'H')), 'Hmin', round(Hmin),
          'atk2033', round(g(rr, 2033, 'attack_capex') / 1e9, 1), 'R2033', round(g(rr, 2033, 'revenue') / 1e9, 2), 'fee%2033', round(g(rr, 2033, 'fee_share') * 100, 1))

json.dump({'res': res, 'cf': cf, 'torn': torn, 'b35': b35,
           'stress': {'S1': r1, 'S2': r2, 'S3': r3, 'S4a': r4a, 'S4b': r4b}}, open(OUT / 'scenario_summary.json', 'w'), indent=1)
