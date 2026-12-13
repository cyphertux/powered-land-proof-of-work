"""Figures du rapport (matplotlib, PNG), générées uniquement à partir de reports/results/.

Conventions graphiques : fond blanc, encre #191919, encre secondaire #666666,
grille fine #e7e7e7, ligne de base #c2c2c2 ; couleurs catégorielles dans un ordre
fixe (bleu, orange, aqua) ; échelle séquentielle bleue ; échelle divergente
bleu <-> rouge à milieu gris. Tout contenu simulé est signalé dans la figure.
"""
from __future__ import annotations

import json
import textwrap

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from matplotlib.ticker import ScalarFormatter  # noqa: E402
from scipy import stats  # noqa: E402

from .config import FIGURES, PROCESSED, RESULTS  # noqa: E402

INK, INK2, GRID, BASE, SURF = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#ffffff"
CAT = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
SEQ = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
SEQ_CMAP = LinearSegmentedColormap.from_list("seq_bleu", ["#ffffff"] + SEQ)
DIV_CMAP = LinearSegmentedColormap.from_list("div", ["#1757ac", "#6aabf1", "#efefef", "#f08a8a", "#c93434"])
SOURCE = "Source : archives des résultats FDJ (1976-2026) ; calculs lotoforensics."


def _fr(v, spec: str) -> str:
    """Nombre au format français (virgule décimale, signe moins typographique)."""
    return format(v, spec).replace(",", "\u202f").replace(".", ",").replace("-", "−")


def _frdate(iso) -> str:
    y, m, d = str(iso)[:10].split("-")
    return f"{d}/{m}/{y}"


class _CommaFormatter(ScalarFormatter):
    def __call__(self, x, pos=None):
        return super().__call__(x, pos).replace(".", ",")


def _comma_axes(fig) -> None:
    for ax in fig.axes:
        for axis in (ax.xaxis, ax.yaxis):
            if type(axis.get_major_formatter()) is ScalarFormatter:
                axis.set_major_formatter(_CommaFormatter())


def _style():
    plt.rcParams.update({
        "figure.facecolor": SURF, "axes.facecolor": SURF, "savefig.facecolor": SURF,
        "font.family": "DejaVu Sans", "font.size": 10, "text.color": INK,
        "axes.edgecolor": BASE, "axes.labelcolor": INK, "axes.titlecolor": INK,
        "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlelocation": "left",
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "grid.linestyle": "-",
        "axes.axisbelow": True, "xtick.color": INK2, "ytick.color": INK2,
        "xtick.labelcolor": INK2, "ytick.labelcolor": INK2, "legend.frameon": False,
        "lines.linewidth": 2.0, "lines.markersize": 6,
    })


def _nbsp(text: str) -> str:
    """Espaces insécables de la typographie française (évite une coupure de ligne avant « ? », « : »...)."""
    for a, b in ((" ?", "\u202f?"), (" !", "\u202f!"), (" ;", "\u202f;"), (" :", "\u00a0:"), (" %", "\u202f%"),
                 ("« ", "«\u00a0"), (" »", "\u00a0»")):
        text = text.replace(a, b)
    return text


