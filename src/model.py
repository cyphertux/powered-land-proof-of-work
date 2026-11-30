"""Annual model of Bitcoin mining under AI competition for power sites, 2026-2035.

Every value below is an explicit modelling assumption, not a forecast.
Units: prices in USD, hashrate in EH/s, power prices in USD/MWh, revenues in USD per year.
Equations and calibration: paper, sections 5 and 6.
"""
import json

from paths import RESULTS as OUT

YEARS = list(range(2026, 2036))
N_BLOCKS = 52_560          # blocks per year (144 x 365)
THETA = 0.90               # share of revenue absorbed by costs in equilibrium (10% inframarginal rent)
KAPPA = 0.38               # annual adjustment speed, estimated (monthly error-correction model 2014-2026, paper section 4)
RHO = 0.50                 # share of hashrate on converted sites relocated elsewhere within the year
E0, E_IMPROVE = 15.0, 0.06 # efficiency of the marginal entrant in 2026 (J/TH); annual efficiency gain
K0, K_DECLINE = 15.0, 0.05 # ASIC price in 2026 (USD/TH); annual decline
OPEX_UPLIFT = 0.23         # other cash costs = 23% of power costs (CCAF: power = 81.1% of cash costs)
UPTIME = 0.95
L_ASIC, R_ASIC = 4, 0.10   # ASIC life (years) and cost of capital
K_ATTACK_2026 = 25.04      # USD/TH: reproduces the CCAF benchmark (USD 24.58 bn for 943 EH/s x 51/49, 4 Oct 2026)
H0 = 1000.0                # EH/s at the end of November 2026 (Hashrate Index: ~1,033 EH/s, 7-day mean)
H_US0 = 356.0              # U.S. hashrate, EH/s: 35.6% x 1,000 EH/s (Hashrate Index heatmap, Q4 2026)
US_CONV = 0.80             # share of converted hashrate located in the United States
SUPPLY_2026 = 20_115_000   # BTC in circulation at the end of 2026 (approximate)

# Average subsidy per block (halvings around April 2028 and April 2032, annual averages weight both regimes)
SUBSIDY = {2026: 3.125, 2027: 3.125, 2028: 3.125*3.5/12 + 1.5625*8.5/12,
           2029: 1.5625, 2030: 1.5625, 2031: 1.5625,
           2032: 1.5625*3.5/12 + 0.78125*8.5/12, 2033: 0.78125, 2034: 0.78125, 2035: 0.78125}

def crf(r, n):
    """Capital recovery factor: annuity per unit of capital at rate r over n years."""
    return r / (1 - (1 + r) ** -n)

CRF_ASIC = crf(R_ASIC, L_ASIC)

# AI economics per gross MW (triple-net colocation lease: the tenant pays for power)
AI = dict(lease=140.0,   # USD per kW of IT capacity per month (Riot Corsicana ~165; Core Scientific ~120)
          it_ratio=0.70, # MW of IT capacity per gross MW (Galaxy Helios: 133/200)
          opex=0.08,     # non-power operating costs, share of rent
          capex_it=8.0,  # conversion capex, USD million per MW IT (Riot: ~6 on powered land, ~12 for Tier 3)
          r=0.10, n=15)

def ai_net_per_mw(p=AI):
    """Annual economic margin of one gross MW leased to an AI tenant (V_AI in the paper), USD."""
    rent = p['lease'] * 12 * 1000 * p['it_ratio']          # USD per year per gross MW
    noi = rent * (1 - p['opex'])
    capex = p['capex_it'] * 1e6 * p['it_ratio']
    return noi - capex * crf(p['r'], p['n'])

SCEN = {
 'A': dict(name='Coexistence',
           price=[60000, 65000, 74750, 85960, 98860, 113690, 130740, 150350, 172900, 198840],
           fee=[0.02, 0.025, 0.03, 0.04, 0.05, 0.06, 0.08, 0.10, 0.12, 0.15],
           conv=[0, 25, 15, 10, 5, 5, 5, 5, 5, 5],
           pgrowth=0.015, prem=[0]*10),
 'B': dict(name='Partial migration',
           price=[60000, 62000, 68200, 75020, 82520, 90770, 99850, 109840, 120820, 132900],
           fee=[0.02, 0.02, 0.025, 0.03, 0.035, 0.04, 0.045, 0.05, 0.055, 0.06],
           conv=[0, 30, 35, 30, 25, 20, 15, 10, 10, 5],
           pgrowth=0.02, prem=[0, 1, 2, 3.5, 5, 5, 5, 5, 5, 5]),
 'C': dict(name='Massive migration',
           price=[60000, 62000, 68200, 75020, 82520, 90770, 99850, 109840, 120820, 132900],
           fee=[0.02, 0.02, 0.025, 0.03, 0.035, 0.04, 0.045, 0.05, 0.055, 0.06],
           conv=[0, 40, 50, 50, 40, 30, 20, 15, 10, 5],
           pgrowth=0.025, prem=[0, 2, 4, 6, 8, 10, 10, 10, 10, 10]),
 'D': dict(name='Systemic stress',
           price=[60000, 55000, 48000, 45000, 47250, 49610, 52090, 54700, 57430, 60300],
           fee=[0.02, 0.018, 0.015, 0.015, 0.018, 0.02, 0.022, 0.025, 0.025, 0.03],
           conv=[0, 40, 50, 50, 40, 30, 20, 15, 10, 5],
           pgrowth=0.025, prem=[0, 2, 4, 6, 8, 10, 10, 10, 10, 10]),
}

