"""
Pruebas inferenciales complementarias sobre los resultados reales.

Todas las pruebas son no parametricas (no requieren normalidad) y se
reportan con su tamano de efecto cuando corresponde. Se aplica correccion
de Holm-Bonferroni para comparaciones multiples.

No se presenta ninguna prueba como evidencia de fraude: solo describen
diferencias y asociaciones estadisticas en los datos observados.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats


def _p_holm(pvals: list[float]) -> list[float]:
    """Correccion de Holm-Bonferroni (devuelve p ajustados en el orden dado)."""
    p = np.asarray(pvals, dtype=float)
    order = np.argsort(p)
    n = len(p)
    adj = np.empty(n)
    prev = 0.0
    for rank, idx in enumerate(order):
        val = min(1.0, (n - rank) * p[idx])
        val = max(val, prev)
        adj[idx] = val
        prev = val
    return adj.tolist()


def _filas(resultados: list[dict]) -> pd.DataFrame:
    if not resultados:
        return pd.DataFrame()
    df = pd.DataFrame(resultados)
    if "p_valor" in df.columns:
        df["p_holm"] = _p_holm(df["p_valor"].fillna(1).tolist())
        df["significativo_5"] = df["p_holm"] < 0.05
    return df


def comparar_rural_urbano(df: pd.DataFrame, hhi_df: pd.DataFrame) -> pd.DataFrame:
    """Mann-Whitney: HHI, monto y numero de proveedores rural vs urbano."""
    d = hhi_df.merge(df.drop_duplicates("entidad")[["entidad", "clasificacion_rural"]],
                     on="entidad", how="left", suffixes=("", "_geo"))
    if "clasificacion_rural_geo" in d.columns:
        d["clasificacion_rural"] = d["clasificacion_rural_geo"]
    res = []
    for var, etiqueta in [("hhi", "HHI municipal"),
                          ("monto_total", "Monto total adjudicado"),
                          ("n_proveedores", "Numero de proveedores"),
                          ("top1_pct", "Participacion del proveedor principal")]:
        a = d.loc[d["clasificacion_rural"] == "Rural", var].dropna()
        b = d.loc[d["clasificacion_rural"] == "Urbano", var].dropna()
        if len(a) < 3 or len(b) < 3:
            continue
        u, p = stats.mannwhitneyu(a, b, alternative="two-sided")
        # r de rango biserial como tamano de efecto
        r = 1 - (2 * u) / (len(a) * len(b))
        res.append({
            "prueba": "Mann-Whitney U",
            "variable": etiqueta,
            "grupo_a": "Rural", "n_a": len(a), "mediana_a": round(float(a.median()), 2),
            "grupo_b": "Urbano", "n_b": len(b), "mediana_b": round(float(b.median()), 2),
            "estadistico": round(float(u), 2), "p_valor": float(p),
            "tamano_efecto_r": round(float(r), 4),
            "interpretacion": _interpretar_p(p),
        })
    return _filas(res)


def correlaciones(df: pd.DataFrame, anom_df: pd.DataFrame) -> pd.DataFrame:
    """Spearman entre indicadores estructurales y atipicidad."""
    a = anom_df[["entidad", "indice_atipicidad", "hhi", "n_proveedores",
                 "monto_total", "benford_mad", "pct_directa", "pct_obras",
                 "betweenness"]].copy()
    pares = [
        ("HHI municipal", "Indice de atipicidad", "hhi", "indice_atipicidad"),
        ("HHI municipal", "Numero de proveedores", "hhi", "n_proveedores"),
        ("Indice de atipicidad", "Monto total", "indice_atipicidad", "monto_total"),
        ("Indice de atipicidad", "Intermediacion (betweenness)",
         "indice_atipicidad", "betweenness"),
        ("Desviacion de Benford (MAD)", "Indice de atipicidad",
         "benford_mad", "indice_atipicidad"),
        ("% contratacion directa", "Indice de atipicidad",
         "pct_directa", "indice_atipicidad"),
    ]
    res = []
    for x_lab, y_lab, x, y in pares:
        sub = a[[x, y]].dropna()
        if len(sub) < 8:
            continue
        rho, p = stats.spearmanr(sub[x], sub[y])
        res.append({
            "prueba": "Spearman rho",
            "variable": f"{x_lab} vs {y_lab}",
            "n": len(sub), "estadistico": round(float(rho), 4),
            "p_valor": float(p), "interpretacion": _interpretar_p(p),
        })
    return _filas(res)


def kruskal_provincias(hhi_df: pd.DataFrame) -> pd.DataFrame:
    """Kruskal-Wallis: diferencias de HHI entre provincias."""
    grupos = [g["hhi"].dropna().to_numpy()
              for _, g in hhi_df.groupby("provincia") if len(g) >= 3]
    if len(grupos) < 3:
        return pd.DataFrame()
    h, p = stats.kruskal(*grupos)
    return pd.DataFrame([{
        "prueba": "Kruskal-Wallis",
        "variable": "HHI municipal por provincia",
        "n_grupos": len(grupos), "estadistico": round(float(h), 3),
        "p_valor": float(p), "interpretacion": _interpretar_p(p),
    }])


def chi2_rural_proceso(df: pd.DataFrame) -> pd.DataFrame:
    """Chi-cuadrado: tipo de proceso (directa vs no directa) segun ruralidad."""
    d = df.copy()
    d["directa"] = d["tipo_proceso"].astype(str).str.upper().str.contains("DIRECTA")
    d["directa"] = d["directa"].map({True: "Contratacion directa",
                                     False: "Otro proceso"})
    tab = pd.crosstab(d["clasificacion_rural"], d["directa"])
    if tab.shape != (2, 2):
        return pd.DataFrame()
    chi2, p, gl, esp = stats.chi2_contingency(tab)
    n = tab.to_numpy().sum()
    v = np.sqrt(chi2 / (n * (min(tab.shape) - 1)))  # V de Cramer
    return pd.DataFrame([{
        "prueba": "Chi-cuadrado de independencia",
        "variable": "Ruralidad vs tipo de proceso",
        "n": int(n), "gl": int(gl), "estadistico": round(float(chi2), 3),
        "p_valor": float(p), "tamano_efecto_v": round(float(v), 4),
        "interpretacion": _interpretar_p(p),
    }])


def _interpretar_p(p: float) -> str:
    if not np.isfinite(p):
        return "No calculable"
    if p < 0.001:
        return "Diferencia/asociacion muy significativa (p < 0,001)"
    if p < 0.01:
        return "Diferencia/asociacion significativa (p < 0,01)"
    if p < 0.05:
        return "Diferencia/asociacion significativa (p < 0,05)"
    return "Sin evidencia de diferencia/asociacion (p >= 0,05)"


def ejecutar_todo(df: pd.DataFrame, hhi_df: pd.DataFrame,
                  anom_df: pd.DataFrame) -> pd.DataFrame:
    partes = [
        comparar_rural_urbano(df, hhi_df),
        correlaciones(df, anom_df),
        kruskal_provincias(hhi_df),
        chi2_rural_proceso(df),
    ]
    partes = [p for p in partes if p is not None and not p.empty]
    if not partes:
        return pd.DataFrame()
    return pd.concat(partes, ignore_index=True, sort=False)