def _finish(fig, name: str, title: str, subtitle: str = "", note: str = SOURCE, outdir=None):
    _comma_axes(fig)
    title, subtitle = _nbsp(title), _nbsp(subtitle)
    W, H = fig.get_size_inches()
    fig.canvas.draw()
    x0_in = min(ax.get_tightbbox(fig.canvas.get_renderer()).x0 for ax in fig.axes) / fig.dpi
    if x0_in < 0.08:  # étiquettes d'axe sorties à gauche du cadre : on élargit la marge
        fig.subplots_adjust(left=fig.subplotpars.left + (0.08 - x0_in) / W)
    lines = textwrap.wrap(subtitle, width=int(W * 14.5)) if subtitle else []
    top_in = 0.42 + 0.19 * len(lines) + 0.38
    fig.subplots_adjust(top=1 - top_in / H)
    fig.text(0.01, 1 - 0.08 / H, title, ha="left", va="top", fontsize=13, fontweight="bold", color=INK)
    if lines:
        fig.text(0.01, 1 - 0.42 / H, "\n".join(lines), ha="left", va="top", fontsize=9.5, color=INK2,
                 linespacing=1.25)
    # la note de source se place sous l'élément le plus bas (étiquettes d'axe incluses)
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    bottom_in = min(ax.get_tightbbox(renderer).y0 for ax in fig.axes) / fig.dpi
    fig.text(0.01, min(0.03, bottom_in - 0.12) / H, note, ha="left", va="top", fontsize=8, color=INK2)
    outdir = FIGURES if outdir is None else outdir
    outdir.mkdir(parents=True, exist_ok=True)
    fig.savefig(outdir / name, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return name


def _ref(ax, y, label=None, axis="h"):
    kw = dict(color=INK2, linestyle=(0, (4, 3)), linewidth=1.5, zorder=1)
    (ax.axhline if axis == "h" else ax.axvline)(y, **kw)
    if label:
        if axis == "h":
            ax.text(ax.get_xlim()[1], y, " " + label, va="center", ha="left", fontsize=8, color=INK2)


def _read(name):
    p = RESULTS / name
    if not p.exists():
        return None
    if p.suffix == ".json":
        return json.loads(p.read_text(encoding="utf-8"))
    return pd.read_csv(p)


# ====================================================================== 1. chronologie
def fig_chronologie():
    rows = [
        ("Formule du Loto", [("1976-05-19", "1984-03-07", "R1 6/49 hebdo"), ("1984-03-10", "1990-09-08", "R2 mer.+sam."),
                             ("1990-09-12", "2008-10-04", "R3 double tirage 6/49"),
                             ("2008-10-06", "2017-03-04", "R4 5/49 + Chance"),
                             ("2017-03-06", "2019-11-02", "R5-6"),
                             ("2019-11-06", "2026-12-12", "R7 + 2nd tirage")], False),
        ("Machine (boules)", [("1976-05-19", "1980-06-30", "Lantana"), ("1980-07-01", "1990-09-08", "Tulipe"),
                              ("1990-09-12", "2008-10-04", "Stresa"), ("2008-10-06", "2026-12-12", "Ipomée (x2)")], False),
        ("Joker (7 appareils)", [("1999-10-20", "2006-03-25", "Joker")], False),
        ("Joker+ / Numéro 7", [("2006-03-29", "2020-04-19", "Joker+ (mode de tirage non documenté)"),
                               ("2020-04-20", "2026-12-12", "électronique ?")], True),
        ("Codes gagnants", [("2017-03-06", "2026-12-12", "électroniques")], False),
    ]
    fig, ax = plt.subplots(figsize=(12, 4.2))
    for i, (lab, segs, hyp) in enumerate(rows):
        y = len(rows) - 1 - i
        for j, (a, b, txt) in enumerate(segs):
            a_, b_ = pd.Timestamp(a), pd.Timestamp(b)
            is_h = hyp and j == len(segs) - 1
            ax.barh(y, (b_ - a_).days, left=a_, height=0.62, color="#9dc8f7" if is_h else CAT[0],
                    edgecolor=SURF, linewidth=2, hatch="///" if is_h else None)
            ax.text(a_ + (b_ - a_) / 2, y, txt, ha="center", va="center", fontsize=7.5,
                    color=INK if is_h else SURF, clip_on=True)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[0] for r in rows][::-1], color=INK)
    ax.grid(axis="y", visible=False)
    ax.set_xlim(pd.Timestamp("1975-06-01"), pd.Timestamp("2027-06-01"))
    for d, t in [("2002-01-09", "euro"), ("2019-11-04", "2nd tirage")]:
        ax.axvline(pd.Timestamp(d), color=INK2, linestyle=(0, (4, 3)), linewidth=1.2)
        ax.text(pd.Timestamp(d), -0.62, t, fontsize=7.5, color=INK2, ha="center", va="top",
                bbox=dict(facecolor=SURF, edgecolor="none", pad=1.0))
    ax.set_ylim(-0.95, len(rows) - 0.5)
    return _finish(fig, "fig01_chronologie.png", "Cinquante ans de Loto : règles, machines et séries informatiques",
                   "Barres hachurées : hypothèse (passage du Joker+ à l'électronique vers avril 2020, date exacte non "
                   "publiée). Bornes des machines Lantana/Tulipe approximatives (sources secondaires).")


