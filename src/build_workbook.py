"""Build the Excel workbook of the model (formulas, editable blue inputs). Run after scenario_summary.py."""
import json, copy
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.comments import Comment
from openpyxl.utils import get_column_letter
from model import *
from paths import RESULTS, WORKBOOK

AN = json.load(open(RESULTS / 'scenario_summary.json'))
F = 'Arial'
BLUE = Font(name=F, color='0000FF', size=10)
BLACK = Font(name=F, color='000000', size=10)
GREEN = Font(name=F, color='008000', size=10)
BOLD = Font(name=F, bold=True, size=10)
TITLE = Font(name=F, bold=True, size=13)
HDR_FILL = PatternFill('solid', start_color='DDE3EA')
KEY_FILL = PatternFill('solid', start_color='FFFF00')
WRAP = Alignment(wrap_text=True, vertical='top')
thin = Side(style='thin', color='BBBBBB')

wb = Workbook()

# ---------------- Read me ----------------
ws = wb.active; ws.title = 'Read me'
lines = [
 ('AI versus Bitcoin mining: network security model, 2027–2035', TITLE),
 ('Version of 30 November 2026. Modelling assumptions, not forecasts.', BLACK),
 ('', BLACK),
 ('Colour code: blue text = editable assumption; black = formula; green = link to another sheet; yellow fill = key assumption.', BLACK),
 ('Edit only the blue cells (Parameters sheet and input columns C to F of the Scenario sheets). Everything else recalculates.', BLACK),
 ('The Sensitivity and Stress tests sheets hold fixed results produced by the Python scripts (src/model.py, src/scenario_summary.py); they do not recalculate.', BLACK),
 ('The workbook reproduces the central case of the paper (converted sites replaceable, lambda = 0); the no-replacement regime is in the Python code only.', BLACK),
 ('', BLACK),
 ('Equations', BOLD),
 ('(1) Miner revenue R = N × (s + f) × P   [N = blocks per year, s = average subsidy, f = fees per block, P = average price]', BLACK),
 ('(2) Full cost of the marginal entrant c = e × 8.76 × u × p / 1000 × (1 + o) + k × CRF(r, L)   [USD per TH/s per year]', BLACK),
 ('(3) Equilibrium hashrate H* = θ × R / c   (free entry: costs absorb a share θ of revenue)', BLACK),
 ('(4) Hashrate H(t) = H(t−1) + κ × (H*(t) − H(t−1)) − (1 − ρ) × Conv(t)', BLACK),
 ('(5) AI parity hashprice HP* = (V_AI + c × 10^6 / e) / (365 × 1000 / e)   [V_AI = economic margin of a gross MW leased to AI]', BLACK),
 ('(6) Parity BTC price P* = HP* × H × 1000 / (144 × (s + f))', BLACK),
 ('(7) Attack capital cost = 51/49 × H × k_attack(2026) × k(t)/k(2026)   [calibrated on CCAF, Oct. 2026]', BLACK),
 ('(8) Attack energy cost per day = 51/49 × H × e × 24 × p / 10^6', BLACK),
 ('', BLACK),
 ('Main calibration sources', BOLD),
 ('CCAF, Funding Bitcoin’s Future (Oct. 2026): https://www.jbs.cam.ac.uk/wp-content/uploads/2026/10/ccaf-2026-funding-bitcoins-future.pdf', BLACK),
 ('Hashrate Index, Weekly Roundup, 23 Nov. 2026: https://beta.hashrateindex.com/blog/hashrate-index-roundup-november-23-2026/', BLACK),
 ('Hashrate Index, Global Hashrate Heatmap Q4 2026: https://hashrateindex.com/blog/global-hashrate-heatmap-update-q4-2026-c/', BLACK),
 ('Riot Platforms, Q3 2026 results (Corsicana): https://www.riotplatforms.com/riot-platforms-reports-third-quarter-2026-financial-results-and-strategic-highlights/', BLACK),
 ('Galaxy, Helios Phase I (133 MW IT on ~200 gross MW): https://www.galaxy.com/newsroom/galaxy-completes-phase-i-of-its-helios-data-center-campus', BLACK),
 ('Blockhead, miners in Q3 2026 (Core Scientific: 485 MW billed, over USD 700 m annualized): https://www.blockhead.co/2026/11/11/bitcoin-miners-q3-three-majors-earn-most-of-their-revenue-from-ai-while-others-sell-bitcoin-to-fund-the-pivot/', BLACK),
 ('Voica et al., Energies 19(2) 338 (conversion costs, densities): https://www.mdpi.com/1996-1073/19/2/338', BLACK),
]
for i, (t, f) in enumerate(lines, 1):
    c = ws.cell(row=i, column=1, value=t); c.font = f
