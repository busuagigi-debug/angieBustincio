"""Modulo 7: centralidades."""
from __future__ import annotations

import sys
from pathlib import Path

import plotly.express as px
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from modules import ui  # noqa: E402

ui.config_pagina("Centralidades", "🎯")
ui.sidebar()
ui.page_header("Centralidades de la red", "", "🎯", "Módulo 7")
st.markdown("Las centralidades describen posicion topologica. Un valor alto "
            "indica conectividad o intermediacion, **no** irregularidad.")

n = ui.requiere_datos("nodos")
if n.empty:
    st.stop()

tipo = st.radio("Tipo de nodo", ["proveedor", "municipalidad"], horizontal=True)
v = n[n["tipo"] == tipo].copy()
metrica = st.selectbox("Metrica", ["grado", "betweenness", "closeness", "fuerza_monto"])

top = v.nlargest(20, metrica)
fig = px.bar(top.sort_values(metrica), x=metrica, y="nombre", orientation="h",
             color_discrete_sequence=[ui.COLORES[0] if tipo == "municipalidad" else ui.COLORES[2]],
             title=f"Top 20 {tipo} por {metrica}")
st.plotly_chart(fig, use_container_width=True)

st.markdown("#### Tabla de nodos")
ui.tabla(v.sort_values(metrica, ascending=False),
         {"nombre": "Nombre", "tipo": "Tipo", "grado": "Grado",
          "fuerza_monto": "Fuerza (S/)", "betweenness": "Betweenness",
          "closeness": "Closeness", "comunidad": "Comunidad"}, n=100)

st.markdown("#### Centralidad por anio (proveedores)")
ca = ui.cargar("centralidad_anual")
if not ca.empty:
    st.dataframe(ca, use_container_width=True, hide_index=True)
ui.pie_datos()
