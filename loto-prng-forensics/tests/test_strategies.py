"""Tests de la phase 2 : absence de fuite d'information, rangs de gain, témoin, garde-fous de E.

Les tests qui lisent la base consolidée sont ignorés si data/processed/draws.csv est absent (archives FDJ non
redistribuées).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from lotoforensics import popularity as pop
from lotoforensics import strategies as S
from lotoforensics.config import PROCESSED

HAS_DATA = (PROCESSED / "draws.csv").exists() and (PROCESSED / "prizes.csv").exists()
needs_data = pytest.mark.skipif(not HAS_DATA, reason="base consolidée absente (archives FDJ non fournies)")


def _truncate(h: S.History, n: int) -> S.History:
    return S.History(h.meta.iloc[:n].reset_index(drop=True), h.balls[:n], h.chance[:n], h.X[:n], h.X2[:n])


def _scramble_future(h: S.History, n: int, seed: int = 3) -> S.History:
    """Remplace tous les tirages d'indice >= n par des tirages aléatoires (le passé est inchangé)."""
    rng = np.random.default_rng(seed)
    balls = h.balls.copy()
    chance = h.chance.copy()
    m = len(balls) - n
    balls[n:] = np.sort(np.argsort(rng.random((m, 49)), axis=1)[:, :5] + 1, axis=1)
    chance[n:] = rng.integers(1, 11, m)
    X = np.zeros_like(h.X)
    X[np.arange(len(balls))[:, None], balls - 1] = True
    return S.History(h.meta, balls, chance, X, h.X2)


@pytest.fixture(scope="module")
def hist():
    return S.load_history()


@needs_data
@pytest.mark.parametrize("t0", [900, 1700, 2400])
def test_no_leakage_strategies(hist, t0):
    """Les grilles émises à l'origine t0 ne dépendent d'aucun tirage d'indice >= t0."""
    pdat = pop.prize_data(hist)
    ref_F = S.Features(hist)
    alt_h = _scramble_future(hist, t0)
    alt_F = S.Features(alt_h)
    cut_h = _truncate(hist, t0)
    cut_F = S.Features(cut_h)
    cut_p = pop.PrizeData(pdat.table.iloc[:t0].reset_index(drop=True), pdat.pay)
    specs = [S.Spec("A", (100,)), S.Spec("B", (100, 0)), S.Spec("B", (250, 1)), S.Spec("C", (None, True)),
             S.Spec("C", (500, True))]
    for sp in specs:
        out = []
        for F in (ref_F, alt_F, cut_F):
            rng = np.random.default_rng([S.SEED, t0, ord(sp.code)])
            g, c, _ = S.strategy_grids(sp, F, t0, rng, {})
            out.append((g, c))
        for g, c in out[1:]:
            assert np.array_equal(g, out[0][0]), sp.label
            assert np.array_equal(c, out[0][1]), sp.label
    # E : le score de popularité estimé avant t0 ne dépend que des tirages et gagnants antérieurs
    sc_full = pop.fit_scorer(hist, pdat, t0)
    sc_cut = pop.fit_scorer(cut_h, cut_p, t0)
    assert (sc_full is None) == (sc_cut is None)
    if sc_full is not None:
        assert np.allclose(sc_full.per_number, sc_cut.per_number)
        rng1 = np.random.default_rng([S.SEED, t0, ord("E")])
        rng2 = np.random.default_rng([S.SEED, t0, ord("E")])
        g1, c1, _ = S.strategy_grids(S.Spec("E"), ref_F, t0, rng1, {"pop": sc_full})
        g2, c2, _ = S.strategy_grids(S.Spec("E"), cut_F, t0, rng2, {"pop": sc_cut})
        assert np.array_equal(g1, g2) and np.array_equal(c1, c2)


