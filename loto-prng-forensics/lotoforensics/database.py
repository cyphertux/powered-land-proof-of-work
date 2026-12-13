"""Écriture de la base historique consolidée (SQLite + CSV)."""
from __future__ import annotations

import json
import sqlite3

import pandas as pd

from .config import PROCESSED, REGIMES

DB_NAME = "loto_fdj_consolide.sqlite"


def regimes_frame() -> pd.DataFrame:
    return pd.DataFrame([dict(code=r.code, label=r.label, start=r.start,
                              end=r.end if r.end < "2099" else None, k_main=r.k_main,
                              has_complementary=r.has_comp, has_chance=r.has_chance,
                              schedule=",".join(r.schedule), note=r.note) for r in REGIMES])


def write_database(res, checks: pd.DataFrame, issues: pd.DataFrame, facts: dict) -> dict:
    PROCESSED.mkdir(parents=True, exist_ok=True)
    tables = {
        "draws": res.draws,
        "winning_codes": res.winning_codes,
        "joker": res.joker,
        "prizes": res.prizes,
        "sources": res.sources,
        "regimes": regimes_frame(),
        "data_quality_checks": checks,
        "data_quality_issues": issues,
    }
    db = PROCESSED / DB_NAME
    if db.exists():
        db.unlink()
    with sqlite3.connect(db) as con:
        for name, df in tables.items():
            out = df.copy()
            for c in out.columns:
                if str(out[c].dtype) in ("Int64", "boolean"):
                    out[c] = out[c].astype(object).where(out[c].notna(), None)
            out.to_sql(name, con, index=False)
        con.execute("CREATE UNIQUE INDEX ix_draws_uid ON draws(draw_uid)")
        con.execute("CREATE INDEX ix_draws_date ON draws(date)")
        con.execute("CREATE INDEX ix_codes_uid ON winning_codes(draw_uid)")
        con.execute("""CREATE VIEW v_draws_main AS
                       SELECT draw_uid, seq, date, regime, formula, tirage, draw_kind,
                              b1, b2, b3, b4, b5, b6, comp, chance
                       FROM draws ORDER BY seq""")
    for name in ("draws", "winning_codes", "joker", "prizes", "data_quality_checks", "data_quality_issues"):
        tables[name].to_csv(PROCESSED / f"{name}.csv", index=False)
    regimes_frame().to_csv(PROCESSED / "regimes.csv", index=False)
    res.sources.to_csv(PROCESSED / "sources.csv", index=False)
    with open(PROCESSED / "data_quality_facts.json", "w", encoding="utf-8") as fh:
        json.dump(facts, fh, ensure_ascii=False, indent=1, default=str)
    return {k: len(v) for k, v in tables.items()}
