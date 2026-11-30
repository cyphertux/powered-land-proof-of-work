"""Extensions requested in review: limited replacement of converted sites, geographic sensitivity,
and a full scenario matrix (price x fees x energy x conversions x replacement).

Writes results/extensions.json, paper/tables/macros_ext.tex, paper/tables/replacement.tex, paper/tables/geo_sens.tex,
paper/tables/anova.tex and paper/figures/fig_riskmatrix.pdf.
"""
import copy, itertools, json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from model import *

from paths import TABLES as TAB, RESULTS as RES, FIGURES as FIG

def g(rows, y, k):
    return [r for r in rows if r['year'] == y][0][k]

def no_ai(sc):
    s = copy.deepcopy(sc); s['conv'] = [0] * 10; s['prem'] = [0] * 10; s['pgrowth'] = 0.015
    return s

B0, D0 = run(no_ai(SCEN['B'])), run(no_ai(SCEN['D']))
base = {'B': B0, 'C': B0, 'D': D0}
out = {}

# ---------- 1. limited replacement ----------
variants = [('free replacement (central)', dict()), ('half not replaceable', dict(lam=0.5)),
            ('not replaceable for 3 years', dict(lam=1.0, repl_delay=3)), ('never replaceable', dict(lam=1.0)),
            ('never replaceable, conversions stop at parity', dict(lam=1.0, stop_at_parity=True))]
rep = []
for k in 'BCD':
    for lab, kw in variants:
        r = run(SCEN[k], **kw)
        first_par = next((x['year'] for x in r if x['hashprice'] >= x['hp_parity']), None)
        rep.append(dict(scen=k, variant=lab, kw=kw, first_parity_year=first_par, cum_conv=sum(x['conv'] for x in r),
                        H33=g(r, 2033, 'H'), H35=g(r, 2035, 'H'),
                        eff33=g(r, 2033, 'H') / g(base[k], 2033, 'H') - 1, eff35=g(r, 2035, 'H') / g(base[k], 2035, 'H') - 1,
                        atk33=g(r, 2033, 'attack_capex'), lost35=g(r, 2035, 'lost'),
                        hp_ratio_max=max(x['hashprice'] / x['hp_parity'] for x in r),
                        hp_ratio_year=[x['year'] for x in r if x['hashprice'] == max(y['hashprice'] for y in r)][0]))
out['replacement'] = rep
R = {(x['scen'], x['variant']): x for x in rep}

# ---------- 2. geographic sensitivity (US share 2035) ----------
geo = []
for uc in (0.6, 0.8, 1.0):
    for ue in (0.10, 0.25, 0.40):
        geo.append(dict(us_conv=uc, us_entry=ue,
                        B=g(run(SCEN['B'], us_conv=uc, us_entry=ue), 2035, 'us_share'),
                        C=g(run(SCEN['C'], us_conv=uc, us_entry=ue), 2035, 'us_share'),
                        B0=g(run(no_ai(SCEN['B']), us_conv=uc, us_entry=ue), 2035, 'us_share')))
out['geo'] = geo

# ---------- 3. scenario matrix ----------
PRICE = {'bear': SCEN['D']['price'], 'stagnant': [60000] * 10, 'moderate': SCEN['B']['price'], 'bull': SCEN['A']['price']}
FEES = {'near zero': [0.02] + [0.005] * 9, 'moderate': SCEN['B']['fee'],
        'high': [f if y < 2030 else 0.25 for f, y in zip(SCEN['B']['fee'], YEARS)]}
ENERGY = {'stable': (0.015, [0] * 10), 'rising': (0.025, SCEN['C']['prem']), 'tension': (0.035, [2 * x for x in SCEN['C']['prem']])}
CONV = {'reversible': [0, 40, 50, -30, -30, -30, 0, 0, 0, 0], 'partial': SCEN['B']['conv'], 'massive': SCEN['C']['conv']}
REPL = {'easy': 0.0, 'impossible': 1.0}
FACTORS = [('price', PRICE), ('fees', FEES), ('energy', ENERGY), ('conversions', CONV), ('replacement', REPL)]

def make(pr, fe, en, cv):
    return dict(price=PRICE[pr], fee=FEES[fe], conv=CONV[cv], pgrowth=ENERGY[en][0], prem=ENERGY[en][1])

