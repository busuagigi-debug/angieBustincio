"""Modulo 3: analisis descriptivo."""
from __future__ import annotations

import sys
from pathlib import Path

import plotly.express as px
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from modules import ui  # noqa: E402

ui.config_pagina("Analisis descriptivo", "📈")
ui.sidebar()
ui.page_header(
    "Análisis descriptivo",
    "Evolución temporal, distribución de montos, objetos contractuales y rankings.",
    "📈", "Módulo 3",
)

d = ui.requiere_datos("limpio")
if d.empty:
    st.stop()

for c in ("anio", "monto_adjudicado"):
    if c in d.columns:
        d[c] = __import__("pandas").to_numeric(d[c], errors="coerce")

c1, c2, c3 = st.columns(3)
anios = sorted([int(a) for a in d["anio"].dropna().unique()])
f_anio = c1.multiselect("Anio", anios, default=anios)
objetos = sorted(d["objeto_contractual"].dropna().astype(str).unique())
f_obj = c2.multiselect("Objeto contractual", objetos, default=objetos)
rural = sorted(d["clasificacion_rural"].dropna().astype(str).unique())
f_rur = c3.multiselect("Clasificacion", rural, default=rural)

v = d[d["anio"].isin(f_anio) & d["objeto_contractual"].astype(str).isin(f_obj)
      & d["clasificacion_rural"].astype(str).isin(f_rur)]
st.caption(f"Registros filtrados: {len(v):,}")

ui.kpis([
    (f"{len(v):,}".replace(",", " "), "Items", None),
    (f"S/ {v['monto_adjudicado'].sum()/1e6:,.1f} M", "Monto total", None),
    (f"S/ {v['monto_adjudicado'].median():,.0f}", "Mediana", None),
    (f"{v['entidad'].nunique()}", "Municipalidades", None),
    (f"{v['ruc_proveedor'].nunique():,}".replace(",", " "), "Proveedores", None),
])

st.divider()
g = (v.groupby("anio", as_index=False)
     .agg(registros=("id_registro", "count"), monto=("monto_adjudicado", "sum")))
fig = px.bar(g, x="anio", y="monto", text_auto=".2s", color_discrete_sequence=[ui.COLORES[0]],
             labels={"anio": "Anio", "monto": "Monto adjudicado (S/)"})
fig2 = px.line(g, x="anio", y="registros", markers=True,
               color_discrete_sequence=[ui.COLORES[1]])
st.plotly_chart(fig, use_container_width=True)
st.plotly_chart(fig2, use_container_width=True)

st.markdown("#### Montos: escala logaritmica")
import numpy as np
m = v.loc[v["monto_adjudicado"] > 0, "monto_adjudicado"]
fig = px.histogram(x=np.log10(m), nbins=50, labels={"x": "log10(monto S/)"},
                   color_discrete_sequence=[ui.COLORES[4]])
st.plotly_chart(fig, use_container_width=True)

st.markdown("#### Top municipalidades y proveedores")
t1, t2 = st.columns(2)
muni = (v.groupby(["entidad", "clasificacion_rural"], as_index=False)["monto_adjudicado"]
        .sum().nlargest(15, "monto_adjudicado"))
t1.plotly_chart(px.bar(muni, x="monto_adjudicado", y="entidad", orientation="h",
                       color="clasificacion_rural", color_discrete_sequence=ui.COLORES),
                use_container_width=True)
prov = (v.groupby("proveedor", as_index=False)["monto_adjudicado"]
        .sum().nlargest(15, "monto_adjudicado"))
t2.plotly_chart(px.bar(prov, x="monto_adjudicado", y="proveedor", orientation="h",
                       color_discrete_sequence=[ui.COLORES[2]]),
                use_container_width=True)

st.markdown("#### Tabla de registros")
ui.tabla(v.sort_values("monto_adjudicado", ascending=False),
         {"id_registro": "ID", "entidad": "Municipalidad", "anio": "Anio",
          "objeto_contractual": "Objeto", "proveedor": "Proveedor",
          "monto_adjudicado": "Monto S/", "tipo_proceso": "Proceso"},
         n=200)
ui.pie_datos()
