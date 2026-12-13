"""Figures de la phase 2 (stratégies), générées à partir de reports/strategie/resultats/."""
from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import stats  # noqa: E402

from . import strategies as S  # noqa: E402
from .figures import BASE, CAT, GRID, INK, INK2, _finish, _fr, _frdate, _style  # noqa: E402
from .phase2 import CACHE, FEATURE_LABELS, FIG, RES  # noqa: E402

SRC = "Source : archives des résultats FDJ (tirages 5/49, 2008-2026) ; calculs lotoforensics."
COL = {"A": CAT[0], "B": CAT[1], "C": CAT[2], "D": CAT[3], "E": CAT[4], "T": INK2}
BLUE, RED, NEUTRAL = "#2370cd", "#c93434", "#efefef"


def _rd(name):
    p = RES / name
    if p.suffix == ".json":
        return json.loads(p.read_text(encoding="utf-8"))
    return pd.read_csv(p)


def _save(fig, name, title, subtitle="", note=SRC):
    return _finish(fig, name, title, subtitle, note=note, outdir=FIG)




def fig_ic():
    ic = _rd("ic_caracteristiques.csv")
    tr = ic[ic.periode.str.startswith("apprentissage")].set_index(["cible", "caracteristique"])
    te = ic[ic.periode.str.startswith("test")].set_index(["cible", "caracteristique"])
    keys = list(te.index)
    fig, ax = plt.subplots(figsize=(9.2, 8.6))
    y = np.arange(len(keys))[::-1]
    ax.axvspan(-1.96, 1.96, color="#f3f3f3", zorder=0, lw=0)
    for x in (-3.0, 3.0):
        ax.axvline(x, color=INK2, ls=(0, (4, 3)), lw=1.2, zorder=1)
    ax.axvline(0, color=BASE, lw=1, zorder=1)
    for yy, k in zip(y, keys):
        a = tr.z.get(k, np.nan)
        b = te.z.get(k, np.nan)
        ax.plot([a, b], [yy, yy], color=GRID, lw=2, zorder=2)
    ax.scatter([tr.z.get(k, np.nan) for k in keys], y, s=46, color=CAT[0], zorder=3, edgecolor="white", lw=1.5,
               label="apprentissage 2012-2017 (817 tirages)")
    ax.scatter([te.z.get(k, np.nan) for k in keys], y, s=46, color=CAT[1], zorder=4, edgecolor="white", lw=1.5,
               label="test 2017-2026 (1 529 tirages)")
    ax.set_yticks(y, [FEATURE_LABELS.get(k[1], k[1]) for k in keys], fontsize=8.5)
    ax.set_xlim(-4, 4)
    ax.set_xlabel("écart réduit z du rang centile des numéros tirés (0 = aucun pouvoir prédictif)")
    ax.text(0, len(keys) - 0.2, "zone du hasard (|z| < 1,96)", ha="center", va="bottom", fontsize=8, color=INK2)
    ax.text(3.05, len(keys) - 0.2, "seuil Holm ≈ 3", ha="left", va="bottom", fontsize=8, color=INK2)
    ax.grid(axis="y", visible=False)
    ax.legend(loc="lower left", bbox_to_anchor=(0, -0.13), ncol=2, fontsize=8.5)
    best = te.p_holm.min()
    return _save(fig, "s1_caracteristiques.png", "Aucune caractéristique passée ne prédit les numéros suivants",
                 "Chaque point mesure si les numéros classés en tête par une caractéristique calculée avant le tirage "
                 f"sortent plus souvent que les autres. Plus petite p corrigée (Holm) sur la période de test : "
                 f"{_fr(best, '.2f')}.")


