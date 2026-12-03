"""
Indicadores de concentracion de proveedores.

Indice Herfindahl-Hirschman (HHI)
---------------------------------
    HHI = sum_i s_i^2

donde s_i es la participacion del proveedor i expresada en porcentaje
(0-100). Con esta escala, HHI va de 0 a 10 000 y se interpreta con los
umbrales de la Division Antimonopolio del Departamento de Justicia de EE.UU.
(DOJ/FTC, 2010), ampliamente usados en la literatura:

    HHI < 1 500          mercado no concentrado
    1 500 <= HHI <= 2 500  concentracion moderada
    HHI > 2 500          alta concentracion

Tambien se calcula:
  - HHI normalizado (0-1): (HHI - 10 000/n) / (10 000 - 10 000/n)
  - Numero efectivo de proveedores: N_eff = 10 000 / HHI
  - Participacion del proveedor principal (top1) y de los tres primeros (CR3)

ADVERTENCIA METODOLOGICA
------------------------
El HHI es sensible al numero de proveedores: una municipalidad con dos
proveedores alcanza HHI cercano a 10 000 por construccion matematica, no
necesariamente por una practica irregular. Por eso se reporta junto al
numero de proveedores, el HHI normalizado y N_eff, y se marca
`n_proveedores_suficiente` (>= 5) para interpretaciones robustas.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .settings import HHI_BAJO, HHI_MEDIO


def _participaciones(valores: pd.Series) -> np.ndarray:
    v = pd.to_numeric(valores, errors="coerce").dropna()
    v = v[v > 0]
    if v.sum() <= 0:
        return np.array([])
    return (v / v.sum() * 100).to_numpy()


def hhi(shares_pct: np.ndarray) -> float:
    """HHI en escala 0-10 000 a partir de participaciones en porcentaje."""
    if shares_pct is None or len(shares_pct) == 0:
        return np.nan
    return float(np.sum(np.square(shares_pct)))


def hhi_normalizado(h: float, n: int) -> float:
    if n <= 1 or not np.isfinite(h):
        return np.nan
    minimo = 10_000.0 / n
    return float((h - minimo) / (10_000.0 - minimo))


def numero_efectivo(h: float) -> float:
    return float(10_000.0 / h) if h and h > 0 else np.nan


def interpretar_hhi(h: float) -> str:
    if not np.isfinite(h):
        return "No calculable"
    if h < HHI_BAJO:
        return "No concentrado"
    if h <= HHI_MEDIO:
        return "Concentracion moderada"
    return "Alta concentracion"


def _metricas_grupo(g: pd.DataFrame, peso: str = "monto_adjudicado") -> dict:
    """Metricas de concentracion de un grupo, agregando por proveedor (RUC)."""
    if "ruc_proveedor" in g.columns:
        v = g.groupby("ruc_proveedor")[peso].sum()
    else:
        v = g[peso]
    sh = _participaciones(v)
    n = len(sh)
    h = hhi(sh)
    sh_sorted = np.sort(sh)[::-1] if n else np.array([])
    return {
        "n_proveedores": n,
        "hhi": round(h, 2) if np.isfinite(h) else np.nan,
        "hhi_normalizado": round(hhi_normalizado(h, n), 4) if n > 1 else np.nan,
        "n_efectivo": round(numero_efectivo(h), 2) if np.isfinite(h) else np.nan,
        "top1_pct": round(float(sh_sorted[0]), 2) if n else np.nan,
        "cr3_pct": round(float(sh_sorted[:3].sum()), 2) if n else np.nan,
        "participacion_min": round(float(sh_sorted[-1]), 2) if n else np.nan,
    }


def hhi_por_municipalidad(df: pd.DataFrame) -> pd.DataFrame:
    """HHI por municipalidad (todo el periodo) en monto y en frecuencia."""
    d = df[df.get("monto_valido", True)].copy()
    rows = []
    for ent, g in d.groupby("entidad"):
        m = _metricas_grupo(g, "monto_adjudicado")
        # HHI por frecuencia de adjudicaciones (robustez)
        counts = g.groupby("ruc_proveedor").size()
        sh_freq = _participaciones(counts)
        h_freq = hhi(sh_freq)
        rows.append({
            "entidad": ent,
            "provincia": g["provincia"].iloc[0] if "provincia" in g else "",
            "clasificacion_rural": g["clasificacion_rural"].iloc[0]
            if "clasificacion_rural" in g else "",
            "registros": int(len(g)),
            "monto_total": round(float(g["monto_adjudicado"].sum()), 2),
            **m,
            "hhi_frecuencia": round(h_freq, 2) if np.isfinite(h_freq) else np.nan,
            "n_proveedores_suficiente": m["n_proveedores"] >= 5,
        })
    out = pd.DataFrame(rows).sort_values("hhi", ascending=False).reset_index(drop=True)
    out["interpretacion"] = out["hhi"].map(interpretar_hhi)
    out["ranking_hhi"] = np.arange(1, len(out) + 1)
    return out


def hhi_por_anio(df: pd.DataFrame) -> pd.DataFrame:
    """HHI anual: una fila por municipalidad y anio, mas agregados."""
    d = df[df.get("monto_valido", True)].copy()
    rows = []
    for (ent, anio), g in d.groupby(["entidad", "anio"]):
        m = _metricas_grupo(g)
        rows.append({
            "entidad": ent, "anio": int(anio),
            "provincia": g["provincia"].iloc[0] if "provincia" in g else "",
            "clasificacion_rural": g["clasificacion_rural"].iloc[0]
            if "clasificacion_rural" in g else "",
            "registros": int(len(g)),
            "monto_total": round(float(g["monto_adjudicado"].sum()), 2),
            **m,
        })
    return pd.DataFrame(rows)


def hhi_agregado_anual(df: pd.DataFrame) -> pd.DataFrame:
    """Mediana y promedio del HHI municipal por anio (evolucion temporal)."""
    h = hhi_por_anio(df)
    out = (h.groupby("anio")
           .agg(municipalidades=("entidad", "nunique"),
                hhi_mediana=("hhi", "median"),
                hhi_promedio=("hhi", "mean"),
                hhi_p75=("hhi", lambda s: s.quantile(0.75)),
                hhi_max=("hhi", "max"),
                n_efectivo_mediana=("n_efectivo", "median"),
                top1_mediana=("top1_pct", "median"))
           .reset_index())
    return out.round(2)


def hhi_global(df: pd.DataFrame) -> dict:
    """HHI del conjunto completo (todos los proveedores del departamento)."""
    d = df[df.get("monto_valido", True)]
    m = _metricas_grupo(d)
    m["interpretacion"] = interpretar_hhi(m["hhi"])
    return m


def participacion_proveedores(df: pd.DataFrame, por: str = "entidad") -> pd.DataFrame:
    """Participacion de cada proveedor dentro de cada municipalidad."""
    d = df[df.get("monto_valido", True)].copy()
    tot = d.groupby(por)["monto_adjudicado"].transform("sum")
    d["participacion_pct"] = np.where(tot > 0, d["monto_adjudicado"] / tot * 100, 0)
    out = (d.groupby([por, "ruc_proveedor", "proveedor"])
           .agg(monto=("monto_adjudicado", "sum"),
                participacion_pct=("participacion_pct", "sum"),
                adjudicaciones=("id_registro", "count"))
           .reset_index()
           .sort_values([por, "participacion_pct"], ascending=[True, False]))
    return out


def curva_concentracion(df: pd.DataFrame, entidad: str | None = None) -> pd.DataFrame:
    """Curva de participacion acumulada (Lorenz de proveedores)."""
    d = df[df.get("monto_valido", True)]
    if entidad:
        d = d[d["entidad"] == entidad]
    s = (d.groupby(["ruc_proveedor", "proveedor"])["monto_adjudicado"]
         .sum().sort_values(ascending=False).reset_index())
    if s.empty or s["monto_adjudicado"].sum() <= 0:
        return pd.DataFrame(columns=["orden", "proveedor", "monto", "pct", "acumulado_pct"])
    s["orden"] = np.arange(1, len(s) + 1)
    s["pct"] = s["monto_adjudicado"] / s["monto_adjudicado"].sum() * 100
    s["acumulado_pct"] = s["pct"].cumsum()
    return s.rename(columns={"monto_adjudicado": "monto"})


def indice_gini(valores) -> float:
    """Coeficiente de Gini de los montos (0 = igualdad, 1 = concentracion total)."""
    serie = valores if isinstance(valores, pd.Series) else pd.Series(valores)
    v = np.sort(pd.to_numeric(serie, errors="coerce").dropna().to_numpy())
    if len(v) == 0 or v.sum() == 0:
        return np.nan
    n = len(v)
    idx = np.arange(1, n + 1)
    return float((2 * np.sum(idx * v)) / (n * np.sum(v)) - (n + 1) / n)


def tabla_sintesis(df: pd.DataFrame) -> pd.DataFrame:
    """Sintesis de concentracion por municipalidad con Gini de montos."""
    h = hhi_por_municipalidad(df)
    gini = (df.groupby("entidad")["monto_adjudicado"]
            .apply(indice_gini).rename("gini_montos").reset_index())
    out = h.merge(gini, on="entidad", how="left")
    return out.round(4)
