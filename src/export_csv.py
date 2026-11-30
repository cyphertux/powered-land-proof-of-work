"""Export model results as CSV files in data/generated/ (run after scenario_summary.py)."""
import csv, json
from model import AI, ai_net_per_mw
from paths import RESULTS, GENERATED

an = json.load(open(RESULTS / 'scenario_summary.json'))

NAMES = {'A': 'A Coexistence', 'B': 'B Partial migration', 'C': 'C Massive migration', 'D': 'D Systemic stress',
         'B0': 'B0 No-AI counterfactual (prices of B and C)', 'D0': 'D0 No-AI counterfactual (prices of D)',
         'A0': 'A0 No-AI counterfactual (prices of A)'}
COLS = [('year', 'year'), ('price', 'btc_price_usd'), ('subsidy', 'subsidy_btc_per_block'), ('fee', 'fees_btc_per_block'),
        ('fee_share', 'fee_share_of_revenue'), ('revenue', 'miner_revenue_usd'), ('power_price', 'marginal_power_price_usd_mwh'),
        ('eff', 'entrant_efficiency_j_th'), ('asic_k', 'asic_price_usd_th'), ('cost_th', 'full_cost_usd_per_th_year'),
        ('H_star', 'equilibrium_hashrate_eh_s'), ('conv', 'ai_conversions_eh_s'), ('H', 'hashrate_eh_s'), ('H_us', 'us_hashrate_eh_s'),
        ('us_share', 'us_share'), ('hashprice', 'hashprice_usd_ph_day'), ('hp_parity', 'ai_parity_hashprice_usd_ph_day'),
        ('price_parity', 'ai_parity_btc_price_usd'), ('mcap', 'market_cap_usd'), ('budget_mcap_bps', 'revenue_to_market_cap_bp'),
        ('attack_capex', 'attack_capital_cost_usd'), ('attack_capex_mcap', 'attack_capital_cost_to_market_cap'),
        ('attack_flow_day', 'attack_energy_cost_usd_per_day')]

with open(GENERATED / 'annual_scenarios.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['scenario'] + [c for _, c in COLS])
    for key, rows in list(an['res'].items()) + list(an['cf'].items()):
        for r in rows:
            w.writerow([NAMES[key]] + [round(r[k], 6) if isinstance(r[k], float) else r[k] for k, _ in COLS])

with open(GENERATED / 'sensitivity_scenario_c_2035.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['parameter_low_high', 'hashrate_2035_low_eh_s', 'hashrate_2035_high_eh_s', 'central_value_eh_s'])
    for n, a, b in sorted(an['torn'], key=lambda t: -abs(t[2] - t[1])):
        w.writerow([n, round(a, 1), round(b, 1), round(an['b35'], 1)])

LAB = {'S1': 'S1 Scenario C, price halved from 2028', 'S2': 'S2 Scenario C, fees of 0.25 BTC per block from 2030',
       'S3': 'S3 Scenario C, AI correction: 90 EH/s of sites return to mining in 2029-2031, premium removed',
       'S4a': 'S4a Scenario C, no relocation (rho = 0)', 'S4b': 'S4b Scenario C, full relocation (rho = 1)'}
with open(GENERATED / 'stress_tests.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['test', 'year', 'hashrate_eh_s', 'miner_revenue_usd', 'fee_share_of_revenue', 'attack_capital_cost_usd'])
    for k, rows in an['stress'].items():
        for r in rows:
            w.writerow([LAB[k], r['year'], round(r['H'], 1), round(r['revenue']), round(r['fee_share'], 5), round(r['attack_capex'])])

# Parity matrix for 2027 (marginal miner's cost of scenario C)
c27 = [r for r in an['res']['C'] if r['year'] == 2027][0]
e, c = c27['eff'], c27['cost_th']
with open(GENERATED / 'parity_thresholds_2027.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['ai_rent_usd_kw_it_month', 'ai_capex_musd_per_mw_it', 'ai_margin_usd_per_gross_mw_year', 'parity_hashprice_usd_ph_day',
                'parity_btc_price_before_halving_usd_1000ehs', 'parity_btc_price_after_halving_usd_1000ehs'])
    for lease in (100, 140, 180):
        for capex in (6, 8, 12):
            p = dict(AI); p['lease'] = lease; p['capex_it'] = capex
            v = ai_net_per_mw(p)
            hp = (v + c * 1e6 / e) / (365 * 1000 / e)
            w.writerow([lease, capex, round(v), round(hp, 2), round(hp * 1e6 / (144 * 3.145)), round(hp * 1e6 / (144 * 1.5925))])
print('CSV files written to', GENERATED)
