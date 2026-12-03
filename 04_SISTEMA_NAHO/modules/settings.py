"""
Configuracion central del proyecto NAHO.

Todas las rutas se resuelven a partir de la raiz del proyecto (D:\\NAHO),
de modo que el sistema funciona sin importar el directorio desde el que se
ejecute (siempre que la estructura de carpetas se conserve).

Autor: Proyecto NAHO
Licencia: uso academico
"""
from __future__ import annotations

import os
from pathlib import Path

# --------------------------------------------------------------------------
# Rutas
# --------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[2]  # ...\D:\NAHO

DIR_ANTECEDENTES = ROOT / "00_ANTECEDENTES"
DIR_INVESTIGACION = ROOT / "01_INVESTIGACION"
DIR_DATOS = ROOT / "02_DATOS"
DIR_CODIGOS = ROOT / "03_CODIGOS"
DIR_SISTEMA = ROOT / "04_SISTEMA_NAHO"
DIR_GRAFICOS = ROOT / "05_GRAFICOS"
DIR_RESULTADOS = ROOT / "06_RESULTADOS"
DIR_DOCUMENTOS = ROOT / "07_DOCUMENTOS_FINALES"
DIR_TESTS = ROOT / "08_TESTS"

DIR_ORIGINALES = DIR_DATOS / "originales"
DIR_PROCESADOS = DIR_DATOS / "procesados"
DIR_LIMPIOS = DIR_DATOS / "limpios"
DIR_SIMULADOS = DIR_DATOS / "simulados"
DIR_DICCIONARIO = DIR_DATOS / "diccionario_datos"

DIR_TABLAS = DIR_RESULTADOS / "tablas"
DIR_INDICADORES = DIR_RESULTADOS / "indicadores"
DIR_ANALISIS = DIR_RESULTADOS / "analisis"
DIR_HALLAZGOS = DIR_RESULTADOS / "hallazgos"

DIR_DB = DIR_SISTEMA / "database"
DIR_CONFIG = DIR_SISTEMA / "config"
DIR_ASSETS = DIR_SISTEMA / "assets"

ALL_DIRS = [
    DIR_ORIGINALES, DIR_PROCESADOS, DIR_LIMPIOS, DIR_SIMULADOS, DIR_DICCIONARIO,
    DIR_TABLAS, DIR_INDICADORES, DIR_ANALISIS, DIR_HALLAZGOS, DIR_DB, DIR_CONFIG,
    DIR_ASSETS, DIR_DOCUMENTOS, DIR_TESTS,
    DIR_GRAFICOS / "descriptivos", DIR_GRAFICOS / "benford", DIR_GRAFICOS / "hhi",
    DIR_GRAFICOS / "redes", DIR_GRAFICOS / "anomalias", DIR_GRAFICOS / "mapas",
]

# --------------------------------------------------------------------------
# Archivos de datos
# --------------------------------------------------------------------------
# Archivos anuales oficiales (fuente: OSCE/OECE - SEACE, descarga del estudiante)
ARCHIVOS_ANUALES = [
    DIR_ORIGINALES / "PUNO_2021_MUNICIPALIDADES.xlsx",
    DIR_ORIGINALES / "PUNO_2022_MUNICIPALIDADES.xlsx",
    DIR_ORIGINALES / "PUNO_2023_MUNICIPALIDADES.xlsx",
    DIR_ORIGINALES / "PUNO_2024_MUNICIPALIDADES.xlsx",
    DIR_ORIGINALES / "PUNO_2025_MUNICIPALIDADES.xlsx",
]
ARCHIVO_CONSOLIDADO = DIR_ORIGINALES / "BASE_FINAL_PUNO_2021-2025.xlsx"
ARCHIVO_CONSOLIDADO_V2 = DIR_ORIGINALES / "BASE_FINAL_PUNO_2021-2025_LIMPIA_V2 (1).xlsx"

