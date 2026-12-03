"""
Ingesta de datos de contrataciones (OSCE/OECE - SEACE).

El modulo es tolerante a variaciones de nombres de columna entre anios y
entre exportaciones, y no modifica nunca los archivos originales.

Uso tipico
----------
>>> from modules.ingest import cargar_datos
>>> df, rep = cargar_datos([...])

Los archivos aceptados son CSV (utf-8 / latin-1), XLSX y XLS.
"""
from __future__ import annotations

import io
import os
from pathlib import Path
from typing import Iterable, Sequence

import pandas as pd

from .settings import ARCHIVOS_ANUALES
from .utils import norm_text, sha1_file

# --------------------------------------------------------------------------
# Diccionario de columnas
# --------------------------------------------------------------------------
#: nombre canonico -> posibles nombres de origen (normalizados)
COLUMN_ALIASES: dict[str, list[str]] = {
    "codigo_entidad": ["CODIGOENTIDAD", "CODIGO ENTIDAD", "CODIGO_ENTIDAD", "ID ENTIDAD"],
    "entidad_ruc": ["ENTIDAD_RUC", "RUC ENTIDAD", "RUCENTIDAD", "RUC DE LA ENTIDAD"],
    "entidad": ["ENTIDAD", "NOMBRE ENTIDAD", "NOMBRE DE LA ENTIDAD"],
    "tipo_entidad": ["TIPOENTIDAD", "TIPO ENTIDAD", "TIPO_ENTIDAD"],
    "departamento": ["ENTIDAD_DEPARTAMENTO", "DEPARTAMENTO ENTIDAD", "DEPARTAMENTO"],
    "codigo_convocatoria": ["CODIGOCONVOCATORIA", "CODIGO CONVOCATORIA", "CODIGO_CONVOCATORIA"],
    "objeto_contractual": ["OBJETOCONTRACTUAL", "OBJETO CONTRACTUAL", "OBJETO"],
    "tipo_proceso": ["TIPOPROCESOSELECCION", "TIPO PROCESO SELECCION", "TIPO PROCESO"],
    "proceso": ["PROCESO", "N PROCESO", "NUMERO PROCESO"],
    "descripcion_proceso": ["DESCRIPCION_PROCESO", "DESCRIPCION PROCESO"],
    "n_item": ["N_ITEM", "N ITEM", "ITEM", "NUMERO ITEM"],
    "descripcion_item": ["DESCRIPCION_ITEM", "DESCRIPCION ITEM"],
    "estado_item": ["ESTADO_ITEM", "ESTADO ITEM", "ESTADO"],
    "cantidad_adjudicada": ["CANTIDAD_ADJUDICADO_ITEM", "CANTIDAD ADJUDICADA", "CANTIDAD"],
    "monto_referencial": ["MONTO_REFERENCIAL_ITEM_SOLES", "MONTO REFERENCIAL",
                          "VALOR REFERENCIAL", "MONTO_REFERENCIAL"],
    "monto_adjudicado": ["MONTO_ADJUDICADO_ITEM_SOLES", "MONTO ADJUDICADO",
                         "VALOR ADJUDICADO", "MONTO_ADJUDICADO", "IMPORTE ADJUDICADO"],
    "departamento_item": ["DEPARTAMENTO_ITEM", "DEPARTAMENTO ITEM"],
    "moneda": ["MONEDA"],
    "unidad_medida": ["UNIDAD_MEDIDA", "UNIDAD MEDIDA"],
    "ruc_proveedor": ["RUC PROVEEDOR", "RUC_PROVEEDOR", "RUC PROVEEDOR "],
    "proveedor": ["PROVEEDOR", "NOMBRE PROVEEDOR", "RAZON SOCIAL"],
    "tipo_proveedor": ["TIPO_PROVEEDOR", "TIPO PROVEEDOR"],
    "fecha_convocatoria": ["FECHA_CONVOCATORIA", "FECHA CONVOCATORIA"],
    "fecha_buenapro": ["FECHA_BUENAPRO", "FECHA BUENA PRO", "FECHA_BUENA_PRO"],
    "fecha_consentimiento": ["FECHA_CONSENTIMIENTO_BP", "FECHA CONSENTIMIENTO",
                             "FECHA_CONSENTIMIENTO_BP"],
    "anio": ["ANIO", "AÑO", "AÑO CONVOCATORIA", "ANIO CONVOCATORIA"],
}

