"""Check that the figures quoted in the French companion report are those the model produces.

Run after scenario_summary.py:  python src/verify_report_fr.py
Each line checks two things:
  1. the quoted excerpt appears word for word in report-fr/report-fr.md (the excerpts are in French);
  2. the value of that excerpt, rounded as in the text, equals the model output.
"""
import json
import numpy as np
from model import *
from paths import RESULTS, REPORT_FR

an = json.load(open(RESULTS / 'scenario_summary.json'))
res, cf, st = an['res'], an['cf'], an['stress']
g = lambda rows, y, k: [r for r in rows if r['year'] == y][0][k]
torn = {n: (a, b) for n, a, b in an['torn']}
REPORT = (REPORT_FR / 'report-fr.md').read_text().replace('\\', '')
checks = []

def holds(label, excerpt, condition):
    ok = excerpt in REPORT and bool(condition)
    checks.append(ok)
    print(f"{'OK ' if ok else 'FAIL':6s} | {label:58s} | condition holds: {bool(condition)}")

def chk(label, excerpt, value, model_value, tol):
    present = excerpt in REPORT
    ok = present and abs(value - model_value) <= tol
    checks.append(ok)
    status = 'OK ' if ok else ('MISSING' if not present else 'FAIL')
    print(f"{status:7s} | {label:58s} | report {value:>9} | model {model_value:>11.3f}")

eff = lambda k, b, y: (g(res[k], y, 'H') / g(cf[b], y, 'H') - 1) * 100

# Section 1: summary
chk('AI effect A 2033 (%)', '−1 % (A), −10 % (B), −17 % (C), −20 % (D)', -1, eff('A', 'A0', 2033), 0.5)
chk('AI effect B 2033 (%)', '−1 % (A), −10 % (B), −17 % (C), −20 % (D)', -10, eff('B', 'B0', 2033), 0.5)
chk('AI effect C 2033 (%)', '−1 % (A), −10 % (B), −17 % (C), −20 % (D)', -17, eff('C', 'B0', 2033), 0.5)
chk('AI effect D 2033 (%)', '−1 % (A), −10 % (B), −17 % (C), −20 % (D)', -20, eff('D', 'D0', 2033), 0.5)
chk('U.S. share 2035, C (%)', 'de 35,6 % à 10–19 % en 2035 (C, B)', 10, g(res['C'], 2035, 'us_share') * 100, 0.5)
chk('U.S. share 2035, B (%)', 'de 35,6 % à 10–19 % en 2035 (C, B)', 19, g(res['B'], 2035, 'us_share') * 100, 0.5)
chk('Starting U.S. share (%)', 'de 35,6 % à 10–19 % en 2035 (C, B)', 35.6, H_US0 / H0 * 100, 0.05)
chk('D: hashrate fall 2026→2033 (%)', 'Le hashrate y chute de 73 % d’ici 2033', 73, (1 - g(res['D'], 2033, 'H') / 1000) * 100, 0.5)
chk('D: attack capital cost 2033 (USD bn)', 'tombe à ~5 Md USD', 5, g(res['D'], 2033, 'attack_capex') / 1e9, 0.5)
chk('D0: hashrate fall 2026→2033 (%)', 'produirait déjà −66 %', 66, (1 - g(cf['D0'], 2033, 'H') / 1000) * 100, 0.5)
chk('D: points added by AI', 'l’IA ajoute environ 7 points', 7, (g(cf['D0'], 2033, 'H') - g(res['D'], 2033, 'H')) / 10, 0.5)
b35 = an['b35']
chk('Sensitivity, price low (%)', '(−26 % à +25 % sur le hashrate 2035 pour ±30 % de prix)', -26, (torn['BTC price in 2035 (−30% / +30%)'][0] / b35 - 1) * 100, 0.5)
chk('Sensitivity, price high (%)', '(−26 % à +25 % sur le hashrate 2035 pour ±30 % de prix)', 25, (torn['BTC price in 2035 (−30% / +30%)'][1] / b35 - 1) * 100, 0.5)
v = torn['Converted volume (×1.5 / ×0.5)']
holds('Converted volume ±50%: change below 2% on H 2035', 'pèse peu à long terme (moins de 2 %)', max(abs(v[0] / b35 - 1), abs(v[1] / b35 - 1)) < 0.02)

