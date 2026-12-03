"""Modulo 11: pruebas inferenciales y comparacion rural-urbano."""
from __future__ import annotations

import sys
from pathlib import Path

import plotly.express as px
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from modules import ui  # noqa: E402

ui.config_pagina("Inferencia", "🧪")
ui.sidebar()
ui.page_header("Pruebas inferenciales", "", "🧪", "Módulo 11")
st.markdown("Pruebas no parametricas con correccion de Holm-Bonferroni. "
            "Los resultados describen diferencias y asociaciones; no establecen "
            "causalidad.")

inf = ui.cargar("inferencial")
if inf.empty:
    st.warning("No se encontro la tabla inferencial. Ejecute el pipeline.")
else:
    st.dataframe(inf, use_container_width=True)
    st.download_button("Descargar resultados inferenciales",
                       inf.to_csv(index=False).encode("utf-8-sig"),
                       file_name="inferencial.csv", mime="text/csv")

h = ui.cargar("hhi")
if not h.empty:
    st.markdown("#### HHI segun clasificacion rural")
    fig = px.box(h, x="clasificacion_rural", y="hhi", points="all",
                 color="clasificacion_rural", color_discrete_sequence=ui.COLORES,
                 labels={"clasificacion_rural": "Clasificacion", "hhi": "HHI"})
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("#### Dispersion HHI vs monto")
    fig = px.scatter(h, x="monto_total", y="hhi", color="provincia",
                     hover_name="entidad", log_x=True,
                     color_discrete_sequence=ui.COLORES)
    st.plotly_chart(fig, use_container_width=True)

st.info("La clasificacion rural/urbano es un criterio operacional del proyecto "
        "basado en densidad y poblacion estimada (INEI 2020), no una "
        "clasificacion oficial. Se recomienda análisis de sensibilidad.")
ui.pie_datos()
