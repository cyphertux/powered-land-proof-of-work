"""Phase 2 : stratégies de sélection, backtest chronologique, protocole prospectif et grilles pré-enregistrées.

  python -m lotoforensics strategie        # analyses, backtest, figures, rapport et grilles du prochain bloc

Tout est recalculé à partir de data/processed/ (base consolidée de la phase 1). Les grilles du prochain bloc
sont écrites dans reports/strategie/grilles_preenregistrees.json avec leur empreinte SHA-256 : ce fichier doit
être publié (commit horodaté) avant le premier tirage du bloc.
"""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from . import __version__
from . import popularity as pop
from . import strategies as S
from .config import RAW, REPORTS

OUT = REPORTS / "strategie"
RES = OUT / "resultats"
FIG = OUT / "figures"
CACHE = RES / "cache"          # détail par tirage du backtest (non versionné : dérivé des rapports FDJ)

# Prochains tirages principaux (lundi, mercredi, samedi), vérifiés le 13/12/2026 ; le Grand Loto de Noël du
# vendredi 25/12/2026 est un tirage spécial hors protocole.
NEXT_DRAWS = ["2026-12-14", "2026-12-16", "2026-12-19", "2026-12-21", "2026-12-23"]
JOURS = {0: "lundi", 1: "mardi", 2: "mercredi", 3: "jeudi", 4: "vendredi", 5: "samedi", 6: "dimanche"}
CODES = ["A", "B", "C", "D", "E"]
NOMS = {"A": "A · fréquences récentes pondérées", "B": "B · numéros en retard et en déficit",
        "C": "C · associations et dépendance sérielle", "D": "D · diversification du portefeuille",
        "E": "E · combinaisons peu jouées (popularité)", "T": "T · témoin uniforme"}
CODE_FILES = ("strategies.py", "popularity.py", "phase2.py")
H_HORIZON = 312       # analyse principale : 312 tirages (2 ans)
H_FUTILITE = 156      # point d'arrêt pour futilité (1 an)
H_E1 = 30             # test du mécanisme de popularité (E1)
ALPHA = 0.05
E_THRESHOLD = len(CODES) / ALPHA   # e-valeur à franchir (Bonferroni sur les e-valeurs) pour un arrêt anticipé


FEATURE_LABELS = {
    "freq_50": "fréquence, 50 derniers tirages", "freq_100": "fréquence, 100 derniers", "freq_250": "fréquence, 250 derniers",
    "freq_500": "fréquence, 500 derniers", "freq_tout": "fréquence depuis 2008", "ewma_10": "moyenne exponentielle (10)",
    "ewma_50": "moyenne exponentielle (50)", "ewma_200": "moyenne exponentielle (200)", "retard": "retard (tirages depuis la sortie)",
    "repetition_t-1": "sorti au tirage précédent", "repetition_t-2": "sorti il y a 2 tirages",
    "voisins_t-1": "voisin (±1) d'un numéro précédent", "association_t-1": "associé aux numéros précédents",
    "transition_t-1": "transition depuis le tirage précédent", "meme_jour_100": "fréquence, même jour de semaine",
    "second_tirage_t-1": "sorti au second tirage précédent",
    "chance_freq_50": "Chance : fréquence (50)", "chance_freq_250": "Chance : fréquence (250)",
    "chance_freq_tout": "Chance : fréquence depuis 2008", "chance_ewma_50": "Chance : moyenne exponentielle",
    "chance_retard": "Chance : retard", "chance_repetition": "Chance : même que le précédent",
    "chance_transition": "Chance : transition",
}
STRUCT_LABELS = {"somme": "somme des numéros", "etendue": "étendue (plus grand − plus petit)",
                 "impairs": "nombre d'impairs", "petits_1_24": "numéros de 1 à 24", "consecutifs": "paires consécutives",
                 "dizaines_distinctes": "dizaines distinctes", "chance": "numéro Chance"}


def fr_date(iso: str) -> str:
    y, m, d = iso[:10].split("-")
    return f"{d}/{m}/{y}"


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def code_fingerprint() -> dict:
    base = Path(__file__).resolve().parent
    return {f: sha256_file(base / f) for f in CODE_FILES}


