"""
Geografia y clasificacion de ruralidad.

La tabla de referencia `02_DATOS/diccionario_datos/ubigeo_puno.csv` contiene
los 110 distritos del departamento de Puno con atributos oficiales compilados
(INEI/RENIEC): provincia, capital distrital, superficie, densidad, altitud,
coordenadas, pobreza e IDH.

IMPORTANTE
----------
La clasificacion "Rural"/"Urbano" que aplica este modulo es un CRITERIO
OPERACIONAL del proyecto NAHO, no una clasificacion oficial. Se documenta en
la metodologia y puede sustituirse por la clasificacion oficial de ruralidad
del INEI (poblacion rural por distrito, Censo 2017) colocando la columna
`pct_poblacion_rural` en el archivo de referencia.
"""
from __future__ import annotations

import difflib
import re
from pathlib import Path

import pandas as pd

from .settings import F_UBIGEO, UMBRAL_DENSIDAD_RURAL
from .utils import norm_text

#: Prefijos institucionales que se eliminan del nombre de la entidad.
PREFIJOS = (
    "MUNICIPALIDAD PROVINCIAL DE ",
    "MUNICIPALIDAD DISTRITAL DE ",
    "MUNICIPALIDAD DISTRITAL ",
    "MUNICIPALIDAD PROVINCIAL ",
    "MUNICIPALIDAD DE ",
    "MUNICIPALIDAD ",
)

#: Alias para nombres con caracteres danados (mojibake) o variantes.
ALIASES = {
    "MAAZO": "MANAZO",          # MAÑAZO (ñ perdida)
    "MUANI": "MUNANI",          # MUÑANI
    "NUOA": "NUNOA",            # NUÑOA
    "SANTA ROSA MAZOCRUZ": "SANTA ROSA",
    "SAN MIGUEL PUNO": "SAN MIGUEL",
    "JOSE DOMINGO CHOQUEHUANCA": "JOSE DOMINGO CHOQUEHUANCA",
    "SAN PEDRO DE PUTINA PUNCO": "SAN PEDRO DE PUTINA PUNCO",
    "CAPASO": "CAPAZO",         # variante usada por SEACE
    "COAZA": "COASA",           # variante usada por SEACE
    "VILQUECHICO": "VILQUE CHICO",
}

_CACHE: pd.DataFrame | None = None


def cargar_ubigeo(path=None) -> pd.DataFrame:
    """Carga (con cache) la tabla de referencia de distritos de Puno."""
    global _CACHE
    if _CACHE is not None and path is None:
        return _CACHE
    p = Path(path or F_UBIGEO)
    if not p.exists():
        raise FileNotFoundError(
            f"No existe la tabla geografica {p}. Ejecute "
            "03_CODIGOS/recopilacion/construir_ubigeo.py")
    d = pd.read_csv(p, encoding="utf-8-sig", dtype={"ubigeo": str})
    d["_dist_key"] = d["distrito"].map(norm_text)
    d["_prov_key"] = d["provincia"].map(norm_text)
    if path is None:
        _CACHE = d
    return d


def limpiar_nombre_entidad(nombre: str) -> tuple[str, str]:
    """Devuelve (nombre_base_normalizado, pista_provincia)."""
    t = str(nombre or "").replace("\ufffd", "").replace("�", "")
    t = re.sub(r"\s+", " ", t).strip().upper()
    partes = re.split(r"\s+-\s+", t)
    base, pista = partes[0], (partes[-1] if len(partes) > 1 else "")
    for pre in PREFIJOS:
        if base.startswith(pre):
            base = base[len(pre):]
            break
    base = norm_text(base)
    base = ALIASES.get(base, base)
    return base, norm_text(pista)


def _mejor_coincidencia(base: str, pista: str, ubigeo: pd.DataFrame):
    """Busca el distrito correspondiente y devuelve su fila o None."""
    cand = ubigeo[ubigeo["_dist_key"] == base]
    if len(cand) == 1:
        return cand.iloc[0]
    if len(cand) > 1 and pista:
        cand2 = cand[cand["_prov_key"].str.contains(pista, na=False)]
        if len(cand2) >= 1:
            return cand2.iloc[0]
    if len(cand) > 1:
        return cand.iloc[0]

    # coincidencia difusa sobre los distritos de la provincia indicada
    pool = ubigeo
    if pista:
        sub = ubigeo[ubigeo["_prov_key"].str.contains(pista, na=False)]
        if len(sub):
            pool = sub
    choices = pool["_dist_key"].tolist()
    match = difflib.get_close_matches(base, choices, n=1, cutoff=0.84)
    if match:
        return pool[pool["_dist_key"] == match[0]].iloc[0]
    return None


def construir_cruce(entidades) -> pd.DataFrame:
    """Construye la tabla entidad -> distrito/provincia (auditable)."""
    u = cargar_ubigeo()
    rows = []
    for e in sorted(set(map(str, entidades))):
        base, pista = limpiar_nombre_entidad(e)
        fila = _mejor_coincidencia(base, pista, u)
        if fila is None:
            rows.append({"entidad": e, "base_normalizada": base, "pista": pista,
                         "distrito": "", "provincia": "", "ubigeo": "",
                         "clasificacion_rural": "No determinado",
                         "match": "sin coincidencia"})
            continue
        rows.append({
            "entidad": e, "base_normalizada": base, "pista": pista,
            "distrito": fila["distrito"], "provincia": fila["provincia"],
            "ubigeo": str(fila["ubigeo"]),
            "clasificacion_rural": fila["clasificacion_rural"],
            "latitud": fila.get("latitud"), "longitud": fila.get("longitud"),
            "densidad_2020": fila.get("densidad_2020"),
            "pct_pobreza_total": fila.get("pct_pobreza_total"),
            "idh_2019": fila.get("idh_2019"),
            "match": "exacto" if norm_text(fila["distrito"]) == base else "aproximado",
        })
    return pd.DataFrame(rows)


def anexar_geografia(df: pd.DataFrame) -> pd.DataFrame:
    """Aniade provincia, distrito y clasificacion de ruralidad al dataset."""
    if "entidad" not in df.columns:
        return df
    cruce = construir_cruce(df["entidad"].dropna().unique())
    cols = ["entidad", "provincia", "distrito", "ubigeo", "clasificacion_rural",
            "latitud", "longitud"]
    out = df.merge(cruce[cols], on="entidad", how="left")
    out["provincia"] = out["provincia"].fillna("")
    out["distrito"] = out["distrito"].fillna("")
    out["clasificacion_rural"] = out["clasificacion_rural"].fillna("No determinado")
    return out


def resumen_ruralidad(df: pd.DataFrame) -> pd.DataFrame:
    """Tabla resumen de municipalidades por provincia y clasificacion."""
    base = df.drop_duplicates("entidad")
    return (base.groupby(["provincia", "clasificacion_rural"])
            .agg(municipalidades=("entidad", "nunique"))
            .reset_index())


def criterio_ruralidad_texto() -> str:
    return (
        "Criterio operacional NAHO v1.0: una municipalidad distrital se clasifica "
        "como rural si NO es capital de provincia y, ademas, su distrito presenta "
        f"densidad poblacional menor a {UMBRAL_DENSIDAD_RURAL:g} hab/km2 o una "
        "poblacion estimada menor a 10 000 habitantes (INEI, estimaciones 2020). "
        "Es un criterio operacional reproducible, no una clasificacion oficial."
    )