@needs_data
def test_features_are_past_only(hist):
    """Ligne t des caractéristiques = information strictement antérieure au tirage t."""
    F = S.Features(hist)
    t = 1234
    assert np.array_equal(F.cum[t], hist.X[:t].sum(0))
    last = np.max(np.where(hist.X[:t], np.arange(t)[:, None], -1), axis=0)
    assert np.array_equal(F.gap[t], t - last)
    assert F.overlap[t] == int((hist.X[t] & hist.X[t - 1]).sum())


@needs_data
def test_rank_matches_official_winner_of_rank1(hist):
    """Rejouer le tirage lui-même donne le rang 1, quel que soit le régime."""
    for t in (10, 1500, hist.n - 1):
        m, c = S.score_grid(hist.balls[t], int(hist.chance[t]), hist, t)
        assert m == 5 and c
        assert S.rank_of(np.array([m]), np.array([c]), hist.meta.regime.iat[t])[0] == 1


def test_rank_table_r7():
    k = np.array([5, 5, 4, 4, 3, 3, 2, 2, 1, 0, 1, 0])
    c = np.array([1, 0, 1, 0, 1, 0, 1, 0, 1, 1, 0, 0], bool)
    assert S.rank_of(k, c, "R7").tolist() == [1, 2, 3, 4, 5, 6, 7, 8, 9, 9, 0, 0]
    assert S.rank_of(k, c, "R4").tolist() == [1, 2, 3, 3, 4, 4, 5, 5, 6, 6, 0, 0]


def test_control_grid_deterministic():
    g1, c1 = S.control_grid("2026-12-14")
    g2, c2 = S.control_grid("2026-12-14")
    g3, _ = S.control_grid("2026-12-16")
    assert np.array_equal(g1, g2) and c1 == c2
    assert len(set(g1)) == 5 and g1.min() >= 1 and g1.max() <= 49 and 1 <= c1 <= 10
    assert not np.array_equal(g1, g3)


def test_null_moments():
    assert abs(S.MU0 - 25 / 49) < 1e-12
    rng = np.random.default_rng(0)
    m = rng.hypergeometric(5, 44, 5, size=400_000)
    assert abs(m.mean() - S.MU0) < 0.005
    assert abs(m.var() - S.VAR0) < 0.005


def test_unpopular_guards():
    sc = pop.EScorer(per_number=np.r_[np.zeros(31), -np.linspace(0.1, 0.2, 18)], consec=-0.05, source="test",
                     chance_share=np.full(10, 0.1))
    g = S._kbest_unpopular(sc, 5, np.random.default_rng(1))
    assert g.shape == (5, 5)
    assert not pop.run3(g).any()
    assert (pop.same_digit_max(g) <= 2).all()
    row = np.array([np.bincount((r - 1) // 10, minlength=5).max() for r in g])
    assert (row <= 4).all()


def test_pattern_covariates():
    cov = pop.pattern_covariates(np.array([[1, 2, 3, 13, 23]]))[0]
    assert cov[0] == 2          # paires consécutives : 1-2, 2-3
    assert cov[1] == 3          # finale 3 : 3, 13, 23
    assert cov[2] == 2          # progressions de 3 : (1,2,3) et (3,13,23)
    assert abs(cov[3] - 2.2) < 1e-12


@needs_data
def test_payout_ratio_uniform_is_centered(hist):
    """Pour des gains uniformes simulés, l'écart log moyen du rapport touché est centré sur 0."""
    pdat = pop.prize_data(hist)
    P, _ = S.payout_lookup(hist, pdat.pay)
    reg = hist.meta.regime.to_numpy()
    idx = np.flatnonzero(reg == "R7")
    lp = np.log(P[idx, 8])
    assert abs(np.mean(lp - lp.mean())) < 1e-12
    rows = pd.DataFrame({"code": "U", "t": idx, "regime": "R7", "periode": "test", "rang": 8,
                         "gain": P[idx, 8], "matches": 2, "chance_hit": False, "mise": 2.2, "grid": "", "chance": 1})
    bt = S.Backtest(rows, {}, pd.DataFrame())
    out = S.payout_ratio_test(bt, hist, pdat.pay, "test")
    assert abs(float(out.ecart_log_moyen.iat[0])) < 1e-9
