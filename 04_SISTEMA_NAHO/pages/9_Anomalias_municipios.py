"""Modulo 9: anomalias en municipalidades."""
from __future__ import annotations

import sys
from pathlib import Path

import plotly.express as px
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from modules import ui  # noqa: E402

ui.config_pagina("Anomalias municipalidades", "⚠️")
ui.sidebar()
ui.page_header("Patrones atípicos en municipalidades", "", "⚠️", "Módulo 9")
st.markdown("Indice compuesto: **40% Isolation Forest + 30% LOF + 30% z robusto**. "
            "Un valor alto indica atipicidad estadistica, no corrupcion.")

a = ui.requiere_datos("anom_muni")
if a.empty:
    st.stop()

ui.kpis([
    (f"{len(a)}", "Evaluadas", None),
    (f"{int(a['anomalia_if'].sum())}", "Isolation Forest", None),
    (f"{int(a['anomalia_lof'].sum())}", "LOF", None),
    (f"{int(a['anomalia_robusta'].sum())}", "z robusto", None),
    (f"{int((a['n_metodos'] >= 2).sum())}", "Consenso >=2", None),
])

nivel = st.multiselect("Nivel de atipicidad",
                       sorted(a["nivel_atipicidad"].dropna().unique()),
                       default=sorted(a["nivel_atipicidad"].dropna().unique()))
v = a[a["nivel_atipicidad"].isin(nivel)]

c1, c2 = st.columns(2)
c1.plotly_chart(px.scatter(v, x="hhi", y="indice_atipicidad", size="monto_total",
                           color="nivel_atipicidad", hover_name="entidad",
                           color_discrete_sequence=ui.COLORES,
                           title="HHI vs indice de atipicidad"),
                use_container_width=True)
c2.plotly_chart(px.scatter(v, x="n_proveedores", y="indice_atipicidad",
                           size="monto_total", color="nivel_atipicidad",
                           hover_name="entidad", color_discrete_sequence=ui.COLORES,
                           title="Proveedores vs atipicidad"),
                use_container_width=True)

p = ui.figura("fig17_indice_atipicidad.png")
if p:
    st.image(str(p), use_container_width=True)

st.markdown("#### Ranking y motivos")
cols = {"ranking_atipicidad": "#", "entidad": "Municipalidad",
        "provincia": "Provincia", "clasificacion_rural": "Clasificacion",
        "indice_atipicidad": "Indice", "nivel_atipicidad": "Nivel",
        "n_metodos": "Metodos", "motivos": "Motivos"}
ui.tabla(v.sort_values("indice_atipicidad", ascending=False), cols, n=97, alto=480)

st.error("La atipicidad estadistica es una senal para revision documentaria. "
         "No constituye prueba de corrupcion, fraude ni responsabilidad.")
ui.pie_datos()