ws.column_dimensions['A'].width = 150

# ---------------- Parameters ----------------
P = wb.create_sheet('Parameters')
P['A1'] = 'Global parameters'; P['A1'].font = TITLE
hdr = ['Parameter', 'Unit', 'Value', 'Source or rationale']
for j, h in enumerate(hdr, 1):
    c = P.cell(row=3, column=j, value=h); c.font = BOLD; c.fill = HDR_FILL
params = [
 ('N_BLOCKS', 'Blocks per year', 'blocks', N_BLOCKS, '144 × 365'),
 ('THETA', 'Share of revenue absorbed by costs in equilibrium (θ)', 'fraction', THETA, 'Assumption: 10% inframarginal rent'),
 ('KAPPA', 'Adjustment speed of hashrate (κ)', 'per year', KAPPA, 'Estimated: monthly error-correction model 2014-2026 (paper, section 4); 95% CI 0.17-0.54'),
 ('RHO', 'Share of hashrate on converted sites relocated within the year (ρ)', 'fraction', RHO, 'Assumption: machines resold or redeployed'),
 ('E0', 'Efficiency of the marginal entrant, 2026', 'J/TH', E0, 'S21 Pro/XP class (13.5–15 J/TH)'),
 ('E_IMPROVE', 'Annual efficiency gain', '%/yr', E_IMPROVE, 'Assumption; Bitdeer already at 9.45 J/TH (Q3 2026)'),
 ('K0', 'Price of efficient ASICs, 2026', 'USD/TH', K0, 'Hashrate Index ~15 USD/TH (<19 J/TH); Bitmain promotions at 3–8 USD/TH'),
 ('K_DECLINE', 'Annual decline of the ASIC price', '%/yr', K_DECLINE, 'Assumption'),
 ('OPEX', 'Other cash costs, share of power costs', '%', OPEX_UPLIFT, 'CCAF: power = 81.1% of cash costs'),
 ('UPTIME', 'Uptime', '%', UPTIME, 'Assumption'),
 ('L_ASIC', 'ASIC life', 'years', L_ASIC, 'CleanSpark depreciates over 3 years; 4 years used'),
 ('R_ASIC', 'Cost of capital, mining', '%', R_ASIC, 'Assumption'),
 ('CRF_ASIC', 'ASIC capital recovery factor', 'fraction', None, 'Formula'),
 ('P0', 'Power price of the marginal miner, 2026', 'USD/MWh', 45.0, 'CCAF: median 0.045 USD/kWh (2025 survey)'),
 ('K_ATK', 'Cost of acquiring hashrate for an attacker, 2026', 'USD/TH', K_ATTACK_2026, 'Calibrated on CCAF: USD 24.58 bn for 943 EH/s × 51/49 (4 Oct. 2026)'),
 ('H0', 'Starting hashrate (end of Nov. 2026)', 'EH/s', H0, 'Hashrate Index: 1,033 EH/s (7-day mean, 23 Nov.); rounded'),
 ('H_US0', 'Starting U.S. hashrate', 'EH/s', H_US0, 'Hashrate Index Q4 2026: 35.6% of 1,000 EH/s'),
 ('US_CONV', 'Share of conversions located in the United States', '%', US_CONV, 'Assumption'),
 ('US_ENTRY', 'Share of new entry located in the United States', '%', 0.25, 'Assumption (growth outside the U.S.: Russia, Pakistan, Paraguay)'),
 ('SUPPLY0', 'BTC in circulation, end of 2026', 'BTC', SUPPLY_2026, '19,687,500 at block 840,000 + ~137,000 blocks × 3.125'),
 ('', '', '', None, ''),
 ('LEASE', 'AI rent (triple-net lease)', 'USD/kW IT/month', AI['lease'], 'Riot Corsicana ~165; Core Scientific ~120'),
 ('IT_RATIO', 'MW of IT capacity per gross MW', 'fraction', AI['it_ratio'], 'Galaxy Helios: 133 MW IT on ~200 gross MW'),
 ('AI_OPEX', 'Non-power operating costs, AI', '% of rent', AI['opex'], 'Assumption'),
 ('AI_CAPEX', 'Conversion capex per MW IT', 'USD m', AI['capex_it'], 'Riot: ~6 USD m per MW IT (powered land), ~12 for Tier 3'),
 ('AI_R', 'Cost of capital, AI', '%', AI['r'], 'Assumption'),
 ('AI_N', 'Lease term', 'years', AI['n'], 'Observed leases of 15–20 years'),
 ('CRF_AI', 'AI capital recovery factor', 'fraction', None, 'Formula'),
 ('AI_NET', 'AI economic margin per gross MW (V_AI)', 'USD/yr', None, 'Formula: net rent − capex annuity'),
 ('LEASE_BE', 'Break-even AI rent (V_AI = 0)', 'USD/kW IT/month', None, 'Formula'),
]
REF = {}
r0 = 4
for i, (key, lab, unit, val, src) in enumerate(params):
    r = r0 + i
    if not key:
        continue
    P.cell(row=r, column=1, value=lab).font = BLACK
    P.cell(row=r, column=2, value=unit).font = BLACK
    P.cell(row=r, column=4, value=src).font = BLACK
    REF[key] = f"'Parameters'!$C${r}"
    c = P.cell(row=r, column=3, value=val)
    c.font = BLUE
    if unit in ('%', '%/yr', '% of rent'):
        c.number_format = '0.0%'
    elif key in ('SUPPLY0', 'N_BLOCKS'):
        c.number_format = '#,##0'
    else:
        c.number_format = '#,##0.00'
    if key in ('THETA', 'P0', 'LEASE', 'AI_CAPEX'):
        c.fill = KEY_FILL