def data_fingerprint(h: S.History) -> dict:
    sums = RAW / "SHA256SUMS"
    return {"dernier_tirage": h.meta.date.iat[-1], "tirages_5_49": int(h.n),
            "sha256_SHA256SUMS": sha256_file(sums) if sums.exists() else None}


# ====================================================================== état actuel (descriptif)
def current_state(h: S.History, F: S.Features, pm: pop.PopModel) -> pd.DataFrame:
    t = h.n
    d = {"numero": np.arange(1, 50)}
    for W in (50, 100, 250, 500):
        c = F.count(W)[t]
        e = W * 5 / 49
        d[f"sorties_{W}"] = c.astype(int)
        d[f"z_{W}"] = (c - e) / np.sqrt(e * (1 - 5 / 49))
    d["sorties_depuis_2008"] = F.count(None)[t].astype(int)
    d["ewma_100"] = F.ewma(100)[t]
    d["retard"] = F.gap[t]
    d["popularite_gamma"] = pm.gamma
    d["jeu_relatif"] = 1 + pm.gamma / 0.2227
    return pd.DataFrame(d)


def chance_state(h: S.History, F: S.Features, pm: pop.PopModel) -> pd.DataFrame:
    t = h.n
    return pd.DataFrame({"chance": np.arange(1, 11), "sorties_100": F.count(100, chance=True)[t].astype(int),
                         "sorties_depuis_2008": F.count(None, chance=True)[t].astype(int),
                         "ewma_100": F.ewma(100, chance=True)[t], "retard": F.cgap[t],
                         "part_joueurs": pm.chance_share, "jeu_relatif": pm.chance_share / 0.1})


# ====================================================================== espérance de gain (règles R7)
def rank_table(h: S.History, pay: pd.DataFrame) -> pd.DataFrame:
    """Probabilité de chaque rang et rapport moyen observé en R7 (2019-2026)."""
    P, _ = S.payout_lookup(h, pay)
    r7 = h.meta.regime.to_numpy() == "R7"
    pk = pop.PK
    rows = []
    defs = {1: (5, True), 2: (5, False), 3: (4, True), 4: (4, False), 5: (3, True), 6: (3, False), 7: (2, True),
            8: (2, False), 9: (None, True)}
    for r, (k, c) in defs.items():
        prob = (pk[0] + pk[1]) * 0.1 if k is None else pk[k] * (0.1 if c else 0.9)
        v = P[r7, r]
        v = v[np.isfinite(v)]
        rows.append(dict(rang=r, bons=("0 ou 1" if k is None else str(k)), chance=c, probabilite=prob,
                         rapport_moyen=float(v.mean()), rapport_median=float(np.median(v)),
                         rapport_min=float(v.min()), rapport_max=float(v.max())))
    return pd.DataFrame(rows)


def expected_value(rt: pd.DataFrame, mult: dict | None, chance_factor: float = 1.0) -> pd.DataFrame:
    """Contribution de chaque rang (3 à 9) à l'espérance de gain d'une grille à 2,20 €."""
    out = []
    for row in rt.itertuples():
        if row.rang <= 2:
            continue
        m = 1.0
        if mult is not None and row.rang <= 8:
            m = mult[int(row.bons)] * (chance_factor if row.chance else 1.0)
        out.append(dict(rang=row.rang, probabilite=row.probabilite, rapport_moyen=row.rapport_moyen,
                        multiplicateur=m, contribution=row.probabilite * row.rapport_moyen * m))
    return pd.DataFrame(out)


# ====================================================================== puissance
def power_table() -> pd.DataFrame:
    rows = []
    for n in (5, 30, 52, 156, 312, 624, 1560):
        rows.append(dict(tirages=n, duree=f"{n / 156:.1f} an(s)".replace(".", ","),
                         mde_1_grille=float(S.mde(n, 1, len(CODES))[()] / S.MU0),
                         mde_10_grilles=float(S.mde(n, 10, len(CODES))[()] / S.MU0)))
    return pd.DataFrame(rows)


