"""Popularité des numéros chez les joueurs, mesurée à partir des nombres de gagnants publiés par la FDJ.

Le tirage ne dépend pas des joueurs, mais les rapports (gains par grille gagnante) en dépendent : à partir
du rang 2, la masse à partager est divisée entre les gagnants du rang. Une combinaison peu jouée ne gagne
pas plus souvent, mais elle rapporte plus quand elle gagne. Ce module mesure cette popularité tirage par
tirage, l'estime sur le passé seulement, et vérifie qu'elle prédit les tirages suivants.

Mesures par tirage (régimes R5 à R7, rangs ventilés selon le numéro Chance) :
- part du numéro Chance tiré parmi les joueurs : s_c = G(2 bons + C) / G(2 bons) ;
- nombre de grilles jouées : N = G(rang 9) / (s_c × P(0 ou 1 bon numéro)) ;
- popularité de la combinaison tirée au niveau k : u_k = log(G_k / (N p_k)), p_k = probabilité hypergéométrique.
  exp(−u_k) est le multiplicateur de rapport du rang « k bons numéros » par rapport à des joueurs uniformes.
Mesure disponible aussi en R4 : y = log G_3 − log G_2 (rapport sans dimension, indépendant de N).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats

from .config import PROCESSED

N, K = 49, 5
PK = stats.hypergeom(N, K, K).pmf(np.arange(6))
PAT_NAMES = ["paires consécutives", "finales identiques (max)", "progressions de 3 numéros", "étendue / 10"]
CHANCE_LOW = PK[0] + PK[1]


def pattern_covariates(balls: np.ndarray) -> np.ndarray:
    b = np.sort(np.atleast_2d(balls), axis=1)
    d = np.diff(b, axis=1)
    digit = np.zeros((len(b), 10), int)
    np.add.at(digit, (np.repeat(np.arange(len(b)), 5), (b % 10).ravel()), 1)
    return np.column_stack([(d == 1).sum(1), digit.max(1), (d[:, :-1] == d[:, 1:]).sum(1),
                            (b[:, -1] - b[:, 0]) / 10.0]).astype(float)


def run3(balls: np.ndarray) -> np.ndarray:
    d = np.diff(np.sort(np.atleast_2d(balls), axis=1), axis=1)
    return ((d[:, :-1] == 1) & (d[:, 1:] == 1)).any(1)


@dataclass
class PrizeData:
    table: pd.DataFrame        # une ligne par tirage principal (ordre de History)
    pay: pd.DataFrame          # rapports officiels par rang (index draw_uid)


def prize_data(h) -> PrizeData:
    p = pd.read_csv(PROCESSED / "prizes.csv")
    p = p[p.draw_uid.isin(h.meta.draw_uid)]
    w = p.pivot_table(index="draw_uid", columns="rank", values="n_winners", aggfunc="first").reindex(h.meta.draw_uid)
    pay = p.pivot_table(index="draw_uid", columns="rank", values="payout", aggfunc="first")
    reg = h.meta.regime.to_numpy()
    r4 = reg == "R4"
    t = pd.DataFrame({"draw_uid": h.meta.draw_uid.to_numpy(), "regime": reg})
    W2 = np.where(r4, w.rang5, w.rang7 + w.rang8)
    W3 = np.where(r4, w.rang4, w.rang5 + w.rang6)
    W4 = np.where(r4, w.rang3, w.rang3 + w.rang4)
    with np.errstate(divide="ignore", invalid="ignore"):
        share = np.where(r4, np.nan, w.rang7 / (w.rang7 + w.rang8))
        Ngr = np.where(r4, np.nan, w.rang9 / (share * CHANCE_LOW))
        t["W2"], t["W3"], t["W4"], t["W9"] = W2, W3, W4, np.where(r4, np.nan, w.rang9)
        t["share_chance"] = share
        t["grilles"] = Ngr
        for k, Wk in ((2, W2), (3, W3), (4, W4)):
            t[f"u{k}"] = np.log(Wk / (Ngr * PK[k]))
        t["y"] = np.log(W3) - np.log(W2)
    return PrizeData(t, pay)


def _regime_dummies(reg: np.ndarray) -> np.ndarray:
    g = np.where(reg == "R4", 0, np.where(reg == "R7", 2, 1))
    D = np.zeros((len(reg), 3))
    D[np.arange(len(reg)), g] = 1.0
    return D


@dataclass
class PopModel:
    gamma: np.ndarray                 # popularité par numéro (centrée), en unités de y
    beta: np.ndarray                  # effets des motifs (PAT_NAMES)
    chance_share: np.ndarray | None   # part estimée des joueurs par numéro Chance
    n_obs: int

    def score(self, grids: np.ndarray) -> np.ndarray:
        g = np.atleast_2d(grids)
        return self.gamma[g - 1].sum(1) + pattern_covariates(g) @ self.beta


def fit_model(h, pdat: PrizeData, t_end: int, alpha: float = 2.0, min_obs: int = 150) -> PopModel | None:
    """Modèle estimé sur les tirages d'indice < t_end : y = a_régime + somme des γ des numéros tirés + β·motifs."""
    y = pdat.table.y.to_numpy()[:t_end]
    ok = np.isfinite(y)
    if ok.sum() < min_obs:
        return None
    D = _regime_dummies(h.meta.regime.to_numpy()[:t_end][ok])
    D = D[:, D.sum(0) > 0]
    Xs = h.X[:t_end][ok].astype(float)
    Cv = pattern_covariates(h.balls[:t_end][ok])
    Z = np.hstack([D, Xs, Cv])
    pen = np.r_[np.zeros(D.shape[1]), np.full(N, alpha), np.zeros(Cv.shape[1])]
    beta = np.linalg.solve(Z.T @ Z + np.diag(pen), Z.T @ y[ok])
    gam = beta[D.shape[1]:D.shape[1] + N]
    share = pdat.table.share_chance.to_numpy()[:t_end]
    c = h.chance[:t_end]
    okc = np.isfinite(share)
    cs = None
    if okc.sum() >= 100:
        cs = np.array([share[okc & (c == j)].mean() if (okc & (c == j)).sum() >= 5 else 0.1 for j in range(1, 11)])
    return PopModel(gam - gam.mean(), beta[D.shape[1] + N:], cs, int(ok.sum()))