# ====================================================================== 2. écarts de fréquence
def fig_frequences():
    d = pd.read_csv(PROCESSED / "draws.csv")
    panels = [("Ancien Loto 6/49, 1er et 2e tirages (1976-2008)", d[d.formula == "6/49+C"], 6),
              ("Loto 5/49, tirage principal (2008-2026)", d[d.formula == "5/49+N"], 5),
              ("Loto, 2nd tirage (2019-2026)", d[d.draw_kind == "second_2019"], 5)]
    fig, axes = plt.subplots(3, 1, figsize=(12, 8.2), sharex=True)
    zc = stats.norm.ppf(1 - 0.025 / 49)
    for ax, (title, fr, k) in zip(axes, panels):
        B = fr[[f"b{i}" for i in range(1, k + 1)]].to_numpy(int)
        n = len(B)
        c = np.bincount(B.ravel() - 1, minlength=49)
        p = k / 49
        z = (c - n * p) / np.sqrt(n * p * (1 - p))
        ax.bar(np.arange(1, 50), z, width=0.72, color=CAT[0], edgecolor=SURF, linewidth=0)
        ax.axhline(0, color=BASE, linewidth=1)
        for y in (-1.96, 1.96):
            ax.axhline(y, color=INK2, linestyle=(0, (4, 3)), linewidth=1.5)
        for y in (-zc, zc):
            ax.axhline(y, color=INK2, linestyle=(0, (1, 2)), linewidth=1.5)
        ax.set_ylim(-4, 4)
        ax.set_title(f"{title} — n = {_fr(n, ',d')} tirages", fontsize=10)
        ax.set_ylabel("écart standardisé z")
        i = int(np.argmax(np.abs(z)))
        ax.annotate(f"n° {i + 1} : z = {_fr(z[i], '+.2f')}", (i + 1, z[i]), xytext=(0, 6 if z[i] > 0 else -6),
                    textcoords="offset points", ha="center", va="bottom" if z[i] > 0 else "top", fontsize=8,
                    color=INK, zorder=5, bbox=dict(facecolor=SURF, edgecolor="none", pad=1.2))
    axes[-1].set_xticks(range(1, 50, 2))
    axes[-1].set_xlabel("numéro")
    lab = dict(fontsize=7.5, color=INK2, va="bottom", ha="right", bbox=dict(facecolor=SURF, edgecolor="none", pad=0.8))
    axes[0].text(49.6, 1.96 + 0.12, "±1,96 (5\u202f% par numéro)", **lab)
    axes[0].text(49.6, zc + 0.12, f"±{_fr(zc, '.2f')} (5\u202f% pour les 49 numéros)", **lab)
    return _finish(fig, "fig02_frequences.png", "Aucun numéro ne sort anormalement souvent ou rarement",
                   "Écart entre le nombre de sorties observé et attendu, en écarts-types. Tirets : seuil de 5 % pour un "
                   "numéro pris isolément ; pointillés : seuil corrigé pour 49 numéros (Bonferroni).")


# ====================================================================== 3. carte des p-valeurs
def fig_heatmap():
    b = _read("battery_all.csv")
    if b is None:
        return None
    order = list(dict.fromkeys(b.sort_values(["family", "stat"]).stat))
    fam_order = ["u", "s", "o", "c", "i", "b", "p", "l", "e", "t"]
    order = sorted(order, key=lambda s: (fam_order.index(s.split(".")[0]) if s.split(".")[0] in fam_order else 99, s))
    cols = list(dict.fromkeys(b.dataset))
    P = b.pivot_table(index="stat", columns="dataset", values="p_mc").reindex(index=order, columns=cols)
    W = b.pivot_table(index="stat", columns="dataset", values="p_wy").reindex(index=order, columns=cols)
    V = -np.log10(P.to_numpy(float))
    fig, ax = plt.subplots(figsize=(11, 15))
    cmap = SEQ_CMAP.copy()
    cmap.set_bad("#f3f3f3")
    im = ax.imshow(np.ma.masked_invalid(V), aspect="auto", cmap=cmap, vmin=0, vmax=4, interpolation="nearest")
    ax.set_xticks(range(len(cols)))
    ax.set_xticklabels(cols, rotation=55, ha="right", fontsize=8, color=INK)
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels(order, fontsize=7.5, color=INK)
    ax.grid(False)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.set_xticks(np.arange(-0.5, len(cols)), minor=True)
    ax.set_yticks(np.arange(-0.5, len(order)), minor=True)
    ax.grid(which="minor", color=SURF, linewidth=2)
    ax.tick_params(which="minor", length=0)
    Pv, Wv = P.to_numpy(float), W.to_numpy(float)
    for i in range(len(order)):
        for j in range(len(cols)):
            if np.isfinite(Pv[i, j]) and Pv[i, j] <= 0.01:
                ax.text(j, i, _fr(Pv[i, j], ".3f"), ha="center", va="center", fontsize=6.5,
                        color=SURF if V[i, j] > 2.5 else INK)
            if np.isfinite(Wv[i, j]) and Wv[i, j] <= 0.05:
                ax.add_patch(plt.Rectangle((j - 0.5, i - 0.5), 1, 1, fill=False, edgecolor=CAT[7], linewidth=2))
    nmain = int(b.groupby("dataset").main.first().sum())
    ax.axvline(nmain - 0.5, color=INK, linewidth=1.5)
    cb = fig.colorbar(im, ax=ax, fraction=0.03, pad=0.02, ticks=[0, 1, 2, 3, 4])
    cb.ax.set_yticklabels(["1", "0,1", "0,01", "0,001", "≤ 0,0001"], fontsize=8)
    cb.set_label("p-valeur Monte-Carlo bilatérale (échelle −log10)", fontsize=8.5)
    cb.outline.set_visible(False)
    n_wy = int((b.p_wy <= 0.05).sum())
    return _finish(fig, "fig03_carte_pvaleurs.png", "Carte des p-valeurs : statistiques × flux de tirages",
                   f"Chaque case est une statistique calibrée par Monte-Carlo sous H0. Valeur affichée si p ≤ 0,01 "
                   f"(attendu : 1 case sur 100 par hasard). Cadre rouge si p ajustée Westfall-Young ≤ 0,05 : "
                   f"{n_wy} case(s). Gris : statistique non définie pour ce flux. À gauche du trait : flux principaux ; "
                   f"à droite : sous-périodes.")


