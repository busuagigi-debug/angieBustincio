"""Analisis descriptivo de las contrataciones."""
from __future__ import annotations

import numpy as np
import pandas as pd


def _base(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    if "monto_valido" in d.columns:
        d = d[d["monto_valido"]]
    return d


def resumen_general(df: pd.DataFrame) -> dict:
    """Indicadores generales del conjunto de datos."""
    d = df.copy()
    dv = _base(d)
    anios = sorted(int(a) for a in d["anio"].dropna().unique())
    return {
        "registros": int(len(d)),
        "registros_validos": int(len(dv)),
        "registros_con_observacion": int(d["tiene_observacion"].sum())
        if "tiene_observacion" in d else 0,
        "municipalidades": int(d["entidad"].nunique()),
        "municipalidades_rurales": int(d.loc[d["clasificacion_rural"] == "Rural", "entidad"].nunique()),
        "proveedores": int(d["ruc_proveedor"].nunique()),
        "procedimientos": int(d["codigo_convocatoria"].nunique()),
        "monto_total": float(dv["monto_adjudicado"].sum()),
        "monto_promedio": float(dv["monto_adjudicado"].mean()) if len(dv) else 0.0,
        "monto_mediano": float(dv["monto_adjudicado"].median()) if len(dv) else 0.0,
        "monto_maximo": float(dv["monto_adjudicado"].max()) if len(dv) else 0.0,
        "monto_minimo": float(dv["monto_adjudicado"].min()) if len(dv) else 0.0,
        "anio_min": min(anios) if anios else None,
        "anio_max": max(anios) if anios else None,
        "anios": anios,
        "provincias": int(d["provincia"].nunique()),
        "distritos": int(d["ubigeo"].nunique()) if "ubigeo" in d.columns
        else int(d["distrito"].nunique()),
    }


def por_anio(df: pd.DataFrame) -> pd.DataFrame:
    """Evolucion anual: registros, procedimientos, montos y proveedores."""
    d = df.copy()
    g = d.groupby("anio", dropna=False)
    out = g.agg(
        registros=("id_registro", "count"),
        procedimientos=("codigo_convocatoria", "nunique"),
        municipalidades=("entidad", "nunique"),
        proveedores=("ruc_proveedor", "nunique"),
        monto_total=("monto_adjudicado", "sum"),
        monto_promedio=("monto_adjudicado", "mean"),
        monto_mediano=("monto_adjudicado", "median"),
    ).reset_index()
    out["monto_total"] = out["monto_total"].round(2)
    out["monto_promedio"] = out["monto_promedio"].round(2)
    out["monto_mediano"] = out["monto_mediano"].round(2)
    tot = out["monto_total"].sum()
    out["pct_monto"] = (out["monto_total"] / tot * 100).round(2) if tot else 0
    return out.sort_values("anio").reset_index(drop=True)


def por_objeto(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    out = (d.groupby("objeto_contractual")
           .agg(registros=("id_registro", "count"),
                monto_total=("monto_adjudicado", "sum"),
                monto_promedio=("monto_adjudicado", "mean"),
                municipalidades=("entidad", "nunique"),
                proveedores=("ruc_proveedor", "nunique"))
           .reset_index())
    tot = out["monto_total"].sum()
    out["pct_monto"] = (out["monto_total"] / tot * 100).round(2) if tot else 0
    return out.sort_values("monto_total", ascending=False).reset_index(drop=True)


def por_tipo_proceso(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    out = (d.groupby("tipo_proceso")
           .agg(registros=("id_registro", "count"),
                monto_total=("monto_adjudicado", "sum"),
                monto_promedio=("monto_adjudicado", "mean"),
                municipalidades=("entidad", "nunique"))
           .reset_index())
    tot = out["monto_total"].sum()
    out["pct_monto"] = (out["monto_total"] / tot * 100).round(2) if tot else 0
    return out.sort_values("monto_total", ascending=False).reset_index(drop=True)


def ranking_municipalidades(df: pd.DataFrame, top: int = 20) -> pd.DataFrame:
    d = df.copy()
    out = (d.groupby(["entidad", "provincia", "clasificacion_rural"])
           .agg(registros=("id_registro", "count"),
                procedimientos=("codigo_convocatoria", "nunique"),
                proveedores=("ruc_proveedor", "nunique"),
                monto_total=("monto_adjudicado", "sum"),
                monto_promedio=("monto_adjudicado", "mean"),
                monto_mediano=("monto_adjudicado", "median"),
                monto_maximo=("monto_adjudicado", "max"))
           .reset_index())
    tot = out["monto_total"].sum()
    out["pct_monto"] = (out["monto_total"] / tot * 100).round(2) if tot else 0
    out = out.sort_values("monto_total", ascending=False).reset_index(drop=True)
    out["ranking"] = np.arange(1, len(out) + 1)
    return out.head(top) if top else out


def ranking_proveedores(df: pd.DataFrame, top: int = 20) -> pd.DataFrame:
    d = df.copy()
    out = (d.groupby(["ruc_proveedor", "proveedor", "tipo_proveedor"])
           .agg(contratos=("id_registro", "count"),
                municipalidades=("entidad", "nunique"),
                monto_total=("monto_adjudicado", "sum"),
                monto_promedio=("monto_adjudicado", "mean"),
                monto_maximo=("monto_adjudicado", "max"))
           .reset_index())
    tot = out["monto_total"].sum()
    out["pct_monto"] = (out["monto_total"] / tot * 100).round(2) if tot else 0
    out = out.sort_values("monto_total", ascending=False).reset_index(drop=True)
    out["ranking"] = np.arange(1, len(out) + 1)
    return out.head(top) if top else out


def municipios_por_provincia(df: pd.DataFrame) -> pd.DataFrame:
    base = df.drop_duplicates("entidad")
    return (base.groupby(["provincia", "clasificacion_rural"])
            .agg(municipalidades=("entidad", "nunique"),
                 registros=("id_registro", "count"))
            .reset_index())


def distribucion_montos(df: pd.DataFrame) -> dict:
    d = _base(df)["monto_adjudicado"].dropna()
    if len(d) == 0:
        return {}
    q = d.quantile([0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99]).to_dict()
    return {
        "n": int(len(d)),
        "media": float(d.mean()),
        "desv_estandar": float(d.std()),
        "coef_variacion": float(d.std() / d.mean()) if d.mean() else None,
        "asimetria": float(d.skew()),
        "curtosis": float(d.kurt()),
        "min": float(d.min()),
        "max": float(d.max()),
        "p01": float(q.get(0.01, np.nan)),
        "p05": float(q.get(0.05, np.nan)),
        "p25": float(q.get(0.25, np.nan)),
        "p50": float(q.get(0.5, np.nan)),
        "p75": float(q.get(0.75, np.nan)),
        "p95": float(q.get(0.95, np.nan)),
        "p99": float(q.get(0.99, np.nan)),
        "ratio_max_p50": float(d.max() / d.median()) if d.median() else None,
    }


def matriz_municipalidad_proveedor(df: pd.DataFrame, top_m: int = 15,
                                   top_p: int = 15) -> pd.DataFrame:
    """Matriz de montos (municipalidad x proveedor) para las de mayor monto."""
    d = df.copy()
    mm = (d.groupby("entidad")["monto_adjudicado"].sum()
          .nlargest(top_m).index)
    pp = (d.groupby("proveedor")["monto_adjudicado"].sum()
          .nlargest(top_p).index)
    sub = d[d["entidad"].isin(mm) & d["proveedor"].isin(pp)]
    return (sub.pivot_table(index="entidad", columns="proveedor",
                            values="monto_adjudicado", aggfunc="sum")
            .fillna(0))


def tabla_anual_municipalidad(df: pd.DataFrame) -> pd.DataFrame:
    return (df.groupby(["entidad", "anio"])
            .agg(registros=("id_registro", "count"),
                 proveedores=("ruc_proveedor", "nunique"),
                 monto_total=("monto_adjudicado", "sum"))
            .reset_index())
