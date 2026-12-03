"""Modulo 5: Ley de Benford."""
from __future__ import annotations

import sys
from pathlib import Path

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from modules import ui  # noqa: E402

ui.config_pagina("Ley de Benford", "🔢")
ui.sidebar()
ui.page_header("Ley de Benford", "", "🔢", "Módulo 5")
st.markdown("Se aplica **solo** cuando la muestra tiene `n >= 100` y un rango "
            "dinamico `max/min >= 100`; de lo contrario el resultado se marca como "
            "no aplicable y no se usa como evidencia.")

dig = ui.requiere_datos("benford_digitos")
if dig.empty:
    st.stop()

fig = go.Figure()
fig.add_bar(x=dig["digito"], y=dig["pct_observado"], name="Observado",
            marker_color=ui.COLORES[0])
fig.add_bar(x=dig["digito"], y=dig["pct_esperado"], name="Benford esperado",
            marker_color=ui.COLORES[1])
fig.update_layout(barmode="group", xaxis_title="Primer digito",
                  yaxis_title="Frecuencia (%)", title="Primer digito")
st.plotly_chart(fig, use_container_width=True)

ben = ui.cargar("benford")
if not ben.empty:
    g = ben.iloc[0]
    ui.kpis([
        (f"{g.get('n', 0):,}".replace(",", " "), "n", None),
        (f"{g.get('mad', 0):.5f}", "MAD", "Desviacion absoluta media"),
        (f"{g.get('chi2', 0):.1f}", "Chi-cuadrado", None),
        (f"{g.get('p_valor', 0):.3g}", "p-valor", None),
        (str(g.get("conformidad", "—")), "Conformidad", "Umbrales de Nigrini (2012)"),
    ])
    st.info(f"Aplicable: **{g.get('aplicable')}**. Digito mas desviado: "
            f"**{int(g.get('digito_mas_desviado', 0))}** "
            f"({g.get('max_desviacion_pct', 0):.2f} puntos porcentuales).")

st.markdown("#### Tabla de frecuencias")
ui.tabla(dig, {"digito": "Digito", "frecuencia_observada": "Observado (n)",
               "frecuencia_esperada": "Esperado (n)", "pct_observado": "% obs.",
               "pct_esperado": "% esp.", "desviacion_pct": "Desviacion (pp)"})

st.markdown("#### Benford por anio")
ba = ui.cargar("benford_anual")
if not ba.empty:
    st.plotly_chart(px.line(ba, x="anio", y="mad", markers=True,
                            color_discrete_sequence=[ui.COLORES[0]]),
                    use_container_width=True)

st.markdown("#### Aplicabilidad por municipalidad")
b = ui.cargar("benford")
if not b.empty:
    ap = b[b.get("benford_aplicable", False) == True] if "benford_aplicable" in b else b
    st.caption(f"{len(ap)} de {len(b)} municipalidades cumplen los criterios "
               "de aplicabilidad.")
    ui.tabla(b.sort_values("benford_mad", ascending=False),
             {"entidad": "Municipalidad", "benford_n": "n",
              "benford_aplicable": "Aplicable", "benford_mad": "MAD",
              "benford_p": "p", "benford_conformidad": "Conformidad"}, n=97)

st.warning("Una desviacion de Benford es una senal estadistica que justifica "
           "revision. No demuestra manipulacion ni fraude.")
ui.pie_datos()