# ====================================================================== 4. QQ des p-valeurs
def fig_qq():
    b = _read("battery_all.csv")
    if b is None:
        return None
    mains = list(dict.fromkeys(b[b.main].dataset))
    fig, axes = plt.subplots(2, 3, figsize=(12, 7.6), sharex=True, sharey=True)
    env = None
    cache = sorted((RESULTS / "cache").glob("null_B_5x49_T1_M*.npy"))
    if cache:
        sims = np.load(cache[-1])
        M, S = sims.shape
        Pm = np.empty_like(sims)
        for s in range(S):
            x = sims[:, s]
            v = np.sort(x)
            ge = M - np.searchsorted(v, x, side="left")
            le = np.searchsorted(v, x, side="right")
            Pm[:, s] = np.minimum(1, 2 * np.minimum(ge, le) / M)
        Ps = np.sort(Pm, axis=1)
        env = (-np.log10(np.quantile(Ps, 0.975, axis=0)), -np.log10(np.quantile(Ps, 0.025, axis=0)))
    for ax, tag in zip(axes.ravel(), mains):
        p = np.sort(b[b.dataset == tag].p_mc.to_numpy())
        S = len(p)
        q = (np.arange(1, S + 1) - 0.5) / S
        lo = stats.beta.ppf(0.025, np.arange(1, S + 1), S - np.arange(1, S + 1) + 1)
        hi = stats.beta.ppf(0.975, np.arange(1, S + 1), S - np.arange(1, S + 1) + 1)
        ax.fill_between(-np.log10(q), -np.log10(hi), -np.log10(lo), color="#e7e7e7", linewidth=0,
                        label="bande 95 % (statistiques indépendantes)")
        if tag == "B_5x49_T1" and env is not None and len(env[0]) == S:
            ax.plot(-np.log10(q), env[1], color=CAT[1], linewidth=1.5, linestyle=(0, (4, 3)),
                    label="enveloppe 95 % simulée sous H0")
            ax.plot(-np.log10(q), env[0], color=CAT[1], linewidth=1.5, linestyle=(0, (4, 3)))
        ax.plot([0, 3.5], [0, 3.5], color=INK2, linewidth=1)
        ax.scatter(-np.log10(q), -np.log10(p), s=22, color=CAT[0], edgecolor=SURF, linewidth=0.8, zorder=3,
                   label="statistiques observées")
        ax.set_title(f"{tag} ({S} statistiques)", fontsize=9.5)
        ax.set_xlim(0, 2.0)
        ax.set_ylim(0, 3.6)
    for ax in axes[1]:
        ax.set_xlabel("attendu sous H0 : −log10(p)")
    for ax in axes[:, 0]:
        ax.set_ylabel("observé : −log10(p)")
    h, lab = [], []
    for ax in axes.ravel():
        for hh, ll in zip(*ax.get_legend_handles_labels()):
            if ll not in lab:
                h.append(hh)
                lab.append(ll)
    fig.legend(h, lab, loc="lower right", ncol=3, fontsize=8.5, bbox_to_anchor=(0.99, 0.0))
    fig.subplots_adjust(bottom=0.13)
    return _finish(fig, "fig04_qq_pvaleurs.png", "Les p-valeurs suivent la diagonale : pas d'excès de petites valeurs",
                   "Diagramme quantile-quantile des p-valeurs de la batterie pour chaque flux principal. Une signature "
                   "de générateur ou un biais ferait décoller les points vers le haut à droite.")


