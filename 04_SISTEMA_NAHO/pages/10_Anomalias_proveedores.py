"""Modulo 10: anomalias en proveedores y pares repetitivos."""
from __future__ import annotations

import sys
from pathlib import Path

import plotly.express as px
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from modules import ui  # noqa: E402

ui.config_pagina("Anomalias proveedores", "🏢")
ui.sidebar()
ui.page_header("Patrones atípicos en proveedores", "", "🏢", "Módulo 10")
st.markdown("Se evalua cobertura territorial, monto, dependencia de un cliente, "
            "diversidad de objetos y centralidad en la red.")

a = ui.requiere_datos("anom_prov")
if a.empty:
    st.stop()

ui.kpis([
    (f"{len(a):,}".replace(",", " "), "Evaluados", None),
    (f"{int(a['anomalia_if'].sum())}", "Isolation Forest", None),
    (f"{int(a['anomalia_lof'].sum())}", "LOF", None),
    (f"{int((a['n_metodos'] >= 2).sum())}", "Consenso >=2", None),
    (f"{int((a['n_metodos'] >= 3).sum())}", "Consenso 3", None),
])

top = a.nlargest(20, "indice_atipicidad")
st.plotly_chart(px.bar(top.sort_values("indice_atipicidad"),
                       x="indice_atipicidad", y="proveedor", orientation="h",
                       color="nivel_atipicidad", color_discrete_sequence=ui.COLORES,
                       title="Top 20 proveedores por indice de atipicidad"),
                use_container_width=True)

st.plotly_chart(px.scatter(a, x="n_municipalidades", y="indice_atipicidad",
                           size="monto_total", color="nivel_atipicidad",
                           hover_name="proveedor", color_discrete_sequence=ui.COLORES,
                           title="Cobertura territorial vs atipicidad"),
                use_container_width=True)

st.markdown("#### Tabla de proveedores")
ui.tabla(a.sort_values("indice_atipicidad", ascending=False),
         {"ranking_atipicidad": "#", "proveedor": "Proveedor",
          "n_municipalidades": "Municipalidades", "monto_total": "Monto S/",
          "indice_atipicidad": "Indice", "nivel_atipicidad": "Nivel",
          "n_metodos": "Metodos", "motivos": "Motivos"}, n=100, alto=480)

st.markdown("#### Pares municipalidad-proveedor recurrentes")
p = ui.cargar("pares")
if not p.empty:
    rep = p[p["recurrente"] == True] if "recurrente" in p else p
    st.caption(f"{len(rep)} pares con 3 o mas adjudicaciones y 50% o mas del "
               "monto municipal.")
    ui.tabla(rep, {"entidad": "Municipalidad", "proveedor": "Proveedor",
                   "adjudicaciones": "N adjudicaciones", "monto_total": "Monto S/",
                   "participacion_pct": "% del municipio", "anios": "Anios"},
             n=100)

st.error("La recurrencia de un proveedor puede explicarse por especializacion, "
         "cercania geografica o capacidad local. No es prueba de fraude.")
ui.pie_datos()
