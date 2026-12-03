"""Modulo 8: comunidades."""
from __future__ import annotations

import sys
from pathlib import Path

import plotly.express as px
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from modules import ui  # noqa: E402

ui.config_pagina("Comunidades", "🧩")
ui.sidebar()
ui.page_header("Comunidades y modularidad", "", "🧩", "Módulo 8")
st.markdown("Deteccion de comunidades con el algoritmo de Louvain sobre el grafo "
            "ponderado. La modularidad Q mide la fuerza de la particion "
            "(Q > 0,3 sugiere estructura comunitaria clara).")

c = ui.requiere_datos("comunidades")
if c.empty:
    st.stop()

n = ui.cargar("nodos")
if not n.empty:
    q = None
    try:
        import networkx as nx
        from modules.networks import construir_grafo, metricas_comunidades
        d = ui.cargar("limpio")
        if not d.empty:
            G = construir_grafo(d)
            _, q = metricas_comunidades(G)
    except Exception:
        q = None
    if q is not None:
        st.metric("Modularidad Q", f"{q:.4f}")

st.plotly_chart(px.bar(c.head(20).sort_values("nodos"), x="nodos", y=c.head(20)
                       .sort_values("nodos")["comunidad"].astype(str),
                       orientation="h", color_discrete_sequence=[ui.COLORES[3]],
                       labels={"y": "Comunidad", "x": "Nodos"}),
                use_container_width=True)

st.markdown("#### Tabla de comunidades")
ui.tabla(c, {"comunidad": "Comunidad", "nodos": "Nodos",
             "municipalidades": "Municipalidades", "proveedores": "Proveedores",
             "aristas_internas": "Aristas internas", "monto_interno": "Monto S/",
             "densidad_interna": "Densidad"})

st.markdown("#### Composicion de la comunidad seleccionada")
if not n.empty:
    cid = st.selectbox("Comunidad", sorted(n["comunidad"].dropna().unique()))
    sub = n[n["comunidad"] == cid]
    st.caption(f"{len(sub)} nodos, {int((sub['tipo'] == 'municipalidad').sum())} "
               "municipalidades y "
               f"{int((sub['tipo'] == 'proveedor').sum())} proveedores.")
    ui.tabla(sub, {"nombre": "Nombre", "tipo": "Tipo", "grado": "Grado",
                   "fuerza_monto": "Fuerza S/"}, n=100)

st.info("Las comunidades agrupan municipalidades y proveedores que interactuan "
        "mas entre si que con el resto. Pueden reflejar cercania geografica, "
        "especializacion sectorial o relaciones comerciales recurrentes.")
ui.pie_datos()
