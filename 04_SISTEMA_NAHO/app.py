"""
NAHO - Sistema de detección de patrones atípicos en contrataciones
municipales de Puno, 2021-2025.

Módulo 1: Inicio y resumen ejecutivo.
Ejecutar con:  streamlit run app.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ))

from modules import ui  # noqa: E402

ui.config_pagina("Inicio", "🏛️")
ui.sidebar()

res = ui.cargar_json("resumen")

ui.hero(
    "NAHO<span style='color:#FD801E'>.</span>",
    "Detección de patrones atípicos en contrataciones de municipalidades "
    "rurales de Puno, 2021–2025, modeladas como una red bipartita ponderada "
    "municipalidad–proveedor.",
    badges=[
        "Red bipartita ponderada",
        "Concentración HHI",
        "Ley de Benford",
        "Isolation Forest · LOF",
        "Datos reales OSCE/OECE–SEACE",
    ],
    eyebrow="Sistema de análisis · Puno 2021–2025",
)

if not res:
    ui.callout(
        "Aún no hay resultados generados",
        "Ejecute el pipeline para producir las tablas, figuras y documentos:",
        tono="info", icono="ℹ️",
    )
    st.code("python 03_CODIGOS/ejecutar_pipeline.py --todo", language="bash")
    st.stop()

registros = f"{res.get('registros', 0):,}".replace(",", " ")
proveedores = f"{res.get('proveedores', 0):,}".replace(",", " ")
monto = f"{res.get('monto_total', 0) / 1e6:,.1f}".replace(",", " ")

ui.kpi_cards([
    (registros, "Ítems adjudicados", "2021–2025", "📦"),
    (f"{res.get('municipalidades', 0)}", "Municipalidades", "97 distritales", "🏛️"),
    (proveedores, "Proveedores", "RUC únicos", "🏢"),
    (f"S/ {monto} M", "Monto adjudicado", "Soles corrientes", "💰"),
    (f"{res.get('municipalidades_rurales', 0)}", "Rurales", "Criterio NAHO", "🌄"),
])

ui.section("Panorama general", "Evolución del gasto y composición por objeto contractual.")

c1, c2 = st.columns([1.3, 1], gap="large")

with c1:
    d = ui.cargar("por_anio")
    if not d.empty:
        import plotly.graph_objects as go

        fig = go.Figure()
        fig.add_bar(
            x=d["anio"], y=d["monto_total"] / 1e6, name="Monto (S/ M)",
            marker_color=ui.COLORES[0], marker_line_width=0,
            text=[f"{v:,.0f}" for v in d["monto_total"] / 1e6],
            textposition="outside", textfont_color="#C3CCD9",
            hovertemplate="%{x}: S/ %{y:,.1f} M<extra></extra>",
        )
        fig.add_scatter(
            x=d["anio"], y=d["registros"], name="Ítems",
            mode="lines+markers", yaxis="y2",
            line=dict(color=ui.COLORES[1], width=3),
            marker=dict(size=8, color=ui.COLORES[1]),
            hovertemplate="%{x}: %{y} ítems<extra></extra>",
        )
        fig.update_layout(
            title="Evolución anual del monto adjudicado",
            yaxis=dict(title="S/ millones"),
            yaxis2=dict(title="Ítems", overlaying="y", side="right",
                        showgrid=False),
            legend=dict(orientation="h", y=1.14, x=0),
            height=390,
        )
        st.plotly_chart(fig, use_container_width=True)

with c2:
    d = ui.cargar("por_objeto")
    if not d.empty:
        fig = px.pie(d, names="objeto_contractual", values="monto_total",
                     hole=0.55, color_discrete_sequence=ui.COLORES)
        fig.update_traces(textinfo="percent", textposition="inside",
                          insidetextfont=dict(color="#FFFFFF", size=13))
        fig.update_layout(showlegend=True, height=390,
                          legend=dict(orientation="v", x=1.0, y=0.5),
                          title="Distribución por objeto contractual",
                          margin=dict(l=10, r=10, t=52, b=10))
        st.plotly_chart(fig, use_container_width=True)

# --------------------------------------------------------------------------
# Hallazgos principales
# --------------------------------------------------------------------------
ui.section("Hallazgos principales", "Señales estadísticas que orientan la revisión documentaria.")

hhi = ui.cargar("hhi")
ben = ui.cargar("benford_global")
anom = ui.cargar("anom_muni")
red = ui.cargar("red_global")

tarjetas: list[tuple[str, str, str]] = []
if not hhi.empty:
    med = hhi["hhi"].median()
    altas = int((hhi["hhi"] > 2500).sum())
    tarjetas.append((f"{med:,.0f}".replace(",", " "), "HHI municipal mediano",
                     f"{altas} de {len(hhi)} municipalidades superan el umbral "
                     "de 2 500 (adaptación DOJ/FTC)."))
if not ben.empty:
    g = ben.iloc[0]
    tarjetas.append((f"{g.get('mad', float('nan')):.4f}".replace(".", ","),
                     "MAD de Benford (global)",
                     "No conformidad en el primer dígito; aplicable solo a 4 "
                     "de 97 municipalidades."))
if not anom.empty:
    n2 = int((anom.get("n_metodos", pd.Series(dtype=int)) >= 2).sum())
    tarjetas.append((f"{n2}", "Municipios con consenso ≥ 2",
                     "Isolation Forest + LOF + z robusto. Señal para auditoría, "
                     "no prueba de irregularidad."))
if not red.empty:
    r = red.iloc[0]
    tarjetas.append((f"{r.get('modularidad', float('nan')):.2f}".replace(".", ","),
                     "Modularidad de la red",
                     f"{int(r.get('comunidades', 0))} comunidades y "
                     f"{int(r.get('proveedores_compartidos', 0))} proveedores "
                     "compartidos entre municipalidades."))

if tarjetas:
    ui.info_cards(tarjetas)

ui.callout(
    "Advertencia metodológica",
    "La atipicidad estadística es una señal para revisión documentaria. "
    "No constituye prueba de corrupción, fraude ni responsabilidad administrativa.",
    tono="warn", icono="⚠️",
)

# --------------------------------------------------------------------------
# Módulos del sistema
# --------------------------------------------------------------------------
ui.section("Módulos del sistema", "Recorra el análisis desde la carga de datos hasta las descargas.")

ui.nav_grid([
    ("pages/2_Carga_de_datos.py", "Carga de datos", "📥",
     "Importación de Excel/CSV, validación y trazabilidad."),
    ("pages/3_Descriptivo.py", "Descriptivo", "📈",
     "Evolución, montos, objetos, procesos y rankings."),
    ("pages/4_HHI.py", "Concentración HHI", "🏙️",
     "Concentración de proveedores por municipalidad y año."),
    ("pages/5_Benford.py", "Ley de Benford", "🔢",
     "Primer y dos primeros dígitos, aplicabilidad y MAD."),
    ("pages/6_Red_bipartita.py", "Red bipartita", "🕸️",
     "Grafo municipalidad–proveedor y métricas globales."),
    ("pages/7_Centralidades.py", "Centralidades", "🎯",
     "Grado, intermediación, cercanía y rankings."),
    ("pages/8_Comunidades.py", "Comunidades", "🧩",
     "Louvain, modularidad y subredes territoriales."),
    ("pages/9_Anomalias_municipios.py", "Anomalías municipios", "⚠️",
     "Isolation Forest, LOF y z robusto."),
    ("pages/10_Anomalias_proveedores.py", "Anomalías proveedores", "🏢",
     "Proveedores atípicos y pares repetitivos."),
    ("pages/11_Inferencia.py", "Inferencia", "🧪",
     "Pruebas no paramétricas y comparación rural–urbano."),
    ("pages/12_Descargas.py", "Descargas", "⬇️",
     "Tablas, figuras y documentos finales."),
], cols=3)

ui.pie_datos()