def draws_needed_table() -> pd.DataFrame:
    rows = []
    for edge in (0.02, 0.05, 0.10, 0.20, 0.50):
        rows.append(dict(avantage=edge, tirages_1_grille=S.draws_needed(edge, 1, len(CODES)),
                         tirages_10_grilles=S.draws_needed(edge, 10, len(CODES)),
                         croissance_e=S.e_growth(edge)))
    return pd.DataFrame(rows)


# ====================================================================== grilles du prochain bloc
def prospective_grids(h: S.History, F: S.Features, pdat: pop.PrizeData, chosen: dict, um: pop.UModels,
                      seed: int = S.SEED) -> dict:
    t0 = h.n
    ctx = S._block_ctx(h, pdat, t0)
    out, info = {}, {}
    for code in ("A", "B", "C"):
        rng = np.random.default_rng([seed, t0, ord(code)])
        g, c, inf = S.strategy_grids(chosen[code], F, t0, rng, ctx)
        out[code], info[code] = (g, c), inf
    rng = np.random.default_rng([seed, t0, ord("E")])
    g, c, inf = S.strategy_grids(S.Spec("E"), F, t0, rng, ctx)
    out["E"], info["E"] = (g, c), inf
    rng = np.random.default_rng([seed, t0, ord("D")])
    out["D"] = S.diversified_grids([out[k][0] for k in "ABCE"], [out[k][1] for k in "ABCE"], rng)
    base = pop.baseline_multipliers(um)
    sc = ctx["pop"]
    draws = []
    for k, date in enumerate(NEXT_DRAWS):
        wd = pd.Timestamp(date).weekday()
        g_t, c_t = S.control_grid(date)
        rows = {}
        for code in CODES:
            g = out[code][0][k]
            ch = int(out[code][1][k])
            rows[code] = {"numeros": [int(x) for x in g], "chance": ch}
        rows["T"] = {"numeros": [int(x) for x in g_t], "chance": int(c_t)}
        for code, rr in rows.items():
            gg = np.array(rr["numeros"])
            e = pop.expected_multipliers(gg, um, n_sim=100_000, seed=11)
            rr["multiplicateurs_rapport"] = {str(kk): round(e[kk] / base[kk], 3) for kk in e}
            rr["part_joueurs_chance"] = round(float(sc.chance_share[rr["chance"] - 1]), 4)
        draws.append({"date": date, "jour": JOURS[wd], "grilles": rows})
    return dict(t0=t0, draws=draws, raw=out, info=info, scorer=sc, base=base)


def justification(code: str, grid: list[int], ch: int, k: int, F: S.Features, h: S.History, chosen: dict,
                  st: pd.DataFrame, cst: pd.DataFrame, info: dict, day: dict) -> str:
    t = h.n
    g = np.array(grid)
    if code == "A":
        hl = chosen["A"].params[0]
        e = F.ewma(hl)[t]
        rk = (-e).argsort().argsort() + 1
        parts = ", ".join(f"{x} ({rk[x - 1]}{'er' if rk[x - 1] == 1 else 'e'})" for x in g)
        return (f"Grille n° {k + 1} des combinaisons au plus fort poids récent (moyenne exponentielle, demi-vie "
                f"{hl} tirages). Rang de chaque numéro : {parts}. Chance {ch} : la plus sortie récemment.")
    if code == "B":
        W = chosen["B"].params[0]
        c = F.count(W)[t]
        parts = ", ".join(f"{x} ({int(c[x - 1])})" for x in g)
        attendu = str(round(W * 5 / 49, 1)).replace(".", ",")
        return (f"Numéros les plus en déficit sur les {W} derniers tirages (attendu : {attendu} sorties). "
                f"Sorties observées : {parts}. Chance {ch} : la moins sortie sur {W} tirages.")
    if code == "C":
        R = info["C"]["R"]
        on, p, x, m = info["C"]["detecteur"]
        s = sum(R[a - 1, b - 1] for i, a in enumerate(g) for b in g[i + 1:])
        det = (f"Sentinelle sérielle éteinte ({x} paires de tirages consécutifs à 2 numéros communs ou plus sur "
               f"{m}, p = {str(round(p, 2)).replace('.', ',')})") if not on else "Sentinelle sérielle allumée"
        return (f"Clique de 5 numéros dont les 10 paires sont sorties ensemble plus souvent qu'attendu depuis 2008 "
                f"(somme des écarts réduits : {str(round(s, 1)).replace('.', ',')}). {det} : aucune reprise du "
                f"dernier tirage. Chance {ch} : la plus associée aux numéros de la grille n° 1.")
    if code == "D":
        cov = sorted({x for kk in "ABCE" for x in day["grilles"][kk]["numeros"]})
        return (f"Numéros absents des grilles A, B, C et E de ce tirage ({len(cov)} numéros couverts) et des "
                f"grilles D précédentes du bloc. Chance {ch} : la moins utilisée par les autres grilles.")
    if code == "E":
        jr = ", ".join(f"{x} ({str(round(st.jeu_relatif.iat[x - 1] * 100)).replace('.', ',')})" for x in g)
        sh = cst.part_joueurs.iat[ch - 1]
        return (f"Combinaison parmi les moins jouées. Taux de jeu estimé de chaque numéro (100 = moyenne) : {jr}. "
                f"Chance {ch} : choisie par {str(round(sh * 100, 1)).replace('.', ',')} % des joueurs (10 % si "
                f"uniforme).")
    return "Grille uniforme, graine = SHA-256 de « lotoforensics-temoin-<date> » : référence pour la comparaison."