# Section 3: Lim rebased on Coin Metrics (958 EH/s, April 2026 mean)
for lim, pct in ((730, 24), (457, 52), (345, 64)):
    chk(f'Lim end-2032 {lim} EH/s vs 958 (%)', f'−24 % (optimiste), −52 % (stagnation) et −64 % (faiblesse conjointe)', -pct, (lim / 958.14 - 1) * 100, 0.5)
for k, v in (('A', 19), ('B', 40), ('C', 45), ('D', 68)):
    chk(f'{k}: hashrate fall 2026→2032 (%)', '−19 %, −40 %, −45 % et −68 % en 2032', -v, (g(res[k], 2032, 'H') / 1000 - 1) * 100, 0.5)

# Sections 4 and 12: starting equilibrium
chk('Sustainable hashrate at USD 60,000 (EH/s)', 'situe le hashrate soutenable à ~767 EH/s', 767, g(res['C'], 2026, 'H_star'), 0.5)

# Section 6: economics per MW
m = 1e6
rev = 29 * (1000 / 15) * 365; elec = 8760 * 0.95 * 45; oth = elec * 0.23; capm = (1e6 / 15) * 15 * CRF_ASIC
row = '| 0,71 | 0,46 | 0,25 | 0,32 (ASIC 15 USD/TH, 4 ans, 10 %) | −0,07 |'
chk('Mining: revenue per MW (USD m)', row, 0.71, rev / m, 0.005)
chk('Mining: cash costs per MW (USD m)', row, 0.46, (elec + oth) / m, 0.005)
chk('Mining: cash margin per MW (USD m)', row, 0.25, (rev - elec - oth) / m, 0.005)
chk('Mining: ASIC annuity (USD m)', row, 0.32, capm / m, 0.005)
chk('Mining: economic margin (USD m)', row, -0.07, (rev - elec - oth - capm) / m, 0.005)
rowia = '| 1,18 | 0,09 | 1,08 | 0,74 (8 M USD/MW IT, 15 ans, 10 %) | +0,35 |'
ai_rev = 140 * 12000 * 0.7
chk('AI: revenue per MW (USD m)', rowia, 1.18, ai_rev / m, 0.005)
chk('AI: cash costs per MW (USD m)', rowia, 0.09, ai_rev * 0.08 / m, 0.005)
chk('AI: cash margin per MW (USD m)', rowia, 1.08, ai_rev * 0.92 / m, 0.005)
chk('AI: capex annuity (USD m)', rowia, 0.74, 8e6 * 0.7 * crf(0.10, 15) / m, 0.005)
chk('AI: economic margin per MW (USD m)', rowia, 0.35, ai_net_per_mw() / m, 0.005)
chk('Break-even AI rent, capex 8 (USD/kW IT/month)', 'sous ~95 USD/kW IT/mois avec 8 M USD/MW IT de capex', 95, 8e6 * crf(0.10, 15) / (12000 * 0.92), 0.5)
chk('Break-even rent, capex 6 at 10%', '(71 à 143 USD selon le capex, 85 à 106 selon un taux de 8 à 12 %)', 71, 6e6 * crf(0.10, 15) / (12000 * 0.92), 0.5)
chk('Break-even rent, capex 12 at 10%', '(71 à 143 USD selon le capex, 85 à 106 selon un taux de 8 à 12 %)', 143, 12e6 * crf(0.10, 15) / (12000 * 0.92), 0.5)
chk('Break-even rent, capex 8 at 8%', '(71 à 143 USD selon le capex, 85 à 106 selon un taux de 8 à 12 %)', 85, 8e6 * crf(0.08, 15) / (12000 * 0.92), 0.5)
chk('Break-even rent, capex 8 at 12%', '(71 à 143 USD selon le capex, 85 à 106 selon un taux de 8 à 12 %)', 106, 8e6 * crf(0.12, 15) / (12000 * 0.92), 0.5)
c27 = g(res['C'], 2027, 'cost_th'); e27 = g(res['C'], 2027, 'eff')
def hp(lease, capex):
    p = dict(AI); p['lease'] = lease; p['capex_it'] = capex
    return (ai_net_per_mw(p) + c27 * 1e6 / e27) / (365 * 1000 / e27)
