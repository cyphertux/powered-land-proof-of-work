"""Étude de puissance : que peut détecter la batterie avec la quantité de données réelle ?

Pour chaque entrée du zoo (générateur + algorithme de tirage, ou biais physique),
on produit R historiques synthétiques de même forme que le Loto 5/49 + Chance
(n = nombre réel de tirages principaux depuis 2008), puis on leur applique
exactement la même batterie, calibrée sur les mêmes simulations nulles que les
données réelles. Quatre volets de détection, chacun au risque familial alpha = 5 %
(la règle de décision appliquée aux données réelles : p ajustée <= 0,05) :
  * batterie Monte-Carlo : p ajustée min-P de Westfall-Young <= alpha (plancher de
    résolution ~ 2 S / (M+1), soit ~ 0,005 pour S = 55 et M = 20 000) ;
  * batterie analytique : min p asymptotique x nombre de statistiques qui en ont
    une (Bonferroni) <= alpha ; pas de plancher, utile pour les effets très forts ;
  * complexité linéaire de suites de bits dérivées : min p x nombre de suites <= alpha ;
  * batterie NIST sur le flux binaire dérivé : min p x nombre de tests <= alpha.
Le taux de détection global retient un volet quelconque au seuil alpha/4 (Bonferroni,
risque familial global <= 5 %). Le seuil alpha/4 = 0,0125 reste au-dessus du plancher
de résolution de Westfall-Young : avec alpha = 1 %, le seuil 0,0025 serait sous ce
plancher et la batterie Monte-Carlo ne pourrait jamais contribuer au taux global.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import bitstream as bs
from .battery import Battery
from .montecarlo import westfall_young
from .nullmodel import DrawSet, Shape
from .prng_zoo import catalogue


def run_power(null_sims: np.ndarray, names: list[str], n: int, R: int = 20, seed: int = 1,
              dates: np.ndarray | None = None, nist_reps: int = 4, alpha: float = 0.05,
              entries: list[str] | None = None, progress=None) -> tuple[pd.DataFrame, pd.DataFrame]:
    shape = Shape(n, 5, False, True, True)
    bat = Battery(shape)
    rows, stat_rows = [], []
    for ei, entry in enumerate(catalogue()):
        if entries and entry.key not in entries:
            continue
        for r in range(R):
            s = seed * 1000003 + ei * 1009 + r
            B, H = entry.make(n, s, dates)
            ds = DrawSet(B, None, H, True)
            d = bat.compute(ds)
            obs = np.array([d[nm] for nm in names])
            p_two, p_adj = westfall_young(obs, null_sims)
            imin = int(np.argmin(p_two))
            p_an = np.array([np.nan if (v := bat.analytic_p(nm, x)) is None else v for nm, x in zip(names, obs)])
            ok = ~np.isnan(p_an)
            ia = int(np.nanargmin(p_an))
            an_bonf = float(min(1.0, ok.sum() * p_an[ia]))
            lc = bs.derived_linear_sequences(B, chance=H)
            lc_p = min(v["p"] for v in lc.values())
            lc_bonf = min(1.0, lc_p * len(lc))
            lc_arg = min(lc, key=lambda k: lc[k]["p"])
            nist_bonf, nist_arg = np.nan, ""
            if r < nist_reps:
                U, M = bs.draw_integers(B, chance=H)
                bits, _, _ = bs.to_bits(U, M)
                nist = bs.nist_battery(bits)
                nist_arg = min(nist, key=nist.get)
                nist_bonf = min(1.0, nist[nist_arg] * len(nist))
            rows.append(dict(entry=entry.key, label=entry.label, family=entry.family,
                             expectation=entry.expectation, rep=r,
                             wy_p=float(p_adj.min()), wy_stat=names[int(np.argmin(p_adj))],
                             min_p=float(p_two[imin]), min_stat=names[imin],
                             n_p001=int((p_two <= 0.001).sum()),
                             an_bonf=an_bonf, an_stat=names[ia], an_min_p=float(p_an[ia]),
                             lc_bonf=lc_bonf, lc_seq=lc_arg, nist_bonf=nist_bonf, nist_test=nist_arg))
            for nm, pv, pa in zip(names, p_two, p_adj):
                stat_rows.append(dict(entry=entry.key, rep=r, stat=nm, p=pv, p_wy=pa))
        if progress:
            progress(entry.key)
    return add_detection(pd.DataFrame(rows), alpha), pd.DataFrame(stat_rows)


def add_detection(df: pd.DataFrame, alpha: float = 0.05) -> pd.DataFrame:
    """Indicateurs de détection par volet (seuil alpha) et global (un volet au seuil alpha/4)."""
    df = df.copy()
    df["alpha"] = alpha
    df["det_battery"] = df.wy_p <= alpha
    df["det_lc"] = df.lc_bonf <= alpha
    df["det_nist"] = df.nist_bonf <= alpha
    df["det_analytic"] = df.an_bonf <= alpha
    df["det_any"] = ((df.wy_p <= alpha / 4) | (df.an_bonf <= alpha / 4) | (df.lc_bonf <= alpha / 4)
                     | (df.nist_bonf <= alpha / 4))
    return df


def summarize(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby(["entry", "label", "family", "expectation"], sort=False)
    out = g.agg(reps=("rep", "size"),
                taux_batterie=("det_battery", "mean"),
                taux_analytique=("det_analytic", "mean"),
                taux_complexite_lineaire=("det_lc", "mean"),
                taux_nist=("det_nist", lambda s: s[df.loc[s.index, "nist_bonf"].notna()].mean()),
                taux_global=("det_any", "mean"),
                p_wy_mediane=("wy_p", "median"),
                p_analytique_bonf_mediane=("an_bonf", "median"),
                stat_la_plus_sensible=("wy_stat", lambda s: s.value_counts().index[0])).reset_index()
    return out


def bias_detection_bound(n: int, k: int = 5, N: int = 49, alpha: float = 0.05, power: float = 0.8):
    """Écart relatif RMS minimal des probabilités détectable par le χ² global.

    lambda = (N-1)/(N-k) * n * k * r_rms^2 (non-centralité du χ² à N-1 ddl).
    """
    from scipy import optimize, stats
    df = N - 1
    crit = stats.chi2.ppf(1 - alpha, df)
    lam = optimize.brentq(lambda L: stats.ncx2.sf(crit, df, L) - power, 1e-6, 1e4)
    return float(np.sqrt(lam / ((N - 1) / (N - k) * n * k))), float(lam)