CONFIANCE = {
    "A": ("très faible", "Aucune caractéristique de fréquence récente ne prédit les tirages hors échantillon ; "
                         "le réglage retenu en 2012-2017 ne fait pas mieux que le hasard ensuite."),
    "B": ("très faible", "Le retard et le déficit ne prédisent rien (sophisme du joueur) ; backtest nul."),
    "C": ("très faible", "Les associations de numéros ne se reproduisent pas hors échantillon ; la composante "
                         "sérielle est éteinte (signal R5 absent depuis 2019)."),
    "D": ("nulle sur la prédiction, certaine sur la diversification",
          "D ne change pas l'espérance de bons numéros ; il garantit seulement que le portefeuille couvre plus de "
          "numéros (mathématique, pas statistique)."),
    "E": ("élevée sur le rapport, nulle sur la probabilité de gagner",
          "La popularité estimée sur le passé prédit le nombre de gagnants des tirages suivants (validé hors "
          "échantillon) ; E gagne aussi rarement qu'une autre grille, mais gagne plus quand il gagne."),
    "T": ("sans objet", "Témoin de comparaison, à ne pas interpréter."),
}


def preregistration(h: S.History, chosen: dict, pg: dict, rt: pd.DataFrame) -> dict:
    sc = pg["scorer"]
    return {
        "titre": "Pré-enregistrement lotoforensics, phase 2 : grilles du bloc 1",
        "version_lotoforensics": __version__,
        "genere_le_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "donnees": data_fingerprint(h),
        "code_sha256": code_fingerprint(),
        "graine": S.SEED,
        "strategies": {
            "A": {"regle": "k-ième meilleure combinaison des moyennes exponentielles de présence",
                  "demi_vie_tirages": chosen["A"].params[0], "chance": "plus forte moyenne exponentielle"},
            "B": {"regle": "k-ième meilleure combinaison de −z(sorties sur W tirages) + poids × z(retard)",
                  "fenetre_W": chosen["B"].params[0], "poids_retard": chosen["B"].params[1],
                  "chance": "même score sur les 10 numéros Chance"},
            "C": {"regle": "k-ième meilleure clique de 5 numéros maximisant la somme des écarts réduits de "
                           "co-occurrence des 10 paires",
                  "fenetre": "depuis 2008" if chosen["C"].params[0] is None else chosen["C"].params[0],
                  "sentinelle_serielle": {"fenetre": S.DETECT_WINDOW, "alpha": S.DETECT_ALPHA,
                                          "action": "si allumée, la 1re grille du bloc reprend le dernier tirage"},
                  "chance": "plus forte co-occurrence numéro × Chance avec la grille n° 1"},
            "D": {"regle": "pour chaque tirage, 5 numéros les moins couverts par A, B, C, E puis par les grilles D "
                           "précédentes du bloc, départage aléatoire graine fixe",
                  "chance": "la moins utilisée par les autres grilles"},
            "E": {"regle": "k-ième combinaison la moins populaire (modèles u2-u4 pondérés par l'espérance de gain) "
                           "parmi les 22 numéros les moins joués, sans suite de 3, au plus 2 numéros de même finale, "
                           "au plus 4 numéros dans une même dizaine du bulletin",
                  "source_du_score": sc.source, "chance": "la moins choisie par les joueurs"},
            "T": {"regle": "uniforme, graine = SHA-256('lotoforensics-temoin-' + date)"},
        },
        "tirages": pg["draws"],
        "protocole": {
            "metrique_principale": "nombre moyen de bons numéros (sur 5) par grille, comparé à 25/49 = 0,5102",
            "test_principal": "z unilatéral exact (somme d'hypergéométriques), famille {A, B, C, D, E}, Holm, "
                              "alpha global 5 %",
            "horizon_principal_tirages": H_HORIZON,
            "point_de_futilite_tirages": H_FUTILITE,
            "regle_de_futilite": "à 156 tirages, une stratégie dont le nombre moyen de bons numéros est inférieur à "
                                 "25/49 est arrêtée (règle non contraignante pour l'erreur de type I)",
            "suivi_continu": f"e-processus de pari, lambda = {S.E_LAMBDA}, arrêt anticipé si e-valeur >= "
                             f"{E_THRESHOLD:.0f} (validité à tout instant, inégalité de Ville, Bonferroni)",
            "famille_E": {"E1": f"corrélation > 0 entre popularité prédite et popularité mesurée u2 de chaque tirage "
                                f"futur, évaluée à {H_E1} tirages",
                          "E2": "écart log moyen > 0 entre le rapport touché par les grilles E gagnantes et le "
                                "rapport moyen du rang (rangs 3 à 8)", "correction": "Holm, alpha 5 %"},
            "hypothese_exploratoire_F": {
                "enonce": "corrélation négative entre les sommes de deux tirages consécutifs (observée sur 2017-2026, "
                          "absente sur 2012-2017)",
                "test": f"corrélation de retard 1 des sommes < 0, unilatéral, à {H_HORIZON} tirages, hors famille "
                        "principale ; aucune grille n'en dépend"},
            "secondaires": ["P(au moins 2 bons numéros)", "numéros Chance trouvés (10 % attendu)",
                            "gain par grille hors rangs 1 et 2", "comparaison à 10 000 portefeuilles uniformes"],
            "regles": ["aucun paramètre ne change rétroactivement ; toute modification crée une nouvelle stratégie "
                       "évaluée à partir de zéro",
                       "si la FDJ décale ou supprime un tirage, les grilles s'appliquent dans l'ordre aux tirages "
                       "principaux suivants",
                       "un changement de règles du jeu arrête le protocole (pas de mélange de régimes)",
                       "évaluation sur le tirage principal seulement (second tirage hors protocole)"],
        },
    }


