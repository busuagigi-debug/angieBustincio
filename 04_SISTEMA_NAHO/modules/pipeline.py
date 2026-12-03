"""
Orquestador del pipeline NAHO.

Etapas
------
1. Ingesta de los archivos anuales de OSCE/OECE (2021-2025).
2. Limpieza y trazabilidad.
3. Analisis descriptivo.
4. Concentracion (HHI).
5. Ley de Benford.
6. Red bipartita.
7. Deteccion de anomalias.
8. Persistencia (CSV, JSON, SQLite).
9. Graficos y reportes (modulos plots / reporting).

El pipeline es determinista (semilla fija) y reproducible.
"""
from __future__ import annotations

import time
from pathlib import Path
from typing import Callable

import pandas as pd

from . import (anomalies, benford, clean, concentration, descriptive, ingest,
               networks, settings)
from .settings import (DIR_GRAFICOS, DIR_INDICADORES, DIR_LIMPIOS,
                       DIR_PROCESADOS, DIR_TABLAS, F_ANOM_MUNI, F_ANOM_PROV,
                       F_ARISTAS, F_BENFORD, F_BENFORD_DIG, F_CRUDO, F_HHI_ANIO,
                       F_HHI_MUNI, F_LIMPIO, F_LOG, F_MUNI, F_NODOS, F_PROV,
                       F_RESUMEN, SEED)
from .utils import now_iso, save_json


def _paso(msg: str, progress: Callable | None, pct: float | None = None) -> None:
    if progress:
        progress(msg, pct)
    print(f"[NAHO] {msg}")


# --------------------------------------------------------------------------
# Datos
# --------------------------------------------------------------------------
def preparar_datos(progress: Callable | None = None,
                   archivos=None, guardar: bool = True) -> tuple[pd.DataFrame, dict]:
    """Ingesta + limpieza. Devuelve el dataset limpio y el reporte de ingesta."""
    settings.ensure_dirs()
    _paso("Leyendo archivos de contrataciones...", progress, 0.05)
    if archivos is None and Path(settings.ARCHIVO_PRINCIPAL).exists():
        archivos = [settings.ARCHIVO_PRINCIPAL]
    crudo, rep = ingest.cargar_datos(archivos)
    if guardar:
        clean.guardar(crudo, F_CRUDO)

    _paso(f"Limpiando {len(crudo):,} registros...", progress, 0.15)
    bit = clean.Bitacora()
    df = clean.limpiar(crudo, bitacora=bit)

    if guardar:
        clean.guardar(df, F_LIMPIO)
        bit.save(F_LOG)
    rep["filas_limpias"] = int(len(df))
    rep["bitacora"] = bit.to_frame()
    _paso(f"Dataset limpio: {len(df):,} registros, "
          f"{df['entidad'].nunique()} municipalidades, "
          f"{df['ruc_proveedor'].nunique():,} proveedores", progress, 0.25)
    return df, rep