def fig_cumul():
    cum = _rd("backtest_cumul.csv").set_index("t")
    env = _rd("backtest_enveloppe.csv").set_index("t")
    h = S.load_history()
    dates = pd.to_datetime(h.meta.date.iloc[cum.index.to_numpy()].to_numpy())
    fig, ax = plt.subplots(figsize=(9.2, 5.0))
    ax.fill_between(dates, env.q005, env.q995, color="#eeeeee", lw=0, label="99 % des portefeuilles aléatoires")
    ax.fill_between(dates, env.q025, env.q975, color="#dcdcdc", lw=0, label="95 % des portefeuilles aléatoires")
    ax.axhline(0, color=BASE, lw=1)
    ends = []
    for code in ["A", "B", "C", "D", "E", "T"]:
        if code not in cum:
            continue
        ls = (0, (4, 3)) if code == "T" else "-"
        ax.plot(dates, cum[code], color=COL[code], lw=1.6 if code != "T" else 1.4, ls=ls, label=None)
        ends.append((cum[code].iat[-1], code))
    ends.sort()
    last = dates[-1]
    y0, y1 = ax.get_ylim()
    gap = 0.05 * (y1 - y0)
    ypos = []
    for v, code in ends:
        yy = v if not ypos else max(v, ypos[-1] + gap)
        ypos.append(yy)
        ax.text(last + pd.Timedelta(days=40), yy, code, color=COL[code], fontsize=9.5, fontweight="bold", va="center")
    ax.set_xlim(dates[0], last + pd.Timedelta(days=200))
    ax.set_ylabel("bons numéros cumulés au-delà de l'attendu")
    handles = [plt.Line2D([], [], color=COL[c], lw=2, ls=(0, (4, 3)) if c == "T" else "-") for c in "ABCDET"]
    leg1 = ax.legend(handles, ["A fréquences", "B retards", "C associations", "D diversification", "E peu jouées",
                               "T témoin"], ncol=6, loc="upper left", fontsize=8, handlelength=1.6,
                     bbox_to_anchor=(0, 1.02), columnspacing=1.0)
    ax.add_artist(leg1)
    ax.legend(loc="lower left", fontsize=8)
    return _save(fig, "s2_backtest_cumul.png", "Hors échantillon, toutes les stratégies restent dans l'enveloppe du hasard",
                 "Backtest chronologique 2017-2026 (1 529 tirages, une grille par stratégie et par tirage, émise avant "
                 "chaque bloc de 5 tirages). Enveloppes : 2 000 portefeuilles d'une grille uniforme par tirage.")


def fig_params():
    t = _rd("backtest_parametres.csv")
    man = _rd("phase2_manifest.json")
    chosen = set(man["chosen"].values())
    fig, ax = plt.subplots(figsize=(7.6, 5.6))
    for i, code in enumerate("ABC"):
        q = t[t.code == code]
        ax.scatter(q.M_apprentissage, q.M_test, s=60, color=CAT[i], edgecolor="white", lw=1.5, zorder=3,
                   label={"A": "A fréquences récentes", "B": "B retards et déficits", "C": "C associations"}[code])
        for r in q.itertuples():
            if r.spec in chosen:
                ax.scatter([r.M_apprentissage], [r.M_test], s=180, facecolor="none", edgecolor=INK, lw=1.4, zorder=4)
    ax.axhline(S.MU0, color=INK2, ls=(0, (4, 3)), lw=1.2)
    ax.axvline(S.MU0, color=INK2, ls=(0, (4, 3)), lw=1.2)
    lo = min(t.M_apprentissage.min(), t.M_test.min()) - 0.01
    hi = max(t.M_apprentissage.max(), t.M_test.max()) + 0.01
    ax.plot([lo, hi], [lo, hi], color=GRID, lw=1.5, zorder=1)
    ax.text(hi, hi, " même score", fontsize=8, color=INK2, va="bottom", ha="right")
    ax.set_xlim(lo, hi)
    ax.set_ylim(lo, hi)
    ax.text(lo + 0.001, S.MU0 + 0.0008, "25/49 (hasard)", fontsize=8, color=INK2, va="bottom")
    r = np.corrcoef(t.M_apprentissage, t.M_test)[0, 1]
    ax.set_xlabel("bons numéros par grille, apprentissage 2012-2017")
    ax.set_ylabel("bons numéros par grille, test 2017-2026")
    ax.legend(loc="upper left", fontsize=8.5)
    ax.text(0.98, 0.04, f"corrélation entre les deux périodes : {_fr(r, '.2f')}\ncercle noir : réglage retenu",
            transform=ax.transAxes, ha="right", va="bottom", fontsize=8.5, color=INK2)
    return _save(fig, "s3_parametres.png", "Le meilleur réglage d'hier ne prédit pas celui de demain",
                 f"{len(t)} réglages des stratégies A, B et C. Le classement obtenu sur 2012-2017 ne se retrouve pas "
                 "sur 2017-2026 : les écarts observés en apprentissage sont du bruit.")


