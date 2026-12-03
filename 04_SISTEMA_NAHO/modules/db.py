"""Persistencia en SQLite (sin dependencias externas)."""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

from .settings import DB_PATH


def _adapt(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for c in out.columns:
        if pd.api.types.is_datetime64_any_dtype(out[c]):
            out[c] = out[c].astype(str)
        elif str(out[c].dtype) == "boolean":
            out[c] = out[c].astype(int)
    return out


def guardar_tablas(tablas: dict[str, pd.DataFrame], path=DB_PATH) -> str:
    """Escribe un diccionario de DataFrames como tablas SQLite."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    try:
        for nombre, df in tablas.items():
            if df is None or not isinstance(df, pd.DataFrame):
                continue
            _adapt(df).to_sql(nombre, con, if_exists="replace", index=False)
        con.commit()
    finally:
        con.close()
    return str(path)


def leer_tabla(nombre: str, path=DB_PATH) -> pd.DataFrame:
    con = sqlite3.connect(path)
    try:
        return pd.read_sql(f'SELECT * FROM "{nombre}"', con)
    finally:
        con.close()


def listar_tablas(path=DB_PATH) -> list[str]:
    if not Path(path).exists():
        return []
    con = sqlite3.connect(path)
    try:
        cur = con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
        return [r[0] for r in cur.fetchall()]
    finally:
        con.close()


def registrar_auditoria(evento: dict, path=DB_PATH) -> None:
    """Agrega un evento a la tabla de auditoria (append)."""
    con = sqlite3.connect(path)
    try:
        pd.DataFrame([evento]).to_sql("auditoria", con, if_exists="append", index=False)
    finally:
        con.close()