grid = []
for pr, fe, en, cv, rp in itertools.product(PRICE, FEES, ENERGY, CONV, REPL):
    r = run(make(pr, fe, en, cv), lam=REPL[rp])
    ref = run(dict(price=PRICE[pr], fee=FEES[fe], conv=[0] * 10, pgrowth=0.015, prem=[0] * 10))
    grid.append(dict(price=pr, fees=fe, energy=en, conversions=cv, replacement=rp,
                     H33=g(r, 2033, 'H'), H35=g(r, 2035, 'H'), atk33=g(r, 2033, 'attack_capex'),
                     atk_mcap33=g(r, 2033, 'attack_capex_mcap'), bps33=g(r, 2033, 'budget_mcap_bps'),
                     eff33=g(r, 2033, 'H') / g(ref, 2033, 'H') - 1, Hmin=min(x['H'] for x in r)))
out['grid_n'] = len(grid)
THR_ATK = 5e9
for x in grid:
    x['stress'] = x['atk33'] < THR_ATK

def anova(metric):
    y = np.log(np.array([x[metric] for x in grid]))
    tot = ((y - y.mean()) ** 2).sum()
    shares = {}
    for name, levels in FACTORS:
        ss = 0.0
        for lv in levels:
            sel = np.array([x[name] == lv for x in grid])
            ss += sel.sum() * (y[sel].mean() - y.mean()) ** 2
        shares[name] = ss / tot
    shares['interactions'] = 1 - sum(shares.values())
    return shares
out['anova_H33'] = anova('H33'); out['anova_atk33'] = anova('atk33')
eff = np.array([x['eff33'] for x in grid if x['conversions'] != 'reversible' or True])
out['stress_share'] = {name: {lv: float(np.mean([x['stress'] for x in grid if x[name] == lv])) for lv in levels} for name, levels in FACTORS}
out['stress_total'] = float(np.mean([x['stress'] for x in grid]))
out['eff33_range'] = [float(min(x['eff33'] for x in grid)), float(max(x['eff33'] for x in grid))]
out['eff33_by_conv_repl'] = {f'{cv}|{rp}': [float(min(x['eff33'] for x in grid if x['conversions'] == cv and x['replacement'] == rp)),
                                             float(max(x['eff33'] for x in grid if x['conversions'] == cv and x['replacement'] == rp))]
                             for cv in CONV for rp in REPL}
out['atk_mcap33_max'] = float(max(x['atk_mcap33'] for x in grid))
out['bps33_max'] = float(max(x['bps33'] for x in grid))
out['stress_with_bull'] = int(sum(x['stress'] for x in grid if x['price'] == 'bull'))
out['stress_without_bear'] = int(sum(x['stress'] for x in grid if x['price'] != 'bear'))
out['grid'] = grid
json.dump(out, open(RES / 'extensions.json', 'w'), indent=1)

# ---------- figure: risk matrix ----------
COLS = [('No AI', dict(energy='stable', conversions=None, replacement='easy')),
        ('Partial,\nrising energy,\nreplacement', dict(energy='rising', conversions='partial', replacement='easy')),
        ('Massive,\nrising energy,\nreplacement', dict(energy='rising', conversions='massive', replacement='easy')),
        ('Massive,\nenergy tension,\nno replacement', dict(energy='tension', conversions='massive', replacement='impossible'))]
rows_lab, mat = [], []
for pr in ('bull', 'moderate', 'stagnant', 'bear'):
    for fe in ('high', 'moderate', 'near zero'):
        rows_lab.append(f'{pr} price, {fe} fees')
        row = []
        for _, c in COLS:
            if c['conversions'] is None:
                r = run(dict(price=PRICE[pr], fee=FEES[fe], conv=[0] * 10, pgrowth=0.015, prem=[0] * 10))
                row.append(g(r, 2033, 'attack_capex') / 1e9)
            else:
                x = [x for x in grid if x['price'] == pr and x['fees'] == fe and x['energy'] == c['energy'] and
                     x['conversions'] == c['conversions'] and x['replacement'] == c['replacement']][0]
                row.append(x['atk33'] / 1e9)
        mat.append(row)