def write_preregistration(doc: dict) -> tuple[Path, str]:
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / "grilles_preenregistrees.json"
    p.write_text(json.dumps(doc, ensure_ascii=False, indent=2, default=lambda o: o.item()
                            if hasattr(o, "item") else str(o)) + "\n", encoding="utf-8")
    digest = sha256_file(p)
    (OUT / "grilles_preenregistrees.sha256").write_text(f"{digest}  grilles_preenregistrees.json\n",
                                                         encoding="utf-8")
    rows = []
    for d in doc["tirages"]:
        for code, g in d["grilles"].items():
            rows.append(dict(date=d["date"], jour=d["jour"], strategie=code,
                             numeros="-".join(map(str, g["numeros"])), chance=g["chance"]))
    pd.DataFrame(rows).to_csv(OUT / "grilles_preenregistrees.csv", index=False)
    return p, digest


# ====================================================================== orchestration
def run(n_port: int = 10_000, seed: int = S.SEED, figures: bool = True, report: bool = True) -> dict:
    t_start = time.time()
    for d in (RES, FIG, CACHE):
        d.mkdir(parents=True, exist_ok=True)
    h = S.load_history()
    F = S.Features(h)
    pdat = pop.prize_data(h)
    per = S.periods(h)
    print(f"[phase 2] {h.n} tirages 5/49, dernier le {fr_date(h.meta.date.iat[-1])}")

    # partie 1 : caractéristiques hors échantillon
    ic = S.predictive_scan(F)
    ic.to_csv(RES / "ic_caracteristiques.csv", index=False)
    pairs = S.pair_scan(F, n_null=200, seed=seed)
    pairs.to_csv(RES / "paires_hors_echantillon.csv", index=False)
    struct = S.structure_serial(h)
    struct.to_csv(RES / "structures_serielles.csv", index=False)
    print(f"[phase 2] caractéristiques testées ({time.time() - t_start:.0f} s)")

    # popularité
    wf = pop.walk_forward(h, pdat, S.BURN_IN, S.BLOCK)
    val = pop.validation_table(wf, per)
    val.to_csv(RES / "popularite_validation.csv", index=False)
    wf[["t", "regime", "pred", "u2", "u3", "u4", "y", "share", "pred_share"]].to_csv(
        CACHE / "popularite_predictions.csv", index=False)
    mh = pop.multiplier_by_high(pdat, h)
    mh.to_csv(RES / "popularite_multiplicateurs.csv", index=False)
    pm = pop.fit_model(h, pdat, h.n)
    um = pop.fit_u_models(h, pdat, h.n)
    st = current_state(h, F, pm)
    st.to_csv(RES / "etat_actuel_numeros.csv", index=False)
    cst = chance_state(h, F, pm)
    cst.to_csv(RES / "etat_actuel_chance.csv", index=False)
    ucoef = pd.DataFrame({"numero": np.arange(1, 50), **{f"u{k}": um.coef[k][1] for k in (2, 3, 4)}})
    ucoef.to_csv(RES / "popularite_coefficients_u.csv", index=False)
    pat = pd.DataFrame({"motif": pop.PAT_NAMES, "y": pm.beta, **{f"u{k}": um.coef[k][2] for k in (2, 3, 4)}})
    pat.to_csv(RES / "popularite_motifs.csv", index=False)
    print(f"[phase 2] popularité validée ({time.time() - t_start:.0f} s)")

    # partie 2 : backtest
    bt = S.run_backtest(F, pdat, seed)
    bt.results.to_csv(CACHE / "backtest_detail.csv.gz", index=False)
    bt.training.to_csv(RES / "backtest_parametres.csv", index=False)
    summ = {}
    rp = {}
    for p_ in ("apprentissage", "test"):
        sm = S.summarize(bt, h, pdat.pay, p_, n_port, seed)
        rp[p_] = sm.attrs["random"]
        sm.to_csv(RES / f"backtest_resume_{p_}.csv", index=False)
        summ[p_] = sm
        S.payout_ratio_test(bt, h, pdat.pay, p_).to_csv(RES / f"backtest_rapports_{p_}.csv", index=False)
    # enveloppe des portefeuilles aléatoires (cumul des bons numéros en excès) sur la période de test
    test_t = np.sort(bt.results[bt.results.periode == "test"].t.unique())
    rng = np.random.default_rng([seed, 5])
    sims = rng.hypergeometric(5, 44, 5, size=(2000, len(test_t))) - S.MU0
    env = np.percentile(np.cumsum(sims, axis=1), [0.5, 2.5, 50, 97.5, 99.5], axis=0)
    pd.DataFrame(env.T, columns=["q005", "q025", "q50", "q975", "q995"]).assign(t=test_t).to_csv(
        RES / "backtest_enveloppe.csv", index=False)
    cum = (bt.results[bt.results.periode == "test"].pivot_table(index="t", columns="code", values="matches")
           .sub(S.MU0).cumsum())
    cum.reset_index().to_csv(RES / "backtest_cumul.csv", index=False)
    print(f"[phase 2] backtest terminé ({time.time() - t_start:.0f} s)")

    # partie 3 : R5
    r5tab, det = S.r5_analysis(F)
    r5tab.to_csv(RES / "r5_regimes.csv", index=False)
    det.to_csv(RES / "r5_detecteur.csv", index=False)
    act = det.set_index("t").actif
    live = [dict(t=t, regime=h.meta.regime.iat[t], ov=int(F.overlap[t])) for t in range(S.BURN_IN + 1, h.n)
            if bool(act.get(t, False))]
    live = pd.DataFrame(live)
    r5live = (live.groupby("regime").ov.agg(tirages="size", recouvrement_moyen="mean").reset_index()
              if len(live) else pd.DataFrame())
    r5live.to_csv(RES / "r5_exploitation_temps_reel.csv", index=False)

    # partie 4 : puissance
    power_table().to_csv(RES / "puissance_mde.csv", index=False)
    draws_needed_table().to_csv(RES / "puissance_tirages.csv", index=False)

    # partie 5 : grilles
    pg = prospective_grids(h, F, pdat, bt.chosen, um, seed)
    for k, d in enumerate(pg["draws"]):
        for code, g in d["grilles"].items():
            g["confiance"] = CONFIANCE[code][0]
            g["justification"] = justification(code, g["numeros"], g["chance"], k, F, h, bt.chosen, st, cst,
                                               pg["info"], d)
    rt = rank_table(h, pdat.pay)
    rt.to_csv(RES / "rangs_r7.csv", index=False)
    e_grid = np.array(pg["draws"][0]["grilles"]["E"]["numeros"])
    e_mult = {int(k): v for k, v in pg["draws"][0]["grilles"]["E"]["multiplicateurs_rapport"].items()}
    inv = 1 / pm.chance_share
    cf = float(inv[pg["draws"][0]["grilles"]["E"]["chance"] - 1] / inv.mean())
    ev_r = expected_value(rt, None)
    ev_e = expected_value(rt, e_mult, cf)
    ev = ev_r[["rang", "probabilite", "rapport_moyen", "contribution"]].rename(
        columns={"contribution": "contribution_aleatoire"})
    ev["multiplicateur_E"] = ev_e.multiplicateur.to_numpy()
    ev["contribution_E"] = ev_e.contribution.to_numpy()
    ev.to_csv(RES / "esperance_gain.csv", index=False)
    doc = preregistration(h, bt.chosen, pg, rt)
    doc["esperance_hors_rangs_1_2"] = {"grille_uniforme_eur": round(float(ev.contribution_aleatoire.sum()), 4),
                                       "grille_E_eur": round(float(ev.contribution_E.sum()), 4), "mise_eur": 2.2}
    path, digest = write_preregistration(doc)
    print(f"[phase 2] grilles pré-enregistrées : {path} (SHA-256 {digest})")

    reg = h.meta.regime.to_numpy()
    b4 = h.balls[reg == "R4"]
    lag = {}
    for nm, v in (("somme", b4.sum(1)), ("petits_1_24", (b4 <= 24).sum(1))):
        lag[nm] = float(np.corrcoef(v[:-1], v[1:])[0, 1])
    st_te = struct[struct.periode.str.startswith("test")].set_index("structure")
    r_f = float(st_te.loc["somme", "r_lag1"])
    power_f = float(stats.norm.sf(stats.norm.isf(0.05) - abs(r_f) * np.sqrt(H_HORIZON)))
    meta = dict(r4_complet_lag1=lag, puissance_F=power_f, r_F_test=r_f, version=__version__, duree_s=round(time.time() - t_start, 1), n_port=n_port, seed=seed,
                n=h.n, dernier=h.meta.date.iat[-1], sha256=digest, chosen={k: v.label for k, v in bt.chosen.items()},
                chance_factor_E=cf, base_multipliers=pg["base"], e_grid=e_grid.tolist(),
                random_test_M_mean=float(rp["test"]["M"].mean()), random_test_gain_mean=float(rp["test"]["gain"].mean()),
                n_specs=int(len(bt.training)))
    (RES / "phase2_manifest.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2, default=float),
                                              encoding="utf-8")
    if figures:
        from .phase2_figures import make_all
        make_all()
    if report:
        from .phase2_report import write_report
        write_report()
    print(f"[phase 2] terminé en {time.time() - t_start:.0f} s")
    return meta
