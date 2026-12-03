"""Modulo 4: indice HHI."""
from __future__ import annotations

import sys
from pathlib import Path

import plotly.express as px
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from modules import ui  # noqa: E402

ui.config_pagina("Concentracion HHI", "🏛️")
ui.sidebar()
ui.page_header("Concentración de proveedores (HHI)", "", "🏙️", "Módulo 4")
st.markdown("`HHI = suma(s_i^2)` con participaciones en porcentaje (escala 0-10 000). "
            "Referencia: <1 500 no concentrado; 1 500-2 500 moderado; >2 500 alto "
            "(adaptacion de umbrales DOJ/FTC, no clasificacion oficial de contrataciones).")

h = ui.requiere_datos("hhi")
if h.empty:
    st.stop()

ui.kpis([
    (f"{h['hhi'].median():,.0f}", "HHI mediano", None),
    (f"{h['hhi'].max():,.0f}", "HHI maximo", None),
    (f"{int((h['hhi'] > 2500).sum())}", "Municipios con HHI > 2 500", None),
    (f"{int((h['hhi'] < 1500).sum())}", "Municipios no concentrados", None),
    (f"{h['n_proveedores'].median():.0f}", "Proveedores (mediana)", None),
])

st.divider()
fig = px.histogram(h, x="hhi", nbins=30, color_discrete_sequence=[ui.COLORES[5]],
                   labels={"hhi": "HHI municipal"})
for x, c in [(1500, ui.COLORES[1]), (2500, ui.COLORES[4])]:
    fig.add_vline(x=x, line_dash="dash", line_color=c)
st.plotly_chart(fig, use_container_width=True)

c1, c2 = st.columns(2)
top = h.nlargest(20, "hhi")
c1.plotly_chart(px.bar(top.sort_values("hhi"), x="hhi", y="entidad", orientation="h",
                       color="clasificacion_rural", color_discrete_sequence=ui.COLORES,
                       title="Top 20 municipalidades por HHI"),
                use_container_width=True)
c2.plotly_chart(px.scatter(h, x="n_proveedores", y="hhi", size="monto_total",
                           color="clasificacion_rural", hover_name="entidad",
                           color_discrete_sequence=ui.COLORES,
                           title="HHI vs numero de proveedores"),
                use_container_width=True)
st.caption("El HHI es sensible al numero de proveedores: con 2 o 3 proveedores "
           "alcanza valores altos por construccion matematica. Interprete siempre "
           "junto a `n_proveedores`, `hhi_normalizado` y `n_efectivo`.")

st.markdown("#### HHI por anio")
ha = ui.cargar("hhi_anio")
if not ha.empty:
    agg = ha.groupby("anio", as_index=False)["hhi"].median()
    st.plotly_chart(px.line(agg, x="anio", y="hhi", markers=True,
                            color_discrete_sequence=[ui.COLORES[0]]),
                    use_container_width=True)

st.markdown("#### Tabla completa")
ui.tabla(h, {"entidad": "Municipalidad", "provincia": "Provincia",
             "clasificacion_rural": "Clasificacion", "n_proveedores": "N prov.",
             "hhi": "HHI", "hhi_normalizado": "HHI norm.",
             "n_efectivo": "N efectivo", "top1_pct": "Top 1 %",
             "interpretacion": "Interpretacion"})
ui.pie_datos()