mat = np.array(mat)
out_fig = dict(rows=rows_lab, cols=[c for c, _ in COLS], values=mat.tolist())
json.dump(out_fig, open(RES / 'riskmatrix.json', 'w'), indent=1)
plt.rcParams.update({'font.family': 'serif', 'font.serif': ['DejaVu Serif'], 'mathtext.fontset': 'cm', 'font.size': 8})
fig, ax = plt.subplots(figsize=(6.3, 4.2))
im = ax.imshow(mat, cmap='Blues', aspect='auto', vmin=0, vmax=max(26.1, mat.max()))
for i in range(mat.shape[0]):
    for j in range(mat.shape[1]):
        v = mat[i, j]
        vmax = max(26.1, mat.max())
        ax.text(j, i, f'{v:.1f}', ha='center', va='center', fontsize=7.5, zorder=5,
                color='white' if v > 0.6 * vmax else '#222222', fontweight='bold' if v < THR_ATK / 1e9 else 'normal')
        if v < THR_ATK / 1e9:
            ax.add_patch(plt.Rectangle((j - 0.46, i - 0.42), 0.92, 0.84, fill=False, ec='#b03030', lw=1.1, zorder=4))
ax.set_xticks(range(len(COLS))); ax.set_xticklabels([c for c, _ in COLS], fontsize=7)
ax.set_yticks(range(len(rows_lab))); ax.set_yticklabels(rows_lab, fontsize=7)
for yv in (2.5, 5.5, 8.5):
    ax.axhline(yv, color='white', lw=2.5, zorder=3)
ax.xaxis.tick_top()
ax.tick_params(length=0)
for s in ax.spines.values():
    s.set_visible(False)
cb = fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02)
cb.set_label('Capital cost of a majority attack in 2033 (USD bn)', fontsize=7)
cb.ax.tick_params(labelsize=7)
fig.tight_layout()
fig.savefig(FIG / 'fig_riskmatrix.pdf')

# ---------- macros and tables ----------
M = {}
def mac(n, v): M[n] = v
pct = lambda x, d=1: f'{x * 100:.{d}f}'
for k in 'BCD':
    for lab, tag in (('free replacement (central)', 'Free'), ('half not replaceable', 'Half'), ('not replaceable for 3 years', 'Delay'), ('never replaceable', 'Never'), ('never replaceable, conversions stop at parity', 'Stop')):
        x = R[(k, lab)]
        mac(f'rep{k}{tag}Effthirtythree', pct(-x['eff33'])); mac(f'rep{k}{tag}Effthirtyfive', pct(-x['eff35']))
        mac(f'rep{k}{tag}Atk', f"{x['atk33'] / 1e9:.1f}"); mac(f'rep{k}{tag}Ratio', pct(x['hp_ratio_max'], 0))
mac('repCNeverLost', f"{R[('C', 'never replaceable')]['lost35']:.0f}")
mac('repCNeverParYear', str(R[('C', 'never replaceable')]['first_parity_year']))
mac('repCStopConv', f"{R[('C', 'never replaceable, conversions stop at parity')]['cum_conv']:.0f}")
mac('repDStopConv', f"{R[('D', 'never replaceable, conversions stop at parity')]['cum_conv']:.0f}")
mac('repBStopConv', f"{R[('B', 'never replaceable, conversions stop at parity')]['cum_conv']:.0f}")
gC = [x['C'] for x in geo]; gB = [x['B'] for x in geo]; gB0 = [x['B0'] for x in geo]
mac('geoClo', pct(min(gC), 0)); mac('geoChi', pct(max(gC), 0)); mac('geoBlo', pct(min(gB), 0)); mac('geoBhi', pct(max(gB), 0))
mac('geoBzlo', pct(min(gB0), 0)); mac('geoBzhi', pct(max(gB0), 0))
mac('gridN', str(len(grid)))
mins = [x['Hmin'] for x in grid] + [min(x['H33'], x['H35']) for x in rep]
mac('minHall', f"{min(mins):.0f}")
mac('stopDiff', pct(abs(R[('C', 'never replaceable, conversions stop at parity')]['eff35'] - R[('C', 'never replaceable')]['eff35']), 1))
cs = {k: sum(x['stress'] for x in grid if x['price'] == k) for k in PRICE}
mac('stressNbear', str(cs['bear'])); mac('stressNstagnant', str(cs['stagnant']))
# alternative thresholds for the danger zone
noai_cells = {(pr, fe): g(run(dict(price=PRICE[pr], fee=FEES[fe], conv=[0] * 10, pgrowth=0.015, prem=[0] * 10)), 2033, 'attack_capex')
              for pr in PRICE for fe in FEES}