def run(sc, theta=THETA, kappa=KAPPA, rho=RHO, e_improve=E_IMPROVE, k_decline=K_DECLINE,
        p0=45.0, conv_mult=1.0, ai=AI, lam=0.0, repl_delay=None, us_conv=US_CONV, us_entry=0.25,
        stop_at_parity=False):
    """Simulate one scenario and return one dict per year.

    lam: share of converted sites that cannot be replaced at comparable cost (0 = free replacement).
    repl_delay: years during which a converted site stays irreplaceable (None = permanently).
    The lost capacity lowers the equilibrium target from the year after the conversion.
    stop_at_parity: no new conversion in the year after one in which the hashprice reached AI parity.
    """
    rows = []
    convs = []
    H, H_us = H0, H_US0
    supply = SUPPLY_2026
    ai_net = ai_net_per_mw(ai)
    for i, y in enumerate(YEARS):
        P, f, s = sc['price'][i], sc['fee'][i], SUBSIDY[y]
        n = y - 2026
        e = E0 * (1 - e_improve) ** n
        k = K0 * (1 - k_decline) ** n
        p = p0 * (1 + sc['pgrowth']) ** n + sc['prem'][i]
        # full cost of the marginal entrant per TH/s and year
        c_elec = e * 8.76 * UPTIME * p / 1000 * (1 + OPEX_UPLIFT)  # e W per TH/s x 8,760 h -> kWh; p in USD/MWh
        c_cap = k * CRF_ASIC
        c = c_elec + c_cap
        R = N_BLOCKS * (s + f) * P
        H_star = theta * R / c / 1e6             # EH/s (1 EH/s = 1e6 TH/s)
        conv = sc['conv'][i] * conv_mult
        if stop_at_parity and rows and rows[-1]['hashprice'] >= rows[-1]['hp_parity']:
            conv = min(conv, 0.0)                    # mining matches AI: no further conversion pays
        past = convs if repl_delay is None else convs[max(0, len(convs) - repl_delay):]
        lost = lam * (1 - rho) * sum(past)          # non-replaceable capacity (EH/s) from past conversions
        convs.append(conv)
        if i > 0:
            dH_adj = kappa * (H_star - lost - H)
            H_new = max(H + dH_adj - (1 - rho) * conv, 50.0)
            # geography: a share us_conv of conversions is in the U.S.; positive net entry is
            # a share us_entry American; exits are spread in proportion to current shares
            share_us = H_us / H
            if dH_adj >= 0:
                H_us_new = H_us + us_entry * dH_adj - us_conv * conv
            else:
                H_us_new = H_us + share_us * dH_adj - us_conv * conv
            H_us_new = max(H_us_new, 0.0)
            H, H_us = H_new, min(H_us_new, H_new)
            supply += N_BLOCKS * s
        mcap = P * supply
        hp = 144 * (s + f) * P / (H * 1000)       # hashprice, USD per PH/s per day
        # parity: hashprice at which one MW earns the same in mining as under an AI lease
        ph_per_mw = 1000 / e
        mining_cost_mw = c * 1e6 / e
        hp_star = (ai_net + mining_cost_mw) / (365 * ph_per_mw)
        p_star = hp_star * H * 1000 / (144 * (s + f))   # BTC price at parity, at current hashrate
        attack_capex = 51 / 49 * H * 1e6 * K_ATTACK_2026 * (k / K0)
        attack_flow_day = 51 / 49 * H * 1e6 * e * 24 / 1000 * p / 1000   # USD per day (attacker's power)
        rows.append(dict(year=y, price=P, subsidy=round(s, 5), fee=f,
                         fee_share=f / (s + f), revenue=R, fee_rev=N_BLOCKS * f * P,
                         power_price=p, eff=e, asic_k=k, cost_th=c, H_star=H_star,
                         conv=conv, H=H, H_us=H_us, us_share=H_us / H, hashprice=hp,
                         hp_parity=hp_star, price_parity=p_star,
                         budget_mcap_bps=R / mcap * 1e4, mcap=mcap,
                         attack_capex=attack_capex, attack_capex_mcap=attack_capex / mcap,
                         attack_flow_day=attack_flow_day, ai_net_mw=ai_net, lost=lost))
    return rows

if __name__ == '__main__':
    out = {}
    for key, sc in SCEN.items():
        out[key] = run(sc)
    print('AI margin, USD per gross MW per year:', round(ai_net_per_mw()))
    for key, rows in out.items():
        print('\n==', key, SCEN[key]['name'])
        print('year  P      R($bn) fee%  p$/MWh c$/TH  H*    H     US%   HP   HP*  P*      attackCap($bn) cap/mcap  flow$m/d')
        for r in rows:
            print(f"{r['year']} {r['price']:>7.0f} {r['revenue']/1e9:6.2f} {r['fee_share']*100:5.1f} {r['power_price']:6.1f} {r['cost_th']:5.2f} {r['H_star']:6.0f} {r['H']:6.0f} {r['us_share']*100:5.1f} {r['hashprice']:5.1f} {r['hp_parity']:5.1f} {r['price_parity']:8.0f} {r['attack_capex']/1e9:7.1f} {r['attack_capex_mcap']*100:6.2f}% {r['attack_flow_day']/1e6:6.1f}")
    json.dump(out, open(OUT / 'model_scenarios.json', 'w'), indent=1)