#: Archivo principal de analisis. La base consolidada y depurada por la
#: investigadora (3 667 registros) proviene de los cinco exports anuales de
#: SEACE (3 710 registros). Se usa como fuente primaria porque es la base
#: depurada y validada; los archivos anuales quedan como respaldo y para
#: auditoria de provenance.
ARCHIVO_PRINCIPAL = ARCHIVO_CONSOLIDADO_V2

F_CRUDO = DIR_PROCESADOS / "contrataciones_integradas.csv"
F_LIMPIO = DIR_LIMPIOS / "contrataciones_limpias.csv"
F_LOG = DIR_LIMPIOS / "registro_transformaciones.csv"
F_UBIGEO = DIR_DICCIONARIO / "ubigeo_puno.csv"
F_RURALIDAD = DIR_DICCIONARIO / "parametros_ruralidad.csv"

F_MUNI = DIR_PROCESADOS / "municipalidades_indicadores.csv"
F_PROV = DIR_PROCESADOS / "proveedores_indicadores.csv"
F_ARISTAS = DIR_PROCESADOS / "aristas_grafo.csv"
F_NODOS = DIR_PROCESADOS / "nodos_grafo.csv"
F_HHI_MUNI = DIR_PROCESADOS / "hhi_por_municipalidad.csv"
F_HHI_ANIO = DIR_PROCESADOS / "hhi_por_anio.csv"
F_BENFORD = DIR_PROCESADOS / "benford_resultados.csv"
F_BENFORD_DIG = DIR_PROCESADOS / "benford_digitos.csv"
F_ANOM_MUNI = DIR_PROCESADOS / "anomalias_municipalidades.csv"
F_ANOM_PROV = DIR_PROCESADOS / "anomalias_proveedores.csv"
F_RESUMEN = DIR_PROCESADOS / "resumen_general.json"
F_CATALOGO = DIR_DICCIONARIO / "catalogo_datos_abiertos.json"

DB_PATH = DIR_DB / "naho.db"

# --------------------------------------------------------------------------
# Parametros cientificos (documentados en la metodologia)
# --------------------------------------------------------------------------
SEED = 42
ANIO_MIN = 2021
ANIO_MAX = 2025
DEPARTAMENTO = "PUNO"

#: Umbral operacional de densidad poblacional (hab/km2) para ruralidad.
#: Se documenta como criterio OPERACIONAL, no como clasificacion oficial.
UMBRAL_DENSIDAD_RURAL = 50.0

#: Ley de Benford: tamanio minimo de muestra para pruebas de primer digito.
BENFORD_MIN_N = 100
#: Rango dinamico minimo (max/min) recomendado para aplicabilidad.
BENFORD_MIN_RANGO = 100.0
#: Monto minimo (S/) a considerar (evita centavos y montos atipicos de 1-2 digitos).
BENFORD_MONTO_MIN = 10.0

#: HHI (escala 0-10 000, definicion DOJ/FTC de EE.UU.)
HHI_BAJO = 1500.0
HHI_MEDIO = 2500.0

#: Anomalias
CONTAMINACION_IF = 0.05
N_VECINOS_LOF = 20
UMBRAL_Z_ROBUSTO = 3.5

# Estilo de graficos
FIG_DPI = 300
PALETA = ["#1f4e79", "#c55a11", "#2e7d32", "#6a1b9a", "#00838f",
          "#8d6e63", "#ad1457", "#f9a825", "#37474f", "#558b2f"]


def ensure_dirs() -> None:
    """Crea la estructura de carpetas si no existe."""
    for d in ALL_DIRS:
        Path(d).mkdir(parents=True, exist_ok=True)


def rel(path) -> str:
    """Devuelve una ruta relativa a la raiz del proyecto (para trazabilidad)."""
    try:
        return str(Path(path).resolve().relative_to(ROOT))
    except Exception:
        return str(path)


def python_exe() -> str:
    return os.environ.get("PYTHON", "python")