# ====================================================================== 5. puissance
def fig_puissance():
    p = _read("power_summary.csv")
    if p is None:
        return None
    grp = {"contrôle": 0, "CSPRNG": 0, "CSPRNG/DRBG": 0, "PRNG F2-linéaire": 1, "PRNG (LCG permuté)": 0,
           "PRNG F2-linéaire brouillé": 0, "PRNG à compteur": 0, "LCG premier": 1, "LCG 2^32 tronqué": 1,
           "LCG 2^32": 1, "LCG minuscule": 1, "LCG défectueux": 1, "graine faible": 1, "graine prévisible": 1,
           "biais physique": 2}
    names = ["générateur moderne / contrôle", "générateur classique ou graine faible", "biais physique"]
    p = p.copy()
    p["g"] = p.family.map(grp).fillna(1).astype(int)
    p.loc[p.entry.isin(["mt_sample"]), "g"] = 0
    p = p.iloc[::-1].reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(11, 8.6))
    for i, r in p.iterrows():
        ax.barh(i, r.taux_global * 100, color=CAT[r.g], height=0.7, edgecolor=SURF, linewidth=2)
        ax.text(r.taux_global * 100 + 1, i, f"{r.taux_global * 100:.0f} %", va="center", fontsize=8.5, color=INK)
    ax.set_yticks(range(len(p)))
    ax.set_yticklabels(p.label, fontsize=8.5, color=INK)
    ax.set_xlim(0, 112)
    ax.set_xlabel("taux de détection (%), risque familial global 5 %")
    ax.grid(axis="y", visible=False)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(facecolor=CAT[g], label=names[g]) for g in range(3)], loc="upper right", fontsize=8.5)
    reps = int(p.reps.max())
    return _finish(fig, "fig05_puissance.png", "Ce que 2 846 tirages permettent de détecter",
                   f"Historiques SIMULÉS de même taille que le Loto 5/49 + Chance (2008-2026), {reps} par générateur, "
                   "analysés avec la batterie complète, la complexité linéaire et NIST (au moins un volet significatif).")


# ====================================================================== 6. χ² annuel
def fig_annuel():
    y = _read("periods_yearly_chi2.csv")
    if y is None:
        return None
    fig, ax = plt.subplots(figsize=(12, 4.8))
    for i, (flux, g) in enumerate(y.groupby("flux", sort=False)):
        ax.plot(g.annee, g.chi2, color=CAT[i], marker="o", markersize=5, linewidth=2, label=flux,
                markeredgecolor=SURF, markeredgewidth=1)
    for q, lab in [(0.5, "médiane"), (0.95, "95 %"), (0.99, "99 %")]:
        v = stats.chi2.ppf(q, 48)
        ax.axhline(v, color=INK2, linestyle=(0, (4, 3)), linewidth=1.5)
        ax.text(2026.9, v + 0.6, f"{lab} sous H0", fontsize=8, color=INK2, va="bottom")
    ax.set_xlim(1975.5, 2031.5)
    ax.set_ylim(top=max(float(y.chi2.max()), stats.chi2.ppf(0.99, 48)) * 1.2)
    ax.set_ylabel("χ² d'uniformité (48 ddl)")
    ax.set_xlabel("année")
    ax.legend(loc="upper center", fontsize=8.5, ncol=4)
    n_out = int((y.p < 0.01).sum())
    return _finish(fig, "fig06_chi2_annuel.png", "Uniformité année par année : aucune dérive",
                   f"χ² d'uniformité des 49 numéros calculé séparément pour chaque année et chaque flux "
                   f"({len(y)} années-flux ; {n_out} au-delà du seuil de 1 %, attendu {_fr(0.01 * len(y), '.1f')}).")


# ====================================================================== 7. périodes
def fig_periodes():
    pj = _read("periods.json")
    if pj is None:
        return None
    r = pj["regimes"]
    C = np.array(r["C"])
    names = r["groups"]
    fig, ax = plt.subplots(figsize=(9.5, 7.6))
    im = ax.imshow(C, cmap=DIV_CMAP, vmin=-0.45, vmax=0.45)
    for i in range(len(names)):
        for j in range(len(names)):
            if i != j:
                ax.text(j, i, _fr(C[i, j], "+.2f"), ha="center", va="center", fontsize=8, color=INK)
    ax.set_xticks(range(len(names)))
    ax.set_yticks(range(len(names)))
    def short(n):
        suffix = (" 1er" if "1er" in n else " 2e" if "2e tirage" in n else " princ." if "principal" in n
                  else " 2nd" if "2nd" in n else "")
        return n.split()[0] + suffix
    ax.set_xticklabels([short(n) for n in names], fontsize=8, color=INK)
    ax.tick_params(axis="x", length=0)
    ax.set_yticklabels(names, fontsize=8, color=INK)
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
    fig.subplots_adjust(bottom=0.06)
    cb = fig.colorbar(im, ax=ax, fraction=0.04, pad=0.02)
    cb.set_label("corrélation des écarts standardisés des 49 numéros", fontsize=8.5)
    cb.outline.set_visible(False)
    sd = 1 / np.sqrt(48)
    return _finish(fig, "fig07_periodes.png", "Les écarts de fréquence ne persistent pas d'une période à l'autre",
                   f"Homogénéité des fréquences entre périodes : p = {_fr(r['p_chi2'], '.3f')} ; corrélation "
                   f"moyenne {_fr(r['corr'], '+.3f')} (p = {_fr(r['p_corr'], '.3f')}). Sous H0, une corrélation "
                   f"isolée a un écart-type d'environ {_fr(sd, '.2f')}.")