def fig_r5():
    det = _rd("r5_detecteur.csv")
    h = S.load_history()
    d = pd.to_datetime(det.date)
    fig, ax = plt.subplots(figsize=(9.2, 4.6))
    exp = S.DETECT_WINDOW * S.P_OVERLAP2
    crit = int(stats.binom.isf(S.DETECT_ALPHA, S.DETECT_WINDOW, S.P_OVERLAP2)) + 1
    on = det.actif.to_numpy()
    ax.fill_between(d, 0, 1, where=on, transform=ax.get_xaxis_transform(), color="#fdebd9", lw=0,
                    label="sentinelle allumée")
    ax.plot(d, det.x, color=CAT[0], lw=1.8, label="paires consécutives à ≥ 2 numéros communs (312 derniers tirages)")
    ax.axhline(exp, color=INK2, ls=(0, (4, 3)), lw=1.2)
    ax.text(1.005, exp, f"attendu\n{_fr(exp, '.1f')}", fontsize=8, color=INK2, va="center",
            transform=ax.get_yaxis_transform())
    ax.axhline(crit, color=RED, ls=(0, (2, 2)), lw=1.2)
    ax.text(1.005, crit, f"seuil\n{crit} (p < 0,01)", fontsize=8, color=RED, va="center",
            transform=ax.get_yaxis_transform())
    reg = h.meta.regime.to_numpy()
    for rg in ("R5", "R6", "R7"):
        i = int(np.flatnonzero(reg == rg)[0])
        x = pd.Timestamp(h.meta.date.iat[i])
        ax.axvline(x, color=BASE, lw=1)
        ax.text(x, 0.98, f" {rg}", transform=ax.get_xaxis_transform(), fontsize=8.5, color=INK2, va="top")
    ax.set_ylim(10, max(det.x.max() + 6, crit + 8))
    ax.set_ylabel("nombre de paires")
    ax.legend(loc="upper left", bbox_to_anchor=(0, -0.1), ncol=2, fontsize=8.5)
    return _save(fig, "s4_r5_sentinelle.png", "Le signal R5, suivi en temps réel, arrive trop tard et s'éteint trop tard",
                 "Fenêtre glissante de 312 tirages. La sentinelle (test binomial unilatéral) ne s'allume qu'en août 2018 "
                 "et reste allumée jusqu'en avril 2020, bien après la disparition de l'effet en mars 2019.")


def fig_popularite():
    st = _rd("etat_actuel_numeros.csv")
    v = st.jeu_relatif.to_numpy() * 100
    fig, ax = plt.subplots(figsize=(9.2, 4.4))
    cols = [BLUE if x < 100 else RED for x in v]
    ax.bar(st.numero, v - 100, bottom=100, color=cols, width=0.72, zorder=3)
    ax.axhline(100, color=INK2, lw=1)
    ax.axvline(31.5, color=INK2, ls=(0, (4, 3)), lw=1.2)
    ax.text(31.6, ax.get_ylim()[1], " 31 : plus grand jour du mois", fontsize=8, color=INK2, va="top")
    ax.set_xticks(range(1, 50, 2))
    ax.set_xlim(0.3, 49.7)
    ax.set_xlabel("numéro")
    ax.set_ylabel("taux de jeu estimé (100 = moyenne)")
    ax.grid(axis="x", visible=False)
    ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=BLUE), plt.Rectangle((0, 0), 1, 1, color=RED)],
              labels=["moins joué que la moyenne", "plus joué que la moyenne"], loc="lower left", fontsize=8.5)
    return _save(fig, "s5_popularite.png", "Les joueurs évitent les numéros au-delà de 31",
                 "Popularité de chaque numéro estimée à partir des nombres de gagnants publiés (2008-2026) : un tirage "
                 "riche en numéros populaires a plus de gagnants à 3 bons numéros qu'à 2.")


def fig_multiplicateurs():
    mh = _rd("popularite_multiplicateurs.csv")
    fig, ax = plt.subplots(figsize=(8.6, 4.8))
    w = 0.26
    labels = {"m2": "2 bons numéros (rangs 7-8)", "m3": "3 bons numéros (rangs 5-6)", "m4": "4 bons numéros (rangs 3-4)"}
    for i, c in enumerate(("m2", "m3", "m4")):
        x = mh.hauts + (i - 1) * (w + 0.02)
        ax.bar(x, mh[c], width=w, color=CAT[i], label=labels[c], zorder=3)
    ax.axhline(1, color=INK2, lw=1.2, ls=(0, (4, 3)))
    for r in mh.itertuples():
        ax.text(r.hauts, -0.02, f"{r.n} tirages", ha="center", va="top", fontsize=8, color=INK2,
                transform=ax.get_xaxis_transform())
    ax.set_xticks(mh.hauts, [f"{k}" for k in mh.hauts])
    ax.tick_params(axis="x", pad=16)
    ax.set_xlabel("numéros supérieurs à 31 dans le tirage")
    ax.set_ylabel("rapport observé / rapport si jeu uniforme")
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper left", fontsize=8.5)
    return _save(fig, "s6_multiplicateurs.png", "Un tirage de numéros hauts paie jusqu'à 1,5 fois plus",
                 "Mesure directe, sans modèle, sur 1 529 tirages 2017-2026 : rapport de chaque rang rapporté à ce qu'il "
                 "serait si les joueurs choisissaient leurs numéros au hasard. Le groupe à 5 numéros hauts ne compte "
                 "que 6 tirages.")


