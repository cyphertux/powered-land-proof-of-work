"""Contrôles d'intégrité de la base consolidée.

Chaque contrôle renvoie un statut (OK / ATTENTION / ERREUR), un effectif et un
détail lisible. Les anomalies individuelles sont ajoutées au journal `issues`.
"""
from __future__ import annotations

from math import factorial

import numpy as np
import pandas as pd
from scipy import stats

from .config import REGIMES, WEEKDAYS


def _check(rows: list, name: str, status: str, count: int, detail: str) -> None:
    rows.append(dict(check=name, status=status, count=int(count), detail=detail))


def _parse_combination(s: str) -> tuple[list[int], int | None]:
    chance = None
    if "+" in s:
        s, c = s.split("+")
        chance = int(c)
    return sorted(int(x) for x in s.split("-")), chance


def expected_dates(regime, start: str, end: str) -> pd.DatetimeIndex:
    days = pd.date_range(start, end, freq="D")
    wanted = {WEEKDAYS[d] for d in regime.schedule}
    return days[days.weekday.isin(list(wanted))]


def run_checks(draws: pd.DataFrame, issues: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    rows: list[dict] = []
    new_issues: list[dict] = []
    facts: dict = {}

    def issue(sev, cat, uid, detail, src=None, line=None):
        new_issues.append(dict(severity=sev, category=cat, source_file=src, source_line=line,
                               draw_uid=uid, detail=detail))

    # 1. unicité des clés (date, tirage)
    dup = draws[draws.duplicated("draw_uid", keep=False)]
    _check(rows, "unicite_date_tirage", "OK" if dup.empty else "ERREUR", len(dup),
           "chaque couple (date, n° de tirage) est unique" if dup.empty else "doublons de clé")
    for _, r in dup.iterrows():
        issue("error", "doublon", r.draw_uid, "clé (date, tirage) dupliquée", r.source_file, r.source_line)

    # 2. lignes strictement identiques (hors numéro de ligne)
    cols = [c for c in draws.columns if c not in ("seq", "source_line")]
    dup_rows = draws[draws.duplicated(cols, keep=False)]
    _check(rows, "lignes_identiques", "OK" if dup_rows.empty else "ERREUR", len(dup_rows),
           "aucune ligne dupliquée")

    # 3. valeurs : bornes, doublons intra-tirage, complémentaire, Chance
    bad = 0
    for _, r in draws.iterrows():
        b = [int(r[f"b{i}"]) for i in range(1, int(r.k) + 1)]
        problems = []
        if any(x < 1 or x > 49 for x in b):
            problems.append("boule hors 1..49")
        if len(set(b)) != len(b):
            problems.append("boule répétée dans le tirage")
        if pd.notna(r.comp):
            if not 1 <= int(r.comp) <= 49 or int(r.comp) in b:
                problems.append("complémentaire invalide")
        if pd.notna(r.chance) and not 1 <= int(r.chance) <= 10:
            problems.append("numéro Chance hors 1..10")
        comb, ch = _parse_combination(r.combination_raw)
        if comb != sorted(b):
            problems.append(f"combinaison publiée {r.combination_raw} != boules triées")
        if ch is not None and (pd.isna(r.chance) or ch != int(r.chance)):
            problems.append("Chance de la combinaison publiée incohérent")
        if problems:
            bad += 1
            issue("error", "valeur_invalide", r.draw_uid, "; ".join(problems), r.source_file, r.source_line)
    _check(rows, "valeurs_et_combinaisons", "OK" if bad == 0 else "ERREUR", bad,
           "bornes, unicité intra-tirage, complémentaire, Chance, cohérence avec la combinaison triée publiée")

    # 4. cohérence jour / date (relevée à l'import)
    n_day = int((issues.category == "jour_incoherent").sum()) if len(issues) else 0
    _check(rows, "jour_de_tirage", "OK" if n_day == 0 else "ERREUR", n_day,
           "libellé du jour cohérent avec la date dans tous les fichiers")

    # 5. couverture calendaire par régime (tirage principal)
    t1 = draws[draws.tirage == 1]
    last_date = draws.date.max()
    missing_all, extra_all = [], []
    for reg in REGIMES:
        end = min(reg.end, last_date)
        obs = pd.DatetimeIndex(pd.to_datetime(t1[t1.regime == reg.code].date))
        if len(obs) == 0:
            continue
        exp = expected_dates(reg, reg.start, end)
        if reg.code == "R1":
            # hebdomadaire : un tirage par semaine ISO (mercredi, parfois jeudi/vendredi)
            weeks_obs = set(zip(obs.isocalendar().year, obs.isocalendar().week))
            weeks_exp = set(zip(exp.isocalendar().year, exp.isocalendar().week))
            miss = sorted(weeks_exp - weeks_obs)
            subst = int((obs.weekday != 2).sum())
            facts["R1_substitutions"] = subst
            facts["R1_missing_weeks"] = [f"{y}-S{w:02d}" for y, w in miss]
            for y, w in miss:
                missing_all.append((reg.code, f"semaine {y}-S{w:02d}"))
            continue
        exp_set, obs_set = set(exp), set(obs)
        miss = sorted(exp_set - obs_set)
        extra = sorted(obs_set - exp_set)
        for m in miss:
            # substitution : un tirage hors calendrier dans la même semaine ?
            wk = [o for o in extra if o.isocalendar()[:2] == m.isocalendar()[:2]]
            missing_all.append((reg.code, m.strftime("%Y-%m-%d") + (" (remplacé le " + wk[0].strftime("%Y-%m-%d") + ")" if wk else "")))
        for e in extra:
            extra_all.append((reg.code, e.strftime("%Y-%m-%d")))
    facts["missing_draw_dates"] = missing_all
    facts["extra_draw_dates"] = extra_all
    st = "OK" if not missing_all else "ATTENTION"
    _check(rows, "couverture_calendaire", st, len(missing_all),
           "dates de tirage attendues absentes : " + (", ".join(f"{c}:{d}" for c, d in missing_all[:40]) or "aucune"))
    _check(rows, "tirages_hors_calendrier", "OK" if not extra_all else "ATTENTION", len(extra_all),
           "tirages à une date hors calendrier habituel : " + (", ".join(f"{c}:{d}" for c, d in extra_all[:40]) or "aucun"))
    for code, d in missing_all:
        issue("warning", "tirage_manquant", None, f"{code} : tirage attendu absent {d}")

    # 6. complétude du 2e tirage (1990-2008) et du 2nd tirage (2019-)
    for reg_code, kind in (("R3", "second_1990"), ("R7", "second_2019")):
        days_t1 = set(draws[(draws.regime == reg_code) & (draws.tirage == 1)].date)
        days_t2 = set(draws[(draws.regime == reg_code) & (draws.draw_kind == kind)].date)
        diff = sorted(days_t1 ^ days_t2)
        _check(rows, f"completude_{kind}", "OK" if not diff else "ATTENTION", len(diff),
               f"{len(days_t2)} jours avec 2e tirage sur {len(days_t1)} jours de tirage du régime {reg_code}"
               + (f" ; écarts : {diff[:10]}" if diff else ""))

    # 7. continuité aux frontières entre fichiers
    order = list(dict.fromkeys(draws.sort_values("seq").source_file))
    bounds = []
    for a, b in zip(order[:-1], order[1:]):
        last_a = draws[draws.source_file == a].date.max()
        first_b = draws[draws.source_file == b].date.min()
        reg = [r for r in REGIMES if r.start <= first_b <= r.end][0]
        exp = expected_dates(reg, (pd.Timestamp(last_a) + pd.Timedelta(days=1)).strftime("%Y-%m-%d"),
                             (pd.Timestamp(first_b) - pd.Timedelta(days=1)).strftime("%Y-%m-%d"))
        gap = [x.strftime("%Y-%m-%d") for x in exp]
        bounds.append(dict(file_a=a, last_a=last_a, file_b=b, first_b=first_b, expected_between=gap))
    facts["file_boundaries"] = bounds
    gaps = [g for bnd in bounds for g in bnd["expected_between"]]
    _check(rows, "frontieres_fichiers", "OK" if not gaps else "ATTENTION", len(gaps),
           "; ".join(f"{bd['file_a']} ({bd['last_a']}) -> {bd['file_b']} ({bd['first_b']})"
                     + (f" : date(s) attendue(s) absente(s) {bd['expected_between']}" if bd["expected_between"] else " : continu")
                     for bd in bounds))

    # 8. numérotation FDJ
    num_issues = []
    p = draws[draws.tirage == 1].copy()
    mism = p[p.fdj_year != pd.to_datetime(p.date).dt.year]
    for _, r in mism.iterrows():
        num_issues.append(f"{r.draw_uid}: année d'identifiant {r.fdj_year}")
    newer = p[p.regime.isin(["R4", "R5", "R6", "R7"])]
    for y, g in newer.groupby("fdj_year"):
        nums = g.sort_values("date").fdj_number.to_numpy()
        d = np.diff(nums)
        for i in np.nonzero(d != 1)[0]:
            num_issues.append(f"{y}: saut de numérotation {nums[i]} -> {nums[i + 1]} "
                              f"({g.sort_values('date').date.iloc[i]} -> {g.sort_values('date').date.iloc[i + 1]})")
    facts["numbering_issues"] = num_issues
    _check(rows, "numerotation_fdj", "OK" if not num_issues else "ATTENTION", len(num_issues),
           "; ".join(num_issues[:20]) if num_issues else "numérotation continue")

    # 9. l'ordre publié est-il l'ordre de sortie ? (proportion de tirages déjà triés)
    order_rows = []
    for (kind, k), g in draws.groupby(["draw_kind", "k"]):
        B = g[[f"b{i}" for i in range(1, k + 1)]].to_numpy(dtype=int)
        n_sorted = int((np.diff(B, axis=1) > 0).all(axis=1).sum())
        expct = len(g) / factorial(k)
        pval = stats.poisson.sf(n_sorted - 1, expct) if n_sorted > expct else stats.poisson.cdf(n_sorted, expct)
        order_rows.append(dict(draw_kind=kind, k=k, n=len(g), n_sorted=n_sorted,
                               expected_if_draw_order=round(expct, 2), p_one_sided=float(pval)))
    facts["order_check"] = order_rows
    det = "; ".join(f"{o['draw_kind']}: {o['n_sorted']}/{o['n']} tirages publiés triés "
                    f"(attendu {o['expected_if_draw_order']} si ordre de sortie)" for o in order_rows)
    _check(rows, "ordre_de_sortie", "OK", 0, det)

    checks = pd.DataFrame(rows)
    all_issues = pd.concat([issues, pd.DataFrame(new_issues)], ignore_index=True)
    return checks, all_issues, facts