def setf(key, formula, fmt):
    r = int(REF[key].split('$')[-1]); c = P.cell(row=r, column=3, value=formula); c.font = BLACK; c.number_format = fmt
setf('CRF_ASIC', f"={REF['R_ASIC']}/(1-(1+{REF['R_ASIC']})^(-{REF['L_ASIC']}))", '0.0000')
setf('CRF_AI', f"={REF['AI_R']}/(1-(1+{REF['AI_R']})^(-{REF['AI_N']}))", '0.0000')
setf('AI_NET', f"={REF['LEASE']}*12*1000*{REF['IT_RATIO']}*(1-{REF['AI_OPEX']})-{REF['AI_CAPEX']}*1000000*{REF['IT_RATIO']}*{REF['CRF_AI']}", '$#,##0;($#,##0);-')
setf('LEASE_BE', f"={REF['AI_CAPEX']}*1000000*{REF['CRF_AI']}/(12*1000*(1-{REF['AI_OPEX']}))", '0.0')
for col, w in zip('ABCD', (58, 16, 14, 90)):
    P.column_dimensions[col].width = w

# ---------------- Scenarios ----------------
COLS = ['Year', 'n', 'Average BTC price (USD)', 'Fees (BTC/block)', 'AI conversions (EH/s)', 'AI power premium (USD/MWh)',
        'Average subsidy (BTC/block)', 'Miner revenue (USD)', 'Fee share', 'Marginal efficiency (J/TH)',
        'ASIC price (USD/TH)', 'Marginal power price (USD/MWh)', 'Full cost (USD/TH/yr)', 'Equilibrium hashrate H* (EH/s)',
        'Hashrate H (EH/s)', 'U.S. hashrate (EH/s)', 'U.S. share', 'Hashprice (USD/PH/day)', 'AI parity hashprice (USD/PH/day)',
        'AI parity BTC price (USD)', 'BTC in circulation', 'Market cap (USD)', 'Revenue / market cap (bp)',
        'Attack capital cost (USD)', 'Attack capital cost / market cap', 'Attack energy cost (USD/day)']
FMT = {3: '$#,##0', 4: '0.000', 5: '#,##0;(#,##0);-', 6: '0.0', 7: '0.00000', 8: '$#,##0', 9: '0.0%', 10: '0.00',
       11: '0.00', 12: '0.0', 13: '0.00', 14: '#,##0', 15: '#,##0', 16: '#,##0', 17: '0.0%', 18: '0.0', 19: '0.0',
       20: '$#,##0', 21: '#,##0', 22: '$#,##0', 23: '0.0', 24: '$#,##0', 25: '0.00%', 26: '$#,##0'}