for lease, vals in ((100, (39.9, 32.8, 18.5)), (140, (51.8, 44.7, 30.5)), (180, (63.8, 56.6, 42.4))):
    for capex, v in zip((6, 8, 12), vals):
        txt = f'{v:.1f}'.replace('.', ',')
        chk(f'Parity hashprice 2027, rent {lease}, capex {capex}', f'| {lease} |', v, hp(lease, capex), 0.05)
        checks[-1] = checks[-1] and txt in REPORT
hpc = hp(140, 8)
chk('Parity BTC price before halving (USD k)', '~99 000 USD avant le halving de 2028', 99, hpc * 1e6 / (144 * 3.145) / 1e3, 0.5)
chk('Parity BTC price after halving (USD k)', '~195 000 USD après, avec des frais de 0,02 puis 0,03 BTC par bloc', 195, hpc * 1e6 / (144 * 1.5925) / 1e3, 0.5)
hps = [r['hashprice'] for k in 'ABCD' for r in res[k]]; par = [r['hp_parity'] for k in 'ABCD' for r in res[k]]
chk('Simulated hashprice, minimum', 'le hashprice reste entre 20 et 35 USD', 20, min(hps), 0.5)
chk('Simulated hashprice, maximum', 'le hashprice reste entre 20 et 35 USD', 35, max(hps), 0.5)
chk('Parity hashprice, minimum', 'toujours sous la parité de la même année (29 à 46 USD)', 29, min(par), 0.5)
chk('Parity hashprice, maximum', 'toujours sous la parité de la même année (29 à 46 USD)', 46, max(par), 0.5)
chk('Maximum ratio hashprice / parity (%)', 'dont il atteint au plus 96 %', 96, max(r['hashprice'] / r['hp_parity'] for k in 'ABCD' for r in res[k]) * 100, 0.5)

# Sections 9 and 13: geography and additional results
for k, src, v in (('B0', cf, 35), ('A', res, 28), ('B', res, 19), ('C', res, 10)):
    chk(f'{k}: U.S. share 2035 (%)', f'| {v} % |', v, g(src[k], 2035, 'us_share') * 100, 0.5)
for k, b, v in (('A', 'A0', '−1,0'), ('B', 'B0', '−9,9'), ('C', 'B0', '−17,0'), ('D', 'D0', '−20,1')):
    chk(f'AI effect {k} vs {b} in 2033 (%)', f'| {v} %', float(v.replace('−', '-').replace(',', '.')), eff(k, b, 2033), 0.05)
for k, v in (('A', 16.1), ('B', 7.1), ('C', 7.1), ('D', 3.7)):
    chk(f'{k}: fee share 2035 (%)', f"| {str(v).replace('.', ',')} % |", v, g(res[k], 2035, 'fee_share') * 100, 0.05)
for y in (2032, 2033, 2034, 2035):
    chk(f'C vs B0 in {y} between −16 and −17%', 'inférieur de 16 à 17 % à un monde sans IA à partir de 2032', 16.5, -eff('C', 'B0', y), 0.55)
chk('D divides hashrate by nearly four by 2035', 'divise le hashrate par près de quatre d’ici 2035', 3.9, 1000 / g(res['D'], 2035, 'H'), 0.1)

# Section 10: security budget
for k in 'ABCD':
    chk(f'{k}: revenue / market cap 2033 (bp), 20–22', 'à 20–22 points en 2033', 21, g(res[k], 2033, 'budget_mcap_bps'), 1.5)