# --------------------------------------------------------------------------
# Analisis
# --------------------------------------------------------------------------
def ejecutar_analisis(df: pd.DataFrame, progress: Callable | None = None,
                      guardar: bool = True) -> dict:
    """Ejecuta todos los analisis y devuelve un diccionario de resultados."""
    R: dict = {"df": df}
    R["resumen"] = descriptive.resumen_general(df)
    R["por_anio"] = descriptive.por_anio(df)
    R["por_objeto"] = descriptive.por_objeto(df)
    R["por_tipo_proceso"] = descriptive.por_tipo_proceso(df)
    R["ranking_municipalidades"] = descriptive.ranking_municipalidades(df, top=None)
    R["ranking_proveedores"] = descriptive.ranking_proveedores(df, top=None)
    R["matriz_mp"] = descriptive.matriz_municipalidad_proveedor(df)
    R["distribucion_montos"] = descriptive.distribucion_montos(df)

    _paso("Calculando concentracion (HHI)...", progress, 0.35)
    R["hhi_muni"] = concentration.tabla_sintesis(df)
    R["hhi_anio_muni"] = concentration.hhi_por_anio(df)
    R["hhi_anio"] = concentration.hhi_agregado_anual(df)
    R["hhi_global"] = concentration.hhi_global(df)
    R["participacion"] = concentration.participacion_proveedores(df)

    _paso("Aplicando Ley de Benford...", progress, 0.45)
    b1, b2 = benford.analizar_global(df)
    R["benford_global_1"] = b1
    R["benford_global_2"] = b2
    R["benford_tabla_1"] = benford.tabla_frecuencias(df["monto_adjudicado"], 1)
    R["benford_tabla_2"] = benford.tabla_frecuencias(df["monto_adjudicado"], 2)
    R["benford_anual"] = benford.serie_anual(df)
    R["benford_entidades"] = benford.sintesis_entidades(df)
    R["benford_aplicables"] = int(R["benford_entidades"]["benford_aplicable"].sum())

    _paso("Construyendo la red bipartita...", progress, 0.55)
    G = networks.construir_grafo(df)
    R["grafo"] = G
    R["red_global"] = networks.metricas_globales(G)
    nodos = networks.metricas_nodos(G)
    com, Q = networks.metricas_comunidades(G)
    R["red_global"]["modularidad"] = round(Q, 4)
    R["red_global"]["comunidades"] = int(len(com))
    R["nodos"] = nodos
    R["comunidades"] = com
    R["aristas"] = networks.tabla_aristas(G, df)
    R["proveedores_compartidos"] = networks.proveedores_compartidos(df)
    R["proyeccion_muni"] = networks.proyeccion_municipalidades(G, df)
    R["red_anual"] = networks.evolucion_anual(df)
    R["centralidad_anual"] = networks.centralidad_por_anio(df)

    _paso("Detectando patrones atipicos...", progress, 0.7)
    R["anom_muni"] = anomalies.detectar_municipalidades(
        df, R["hhi_muni"], R["benford_entidades"], nodos)
    R["anom_prov"] = anomalies.detectar_proveedores(df, nodos)
    R["pares_repetitivos"] = anomalies.pares_repetitivos(df)
    R["resumen_anomalias_muni"] = anomalies.resumen_anomalias(R["anom_muni"])
    R["resumen_anomalias_prov"] = anomalies.resumen_anomalias(R["anom_prov"])

    _paso("Ejecutando pruebas inferenciales...", progress, 0.78)
    from . import inferential
    R["inferencial"] = inferential.ejecutar_todo(df, R["hhi_muni"], R["anom_muni"])

    R["meta"] = {
        "fecha_ejecucion": now_iso(),
        "semilla": SEED,
        "version_sistema": "1.0.0",
        "periodo": [int(df["anio"].min()), int(df["anio"].max())],
        "fuente": "OSCE/OECE - SEACE (datos abiertos), archivos anuales Puno",
    }

    if guardar:
        _guardar_resultados(R)
    return R


