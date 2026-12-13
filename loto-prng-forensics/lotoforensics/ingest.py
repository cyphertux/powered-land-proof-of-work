"""Import et normalisation des archives officielles FDJ du Loto.

Produit un schéma unifié :
  * draws         : un enregistrement par tirage (le 1er et le 2e tirage d'un même
                    jour sont deux enregistrements distincts) ;
  * winning_codes : codes gagnants (depuis mars 2017), un enregistrement par code ;
  * joker         : numéro Joker / Joker+ (un par jour de tirage) ;
  * prizes        : rangs de gains (métadonnées, format long) ;
  * issues        : anomalies de format relevées pendant l'import.

Principe : aucune valeur n'est corrigée silencieusement. Toute normalisation
(identifiant tronqué, format décimal, valeur indisponible...) est consignée dans
`issues` avec le fichier et la ligne d'origine.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .config import FR_DAY_LABELS, RAW, SOURCES, regime_of

CODE_RE = re.compile(r"^([A-Z]) (\d{4}) (\d{4})$")


@dataclass
class IngestResult:
    draws: pd.DataFrame
    winning_codes: pd.DataFrame
    joker: pd.DataFrame
    prizes: pd.DataFrame
    issues: pd.DataFrame
    sources: pd.DataFrame
    raw_rows: dict[str, int] = field(default_factory=dict)


class _Issues:
    def __init__(self) -> None:
        self.rows: list[dict] = []

    def add(self, severity: str, category: str, source: str, line: int | None,
            draw_uid: str | None, detail: str) -> None:
        self.rows.append(dict(severity=severity, category=category, source_file=source,
                              source_line=line, draw_uid=draw_uid, detail=detail))

    def frame(self) -> pd.DataFrame:
        cols = ["severity", "category", "source_file", "source_line", "draw_uid", "detail"]
        return pd.DataFrame(self.rows, columns=cols)


def _sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _read(name: str) -> pd.DataFrame:
    df = pd.read_csv(RAW / name, sep=";", dtype=str, keep_default_na=False)
    df = df.loc[:, [c for c in df.columns if c and not c.startswith("Unnamed")]]
    df = df.apply(lambda s: s.str.strip())
    df["_line"] = np.arange(2, len(df) + 2)   # numéro de ligne dans le fichier (en-tête = 1)
    return df


def _num(value: str) -> float | None:
    """Nombre au format FDJ ('1234,5', '20000,00', '') -> float ou None."""
    v = value.replace(" ", "").replace(" ", "")
    if v == "":
        return None
    return float(v.replace(",", "."))


def _parse_fdj_id(raw: str, source: str, line: int, issues: _Issues, uid: str) -> tuple[int, int]:
    """Décode annee_numero_de_tirage selon les formats successifs observés."""
    if len(raw) == 7:                       # AAAANNN (1976-2019)
        return int(raw[:4]), int(raw[4:])
    if len(raw) == 8:                       # AAAADNNN, D = dernier chiffre de l'année (nov. 2019 - juil. 2022)
        if raw[4] != raw[3]:
            issues.add("info", "format_identifiant", source, line, uid,
                       f"identifiant 8 caractères {raw} : 5e caractère != dernier chiffre de l'année")
        return int(raw[:4]), int(raw[5:])
    if len(raw) == 5:                       # AANNN (depuis juillet 2022)
        return 2000 + int(raw[:2]), int(raw[2:])
    if len(raw) == 4:                       # ANNN : 1er chiffre perdu dans le fichier officiel
        issues.add("warning", "identifiant_tronque", source, line, uid,
                   f"identifiant '{raw}' tronqué (4 caractères) ; interprété comme '2{raw}'")
        return 2020 + int(raw[0]), int(raw[1:])
    raise ValueError(f"Identifiant de tirage inattendu : {raw!r} ({source}:{line})")


def _parse_codes(cell: str, source: str, line: int, uid: str, issues: _Issues) -> list[str]:
    out = []
    for i, tok in enumerate(t.strip() for t in cell.split(",")):
        if not tok:
            continue
        tok = re.sub(r"\s+", " ", tok)
        if not CODE_RE.match(tok):
            issues.add("warning", "code_gagnant_invalide", source, line, uid, f"code non conforme : {tok!r}")
            continue
        out.append(tok)
    return out


def _balls(row: pd.Series, cols: list[str]) -> list[int]:
    return [int(row[c]) for c in cols]


def check_raw_files() -> None:
    """Arrête proprement si une archive FDJ manque (elles ne sont pas redistribuées avec le code)."""
    missing = [name for name in SOURCES if not (RAW / name).exists()]
    if missing:
        raise SystemExit(
            "Archives FDJ absentes de " + str(RAW) + " : " + ", ".join(missing) + ".\n"
            "Téléchargez l'historique des résultats du Loto sur fdj.fr (cinq fichiers CSV), placez-les dans "
            "data/raw/ puis vérifiez-les avec « sha256sum -c SHA256SUMS » (voir README).")


def load_all() -> IngestResult:
    check_raw_files()
    issues = _Issues()
    draws: list[dict] = []
    codes: list[dict] = []
    jokers: list[dict] = []
    prizes: list[dict] = []
    sources: list[dict] = []
    raw_rows: dict[str, int] = {}

    for name, spec in SOURCES.items():
        df = _read(name)
        raw_rows[name] = len(df)
        sources.append(dict(source_file=name, archive=spec.archive, formula=spec.formula,
                            description=spec.description, rows=len(df), sha256=_sha256(RAW / name)))
        is_old = spec.formula == "6/49+C"
        for _, row in df.iterrows():
            line = int(row["_line"])
            date = pd.to_datetime(row["date_de_tirage"], format=spec.date_format)
            date_iso = date.strftime("%Y-%m-%d")
            tirage = int(row["1er_ou_2eme_tirage"]) if is_old else 1
            uid = f"{date_iso}_T{tirage}"
            reg = regime_of(date_iso)
            fdj_year, fdj_number = _parse_fdj_id(row["annee_numero_de_tirage"], name, line, issues, uid)

            day_raw = row["jour_de_tirage"]
            wd_label = FR_DAY_LABELS.get(day_raw.upper())
            if wd_label is None:
                issues.add("warning", "jour_inconnu", name, line, uid, f"libellé de jour inconnu {day_raw!r}")
            elif wd_label != date.weekday():
                issues.add("error", "jour_incoherent", name, line, uid,
                           f"jour {day_raw} incohérent avec la date {date_iso} (jour ISO {date.weekday()})")

            forc = row.get("date_de_forclusion", "")
            forc_iso = None
            if forc:
                forc_iso = pd.to_datetime(forc, format=spec.date_format).strftime("%Y-%m-%d")

            k = 6 if is_old else 5
            b = _balls(row, [f"boule_{i}" for i in range(1, k + 1)])
            rec = dict(
                draw_uid=uid, source_file=name, source_line=line,
                fdj_id_raw=row["annee_numero_de_tirage"], fdj_year=fdj_year, fdj_number=fdj_number,
                fdj_id_norm=f"{fdj_year}-{fdj_number:03d}",
                date=date_iso, weekday=int(date.weekday()), weekday_label_raw=day_raw,
                regime=reg.code, formula=spec.formula if tirage == 1 or is_old else "5/49",
                tirage=tirage,
                draw_kind="principal" if tirage == 1 else "second_1990",
                k=k, order_available=True,
                **{f"b{i + 1}": (b[i] if i < k else pd.NA) for i in range(6)},
                comp=int(row["boule_complementaire"]) if is_old else pd.NA,
                chance=int(row["numero_chance"]) if not is_old else pd.NA,
                combination_raw=row["combinaison_gagnante_en_ordre_croissant"],
                currency=row["devise"], date_forclusion=forc_iso,
                promotion=pd.NA,
            )
            # --- Joker / Joker+ (un par jour de tirage). Dans loto.csv, le Joker 1999-2006
            # n'est renseigné que sur la ligne du 2e tirage, le Joker+ 2006-2008 sur les deux :
            # on collecte toutes les lignes puis on déduplique par date (voir plus bas).
            jk_col = None
            for c in ("numero_joker", "numero_jokerplus", "numero_7"):
                if c in row.index and row[c] != "":
                    jk_col = c
                    break
            if jk_col is not None:
                val = row[jk_col].replace(" ", "")
                if re.fullmatch(r"\d{7}", val):
                    jokers.append(dict(date=date_iso, draw_uid=f"{date_iso}_T1", joker=val,
                                       joker_kind="joker" if jk_col == "numero_joker" else "joker+",
                                       source_column=jk_col, source_file=name, source_line=line,
                                       _tirage=tirage))
                else:
                    issues.add("warning", "joker_indisponible", name, line, uid,
                               f"valeur Joker non numérique : {row[jk_col]!r}")
            draws.append(rec)

            # --- rangs de gains (format long)
            for c in row.index:
                m = re.fullmatch(r"nombre_de_gagnant_au_rang(\d+)", c)
                if m:
                    r = int(m.group(1))
                    prizes.append(dict(draw_uid=uid, rank=f"rang{r}", n_winners=_num(row[c]),
                                       payout=_num(row.get(f"rapport_du_rang{r}", "")),
                                       currency=row["devise"]))
            # --- codes gagnants
            if "codes_gagnants" in row.index and row["codes_gagnants"]:
                cl = _parse_codes(row["codes_gagnants"], name, line, uid, issues)
                declared = int(row["nombre_de_codes_gagnants"])
                if declared != len(cl):
                    issues.add("warning", "codes_nombre", name, line, uid,
                               f"{len(cl)} codes lus pour {declared} déclarés")
                if len(set(cl)) != len(cl):
                    issues.add("warning", "codes_doublon", name, line, uid, "code répété dans un même tirage")
                for j, code in enumerate(cl, start=1):
                    m = CODE_RE.match(code)
                    codes.append(dict(draw_uid=uid, date=date_iso, code_index=j, code=code,
                                      letter=m.group(1), digits=m.group(2) + m.group(3),
                                      value=int(m.group(2) + m.group(3)),
                                      payout=_num(row["rapport_codes_gagnants"])))
            # --- 2nd tirage (depuis novembre 2019)
            if "boule_1_second_tirage" in row.index and row["boule_1_second_tirage"]:
                uid2 = f"{date_iso}_T2"
                b2 = _balls(row, [f"boule_{i}_second_tirage" for i in range(1, 6)])
                rec2 = dict(rec)
                rec2.update(
                    draw_uid=uid2, tirage=2, draw_kind="second_2019", formula="5/49",
                    order_available=False,
                    **{f"b{i + 1}": (b2[i] if i < 5 else pd.NA) for i in range(6)},
                    comp=pd.NA, chance=pd.NA,
                    combination_raw=row["combinaison_gagnant_second_tirage_en_ordre_croissant"],
                    promotion=int(row["promotion_second_tirage"]) if row["promotion_second_tirage"] else pd.NA,
                )
                draws.append(rec2)
                for c in row.index:
                    m = re.fullmatch(r"nombre_de_gagnant_au_rang_(\d+)_second_tirage", c)
                    if m:
                        r = int(m.group(1))
                        prizes.append(dict(draw_uid=uid2, rank=f"rang{r}", n_winners=_num(row[c]),
                                           payout=_num(row.get(f"rapport_du_rang{r}_second_tirage", "")),
                                           currency=row["devise"]))

    d = pd.DataFrame(draws)
    d = d.sort_values(["date", "tirage"], kind="mergesort").reset_index(drop=True)
    d.insert(1, "seq", np.arange(len(d)))
    for c in ["b1", "b2", "b3", "b4", "b5", "b6", "comp", "chance", "promotion"]:
        d[c] = d[c].astype("Int64")
    d["order_available"] = d["order_available"].astype(bool)
    jk = pd.DataFrame(jokers).sort_values(["date", "_tirage"], kind="mergesort")
    for date_iso, g in jk.groupby("date"):
        if g.joker.nunique() > 1:
            issues.add("error", "joker_incoherent", g.source_file.iloc[0], int(g.source_line.iloc[0]),
                       f"{date_iso}_T1", f"valeurs Joker différentes le même jour : {sorted(g.joker.unique())}")
    jk = jk.drop_duplicates("date", keep="first").drop(columns="_tirage")
    return IngestResult(
        draws=d,
        winning_codes=pd.DataFrame(codes).sort_values(["date", "code_index"]).reset_index(drop=True),
        joker=jk.reset_index(drop=True),
        prizes=pd.DataFrame(prizes),
        issues=issues.frame(),
        sources=pd.DataFrame(sources),
        raw_rows=raw_rows,
    )


def balls_matrix(draws: pd.DataFrame, k: int | None = None) -> np.ndarray:
    """Matrice (n, k) des boules dans l'ordre de sortie publié."""
    if k is None:
        k = int(draws["k"].iloc[0])
        if (draws["k"] != k).any():
            raise ValueError("Mélange de formules k=5 et k=6 : normaliser d'abord (premières boules).")
    return draws[[f"b{i}" for i in range(1, k + 1)]].to_numpy(dtype=np.int64)
