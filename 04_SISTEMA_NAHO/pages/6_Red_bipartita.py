"""Modulo 6: red bipartita."""
from __future__ import annotations

import sys
from pathlib import Path

import plotly.express as px
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from modules import ui  # noqa: E402

ui.config_pagina("Red bipartita", "🕸️")
ui.sidebar()
ui.page_header("Red bipartita municipalidad–proveedor", "", "🕸️", "Módulo 6")
st.markdown("Grafo no dirigido y ponderado. Los nodos se dividen en "
            "municipalidades y proveedores; las aristas solo conectan tipos "
            "distintos. El peso es el monto adjudicado acumulado.")

ar = ui.requiere_datos("aristas")
if ar.empty:
    st.stop()

ui.kpis([
    (f"{ar['entidad'].nunique()}", "Municipalidades", None),
    (f"{ar['ruc_proveedor'].nunique():,}".replace(",", " "), "Proveedores", None),
    (f"{len(ar):,}".replace(",", " "), "Aristas", None),
    (f"S/ {ar['peso_monto'].sum()/1e6:,.1f} M", "Monto en aristas", None),
])

p = ui.figura("fig13_red_bipartita.png")
if p:
    st.image(str(p), use_container_width=True)

st.markdown("#### Evolucion anual de la red")
ra = ui.cargar("red_anual")
if not ra.empty:
    st.dataframe(ra, use_container_width=True, hide_index=True)
    st.plotly_chart(px.line(ra, x="red", y=["nodos", "aristas"], markers=True,
                            color_discrete_sequence=ui.COLORES),
                    use_container_width=True)

st.markdown("#### Proveedores compartidos")
pc = ui.cargar("proveedores_compartidos")
if not pc.empty:
    st.caption(f"{len(pc)} proveedores atienden a dos o mas municipalidades.")
    ui.tabla(pc, {"proveedor": "Proveedor", "municipalidades": "Municipalidades",
                  "monto_total": "Monto S/", "adjudicaciones": "Adjudicaciones",
                  "provincias": "Provincias"}, n=100)

st.markdown("#### Aristas de mayor peso")
ui.tabla(ar, {"entidad": "Municipalidad", "proveedor": "Proveedor",
              "peso_monto": "Monto S/", "n_adjudicaciones": "N adjudicaciones",
              "pct_monto_global": "% del total"}, n=100)
ui.pie_datos()