# ====================================================================== 8. codes
def fig_codes():
    c = _read("codes_indexed.csv")
    ep = _read("codes_sequential_epochs.csv")
    if c is None:
        return None
    seq_start = 21 * 10 ** 8 + 82147231
    s = c[c.plage == "sequentielle"].copy()
    s["dt"] = pd.to_datetime(s.date)
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.2), gridspec_kw=dict(width_ratios=[1.35, 1]))
    ax = axes[0]
    starts = [pd.Timestamp(d) for d in ep.debut] + [pd.Timestamp("2100-01-01")]
    for i in range(len(ep)):
        m = (s.dt >= starts[i]) & (s.dt < starts[i + 1])
        g = s[m]
        ax.scatter(g.dt, (g.idx - seq_start) / 1e6, s=18, color=CAT[i], edgecolor=SURF, linewidth=0.6,
                   label=f"époque {i + 1} : {_frdate(ep.debut[i])} → {_frdate(ep.fin[i])} "
                         f"({_fr(ep.codes_par_jour[i] / 1e3, '.1f')} k codes/jour)",
                   zorder=3)
        x0 = pd.Timestamp(ep.debut[i])
        xs = pd.date_range(x0, pd.Timestamp(ep.fin[i]), periods=20)
        ax.plot(xs, (ep.ordonnee_origine[i] + ep.codes_par_jour[i] * (xs - x0).days) / 1e6, color=INK2,
                linestyle=(0, (4, 3)), linewidth=1.5, zorder=2)
    if len(ep) > 1:
        ax.annotate(f"remise à zéro du compteur\nentre le {_frdate(ep.dernier_avant[1])} et le {_frdate(ep.debut[1])}",
                    (pd.Timestamp(ep.debut[1]), 1), xytext=(pd.Timestamp("2017-03-01"), 62), fontsize=8.5,
                    arrowprops=dict(arrowstyle="->", color=INK2, linewidth=1.2), color=INK)
    ax.set_ylabel("rang dans la plage séquentielle (millions de codes)")
    ax.set_title("Plage séquentielle (V 8214 7231 → Z) : un compteur", fontsize=10)
    ax.legend(loc="upper left", fontsize=7.8)
    ax = axes[1]
    r = c[c.plage == "aleatoire"]
    letters = list("ABCDEFGHIJKLMNOPQRSTUV")
    cnt = r.letter.value_counts().reindex(letters, fill_value=0).to_numpy()
    w = np.ones(22)
    w[21] = 82147231 / 1e8
    e = len(r) * w / w.sum()
    z = (cnt - e) / np.sqrt(e * (1 - w / w.sum()))
    ax.bar(range(22), z, color=CAT[0], width=0.7)
    ax.axhline(0, color=BASE, linewidth=1)
    for yv in (-1.96, 1.96):
        ax.axhline(yv, color=INK2, linestyle=(0, (4, 3)), linewidth=1.5)
    ax.set_xticks(range(22))
    ax.set_xticklabels(letters, fontsize=8)
    ax.set_ylim(-4, 4)
    ax.set_ylabel("écart standardisé z")
    ax.set_title(f"Plage aléatoire (A → V 8214 7230) : {_fr(len(r), ',d')} codes", fontsize=10)
    t = _read("codes_tests.csv")
    sub = ""
    if t is not None:
        nb = int(t[t.test.str.startswith("nist")].note.str.extract(r"(\d+)")[0].iloc[0])
        nb_s = f"{nb:,}".replace(",", "\u202f")
        sub = (f" Droite : écart de chaque lettre dans la plage aléatoire. {len(t)} tests au total (lettres, chiffres, "
               f"clés de contrôle, modulos, NIST sur {nb_s} bits) : plus petite p corrigée (Holm) = "
               f"{_fr(t.p_holm.min(), '.2f')}.")
    return _finish(fig, "fig08_codes.png", "Codes gagnants : un compteur séquentiel visible, une plage aléatoire uniforme",
                   "Gauche : les codes tirés dans la plage séquentielle croissent avec la date (attribution par "
                   "compteur, conforme au règlement)." + sub)


