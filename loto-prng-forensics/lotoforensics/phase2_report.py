"""Rapport de la phase 2 (stratégies, backtest, protocole, grilles), en Markdown et HTML."""
from __future__ import annotations

import html as _html
import json
import shutil
from pathlib import Path

import numpy as np
import pandas as pd

from . import strategies as S
from .docmodel import to_html, to_markdown
from .phase2 import (CODES, CONFIANCE, E_THRESHOLD, FEATURE_LABELS, FIG, H_E1, H_FUTILITE, H_HORIZON, NOMS, OUT,
                     RES, STRUCT_LABELS, fr_date)
from .report import fdec, fint, fp, fpct

TITLE = "Peut-on battre le hasard au Loto ? Stratégies testées, protocole et grilles pour les cinq prochains tirages"
WEB_TITLE = "Loto : stratégies testées et grilles pré-enregistrées"
WEB_DESCRIPTION = (
    "Rapport statistique indépendant, phase 2 de l'enquête sur le Loto français : cinq stratégies de sélection de "
    "numéros testées hors échantillon sur 1 529 tirages, réexamen du signal 2017-2019, modèle de popularité des "
    "numéros chez les joueurs validé sur les rapports de gains, protocole prospectif pré-enregistré et grilles pour "
    "les cinq tirages du 14 au 23 décembre 2026. Page longue sur fond blanc avec tableaux et figures. Autres noms : "
    "backtest loterie, numéros peu joués, stratégie Loto FDJ.")


def _r(name):
    p = RES / name
    if p.suffix == ".json":
        return json.loads(p.read_text(encoding="utf-8"))
    return pd.read_csv(p)


def fz(z) -> str:
    return ("+" if z >= 0 else "") + fdec(z, 2)


def fsign_pct(x, nd=1) -> str:
    return ("+" if x >= 0 else "") + fpct(x, nd)


def grid_str(g: dict) -> str:
    return "-".join(str(x) for x in g["numeros"])


