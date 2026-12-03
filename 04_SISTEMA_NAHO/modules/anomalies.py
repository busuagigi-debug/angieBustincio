"""
Deteccion de anomalias.

Se combinan tres enfoques complementarios sobre un espacio de caracteristicas
interpretables por municipalidad (y por proveedor):

1. Isolation Forest (IF): aisla observaciones mediante particiones aleatorias.
   Supone que las anomalias son "pocas y diferentes"; no requiere supuesto de
   normalidad y funciona bien con muchas variables correlacionadas.
2. Local Outlier Factor (LOF): compara la densidad local de cada punto con la
   de sus vecinos. Detecta anomalias *locales* (una municipalidad atipica
   respecto de municipios similares), no solo outliers globales.
3. Puntuacion robusta por variable: z = 0.6745 * (x - mediana) / MAD.
   Es transparente, explicable y no parametrica; sirve para justificar
   *por que* un registro resulta atipico.

El indice compuesto es el promedio ponderado de los rangos percentiles de los
tres enfoques (40% IF, 30% LOF, 30% robusto). Un valor alto indica
ATIPICIDAD ESTADISTICA, no irregularidad administrativa ni delito.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.neighbors import LocalOutlierFactor
from sklearn.preprocessing import RobustScaler

from .settings import (CONTAMINACION_IF, N_VECINOS_LOF, SEED,
                       UMBRAL_Z_ROBUSTO)

FEATURES_MUNI = [
    "log_monto", "log_registros", "n_proveedores", "hhi", "top1_pct",
    "gini_montos", "log_ticket_medio", "cv_monto", "pct_directa",
    "pct_obras", "benford_mad", "grado_centralidad", "betweenness",
    "pct_monto_top1", "proveedores_por_registro",
]

ETIQUETAS = {
    "log_monto": "Monto total (log)",
    "log_registros": "N. de registros (log)",
    "n_proveedores": "N. de proveedores",
    "hhi": "Concentracion HHI",
    "top1_pct": "Participacion del proveedor principal",
    "gini_montos": "Gini de montos",
    "log_ticket_medio": "Ticket promedio (log)",
    "cv_monto": "Variabilidad de montos",
    "pct_directa": "% contratacion directa",
    "pct_obras": "% obras",
    "benford_mad": "Desviacion de Benford (MAD)",
    "grado_centralidad": "Centralidad de grado",
    "betweenness": "Intermediacion (betweenness)",
    "pct_monto_top1": "Concentracion en el proveedor top",
    "proveedores_por_registro": "Diversidad de proveedores",
}


# --------------------------------------------------------------------------
# Utilidades estadisticas
# --------------------------------------------------------------------------
def robust_z(x: pd.Series) -> pd.Series:
    """Puntuacion z robusta basada en mediana y MAD."""
    v = pd.to_numeric(x, errors="coerce").astype(float)
    med = v.median()
    mad = (v - med).abs().median()
    if not np.isfinite(mad) or mad == 0:
        std = v.std()
        if not np.isfinite(std) or std == 0:
            return pd.Series(np.zeros(len(v)), index=v.index)
        return (v - v.mean()) / std
    return 0.6745 * (v - med) / mad


def _pct_rank(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s, errors="coerce").rank(pct=True, method="average") * 100


def _preparar(X: pd.DataFrame) -> pd.DataFrame:
    Z = X.copy()
    for c in Z.columns:
        Z[c] = pd.to_numeric(Z[c], errors="coerce")
        if Z[c].isna().any():
            med = Z[c].median()
            Z[c] = Z[c].fillna(med if np.isfinite(med) else 0.0)
        if not np.isfinite(Z[c]).all():
            Z[c] = Z[c].replace([np.inf, -np.inf], 0.0).fillna(0.0)
    return Z


# --------------------------------------------------------------------------
# Construccion de caracteristicas
# --------------------------------------------------------------------------
def features_municipalidad(df: pd.DataFrame, hhi_df: pd.DataFrame | None = None,
                           benford_df: pd.DataFrame | None = None,
                           nodos_df: pd.DataFrame | None = None) -> pd.DataFrame:
    """Construye la matriz de caracteristicas por municipalidad."""
    from . import concentration as conc
    from .utils import norm_text

    d = df[df["monto_adjudicado"].notna()].copy()
    base = (d.groupby(["entidad", "provincia", "clasificacion_rural"])
            .agg(registros=("id_registro", "count"),
                 monto_total=("monto_adjudicado", "sum"),
                 ticket_medio=("monto_adjudicado", "mean"),
                 ticket_mediano=("monto_adjudicado", "median"),
                 monto_max=("monto_adjudicado", "max"),
                 n_proveedores=("ruc_proveedor", "nunique"),
                 n_anios=("anio", "nunique"),
                 n_procedimientos=("codigo_convocatoria", "nunique"))
            .reset_index())
    base["cv_monto"] = (d.groupby("entidad")["monto_adjudicado"]
                        .agg(lambda s: s.std() / s.mean() if s.mean() else 0)
                        .reindex(base["entidad"]).to_numpy())
    base["pct_directa"] = (d.assign(_dir=d["tipo_proceso"].map(
        lambda x: "DIRECTA" in norm_text(x)))
        .groupby("entidad")["_dir"].mean().reindex(base["entidad"]).to_numpy() * 100)
    base["pct_obras"] = (d.assign(_ob=d["objeto_contractual"].map(
        lambda x: "OBRA" in norm_text(x)))
        .groupby("entidad")["_ob"].mean()
        .reindex(base["entidad"]).to_numpy() * 100)

    if hhi_df is not None:
        h = hhi_df[["entidad", "hhi", "top1_pct", "cr3_pct", "gini_montos"]]
        base = base.merge(h, on="entidad", how="left")
    else:
        h = conc.tabla_sintesis(d)
        base = base.merge(h[["entidad", "hhi", "top1_pct", "cr3_pct", "gini_montos"]],
                          on="entidad", how="left")

    if benford_df is not None:
        b = benford_df[["entidad", "benford_n", "benford_aplicable", "benford_mad",
                        "benford_p", "benford_conformidad"]].copy()
        base = base.merge(b, on="entidad", how="left")
    else:
        from . import benford as bf
        b = bf.sintesis_entidades(d)
        base = base.merge(b, on="entidad", how="left")

    if nodos_df is not None:
        nn = nodos_df[nodos_df["tipo"] == "municipalidad"].copy()
        nn["entidad"] = nn["nombre"]
        base = base.merge(nn[["entidad", "grado_centralidad", "betweenness", "comunidad"]],
                          on="entidad", how="left")
    else:
        base["grado_centralidad"] = np.nan
        base["betweenness"] = np.nan
        base["comunidad"] = -1

    # participacion del proveedor principal en el monto total
    top = (d.groupby(["entidad", "ruc_proveedor"])["monto_adjudicado"].sum()
           .reset_index())
    idx = top.groupby("entidad")["monto_adjudicado"].idxmax()
    top1 = top.loc[idx].rename(columns={"monto_adjudicado": "monto_top1"})
    base = base.merge(top1[["entidad", "monto_top1"]], on="entidad", how="left")
    base["pct_monto_top1"] = np.where(base["monto_total"] > 0,
                                      base["monto_top1"] / base["monto_total"] * 100, 0)

    base["proveedores_por_registro"] = np.where(base["registros"] > 0,
                                                base["n_proveedores"] / base["registros"], 0)
    base["log_monto"] = np.log1p(base["monto_total"].clip(lower=0))
    base["log_registros"] = np.log1p(base["registros"])
    base["log_ticket_medio"] = np.log1p(base["ticket_medio"].clip(lower=0))

    # variables de contexto para reportes
    base["monto_promedio_anual"] = np.where(base["n_anios"] > 0,
                                            base["monto_total"] / base["n_anios"], 0)
    return base


def features_proveedor(df: pd.DataFrame,
                       nodos_df: pd.DataFrame | None = None) -> pd.DataFrame:
    """Construye la matriz de caracteristicas por proveedor."""
    d = df[df["monto_adjudicado"].notna()].copy()
    base = (d.groupby(["ruc_proveedor", "proveedor"])
            .agg(adjudicaciones=("id_registro", "count"),
                 monto_total=("monto_adjudicado", "sum"),
                 ticket_medio=("monto_adjudicado", "mean"),
                 n_municipalidades=("entidad", "nunique"),
                 n_provincias=("provincia", "nunique"),
                 n_objetos=("objeto_contractual", "nunique"),
                 n_anios=("anio", "nunique"),
                 pct_rural=("clasificacion_rural",
                            lambda s: (s == "Rural").mean() * 100))
            .reset_index())
    share = (d.groupby(["ruc_proveedor", "entidad"])["monto_adjudicado"].sum()
             .groupby("ruc_proveedor").max()
             .rename("monto_max_municipalidad").reset_index())
    base = base.merge(share, on="ruc_proveedor", how="left")
    base["dependencia_max"] = np.where(base["monto_total"] > 0,
                                       base["monto_max_municipalidad"] / base["monto_total"] * 100, 0)
    base["log_monto"] = np.log1p(base["monto_total"].clip(lower=0))
    base["log_adjudicaciones"] = np.log1p(base["adjudicaciones"])
    base["log_ticket"] = np.log1p(base["ticket_medio"].clip(lower=0))
    if nodos_df is not None:
        nn = nodos_df[nodos_df["tipo"] == "proveedor"].copy()
        nn["ruc_proveedor"] = nn["ruc"]
        base = base.merge(nn[["ruc_proveedor", "grado_centralidad", "betweenness",
                              "comunidad"]], on="ruc_proveedor", how="left")
    else:
        base["grado_centralidad"] = np.nan
        base["betweenness"] = np.nan
        base["comunidad"] = -1
    return base


# --------------------------------------------------------------------------
# Motor de deteccion
# --------------------------------------------------------------------------
def detectar(X: pd.DataFrame, features: list[str], id_col: str = "entidad",
             etiquetas: dict | None = None) -> pd.DataFrame:
    """Ejecuta IF, LOF y puntuacion robusta sobre X[features]."""
    etiquetas = etiquetas or ETIQUETAS
    ids = X[id_col].astype(str).to_numpy()
    Z = _preparar(X[features])
    if len(Z) < 10:
        out = X.copy()
        for c in ["score_if", "score_lof", "score_robusto", "indice_atipicidad",
                  "nivel_atipicidad", "es_anomalia", "motivos"]:
            out[c] = np.nan if c not in ("motivos",) else ""
        return out

    scaler = RobustScaler()
    Xs = scaler.fit_transform(Z)

    # Isolation Forest
    if_model = IsolationForest(n_estimators=400, contamination=CONTAMINACION_IF,
                               random_state=SEED, n_jobs=-1)
    if_model.fit(Xs)
    if_score = -if_model.decision_function(Xs)      # mayor = mas atipico
    if_pred = if_model.predict(Xs) == -1

    # Local Outlier Factor
    k = min(N_VECINOS_LOF, max(2, len(Xs) - 1))
    lof = LocalOutlierFactor(n_neighbors=k, contamination=CONTAMINACION_IF)
    lof.fit_predict(Xs)
    lof_score = -lof.negative_outlier_factor_       # mayor = mas atipico
    lof_pred = lof.fit_predict(Xs) == -1

    # Puntuacion robusta por variable
    Zrob = pd.DataFrame({c: robust_z(Z[c]) for c in features})
    abs_z = Zrob.abs()
    max_z = abs_z.max(axis=1)
    n_z = (abs_z > UMBRAL_Z_ROBUSTO).sum(axis=1)
    robusto_pred = max_z > UMBRAL_Z_ROBUSTO

    p_if = _pct_rank(pd.Series(if_score))
    p_lof = _pct_rank(pd.Series(lof_score))
    p_rob = _pct_rank(max_z)
    indice = 0.40 * p_if + 0.30 * p_lof + 0.30 * p_rob

    motivos = []
    for i in range(len(Z)):
        top = abs_z.iloc[i].sort_values(ascending=False).head(3)
        partes = []
        for c, z in top.items():
            if not np.isfinite(z) or z < 1.5:
                continue
            direccion = "alta" if Zrob[c].iloc[i] > 0 else "baja"
            partes.append(f"{etiquetas.get(c, c)} {direccion} (z={z:.1f})")
        motivos.append("; ".join(partes))

    out = X.copy()
    out["score_if"] = np.round(if_score, 6)
    out["score_lof"] = np.round(lof_score, 4)
    out["score_robusto"] = np.round(max_z, 4)
    out["n_variables_atipicas"] = n_z.to_numpy()
    out["indice_atipicidad"] = np.round(indice.to_numpy(), 2)
    out["anomalia_if"] = if_pred
    out["anomalia_lof"] = lof_pred
    out["anomalia_robusta"] = robusto_pred.to_numpy()
    out["es_anomalia"] = if_pred | lof_pred | robusto_pred.to_numpy()
    out["n_metodos"] = (if_pred.astype(int) + lof_pred.astype(int)
                        + robusto_pred.astype(int).to_numpy())
    out["nivel_atipicidad"] = pd.cut(
        out["indice_atipicidad"], bins=[-0.01, 50, 75, 90, 100.01],
        labels=["Bajo", "Medio", "Alto", "Muy alto"]).astype(str)
    out["motivos"] = motivos
    for c in features:
        out[f"z_{c}"] = np.round(Zrob[c].to_numpy(), 3)
    out = out.sort_values("indice_atipicidad", ascending=False).reset_index(drop=True)
    out["ranking_atipicidad"] = np.arange(1, len(out) + 1)
    return out


def detectar_municipalidades(df: pd.DataFrame, hhi_df=None, benford_df=None,
                             nodos_df=None) -> pd.DataFrame:
    X = features_municipalidad(df, hhi_df, benford_df, nodos_df)
    feats = [f for f in FEATURES_MUNI if f in X.columns]
    return detectar(X, feats, id_col="entidad", etiquetas=ETIQUETAS)


def detectar_proveedores(df: pd.DataFrame, nodos_df=None) -> pd.DataFrame:
    X = features_proveedor(df, nodos_df)
    feats = ["log_monto", "log_adjudicaciones", "n_municipalidades", "n_provincias",
             "n_objetos", "log_ticket", "dependencia_max", "grado_centralidad",
             "betweenness", "pct_rural", "n_anios"]
    feats = [f for f in feats if f in X.columns]
    etq = {"log_monto": "Monto total (log)", "log_adjudicaciones": "N. adjudicaciones (log)",
           "n_municipalidades": "N. municipalidades", "n_provincias": "N. provincias",
           "n_objetos": "N. tipos de objeto", "log_ticket": "Ticket promedio (log)",
           "dependencia_max": "Dependencia de un cliente",
           "grado_centralidad": "Centralidad de grado",
           "betweenness": "Intermediacion (betweenness)", "pct_rural": "% clientes rurales",
           "n_anios": "Anios activo"}
    return detectar(X, feats, id_col="proveedor", etiquetas=etq)


def pares_repetitivos(df: pd.DataFrame, min_adjudicaciones: int = 3,
                      umbral_share: float = 0.5) -> pd.DataFrame:
    """
    Identifica pares municipalidad-proveedor con contratacion recurrente y
    peso dominante dentro de la municipalidad (estructuras repetitivas).
    """
    d = df[df["monto_adjudicado"].notna()]
    rows = []
    for ent, g in d.groupby("entidad"):
        tot = g["monto_adjudicado"].sum()
        if tot <= 0:
            continue
        for (ruc, prov), gg in g.groupby(["ruc_proveedor", "proveedor"]):
            monto = gg["monto_adjudicado"].sum()
            share = monto / tot * 100
            rows.append({
                "entidad": ent,
                "provincia": gg["provincia"].iloc[0] if "provincia" in gg else "",
                "clasificacion_rural": gg["clasificacion_rural"].iloc[0]
                if "clasificacion_rural" in gg else "",
                "ruc_proveedor": ruc, "proveedor": prov,
                "adjudicaciones": int(len(gg)),
                "monto_total": round(float(monto), 2),
                "participacion_pct": round(float(share), 2),
                "anios": int(gg["anio"].nunique()),
                "objetos": int(gg["objeto_contractual"].nunique()),
                "recurrente": bool(len(gg) >= min_adjudicaciones and share >= umbral_share),
            })
    out = pd.DataFrame(rows)
    if out.empty:
        return out
    return out.sort_values(["recurrente", "participacion_pct"],
                           ascending=[False, False]).reset_index(drop=True)


def resumen_anomalias(res: pd.DataFrame) -> dict:
    """Resumen cuantitativo de la deteccion."""
    if res.empty:
        return {}
    return {
        "evaluados": int(len(res)),
        "anomalias_if": int(res["anomalia_if"].sum()),
        "anomalias_lof": int(res["anomalia_lof"].sum()),
        "anomalias_robustas": int(res["anomalia_robusta"].sum()),
        "anomalias_consenso_2_metodos": int((res["n_metodos"] >= 2).sum()),
        "anomalias_consenso_3_metodos": int((res["n_metodos"] >= 3).sum()),
        "nivel_muy_alto": int((res["nivel_atipicidad"] == "Muy alto").sum()),
        "nivel_alto": int((res["nivel_atipicidad"] == "Alto").sum()),
        "indice_promedio": round(float(res["indice_atipicidad"].mean()), 2),
        "indice_mediana": round(float(res["indice_atipicidad"].median()), 2),
    }