# ====================================================================== 9. Joker
def fig_joker():
    js = _read("joker_summary.json")
    jt = _read("joker_tests.csv")
    if js is None:
        return None
    jk = pd.read_csv(PROCESSED / "joker.csv", dtype={"joker": str})
    jk = jk.sort_values("date").reset_index(drop=True)
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.9), gridspec_kw=dict(width_ratios=[1.5, 1]))
    ax = axes[0]
    sc = js["scan_jokerplus"]
    plus = jk[jk.joker_kind == "joker+"].reset_index(drop=True)
    dts = pd.to_datetime(plus.date.iloc[sc["courbe_t"]].to_numpy())
    ax.plot(dts, sc["courbe_chi2"], color=CAT[0], linewidth=1.8, label="χ² avant/après la date")
    q95 = sc["null_q95"]
    ax.axhline(q95, color=INK2, linestyle=(0, (4, 3)), linewidth=1.5)
    lo = ax.get_ylim()[0]
    ax.set_ylim(lo, lo + (max(q95, float(np.max(sc["courbe_chi2"]))) - lo) / 0.86)
    ax.text(dts[-1], q95 - 0.6, "seuil 95 % (permutations) ", fontsize=8, color=INK2, va="top", ha="right",
            bbox=dict(facecolor=SURF, edgecolor="none", pad=0.8))
    events = [("2010-09-12", "jeu autonome", "center"), ("2020-04-20", "électronique ?", "center"),
              ("2026-03-30", "Numéro 7", "right")]
    for d, t, ha in events:
        ax.axvline(pd.Timestamp(d), color=CAT[1], linewidth=1.5, linestyle=(0, (1, 2)))
        ax.text(pd.Timestamp(d), 0.975, t, transform=ax.get_xaxis_transform(), fontsize=8, color=INK,
                va="top", ha=ha, bbox=dict(facecolor="white", edgecolor="none", pad=1.0))
    ax.set_ylabel("χ² d'homogénéité (63 ddl)")
    ax.set_title(f"Rupture dans le Joker+ ? Maximum au {_frdate(sc['date'])}, "
                 f"p = {_fr(sc['p_permutation'], '.3f')}", fontsize=9.5)
    ax = axes[1]
    from .codes import distinct_digits_pmf
    pmf = distinct_digits_pmf()
    D = np.array([[int(ch) for ch in s] for s in jk.joker.str.zfill(7)])
    nd = np.array([len(set(r)) for r in D])
    obs = np.bincount(nd, minlength=8)[1:] / len(nd)
    xs = np.arange(1, 8)
    ax.bar(xs - 0.2, obs * 100, width=0.38, color=CAT[0], label=f"observé ({_fr(len(nd), ',d')} numéros)")
    ax.bar(xs + 0.2, pmf[1:] * 100, width=0.38, color=CAT[1], label="7 chiffres indépendants (théorie)")
    ax.set_xticks(xs)
    ax.set_xlabel("nombre de chiffres distincts dans le numéro")
    ax.set_ylabel("% des tirages")
    ax.set_ylim(0, 58)
    ax.legend(fontsize=8, loc="upper left")
    p_nd = float(jt[(jt.periode == "J0_tous_1999_2026") & (jt.test == "chiffres_distincts")].p.iloc[0]) if jt is not None else np.nan
    ax.set_title(f"Chiffres distincts par numéro (p = {_fr(p_nd, '.2f')})", fontsize=9.5)
    return _finish(fig, "fig09_joker.png", "Joker et Joker+ : ni rupture détectable, ni structure entre chiffres",
                   "Gauche : pour chaque date candidate, χ² comparant la loi (position, chiffre) avant et après ; seuil "
                   "obtenu en permutant l'ordre des tirages. Droite : la distribution observée suit celle de 7 chiffres "
                   "tirés indépendamment (une urne unique sans remise donnerait toujours 7 chiffres distincts).")