REQUIRED_COLUMNS = ["entidad", "ruc_proveedor", "proveedor",
                    "monto_adjudicado", "fecha_convocatoria", "codigo_convocatoria"]

NUMERIC_COLUMNS = ["cantidad_adjudicada", "monto_referencial", "monto_adjudicado", "n_item"]
DATE_COLUMNS = ["fecha_convocatoria", "fecha_buenapro", "fecha_consentimiento"]
TEXT_COLUMNS = ["entidad", "proveedor", "objeto_contractual", "tipo_proceso",
                "proceso", "descripcion_proceso", "descripcion_item", "estado_item",
                "moneda", "unidad_medida", "tipo_proveedor", "tipo_entidad",
                "departamento", "departamento_item"]


def _map_columns(cols: Sequence[str]) -> dict[str, str]:
    """Construye el mapeo columna_origen -> columna_canonica."""
    normed = {c: norm_text(c) for c in cols}
    reverse: dict[str, str] = {}
    for canon, aliases in COLUMN_ALIASES.items():
        for a in aliases:
            reverse[norm_text(a)] = canon
    mapping = {}
    for orig, n in normed.items():
        if n in reverse:
            mapping[orig] = reverse[n]
    return mapping


def _read_csv_any(path: str | Path) -> pd.DataFrame:
    """Lee un CSV probando codificaciones y separadores habituales."""
    last = None
    for enc in ("utf-8-sig", "utf-8", "latin-1", "cp1252"):
        for sep in (None, ";", ",", "\t", "|"):
            try:
                return pd.read_csv(path, encoding=enc, sep=sep,
                                   engine="python" if sep is None else "c",
                                   dtype=str, keep_default_na=False)
            except Exception as exc:  # pragma: no cover - depende del archivo
                last = exc
    raise ValueError(f"No se pudo leer el CSV {path}: {last}")


