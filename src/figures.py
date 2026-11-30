"""Publication figures (vector PDF) for the paper."""
import json
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

from paths import FIGURES as FIG, RESULTS as RES
sim = json.load(open(RES / 'sim.json'))
YEARS = list(range(2026, 2036))

plt.rcParams.update({
    'font.family': 'serif', 'font.serif': ['DejaVu Serif'], 'mathtext.fontset': 'cm',
    'font.size': 8.5, 'axes.titlesize': 9, 'axes.labelsize': 8.5, 'legend.fontsize': 7.5,
    'xtick.labelsize': 7.5, 'ytick.labelsize': 7.5, 'axes.spines.top': False, 'axes.spines.right': False,
    'axes.linewidth': 0.6, 'xtick.major.width': 0.6, 'ytick.major.width': 0.6, 'lines.linewidth': 1.3,
    'savefig.bbox': 'tight', 'savefig.pad_inches': 0.02, 'pdf.fonttype': 42,
})
ACCENT = '#1f5fa8'; GREYS = {'A': '#4d4d4d', 'B': '#8c8c8c', 'D': '#b3b3b3'}
W = 6.3

def H(key):
    src = sim['res'] if key in sim['res'] else sim['cf']
    return [r['H'] for r in src[key]]

def R(key):
    src = sim['res'] if key in sim['res'] else sim['cf']
    return [r['revenue'] / 1e9 for r in src[key]]

# Figure 1: history 2014-2026
m = pd.read_csv(RES / 'monthly_series.csv', index_col=0, parse_dates=True)
fig, axes = plt.subplots(1, 2, figsize=(W, 2.4))
ax = axes[0]
ax.plot(m.index, m.H_EH, color=ACCENT, label='Hashrate (EH/s)')
ax.set_yscale('log'); ax.set_ylabel('Hashrate (EH/s, log)', color=ACCENT)
ax2 = ax.twinx(); ax2.spines['right'].set_visible(True)
ax2.plot(m.index, m.rev_usd_day / 1e6, color='#555555', lw=1.0, label='Miner revenue (USD m/day)')
ax2.set_yscale('log'); ax2.set_ylabel('Miner revenue (USD m/day, log)', color='#555555')
for d in ('2016-07-09', '2020-05-11', '2024-04-20'):
    ax.axvline(pd.Timestamp(d), color='#999999', lw=0.6, ls=':')
ax.set_title('(a) Hashrate and miner revenue', loc='left')
ax = axes[1]
ax.plot(m.index, m.fee_share * 100, color='#555555', lw=1.0)
ax.axhline(5, color='#999999', lw=0.6, ls='--'); ax.text(m.index[2], 5.6, '5%', fontsize=7, color='#666666')
ax.set_ylabel('Fees, % of miner revenue'); ax.set_title('(b) Fee share of miner revenue', loc='left')
fig.tight_layout(w_pad=3.0)
fig.savefig(FIG / 'fig_history.pdf'); plt.close(fig)

# Figure 2: scenarios with Monte Carlo bands + distribution of the AI effect
mc = sim['mc']
fig, axes = plt.subplots(1, 2, figsize=(W, 3.0), gridspec_kw={'width_ratios': [1.6, 1]})
ax = axes[0]
for key, lab in (('A', 'A Coexistence'), ('B', 'B Partial'), ('D', 'D Stress')):
    ax.plot(YEARS, H(key), color=GREYS[key], lw=1.1, label=lab)
lo = [q[0] for q in mc['Hb_q']]; hi = [q[2] for q in mc['Hb_q']]
ax.fill_between(YEARS, lo, hi, color='#999999', alpha=0.18, lw=0)
ax.plot(YEARS, H('B0'), color='#333333', ls='--', lw=1.1, label='B0 No-AI counterfactual')
lo = [q[0] for q in mc['Hc_q']]; hi = [q[2] for q in mc['Hc_q']]
ax.fill_between(YEARS, lo, hi, color=ACCENT, alpha=0.15, lw=0)
ax.plot(YEARS, H('C'), color=ACCENT, lw=2.0, label='C Massive migration')
for x in (2028.3, 2032.3):
    ax.axvline(x, color='#999999', lw=0.6, ls=':')
