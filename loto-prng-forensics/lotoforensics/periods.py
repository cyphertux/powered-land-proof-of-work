"""Comparaison des périodes, des jours de tirage et des tirages d'un même jour.

Toutes les p-valeurs sont obtenues par Monte-Carlo : chaque période est simulée
sous H0 avec son propre effectif et sa propre formule (k = 6 ou 5), ce qui
permet de comparer des périodes de règles différentes sans les mélanger.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from .battery import chi2_indep
from .nullmodel import partial_shuffle

N = 49


def _counts(frame: pd.DataFrame, k: int) -> np.ndarray:
    B = frame[[f"b{i}" for i in range(1, k + 1)]].to_numpy(dtype=np.int64)
    return np.bincount(B.ravel() - 1, minlength=N).astype(float)


def _z(counts: np.ndarray, n: int, k: int) -> np.ndarray:
    """Écart standardisé de chaque numéro : présence de Bernoulli(k/49) indépendante d'un tirage à l'autre."""
    p = k / N
    return (counts - n * p) / np.sqrt(n * p * (1 - p))


def _stats(table: np.ndarray, ns: list[int], ks: list[int]) -> dict:
    Z = np.array([_z(table[e], ns[e], ks[e]) for e in range(len(ns))])
    C = np.corrcoef(Z)
    iu = np.triu_indices(len(ns), 1)
    return dict(chi2_homogeneite=chi2_indep(table), correlation_moyenne=float(C[iu].mean()), Z=Z, C=C)


def compare_groups(groups: dict[str, tuple[pd.DataFrame, int]], M: int, seed: int,
                   pairs_of_interest: list[tuple[str, str]] | None = None) -> dict:
    """Homogénéité (χ² sur la table groupes x numéros) et persistance (corrélation des écarts)."""
    names = list(groups)
    ns = [len(groups[g][0]) for g in names]
    ks = [groups[g][1] for g in names]
    table = np.array([_counts(groups[g][0], groups[g][1]) for g in names])
    obs = _stats(table, ns, ks)
    rng = np.random.default_rng(seed)
    sim_chi, sim_corr = np.empty(M), np.empty(M)
    sim_pairs = {p: np.empty(M) for p in (pairs_of_interest or [])}
    for m in range(M):
        T = np.array([np.bincount(partial_shuffle(rng, n, k).ravel() - 1, minlength=N) for n, k in zip(ns, ks)],
                     dtype=float)
        s = _stats(T, ns, ks)
        sim_chi[m] = s["chi2_homogeneite"]
        sim_corr[m] = s["correlation_moyenne"]
        for (a, b) in sim_pairs:
            sim_pairs[(a, b)][m] = s["C"][names.index(a), names.index(b)]

    def p2(x, sims):
        hi = (1 + (sims >= x).sum()) / (M + 1)
        lo = (1 + (sims <= x).sum()) / (M + 1)
        return float(min(1.0, 2 * min(hi, lo)))
    res = dict(groups=names, n=ns, k=ks, Z=obs["Z"], C=obs["C"],
               chi2=obs["chi2_homogeneite"], p_chi2=p2(obs["chi2_homogeneite"], sim_chi),
               chi2_null_mean=float(sim_chi.mean()),
               corr=obs["correlation_moyenne"], p_corr=p2(obs["correlation_moyenne"], sim_corr),
               pairs={})
    for (a, b), sims in sim_pairs.items():
        r = obs["C"][names.index(a), names.index(b)]
        res["pairs"][f"{a}~{b}"] = dict(r=float(r), p=p2(r, sims))
    return res


def chance_homogeneity(groups: dict[str, pd.DataFrame], M: int, seed: int) -> dict:
    names = list(groups)
    T = np.array([np.bincount(groups[g]["chance"].to_numpy(dtype=int) - 1, minlength=10) for g in names], float)
    obs = chi2_indep(T)
    rng = np.random.default_rng(seed)
    sims = np.array([chi2_indep(np.array([np.bincount(rng.integers(0, 10, len(groups[g])), minlength=10)
                                          for g in names], float)) for _ in range(M)])
    hi = (1 + (sims >= obs).sum()) / (M + 1)
    lo = (1 + (sims <= obs).sum()) / (M + 1)
    return dict(groups=names, chi2=float(obs), p=float(min(1, 2 * min(hi, lo))), df=(len(names) - 1) * 9,
                p_analytique=float(stats.chi2.sf(obs, (len(names) - 1) * 9)))


def same_day_overlap(draws: pd.DataFrame, regime: str, k1: int, k2: int) -> dict:
    """Numéros communs entre le 1er et le 2e tirage d'un même jour (loi hypergéométrique)."""
    d = draws[draws.regime == regime]
    t1 = d[d.tirage == 1].set_index("date")
    t2 = d[d.tirage == 2].set_index("date")
    days = t1.index.intersection(t2.index)
    a = t1.loc[days, [f"b{i}" for i in range(1, k1 + 1)]].to_numpy(dtype=int)
    b = t2.loc[days, [f"b{i}" for i in range(1, k2 + 1)]].to_numpy(dtype=int)
    ov = np.array([len(set(x) & set(y)) for x, y in zip(a, b)])
    # loi exacte : k2 boules tirées parmi 49 dont k1 « marquées »
    from math import comb
    pmf = np.array([comb(k1, j) * comb(N - k1, k2 - j) for j in range(min(k1, k2) + 1)]) / comb(N, k2)
    mu = (np.arange(len(pmf)) * pmf).sum()
    var = ((np.arange(len(pmf)) - mu) ** 2 * pmf).sum()
    z = (ov.mean() - mu) / np.sqrt(var / len(ov))
    obs_c = np.bincount(ov, minlength=len(pmf))[:len(pmf)]
    exp_c = pmf * len(ov)
    keep = exp_c >= 5
    o = np.append(obs_c[keep], obs_c[~keep].sum())
    e = np.append(exp_c[keep], exp_c[~keep].sum())
    if e[-1] == 0:
        o, e = o[:-1], e[:-1]
    chi = float(((o - e) ** 2 / e).sum())
    return dict(regime=regime, jours=len(ov), recouvrement_moyen=float(ov.mean()), attendu=float(mu), z=float(z),
                p_z=float(2 * stats.norm.sf(abs(z))), chi2=chi, ddl=len(o) - 1,
                p_chi2=float(stats.chi2.sf(chi, len(o) - 1)),
                distribution_observee=obs_c.tolist(), distribution_attendue=np.round(exp_c, 1).tolist())


def weekday_groups(frame: pd.DataFrame, k: int) -> dict[str, tuple[pd.DataFrame, int]]:
    labels = {0: "lundi", 2: "mercredi", 3: "jeudi", 4: "vendredi", 5: "samedi"}
    out = {}
    for wd, g in frame.groupby("weekday"):
        if len(g) >= 200:
            out[labels.get(wd, str(wd))] = (g, k)
    return out


def yearly_chi2(frame: pd.DataFrame, k: int) -> pd.DataFrame:
    rows = []
    years = pd.to_datetime(frame.date).dt.year
    for y, g in frame.groupby(years):
        n = len(g)
        if n < 30:
            continue
        c = _counts(g, k)
        E = n * k / N
        chi = (N - 1) / (N - k) * ((c - E) ** 2).sum() / E
        rows.append(dict(annee=int(y), n=n, chi2=float(chi), p=float(stats.chi2.sf(chi, N - 1))))
    return pd.DataFrame(rows)