def read_table(path: str | Path, sheet: str | int | None = 0) -> pd.DataFrame:
    """Lee una tabla desde CSV, XLSX o XLS conservando los valores como texto."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"No existe el archivo: {path}")
    ext = path.suffix.lower()
    if ext == ".csv":
        return _read_csv_any(path)
    if ext in (".xlsx", ".xlsm"):
        return pd.read_excel(path, sheet_name=sheet, dtype=str, keep_default_na=False)
    if ext == ".xls":
        try:
            return pd.read_excel(path, sheet_name=sheet, dtype=str, keep_default_na=False)
        except Exception as exc:
            raise ValueError(
                f"No se pudo leer {path.name}. Si es un .xls antiguo, "
                f"instale 'xlrd' o guardelo como .xlsx. Detalle: {exc}")
    raise ValueError(f"Formato no soportado: {ext}")


def _normalise_columns(df: pd.DataFrame) -> pd.DataFrame:
    mapping = _map_columns(list(df.columns))
    out = df.rename(columns=mapping).copy()
    # eliminar columnas duplicadas resultantes del mapeo
    out = out.loc[:, ~out.columns.duplicated()]
    return out


def cargar_datos(paths: Iterable[str | Path] | None = None,
                 sheet: str | int | None = 0,
                 add_origen: bool = True) -> tuple[pd.DataFrame, dict]:
    """
    Carga y concatena uno o varios archivos de contrataciones.

    Returns
    -------
    (df, reporte)
        df: DataFrame con columnas canonicas (todas como texto salvo conteos).
        reporte: diccionario con archivos, hojas, filas, columnas faltantes y hash.
    """
    if paths is None:
        paths = [p for p in ARCHIVOS_ANUALES if Path(p).exists()]
    paths = [Path(p) for p in paths]
    if not paths:
        raise FileNotFoundError(
            "No se encontraron archivos de entrada en 02_DATOS/originales. "
            "Importe los archivos de OSCE/OECE (CSV o Excel) antes de continuar.")

    frames, detalle = [], []
    for p in paths:
        if not p.exists():
            detalle.append({"archivo": p.name, "estado": "NO ENCONTRADO", "filas": 0})
            continue
        sheets = [sheet]
        if sheet is None and p.suffix.lower() in (".xlsx", ".xlsm"):
            try:
                sheets = pd.ExcelFile(p).sheet_names
            except Exception:
                sheets = [0]
        for sh in sheets:
            try:
                df = read_table(p, sheet=sh)
            except Exception as exc:
                detalle.append({"archivo": p.name, "hoja": str(sh),
                                "estado": f"ERROR: {exc}", "filas": 0})
                continue
            df = _normalise_columns(df)
            n = len(df)
            if n == 0:
                detalle.append({"archivo": p.name, "hoja": str(sh),
                                "estado": "VACIO", "filas": 0})
                continue
            if add_origen:
                df["origen_archivo"] = p.name
                df["origen_hoja"] = str(sh)
            df["_orden_archivo"] = str(p.name)
            frames.append(df)
            detalle.append({"archivo": p.name, "hoja": str(sh),
                            "estado": "OK", "filas": n,
                            "columnas": len(df.columns)})

    if not frames:
        raise ValueError("Ninguna hoja contenia datos legibles.")

    full = pd.concat(frames, ignore_index=True, sort=False)

    # columnas canonicas presentes
    present = [c for c in COLUMN_ALIASES if c in full.columns]
    missing = [c for c in REQUIRED_COLUMNS if c not in full.columns]

    reporte = {
        "archivos": detalle,
        "filas_totales": int(len(full)),
        "columnas_detectadas": present,
        "columnas_faltantes_obligatorias": missing,
        "columnas_extra": [c for c in full.columns
                           if c not in COLUMN_ALIASES and not c.startswith("_")
                           and c not in ("origen_archivo", "origen_hoja")],
        "hash_archivos": {p.name: (sha1_file(p) if p.exists() else None) for p in paths},
    }
    return full, reporte


def validar_esquema(df: pd.DataFrame) -> dict:
    """Valida presencia de columnas obligatorias y tipos minimos."""
    issues = []
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        issues.append({"tipo": "columnas_faltantes", "detalle": missing})
    for c in NUMERIC_COLUMNS:
        if c in df.columns:
            conv = pd.to_numeric(df[c], errors="coerce")
            n_bad = int(conv.isna().sum() - df[c].isna().sum())
            if n_bad > 0:
                issues.append({"tipo": "valores_no_numericos", "columna": c,
                               "registros": n_bad})
    return {"ok": len(issues) == 0, "issues": issues,
            "filas": int(len(df)), "columnas": int(df.shape[1])}


def plantilla_columnas() -> pd.DataFrame:
    """Plantilla vacia con las columnas esperadas (para importacion manual)."""
    cols = list(COLUMN_ALIASES.keys()) + ["origen_archivo"]
    return pd.DataFrame(columns=cols)


def leer_subida(file_like, filename: str) -> pd.DataFrame:
    """Lee un archivo subido desde la interfaz Streamlit (bytes en memoria)."""
    ext = Path(filename).suffix.lower()
    if ext == ".csv":
        raw = file_like.read() if hasattr(file_like, "read") else file_like
        for enc in ("utf-8-sig", "utf-8", "latin-1", "cp1252"):
            try:
                return pd.read_csv(io.BytesIO(raw), encoding=enc, dtype=str,
                                   keep_default_na=False, sep=None, engine="python")
            except Exception:
                continue
        raise ValueError("No se pudo interpretar el CSV. Guardelo como UTF-8.")
    if ext in (".xlsx", ".xlsm", ".xls"):
        raw = file_like.read() if hasattr(file_like, "read") else file_like
        return pd.read_excel(io.BytesIO(raw), dtype=str, keep_default_na=False)
    raise ValueError("Formato no soportado. Use CSV, XLSX o XLS.")