def fig_calibration():
    wf = pd.read_csv(CACHE / "popularite_predictions.csv")
    r5 = S.load_history().index_of("R5")
    q = wf[(wf.t >= r5)].replace([np.inf, -np.inf], np.nan).dropna(subset=["pred", "u2"])
    a = q.groupby("regime").pred.transform(lambda s: s - s.mean())
    b = q.groupby("regime").u2.transform(lambda s: s - s.mean())
    r = np.corrcoef(a, b)[0, 1]
    slope = (a * b).sum() / (a * a).sum()
    fig, ax = plt.subplots(figsize=(7.4, 5.4))
    ax.scatter(a, b, s=10, color=CAT[0], alpha=0.45, lw=0, zorder=3)
    xx = np.linspace(a.min(), a.max(), 10)
    ax.plot(xx, slope * xx, color=INK, lw=1.6, zorder=4)
    ax.plot(xx, 1.49 * xx, color=CAT[1], lw=1.4, ls=(0, (4, 3)), zorder=4)
    ax.text(0.03, 0.95, f"corrélation hors échantillon : {_fr(r, '.2f')}\npente mesurée : {_fr(slope, '.2f')} "
            f"(théorie : 1,49, tirets orange)", transform=ax.transAxes, va="top", fontsize=8.5, color=INK)
    ax.set_xlabel("popularité prédite avant le tirage (modèle estimé sur le passé)")
    ax.set_ylabel("popularité mesurée u₂ (gagnants à 2 bons numéros)")
    return _save(fig, "s7_calibration.png", "La popularité estimée sur le passé prédit les gagnants des tirages suivants",
                 "Chaque point est un tirage de 2017-2026 ; le modèle est réestimé avant chaque bloc de 5 tirages avec "
                 "les seuls tirages antérieurs. Niveaux propres à chaque régime retirés.")


def fig_puissance():
    fig, ax = plt.subplots(figsize=(8.6, 4.8))
    n = np.unique(np.round(np.logspace(np.log10(5), np.log10(5000), 200)))
    for g, c, lab in ((1, CAT[0], "1 grille par tirage et par stratégie"), (10, CAT[1], "10 grilles par tirage")):
        m = S.mde(n, g, 5) / S.MU0 * 100
        ax.plot(n, m, color=c, lw=2, label=lab)
    for x in (5, 156, 312):
        ax.axvline(x, color=GRID, lw=1.2, zorder=0)
        ax.text(x, 0.02, {5: " 5 tirages (ce bloc)", 156: " 1 an", 312: " 2 ans (horizon)"}[x],
                transform=ax.get_xaxis_transform(), va="bottom", fontsize=8, color=INK2)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_yticks([2, 5, 10, 20, 50, 100, 200], ["2 %", "5 %", "10 %", "20 %", "50 %", "100 %", "200 %"])
    ax.set_xticks([5, 10, 30, 100, 300, 1000, 3000], ["5", "10", "30", "100", "300", "1 000", "3 000"])
    ax.minorticks_off()
    ax.set_xlabel("nombre de tirages observés")
    ax.set_ylabel("avantage minimal détectable")
    ax.legend(loc="upper right", fontsize=8.5)
    return _save(fig, "s8_puissance.png", "Cinq tirages ne permettent de détecter qu'un avantage énorme",
                 "Écart relatif de bons numéros détectable avec 80 % de puissance (test unilatéral, Bonferroni sur 5 "
                 "stratégies, risque global 5 %). Courbe à 10 grilles : grilles supposées sans numéro commun.")


def make_all() -> list[str]:
    _style()
    out = []
    for f in (fig_ic, fig_cumul, fig_params, fig_r5, fig_popularite, fig_multiplicateurs, fig_calibration,
              fig_puissance):
        out.append(f())
    print(f"figures phase 2 : {len(out)}")
    return out