# ====================================================================== 10. graines
def fig_graines():
    d = _read("seeds_deterministic.csv")
    j = _read("seeds_joker.csv")
    w = _read("seeds_window.csv")
    if d is None:
        return None
    frames = [d.assign(serie=d.flux.map({"B_5x49_T1": "Loto 5/49 (2008-2026)", "A_6x49_T1": "Loto 6/49 (1976-2008)"}))]
    if j is not None:
        frames.append(j.assign(serie="Joker+ (2020-2026)"))
    a = pd.concat(frames, ignore_index=True)
    series = list(dict.fromkeys(a.serie))
    libs = list(dict.fromkeys(a.bibliotheque))
    fig, ax = plt.subplots(figsize=(12, 5))
    for i, s in enumerate(series):
        g = a[a.serie == s]
        x = np.array([libs.index(lb) for lb in g.bibliotheque]) + (i - 1) * 0.22
        ax.scatter(x, g.z, s=34, color=CAT[i], edgecolor=SURF, linewidth=0.8, label=s, zorder=3)
    zc = stats.norm.ppf(1 - 0.025 / len(a))
    for yv in (-zc, zc):
        ax.axhline(yv, color=INK2, linestyle=(0, (4, 3)), linewidth=1.5)
    ax.text(len(libs) - 0.5, zc, f" seuil corrigé ({len(a)} hypothèses)", fontsize=8, color=INK2, va="bottom", ha="right")
    ax.axhline(0, color=BASE, linewidth=1)
    ax.set_xticks(range(len(libs)))
    ax.set_xticklabels(libs, fontsize=9, color=INK)
    ax.set_ylabel("z du recouvrement prédiction / tirage")
    ax.set_ylim(-5, 5)
    ax.grid(axis="x", visible=False)
    ax.legend(loc="lower left", fontsize=8.5, ncol=3)
    sub = ("Chaque point teste une bibliothèque et une convention de graine (date, horodatage, identifiant FDJ, rang) : "
           "le tirage prédit recoupe-t-il le tirage publié plus que le hasard ?")
    if w is not None and len(w):
        parts = [f"{r.bibliotheque} : {int(r.reproductions_exactes)} reproductions exactes pour "
                 f"{_fr(r.attendu_poisson, '.1f')} attendues" for r in w.itertuples()]
        sub += " Fenêtre horaire autour de 20 h 30 : " + " ; ".join(parts) + " (coïncidences attendues)."
    return _finish(fig, "fig10_graines.png", "Aucune convention de graine naïve ne reproduit les tirages", sub)


# ====================================================================== 11. biais minimal détectable
def fig_borne():
    from .power import bias_detection_bound
    b = _read("bias_detection_bound.csv")
    ns = np.unique(np.round(np.logspace(2, 4.3, 40)).astype(int))
    fig, ax = plt.subplots(figsize=(10, 4.8))
    for i, k in enumerate((5, 6)):
        r = [bias_detection_bound(int(n), k, alpha=0.05, power=0.8)[0] * 100 for n in ns]
        ax.plot(ns, r, color=CAT[i], linewidth=2, label=f"{k} numéros par tirage")
    if b is not None:
        bb = b[b.puissance == 0.8].sort_values("n")
        readable = {"B_5x49_T1": "Loto 5/49 2008-2026", "A_6x49_tous": "Loto 6/49 1976-2008 (1er + 2e)",
                    "N_5premiers_1976_2026": "5 premiers numéros 1976-2026",
                    "P_R7_T1": "Loto depuis nov. 2019 (principal)"}
        # étiquettes en escalier au-dessus des courbes (position en coordonnées de données)
        place = {"P_R7_T1": (1250, 13.0, "left"), "B_5x49_T1": (3100, 10.0, "left"),
                 "A_6x49_tous": (5300, 7.0, "left"), "N_5premiers_1976_2026": (20000, 4.3, "right")}
        for j, rr in enumerate(bb.itertuples()):
            y = rr.ecart_relatif_rms * 100
            ax.scatter(rr.n, y, s=40, color=CAT[0 if rr.k == 5 else 1], edgecolor=INK, linewidth=0.8, zorder=4)
            tx, ty, ha = place.get(rr.dataset, (rr.n * 1.1, y + 3 + 3 * j, "left"))
            ax.annotate(f"{readable.get(rr.dataset, rr.dataset)}\n{_fr(y, '.1f')} % (n = {_fr(int(rr.n), ',d')})",
                        (rr.n, y), xytext=(tx, ty), textcoords="data", fontsize=7.5, color=INK, ha=ha, va="bottom",
                        arrowprops=dict(arrowstyle="-", color=INK2, linewidth=0.8, shrinkA=2, shrinkB=4))
    ax.set_xscale("log")
    ax.set_xlabel("nombre de tirages (échelle log)")
    ax.set_ylabel("écart relatif RMS détectable (%)")
    ax.legend(fontsize=8.5)
    return _finish(fig, "fig11_biais_detectable.png", "Taille du plus petit biais de fréquence détectable",
                   "Écart relatif quadratique moyen des probabilités de sortie que le χ² global détecte avec 80 % de "
                   "chances au risque de 5 % (calcul analytique, loi du χ² non centrée).")


ALL = [fig_chronologie, fig_frequences, fig_heatmap, fig_qq, fig_puissance, fig_annuel, fig_periodes, fig_codes,
       fig_joker, fig_graines, fig_borne]


def make_all() -> list[str]:
    _style()
    out = []
    for f in ALL:
        try:
            name = f()
            if name:
                out.append(name)
                print(f"figure : {name}")
        except Exception as exc:  # une figure manquante ne doit pas bloquer le rapport
            print(f"figure {f.__name__} non produite : {exc!r}")
    return out
