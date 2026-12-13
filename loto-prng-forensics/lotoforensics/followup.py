"""Analyses de suivi des points d'attention signalés par la batterie.

Ces analyses ne sont pas des tests indépendants de la batterie : elles approfondissent
un signal déjà trouvé. Elles servent à :
  1. vérifier la robustesse du signal (permutation, découpages, autres périodes) ;
  2. mesurer son importance une fois prise en compte la recherche « partout ailleurs »
     (balayage de toutes les fenêtres, correction sur l'ensemble des tests) ;
  3. orienter les hypothèses (forme du signal, positions, calendrier).
Sauf correction explicite, leurs p-valeurs sont descriptives.
"""
from __future__ import annotations

from math import comb

import numpy as np
import pandas as pd
from scipy import stats

N_BALLS = 49


def _overlap_pmf(k: int = 5, N: int = N_BALLS) -> np.ndarray:
    return np.array([comb(k, j) * comb(N - k, k - j) / comb(N, k) for j in range(k + 1)])


def _indicator(B: np.ndarray) -> np.ndarray:
    X = np.zeros((len(B), N_BALLS), dtype=bool)
    X[np.arange(len(B))[:, None], B - 1] = True
    return X


def _bins_ge3(counts: np.ndarray) -> np.ndarray:
    return np.array([counts[0], counts[1], counts[2], counts[3:].sum()])


