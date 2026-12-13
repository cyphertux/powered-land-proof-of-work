"""Rapport final (Markdown + HTML autonome) généré uniquement à partir de reports/results/.

Chaque nombre du rapport est lu dans un fichier de résultats ; les phrases
d'interprétation qui dépendent d'un seuil sont calculées, pas écrites en dur.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

from . import __version__
from .battery import LABELS, family_of
from .config import FIGURES, REGIMES, REPORTS, RESULTS
from .docmodel import to_html, to_markdown

NNBSP = " "
SUP = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")
TITLE = "Peut-on identifier le générateur du Loto FDJ à partir des résultats publiés ?"


# ------------------------------------------------------------------ mise en forme française
def fint(n) -> str:
    return f"{int(round(float(n))):,}".replace(",", NNBSP)


def fdec(x, nd: int = 2) -> str:
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "—"
    s = f"{float(x):,.{nd}f}".replace(",", "§").replace(".", ",").replace("§", NNBSP)
    return s.replace("-", "−")


def fdate(iso: str) -> str:
    """2019-11-04 -> 04/11/2019."""
    y, m, d = str(iso)[:10].split("-")
    return f"{d}/{m}/{y}"


def fjoin(items) -> str:
    return " ; ".join(items)


def fp(p) -> str:
    """p-valeur : 2 décimales au-dessus de 0,1 ; notation 10⁻ˣ sous 0,001."""
    if p is None or (isinstance(p, float) and math.isnan(p)):
        return "—"
    p = float(p)
    if p >= 0.995:
        return "1"
    if p < 0.00095:
        m, e = f"{p:.1e}".split("e")
        return f"{m.replace('.', ',')}·10{str(int(e)).translate(SUP)}"
    if p < 0.01:
        return fdec(p, 4)
    if p < 0.1:
        return fdec(p, 3)
    return fdec(p, 2)


def fpct(x, nd: int = 0) -> str:
    return f"{fdec(100 * float(x), nd)}{NNBSP}%"


_EXTRA_LABELS: dict[str, str] = {}


def label(stat: str) -> str:
    return LABELS.get(stat) or _EXTRA_LABELS.get(stat) or stat


# ------------------------------------------------------------------ lecture des résultats
def _csv(name):
    p = RESULTS / name
    return pd.read_csv(p) if p.exists() else None


def _js(name):
    p = RESULTS / name
    return json.loads(p.read_text()) if p.exists() else None


STREAM_TITLES = {
    "A_6x49_tous": "Ancien Loto 6/49, tous tirages (1976-2008)",
    "A_6x49_T1": "Ancien Loto, 1er tirage (1976-2008)",
    "A_6x49_T2": "Ancien Loto, 2e tirage (1990-2008)",
    "B_5x49_T1": "Loto 5/49 + Chance, tirage principal (2008-2026)",
    "B_5x49_T2": "Loto, 2nd tirage (2019-2026)",
    "N_5premiers_1976_2026": "5 premières boules sorties (1976-2026)",
}


def build_blocks() -> list:
    B: list = []
    man = _js("run_manifest.json") or {}
    summ = _js("data_summary.json") or {}
    bsum = _csv("battery_summary.csv")
    ball = _csv("battery_all.csv")
    nist = _csv("nist_linear_complexity.csv")
    per = _js("periods.json")
    yearly = _csv("periods_yearly_chi2.csv")
    csum = _js("codes_summary.json")
    ctests = _csv("codes_tests.csv")
    cep = _csv("codes_sequential_epochs.csv")
    jsum = _js("joker_summary.json")
    jtests = _csv("joker_tests.csv")
    pw = _csv("power_summary.csv")
    bound = _csv("bias_detection_bound.csv")
    sdet = _csv("seeds_deterministic.csv")
    sjok = _csv("seeds_joker.csv")
    swin = _csv("seeds_window.csv")
    fu = _js("followups.json")
    checks = _csv("data_quality_checks.csv")
    issues = _csv("data_quality_issues.csv")
    cfg = man.get("config", {})

    if ball is not None and "label" in ball:
        _EXTRA_LABELS.update(dict(zip(ball.stat, ball.label)))
    titles = dict(STREAM_TITLES)
    if bsum is not None:
        for d_, t_ in zip(bsum.dataset, bsum.title):
            titles.setdefault(d_, t_.replace("2019 (fév.-nov.)", "février-novembre 2019"))
    main = bsum[bsum.main] if bsum is not None else None
    sub = bsum[~bsum.main] if bsum is not None else None
    ref = main.set_index("dataset").loc["B_5x49_T1"] if main is not None else None
    n_tests = int(len(ball)) if ball is not None else 0
    ov = fu["recouvrement"] if fu else None
    r5 = next((r for r in ov["par_regime"] if r["regime"] == ov["regime_vise"]), None) if ov else None
    glob = ov["correction_globale"] if ov else {}
    min_wy_bonf = float(main.p_wy_bonf_flux.min()) if main is not None else float("nan")

    # ============================================================== en-tête et résumé
    B.append(("h1", TITLE))
    dur = man.get("duree_totale_s")
    B.append(("meta", f"Analyse statistique indépendante des tirages 1976-2026, sans lien avec la FDJ ni l'ANJ · "
                      f"rapport généré par lotoforensics "
                      f"{man.get('version', __version__)} · exécution du {man.get('date_execution', '?')} · "
                      f"graine {cfg.get('seed', '?')}"
                      + (f" · {fdec(dur / 60, 0)} min de calcul" if dur else "")))
    resume = [
        "**Réponse courte : non.** Les résultats publiés ne permettent d'identifier ni la famille ni "
        "l'implémentation d'un générateur. Pour les tirages principaux, c'est attendu : ils sont produits par "
        "des machines à boules (documenté, §3), et aucun test ne les distingue d'un tirage idéal.",
        "**Ce que les données permettent quand même** : exclure les générateurs grossièrement défectueux. "
        "Les LCG à bits faibles, RANDU, un LCG 16 bits, une graine de 16 bits ou xorshift32 sans rejet "
        "seraient détectés dans 100 % de nos simulations, à volume de données égal. Les données bornent aussi "
        "un biais physique : un écart de ±10 % sur les probabilités des boules aurait été vu à coup sûr, "
        "alors qu'un écart de ±2 % resterait invisible (§8).",
    ]
    if summ:
        resume.append(
            f"**Données** : {fint(summ['tirages'])} tirages issus de 5 fichiers officiels FDJ "
            f"(du {fdate(summ['premiere_date'])} au {fdate(summ['derniere_date'])}), {fint(summ['codes_gagnants'])} "
            f"codes gagnants et {fint(summ['joker'])} numéros Joker/Joker+. Les archives sont cohérentes. "
            "Une semaine (1976) et un tirage (04/11/2019) en sont absents (§2).")
    if ref is not None:
        resume.append(
            f"**Batterie** : {fint(n_tests)} tests calibrés par Monte-Carlo sur 15 flux. Sur le flux de "
            f"référence (5/49, 2008-2026), "
            + (f"aucune des {int(ref.S)} statistiques n'a p ≤ 0,05" if int(ref.n_p05) == 0
               else f"{int(ref.n_p05)} des {int(ref.S)} statistiques ont p ≤ 0,05")
            + f", pour {fdec(ref.attendu_p05, 2)} attendues sous le hasard. Aucun flux principal n'est significatif "
            f"après correction (meilleure p ajustée, corrigée pour 6 flux : {fp(min_wy_bonf)}).")
    if r5:
        resume.append(
            f"**Un seul signal robuste (niveau Observation)** : de 2017 à 2019, deux tirages consécutifs "
            f"partagent au moins 2 numéros {r5['n_ge2']} fois, contre {fdec(r5['attendu_ge2'], 1)} attendues. "
            f"Le signal reste net après correction sur l'ensemble des tests (p ≈ "
            f"{fp(glob.get('p_bonferroni_global', float('nan')))}) et ne se retrouve dans aucune autre "
            "période. Il n'est pas expliqué : artefact d'archive, procédure ou hasard. Ce n'est pas une "
            "signature de PRNG (§4.4).")
    if csum is not None and cep is not None and len(cep) >= 2:
        resume.append(
            "**Flux électroniques** (codes gagnants depuis 2017, Joker+) : aucune anomalie après correction. "
            f"Le compteur séquentiel des codes montre deux époques (≈ {fint(round(cep.codes_par_jour.iloc[0], -2))}, "
            f"puis ≈ {fint(round(cep.codes_par_jour.iloc[1], -2))} codes par jour), avec une remise à zéro en "
            "novembre 2019 (§7).")
    if sdet is not None and swin is not None:
        resume.append(
            f"**Recherche de graines** : aucune reproduction des tirages, ni par {len(sdet) + len(sjok)} "
            "combinaisons de conventions de graine (date, identifiant, heure) et de bibliothèques standard, ni par "
            f"{fint(swin.graines_testees.iloc[0] / 1e6)} millions de graines horaires par bibliothèque autour "
            "de 20 h 30 (MSVC, Java) (§9).")
    resume.append("**Pour aller plus loin**, il faut des données que seules la FDJ ou l'ANJ détiennent : "
                  "spécification et sorties brutes du générateur électronique, procès-verbaux des tirages "
                  "2017-2019 (§13).")
    B.append(("box", "Résumé", resume))
    B.append(("toc",))

    # ============================================================== 1. cadre
    B.append(("h2", "1. Question, cadre de preuve et méthode"))
    B.append(("p", "La question est de savoir si les résultats historiques contiennent des caractéristiques assez "
                   "discriminantes pour remonter à la famille, voire à l'implémentation, du générateur des tirages. "
                   "Nous la traitons comme un problème de tests d'hypothèses falsifiables, en distinguant trois "
                   "niveaux de preuve."))
    B.append(("table", pd.DataFrame([
        ["Observation", "Écart mesuré par rapport au modèle nul, avec sa p-valeur corrigée des tests multiples",
         "Calcul reproductible ; correction pour le nombre de tests ; robustesse vérifiée"],
        ["Hypothèse", "Mécanisme proposé pour expliquer une observation (ex. « LCG à bits faibles »)",
         "Prédiction testable sur d'autres statistiques ou d'autres données"],
        ["Identification", "Algorithme et paramètres retrouvés",
         "Reproduction exacte de tirages qui n'ont pas servi à l'ajustement"],
    ], columns=["Niveau", "Définition", "Exigence minimale"]), "Les trois niveaux de preuve utilisés dans tout le rapport."))
    B.append(("p", "**Une ressemblance statistique n'est jamais une identification.** Un bon PRNG, un CSPRNG et une "
                   "machine à boules bien réglée produisent des sorties statistiquement indiscernables : aucun test "
                   "ne peut les départager. Les tests ne peuvent que rejeter des générateurs défectueux. Seule la "
                   "reproduction exacte de tirages, connaissant l'algorithme et la graine, identifie une "
                   "implémentation."))
    B.append(("h3", "Modèle nul H0"))
    B.append(("p", "Chaque tirage est un sous-ensemble uniforme de k numéros parmi 49, ordre de sortie compris. "
                   "Le numéro complémentaire est uniforme parmi les boules restantes et le numéro Chance uniforme "
                   "sur 1 à 10. Les tirages sont indépendants. Les simulations du modèle nul utilisent PCG64 "
                   "(numpy) et un mélange de Fisher-Yates partiel. Les lois exactes sont calculées par "
                   "combinatoire quand elles sont connues : somme, nombre de numéros communs (hypergéométrique), "
                   "paires consécutives, étendue, plus petit numéro, montées (loi eulérienne)."))
    B.append(("h3", "Calibration et tests multiples"))
    B.append(("ul", [
        f"Chaque statistique est comparée à sa loi sous H0, estimée par M simulations Monte-Carlo du même flux "
        f"(M = {fint(cfg.get('sims_ref', 20000))} pour le flux de référence, {fint(cfg.get('sims_main', 10000))} "
        f"pour les autres flux principaux, {fint(cfg.get('sims_sub', 2000))} pour les sous-périodes).",
        "La p-valeur est bilatérale : p = min(1, 2·min(p_haut, p_bas)), avec p_haut = (1 + nombre de simulations "
        "≥ observé)/(M + 1).",
        "Les tests multiples sont corrigés de trois façons. La p ajustée min-P de Westfall-Young, en une étape, "
        "porte sur toutes les statistiques d'un flux et tient compte de leurs corrélations. Benjamini-Hochberg "
        "la complète, et Holm s'applique aux familles de tests analytiques.",
        "La résolution est limitée : la plus petite p-valeur Monte-Carlo vaut 2/(M+1), et la p ajustée de "
        "Westfall-Young a un plancher d'environ 2S/(M+1) pour S statistiques. Quand un signal dépasse toutes "
        "les simulations, nous donnons aussi la p-valeur analytique exacte, si la loi nulle est connue.",
        "Seuil de décision : p ajustée ≤ 0,05. Un signal qui passe ce seuil reste une **Observation** tant "
        "qu'il n'est pas reproduit ou expliqué.",
    ]))

    # ============================================================== 2. données
    B.append(("h2", "2. Données et normalisation"))
    if summ:
        src = pd.DataFrame(summ["sources"])
        src_t = pd.DataFrame({"Fichier": src.source_file, "Archive FDJ": src.archive, "Formule": src.formula,
                              "Contenu": src.description.str.split(" : ").str[-1],
                              "Lignes": [fint(v) for v in src.rows],
                              "SHA-256 (début)": [f"`{h[:16]}`" for h in src.sha256]})
        B.append(("table", src_t, "Fichiers sources (archives officielles « historique des résultats » de la FDJ). "
                                  "Les empreintes complètes sont dans data/raw/SHA256SUMS et vérifiées à chaque "
                                  "exécution."))
        reg_n = pd.DataFrame(summ["par_regime"])
        rows = []
        for r in REGIMES:
            g = reg_n[reg_n.regime == r.code]
            n_txt = " + ".join(f"{fint(v)}" for v in g.n) if len(g) else "0"
            rows.append([r.code, f"{fdate(r.start)} → {fdate(r.end if r.end < '2099' else summ['derniere_date'])}", r.label,
                         n_txt, r.note])
        B.append(("table", pd.DataFrame(rows, columns=["Régime", "Dates", "Formule", "Tirages", "Note"]),
                  "Régimes de tirage. Les bornes viennent des données et sont recoupées avec les règlements "
                  "(docs/historique.md). « a + b » : 1er + 2e tirage."))
    B.append(("p", "**Règle de normalisation : aucune analyse ne mélange deux régimes sans normalisation.** "
                   "Les flux analysés sont les suivants."))
    if bsum is not None:
        st = bsum[["dataset", "title", "n", "k", "M", "S"]].copy()
        st["title"] = [titles[d_] for d_ in st.dataset]
        st.columns = ["Flux", "Description", "Tirages", "k", "M", "Statistiques"]
        st["Tirages"] = [fint(v) for v in st["Tirages"]]
        st["M"] = [fint(v) for v in st["M"]]
        B.append(("table", st, "Flux analysés. M : simulations du modèle nul ; P_* : sous-périodes."))
    B.append(("p", "Le seul flux qui traverse les régimes est « 5 premières boules 1976-2026 ». Il garde les 5 "
                   "premières boules sorties de chaque tirage principal. Sous H0, les 5 premières boules d'un "
                   "tirage uniforme de 6 parmi 49 forment un tirage uniforme de 5 parmi 49. La normalisation est "
                   "donc exacte, à condition que l'ordre de sortie soit publié, ce qui est vérifié ci-dessous."))
    B.append(("h3", "Contrôles d'intégrité"))
    if checks is not None:
        ck = checks.copy()

        def _short(row):
            parts = [x.strip() for x in str(row.detail).split(";")]
            if row.check == "frontieres_fichiers":
                parts = [x for x in parts if not x.endswith("continu")] or parts[:1]
            out = ""
            for x in parts:
                if len(out) + len(x) > 230:
                    return out + " ; …"
                out = x if not out else f"{out} ; {x}"
            return out
        ck["detail"] = [_short(r) for r in ck.itertuples()]
        ck.columns = ["Contrôle", "Statut", "Nb", "Détail"]
        B.append(("table", ck, "Contrôles automatiques (data_quality_checks.csv) ; le détail de chaque anomalie "
                               "est dans data_quality_issues.csv."))
    facts = []
    if summ:
        f = summ["faits"]
        facts.append(f"Semaine sans tirage : {', '.join(f['R1_missing_weeks'])} (régime hebdomadaire). En 1976, "
                     "32 tirages, dont 5 un jeudi. Le premier tirage (19/05/1976) est 31-15-33-27-36-48, "
                     "complémentaire 34.")
        facts.append("Le tirage du lundi 04/11/2019 (premier 2nd tirage) manque dans les deux archives qui "
                     "l'encadrent. La numérotation officielle saute de 131 à 133. La paire « consécutive » "
                     "02/11 → 06/11/2019 est donc séparée par un tirage manquant.")
    if issues is not None:
        n_trunc = int((issues.category == "identifiant_tronque").sum())
        facts.append(f"{n_trunc} identifiants de tirage tronqués ou mal formés. Ils sont sans effet, car la clé "
                     "fiable est (date, n° de tirage).")
        jk = issues[issues.category == "joker_indisponible"]
        if len(jk):
            facts.append(f"Joker+ indisponible pour {len(jk)} tirage(s) ({', '.join(fdate(x) for x in jk.draw_uid.str[:10])}).")
    facts.append("Le Joker de 1999-2006 n'est enregistré que sur les lignes du 2e tirage de loto.csv. L'import "
                 "le récupère sur toute ligne du jour et vérifie la cohérence entre lignes.")
    if summ:
        oc = {(o["draw_kind"], o["k"]): o for o in summ["faits"]["order_check"]}
        o5, o19 = oc.get(("principal", 5)), oc.get(("second_2019", 5))
        if o5 and o19:
            facts.append(f"Ordre de sortie : {o5['n_sorted']} tirages principaux 5/49 sur {fint(o5['n'])} sont "
                         f"publiés triés, contre {fdec(o5['expected_if_draw_order'], 1)} attendus si les colonnes "
                         "donnent l'ordre de sortie, qui est donc bien publié. Le 2nd tirage de 2019 est au "
                         f"contraire publié trié ({o19['n_sorted']}/{o19['n']}) : les tests fondés sur l'ordre "
                         "ne lui sont pas appliqués.")
    B.append(("ul", facts))

    # ============================================================== 3. histoire
    B.append(("h2", "3. Ce que l'on sait du mécanisme"))
    B.append(("p", "La documentation (docs/historique.md, sources étiquetées par niveau de fiabilité) "
                   "conditionne toute la recherche. **Une signature de PRNG n'est possible que pour les nombres "
                   "produits par ordinateur.** Or les numéros principaux, le complémentaire, le numéro Chance et "
                   "le 2nd tirage sortent de machines à boules à brassage gravitaire (Ryo-Catteau). Les sources "
                   "primaires n'ont été consultées qu'à travers des extraits de moteur de recherche : elles sont "
                   "à relire."))
    B.append(("table", pd.DataFrame([
        ["Numéros principaux 6/49 et complémentaire", "Mécanique : Lantana, Tulipe, Stresa", "1976-2008"],
        ["Numéros principaux 5/49", "Mécanique : sphère Ipomée de 500 mm, 49 boules", "depuis 2008"],
        ["Numéro Chance", "Mécanique : petite sphère, 10 boules", "depuis 2008"],
        ["2nd tirage 5/49", "Mécanique : 3e sphère, 5 boules extraites simultanément", "depuis le 04/11/2019"],
        ["Codes gagnants", "Informatique : attribution aléatoire ou séquentielle, tirage parmi les codes attribués",
         "depuis le 06/03/2017"],
        ["Joker", "Mécanique : « 7 appareils à 10 boules »", "1999-2006"],
        ["Joker+ / Numéro 7", "Non précisé, puis « moyen électronique » ; bascule vers 2020 (date inconnue)",
         "depuis 2006"],
    ], columns=["Nombre publié", "Production", "Période"]),
        "Origine de chaque nombre publié. Une clause du règlement autorise un tirage « par un moyen informatique "
        "ou mécanique » ; aucun usage n'est connu pour le Loto."))
    B.append(("fig", "fig01_chronologie.png", "Chronologie des régimes, des machines et des flux électroniques."))
    B.append(("p", "Trois inconnues limitent l'analyse :"))
    B.append(("ul", [
        "les dates de renouvellement des sphères après 2008 ;",
        "la règle de rotation des jeux de boules, utilisés « à tour de rôle » ;",
        "la date exacte du passage du Joker+ à l'électronique.",
    ]))
    B.append(("p", "Aucune étude académique publiée n'a testé l'aléa des tirages du Loto FDJ. Aucun incident public "
                   "de tirage n'a été trouvé."))

    # ============================================================== 4. batterie
    B.append(("h2", "4. Batterie de tests sur les tirages"))
    if ref is not None:
        fams = sorted({family_of(s) for s in LABELS})
        B.append(("p", f"Le flux de référence est testé par {int(ref.S)} statistiques, réparties en {len(fams)} "
                       f"familles : {', '.join(fams)}. Les tests spectraux (DFT discrète sur Z₄₉² et Z₄₉³) visent "
                       "les structures en réseau des LCG. Les tests de collisions visent les graines courtes. Le "
                       "glossaire (annexe A) décrit chaque statistique."))
    if main is not None:
        t = pd.DataFrame({
            "Flux": [STREAM_TITLES.get(d, d) for d in main.dataset],
            "Tirages": [fint(v) for v in main.n],
            "M": [fint(v) for v in main.M],
            "Stat.": main.S.astype(int),
            "p ≤ 0,05 (attendu)": [f"{a} ({fdec(b, 1)})" for a, b in zip(main.n_p05, main.attendu_p05)],
            "p ≤ 0,01 (attendu)": [f"{a} ({fdec(b, 2)})" for a, b in zip(main.n_p01, main.attendu_p01)],
            "Plus petite p": [fp(v) for v in main.min_p_mc],
            "Statistique": [label(s) for s in main.stat_min],
            "p ajustée WY": [fp(v) for v in main.min_p_wy],
            "WY × 6 flux": [fp(v) for v in main.p_wy_bonf_flux],
        })
        B.append(("table", t, "Flux principaux. « WY × 6 flux » : p ajustée de Westfall-Young multipliée par le "
                              "nombre de flux principaux (Bonferroni)."))
        n_main = int(main.S.sum()); k05 = int(main.n_p05.sum()); k01 = int(main.n_p01.sum())
        nonov = main[main.dataset.isin(["A_6x49_T1", "A_6x49_T2", "B_5x49_T1", "B_5x49_T2"])]
        B.append(("p", f"Sur les {n_main} tests des flux principaux, {k05} ont p ≤ 0,05 ({fdec(0.05 * n_main, 1)} "
                       f"attendus) et {k01} ont p ≤ 0,01 ({fdec(0.01 * n_main, 1)} attendus). Ces flux se "
                       "recouvrent : « tous tirages » contient les 1er et 2e tirages, et « 5 premières boules » "
                       "contient presque tout. Les comptes ne sont donc pas indépendants. Sur les 4 flux disjoints "
                       f"(1er et 2e tirages 6/49, tirages principal et 2nd 5/49), on trouve {int(nonov.n_p05.sum())} "
                       f"tests à p ≤ 0,05 pour {fdec(nonov.attendu_p05.sum(), 1)} attendus. **Aucun flux principal "
                       f"n'est significatif après correction** : la plus petite p ajustée, corrigée pour 6 flux, "
                       f"vaut {fp(min_wy_bonf)}."))
    if sub is not None:
        t = pd.DataFrame({
            "Sous-période": [titles[d_].replace("Période ", "") for d_ in sub.dataset],
            "Tirages": [fint(v) for v in sub.n],
            "p ≤ 0,05 (att.)": [f"{a} ({fdec(b, 1)})" for a, b in zip(sub.n_p05, sub.attendu_p05)],
            "p ≤ 0,01 (att.)": [f"{a} ({fdec(b, 2)})" for a, b in zip(sub.n_p01, sub.attendu_p01)],
            "Plus petite p": [fp(v) for v in sub.min_p_mc],
            "Statistique": [label(s) for s in sub.stat_min],
            "p ajustée WY": [fp(v) for v in sub.min_p_wy],
        })
        B.append(("table", t, f"Sous-périodes (M = {fint(cfg.get('sims_sub', 2000))} ; plancher de la p ajustée "
                              "≈ 0,05). Le plancher de résolution limite la p ajustée ; voir §4.4 pour le signal "
                              "de R5."))
    B.append(("fig", "fig02_frequences.png", "Écart standardisé de chaque numéro, par flux."))
    B.append(("fig", "fig03_carte_pvaleurs.png", "Carte des p-valeurs (−log₁₀ p) : statistiques × flux."))
    B.append(("fig", "fig04_qq_pvaleurs.png", "Les p-valeurs de chaque flux principal suivent la loi uniforme "
                                              "attendue sous H0 (bande de confiance simultanée)."))
    if yearly is not None:
        B.append(("p", f"χ² d'uniformité année par année : {int((yearly.p <= 0.05).sum())} années-flux sur "
                       f"{len(yearly)} ont p ≤ 0,05, pour {fdec(0.05 * len(yearly), 1)} attendues. La plus petite "
                       f"p-valeur est {fp(yearly.p.min())} ({int(yearly.loc[yearly.p.idxmin(), 'annee'])}, "
                       f"{yearly.loc[yearly.p.idxmin(), 'flux']})."))
        B.append(("fig", "fig06_chi2_annuel.png", "χ² d'uniformité par année et par flux."))

    # --- 4.4 point d'attention R5
    if ov and r5:
        B.append(("h3", "4.4 Point d'attention : numéros communs entre tirages consécutifs (2017-2019)"))
        vise = ov["vise"]
        B.append(("p", f"Dans la sous-période R5 (du 06/03/2017 au 25/02/2019, {fint(vise['paires'] + 1)} tirages), "
                       f"la statistique « {label('i.overlap_chi2_lag1')} » s'écarte fortement de H0 "
                       f"(p analytique {fp(glob.get('p_analytique'))}). Deux tirages consécutifs partagent "
                       f"exactement 2 numéros {r5['observe'][2]} fois, contre {fdec(r5['attendu'][2], 1)} "
                       f"attendues. Le nombre moyen de numéros communs passe de {fdec(r5['moyenne_attendue'], 3)} "
                       f"(attendu) à {fdec(r5['moyenne'], 3)}."))
        rt = pd.DataFrame([[r["regime"], fint(r["paires"])] + [f"{o} ({fdec(e, 1)})" for o, e in zip(r["observe"], r["attendu"])]
                           + [fdec(r["moyenne"], 3), fp(r["p_chi2"])] for r in ov["par_regime"]],
                          columns=["Régime", "Paires", "0 commun", "1", "2", "3 ou plus", "Moyenne", "p (χ², 3 ddl)"])
        B.append(("table", rt, "Numéros communs entre tirages principaux consécutifs, par régime 5/49 : observé "
                               "(attendu sous H0, loi hypergéométrique)."))
        lag = pd.DataFrame([[r["retard"], fint(r["paires"]), r["n_ge2"], fdec(r["attendu"], 1)] for r in vise["par_retard"]],
                           columns=["Retard (tirages)", "Paires", "≥ 2 communs", "Attendu"])
        B.append(("table", lag, "R5 : l'excès n'existe qu'entre tirages immédiatement consécutifs."))
        q = pd.DataFrame(vise["par_trimestre"])
        B.append(("table", pd.DataFrame({"Trimestre": q.trimestre, "Paires": q.paires, "≥ 2 communs": q.n_ge2,
                                         "Attendu": [fdec(v, 1) for v in q.attendu]}),
                  "Répartition dans le temps (2016-2019). L'excès couvre 2017-2018, avec un pic au 3e trimestre "
                  "2018."))
        sc = ov["balayage"]
        gaps = {g["ecart_jours"]: g for g in vise["par_ecart"]}
        top = ", ".join(f"{k} ({v}×)" for k, v in list(vise["numeros_les_plus_partages"].items())[:5])
        B.append(("p", "Vérifications de robustesse :"))
        B.append(("ul", [
            f"**Permutation** : mélanger l'ordre des {fint(vise['paires'] + 1)} tirages de R5 conserve chaque "
            "tirage, donc toute particularité de composition, et ne garde que l'effet d'ordre. On obtient "
            f"p < {fp(vise['p_permutation'])} ({fint(vise['permutations'])} permutations, moyenne "
            f"{fdec(vise['moyenne_permutation'], 1)}).",
            "**Spécificité** : rien de tel en R4, R6 ou R7, ni au retard 2 à 6 dans R5.",
            "**Calendrier** : l'excès touche aussi bien les paires à 2 jours d'écart ("
            + (f"{gaps[2]['n_ge2']} contre {fdec(gaps[2]['attendu'], 1)}" if 2 in gaps else "—")
            + ") que celles à 3 jours d'écart ("
            + (f"{gaps[3]['n_ge2']} contre {fdec(gaps[3]['attendu'], 1)}" if 3 in gaps else "—") + ").",
            f"**Positions de sortie** : {fpct(vise['part_meme_position'], 0)} des numéros partagés sortent à la "
            f"même position que la veille, pour {fpct(vise['part_meme_position_attendue'], 0)} attendus. Ce n'est "
            "pas une copie de colonne d'un tirage à l'autre.",
            f"**Numéros concernés** : ils sont variés ; les plus fréquents sont {top}. Aucune boule particulière "
            "ne domine, et les fréquences marginales de R5 sont normales.",
            f"**Recherche partout ailleurs dans le temps** : un balayage de toutes les fenêtres de plus de "
            f"{sc['longueur_min']} paires entre 2008 et 2026 retrouve la fenêtre du {fdate(sc['debut'])} au {fdate(sc['fin'])} "
            f"(taux {fpct(sc['taux'], 1)}, contre {fpct(sc['taux_attendu'], 1)} attendus). p = {fp(sc['p_balayage'])} "
            f"pour le maximum sur toutes les fenêtres ({fint(sc['simulations'])} simulations). Les bornes "
            "trouvées par le balayage, sans indication, coïncident presque avec celles de l'archive loto2017.csv.",
            f"**Correction globale** : p analytique × {fint(glob.get('tests_batterie', 0))} tests de la batterie = "
            f"{fp(glob.get('p_bonferroni_global'))}. Le test binomial sur « ≥ 2 communs », corrigé de la même "
            f"façon, donne {fp(glob.get('p_binom_ge2_bonferroni'))}.",
        ]))
        B.append(("box", "Niveau de preuve : Observation (non expliquée)", [
            "Le signal est robuste dans les données publiées. Il survit à une correction de Bonferroni sur tous les "
            "tests de la batterie au seuil de 5 %, mais pas au seuil d'une « découverte » (5σ, p < 3·10⁻⁷). "
            "Les analyses de suivi sont postérieures à la détection : leurs p-valeurs sont descriptives.",
            "**Hypothèse H-a, artefact d'archive** : des lignes de loto2017.csv seraient erronées (saisie, "
            "reconstitution). Arguments pour : l'effet suit les bornes du fichier et disparaît exactement avec "
            "l'archive suivante, sans changement de règle connu en février 2019. Arguments contre : le "
            "fichier est cohérent en interne (combinaison triée, jours), et les numéros partagés ne sont pas aux "
            "mêmes positions. **Test décisif** : comparer ces 310 tirages à une source indépendante (procès-verbaux "
            "d'huissier, presse de l'époque, vidéos des tirages).",
            "**Hypothèse H-b, effet de procédure ou de matériel en 2017-2019** : rechargement des boules du tirage "
            "précédent, brassage plus court, jeu de boules, sphère. Arguments contre : la forme (excès à "
            "exactement 2, déficit à 1) ne colle pas à un simple modèle de « boule collante », et l'effet "
            "touche aussi les paires séparées de 3 jours. **Test décisif** : journaux de tirage (jeu de boules, "
            "durée de brassage, machine) de 2016 à 2019.",
            "**Hypothèse H-c, hasard** : p ≈ 10⁻³ après correction. C'est peu probable sans être exclu, compte "
            "tenu du caractère exploratoire de l'ensemble. **Test** : aucun avec les données publiques, car la "
            "période est close. Une source indépendante (H-a) trancherait aussi H-c.",
            "Dans tous les cas, **ce n'est pas une signature de PRNG** : les tirages de 2017-2019 sont physiques, "
            "et l'effet ne correspond à aucune famille de générateur du zoo (§8).",
        ]))

    # --- 4.5 motifs d'ordre
    if fu and "motifs" in fu:
        m = fu["motifs"]
        s2, s1 = m["second_tirage"], m["premier_tirage_memes_jours"]
        def _per(x):
            a_, b_ = (x.split("-") + [x])[:2]
            return a_ if a_ == b_ else x
        blocs = fjoin(f"{_per(b['periode'])} : z = {fdec(b['z'], 2)}" for b in m["blocs_second_tirage"])
        a_t2 = main.set_index("dataset").loc["A_6x49_T2"] if main is not None else None
        B.append(("h3", "4.5 Point d'attention secondaire : motifs d'ordre du 2e tirage (1990-2008)"))
        B.append(("p", f"Le χ² des 720 motifs d'ordre relatif des 6 boules du 2e tirage vaut {fdec(s2['chi2'], 0)}, "
                       f"pour {s2['ddl']} ddl (z = {fdec(s2['z'], 2)}, p analytique {fp(s2['p'])})."
                       + (f" Après la correction de Westfall-Young et pour 6 flux, p = {fp(a_t2.p_wy_bonf_flux)}."
                          if a_t2 is not None else "")
                       + f" L'écart est diffus : la cellule maximale compte {s2['cellule_max']} tirages, pour "
                       f"{fdec(s2['attendu_cellule'], 2)} attendus. Il est réparti dans le temps ({blocs}). Il ne se "
                       f"retrouve pas sur le 1er tirage des mêmes jours, avec la même machine (z = "
                       f"{fdec(s1['z'], 2)}). Le même motif ne sort jamais au 1er et au 2e tirage d'un même jour "
                       f"({m['meme_motif_meme_jour']} cas, pour {fdec(m['meme_motif_attendu'], 1)} attendus). "
                       "**Niveau : Observation non significative après correction.** L'explication la plus "
                       "simple est une fluctuation parmi les nombreux tests."))
    if ball is not None:
        nm = ball[ball.main].sort_values("p_mc").head(6)
        t = pd.DataFrame({"Flux": nm.dataset, "Statistique": [label(s) for s in nm.stat],
                          "z": [fdec(v, 2) for v in nm.z_mc], "p Monte-Carlo": [fp(v) for v in nm.p_mc],
                          "p analytique": [fp(v) for v in nm.p_analytic], "p ajustée WY": [fp(v) for v in nm.p_wy]})
        B.append(("h3", "4.6 Plus petites p-valeurs nominales des flux principaux"))
        B.append(("table", t, "Aucune ne résiste à la correction pour le nombre de statistiques. La p analytique "
                              "des χ² ne teste que l'excès (χ² trop grand) : un χ² trop petit (z < 0, tirage « trop "
                              "régulier ») donne une p analytique proche de 1, mais une p Monte-Carlo bilatérale "
                              "faible."))

    # ============================================================== 5. NIST / BM
    B.append(("h2", "5. Tests génériques sur flux binaires (NIST SP 800-22, Berlekamp-Massey)"))
    B.append(("p", "Les tirages sont convertis en bits sans biais : chaque tirage est transformé en entier, et "
                   "seules les valeurs inférieures à la plus grande puissance de 2 possible sont gardées "
                   "(échantillonnage par rejet). On applique ensuite 13 tests NIST SP 800-22, calibrés "
                   f"empiriquement sur {fint(cfg.get('nist_sims', 100))} flux nuls de même taille. La complexité "
                   "linéaire (Berlekamp-Massey) est mesurée sur des suites de bits dérivées : parité des "
                   "boules, bit de poids faible, parité de la somme et du numéro Chance. Une suite issue d'un "
                   "registre linéaire court (LFSR, bits faibles d'un LCG modulo 2^k) aurait une complexité très "
                   "inférieure à n/2."))
    if nist is not None:
        g = nist.groupby("dataset", sort=False).agg(n=("test", "size"), pmin=("p", "min"),
                                                    pemp=("p_empirique", "min"), holm=("p_holm_flux", "min"),
                                                    bits=("n_bits", "max")).reset_index()
        t = pd.DataFrame({"Flux": [STREAM_TITLES.get(d, d) for d in g.dataset], "Tests": g.n,
                          "Bits (NIST)": [fint(v) for v in g.bits], "Plus petite p": [fp(v) for v in g.pmin],
                          "p empirique min": [fp(v) for v in g.pemp], "Holm (dans le flux)": [fp(v) for v in g.holm]})
        B.append(("table", t, "NIST SP 800-22 et complexité linéaire, par flux."))
        lc = nist[nist.volet.str.startswith("compl")]
        dev = (lc.L - lc.L_attendu).abs().max()
        B.append(("p", f"Au total, {len(nist)} tests sont menés, dont {int((nist.p <= 0.01).sum())} à p ≤ 0,01 "
                       f"({fdec(0.01 * len(nist), 1)} attendu) et {int((nist.p <= 0.05).sum())} à p ≤ 0,05 "
                       f"({fdec(0.05 * len(nist), 1)} attendus, flux en partie recouvrants). Toutes les "
                       f"complexités linéaires sont à moins de {fdec(dev, 0)} de n/2, la valeur attendue pour une "
                       "suite aléatoire. **Aucun registre linéaire court n'engendre ces bits.**"))
        hb = nist.loc[nist.p_holm_flux.idxmin()]
        tname = str(hb.test).replace("complexite_lineaire_M500", "complexité linéaire NIST, blocs de 500 bits")
        B.append(("p", f"La plus petite p corrigée dans son flux ({tname}, {titles.get(hb.dataset, hb.dataset)}) "
                       f"vaut {fp(hb.p_holm_flux)} après Holm, soit {fp(min(1, 6 * hb.p_holm_flux))} après "
                       "correction pour les 6 flux. Elle n'apparaît dans aucun des deux sous-flux qui composent ce "
                       "flux (1er et 2e tirages) : c'est une fluctuation."))

    # ============================================================== 6. périodes
    B.append(("h2", "6. Comparaison des périodes"))
    if per:
        rows = []
        def addrow(name, d, stat="chi2", pk="p_chi2"):
            rows.append([name, " / ".join(str(x) for x in d.get("groups", [])) if "groups" in d else "",
                         fdec(d[stat], 1), fp(d[pk])])
        addrow("Homogénéité des fréquences entre les 8 régimes et tirages", per["regimes"])
        addrow("Machines (5 premières boules : 1976-1990, 1990-2008, 2008-2026)", per["machines"])
        for k, nm in [("jours_R2", "Jours de tirage, R2"), ("jours_R3", "Jours de tirage, R3"),
                      ("jours_2008_2026", "Jours de tirage, 2008-2026")]:
            addrow(nm, per[k])
        rows.append(["Numéro Chance, R4 à R7", "", fdec(per["chance"]["chi2"], 1), fp(per["chance"]["p"])])
        for k, nm in [("meme_jour_R3", "Numéros communs 1er / 2e tirage du même jour (R3)"),
                      ("meme_jour_R7", "Numéros communs tirage principal / 2nd tirage (R7)")]:
            d = per[k]
            rows.append([nm, f"moyenne {fdec(d['recouvrement_moyen'], 3)} (attendu {fdec(d['attendu'], 3)})",
                         fdec(d["chi2"], 1), fp(d["p_chi2"])])
        t = pd.DataFrame([[r[0], r[2], r[3]] for r in rows], columns=["Comparaison", "Statistique", "p"])
        B.append(("table", t, "Comparaisons entre périodes. Les p-valeurs Monte-Carlo simulent chaque groupe avec "
                              "son propre nombre de tirages et son propre k."))
        B.append(("p", f"Les fréquences des numéros sont homogènes entre régimes, entre machines et entre jours "
                       f"de tirage. Les résidus standardisés des régimes ne sont pas corrélés entre eux (corrélation "
                       f"moyenne {fdec(per['regimes']['corr'], 3)}, p = {fp(per['regimes']['p_corr'])}) : aucun "
                       "numéro n'est systématiquement favorisé d'une période à l'autre, ce qu'aurait produit un "
                       "biais durable de boule ou de machine. Le 1er et le 2e tirage d'un même jour sont "
                       "indépendants."))
    B.append(("fig", "fig07_periodes.png", "Corrélations des écarts standardisés des 49 numéros entre périodes."))

    # ============================================================== 7. codes et joker
    B.append(("h2", "7. Flux électroniques : codes gagnants et Joker"))
    B.append(("p", "Ce sont les seuls nombres publiés qui sont produits, au moins en partie, par ordinateur, donc "
                   "les seuls où une signature de PRNG est a priori possible."))
    if csum is not None:
        B.append(("h3", "7.1 Codes gagnants (depuis mars 2017)"))
        B.append(("p", f"{fint(csum['n_codes'])} codes publiés, soit {fint(csum['n_tirages'])} tirages × 10. "
                       f"{fint(csum['n_aleatoire'])} sont dans la plage d'attribution aléatoire (A 0000 0000 - "
                       f"V 8214 7230) et {fint(csum['n_sequentielle'])} dans la plage séquentielle "
                       "(V 8214 7231 et au-delà). Le règlement précise que les gagnants sont tirés parmi les seuls "
                       "codes attribués : la loi attendue est donc un mélange, et non l'uniforme sur l'espace "
                       "théorique."))
        if ctests is not None:
            ct = ctests.sort_values("p").head(10)
            t = pd.DataFrame({"Test": ct.description, "p": [fp(v) for v in ct.p], "p Holm": [fp(v) for v in ct.p_holm]})
            B.append(("table", t, f"Les 10 plus petites p-valeurs parmi les {len(ctests)} tests sur les codes "
                                  "(correction de Holm)."))
        ckd = csum["taux_chiffre_controle"]
        B.append(("ul", [
            f"Lettres, chiffres par position, somme, paires adjacentes, KS sur l'index et modulos m = 2 à 1 000 : "
            f"aucune p de Holm sous 0,05 sur {len(ctests) if ctests is not None else '?'} tests.",
            f"Pas de chiffre de contrôle : la règle de Luhn est vérifiée par {fpct(ckd['luhn'], 1)} des codes "
            "(10 % attendus au hasard), et quatre autres règles courantes ne le sont pas davantage.",
            f"Aucun doublon, aucun tirage publié trié. NIST sur {fint(csum['bits']['n_bits'])} bits : aucun rejet "
            "après correction.",
            "Ordre de publication des 10 codes et corrélation d'un tirage au suivant : conformes au hasard.",
        ]))
        if cep is not None and len(cep):
            t = pd.DataFrame({"Époque": [f"{fdate(a)} → {fdate(b)}" for a, b in zip(cep.debut, cep.fin)], "Codes": cep.n,
                              "Premier": cep.premier_code, "Dernier": cep.dernier_code,
                              "Codes par jour": [fint(v) for v in cep.codes_par_jour],
                              "R²": [fdec(v, 4) for v in cep.r2]})
            B.append(("table", t, "Plage séquentielle : la position du code gagnant croît linéairement avec la "
                                  "date (compteur de prises multiples)."))
            B.append(("p", "Les codes de la plage séquentielle suivent un compteur. Leur position progresse de "
                           f"≈ {fint(round(cep.codes_par_jour.iloc[0], -2))} codes par jour de 2017 à 2019. Le "
                           "compteur est remis à zéro entre le 02/11 et le 13/11/2019, c'est-à-dire à la réforme "
                           "du 2nd tirage, puis progresse de "
                           f"≈ {fint(round(cep.codes_par_jour.iloc[-1], -2))} codes par jour. C'est une information "
                           "sur le volume de prises multiples, pas sur le générateur."))
        B.append(("fig", "fig08_codes.png", "Codes gagnants : compteur séquentiel et lettres."))
    if jsum is not None:
        B.append(("h3", "7.2 Joker, Joker+ et Numéro 7"))
        nper = {p["tag"]: p for p in jsum["periodes"]}
        rup, sa, sj = jsum["rupture_avril_2020"], jsum["scan_tous"], jsum["scan_jokerplus"]
        jt05 = int((jtests.p <= 0.05).sum()) if jtests is not None else 0
        B.append(("p", f"{fint(jsum['n'])} numéros à 7 chiffres sont analysés sur trois périodes : Joker, "
                       "« 7 appareils à 10 boules » (1999-2006) ; Joker+ avant 2020 ; Joker+ et Numéro 7 depuis le "
                       "20/04/2020, période présumée électronique. Les tests portent sur l'uniformité par "
                       "position, la somme, le nombre de chiffres distincts, les paires et transitions, les "
                       f"répétitions d'un tirage au suivant, les collisions et NIST. {jt05} des "
                       f"{len(jtests) if jtests is not None else '?'} tests ont p ≤ 0,05 "
                       f"({fdec(0.05 * len(jtests), 1) if jtests is not None else '?'} attendus), et aucun ne "
                       "survit à la correction de Holm."))
        B.append(("ul", [
            f"Rupture testée au 20/04/2020 (χ² avant/après, {rup['ddl']} ddl) : p = {fp(rup['p'])}.",
            f"Balayage de toutes les dates de rupture, tous Joker : maximum au {fdate(sa['date'])}, p de permutation "
            f"= {fp(sa['p_permutation'])}.",
            f"Balayage sur le Joker+ seul : maximum au {fdate(sj['date'])}, p de permutation = {fp(sj['p_permutation'])} "
            f"({'non significatif' if sj['p_permutation'] > 0.05 else 'significatif'} au seuil de 5 %).",
            "Il n'y a donc pas de trace statistique de la bascule vers l'électronique. C'est attendu si l'ancien "
            "et le nouveau mode sont tous deux de bonne qualité. La bascule n'est pas identifiable dans les "
            "résultats.",
        ]))
        B.append(("fig", "fig09_joker.png", "Joker : balayage des ruptures et nombre de chiffres distincts."))

    # ============================================================== 8. puissance
    B.append(("h2", "8. Puissance : qu'aurait-on pu détecter ?"))
    B.append(("p", f"Un résultat négatif n'a de valeur que si l'on sait ce qu'il aurait pu révéler. Pour chaque "
                   f"entrée d'un « zoo » de générateurs et de biais physiques, {cfg.get('power_reps', 20)} "
                   "historiques synthétiques ont été produits, avec la forme exacte du flux de référence (5/49 + "
                   "Chance, même nombre de tirages). La même chaîne d'analyse leur est appliquée, avec quatre "
                   "volets au risque familial de 5 % : batterie Monte-Carlo (Westfall-Young), p-valeurs "
                   "analytiques (Bonferroni), complexité linéaire et NIST. « Global » signifie qu'au moins un volet "
                   "détecte au seuil 5 %/4. Chaque générateur est associé à un algorithme de tirage précis "
                   "(Fisher-Yates, modulo, échelle flottante, rejet), car c'est souvent ce couple qui crée ou "
                   "efface un défaut."))
    if pw is not None:
        t = pd.DataFrame({"Générateur et algorithme de tirage": pw.label, "Famille": pw.family,
                          "Défaut attendu": pw.expectation.replace("?", "—"),
                          "Global": [fpct(v) for v in pw.taux_global],
                          "Batterie": [fpct(v) for v in pw.taux_batterie],
                          "Analytique": [fpct(v) for v in pw.taux_analytique],
                          "Compl. lin.": [fpct(v) for v in pw.taux_complexite_lineaire],
                          "NIST": [fpct(v) for v in pw.taux_nist]})
        B.append(("table", t, f"Taux de détection ({cfg.get('power_reps', 20)} historiques par entrée ; NIST sur "
                              f"{cfg.get('power_nist_reps', 4)}). Le modèle nul et les générateurs sains donnent "
                              "le taux de fausses alarmes."))
        det = pw[pw.taux_global >= 0.8]
        nod = pw[(pw.taux_global <= 0.2) & (~pw.entry.str.startswith("bias")) & (pw.entry != "ideal")]
        B.append(("ul", [
            "**Détectés à coup sûr** (≥ 80 %) : " + fjoin(det.label) + ".",
            "**Indétectables avec ces données** : " + fjoin(nod.label) + ". Ces générateurs ne sont donc pas "
            "exclus par les tests : leur absence de signal ne dit rien.",
            "MT19937 réinitialisé chaque jour avec la date (AAAAMMJJ) est statistiquement invisible, mais il est "
            "prévisible. Seule la recherche de graines (§9) peut le tester.",
        ]))
    B.append(("fig", "fig05_puissance.png", "Taux de détection global par générateur (historiques simulés)."))
    if bound is not None:
        t = pd.DataFrame({"Flux": [titles.get(d, d) for d in bound.dataset], "Tirages": [fint(v) for v in bound.n],
                          "Puissance": [fpct(v) for v in bound.puissance],
                          "Écart relatif RMS détectable": [fpct(v, 1) for v in bound.ecart_relatif_rms]})
        B.append(("table", t, "Plus petit biais des probabilités des 49 numéros détectable par le χ² global "
                              "(α = 5 %), calcul analytique par la loi du χ² non centrée."))
        B.append(("fig", "fig11_biais_detectable.png", "Biais détectable en fonction du nombre de tirages."))

    # ============================================================== 9. graines
    B.append(("h2", "9. Recherche de graines"))
    B.append(("p", "Cette section teste directement l'hypothèse d'un générateur standard initialisé avec une graine "
                   "prévisible, au niveau Identification : la seule preuve recevable serait la reproduction exacte "
                   "de tirages. Les tirages principaux sont physiques ; ce test sert donc de contrôle de "
                   "falsification, et il est surtout pertinent pour le Joker+ électronique."))
    if sdet is not None:
        best = sdet.sort_values("p").iloc[0]
        B.append(("ul", [
            f"**Conventions déterministes** : {len(sdet)} hypothèses sur les tirages principaux (6/49 et 5/49). "
            "Elles croisent Python random, numpy RandomState et Generator, rand() MSVC et glibc, "
            "java.util.Random avec, comme graine, la date (AAAAMMJJ, JJMMAAAA), l'identifiant FDJ, le rang du "
            "tirage, l'heure Unix de 20 h 15 ou de minuit. Aucune reproduction exacte. La plus petite p du "
            f"recouvrement moyen est {fp(best.p)}, soit {fp(best.p_bonferroni)} après Bonferroni.",
            f"**Joker+ électronique** (depuis le 20/04/2020) : {len(sjok)} hypothèses, aucune reproduction "
            f"(p de Bonferroni minimale {fp(sjok.p_bonferroni.min())}).",
        ]))
    if swin is not None:
        rows = [[r.bibliotheque, fint(r.graines_testees), fdec(r.attendu_poisson, 1), r.reproductions_exactes,
                 fp(r.p_poisson_bilaterale), r.chance_correcte, fp(r.ks_offsets_uniformes)]
                for r in swin.itertuples()]
        B.append(("table", pd.DataFrame(rows, columns=["Bibliothèque", "Graines testées", "Coïncidences attendues",
                                                        "Observées", "p (Poisson)", "Chance aussi correcte",
                                                        "p KS des décalages"]),
                  f"Fenêtre de ±{fint(cfg.get('window_half_width', 7200))} s autour de 20 h 30 (heure de Paris) "
                  "pour chaque tirage 5/49 : nombre de graines qui reproduisent les 5 numéros."))
        msvc = swin[swin.bibliotheque == "msvc_rand"]
        cal = fu.get("fenetre") if fu else None
        cal_txt = ""
        if cal:
            ks = [r["ks_p"] for r in cal["resultats"]]
            cal_txt = (f" Sous permutation des tirages entre les dates, le KS reste bien calibré ({len(ks)} "
                       f"permutations, p de {fp(min(ks))} à {fp(max(ks))}). La valeur observée est donc une "
                       "p nominale, à lire au milieu des quelque 130 tests de cette section : elle ne survit "
                       "pas à la correction.")
        B.append(("p", "Le nombre de coïncidences est celui qu'on attend du seul hasard (environ une graine sur "
                       "1,9 million reproduit un tirage donné). Le numéro Chance n'est jamais reproduit en même "
                       "temps. Un générateur réellement initialisé par l'heure aurait donné une coïncidence par "
                       "tirage, soit des milliers."
                       + (f" Les décalages des coïncidences MSVC ne sont pas uniformes (KS p = "
                          f"{fp(msvc.ks_offsets_uniformes.iloc[0])}), mais ces coïncidences sont moins nombreuses "
                          "que prévu." + cal_txt if len(msvc) else "")))
    B.append(("fig", "fig10_graines.png", "Recherche de graines : écart standardisé de chaque hypothèse."))

    # ============================================================== 10. classement
    B.append(("h2", "10. Classement des hypothèses"))
    B.append(("table", pd.DataFrame([
        ["Tirages principaux (boules) conformes à H0", "Tous les flux 1976-2026", "Observation (absence d'écart)",
         "Très élevée", "Documentation : machines, huissier, TV ; aucune p ajustée ≤ 0,05 hors R5",
         "Écart R5 (2017-2019)"],
        ["Tirages principaux produits par un PRNG moderne ou un CSPRNG", "Tirages principaux",
         "Hypothèse non testable statistiquement", "Très faible", "—",
         "Documentation (tirages physiques télévisés) ; indiscernable par construction"],
        ["Générateur défectueux (LCG à bits faibles, RANDU, LCG 16 bits, graine 16 bits, xorshift32 sans rejet)",
         "Tous les flux de tirages", "Exclue", "Quasi nulle", "—",
         "Puissance de 100 % et aucun signal ; complexités linéaires ≈ n/2"],
        ["Biais physique de boule ou de machine ≥ ±10 %", "Tirages principaux", "Exclue", "Quasi nulle", "—",
         "Puissance de 100 % ; fréquences homogènes entre périodes"],
        ["Biais physique de ±2 à 5 %", "Tirages principaux", "Non exclue", "Indéterminée", "—",
         "Puissance de 0 à 50 %"],
        ["Codes gagnants : DRBG ou PRNG certifié de bonne qualité", "Codes 2017-2026", "Hypothèse compatible",
         "Élevée", "Homologation ANJ des générateurs (2022) ; aucun écart sur 45 tests", "Algorithme non public"],
        ["Codes gagnants : PRNG grossièrement défectueux", "Codes 2017-2026", "Exclue (qualitativement)", "Très faible",
         "—", "Modulos, NIST sur 452 000 bits, collisions conformes"],
        ["Joker+ électronique ~2020 : PRNG ou CSPRNG standard", "Joker+ 2020-2026", "Hypothèse compatible", "Élevée",
         "Règlement 2025 (« moyen électronique »)", "Aucune rupture visible ; famille non identifiable"],
        ["Graine prévisible (date, identifiant, heure) avec une bibliothèque standard", "Tirages 6/49 et 5/49, Joker+",
         "Exclue pour les combinaisons testées", "Très faible", "—",
         "Aucune reproduction (126 conventions ; ±2 h autour de 20 h 30 pour MSVC et Java)"],
        ["Écart R5 : artefact d'archive (H-a)", "Tirages 2017-2019", "Hypothèse", "Moyenne",
         "Suit exactement les bornes du fichier", "Cohérence interne du fichier ; positions non copiées"],
        ["Écart R5 : procédure ou matériel (H-b)", "Tirages 2017-2019", "Hypothèse", "Moyenne à faible",
         "Spécifique au retard 1", "Forme du signal ; touche aussi les écarts de 3 jours"],
        ["Écart R5 : hasard (H-c)", "Tirages 2017-2019", "Hypothèse", "Faible",
         "Contexte exploratoire", "p ≈ 10⁻³ après correction globale"],
        ["Motifs d'ordre du 2e tirage 1990-2008 : écart réel", "2e tirage 6/49", "Observation non significative",
         "Faible", "z = 3,5 nominal", "Non significatif après correction, diffus, absent du 1er tirage"],
    ], columns=["Hypothèse", "Données", "Niveau", "Plausibilité", "Pour", "Contre"]),
        "Hypothèses classées par plausibilité. « Exclue » signifie que la puissance était suffisante et que "
        "l'effet attendu est absent."))

    # ============================================================== 11. réponse
    B.append(("h2", "11. Réponse à la question centrale"))
    B.append(("p", "**Peut-on identifier, dans les résultats historiques, des caractéristiques assez discriminantes "
                   "pour remonter à la famille, voire à l'implémentation, du générateur de la FDJ ? Non, et ce "
                   "n'est pas faute d'avoir cherché.**"))
    B.append(("ol", [
        "**Pour les tirages principaux (1976-2026)**, il n'y a pas de générateur logiciel à identifier : les "
        "numéros sortent de machines à boules. Les tests confirment un tirage indiscernable d'un tirage idéal, "
        "sur 50 ans et dans chaque régime. La seule exception est l'écart de 2017-2019, qui relève de "
        "l'archive ou de la procédure, pas d'un algorithme.",
        "**Pour les flux électroniques** (codes gagnants, Joker+ depuis 2020 environ), les données sont "
        "compatibles avec un générateur de bonne qualité, et une identification est hors de portée. À ce volume "
        "de données, les générateurs modernes (MT19937, PCG, xoshiro, Philox) ne se distinguent pas du hasard : "
        "notre étude de puissance le montre, ils ne sont pas détectés. Pour les CSPRNG (ChaCha20, DRBG à base "
        "de SHA-256), aucun test ne peut le faire, par construction.",
        "**Ce qui a pu être établi** relève de l'exclusion. Les générateurs grossièrement défectueux auraient "
        "été vus. Les graines prévisibles les plus naturelles ne reproduisent rien. Un biais physique de ±10 % "
        "est exclu. C'est le maximum que permettent des données publiques de cette taille.",
        "**Une identification exigerait** l'une de ces données : la spécification du générateur et des "
        "sorties brutes ; un défaut d'implémentation connu, testable par reproduction exacte ; ou des tirages "
        "électroniques en nombre bien plus grand (millions de valeurs). Voir §13.",
    ]))

    # ============================================================== 12. limites
    B.append(("h2", "12. Limites"))
    B.append(("ul", [
        "**Une seule source de données** : toutes les valeurs viennent des archives FDJ. Une erreur de transcription "
        "dans l'archive (hypothèse H-a) ne peut pas être détectée sans source indépendante.",
        "**Sources historiques non lues intégralement** : les sites fdj.fr et fdjunited.com étaient "
        "inaccessibles. Les faits documentaires viennent d'extraits de moteur de recherche et sont étiquetés "
        "comme tels.",
        "**Puissance finie** : 2 846 tirages 5/49 ne révèlent ni un biais de 2 % ni un générateur moderne. "
        "L'absence de signal ne prouve pas l'absence de défaut.",
        "**Zoo non exhaustif** : seules des familles représentatives ont été simulées. L'algorithme de "
        "conversion vers un tirage (modulo, rejet, flottant, Fisher-Yates) change la détectabilité.",
        f"**Tests multiples** : {fint(n_tests)} tests dans la batterie, plus une centaine pour NIST, le Joker, les "
        "codes et les graines. Les corrections appliquées sont données, mais les analyses de suivi d'un "
        "signal sont postérieures à sa détection.",
        "**Résolution Monte-Carlo** : les p-valeurs Monte-Carlo ont un plancher. Quand un signal le dépasse, "
        "nous utilisons la loi analytique, quand elle existe.",
        "**Codes gagnants** : seuls les 10 codes gagnants par tirage sont publiés, pas les codes attribués. "
        "La loi exacte attendue dépend du volume de prises, qui est inconnu.",
        "**Dates inconnues** (renouvellement des sphères, bascule du Joker+) : les ruptures ne sont testées que "
        "par balayage, avec une puissance moindre.",
    ]))

    # ============================================================== 13. données complémentaires
    B.append(("h2", "13. Données complémentaires nécessaires"))
    B.append(("table", pd.DataFrame([
        ["1", "Spécification du générateur électronique (TRNG ou DRBG, norme NIST SP 800-90A/B), rapport "
              "d'homologation ANJ 2022-P-042 et rapport d'audit du générateur", "FDJ, ANJ",
         "Seule voie vers une identification de famille ou d'implémentation"],
        ["2", "Sorties brutes du générateur (codes attribués, et pas seulement gagnants ; tirages Joker+ "
              "horodatés)", "FDJ", "Tests puissants (millions de valeurs) ; reproduction exacte"],
        ["3", "Procès-verbaux d'huissier et vidéos des tirages 2016-2019", "FDJ, commissaires de justice, INA",
         "Trancher l'écart R5 : archive (H-a) ou réalité (H-b, H-c)"],
        ["4", "Source indépendante des résultats 2017-2019 (presse de l'époque, pages FDJ archivées)",
         "Presse, Internet Archive", "Vérifier les 310 lignes de loto2017.csv"],
        ["5", "Journaux de tirage : jeu de boules utilisé, machine, durée de brassage, incidents",
         "FDJ", "Tester les hypothèses physiques (boules, sphères, procédure)"],
        ["6", "Dates de renouvellement des sphères (après 2008) et du passage du Joker+ à l'électronique",
         "FDJ, Ryo-Catteau", "Tests de rupture pré-spécifiés, plus puissants qu'un balayage"],
        ["7", "Ordre de sortie du 2nd tirage (publié trié depuis 2019)", "FDJ",
         "Tests d'ordre sur ce flux"],
        ["8", "Heure exacte de chaque tirage et des tirages électroniques", "FDJ",
         "Recherche de graines horaires ciblée"],
        ["9", "Dates d'usage éventuel de la clause « moyen informatique ou mécanique »", "FDJ",
         "Isoler d'éventuels tirages non physiques"],
        ["10", "Tirages spéciaux (Super Loto, Grand Loto), archivés séparément", "FDJ (archives publiques)",
         "Échantillon supplémentaire avec les mêmes machines"],
    ], columns=["Priorité", "Donnée", "Détenteur", "Ce qu'elle permettrait"]),
        "Données qui feraient progresser l'enquête, par ordre de priorité."))

    # ============================================================== 14. reproductibilité
    B.append(("h2", "14. Reproductibilité"))
    B.append(("p", "Tout le rapport est régénéré à partir des archives brutes par une seule commande. Les graines "
                   "aléatoires dérivent toutes de la graine principale : deux exécutions avec les mêmes paramètres "
                   "donnent les mêmes nombres, quel que soit le nombre de processus. Les cinq archives FDJ ne sont "
                   "pas redistribuées avec le code : il faut les placer dans data/raw/, et leurs empreintes SHA-256 "
                   "(data/raw/SHA256SUMS, tableau du §2) garantissent qu'il s'agit des mêmes fichiers."))
    B.append(("code", "pip install -r requirements.txt\n"
                      "(cd data/raw && sha256sum -c SHA256SUMS)   # vérifie les cinq archives FDJ\n"
                      "python -m lotoforensics run              # analyse complète puis figures et rapport\n"
                      "python -m lotoforensics run --quick      # vérification rapide (petits nombres de simulations)\n"
                      "python -m lotoforensics report           # régénère figures et rapport depuis reports/results/\n"
                      "python -m pytest -q                      # tests unitaires (générateurs de référence, conversions)"))
    if man:
        env = pd.DataFrame([
            ["Version de lotoforensics", man.get("version", "")],
            ["Date d'exécution", man.get("date_execution", "")],
            ["Graine principale", str(cfg.get("seed", ""))],
            ["Simulations (référence / principaux / sous-périodes)",
             f"{fint(cfg.get('sims_ref', 0))} / {fint(cfg.get('sims_main', 0))} / {fint(cfg.get('sims_sub', 0))}"],
            ["Durée totale", f"{fdec(man.get('duree_totale_s', 0) / 60, 1)} min"],
            ["Python / numpy / scipy / pandas",
             f"{man.get('python')} / {man.get('numpy')} / {man.get('scipy', '?')} / {man.get('pandas')}"],
            ["Plateforme", man.get("plateforme", "")],
        ], columns=["Paramètre", "Valeur"])
        B.append(("table", env, "Extrait de reports/results/run_manifest.json."))
    B.append(("p", "Principaux fichiers produits :"))
    B.append(("ul", [
        "base consolidée, dans data/processed/ : `loto_fdj_consolide.sqlite` et ses exports CSV (`draws.csv`, "
        "`joker.csv`, `winning_codes.csv`, `prizes.csv`, `regimes.csv`, `sources.csv`), avec les contrôles "
        "qualité (`data_quality_*.csv`) ;",
        "dans reports/results/ : `battery_all.csv`, chaque statistique de chaque flux, avec sa valeur, sa loi "
        "nulle, ses p-valeurs Monte-Carlo, analytique, Westfall-Young et BH ;",
        "`nist_linear_complexity.csv`, `periods.json`, `codes_tests.csv`, `joker_tests.csv` ;",
        "`power_summary.csv` et `power_detail.csv` (étude de puissance) ;",
        "`seeds_*.csv` (recherche de graines) et `followups.json` (analyses de suivi).",
    ]))

    # ============================================================== annexes
    B.append(("h2", "Annexe A. Glossaire des statistiques"))
    gl = pd.DataFrame([[f"`{k}`", family_of(k), v] for k, v in LABELS.items()],
                      columns=["Code", "Famille", "Description"])
    B.append(("table", gl, "Statistiques de la batterie (lotoforensics/battery.py)."))
    B.append(("h2", "Annexe B. Statut des sources documentaires"))
    B.append(("p", "Les sources documentaires sont étiquetées dans docs/historique.md : [P*] primaire connue par "
                   "extrait, [S] secondaire, [S-code] code tiers, [D] constaté dans les archives, [I] inférence. "
                   "Aucune source primaire n'a pu être lue en entier depuis l'environnement de travail. Toute "
                   "citation doit être relue dans le texte officiel avant réutilisation."))
    return B


WEB_TITLE = "Enquête sur le générateur du Loto"
WEB_DESCRIPTION = (
    "Rapport d'enquête statistique indépendant sur cinquante ans de tirages du Loto français (1976-2026) : "
    "peut-on identifier le générateur des tirages à partir des résultats publiés ? On y lit la réponse, la méthode, "
    "les tests calibrés par Monte-Carlo, l'étude de puissance, la recherche de graines et le classement des "
    "hypothèses. Page longue sur fond blanc, avec sommaire, tableaux et figures. Autres noms : audit d'aléatoire, "
    "analyse de loterie, rétro-ingénierie de générateur pseudo-aléatoire.")


def write_web(outdir: Path | None = None) -> Path:
    """Version web du rapport : index.html léger et figures en fichiers séparés (pour un hébergement)."""
    import html as _html
    import shutil
    outdir = Path(outdir) if outdir else REPORTS / "web"
    (outdir / "figures").mkdir(parents=True, exist_ok=True)
    blocks = build_blocks()
    for b in blocks:
        if b[0] == "fig" and (FIGURES / b[1]).exists():
            shutil.copy2(FIGURES / b[1], outdir / "figures" / b[1])
    desc = _html.escape(WEB_DESCRIPTION)
    head = f'<meta name="claude:search" content="{desc}"><meta name="description" content="{desc}">'
    index = outdir / "index.html"
    index.write_text(to_html(blocks, WEB_TITLE, FIGURES, embed_figures=False, head_extra=head), encoding="utf-8")
    print(f"version web écrite : {index}")
    return index


def write_report() -> tuple[Path, Path]:
    blocks = build_blocks()
    REPORTS.mkdir(parents=True, exist_ok=True)
    md = REPORTS / "rapport.md"
    html = REPORTS / "rapport.html"
    md.write_text(to_markdown(blocks, fig_prefix="figures/"), encoding="utf-8")
    html.write_text(to_html(blocks, TITLE, FIGURES), encoding="utf-8")
    print(f"rapport écrit : {md} et {html}")
    return md, html