def walk_forward(h, pdat: PrizeData, burn_in: int, block: int) -> pd.DataFrame:
    """Prédictions chronologiques : modèle estimé avant chaque bloc, appliqué aux tirages du bloc."""
    rows = []
    t = pdat.table
    for t0 in range(burn_in, h.n, block):
        m = fit_model(h, pdat, t0)
        for s in range(t0, min(t0 + block, h.n)):
            rows.append(dict(t=s, regime=h.meta.regime.iat[s],
                             pred=float(m.score(h.balls[s])[0]) if m is not None else np.nan,
                             pred_num=float(m.gamma[h.X[s]].sum()) if m is not None else np.nan,
                             y=t.y.iat[s], u2=t.u2.iat[s], u3=t.u3.iat[s], u4=t.u4.iat[s],
                             share=t.share_chance.iat[s],
                             pred_share=float(m.chance_share[h.chance[s] - 1])
                             if (m is not None and m.chance_share is not None) else np.nan))
    return pd.DataFrame(rows)


def _within(q: pd.DataFrame, col: str) -> pd.Series:
    return q.groupby("regime")[col].transform(lambda s: s - s.mean())


def validation_table(wf: pd.DataFrame, periods: dict[str, np.ndarray]) -> pd.DataFrame:
    rows = []
    for pname, idx in periods.items():
        q0 = wf[wf.t.isin(idx)]
        for cible, pr, yy in (("y = log G3 − log G2 (modèle complet)", "pred", "y"),
                              ("y (numéros seuls)", "pred_num", "y"),
                              ("u2 : popularité au rang 2 bons", "pred", "u2"),
                              ("u3 : popularité au rang 3 bons", "pred", "u3"),
                              ("u4 : popularité au rang 4 bons", "pred", "u4"),
                              ("part du numéro Chance tiré", "pred_share", "share")):
            q = q0[[pr, yy, "regime"]].replace([np.inf, -np.inf], np.nan).dropna()
            if len(q) < 30:
                continue
            a, b = _within(q, pr), _within(q, yy)
            r = float(np.corrcoef(a, b)[0, 1])
            z = np.arctanh(r) * np.sqrt(len(q) - 3)
            rows.append(dict(periode=pname, cible=cible, n=len(q), r=r, pente=float((a * b).sum() / (a * a).sum()),
                             p_unilateral=float(stats.norm.sf(z))))
    return pd.DataFrame(rows)


def multiplier_by_high(pdat: PrizeData, h, regimes=("R5", "R6", "R7")) -> pd.DataFrame:
    """Multiplicateur de rapport observé exp(−u_k) selon le nombre de numéros > 31 dans le tirage."""
    t = pdat.table
    m = t.regime.isin(regimes).to_numpy()
    hi = (h.balls > 31).sum(1)
    q = pd.DataFrame({"hauts": hi[m], "u2": t.u2[m], "u3": t.u3[m], "u4": t.u4[m]})
    g = q.groupby("hauts").agg(n=("u2", "size"), m2=("u2", lambda s: np.exp(-s).mean()),
                               m3=("u3", lambda s: np.exp(-s).mean()), m4=("u4", lambda s: np.exp(-s).mean()))
    return g.reset_index()


@dataclass
class UModels:
    coef: dict                        # k -> (intercept, alpha(49), beta(4))