# ------------------------------------------------------------------ recouvrement lag-1 (5/49)
def overlap_followup(draws: pd.DataFrame, focus: str = "R5", n_perm: int = 20000, n_scan_sims: int = 500,
                     scan_step: int = 3, scan_min_len: int = 30, seed: int = 1,
                     battery: pd.DataFrame | None = None) -> dict:
    """Numéros communs entre tirages principaux consécutifs du Loto 5/49 (2008-2026)."""
    rng = np.random.default_rng(seed)
    d = draws[(draws.formula == "5/49+N") & (draws.tirage == 1)].sort_values("seq").reset_index(drop=True)
    B = d[[f"b{i}" for i in range(1, 6)]].to_numpy(int)
    X = _indicator(B)
    pmf = _overlap_pmf(5)
    p_ge2 = float(pmf[2:].sum())
    ov = (X[1:] & X[:-1]).sum(1)
    reg = d.regime.to_numpy()
    same = reg[1:] == reg[:-1]
    dates = pd.to_datetime(d.date)
    gap = (dates.diff().dt.days.to_numpy()[1:]).astype(int)
    pair_date = dates.iloc[1:].reset_index(drop=True)

    # 1. distribution par régime
    per_regime = []
    exp4 = np.array([pmf[0], pmf[1], pmf[2], pmf[3:].sum()])
    for r in sorted(set(reg)):
        m = same & (reg[1:] == r)
        n = int(m.sum())
        if n < 20:
            continue
        cnt = _bins_ge3(np.bincount(ov[m], minlength=6))
        e = n * exp4
        chi2 = float(((cnt - e) ** 2 / e).sum())
        k2 = int((ov[m] >= 2).sum())
        per_regime.append(dict(regime=r, paires=n, observe=cnt.tolist(), attendu=np.round(e, 1).tolist(),
                               moyenne=float(ov[m].mean()), moyenne_attendue=5 * 5 / N_BALLS,
                               chi2=chi2, ddl=3, p_chi2=float(stats.chi2.sf(chi2, 3)),
                               n_ge2=k2, attendu_ge2=n * p_ge2,
                               p_binom_ge2=float(stats.binom.sf(k2 - 1, n, p_ge2))))

    # 2. détail du régime visé
    idx = np.nonzero(reg == focus)[0]
    XR, BR = X[idx], B[idx]
    m_f = same & (reg[1:] == focus)
    n_f = int(m_f.sum())
    k_f = int((ov[m_f] >= 2).sum())
    lags = []
    for lag in range(1, 7):
        o = (XR[lag:] & XR[:-lag]).sum(1)
        lags.append(dict(retard=lag, paires=len(o), n_ge2=int((o >= 2).sum()), attendu=len(o) * p_ge2))
    gaps = []
    for g in sorted(set(gap[m_f])):
        mm = m_f & (gap == g)
        gaps.append(dict(ecart_jours=int(g), paires=int(mm.sum()), n_ge2=int((ov[mm] >= 2).sum()),
                         attendu=float(mm.sum() * p_ge2)))
    quarters = []
    q = pair_date.dt.year.astype(str) + "T" + pair_date.dt.quarter.astype(str)
    in_window = (pair_date >= "2016-01-01") & (pair_date < "2020-01-01")
    for qq in sorted(q[in_window].unique()):
        mm = (q == qq).to_numpy()
        quarters.append(dict(trimestre=qq, paires=int(mm.sum()), n_ge2=int((ov[mm] >= 2).sum()),
                             attendu=float(mm.sum() * p_ge2)))
    # positions de sortie des numéros communs (artefact « copie de colonne » ?)
    shared_same_pos = int(sum((BR[t] == BR[t - 1]).sum() for t in range(1, len(BR))))
    shared_total = int((XR[1:] & XR[:-1]).sum())
    # permutation de l'ordre des tirages du régime (conserve chaque tirage, détruit l'ordre)
    obs = int(((XR[1:] & XR[:-1]).sum(1) >= 2).sum())
    sims = np.empty(n_perm, dtype=np.int64)
    for i in range(n_perm):
        Y = XR[rng.permutation(len(XR))]
        sims[i] = ((Y[1:] & Y[:-1]).sum(1) >= 2).sum()
    p_perm = float((1 + (sims >= obs).sum()) / (n_perm + 1))
    # numéros les plus souvent partagés
    shared_nums = pd.Series([int(v) for t in range(1, len(BR)) if len(s := set(BR[t]) & set(BR[t - 1])) >= 2
                             for v in s]).value_counts()

    # 3. balayage : segment de taux maximal sur 2008-2026 (recherche partout ailleurs)
    ind = (ov >= 2).astype(np.int64)

    def scan(g: np.ndarray):
        c = np.concatenate([[0], np.cumsum(g)])
        G = np.arange(0, len(g) + 1, scan_step)
        kk = c[G][None, :] - c[G][:, None]
        nn = (G[None, :] - G[:, None]).astype(float)
        ok = nn >= scan_min_len
        with np.errstate(divide="ignore", invalid="ignore"):
            ph = np.where(ok, kk / np.where(ok, nn, 1), 0)
            llr = np.where(ok & (ph > p_ge2),
                           kk * np.log(np.where(ph > 0, ph, 1) / p_ge2)
                           + (nn - kk) * np.log(np.where(ph < 1, 1 - ph, 1) / (1 - p_ge2)), 0)
        a, b = np.unravel_index(np.argmax(llr), llr.shape)
        return float(llr[a, b]), int(G[a]), int(G[b])

    best, a, b = scan(ind)
    null = np.array([scan((rng.random(len(ind)) < p_ge2).astype(np.int64))[0] for _ in range(n_scan_sims)])
    seg = dict(debut=str(pair_date.iloc[a].date()), fin=str(pair_date.iloc[b - 1].date()), paires=b - a,
               n_ge2=int(ind[a:b].sum()), taux=float(ind[a:b].mean()), taux_attendu=p_ge2, llr=best,
               p_balayage=float((1 + (null >= best).sum()) / (n_scan_sims + 1)),
               llr_null_q95=float(np.quantile(null, 0.95)), simulations=n_scan_sims,
               pas_grille=scan_step, longueur_min=scan_min_len)

    # 4. correction sur l'ensemble des tests de la batterie
    glob = {}
    if battery is not None and len(battery):
        row = battery[(battery.dataset == f"P_{focus}") & (battery.stat == "i.overlap_chi2_lag1")]
        if len(row):
            pa = float(row.p_analytic.iloc[0])
            m_tests = int(len(battery))
            glob = dict(p_analytique=pa, tests_batterie=m_tests,
                        p_bonferroni_global=float(min(1.0, pa * m_tests)),
                        p_sidak_global=float(1 - (1 - pa) ** m_tests),
                        p_binom_ge2=float(stats.binom.sf(k_f - 1, n_f, p_ge2)),
                        p_binom_ge2_bonferroni=float(min(1.0, stats.binom.sf(k_f - 1, n_f, p_ge2) * m_tests)))

    return dict(regime_vise=focus, p_ge2=p_ge2, par_regime=per_regime,
                vise=dict(paires=n_f, n_ge2=k_f, attendu_ge2=n_f * p_ge2, par_retard=lags, par_ecart=gaps,
                          par_trimestre=quarters, numeros_communs=shared_total,
                          communs_meme_position=shared_same_pos,
                          part_meme_position=shared_same_pos / shared_total if shared_total else float("nan"),
                          part_meme_position_attendue=1 / 5,
                          p_permutation=p_perm, permutations=n_perm, moyenne_permutation=float(sims.mean()),
                          numeros_les_plus_partages=shared_nums.head(8).to_dict()),
                balayage=seg, correction_globale=glob)