def build_blocks() -> list:
    B: list = []
    man = _r("phase2_manifest.json")
    pre = json.loads((OUT / "grilles_preenregistrees.json").read_text(encoding="utf-8"))
    digest = (OUT / "grilles_preenregistrees.sha256").read_text(encoding="utf-8").split()[0]
    ic = _r("ic_caracteristiques.csv")
    pairs = _r("paires_hors_echantillon.csv")
    struct = _r("structures_serielles.csv")
    val = _r("popularite_validation.csv")
    mh = _r("popularite_multiplicateurs.csv")
    st = _r("etat_actuel_numeros.csv")
    cst = _r("etat_actuel_chance.csv")
    pat = _r("popularite_motifs.csv")
    par = _r("backtest_parametres.csv")
    s_te = _r("backtest_resume_test.csv").set_index("code")
    s_tr = _r("backtest_resume_apprentissage.csv").set_index("code")
    rr_te = _r("backtest_rapports_test.csv").set_index("code")
    rr_tr = _r("backtest_rapports_apprentissage.csv").set_index("code")
    r5 = _r("r5_regimes.csv").set_index("regime")
    r5live = _r("r5_exploitation_temps_reel.csv").set_index("regime")
    det = _r("r5_detecteur.csv")
    mde = _r("puissance_mde.csv")
    need = _r("puissance_tirages.csv")
    ev = _r("esperance_gain.csv")
    rt = _r("rangs_r7.csv").set_index("rang")
    draws = pre["tirages"]
    h_last = fr_date(man["dernier"])
    ic_te = ic[ic.periode.str.startswith("test")]
    ic_num = ic_te[ic_te.cible == "numéros"]
    min_holm = float(ic_te.p_holm.min())
    n_feat = int(ic_te.caracteristique.nunique())
    v_te = val[val.periode.str.startswith("test")].set_index("cible")
    v_r7 = val[val.periode.str.startswith("R7")].set_index("cible")
    r_u2 = float(v_te.loc["u2 : popularité au rang 2 bons", "r"])
    sl_u2 = float(v_te.loc["u2 : popularité au rang 2 bons", "pente"])
    r_y = float(v_te.loc["y = log G3 − log G2 (modèle complet)", "r"])
    r_ch = float(v_te.loc["part du numéro Chance tiré", "r"])
    ev_r = float(ev.contribution_aleatoire.sum())
    ev_e = float(ev.contribution_E.sum())
    jack = float(rt.loc[1, "probabilite"] * rt.loc[1, "rapport_moyen"] + rt.loc[2, "probabilite"] * rt.loc[2, "rapport_moyen"])
    e1 = draws[0]["grilles"]["E"]
    mult_e = e1["multiplicateurs_rapport"]
    cf = man["chance_factor_E"]
    trtest = np.corrcoef(par.M_apprentissage, par.M_test)[0, 1]
    det_on = det[det.actif]
    on_from, on_to = fr_date(det_on.date.iat[0]), fr_date(det_on.date.iat[-1])
    live_n = int(r5live.tirages.sum())
    live_ov = float((r5live.tirages * r5live.recouvrement_moyen).sum() / live_n)
    from scipy import stats as _st
    live_z = (live_ov - S.MU0) * live_n / np.sqrt(live_n * S.VAR0)
    live_p = float(_st.norm.sf(live_z))
    post = int(r5live.tirages.drop("R5", errors="ignore").sum())
    cur = det.iloc[-1]
    p_any = float(rt.probabilite.sum() - rt.loc[1, "probabilite"] - rt.loc[2, "probabilite"])
    p_any_all = float(rt.probabilite.sum())
    mde5 = float(mde.set_index("tirages").loc[5, "mde_1_grille"])
    mde312 = float(mde.set_index("tirages").loc[312, "mde_1_grille"])
    mde156 = float(mde.set_index("tirages").loc[156, "mde_1_grille"])
    hi = st[(st.numero >= 32) & (st.numero <= 48)]
    hi_mean, hi_min = float(hi.jeu_relatif.mean()), float(hi.jeu_relatif.min())
    hi_argmin = int(hi.numero.iat[int(np.argmin(hi.jeu_relatif.to_numpy()))])
    sd_gain = float(np.sqrt((ev.probabilite * ev.rapport_moyen ** 2).sum() - ev_r ** 2))

    # ================================================================ en-tête
    B.append(("h1", TITLE))
    B.append(("meta", f"Analyse statistique indépendante, sans lien avec la FDJ ni l'ANJ · phase 2 de l'enquête "
                      f"lotoforensics · données jusqu'au tirage du {h_last} inclus · grilles pré-enregistrées, "
                      f"empreinte SHA-256 `{digest[:16]}…` · lotoforensics {man['version']}"))
    B.append(("box", "Ce qu'il faut retenir", [
        f"**Prédire les numéros : aucun signal hors échantillon.** {n_feat} caractéristiques du passé (fréquences sur "
        f"50 à 500 tirages, moyennes exponentielles, retards, répétitions, voisins, associations, transitions, jour de "
        f"la semaine, second tirage, numéro Chance) ont été testées sur 1 529 tirages jamais utilisés pour les "
        f"régler : aucune ne survit à la correction pour comparaisons multiples (plus petite p de Holm "
        f"{fdec(min_holm, 2)}). Dans le backtest chronologique, les stratégies A à D ne trouvent pas plus de bons "
        f"numéros que le hasard (p de Holm = 1).",
        f"**Une structure exploitable existe, mais chez les joueurs.** Les numéros de 32 à 48 sont joués en moyenne "
        f"{fpct(1 - hi_mean, 0)} de moins que la moyenne (jusqu'à {fpct(1 - hi_min, 0)} pour le {hi_argmin}), parce "
        f"que beaucoup de joueurs choisissent des dates. Estimée sur le passé seulement, cette popularité prédit le nombre de gagnants des "
        f"tirages suivants (corrélation {fdec(r_u2, 2)} hors échantillon ; pente mesurée {fdec(sl_u2, 2)}, la théorie "
        f"prévoit 1,49).",
        f"**La stratégie E (combinaisons peu jouées) ne gagne pas plus souvent, elle gagne plus quand elle gagne.** "
        f"Hors échantillon, ses grilles gagnantes ont touché {fdec(rr_te.loc['E', 'multiplicateur_moyen'], 2)} fois "
        f"le rapport moyen de leur rang (z = {fdec(rr_te.loc['E', 'z'], 1)}). Espérance sur les rangs 3 à 9 : "
        f"{fdec(ev_e, 2)} € par grille contre {fdec(ev_r, 2)} € pour une grille quelconque, pour une mise de "
        f"2,20 € : la perte moyenne diminue, elle ne disparaît pas.",
        f"**Le signal 2017-2019 (R5) est exclu.** Suivi en temps réel, il n'aurait été détecté qu'en août 2018 et la "
        f"sentinelle serait restée allumée {post} tirages après sa disparition : bilan non significatif "
        f"(p = {fp(live_p)}). Il reste surveillé, sans valeur prédictive.",
        f"**Les grilles des cinq prochains tirages** (14, 16, 19, 21 et 23 décembre 2026) sont données en section 2 "
        f"et pré-enregistrées avant le premier tirage, avec un protocole fixé à l'avance : métrique principale, "
        f"correction de Holm, horizon de {H_HORIZON} tirages, règles d'abandon.",
        f"**Cinq tirages ne prouveront rien.** Seul un avantage de {fsign_pct(mde5, 0)} serait détectable. Chaque "
        f"grille, quelle que soit la stratégie, a une chance sur 19 068 840 de gagner le premier rang et environ une "
        f"chance sur {fint(1 / p_any_all)} de gagner quelque chose.",
    ]))
    B.append(("toc",))

    # ================================================================ 1. méthodologie
    B.append(("h2", "1. Méthodologie"))
    B.append(("p", "Le point de départ est la conclusion de la phase 1 : aucun défaut du générateur n'est "
                   "détectable dans les résultats publiés. Cette phase ne s'y arrête pas. Elle cherche toute "
                   "structure qui pourrait servir à choisir des grilles, et l'évalue comme un investisseur évalue une "
                   "stratégie : hors échantillon, contre une référence aléatoire, avec correction pour comparaisons "
                   "multiples. Une anomalie historique ne compte comme capacité prédictive que si elle se "
                   "reproduit sur des tirages qui n'ont pas servi à la trouver."))
    B.append(("h3", "Données"))
    B.append(("ul", [
        f"2 846 tirages principaux 5 numéros sur 49 + numéro Chance, du 06/10/2008 au {h_last} (régimes R4 à R7 de "
        f"la phase 1, mêmes règles pour le tirage principal). L'ancien Loto 6/49 (1976-2008) obéit à une autre loi et "
        f"n'est pas mélangé à ces tirages.",
        "Pour chaque tirage, les nombres de gagnants et les rapports de chaque rang : ils mesurent ce que jouent les "
        "joueurs, ce qui fonde la stratégie E.",
        f"Vérification des dernières données (13/12/2026) : le tirage du 09/12/2026 (20-25-31-33-45, Chance 5) est "
        f"recoupé par la presse ; celui du {h_last} (9-16-32-33-47, Chance 9, un gagnant du premier rang à "
        f"4 000 000 €) provient de l'archive officielle, et le montant du gros lot annoncé pour ce tirage concorde. "
        f"Aucune donnée manquante n'a été complétée.",
        "Calendrier : tirages principaux les lundis, mercredis et samedis. Les cinq prochains sont ceux des 14, 16, "
        "19, 21 et 23/12/2026. Le Grand Loto de Noël du vendredi 25/12/2026 est un tirage spécial, hors protocole.",
    ]))
    B.append(("h3", "Aucune fuite d'information"))
    B.append(("ul", [
        "Toute grille destinée au tirage t est calculée avec les seuls tirages antérieurs à t. Un test unitaire "
        "vérifie qu'ajouter ou modifier des tirages futurs ne change aucune grille passée.",
        "Les grilles sont émises par blocs de 5 tirages, exactement comme dans le protocole réel : le bloc est fixé "
        "avant son premier tirage, donc les grilles des tirages 2 à 5 ne voient pas les tirages 1 à 4.",
        "Découpage chronologique : les 500 premiers tirages (2008-2012) servent d'historique initial ; 817 tirages "
        "(R4, 2012-2017) servent d'**apprentissage** pour choisir les réglages ; 1 529 tirages (R5 à R7, 2017-2026) "
        "forment le **test**, réglages gelés.",
    ]))
    B.append(("h3", "Référence aléatoire et métriques"))
    B.append(("ul", [
        "Référence : une grille témoin T uniforme par tirage (graine = empreinte SHA-256 de la date), et 10 000 "
        "portefeuilles d'une grille uniforme par tirage évalués sur les mêmes tirages, avec les vrais rapports.",
        f"**Métrique principale**, fixée avant tout calcul de grille : nombre moyen de bons numéros (sur 5) par "
        f"grille. Sous le hasard : 25/49 = {fdec(S.MU0, 4)}, écart-type {fdec(np.sqrt(S.VAR0), 3)} par grille ; loi "
        f"exacte (somme d'hypergéométriques), test unilatéral.",
        "Comparaisons multiples : correction de Holm sur la famille {A, B, C, D, E}. Les réglages sont choisis "
        "sur l'apprentissage, puis jugés sur le test.",
        "Métriques secondaires : probabilité d'au moins 2 bons numéros, numéro Chance trouvé (10 % attendu), gain "
        "par grille hors rangs 1 et 2 (vrais rapports), et pour E le rapport relatif touché quand la grille gagne.",
    ]))
    B.append(("h3", "Les stratégies"))
    spec_rows = []
    for code, principe, grille in (
            ("A", "Numéros les plus sortis récemment, pondération exponentielle (une sortie ancienne compte moins).",
             "demi-vie 25, 50, 100 ou 250 tirages"),
            ("B", "Numéros les moins sortis sur une fenêtre et/ou en plus long retard (« ils doivent sortir »).",
             "fenêtre 100, 250 ou 500 tirages, avec ou sans retard, ou retard seul"),
            ("C", "Paires de numéros sorties ensemble plus souvent qu'attendu ; sentinelle de dépendance entre tirages "
                  "consécutifs (signal R5) qui, allumée, fait reprendre le dernier tirage.",
             "associations sur 500 tirages ou depuis 2008"),
            ("D", "Diversification : pour chaque tirage, les numéros que les autres grilles du portefeuille ne couvrent "
                  "pas, en évitant de répéter les grilles D précédentes.", "aucun réglage"),
            ("E", "Combinaisons les moins jouées par les autres joueurs, d'après les nombres de gagnants publiés : même "
                  "probabilité de gain, rapports plus élevés.", "aucun réglage (modèle réestimé avant chaque bloc)"),
            ("T", "Témoin : grille uniforme reproductible.", "—")):
        spec_rows.append({"Stratégie": NOMS[code], "Principe": principe, "Réglages testés": grille,
                          "Réglage retenu": man["chosen"].get(code, "—").replace(code + " ", "", 1)
                          if code in man["chosen"] else "—"})
    B.append(("table", pd.DataFrame(spec_rows),
              "Chaque stratégie produit, pour chaque tirage du bloc, la k-ième meilleure combinaison selon son propre "
              "critère (k = 1 à 5). Le numéro Chance suit la même logique sur les 10 valeurs."))

    # ================================================================ 2. grilles
    B.append(("h2", "2. Les grilles des cinq prochains tirages"))
    B.append(("p", f"Grilles calculées avec toutes les données jusqu'au {h_last}, émises en un seul bloc et "
                   f"pré-enregistrées. Empreinte SHA-256 du fichier `reports/strategie/grilles_preenregistrees.json` : "
                   f"`{digest}`. Le fichier est publié par un commit horodaté avant la clôture des prises de jeu du "
                   f"lundi 14/12/2026. Il fixe aussi les règles d'évaluation de la section 7."))
    ov = []
    for code in CODES + ["T"]:
        row = {"Stratégie": NOMS[code]}
        for d in draws:
            g = d["grilles"][code]
            row[f"{d['jour'][:3]}. {fr_date(d['date'])[:5]}"] = f"{grid_str(g)} · C{g['chance']}"
        ov.append(row)
    B.append(("table", pd.DataFrame(ov), "Vue d'ensemble : 5 numéros puis le numéro Chance (C). Le témoin T sert "
                                          "uniquement de référence pour le protocole."))
    for d in draws:
        B.append(("h3", f"Tirage du {d['jour']} {fr_date(d['date'])}"))
        rows = []
        for code in CODES + ["T"]:
            g = d["grilles"][code]
            rows.append({"Stratégie": NOMS[code].split(" · ")[0], "Numéros": grid_str(g), "Chance": g["chance"],
                         "Justification": g["justification"], "Confiance dans la stratégie": g["confiance"]})
        B.append(("table", pd.DataFrame(rows)))
    B.append(("h3", "Degré de confiance, et non probabilité de gagner"))
    B.append(("table", pd.DataFrame([{"Stratégie": NOMS[c], "Confiance": CONFIANCE[c][0], "Pourquoi": CONFIANCE[c][1]}
                                     for c in CODES]),
              "La confiance porte sur le principe de la stratégie, mesuré hors échantillon. Elle n'est pas une "
              "probabilité de gain."))
    B.append(("p", f"Probabilités réelles, identiques pour toutes les grilles : premier rang (5 numéros + Chance) une "
                   f"chance sur 19 068 840 ; 5 bons numéros (avec ou sans Chance), une sur 1 906 884 ; un gain quelconque, environ une sur "
                   f"{fint(1 / p_any_all)} (dont {fpct(rt.loc[9, 'probabilite'] / p_any_all, 0)} de gains au seul "
                   f"numéro Chance, remboursés 2,20 €). Aucune des stratégies ne modifie ces nombres."))
    B.append(("h3", "Mon choix, si une seule grille par tirage devait être jouée"))
    B.append(("p", f"**La grille E.** C'est la seule stratégie dont le mécanisme est démontré hors échantillon, et "
                   f"son bénéfice ne dépend d'aucune prédiction du tirage : il vient du partage des gains. Sous les "
                   f"règles actuelles, quand elle gagne, la grille E du 14/12 touche en moyenne "
                   f"{fdec(mult_e['2'], 2)} fois le rapport d'une grille quelconque à 2 bons numéros, "
                   f"{fdec(mult_e['3'], 2)} fois à 3 et {fdec(mult_e['4'], 2)} fois à 4 ; le numéro Chance 1, le moins "
                   f"choisi ({fpct(cst.part_joueurs.iat[0], 1)} des joueurs), ajoute un facteur {fdec(cf, 2)} aux "
                   f"rangs avec Chance. Son espérance sur les rangs 3 à 9 passe de {fdec(ev_r, 2)} € à "
                   f"{fdec(ev_e, 2)} € par grille de 2,20 €. D n'apporte rien en espérance : il réduit seulement le "
                   f"risque que toutes les grilles d'un portefeuille perdent ensemble. Pour jouer plusieurs grilles, la "
                   f"conséquence logique est de prendre des combinaisons peu jouées qui se recouvrent peu. A, B et C "
                   f"restent dans le protocole pour être testées, pas parce que je leur prête un avantage."))
    B.append(("p", f"En moyenne, une grille quelconque rend environ {fpct((ev_r + jack) / 2.2, 0)} de sa mise "
                   f"(estimation sur 2019-2026, gros lot compris) et une grille E un peu plus ; le Loto reste un jeu où l'on perd en moyenne. "
                   f"Ces grilles sont un protocole d'expérience, pas un placement."))

    # ================================================================ 3. partie 1
    B.append(("h2", "3. Réexamen prédictif des données"))
    B.append(("h3", "État actuel (descriptif)"))
    rows = []
    for W in (50, 100, 250, 500):
        z = st[f"z_{W}"].to_numpy()
        hot = st.numero.to_numpy()[np.argsort(-z, kind="stable")[:5]]
        cold = st.numero.to_numpy()[np.argsort(z, kind="stable")[:5]]
        rows.append({"Fenêtre": f"{W} derniers tirages", "Attendu par numéro": fdec(W * 5 / 49, 1),
                     "Plus sortis (sorties)": ", ".join(f"{n} ({int(st.loc[st.numero == n, f'sorties_{W}'].iat[0])})"
                                                        for n in hot),
                     "Moins sortis (sorties)": ", ".join(f"{n} ({int(st.loc[st.numero == n, f'sorties_{W}'].iat[0])})"
                                                         for n in cold)})
    B.append(("table", pd.DataFrame(rows), f"Situation avant le tirage du 14/12/2026 (données jusqu'au {h_last})."))
    lg = st.sort_values("retard", ascending=False).head(6)
    B.append(("p", "Plus longs retards : " + ", ".join(f"{int(r.numero)} ({int(r.retard)} tirages)"
                                                       for r in lg.itertuples())
                   + f". Retard moyen attendu entre deux sorties : 9,8 tirages. Numéro Chance : "
                   + ", ".join(f"{int(r.chance)} ({int(r.sorties_100)} sortie{'s' if r.sorties_100 > 1 else ''})"
                               for r in cst.sort_values("sorties_100").itertuples())
                   + " sur les 100 derniers tirages (10 attendues)."))
    B.append(("p", "Ces écarts sont de l'ampleur attendue sous le hasard : sur 49 numéros, il y en a toujours "
                   "quelques-uns à ±2 écarts-types. La question utile est de savoir s'ils annoncent quelque chose."))
    B.append(("h3", "Les caractéristiques du passé prédisent-elles le tirage suivant ?"))
    B.append(("p", "Méthode : pour chaque tirage, on classe les 49 numéros selon une caractéristique calculée avant ce "
                   "tirage, puis on regarde le rang centile moyen des 5 numéros tirés. Sans pouvoir prédictif, il "
                   "vaut 0,5 et sa loi exacte est connue (tirage sans remise des 49 centiles) : on en tire un écart "
                   "réduit z par période, puis une correction de Holm par famille (numéros, Chance) et par période."))
    B.append(("fig", "s1_caracteristiques.png", "Écarts réduits par caractéristique, en apprentissage et en test. "
                                                "Les points passent d'un côté à l'autre de zéro d'une période à "
                                                "l'autre : c'est la signature du bruit."))
    t = ic_te.sort_values("p").head(8)
    B.append(("table", pd.DataFrame({
        "Caractéristique": [FEATURE_LABELS.get(c, c) for c in t.caracteristique], "Cible": t.cible, "Centile moyen": [fdec(x, 3) for x in t.centile_moyen],
        "z": [fz(x) for x in t.z], "p": [fp(x) for x in t.p], "p (Holm)": [fp(x) for x in t.p_holm]}),
        "Les 8 meilleurs résultats de la période de test (1 529 tirages). Aucun n'est significatif après correction."))
    fr50 = ic_num.set_index("caracteristique").loc["freq_50"]
    B.append(("p", f"Le résultat le plus fort va à l'inverse de la stratégie A : les numéros fréquents sur les 50 "
                   f"derniers tirages sortent un peu moins souvent ensuite (z = {fz(fr50.z)}, p = {fp(fr50.p)}). Après "
                   f"correction, p = {fp(fr50.p_holm)} : rien n'autorise à en faire une règle, et la même "
                   f"caractéristique n'était pas significative en apprentissage."))
    B.append(("h3", "Associations entre numéros"))
    B.append(("p", "Les paires sorties ensemble plus souvent qu'attendu se reproduisent-elles ? Pour chaque tirage, on "
                   "compare la somme des écarts de co-occurrence passés de ses 10 paires à celle de 200 tirages "
                   "uniformes simulés : " + " ; ".join(f"{r.periode} z = {fz(r.z)} (p = {fp(r.p)})"
                                                      for r in pairs.itertuples()) + ". Aucune mémoire des "
                   "associations."))
    B.append(("h3", "Structures de combinaison"))
    st_te = struct[struct.periode.str.startswith("test")].set_index("structure")
    st_tr = struct[struct.periode.str.startswith("apprentissage")].set_index("structure")
    B.append(("table", pd.DataFrame({
        "Structure": [STRUCT_LABELS.get(x, x) for x in st_te.index], "Corrélation apprentissage": [fz(st_tr.loc[s, "r_lag1"]) for s in st_te.index],
        "Corrélation test": [fz(st_te.loc[s, "r_lag1"]) for s in st_te.index],
        "p test (Holm)": [fp(st_te.loc[s, "p_holm"]) for s in st_te.index]}),
        "Corrélation entre un tirage et le suivant : somme, étendue, nombre d'impairs, de numéros 1-24, de paires "
        "consécutives, de dizaines distinctes, numéro Chance."))
    lag4 = man["r4_complet_lag1"]
    B.append(("p", f"Deux mesures liées franchissent le seuil corrigé sur 2017-2026 : la somme et le nombre de petits "
                   f"numéros. Un tirage riche en petits numéros y est suivi d'un tirage un peu plus pauvre en petits "
                   f"numéros (corrélation {fz(st_te.loc['somme', 'r_lag1'])} pour la somme). Mais l'effet est absent "
                   f"en apprentissage (2012-2017 : {fz(st_tr.loc['somme', 'r_lag1'])} et "
                   f"{fz(st_tr.loc['petits_1_24', 'r_lag1'])}) et de signe inverse sur l'ensemble de R4 (2008-2017 : "
                   f"{fz(lag4['somme'])} et {fz(lag4['petits_1_24'])}). Découvert dans les données de test, il ne "
                   f"remplit pas le critère de reproduction : c'est une anomalie historique, enregistrée comme "
                   f"hypothèse exploratoire F à vérifier sur les tirages futurs (puissance d'environ "
                   f"{fpct(man['puissance_F'], 0)} à {H_HORIZON} tirages si l'effet est réel). Même réel, il ne "
                   f"vaudrait que quelques pour cent de bons numéros en plus."))
    B.append(("p", "Par ailleurs, choisir une grille « typique » (somme centrale, autant de pairs que d'impairs) ne "
                   "sert à rien : ces profils sortent plus souvent parce qu'ils regroupent plus de combinaisons, mais "
                   "chaque combinaison garde exactement la même probabilité."))
    B.append(("h3", "Différences entre périodes"))
    B.append(("p", "Les quatre régimes 5/49 ne diffèrent sur aucun critère prédictif, à une exception près : l'excès "
                   "de numéros communs entre tirages consécutifs en R5 (section 5). La popularité des numéros chez "
                   "les joueurs, elle, est stable d'un régime à l'autre (section 6)."))

    # ================================================================ 4. partie 2
    B.append(("h2", "4. Stratégies et backtest chronologique"))
    B.append(("h3", "Choix des réglages sur l'apprentissage"))
    p_ = par.copy()
    B.append(("table", pd.DataFrame({
        "Réglage": p_.spec, "Bons numéros, apprentissage": [fdec(x, 4) for x in p_.M_apprentissage],
        "Bons numéros, test": [fdec(x, 4) for x in p_.M_test],
        "Retenu": ["oui" if s in man["chosen"].values() else "" for s in p_.spec]}),
        f"Attendu sous le hasard : {fdec(S.MU0, 4)}. Le réglage retenu est le meilleur de sa famille en apprentissage."))
    B.append(("fig", "s3_parametres.png", f"Corrélation entre performance d'apprentissage et de test sur les "
                                          f"{len(par)} réglages : {fdec(trtest, 2)}."))
    B.append(("p", f"Le meilleur réglage de B en apprentissage dépasse le hasard de "
                   f"{fsign_pct(s_tr.loc['B', 'ecart_relatif'])} (p brute {fp(s_tr.loc['B', 'p_unilateral'])}) ; sur "
                   f"le test, il ne fait plus que {fsign_pct(s_te.loc['B', 'ecart_relatif'])}. C'est le biais de "
                   f"sélection attendu quand on retient le maximum de plusieurs essais bruités."))
    B.append(("h3", "Résultats hors échantillon (2017-2026)"))
    rows = []
    for code in CODES + ["T"]:
        r = s_te.loc[code]
        rows.append({"Stratégie": NOMS[code], "Bons numéros par grille": fdec(r.M, 4),
                     "Écart au hasard": fsign_pct(r.ecart_relatif), "z": fz(r.z), "p": fp(r.p_unilateral),
                     "p (Holm)": fp(r.p_holm) if code != "T" else "—",
                     "Centile parmi 10 000 portefeuilles": fpct(r.centile_aleatoire, 0),
                     "Chance trouvée": fpct(r.chance, 1), "≥ 2 bons numéros": fpct(r.ge2, 1),
                     "Gain par grille (rangs 3-9)": f"{fdec(r.gain_par_grille, 2)} €"})
    B.append(("table", pd.DataFrame(rows), "1 529 grilles par stratégie. Gain : rapports réels, rangs 1 et 2 exclus "
                                           "(trop rares pour être comparés)."))
    B.append(("fig", "s2_backtest_cumul.png", "Cumul des bons numéros au-delà de l'attendu, période de test."))
    B.append(("p", f"Aucune stratégie ne sort de l'enveloppe à 95 % des portefeuilles aléatoires. Les gains par "
                   f"grille diffèrent davantage, mais ils dépendent de quelques gains rares de 4 bons numéros "
                   f"(environ 450 €) : avec un écart-type d'environ {fdec(sd_gain, 1)} € par grille, ces différences sont "
                   f"illisibles sur 1 529 tirages. La mesure plus fine ci-dessous les départage."))
    B.append(("h3", "Rapport touché quand la grille gagne"))
    rows = []
    for code in CODES + ["T"]:
        a, b = rr_tr.loc[code], rr_te.loc[code]
        rows.append({"Stratégie": NOMS[code], "Gains, apprentissage": fint(a.gains_rapport_variable),
                     "Multiplicateur, apprentissage": fdec(a.multiplicateur_moyen, 2), "z (app.)": fz(a.z),
                     "Gains, test": fint(b.gains_rapport_variable), "Multiplicateur, test": fdec(b.multiplicateur_moyen, 2),
                     "z (test)": fz(b.z), "p (test)": fp(b.p_unilateral)})
    B.append(("table", pd.DataFrame(rows),
              "Moyenne géométrique du rapport touché divisé par le rapport moyen du même rang, sur les rangs à rapport "
              "variable (R4 : rangs 3 à 5 ; R7 : rangs 3 à 8). Une grille uniforme vaut 1."))
    B.append(("p", f"C'est la mesure qui sépare E des autres : sur les deux périodes, chaque gain de E vaut environ "
                   f"{fpct(rr_te.loc['E', 'multiplicateur_moyen'] - 1, 0)} de plus que le gain moyen du même rang, avec "
                   f"un écart réduit de {fdec(rr_tr.loc['E', 'z'], 1)} en apprentissage et "
                   f"{fdec(rr_te.loc['E', 'z'], 1)} en test. Les autres stratégies restent autour de 1."))

    # ================================================================ 5. partie 3 : R5
    B.append(("h2", "5. Le signal R5 (2017-2019) : exploitable ou à exclure ?"))
    rows = []
    for rg in ("R4", "R5", "R6", "R7"):
        r = r5.loc[rg]
        rows.append({"Régime": rg, "Tirages": fint(r.n), "Numéros communs avec le précédent": fdec(r.recouvrement_moyen, 3),
                     "Attendu": fdec(r.attendu, 3), "Paires à ≥ 2 communs": fint(r.paires_ge2),
                     "Attendu (paires)": fdec(r.attendu_ge2, 1), "p (brute)": fp(r.p_ge2)})
    B.append(("table", pd.DataFrame(rows), "Recouvrement entre tirages consécutifs par régime."))
    B.append(("p", "L'effet est strictement de retard 1 (aucun excès entre un tirage et celui d'avant-veille ou plus "
                   "loin), présent dans les quatre trimestres de R5, et il s'arrête net au changement de règles de "
                   "mars 2019. Ce profil évoque une procédure propre à cette période (hypothèse H-b de la phase 1) ou un "
                   "artefact d'archive (H-a) plutôt qu'une propriété durable de la machine."))
    B.append(("p", f"Test d'exploitabilité, sans regard en arrière : une sentinelle fixée à l'avance (test binomial "
                   f"unilatéral du nombre de paires consécutives à ≥ 2 numéros communs sur les {S.DETECT_WINDOW} "
                   f"derniers tirages, seuil {fdec(S.DETECT_ALPHA, 2)}) reprend le dernier tirage tant qu'elle est "
                   f"allumée. Elle s'allume du {on_from} au {on_to} : {live_n} tirages joués, recouvrement moyen "
                   f"{fdec(live_ov, 3)} contre {fdec(S.MU0, 3)} attendu (z = {fz(live_z)}, p = {fp(live_p)}). Les 83 "
                   f"tirages de fin de R5 rapportent ({fdec(r5live.loc['R5', 'recouvrement_moyen'], 3)}), mais les "
                   f"{post} tirages suivants annulent le gain."))
    B.append(("fig", "s4_r5_sentinelle.png", "Nombre de paires de tirages consécutifs partageant au moins 2 numéros, "
                                             "fenêtre glissante de 312 tirages."))
    B.append(("p", f"**Décision : exclu de la prédiction.** Une sentinelle « améliorée » qui s'éteindrait au "
                   f"changement de règles aurait été rentable, mais ce serait la construire en connaissant la fin de "
                   f"l'histoire. Le signal reste surveillé par la stratégie C (sentinelle actuellement éteinte : "
                   f"{int(cur.x)} paires sur {int(cur.m)}, p = {fp(cur.p)}) ; il ne reçoit aucune valeur prédictive "
                   f"tant qu'une réapparition n'est pas confirmée par des tirages futurs."))

    # ================================================================ 6. popularité
    B.append(("h2", "6. La popularité des numéros, fondement de la stratégie E"))
    B.append(("p", "Le tirage ignore les joueurs, mais les rapports dépendent d'eux : à partir du rang 2, la masse à "
                   "partager est divisée entre les gagnants du rang. Les nombres de gagnants publiés révèlent donc ce "
                   "que jouent les joueurs. Trois mesures par tirage (régimes R5 à R7, rangs ventilés par numéro "
                   "Chance) :"))
    B.append(("ul", [
        "la part des joueurs qui ont choisi le numéro Chance tiré : gagnants « 2 bons + Chance » / gagnants « 2 bons » ;",
        "le nombre de grilles jouées N, déduit des gagnants du rang 9 ;",
        "la popularité de la combinaison tirée au niveau de chaque rang : u_k = log(gagnants à k bons numéros / "
        "(N × probabilité de k bons numéros)). exp(−u_k) est le multiplicateur de rapport par rapport à des joueurs "
        "qui joueraient au hasard.",
    ]))
    B.append(("fig", "s6_multiplicateurs.png", "Multiplicateur de rapport observé selon le nombre de numéros "
                                               "supérieurs à 31 dans le tirage."))
    B.append(("p", "Un modèle simple (popularité additive de chaque numéro, plus quatre motifs : paires "
                   "consécutives, finales identiques, progressions, étendue) est estimé avant chaque bloc avec les "
                   "seuls tirages antérieurs, puis confronté aux tirages du bloc. Au premier ordre, la théorie prévoit "
                   "que u2, u3 et u4 répondent à la popularité avec des pentes 1,49, 2,49 et 3,49 relativement à "
                   "l'indicateur y = log G3 − log G2 utilisé pour l'estimation."))
    rows = []
    theory = {"u2 : popularité au rang 2 bons": "1,49", "u3 : popularité au rang 3 bons": "2,49",
              "u4 : popularité au rang 4 bons": "3,49", "y = log G3 − log G2 (modèle complet)": "1",
              "y (numéros seuls)": "1", "part du numéro Chance tiré": "1"}
    for cible in theory:
        if cible in v_te.index:
            r = v_te.loc[cible]
            r7 = v_r7.loc[cible]
            rows.append({"Mesure": cible, "Tirages (test)": fint(r.n), "Corrélation hors échantillon": fdec(r.r, 3),
                         "Corrélation R7": fdec(r7.r, 3), "Pente": fdec(r.pente, 2), "Pente théorique": theory[cible]})
    B.append(("table", pd.DataFrame(rows), "Validation chronologique, période de test 2017-2026."))
    B.append(("fig", "s7_calibration.png", "Popularité prédite avant chaque tirage et popularité mesurée."))
    B.append(("fig", "s5_popularite.png", "Taux de jeu estimé de chaque numéro, modèle estimé sur 2008-2026."))
    B.append(("p", f"Les joueurs choisissent des dates : les numéros 1 à 31 sont surjoués, le 7 le plus "
                   f"({fdec(st.jeu_relatif.max() * 100, 0)} pour une moyenne de 100), les numéros 32 à 48 sous-joués "
                   f"(jusqu'à {fdec(st.jeu_relatif.min() * 100, 0)}). Côté motifs, une paire de numéros consécutifs "
                   f"rend la combinaison moins jouée (les joueurs évitent les suites), des finales identiques ou une "
                   f"progression la rendent plus jouée. Numéro Chance : le 7 est choisi par "
                   f"{fpct(cst.part_joueurs.iat[6], 1)} des joueurs, le 1 par {fpct(cst.part_joueurs.iat[0], 1)} et le "
                   f"10 par {fpct(cst.part_joueurs.iat[9], 1)} (corrélation hors échantillon {fdec(r_ch, 2)})."))
    rows = []
    for r in ev.itertuples():
        rows.append({"Rang": int(r.rang), "Probabilité": f"1 sur {fint(1 / r.probabilite)}",
                     "Rapport moyen R7": f"{fdec(r.rapport_moyen, 2)} €",
                     "Grille quelconque": f"{fdec(r.contribution_aleatoire, 3)} €",
                     "Multiplicateur E": fdec(r.multiplicateur_E, 2), "Grille E": f"{fdec(r.contribution_E, 3)} €"})
    rows.append({"Rang": "Total 3 à 9", "Probabilité": "", "Rapport moyen R7": "",
                 "Grille quelconque": f"{fdec(ev_r, 3)} €", "Multiplicateur E": "", "Grille E": f"{fdec(ev_e, 3)} €"})
    B.append(("table", pd.DataFrame(rows),
              "Espérance de gain par grille de 2,20 € (règles actuelles), rangs 3 à 9. Multiplicateurs de E : modèle "
              "estimé sur 2017-2026, appliqué à la grille E du 14/12 ; le rang 9 (2,20 €) est fixe."))
    B.append(("p", f"Les rangs 1 et 2 ajoutent en moyenne {fdec(jack, 2)} € à une grille quelconque. E y gagne aussi "
                   f"(moins de co-gagnants), mais l'effet n'est pas mesurable sur si peu de gagnants et n'est pas compté. "
                   f"Limites : le modèle suppose que les habitudes des joueurs restent stables (elles le sont depuis "
                   f"2008) ; il est linéaire ; une modification des règles de partage par la FDJ supprimerait "
                   f"l'avantage. Le choix précis de l'objectif de E (pondération par rang, garde-fous) a été fait en "
                   f"connaissant les données jusqu'en 2026 : le backtest de E est donc un peu optimiste, et c'est le "
                   f"protocole prospectif qui tranchera."))

    # ================================================================ 7. protocole
    B.append(("h2", "7. Protocole prospectif pré-enregistré"))
    B.append(("table", pd.DataFrame([
        {"Élément": "Stratégies et paramètres", "Règle": "A, B, C, D, E et témoin T tels que décrits en section 1, "
         "réglages gelés (" + ", ".join(man["chosen"].values()) + "). Code gelé : empreintes SHA-256 des modules dans "
         "le fichier pré-enregistré."},
        {"Élément": "Données", "Règle": "archive officielle FDJ jusqu'au dernier tirage publié avant le bloc ; pour E, "
         "nombres de gagnants publiés."},
        {"Élément": "Validation sans fuite", "Règle": "blocs de 5 tirages ; grilles calculées avec les tirages "
         "antérieurs au bloc, publiées (commit + SHA-256) avant le premier tirage du bloc."},
        {"Élément": "Nombre de grilles", "Règle": "1 grille par stratégie et par tirage, identique pour toutes "
         "(6 grilles par tirage, témoin compris)."},
        {"Élément": "Métrique principale", "Règle": "nombre moyen de bons numéros par grille, comparé à 25/49 ; test "
         "unilatéral exact ; famille {A, B, C, D, E}, correction de Holm, risque global 5 %."},
        {"Élément": "Horizon", "Règle": f"analyse principale à {H_HORIZON} tirages (2 ans) ; point de futilité à "
         f"{H_FUTILITE} tirages ; premier bilan descriptif après ce bloc."},
        {"Élément": "Suivi continu", "Règle": f"e-processus de pari par stratégie (λ = {fdec(S.E_LAMBDA, 1)}) : arrêt "
         f"anticipé pour efficacité si l'e-valeur dépasse {fint(E_THRESHOLD)} (valide à tout instant, Bonferroni)."},
        {"Élément": "Famille E", "Règle": f"E1 : corrélation entre popularité prédite et mesurée des tirages futurs, "
         f"jugée à {H_E1} tirages ; E2 : rapport relatif des gains de E (rangs 3 à 8) > 1 ; Holm à 5 %."},
        {"Élément": "Hypothèse exploratoire F", "Règle": f"corrélation négative entre sommes de tirages consécutifs, "
         f"testée à {H_HORIZON} tirages, hors famille principale ; aucune grille n'en dépend."},
        {"Élément": "Comparaison aléatoire", "Règle": "10 000 portefeuilles uniformes d'une grille par tirage, évalués "
         "sur les mêmes tirages et rapports ; grille témoin T."},
        {"Élément": "Abandon", "Règle": f"stratégie arrêtée si, à {H_FUTILITE} tirages, elle trouve moins de 25/49 bons "
         f"numéros en moyenne, ou si elle n'est pas significative (Holm) à {H_HORIZON} tirages ; E arrêtée si E1 échoue "
         f"à {H_E1} tirages ou si les règles de partage changent ; tout changement de règles du jeu arrête le "
         f"protocole."},
        {"Élément": "Interdits", "Règle": "aucune modification rétroactive ; une stratégie modifiée devient une nouvelle "
         "stratégie, évaluée à partir de zéro ; pas de mélange de régimes ; second tirage hors protocole."},
    ]), "Le fichier pré-enregistré contient ces règles sous forme lisible par machine."))
    B.append(("h3", "Analyse de puissance"))
    B.append(("fig", "s8_puissance.png", "Avantage minimal détectable selon le nombre de tirages observés."))
    B.append(("table", pd.DataFrame({
        "Avantage réel": [fsign_pct(x, 0) for x in need.avantage],
        "Tirages nécessaires (1 grille)": [fint(x) for x in need.tirages_1_grille],
        "Durée": [f"{fdec(x / 156, 1)} an{'s' if x / 156 >= 2 else ''}" for x in need.tirages_1_grille],
        "Tirages nécessaires (10 grilles)": [fint(x) for x in need.tirages_10_grilles]}),
        "Puissance 80 %, test unilatéral, Bonferroni sur 5 stratégies, risque global 5 %."))
    B.append(("p", f"Avec ce protocole, un avantage de {fsign_pct(mde312, 0)} serait détecté en 2 ans, "
                   f"{fsign_pct(mde156, 0)} en un an, {fsign_pct(mde5, 0)} sur ce seul bloc. Un avantage réaliste "
                   f"de quelques pour cent demanderait des décennies. Le test de E (E1) est beaucoup plus puissant : "
                   f"avec une corrélation attendue proche de 0,9, une dizaine de tirages suffit à la confirmer."))

    # ================================================================ 8. autocritique
    B.append(("h2", "8. Autocritique"))
    B.append(("h3", "Biais identifiés et parades"))
    B.append(("ul", [
        f"**Fouille de données.** {n_feat} caractéristiques × 5 périodes, {len(par)} réglages, 35 tests de structure : "
        f"des « découvertes » à p < 0,05 sont inévitables. Parade : correction de Holm, apprentissage et test séparés.",
        "**Biais de sélection des réglages.** Le meilleur réglage d'apprentissage est surestimé (B : +8,9 % puis "
        "+1,7 %). Parade : jugement sur le test seulement.",
        "**Sophisme du joueur.** B suppose que les numéros en retard « doivent » sortir ; un tirage sans mémoire ne "
        "rattrape rien. Le backtest le confirme.",
        "**Confondre anomalie et prédiction.** R5 et l'anti-persistance de la somme sont réels dans l'archive mais ne "
        "se reproduisent pas. Parade : exiger une validation sur des tirages qui n'ont pas servi à les trouver.",
        "**Fuite d'information.** Parade : calcul strictement chronologique, blocs de 5, test unitaire.",
        "**Degrés de liberté du chercheur sur E.** L'objectif de E a été affiné en regardant les données complètes "
        "(par exemple l'abandon du terme d'étendue, qui poussait à inclure un petit numéro). Parade partielle : la "
        "mesure du backtest est chronologique et le mécanisme est validé par la théorie ; la parade complète est le "
        "protocole prospectif.",
        "**Risque de modèle.** La popularité pourrait évoluer (mode des numéros, jeux automatiques « Flash ») ; elle "
        "est réestimée avant chaque bloc et surveillée par E1.",
    ]))
    B.append(("h3", "Significatif ou coïncidence"))
    B.append(("table", pd.DataFrame([
        {"Résultat": "Popularité des numéros → rapports de gains", "Statut": "significatif et robuste",
         "Preuve": f"hors échantillon, chaque régime, pentes conformes à la théorie (corrélation {fdec(r_u2, 2)})"},
        {"Résultat": "Rapports plus élevés des grilles E gagnantes", "Statut": "significatif",
         "Preuve": f"z = {fdec(rr_tr.loc['E', 'z'], 1)} (2012-2017) et {fdec(rr_te.loc['E', 'z'], 1)} (2017-2026)"},
        {"Résultat": "Excès de numéros communs en R5", "Statut": "significatif dans l'archive, non exploitable",
         "Preuve": f"p ≈ 0,001 (phase 1, correction incluse) ; absent depuis 2019 ; temps réel p = {fp(live_p)}"},
        {"Résultat": "Anti-persistance de la somme (2017-2026)", "Statut": "anomalie non reproduite",
         "Preuve": "absente sur 2012-2017, de signe inverse sur 2008-2017 ; hypothèse F à tester"},
        {"Résultat": f"Fréquences sur 50 tirages (z = {fz(fr50.z)})", "Statut": "coïncidence",
         "Preuve": f"p de Holm {fp(fr50.p_holm)}"},
        {"Résultat": f"Réglage B en apprentissage ({fsign_pct(s_tr.loc['B', 'ecart_relatif'])})",
         "Statut": "artefact de sélection", "Preuve": f"test : {fsign_pct(s_te.loc['B', 'ecart_relatif'])}"},
    ])))
    B.append(("h3", "Conclusion"))
    B.append(("p", "J'ai testé les quatre familles d'approches demandées et une cinquième, sans m'arrêter à la "
                   "conclusion de la phase 1. Résultat : **aucun avantage démontré pour prédire les numéros**, et "
                   "**un avantage démontré sur ce que rapporte une grille gagnante**, par le choix de combinaisons "
                   "peu jouées. Ce second avantage est réel et mesurable, mais il ne transforme pas le Loto en jeu "
                   "favorable. Ce qui me ferait changer d'avis sur A, B ou C : une performance significative après "
                   "correction de Holm sur les tirages futurs du protocole, et non une nouvelle anomalie trouvée dans "
                   "l'archive."))

    # ================================================================ 9. reproduction
    B.append(("h2", "9. Reproduction"))
    B.append(("code", "python -m lotoforensics strategie          # analyses, backtest, figures, rapport, grilles\n"
                      "sha256sum reports/strategie/grilles_preenregistrees.json   # vérifie l'empreinte publiée\n"
                      "python -m pytest tests/                    # dont le test de non-fuite"))
    B.append(("p", "Résultats agrégés dans `reports/strategie/resultats/`, figures dans `reports/strategie/figures/`. "
                   "Le détail tirage par tirage du backtest (dérivé des rapports FDJ) reste hors du dépôt, comme les "
                   "archives elles-mêmes."))
    return B


def write_report() -> tuple[Path, Path]:
    blocks = build_blocks()
    md = OUT / "strategie.md"
    html = OUT / "strategie.html"
    md.write_text(to_markdown(blocks, fig_prefix="figures/"), encoding="utf-8")
    html.write_text(to_html(blocks, TITLE, FIG), encoding="utf-8")
    print(f"rapport phase 2 écrit : {md} et {html}")
    return md, html


def write_web(outdir: Path | None = None) -> Path:
    outdir = Path(outdir) if outdir else OUT / "web"
    (outdir / "figures").mkdir(parents=True, exist_ok=True)
    blocks = build_blocks()
    for b in blocks:
        if b[0] == "fig" and (FIG / b[1]).exists():
            shutil.copy2(FIG / b[1], outdir / "figures" / b[1])
    desc = _html.escape(WEB_DESCRIPTION)
    head = f'<meta name="claude:search" content="{desc}"><meta name="description" content="{desc}">'
    index = outdir / "index.html"
    index.write_text(to_html(blocks, WEB_TITLE, FIG, embed_figures=False, head_extra=head), encoding="utf-8")
    print(f"version web écrite : {index}")
    return index
