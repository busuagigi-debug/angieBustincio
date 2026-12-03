"""
Ley de Benford aplicada a montos de contratacion.

Distribucion teorica del primer digito d (1..9):

    P(d) = log10(1 + 1/d)

Para los dos primeros digitos d1d2 (10..99):

    P(d1d2) = log10(1 + 1/(d1d2))

APLICABILIDAD
-------------
La ley no debe aplicarse indiscriminadamente. En este modulo se verifica:
  1. Tamano de muestra suficiente (n >= BENFORD_MIN_N = 100).
  2. Rango dinamico suficiente (max/min >= 100), es decir, los importes
     abarcan varios ordenes de magnitud.
  3. Montos >= BENFORD_MONTO_MIN (10 soles) para evitar sesgos por centavos.
Si no se cumplen, el resultado se marca como "no aplicable" y NO se usa como
evidencia. Los umbrales de desviacion absoluta media (MAD) siguen a
Nigrini (2012):

  Primer digito:  <0.006 conformidad alta; 0.006-0.012 aceptable;
                  0.012-0.015 marginal; >0.015 no conformidad.
  Dos digitos:    <0.0012 conformidad alta; 0.0012-0.0024 aceptable;
                  0.0024-0.0036 marginal; >0.0036 no conformidad.

Una desviacion de Benford es una senal estadistica que justifica revision;
NO es prueba de fraude ni de manipulacion.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd
from scipy import stats

from .settings import (BENFORD_MIN_N, BENFORD_MIN_RANGO, BENFORD_MONTO_MIN)

DIGITOS_1 = np.arange(1, 10)
DIGITOS_2 = np.arange(10, 100)

UMBRALES_MAD_1 = [0.006, 0.012, 0.015]
UMBRALES_MAD_2 = [0.0012, 0.0024, 0.0036]


# --------------------------------------------------------------------------
# Distribuciones teoricas
# --------------------------------------------------------------------------
def prob_benford_1() -> np.ndarray:
    return np.log10(1 + 1 / DIGITOS_1)


def prob_benford_2() -> np.ndarray:
    return np.log10(1 + 1 / DIGITOS_2)


def extraer_digitos(valores, nivel: int = 1) -> np.ndarray:
    """Extrae el primer digito (nivel=1) o los dos primeros (nivel=2)."""
    v = pd.to_numeric(pd.Series(valores), errors="coerce")
    v = v[np.isfinite(v) & (v >= BENFORD_MONTO_MIN)]
    if v.empty:
        return np.array([], dtype=int)
    a = np.abs(v.to_numpy(dtype=float))
    if nivel == 1:
        return np.array([int(f"{x:.6e}"[0]) for x in a], dtype=int)
    d2 = []
    for x in a:
        if x < 10:
            continue
        # desplazamiento decimal exacto: 123.4 -> 12, 9999 -> 99, 10 -> 10
        escala = 10 ** (math.floor(math.log10(x)) - 1)
        d2.append(int(x // escala))
    return np.array(d2, dtype=int)


# Conteos y frecuencias
# --------------------------------------------------------------------------
def tabla_frecuencias(valores, nivel: int = 1) -> pd.DataFrame:
    digitos = extraer_digitos(valores, nivel)
    universo = DIGITOS_1 if nivel == 1 else DIGITOS_2
    prob = prob_benford_1() if nivel == 1 else prob_benford_2()
    n = len(digitos)
    conteo = pd.Series(digitos).value_counts().reindex(universo, fill_value=0)
    obs = conteo.to_numpy(dtype=float)
    esp = prob * n
    with np.errstate(divide="ignore", invalid="ignore"):
        obs_pct = np.where(n > 0, obs / n * 100, 0.0)
    return pd.DataFrame({
        "digito": universo,
        "frecuencia_observada": obs.astype(int),
        "frecuencia_esperada": np.round(esp, 2),
        "pct_observado": np.round(obs_pct, 3),
        "pct_esperado": np.round(prob * 100, 3),
        "desviacion_pct": np.round(obs_pct - prob * 100, 3),
        "n": n,
    })


# --------------------------------------------------------------------------
# Pruebas
# --------------------------------------------------------------------------
def _interpretar_mad(mad: float, nivel: int) -> str:
    u = UMBRALES_MAD_1 if nivel == 1 else UMBRALES_MAD_2
    if mad <= u[0]:
        return "Conformidad alta"
    if mad <= u[1]:
        return "Conformidad aceptable"
    if mad <= u[2]:
        return "Desviacion marginal"
    return "No conformidad"


def analizar(valores, nivel: int = 1, nombre: str = "global") -> dict:
    """Analiza una serie de montos frente a la Ley de Benford."""
    v = pd.to_numeric(pd.Series(valores), errors="coerce")
    v = v[np.isfinite(v)]
    n = int((v >= BENFORD_MONTO_MIN).sum())
    vv = v[v >= BENFORD_MONTO_MIN]
    rango = float(vv.max() / vv.min()) if len(vv) and vv.min() > 0 else np.nan
    aplicable = bool(n >= BENFORD_MIN_N and np.isfinite(rango) and rango >= BENFORD_MIN_RANGO)

    tabla = tabla_frecuencias(vv, nivel)
    obs = tabla["frecuencia_observada"].to_numpy(dtype=float)
    prob = prob_benford_2() if nivel == 2 else prob_benford_1()
    esp = prob * obs.sum()          # esperado exacto (sin redondeo de la tabla)
    k = len(obs)
    res = {
        "grupo": nombre, "nivel": nivel, "n": n,
        "n_digitos": int(obs.sum()),
        "rango_dinamico": round(rango, 2) if np.isfinite(rango) else None,
        "aplicable": aplicable,
        "motivo_no_aplicable": "" if aplicable else _motivo(n, rango),
    }
    if n == 0:
        return {**res, "chi2": None, "p_valor": None, "gl": None,
                "mad": None, "ks": None, "conformidad": "No calculable"}

    # Chi-cuadrado de bondad de ajuste (se agrupan colas si esperado < 5)
    mask = esp >= 5
    if mask.sum() >= 2:
        try:
            chi2, p = stats.chisquare(obs[mask], f_exp=esp[mask])
        except Exception:
            chi2, p = np.nan, np.nan
        gl = int(mask.sum() - 1)
    else:
        chi2, p, gl = np.nan, np.nan, k - 1

    mad = float(np.mean(np.abs(obs / max(obs.sum(), 1) - esp / max(esp.sum(), 1))))
    ks = stats.kstest(obs / max(obs.sum(), 1), esp / max(esp.sum(), 1))
    res.update({
        "chi2": round(float(chi2), 3) if np.isfinite(chi2) else None,
        "p_valor": round(float(p), 6) if np.isfinite(p) else None,
        "gl": gl,
        "mad": round(mad, 6),
        "ks": round(float(ks.statistic), 6),
        "ks_p": round(float(ks.pvalue), 6),
        "conformidad": _interpretar_mad(mad, nivel),
        "digito_mas_desviado": int(tabla.loc[
            tabla["desviacion_pct"].abs().idxmax(), "digito"]),
        "max_desviacion_pct": round(float(tabla["desviacion_pct"].abs().max()), 3),
    })
    return res


def _motivo(n: int, rango: float) -> str:
    motivos = []
    if n < BENFORD_MIN_N:
        motivos.append(f"n={n} < {BENFORD_MIN_N}")
    if not np.isfinite(rango):
        motivos.append("rango dinamico no calculable")
    elif rango < BENFORD_MIN_RANGO:
        motivos.append(f"rango dinamico {rango:.1f} < {BENFORD_MIN_RANGO:g}")
    return "; ".join(motivos)


def analizar_por_grupo(df: pd.DataFrame, grupo: str = "entidad",
                       nivel: int = 1, min_n: int | None = None) -> pd.DataFrame:
    """Aplica el analisis de Benford a cada valor de una columna de agrupacion."""
    rows = []
    min_n = BENFORD_MIN_N if min_n is None else min_n
    for clave, g in df.groupby(grupo):
        r = analizar(g["monto_adjudicado"], nivel=nivel, nombre=str(clave))
        r[grupo] = clave
        rows.append(r)
    out = pd.DataFrame(rows)
    if out.empty:
        return out
    out["aplicable_y_n"] = out["aplicable"] & (out["n"] >= min_n)
    return out.sort_values(["aplicable", "mad"], ascending=[False, False]).reset_index(drop=True)


def analizar_global(df: pd.DataFrame) -> tuple[dict, dict]:
    """Analisis global de primer y dos primeros digitos."""
    r1 = analizar(df["monto_adjudicado"], nivel=1, nombre="Global")
    r2 = analizar(df["monto_adjudicado"], nivel=2, nombre="Global")
    return r1, r2


def serie_anual(df: pd.DataFrame, nivel: int = 1) -> pd.DataFrame:
    """Analisis de Benford por anio (primer digito)."""
    rows = []
    for anio, g in df.groupby("anio"):
        r = analizar(g["monto_adjudicado"], nivel=nivel, nombre=str(int(anio)))
        r["anio"] = int(anio)
        rows.append(r)
    return pd.DataFrame(rows).sort_values("anio").reset_index(drop=True)


def sintesis_entidades(df: pd.DataFrame, min_n: int = BENFORD_MIN_N) -> pd.DataFrame:
    """
    Combina el MAD de Benford con el HHI para el analisis de anomalias.

    Devuelve una fila por municipalidad con: n, aplicabilidad, MAD, chi2, p.
    """
    r = analizar_por_grupo(df, "entidad", nivel=1)
    cols = ["entidad", "n", "aplicable", "mad", "chi2", "p_valor", "conformidad",
            "digito_mas_desviado", "max_desviacion_pct"]
    return r[cols].rename(columns={
        "n": "benford_n", "aplicable": "benford_aplicable",
        "mad": "benford_mad", "chi2": "benford_chi2", "p_valor": "benford_p",
        "conformidad": "benford_conformidad",
        "digito_mas_desviado": "benford_digito_desviado",
    })