ax.text(2028.4, 1120, 'halving', fontsize=6.5, color='#666666'); ax.text(2032.4, 1120, 'halving', fontsize=6.5, color='#666666')
ax.set_ylim(0, 1200); ax.set_ylabel('Hashrate (EH/s)'); ax.set_xticks(YEARS[::1]); ax.set_xticklabels([str(y)[2:] if y > 2026 else '2026' for y in YEARS])
ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.13), frameon=False, ncol=3, fontsize=6.6)
ax.set_title('(a) Hashrate paths; bands: 5–95% Monte Carlo', loc='left')
ax = axes[1]
e = np.load(RES / 'mc_eff33.npy') * 100
ax.hist(e, bins=50, color=ACCENT, alpha=0.75, lw=0)
med = np.median(e); ax.axvline(med, color='#222222', lw=0.9)
ax.text(med + 0.4, ax.get_ylim()[1] * 0.9, f'median −{abs(med):.1f}%', fontsize=7)
ax.set_xlabel('AI effect on 2033 hashrate, C vs B0 (%)'); ax.set_ylabel('Draws')
ax.set_title(f"(b) Distribution, N = {mc['N']:,}", loc='left')
fig.tight_layout(w_pad=1.8)
fig.savefig(FIG / 'fig_scenarios.pdf'); plt.close(fig)

# Figure 3: miner revenue (security budget) by scenario
fig, ax = plt.subplots(figsize=(W * 0.62, 2.5))
ax.axhline(17.04, color='#999999', lw=0.8, ls='--')
ax.text(2026.1, 17.5, 'Observed 2025 revenue: USD 17.0 bn (CCAF)', fontsize=6.8, color='#555555', bbox=dict(fc='white', ec='none', pad=0.5))
ax.plot(YEARS, R('A'), color=GREYS['A'], lw=1.1, label='A')
ax.plot(YEARS, R('B'), color=ACCENT, lw=2.0, label='B and C (identical)')
ax.plot(YEARS, R('D'), color=GREYS['D'], lw=1.1, label='D')
for x in (2028.3, 2032.3):
    ax.plot([x, x], [0, 15.5], color='#999999', lw=0.6, ls=':')
ax.set_ylim(0, 19); ax.set_ylabel('Miner revenue (USD bn per year)')
ax.set_xticks(YEARS); ax.set_xticklabels([str(y)[2:] if y > 2026 else '2026' for y in YEARS])
ax.legend(frameon=False, loc='lower left', fontsize=7)
fig.savefig(FIG / 'fig_revenue.pdf'); plt.close(fig)

# Figure 4: tornado
torn = sim['torn']; base = sim['bC']
labels = [t[0].replace('\\%', '%').replace('$\\times 0$', '×0').replace('$\\times 4$', '×4').replace('$\\times 2$', '×2')
          .replace('$\\times 1.5$', '×1.5').replace('$\\times 0.5$', '×0.5').replace('$-30%$', '−30%').replace('$+30%$', '+30%')
          .replace('$\\theta$', 'θ').replace('$\\kappa$', 'κ').replace('$\\rho$', 'ρ') for t in torn]
fig, ax = plt.subplots(figsize=(W, 2.9))
for i, (t, lab) in enumerate(zip(torn, labels)):
    y = len(torn) - 1 - i
    is_ai = t[0].startswith('AI power') or t[0].startswith('Converted')
    c = ACCENT if is_ai else '#7f7f7f'
    ax.barh(y, t[2] - base, left=base, color=c, alpha=0.45, height=0.6)
    ax.barh(y, t[1] - base, left=base, color=c, alpha=0.95, height=0.6)
    lo_v, hi_v = min(t[1], t[2]), max(t[1], t[2])
    if lo_v < base < hi_v:
        ax.text(lo_v - 6, y, f'{lo_v:.0f}', va='center', ha='right', fontsize=6.8)
        ax.text(hi_v + 6, y, f'{hi_v:.0f}', va='center', ha='left', fontsize=6.8)
    elif lo_v >= base:
        ax.text(hi_v + 6, y, f'{t[1]:.0f} | {t[2]:.0f}', va='center', ha='left', fontsize=6.8)
    else:
        ax.text(lo_v - 6, y, f'{t[1]:.0f} | {t[2]:.0f}', va='center', ha='right', fontsize=6.8)
ax.axvline(base, color='#222222', lw=0.8)
ax.set_yticks(range(len(torn))); ax.set_yticklabels(labels[::-1])
ax.set_xlabel('Scenario C hashrate in 2035 (EH/s); first value in label = dark bar')
ax.set_xlim(330, 760)
ax.text(base + 4, -0.95, f'central value {base:.0f}', ha='left', fontsize=7)
ax.set_ylim(-1.3, len(torn) - 0.5)
fig.savefig(FIG / 'fig_tornado.pdf'); plt.close(fig)
print('figures written')