# ------------------------------------------------------------------ motifs d'ordre (6/49, 2e tirage)
def order_pattern_followup(draws: pd.DataFrame, block_years: int = 6) -> dict:
    """χ² des k! motifs d'ordre relatif : 2e tirage R3 par blocs, 1er tirage des mêmes jours."""
    from itertools import permutations

    k = 6
    perms = {p: i for i, p in enumerate(permutations(range(k)))}
    df_ = len(perms) - 1

    def codes(frame):
        B = frame[[f"b{i}" for i in range(1, k + 1)]].to_numpy(int)
        return np.array([perms[tuple(np.argsort(np.argsort(r)))] for r in B])

    def chi2(c):
        n = len(c)
        cnt = np.bincount(c, minlength=len(perms))
        e = n / len(perms)
        x = float(((cnt - e) ** 2 / e).sum())
        return dict(n=n, chi2=x, ddl=df_, z=(x - df_) / np.sqrt(2 * df_), p=float(stats.chi2.sf(x, df_)),
                    cellule_max=int(cnt.max()), attendu_cellule=e)

    r3 = draws[draws.regime == "R3"]
    t1 = r3[r3.tirage == 1].sort_values("date")
    t2 = r3[r3.tirage == 2].sort_values("date")
    c1, c2 = codes(t1), codes(t2)
    years = pd.to_datetime(t2.date).dt.year.to_numpy()
    blocks = []
    for y0 in range(1990, 2009, block_years):
        m = (years >= y0) & (years < y0 + block_years)
        if m.sum() > 50:
            y1 = min(y0 + block_years - 1, 2008)
            blocks.append(dict(periode=f"{y0}-{y1}" if y1 > y0 else str(y0), **chi2(c2[m])))
    same_day = pd.merge(t1[["date"]].assign(c1=c1), t2[["date"]].assign(c2=c2), on="date")
    n_same = int((same_day.c1 == same_day.c2).sum())
    return dict(second_tirage=chi2(c2), premier_tirage_memes_jours=chi2(c1), blocs_second_tirage=blocks,
                meme_motif_meme_jour=n_same, meme_motif_attendu=len(same_day) / len(perms))


# ------------------------------------------------------------------ calibration du KS des décalages (fenêtre)
def window_ks_calibration(frame: pd.DataFrame, n_perm: int = 4, half_width_s: int = 7200, seed: int = 1,
                          lib: str = "msvc_rand") -> dict:
    """Rejoue la recherche par fenêtre horaire en permutant les tirages entre les dates.

    La permutation conserve l'ensemble des tirages mais rompt tout lien date -> graine :
    on obtient la distribution nulle du nombre de coïncidences et du KS des décalages
    pour le générateur et l'algorithme de tirage considérés.
    """
    from .seedsearch import window_search

    rng = np.random.default_rng(seed)
    out = []
    cols = ["b1", "b2", "b3", "b4", "b5", "chance"]
    for _ in range(n_perm):
        f = frame.copy()
        perm = rng.permutation(len(f))
        for c in cols:
            f[c] = frame[c].to_numpy()[perm]
        r = window_search(f, 5, half_width_s, libs=(lib,))[lib]
        out.append(dict(coincidences=r["reproductions_exactes"], attendu=r["attendu_poisson"],
                        ks_p=r["ks_offsets_uniformes"]))
    return dict(bibliotheque=lib, permutations=n_perm, resultats=out)