chk('Revenue / market cap 2026 (bp)', 'Il passe de ~82 points de base', 82, g(res['C'], 2026, 'budget_mcap_bps'), 0.5)
holds('Revenue below 50 bp of market cap in all scenarios from 2029', 'nos scénarios passent tous sous ce plancher après 2028', max(r['budget_mcap_bps'] for k in 'ABCD' for r in res[k] if r['year'] >= 2029) < 50)
holds('Hashprice below parity every year', 'toujours sous la parité de la même année', all(r['hashprice'] < r['hp_parity'] for k in 'ABCD' for r in res[k]))
holds('No scenario recovers USD 17 bn before 2035', 'il reste sous son niveau de 2025 jusqu’en 2035', max(r['revenue'] for k in 'ABCD' for r in res[k]) < 17.04e9)
chk('Fees: 16% in 2035 (A)', 'leur part atteint 16 % en 2035 (A), 7 % (B, C) et moins de 4 % (D)', 16, g(res['A'], 2035, 'fee_share') * 100, 0.5)

# Section 11: attack cost
chk('Attack capital cost 2026 (USD bn)', '| 26,1 (départ) | 2,16 % (départ) | 16,9 (départ) |', 26.1, g(res['C'], 2026, 'attack_capex') / 1e9, 0.05)
chk('Attack capital cost / market cap 2026 (%)', '| 26,1 (départ) | 2,16 % (départ) | 16,9 (départ) |', 2.16, g(res['C'], 2026, 'attack_capex_mcap') * 100, 0.005)
chk('Attack energy cost 2026 (USD m/day)', '| 26,1 (départ) | 2,16 % (départ) | 16,9 (départ) |', 16.9, g(res['C'], 2026, 'attack_flow_day') / 1e6, 0.05)
for k, src, lab, v29, v33, ratio, flow in (('A', res, 'A Coexistence', 17.0, 14.3, 0.46, 9.6), ('B', res, 'B Migration partielle', 15.0, 10.0, 0.44, 7.6),
                                           ('C', res, 'C Migration massive', 14.3, 9.2, 0.40, 7.8), ('D', res, 'D Stress systémique', 11.3, 5.0, 0.44, 4.2),
                                           ('B0', cf, 'Contrefactuel B0 (sans IA)', 16.1, 11.1, 0.49, 7.4)):
    f = lambda x, d=1: f'{x:.{d}f}'.replace('.', ',')
    row = f'| {lab} | {f(v29)} | {f(v33)} | {f(ratio, 2)} % | {f(flow)} |'
    chk(f'{k}: attack capital cost 2029 (USD bn)', row, v29, g(src[k], 2029, 'attack_capex') / 1e9, 0.05)
    chk(f'{k}: attack capital cost 2033 (USD bn)', row, v33, g(src[k], 2033, 'attack_capex') / 1e9, 0.05)
    chk(f'{k}: attack capital cost / market cap 2033 (%)', row, ratio, g(src[k], 2033, 'attack_capex_mcap') * 100, 0.005)
    chk(f'{k}: attack energy cost 2033 (USD m/day)', row, flow, g(src[k], 2033, 'attack_flow_day') / 1e6, 0.05)
gap = g(cf['B0'], 2033, 'attack_capex') - g(res['C'], 2033, 'attack_capex')
chk('AI: attack cost removed in 2033, C (USD bn)', 'L’IA retire 1,9 Md USD de coût d’attaque', 1.9, gap / 1e9, 0.05)
chk('AI: share of the counterfactual (%)', 'soit 17 % du contrefactuel', 17, gap / g(cf['B0'], 2033, 'attack_capex') * 100, 0.5)
chk('AI: share of the fall since 2026 (%)', 'soit environ 11 % de la baisse depuis 2026', 11, gap / (g(res['C'], 2026, 'attack_capex') - g(res['C'], 2033, 'attack_capex')) * 100, 0.5)
chk('B0: fall of the attack cost 2026→2033 (%)', 'baisserait déjà de 57 % d’ici 2033 en B0', 57, (1 - g(cf['B0'], 2033, 'attack_capex') / g(res['C'], 2026, 'attack_capex')) * 100, 0.5)
atk = [g(res[k], 2033, 'attack_capex') / 1e9 for k in 'ABC']
chk('Attack capital cost 2033, minimum A–C (USD bn)', 'à 9–14 Md USD en 2033 dans les scénarios A à C', 9, min(atk), 0.5)
chk('Attack capital cost 2033, maximum A–C (USD bn)', 'à 9–14 Md USD en 2033 dans les scénarios A à C', 14, max(atk), 0.5)