def fit_u_models(h, pdat: PrizeData, t_end: int, regimes=("R5", "R6", "R7"), alpha: float = 2.0) -> UModels:
    t = pdat.table
    m = t.regime.isin(regimes).to_numpy()[:t_end]
    coef = {}
    for k in (2, 3, 4):
        u = t[f"u{k}"].to_numpy()[:t_end]
        ok = m & np.isfinite(u)
        Xs = h.X[:t_end][ok].astype(float)
        Cv = pattern_covariates(h.balls[:t_end][ok])
        Z = np.hstack([np.ones((ok.sum(), 1)), Xs, Cv])
        pen = np.r_[0.0, np.full(N, alpha), np.zeros(Cv.shape[1])]
        b = np.linalg.solve(Z.T @ Z + np.diag(pen), Z.T @ u[ok])
        coef[k] = (b[0], b[1:1 + N], b[1 + N:])
    return UModels(coef)


def predict_u(um: UModels, k: int, draws: np.ndarray) -> np.ndarray:
    a, al, be = um.coef[k]
    X = np.zeros((len(draws), N))
    X[np.arange(len(draws))[:, None], draws - 1] = 1.0
    return a + X @ al + pattern_covariates(draws) @ be


def expected_multipliers(grid: np.ndarray, um: UModels, n_sim: int = 200_000, seed: int = 1) -> dict:
    """Multiplicateur moyen de rapport, sachant que la grille a k bons numéros (tirages simulés uniformes).

    On simule des tirages conditionnés à k bons numéros (k parmi la grille, 5 − k parmi les 44 autres),
    on prédit u_k pour chaque tirage simulé et on moyenne exp(−u_k), recentré pour qu'une grille uniforme
    vaille 1 en moyenne sur les tirages réels de la période d'estimation.
    """
    rng = np.random.default_rng(seed)
    g = np.asarray(grid)
    rest = np.setdiff1d(np.arange(1, N + 1), g)
    out = {}
    for k in (2, 3, 4):
        a = np.argsort(rng.random((n_sim, 5)), axis=1)[:, :k]
        b = np.argsort(rng.random((n_sim, 44)), axis=1)[:, :5 - k]
        draws = np.sort(np.hstack([g[a], rest[b]]), axis=1)
        out[k] = float(np.exp(-predict_u(um, k, draws)).mean())
    return out


def baseline_multipliers(um: UModels, n_sim: int = 200_000, seed: int = 2) -> dict:
    """Même calcul pour une grille uniforme : tirages uniformes quelconques (la grille gagnante est aléatoire)."""
    rng = np.random.default_rng(seed)
    draws = np.sort(np.argsort(rng.random((n_sim, N)), axis=1)[:, :5] + 1, axis=1)
    return {k: float(np.exp(-predict_u(um, k, draws)).mean()) for k in (2, 3, 4)}


# ---------------------------------------------------------------------- objectif de la stratégie E
# Poids des groupes de rangs dans l'espérance de gain d'une grille (règles R7, rapports médians 2019-2026) :
# P(k bons) × (0,9 × rapport sans Chance + 0,1 × rapport avec Chance), en euros par grille.
EV_WEIGHTS = {2: float(PK[2] * (0.9 * 4.40 + 0.1 * 10.40)),
              3: float(PK[3] * (0.9 * 20.95 + 0.1 * 53.5)),
              4: float(PK[4] * (0.9 * 446.0 + 0.1 * 1237.0))}
MIN_U_DRAWS = 150


@dataclass
class EScorer:
    """Popularité attendue d'une grille, pondérée par l'importance des rangs dans l'espérance de gain.

    Avec au moins MIN_U_DRAWS tirages R5+ dans le passé, on utilise les modèles u_k (popularité mesurée au
    niveau de chaque rang) ; sinon le modèle y. Plus le score est bas, moins la grille est jouée.
    """
    per_number: np.ndarray       # contribution de chaque numéro
    consec: float                # contribution d'une paire de numéros consécutifs dans la grille
    source: str
    chance_share: np.ndarray | None

    def score(self, grids: np.ndarray) -> np.ndarray:
        g = np.atleast_2d(grids)
        return self.per_number[g - 1].sum(1) + self.consec * (np.diff(np.sort(g, axis=1), axis=1) == 1).sum(1)


def fit_scorer(h, pdat: PrizeData, t_end: int) -> EScorer | None:
    pm = fit_model(h, pdat, t_end)
    if pm is None:
        return None
    n_u = int((pdat.table.regime.to_numpy()[:t_end] != "R4").sum())
    if n_u >= MIN_U_DRAWS:
        um = fit_u_models(h, pdat, t_end)
        per = sum(EV_WEIGHTS[k] * k / 5 * um.coef[k][1] for k in (2, 3, 4))
        cons = sum(EV_WEIGHTS[k] * k * (k - 1) / 20 * um.coef[k][2][0] for k in (2, 3, 4))
        return EScorer(per, float(cons), "u", pm.chance_share)
    return EScorer(pm.gamma, float(pm.beta[0]), "y", pm.chance_share)


def same_digit_max(grids: np.ndarray) -> np.ndarray:
    return pattern_covariates(grids)[:, 1]
