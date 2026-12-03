"""
Limpieza y preprocesamiento con trazabilidad completa.

Cada transformacion se registra en una bitacora (registro_transformaciones.csv)
que indica: paso, descripcion, registros afectados y parametros. Nunca se
sobrescriben los archivos de 02_DATOS/originales.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from . import geo
from .ingest import TEXT_COLUMNS
from .settings import (ANIO_MAX, ANIO_MIN, DEPARTAMENTO)
from .utils import norm_text, now_iso


# --------------------------------------------------------------------------
# Conversores
# --------------------------------------------------------------------------
def parse_fecha(s: pd.Series) -> pd.Series:
    """Convierte fechas en multiples formatos a datetime (NaT si no es valida)."""
    s = s.astype(str).str.strip()
    s = s.replace({"": None, "nan": None, "None": None, "NaT": None})
    out = pd.to_datetime(s, errors="coerce", dayfirst=True, format="mixed")
    # Respaldo para valores tipo Excel serial (p.ej. 44562)
    mask = out.isna() & s.str.fullmatch(r"\d{5}(\.0)?")
    if mask.any():
        out.loc[mask] = pd.to_datetime(
            pd.to_numeric(s[mask], errors="coerce"), unit="D", origin="1899-12-30")
    return out


def parse_monto(s: pd.Series) -> pd.Series:
    """Convierte montos con separadores de miles/decimales a float.

    Formatos soportados:
      1 234,56 / 1.234,56 / 1,234.56 / 1234.56 / S/ 1,234.56 / -1234
    """
    t = s.astype(str).str.strip()
    t = t.str.replace("\u00a0", "", regex=False).str.replace(" ", "", regex=False)
    # conservar solo digitos, separadores y signo
    t = t.str.replace(r"[^0-9,.\-]", "", regex=True)
    t = t.replace({"": None, "-": None, ".": None, ",": None})

    # Formato europeo: 1.234.567,89  (puntos de miles y coma decimal)
    euro = t.str.match(r"^-?\d{1,3}(\.\d{3})+(,\d+)?$", na=False)
    # Coma decimal sin puntos de miles: 1234,56
    coma_decimal = (~euro) & t.str.contains(r",\d{1,2}$", na=False) \
        & ~t.str.contains(r"\.\d{1,2}$", na=False)

    conv = t.copy()
    conv = conv.where(~euro,
                      conv.str.replace(".", "", regex=False)
                      .str.replace(",", ".", regex=False))
    conv = conv.where(~coma_decimal, conv.str.replace(",", ".", regex=False))
    # formato anglosajon: 1,234.56 -> quitar comas de miles
    conv = conv.where(euro | coma_decimal, conv.str.replace(",", "", regex=False))
    return pd.to_numeric(conv, errors="coerce")


def normalizar_ruc(valor: Any) -> str:
    """Normaliza RUC / codigo de consorcio a texto de digitos."""
    if valor is None:
        return ""
    t = re.sub(r"\D", "", str(valor))
    return t


def ruc_es_valido(ruc: str) -> bool:
    """Valida estructura de RUC peruano (11 digitos y prefijo 10/15/17/20)."""
    if not isinstance(ruc, str):
        return False
    if len(ruc) != 11 or not ruc.isdigit():
        return False
    return ruc[:2] in {"10", "15", "17", "20"}


def normalizar_entidad(nombre: str) -> str:
    """Normaliza el nombre de la municipalidad conservando legibilidad."""
    if not nombre:
        return ""
    t = str(nombre).replace("\ufffd", "").replace("�", "")
    t = re.sub(r"\s+", " ", t).strip()
    t = re.sub(r"\s*-\s*", " - ", t)
    return t.upper()


# --------------------------------------------------------------------------
# Bitacora
# --------------------------------------------------------------------------
class Bitacora:
    """Registro acumulativo de transformaciones."""

    def __init__(self):
        self.rows: list[dict] = []
        self._paso = 0

    def add(self, paso: str, descripcion: str, afectados: int = 0,
            antes: int | None = None, despues: int | None = None,
            parametros: dict | None = None) -> None:
        self._paso += 1
        self.rows.append({
            "n_paso": self._paso,
            "paso": paso,
            "descripcion": descripcion,
            "registros_afectados": int(afectados),
            "filas_antes": antes,
            "filas_despues": despues,
            "parametros": str(parametros or {}),
            "fecha_hora": now_iso(),
        })

    def to_frame(self) -> pd.DataFrame:
        return pd.DataFrame(self.rows)

    def save(self, path) -> None:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.to_frame().to_csv(path, index=False, encoding="utf-8-sig")


# --------------------------------------------------------------------------
# Limpieza principal
# --------------------------------------------------------------------------
def limpiar(df: pd.DataFrame, bitacora: Bitacora | None = None,
            departamento: str = DEPARTAMENTO) -> pd.DataFrame:
    """
    Aplica el pipeline de limpieza y devuelve el DataFrame canonico.

    Pasos
    -----
    1. Normalizacion de nombres de entidad y proveedor.
    2. Conversion de fechas y montos.
    3. Validacion de RUC.
    4. Filtro de departamento y anio de estudio.
    5. Eliminacion controlada de duplicados exactos.
    6. Marcado de registros con observaciones (no se eliminan).
    """
    b = bitacora or Bitacora()
    d = df.copy()
    n0 = len(d)
    b.add("inicio", "Registros recibidos de la ingesta", 0, n0, n0)

    # 1. Texto -------------------------------------------------------------
    for c in TEXT_COLUMNS:
        if c in d.columns:
            d[c] = d[c].astype(str).str.replace("\ufffd", "", regex=False)
            d[c] = d[c].str.replace("�", "", regex=False)
            d[c] = d[c].str.replace(r"\s+", " ", regex=True).str.strip()
        else:
            d[c] = ""
    d["entidad"] = d["entidad"].map(normalizar_entidad)
    d["proveedor"] = d["proveedor"].map(lambda x: re.sub(r"\s+", " ", str(x)).strip())
    b.add("normalizar_texto", "Se normalizaron espacios y caracteres invalidos en "
          "entidad, proveedor y descripciones", len(d))

    # 2. Fechas y montos ----------------------------------------------------
    for c in ["fecha_convocatoria", "fecha_buenapro", "fecha_consentimiento"]:
        d[c] = parse_fecha(d[c]) if c in d.columns else pd.NaT
    n_fechas = int(d["fecha_convocatoria"].isna().sum())
    b.add("convertir_fechas", "Fechas convertidas a tipo fecha; las no reconociadas "
          "quedan como NaT", n_fechas)

    for c in ["monto_adjudicado", "monto_referencial", "cantidad_adjudicada"]:
        d[c] = parse_monto(d[c]) if c in d.columns else np.nan
    if "n_item" in d.columns:
        d["n_item"] = pd.to_numeric(d["n_item"], errors="coerce").fillna(0).astype(int)
    else:
        d["n_item"] = 0
    b.add("convertir_montos", "Montos convertidos a numero decimal (S/)",
          int(d["monto_adjudicado"].isna().sum()))

    # 3. Identificadores ----------------------------------------------------
    d["ruc_proveedor"] = d["ruc_proveedor"].map(normalizar_ruc)
    d["entidad_ruc"] = d["entidad_ruc"].map(normalizar_ruc)
    d["codigo_entidad"] = d["codigo_entidad"].astype(str).str.replace(r"\.0$", "", regex=True)
    d["codigo_convocatoria"] = d["codigo_convocatoria"].astype(str).str.replace(r"\.0$", "", regex=True)
    d["ruc_valido"] = d["ruc_proveedor"].map(ruc_es_valido)
    d["es_consorcio"] = (d["tipo_proveedor"].str.upper().str.contains("CONSORCIO", na=False)
                         | (~d["ruc_valido"]))
    b.add("validar_ruc", "Se valido la estructura del RUC (11 digitos, prefijo 10/15/17/20). "
          "Los codigos de consorcio se marcan como no-RUC",
          int((~d["ruc_valido"]).sum()))

    # 4. Filtros de ambito --------------------------------------------------
    if "departamento" in d.columns:
        dep = d["departamento"].map(norm_text)
        mask_dep = dep.str.contains(norm_text(departamento), na=False)
        if mask_dep.sum() > 0:
            n_out = int((~mask_dep).sum())
            d = d[mask_dep].copy()
            b.add("filtrar_departamento", f"Solo registros de {departamento}",
                  n_out, n0, len(d))

    # anio: de la fecha de convocatoria; respaldo en columna 'anio'
    if "anio" in d.columns:
        anio_col = pd.to_numeric(d["anio"], errors="coerce")
    else:
        anio_col = pd.Series(np.nan, index=d.index)
    d["anio"] = d["fecha_convocatoria"].dt.year
    faltan = d["anio"].isna()
    d.loc[faltan, "anio"] = anio_col[faltan]
    d["anio"] = pd.to_numeric(d["anio"], errors="coerce").astype("Int64")

    n_antes = len(d)
    mask_anio = d["anio"].between(ANIO_MIN, ANIO_MAX) | d["anio"].isna()
    d = d[mask_anio].copy()
    b.add("filtrar_anio", f"Se conservan registros {ANIO_MIN}-{ANIO_MAX} (o sin anio)",
          int(n_antes - len(d)), n_antes, len(d))

    # 5. Duplicados ---------------------------------------------------------
    key_cols = ["codigo_entidad", "codigo_convocatoria", "n_item",
                "ruc_proveedor", "monto_adjudicado", "descripcion_item"]
    key_cols = [c for c in key_cols if c in d.columns]
    d["_dup_key"] = d[key_cols].astype(str).agg("|".join, axis=1)
    dup_mask = d.duplicated("_dup_key", keep="first")
    d["duplicado"] = dup_mask
    n_dup = int(dup_mask.sum())
    d = d[~dup_mask].copy()
    b.add("eliminar_duplicados", "Se eliminaron duplicados exactos segun clave "
          "(entidad, convocatoria, item, RUC, monto, descripcion)", n_dup,
          n_antes, len(d), {"clave": key_cols})
    d = d.drop(columns=["_dup_key"], errors="ignore")

    # 6. Observaciones ------------------------------------------------------
    obs = []
    for _, r in d.iterrows():
        motivos = []
        if pd.isna(r["monto_adjudicado"]):
            motivos.append("monto no numerico")
        elif r["monto_adjudicado"] <= 0:
            motivos.append("monto no positivo")
        if pd.isna(r["fecha_convocatoria"]):
            motivos.append("fecha de convocatoria invalida")
        if not r["ruc_valido"] and not r["es_consorcio"]:
            motivos.append("RUC con estructura invalida")
        if r["anio"] is None or pd.isna(r["anio"]):
            motivos.append("anio no determinable")
        if (pd.notna(r["monto_referencial"]) and pd.notna(r["monto_adjudicado"])
                and r["monto_referencial"] > 0
                and r["monto_adjudicado"] > r["monto_referencial"] * 1.0001):
            motivos.append("monto adjudicado mayor al referencial")
        obs.append("; ".join(motivos))
    d["observaciones"] = obs
    d["tiene_observacion"] = d["observaciones"].str.len() > 0
    b.add("marcar_observaciones", "Se marcaron registros con observaciones sin eliminarlos",
          int(d["tiene_observacion"].sum()))

    # 7. Campos derivados ---------------------------------------------------
    d["monto_valido"] = d["monto_adjudicado"].notna() & (d["monto_adjudicado"] > 0)
    d["mes"] = d["fecha_convocatoria"].dt.month.astype("Int64")
    d["anio_mes"] = d["fecha_convocatoria"].dt.strftime("%Y-%m")
    d["primer_digito"] = d["monto_adjudicado"].map(_primer_digito)
    d["dos_primeros_digitos"] = d["monto_adjudicado"].map(_dos_primeros)
    d["id_registro"] = [f"NAHO-{i+1:06d}" for i in range(len(d))]

    # 8. Geografia ----------------------------------------------------------
    d = geo.anexar_geografia(d)
    n_sin_geo = int((d["distrito"] == "").sum())
    b.add("anexar_geografia", "Se asigno provincia, distrito y clasificacion de "
          "ruralidad a partir del nombre de la entidad", n_sin_geo)

    # 9. Orden y tipos ------------------------------------------------------
    order = ["id_registro", "codigo_entidad", "entidad_ruc", "entidad", "tipo_entidad",
             "departamento", "provincia", "distrito", "clasificacion_rural",
             "codigo_convocatoria", "objeto_contractual", "tipo_proceso", "proceso",
             "descripcion_proceso", "n_item", "descripcion_item", "estado_item",
             "cantidad_adjudicada", "monto_referencial", "monto_adjudicado",
             "moneda", "unidad_medida", "ruc_proveedor", "proveedor", "tipo_proveedor",
             "es_consorcio", "ruc_valido", "fecha_convocatoria", "fecha_buenapro",
             "fecha_consentimiento", "anio", "mes", "anio_mes",
             "primer_digito", "dos_primeros_digitos", "monto_valido",
             "duplicado", "observaciones", "tiene_observacion"]
    for c in order:
        if c not in d.columns:
            d[c] = "" if c not in ("monto_referencial",) else np.nan
    extra = [c for c in d.columns if c not in order]
    d = d[order + extra].reset_index(drop=True)
    b.add("fin", "Dataset limpio generado", 0, n0, len(d))
    return d


def _primer_digito(v: Any) -> int | None:
    try:
        v = abs(float(v))
        if v < 1:
            return None
        return int(str(f"{v:.10f}").lstrip("0.").lstrip("0")[0])
    except Exception:
        return None


def _dos_primeros(val: Any) -> int | None:
    try:
        v = abs(float(val))
        if v < 10:
            return None
        s = f"{v:.10f}".split(".")[0].lstrip("0")
        return int(s[:2]) if len(s) >= 2 else None
    except Exception:
        return None


def guardar(df: pd.DataFrame, path) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, encoding="utf-8-sig")


def cargar_limpio(path) -> pd.DataFrame:
    """Carga el dataset limpio aplicando tipos correctos."""
    d = pd.read_csv(path, encoding="utf-8-sig", dtype={"ruc_proveedor": str,
                                                       "entidad_ruc": str,
                                                       "codigo_entidad": str,
                                                       "codigo_convocatoria": str})
    for c in ["fecha_convocatoria", "fecha_buenapro", "fecha_consentimiento"]:
        if c in d.columns:
            d[c] = pd.to_datetime(d[c], errors="coerce")
    for c in ["monto_adjudicado", "monto_referencial", "cantidad_adjudicada"]:
        if c in d.columns:
            d[c] = pd.to_numeric(d[c], errors="coerce")
    for c in ["ruc_valido", "es_consorcio", "monto_valido", "duplicado", "tiene_observacion"]:
        if c in d.columns:
            d[c] = d[c].astype(str).str.lower().isin(["true", "1", "si", "sí"])
    return d