def scen_sheet(title, sc, desc):
    S = wb.create_sheet(title)
    S['A1'] = title + ' — ' + desc; S['A1'].font = TITLE
    S['A3'] = 'Annual growth of the marginal power price'; S['A3'].font = BLACK
    S['C3'] = sc['pgrowth']; S['C3'].font = BLUE; S['C3'].number_format = '0.0%'; S['C3'].fill = KEY_FILL
    PG = '$C$3'
    S['A4'] = 'Columns C to F: scenario assumptions (blue). Column G: protocol (halvings around April 2028 and April 2032, weighted annual average).'
    S['A4'].font = BLACK
    HR = 6
    for j, h in enumerate(COLS, 1):
        c = S.cell(row=HR, column=j, value=h); c.font = BOLD; c.fill = HDR_FILL; c.alignment = WRAP
    S.row_dimensions[HR].height = 54
    for i, y in enumerate(YEARS):
        r = HR + 1 + i
        prev = r - 1
        S.cell(row=r, column=1, value=str(y)).font = BLACK
        S.cell(row=r, column=2, value=i).font = BLACK
        for col, val in ((3, sc['price'][i]), (4, sc['fee'][i]), (5, sc['conv'][i]), (6, sc['prem'][i]), (7, SUBSIDY[y])):
            S.cell(row=r, column=col, value=val).font = BLUE
        f = {}
        f[8] = f"={REF['N_BLOCKS']}*(G{r}+D{r})*C{r}"
        f[9] = f"=D{r}/(G{r}+D{r})"
        f[10] = f"={REF['E0']}*(1-{REF['E_IMPROVE']})^B{r}"
        f[11] = f"={REF['K0']}*(1-{REF['K_DECLINE']})^B{r}"
        f[12] = f"={REF['P0']}*(1+{PG})^B{r}+F{r}"
        f[13] = f"=J{r}*8.76*{REF['UPTIME']}*L{r}/1000*(1+{REF['OPEX']})+K{r}*{REF['CRF_ASIC']}"
        f[14] = f"={REF['THETA']}*H{r}/M{r}/1000000"
        if i == 0:
            f[15] = f"={REF['H0']}"
            f[16] = f"={REF['H_US0']}"
            f[21] = f"={REF['SUPPLY0']}"
        else:
            f[15] = f"=MAX(O{prev}+{REF['KAPPA']}*(N{r}-O{prev})-(1-{REF['RHO']})*E{r},50)"
            f[16] = (f"=MIN(MAX(P{prev}+IF({REF['KAPPA']}*(N{r}-O{prev})>=0,{REF['US_ENTRY']}*{REF['KAPPA']}*(N{r}-O{prev}),"
                     f"P{prev}/O{prev}*{REF['KAPPA']}*(N{r}-O{prev}))-{REF['US_CONV']}*E{r},0),O{r})")
            f[21] = f"=U{prev}+{REF['N_BLOCKS']}*G{r}"
        f[17] = f"=P{r}/O{r}"
        f[18] = f"=144*(G{r}+D{r})*C{r}/(O{r}*1000)"
        f[19] = f"=({REF['AI_NET']}+M{r}*1000000/J{r})/(365*1000/J{r})"
        f[20] = f"=S{r}*O{r}*1000/(144*(G{r}+D{r}))"
        f[22] = f"=C{r}*U{r}"
        f[23] = f"=H{r}/V{r}*10000"
        f[24] = f"=51/49*O{r}*1000000*{REF['K_ATK']}*K{r}/{REF['K0']}"
        f[25] = f"=X{r}/V{r}"
        f[26] = f"=51/49*O{r}*1000000*J{r}*24/1000*L{r}/1000"
        for col, form in f.items():
            S.cell(row=r, column=col, value=form).font = BLACK
        for col, fm in FMT.items():
            S.cell(row=r, column=col).number_format = fm
    for j in range(1, len(COLS) + 1):
        S.column_dimensions[get_column_letter(j)].width = 15
    S.freeze_panes = 'C7'
    return S

DESC = {'A': 'Coexistence', 'B': 'Partial migration', 'C': 'Massive migration', 'D': 'Systemic stress'}
for k in 'ABCD':
    scen_sheet(f'Scenario {k}', SCEN[k], DESC[k])
def no_ai(sc):
    s = copy.deepcopy(sc); s['conv'] = [0]*10; s['prem'] = [0]*10; s['pgrowth'] = 0.015; return s