def _guardar_resultados(R: dict) -> None:
    for d in (DIR_PROCESADOS, DIR_TABLAS, DIR_INDICADORES):
        Path(d).mkdir(parents=True, exist_ok=True)

    tablas = {
        F_MUNI: R["ranking_municipalidades"],
        F_PROV: R["ranking_proveedores"],
        F_HHI_MUNI: R["hhi_muni"],
        F_HHI_ANIO: R["hhi_anio_muni"],
        F_BENFORD: R["benford_entidades"],
        F_BENFORD_DIG: R["benford_tabla_1"],
        F_ANOM_MUNI: R["anom_muni"],
        F_ANOM_PROV: R["anom_prov"],
        F_ARISTAS: R["aristas"],
        F_NODOS: R["nodos"],
        DIR_TABLAS / "descriptivo_por_anio.csv": R["por_anio"],
        DIR_TABLAS / "descriptivo_por_objeto.csv": R["por_objeto"],
        DIR_TABLAS / "descriptivo_por_tipo_proceso.csv": R["por_tipo_proceso"],
        DIR_TABLAS / "descriptivo_distribucion_montos.csv":
            pd.DataFrame([R["distribucion_montos"]]),
        DIR_TABLAS / "hhi_agregado_anual.csv": R["hhi_anio"],
        DIR_TABLAS / "benford_anual.csv": R["benford_anual"],
        DIR_TABLAS / "benford_dos_digitos.csv": R["benford_tabla_2"],
        DIR_TABLAS / "red_comunidades.csv": R["comunidades"],
        DIR_TABLAS / "red_evolucion_anual.csv": R["red_anual"],
        DIR_TABLAS / "red_centralidad_anual.csv": R["centralidad_anual"],
        DIR_TABLAS / "proveedores_compartidos.csv": R["proveedores_compartidos"],
        DIR_TABLAS / "proyeccion_municipalidades.csv": R["proyeccion_muni"],
        DIR_TABLAS / "pares_repetitivos.csv": R["pares_repetitivos"],
        DIR_TABLAS / "inferencial.csv": R.get("inferencial"),
        DIR_INDICADORES / "hhi_global.csv": pd.DataFrame([R["hhi_global"]]),
        DIR_INDICADORES / "benford_global.csv": pd.DataFrame([R["benford_global_1"]]),
        DIR_INDICADORES / "red_global.csv": pd.DataFrame([R["red_global"]]),
        DIR_INDICADORES / "resumen_anomalias_municipalidades.csv":
            pd.DataFrame([R["resumen_anomalias_muni"]]),
        DIR_INDICADORES / "resumen_anomalias_proveedores.csv":
            pd.DataFrame([R["resumen_anomalias_prov"]]),
    }
    for path, df in tablas.items():
        if df is None:
            continue
        df.to_csv(path, index=False, encoding="utf-8-sig")

    save_json({k: v for k, v in R.items()
               if k not in ("df", "grafo") and not isinstance(v, pd.DataFrame)},
              F_RESUMEN)


# --------------------------------------------------------------------------
# Ejecucion completa
# --------------------------------------------------------------------------
def ejecutar_todo(progress: Callable | None = None,
                  generar_graficos: bool = True,
                  generar_reportes: bool = False,
                  archivos=None) -> dict:
    t0 = time.time()
    df, rep = preparar_datos(progress, archivos=archivos)
    R = ejecutar_analisis(df, progress)
    R["ingesta"] = rep

    if generar_graficos:
        from . import plots
        _paso("Generando graficos cientificos...", progress, 0.8)
        R["graficos"] = plots.generar_todos(R)

    from . import db
    _paso("Guardando base de datos SQLite...", progress, 0.9)
    db.guardar_tablas({
        "contrataciones": df,
        "municipalidades": R["ranking_municipalidades"],
        "proveedores": R["ranking_proveedores"],
        "hhi_municipalidad": R["hhi_muni"],
        "hhi_anio": R["hhi_anio_muni"],
        "benford_entidad": R["benford_entidades"],
        "benford_digitos": R["benford_tabla_1"],
        "nodos_red": R["nodos"],
        "aristas_red": R["aristas"],
        "comunidades": R["comunidades"],
        "anomalias_municipalidades": R["anom_muni"],
        "anomalias_proveedores": R["anom_prov"],
        "pares_repetitivos": R["pares_repetitivos"],
        "registro_transformaciones": rep.get("bitacora"),
    })

    if generar_reportes:
        from . import reporting
        _paso("Generando documentos...", progress, 0.95)
        R["documentos"] = reporting.generar_todo(R)

    R["duracion_seg"] = round(time.time() - t0, 1)
    _paso(f"Proceso completado en {R['duracion_seg']} s", progress, 1.0)
    return R


if __name__ == "__main__":
    ejecutar_todo(generar_reportes=False)