# Section 14: sensitivity and stress tests
chk('Central value C 2035 (EH/s)', 'neuf paramètres variant un à un', 539, b35, 0.5)
for n, (lo, hi) in (('BTC price', (401, 673)), ('ASIC efficiency', (458, 630)), ('Fees per block', (507, 635)),
                    ('Power price', (479, 616)), ('AI power premium', (490, 599)), ('θ', (509, 569)),
                    ('κ', (589, 550)), ('ρ', (530, 548)), ('Converted volume', (530, 548))):
    key = [t for t in torn if n in t][0]
    chk(f'Sensitivity {n} low', 'neuf paramètres variant un à un', lo, torn[key][0], 0.5)
    chk(f'Sensitivity {n} high', 'neuf paramètres variant un à un', hi, torn[key][1], 0.5)
chk('Premium doubled: effect 2035 (%)', 'la doubler retire 9 % de hashrate en 2035, la supprimer en ajoute 11 %', -9, (torn[[t for t in torn if 'premium' in t][0]][0] / b35 - 1) * 100, 0.5)
chk('Premium removed: effect 2035 (%)', 'la doubler retire 9 % de hashrate en 2035, la supprimer en ajoute 11 %', 11, (torn[[t for t in torn if 'premium' in t][0]][1] / b35 - 1) * 100, 0.5)
chk('Reference C 2033 (EH/s)', '| Référence C | 506 | 4,8 | 9,2 | — |', 506, g(res['C'], 2033, 'H'), 0.5)
chk('Reference C revenue 2033 (USD bn)', '| Référence C | 506 | 4,8 | 9,2 | — |', 4.8, g(res['C'], 2033, 'revenue') / 1e9, 0.05)
chk('Reference C attack capital cost 2033', '| Référence C | 506 | 4,8 | 9,2 | — |', 9.2, g(res['C'], 2033, 'attack_capex') / 1e9, 0.05)
for k, h33, r33, a33 in (('S1', 263, '2,4', 4.8), ('S2', 589, '6,0', 10.7), ('S3', 615, '4,8', 11.2), ('S4a', 474, '4,8', 8.6), ('S4b', 537, '4,8', 9.8)):
    snippet = f"| {h33} | {r33} | {str(a33).replace('.', ',')} |"
    chk(f'{k}: hashrate 2033', snippet, h33, g(st[k], 2033, 'H'), 0.5)
    chk(f'{k}: revenue 2033 (USD bn)', snippet, float(r33.replace(',', '.')), g(st[k], 2033, 'revenue') / 1e9, 0.05)
    chk(f'{k}: attack capital cost 2033 (USD bn)', snippet, a33, g(st[k], 2033, 'attack_capex') / 1e9, 0.05)
chk('S2: fee share 2033 (%)', 'les frais dépassent 24 % du revenu en 2033', 24, g(st['S2'], 2033, 'fee_share') * 100, 0.5)
chk('S2: share of the AI effect offset (%)', 'Des frais élevés compensent environ 80 % de l’effet de l’IA', 80,
    (g(st['S2'], 2033, 'H') - g(res['C'], 2033, 'H')) / (g(cf['B0'], 2033, 'H') - g(res['C'], 2033, 'H')) * 100, 1)
chk('S2: hashrate gain 2033 (%)', 'remonte le hashrate 2033 de 16 %', 16, (g(st['S2'], 2033, 'H') / g(res['C'], 2033, 'H') - 1) * 100, 0.5)
chk('S3: back to the B0 level in 2030 (gap, EH/s)', 'Retour au niveau sans IA dès 2030', 0, g(st['S3'], 2030, 'H') - g(cf['B0'], 2030, 'H'), 0.5)
chk('S3: hashrate brought back in 2033 (EH/s)', 'Une correction ramènerait ~110 EH/s en 2033', 110, g(st['S3'], 2033, 'H') - g(res['C'], 2033, 'H'), 2)