scen_sheet('Counterfactual B0', no_ai(SCEN['B']), 'prices and fees of B, no AI (reference for the AI effect in B and C)')
scen_sheet('Counterfactual D0', no_ai(SCEN['D']), 'prices and fees of D, no AI (reference for the AI effect in D)')

# ---------------- Summary ----------------
Sy = wb.create_sheet('Summary', 1)
Sy['A1'] = 'Scenario summary (links to the Scenario sheets)'; Sy['A1'].font = TITLE
rowmap = {y: 7 + i for i, y in enumerate(YEARS)}
metrics = [('Hashrate (EH/s)', 'O', '#,##0'), ('Miner revenue (USD)', 'H', '$#,##0'), ('Fee share', 'I', '0.0%'),
           ('U.S. share of hashrate', 'Q', '0.0%'), ('Attack capital cost (USD)', 'X', '$#,##0'),
           ('Attack capital cost / market cap', 'Y', '0.00%'), ('AI parity BTC price (USD)', 'T', '$#,##0')]
r = 3
for name, col, fm in metrics:
    Sy.cell(row=r, column=1, value=name).font = BOLD
    for j, y in enumerate(YEARS):
        c = Sy.cell(row=r, column=2 + j, value=str(y)); c.font = BOLD; c.fill = HDR_FILL
    for k_i, sname in enumerate(['Scenario A', 'Scenario B', 'Scenario C', 'Scenario D', 'Counterfactual B0', 'Counterfactual D0']):
        rr = r + 1 + k_i
        Sy.cell(row=rr, column=1, value=sname).font = BLACK
        for j, y in enumerate(YEARS):
            c = Sy.cell(row=rr, column=2 + j, value=f"='{sname}'!{col}{rowmap[y]}")
            c.font = GREEN; c.number_format = fm
    r += 8
Sy.cell(row=r, column=1, value='AI effect on hashrate (vs counterfactual at the same prices)').font = BOLD
for j, y in enumerate(YEARS):
    c = Sy.cell(row=r, column=2 + j, value=str(y)); c.font = BOLD; c.fill = HDR_FILL
for k_i, (sname, base) in enumerate((('Scenario B', 'Counterfactual B0'), ('Scenario C', 'Counterfactual B0'), ('Scenario D', 'Counterfactual D0'))):
    rr = r + 1 + k_i
    Sy.cell(row=rr, column=1, value=f'{sname} vs {base}').font = BLACK
    for j, y in enumerate(YEARS):
        c = Sy.cell(row=rr, column=2 + j, value=f"='{sname}'!O{rowmap[y]}/'{base}'!O{rowmap[y]}-1")
        c.font = GREEN; c.number_format = '0.0%;-0.0%;-'
Sy.column_dimensions['A'].width = 40
for j in range(2, 12):
    Sy.column_dimensions[get_column_letter(j)].width = 15

# ---------------- Parity thresholds ----------------
Se = wb.create_sheet('Parity thresholds')
Se['A1'] = 'Parity in 2027: hashprice and BTC price at which a mining MW earns as much as a MW leased to AI'; Se['A1'].font = TITLE
Se['A2'] = 'Mining cost and efficiency in 2027 from Scenario C (row 2027). Parity before the halving: s = 3.125 + 0.02; after: s = 1.5625 + 0.03; reference hashrate 1,000 EH/s.'
Se['A2'].font = BLACK
Se['A3'] = 'Reference hashrate (EH/s)'; Se['C3'] = 1000; Se['C3'].font = BLUE
heads = ['Rent (USD/kW IT/month)', 'Capex (USD m/MW IT)', 'V_AI (USD/gross MW/yr)', 'Parity hashprice (USD/PH/day)', 'Parity BTC price before halving (USD)', 'Parity BTC price after halving (USD)']
for j, h in enumerate(heads, 1):
    c = Se.cell(row=5, column=j, value=h); c.font = BOLD; c.fill = HDR_FILL; c.alignment = WRAP