thr_rows = []
for thr in (3e9, 5e9, 10e9):
    below = [x for x in grid if x['atk33'] < thr]
    thr_rows.append(dict(thr=thr, n=len(below), flat_or_falling=sum(x['price'] in ('bear', 'stagnant') for x in below),
                         rising=sum(x['price'] in ('moderate', 'bull') for x in below),
                         noai=sum(v < thr for v in noai_cells.values())))
out['thresholds'] = thr_rows
for r, tag in zip(thr_rows, ('Three', 'Five', 'Ten')):
    mac(f'thr{tag}N', str(r['n'])); mac(f'thr{tag}Rising', str(r['rising'])); mac(f'thr{tag}Noai', str(r['noai']))
json.dump(out, open(RES / 'extensions.json', 'w'), indent=1)
with open(TAB / 'thresholds_attack.tex', 'w') as f:
    for r in thr_rows:
        f.write(f"{r['thr'] / 1e9:.0f} & {r['n']} & {r['flat_or_falling']} & {r['rising']} & {r['noai']} of 12 \\\\\n")
for name, _ in FACTORS:
    mac('anovaH' + name.replace(' ', ''), pct(out['anova_H33'][name], 0))
    mac('anovaA' + name.replace(' ', ''), pct(out['anova_atk33'][name], 0))
mac('anovaHinteractions', pct(out['anova_H33']['interactions'], 0)); mac('anovaAinteractions', pct(out['anova_atk33']['interactions'], 0))
mac('stressTotal', str(sum(x['stress'] for x in grid)))
mac('stressBear', pct(out['stress_share']['price']['bear'], 0)); mac('stressBull', pct(out['stress_share']['price']['bull'], 0))
mac('stressReplEasy', pct(out['stress_share']['replacement']['easy'], 0)); mac('stressReplNo', pct(out['stress_share']['replacement']['impossible'], 0))
mac('stressWithoutBear', str(out['stress_without_bear']))
mac('effGridGain', pct(out['eff33_range'][1], 0)); mac('effGridLoss', pct(-out['eff33_range'][0], 0))
mac('atkMcapGridMax', pct(out['atk_mcap33_max'], 2))
with open(TAB / 'macros_ext.tex', 'w') as f:
    f.write('% Auto-generated by src/extensions.py -- do not edit by hand\n')
    for k, v in M.items():
        f.write(f'\\newcommand{{\\{k}}}{{{v}}}\n')

NAMES = {'B': 'B Partial', 'C': 'C Massive', 'D': 'D Systemic stress'}
with open(TAB / 'replacement.tex', 'w') as f:
    for k in 'BCD':
        for lab, _ in variants[:4]:
            x = R[(k, lab)]
            first = NAMES[k] if lab == variants[0][0] else ''
            f.write(f"{first} & {lab} & $-{pct(-x['eff33'])}$ & $-{pct(-x['eff35'])}$ & {x['atk33'] / 1e9:.1f} & {pct(x['hp_ratio_max'], 0)} \\\\\n")
        if k != 'D':
            f.write('\\addlinespace\n')
with open(TAB / 'geo_sens.tex', 'w') as f:
    for x in geo:
        f.write(f"{pct(x['us_conv'], 0)}\\% & {pct(x['us_entry'], 0)}\\% & {pct(x['B'], 0)} & {pct(x['C'], 0)} & {pct(x['B0'], 0)} \\\\\n")
LAB = {'price': 'BTC price path (bear, stagnant, +10\\%/yr, +15\\%/yr)', 'fees': 'Fees (near zero, moderate, 0.25 BTC from 2030)',
       'energy': 'Power price (stable, rising, tension)', 'conversions': 'Conversions (reversible, partial, massive)',
       'replacement': 'Replacement of converted sites (easy, impossible)', 'interactions': 'Interactions'}
with open(TAB / 'anova.tex', 'w') as f:
    for name in ['price', 'fees', 'energy', 'conversions', 'replacement', 'interactions']:
        sh = out['stress_share'].get(name)
        rng = '--' if sh is None else f"{pct(min(sh.values()), 0)}--{pct(max(sh.values()), 0)}"
        f.write(f"{LAB[name]} & {pct(out['anova_H33'][name], 0)} & {rng} \\\\\n")
print(json.dumps({k: v for k, v in out.items() if k not in ('grid',)}, indent=1)[:6000])
print(mat.round(1))