# Revised version: non-replaceable sites, scenario matrix, robustness, geography
import copy, itertools
def no_ai(sc):
    s = copy.deepcopy(sc); s['conv'] = [0] * 10; s['prem'] = [0] * 10; s['pgrowth'] = 0.015
    return s
B0r, D0r = run(no_ai(SCEN['B'])), run(no_ai(SCEN['D']))
never = {k: run(SCEN[k], lam=1.0) for k in 'BCD'}
effn = lambda k, b, y: (g(never[k], y, 'H') / g(b, y, 'H') - 1) * 100
chk('C without replacement: effect 2033 (%)', 'l’effet de l’IA en 2033 passe de −17 % à −32 % en C (−20 % en B, −47 % en D)', -32, effn('C', B0r, 2033), 0.5)
chk('B without replacement: effect 2033 (%)', 'l’effet de l’IA en 2033 passe de −17 % à −32 % en C (−20 % en B, −47 % en D)', -20, effn('B', B0r, 2033), 0.5)
chk('D without replacement: effect 2033 (%)', 'l’effet de l’IA en 2033 passe de −17 % à −32 % en C (−20 % en B, −47 % en D)', -47, effn('D', D0r, 2033), 0.5)
chk('C without replacement: attack capital cost 2033 (USD bn)', 'le coût d’attaque de C tombe à 7,5 Md USD au lieu de 9,2', 7.5, g(never['C'], 2033, 'attack_capex') / 1e9, 0.05)
holds('C without replacement: parity reached in 2034', 'jusqu’à la parité avec l’IA en 2034',
     next(x['year'] for x in never['C'] if x['hashprice'] >= x['hp_parity']) == 2034)
holds('Summary: effect roughly doubles without replacement', 'sinon l’effet de l’IA double à peu près (−32 % en C en 2033)',
     1.7 < effn('C', B0r, 2033) / ((g(res['C'], 2033, 'H') / g(cf['B0'], 2033, 'H') - 1) * 100) < 2.1)
PRICE = {'bear': SCEN['D']['price'], 'stagnant': [60000] * 10, 'moderate': SCEN['B']['price'], 'bull': SCEN['A']['price']}
FEES = {'near zero': [0.02] + [0.005] * 9, 'moderate': SCEN['B']['fee'], 'high': [f if y < 2030 else 0.25 for f, y in zip(SCEN['B']['fee'], YEARS)]}
ENER = {'stable': (0.015, [0] * 10), 'rising': (0.025, SCEN['C']['prem']), 'tension': (0.035, [2 * x for x in SCEN['C']['prem']])}
CONV = {'rev': [0, 40, 50, -30, -30, -30, 0, 0, 0, 0], 'partial': SCEN['B']['conv'], 'massive': SCEN['C']['conv']}
grid = []
for pr, fe, en, cv, lam in itertools.product(PRICE, FEES, ENER, CONV, (0.0, 1.0)):
    r = run(dict(price=PRICE[pr], fee=FEES[fe], conv=CONV[cv], pgrowth=ENER[en][0], prem=ENER[en][1]), lam=lam)
    grid.append((pr, fe, en, cv, lam, g(r, 2033, 'H'), g(r, 2033, 'attack_capex')))
y = np.log([x[5] for x in grid]) if False else None
import math
lh = [math.log(x[5]) for x in grid]; mu = sum(lh) / len(lh); tot = sum((v - mu) ** 2 for v in lh)
def share(i, levels):
    ss = 0.0
    for lv in levels:
        vals = [lh[j] for j, x in enumerate(grid) if x[i] == lv]
        ss += len(vals) * (sum(vals) / len(vals) - mu) ** 2
    return ss / tot * 100
