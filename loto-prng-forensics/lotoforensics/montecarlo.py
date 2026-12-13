"""Calibration Monte-Carlo des statistiques et corrections de tests multiples.

Pour un flux observé de forme (n, k, ...), on simule M flux sous H0 et on calcule
exactement les mêmes statistiques. Pour chaque statistique T :

  p_haut = (1 + #{T_sim >= T_obs}) / (M + 1)
  p_bas  = (1 + #{T_sim <= T_obs}) / (M + 1)
  p_bilatérale = min(1, 2 min(p_haut, p_bas))

Le test est bilatéral par principe : une uniformité « trop parfaite » (χ² trop
petit) est aussi une signature possible d'un mécanisme non aléatoire (générateur
équilibré, tirages arrangés). La résolution minimale vaut 2/(M+1).

Correction familiale : min-P de Westfall-Young en une étape, calculée sur le même
ensemble de simulations (elle tient compte des dépendances entre statistiques).
Les graines sont dérivées de façon déterministe du nom du flux : les résultats ne
dépendent pas du nombre de processus utilisés.
"""
from __future__ import annotations

import zlib
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from .battery import LABELS, Battery, family_of
from .nullmodel import DrawSet, Shape, simulate

N_CHUNKS = 16


def _seedseq(seed: int, tag: str) -> np.random.SeedSequence:
    return np.random.SeedSequence([seed, zlib.crc32(tag.encode())])


def _worker(args):
    shape, seed_seq, m, names = args
    bat = Battery(shape)
    rng = np.random.Generator(np.random.PCG64(seed_seq))
    out = np.empty((m, len(names)))
    for i in range(m):
        d = bat.compute(simulate(rng, shape))
        out[i] = [d[nm] for nm in names]
    return out


def simulate_null_stats(shape: Shape, names: list[str], M: int, seed: int, tag: str,
                        jobs: int = 1) -> np.ndarray:
    children = _seedseq(seed, tag).spawn(N_CHUNKS)
    sizes = [M // N_CHUNKS + (1 if i < M % N_CHUNKS else 0) for i in range(N_CHUNKS)]
    tasks = [(shape, c, s, names) for c, s in zip(children, sizes) if s > 0]
    if jobs > 1:
        with ProcessPoolExecutor(max_workers=jobs) as ex:
            parts = list(ex.map(_worker, tasks))
    else:
        parts = [_worker(t) for t in tasks]
    return np.vstack(parts)


def mc_pvalues(obs: np.ndarray, sims: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    M = sims.shape[0]
    ge = (sims >= obs - 1e-12 * np.abs(obs)).sum(0)
    le = (sims <= obs + 1e-12 * np.abs(obs)).sum(0)
    p_hi = (1 + ge) / (M + 1)
    p_lo = (1 + le) / (M + 1)
    p_two = np.minimum(1.0, 2 * np.minimum(p_hi, p_lo))
    return p_hi, p_lo, p_two


def westfall_young(obs: np.ndarray, sims: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Min-P de Westfall-Young en une étape.

    L'observation et les M simulations forment M+1 jeux échangeables sous H0 :
    les p-valeurs de chaque jeu sont calculées contre l'ensemble des M+1 jeux
    (observation incluse), puis p_ajustée(s) = (1 + #{m : minP_m <= p_obs(s)}) / (M+1).
    Plancher de résolution : environ 2 S / (M+1) pour S statistiques.
    Renvoie (p_obs bilatérales, p ajustées).
    """
    M, S = sims.shape
    allT = np.vstack([obs[None, :], sims])
    P = np.empty_like(allT)
    for s in range(S):
        x = allT[:, s]
        v = np.sort(x)
        ge = (M + 1) - np.searchsorted(v, x, side="left")
        le = np.searchsorted(v, x, side="right")
        P[:, s] = np.minimum(1.0, 2 * np.minimum(ge, le) / (M + 1))
    p_obs = P[0]
    minp = P[1:].min(axis=1)
    minp_sorted = np.sort(minp)
    p_adj = (1 + np.searchsorted(minp_sorted, p_obs, side="right")) / (M + 1)
    return p_obs, p_adj


def bh(p: np.ndarray) -> np.ndarray:
    """Benjamini-Hochberg (q-valeurs)."""
    p = np.asarray(p, dtype=float)
    n = len(p)
    order = np.argsort(p)
    ranked = p[order] * n / np.arange(1, n + 1)
    q = np.minimum.accumulate(ranked[::-1])[::-1]
    out = np.empty(n)
    out[order] = np.minimum(q, 1.0)
    return out


def holm(p: np.ndarray) -> np.ndarray:
    p = np.asarray(p, dtype=float)
    n = len(p)
    order = np.argsort(p)
    adj = np.maximum.accumulate((n - np.arange(n)) * p[order])
    out = np.empty(n)
    out[order] = np.minimum(adj, 1.0)
    return out


def run_battery(ds: DrawSet, tag: str, M: int, seed: int, jobs: int = 1,
                return_sims: bool = False):
    """Calcule la batterie sur un flux et la calibre par Monte-Carlo."""
    shape = ds.shape
    bat = Battery(shape)
    obs_d = bat.compute(ds)
    names = list(obs_d)
    obs = np.array([obs_d[nm] for nm in names])
    sims = simulate_null_stats(shape, names, M, seed, tag, jobs)
    p_hi, p_lo, p_two = mc_pvalues(obs, sims)
    _, p_wy = westfall_young(obs, sims)
    mean = sims.mean(0)
    sd = sims.std(0, ddof=1)
    z = np.where(sd > 0, (obs - mean) / np.where(sd > 0, sd, 1), 0.0)
    rows = []
    for i, nm in enumerate(names):
        base = nm if not nm.startswith("u.chi2_pos") or nm == "u.chi2_pos_sum" else "u.chi2_pos_sum"
        label = LABELS.get(nm, LABELS.get(base, nm))
        if nm.startswith("u.chi2_pos") and nm != "u.chi2_pos_sum":
            label = f"χ² d'uniformité de la boule sortie en position {nm[-1]}"
        rows.append(dict(dataset=tag, stat=nm, family=family_of(nm), label=label, value=obs[i],
                         null_mean=mean[i], null_sd=sd[i], z_mc=z[i], p_high=p_hi[i], p_low=p_lo[i],
                         p_mc=p_two[i], p_analytic=bat.analytic_p(nm, obs[i]), p_wy=p_wy[i], M=M,
                         n=shape.n, k=shape.k))
    df = pd.DataFrame(rows)
    if return_sims:
        return df, sims, names
    return df