Se.row_dimensions[5].height = 42
rr = 6
for lease in (100, 140, 180):
    for capex in (6, 8, 12):
        Se.cell(row=rr, column=1, value=lease).font = BLUE
        Se.cell(row=rr, column=2, value=capex).font = BLUE
        Se.cell(row=rr, column=3, value=f"=A{rr}*12*1000*{REF['IT_RATIO']}*(1-{REF['AI_OPEX']})-B{rr}*1000000*{REF['IT_RATIO']}*{REF['CRF_AI']}").number_format = '$#,##0;($#,##0);-'
        Se.cell(row=rr, column=4, value=f"=(C{rr}+'Scenario C'!M8*1000000/'Scenario C'!J8)/(365*1000/'Scenario C'!J8)").number_format = '0.0'
        Se.cell(row=rr, column=5, value=f"=D{rr}*$C$3*1000/(144*(3.125+0.02))").number_format = '$#,##0'
        Se.cell(row=rr, column=6, value=f"=D{rr}*$C$3*1000/(144*(1.5625+0.03))").number_format = '$#,##0'
        for col in (3, 4, 5, 6):
            Se.cell(row=rr, column=col).font = BLACK
        rr += 1
for col, w in zip('ABCDEF', (18, 16, 20, 22, 26, 26)):
    Se.column_dimensions[col].width = w

# ---------------- Sensitivity (fixed) ----------------
Ss = wb.create_sheet('Sensitivity')
Ss['A1'] = 'Sensitivity analysis: Scenario C, hashrate in 2035 (fixed results from src/scenario_summary.py)'; Ss['A1'].font = TITLE
Ss['A2'] = f"Central value: {AN['b35']:.0f} EH/s. Each row varies one parameter, everything else unchanged."
for j, h in enumerate(['Parameter (low / high)', 'H 2035 low (EH/s)', 'H 2035 high (EH/s)', 'Change, low', 'Change, high'], 1):
    c = Ss.cell(row=4, column=j, value=h); c.font = BOLD; c.fill = HDR_FILL
torn = sorted(AN['torn'], key=lambda t: -abs(t[2] - t[1]))
for i, (n_, a, b) in enumerate(torn):
    rr = 5 + i
    Ss.cell(row=rr, column=1, value=n_).font = BLACK
    Ss.cell(row=rr, column=2, value=round(a, 0)).font = BLUE
    Ss.cell(row=rr, column=3, value=round(b, 0)).font = BLUE
    Ss.cell(row=rr, column=4, value=f"=B{rr}/{AN['b35']:.4f}-1").number_format = '+0%;-0%'
    Ss.cell(row=rr, column=5, value=f"=C{rr}/{AN['b35']:.4f}-1").number_format = '+0%;-0%'
Ss.column_dimensions['A'].width = 48
for col in 'BCDE':
    Ss.column_dimensions[col].width = 18

St = wb.create_sheet('Stress tests')
St['A1'] = 'Stress tests (fixed results from src/scenario_summary.py)'; St['A1'].font = TITLE
for j, h in enumerate(['Test', 'H 2029 (EH/s)', 'H 2033 (EH/s)', 'H 2035 (EH/s)', 'Revenue 2033 (USD)', 'Fee share 2033', 'Attack capital cost 2033 (USD)'], 1):
    c = St.cell(row=3, column=j, value=h); c.font = BOLD; c.fill = HDR_FILL
labels = {'S1': 'S1 — Scenario C with the price halved from 2028', 'S2': 'S2 — Scenario C with fees of 0.25 BTC/block from 2030',
          'S3': 'S3 — Scenario C with an AI correction (30 EH/s per year return in 2029–2031)',
          'S4a': 'S4a — Scenario C without relocation (ρ = 0)', 'S4b': 'S4b — Scenario C with full relocation (ρ = 1)'}
def gv(rows, y, k): return [x for x in rows if x['year'] == y][0][k]
for i, (k, lab) in enumerate(labels.items()):
    rows = AN['stress'][k]; rr = 4 + i
    vals = [lab, gv(rows, 2029, 'H'), gv(rows, 2033, 'H'), gv(rows, 2035, 'H'), gv(rows, 2033, 'revenue'), gv(rows, 2033, 'fee_share'), gv(rows, 2033, 'attack_capex')]
    fm = [None, '#,##0', '#,##0', '#,##0', '$#,##0', '0.0%', '$#,##0']
    for j, (v, f_) in enumerate(zip(vals, fm), 1):
        c = St.cell(row=rr, column=j, value=v); c.font = BLUE if j > 1 else BLACK
        if f_: c.number_format = f_
St.column_dimensions['A'].width = 70
for col in 'BCDEFG':
    St.column_dimensions[col].width = 18

wb.save(WORKBOOK / 'bitcoin_ai_mining_model_2027_2035.xlsx')
print('saved', WORKBOOK / 'bitcoin_ai_mining_model_2027_2035.xlsx')