for i, levels, txt, v in ((0, PRICE, 'la trajectoire du prix explique 78 % de la variance du logarithme du hashrate 2033', 78), (2, ENER, 'l’électricité 7 %', 7),
                          (3, CONV, 'les conversions 5 %', 5), (1, FEES, 'les frais 4 %', 4), (4, (0.0, 1.0), 'le remplacement 3 %', 3)):
    chk(f'Matrix: variance share, factor {i}', txt, v, share(i, levels), 0.5)
stress = [x for x in grid if x[6] < 5e9]
chk('Matrix: combinations below USD 5 bn', 'Le coût d’attaque passe sous 5 Md USD dans 31 combinaisons', 31, len(stress), 0)
holds('Matrix: all with a flat or falling price', 'toutes à prix stable ou baissier', all(x[0] in ('bear', 'stagnant') for x in stress))
noai = [g(run(dict(price=PRICE[p], fee=FEES[f], conv=[0] * 10, pgrowth=0.015, prem=[0] * 10)), 2033, 'attack_capex') for p in PRICE for f in FEES]
holds('Matrix: never without AI', 'et jamais sans IA', min(noai) >= 5e9)
chk('Matrix: 216 combinations', 'Sur 216 combinaisons', 216, len(grid), 0)
geo = [(uc, ue, g(run(SCEN['C'], us_conv=uc, us_entry=ue), 2035, 'us_share'), g(run(SCEN['B'], us_conv=uc, us_entry=ue), 2035, 'us_share'),
        g(run(no_ai(SCEN['B']), us_conv=uc, us_entry=ue), 2035, 'us_share')) for uc in (0.6, 0.8, 1.0) for ue in (0.10, 0.25, 0.40)]
for idx, lab, lo, hi in ((2, 'C', 0, 19), (3, 'B', 12, 25), (4, 'B0', 33, 36)):
    snippet = 'la part US 2035 va de 0 à 19 % en C et de 12 à 25 % en B, contre 33 à 36 % sans IA'
    chk(f'Geography: U.S. share 2035 {lab}, minimum', snippet, lo, min(x[idx] for x in geo) * 100, 0.5)
    chk(f'Geography: U.S. share 2035 {lab}, maximum', snippet, hi, max(x[idx] for x in geo) * 100, 0.5)
ks = [(kv, (g(run(SCEN['C'], kappa=kv), 2033, 'H') / g(run(no_ai(SCEN['B']), kappa=kv), 2033, 'H') - 1) * 100) for kv in (0.10, 0.21, 0.38, 0.54, 0.80)]
chk('κ: smallest effect C 2033', 'de −14,8 % à −17,0 % en 2033 pour κ entre 0,10 et 0,80', -14.8, max(v for _, v in ks), 0.05)
chk('κ: largest effect C 2033', 'de −14,8 % à −17,0 % en 2033 pour κ entre 0,10 et 0,80', -17.0, min(v for _, v in ks), 0.05)


# Version 3: two replacement regimes in the summary, alternative thresholds
nev = {k: run(SCEN[k], lam=1.0) for k in 'ABCD'}
base_k = {'A': run(no_ai(SCEN['A'])), 'B': B0r, 'C': B0r, 'D': D0r}
for k, v in (('A', -4), ('B', -20), ('C', -32), ('D', -47)):
    chk(f'Summary: effect without replacement {k} 2033 (%)', '−4 %, −20 %, −32 % et −47 % s’ils ne le sont pas', v,
        (g(nev[k], 2033, 'H') / g(base_k[k], 2033, 'H') - 1) * 100, 0.5)
for thr, txt in ((3e9, 'Le constat tient avec un seuil de 3 Md USD'),):
    below = [x for x in grid if x[6] < thr]
    holds('Threshold USD 3 bn: flat or falling price only, never without AI', txt,
         all(x[0] in ('bear', 'stagnant') for x in below) and min(noai) >= thr)
holds('Threshold USD 10 bn: half of the price-fee cells below it without AI', 'la moitié des combinaisons de prix et de frais passent sous le seuil même sans IA',
     sum(v < 10e9 for v in noai) == 6 and len(noai) == 12)

print(f"\n{sum(checks)}/{len(checks)} figures match")
raise SystemExit(0 if all(checks) else 1)
