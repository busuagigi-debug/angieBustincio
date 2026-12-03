"""
Utilidades compartidas por la aplicacion Streamlit NAHO.

Incluye el tema visual oscuro (CSS), componentes de presentacion (hero,
tarjetas, encabezados) y el acceso a los resultados del pipeline.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "04_SISTEMA_NAHO") not in sys.path:
    sys.path.insert(0, str(ROOT / "04_SISTEMA_NAHO"))

DIR_LIMPIOS = ROOT / "02_DATOS" / "limpios"
DIR_PROC = ROOT / "02_DATOS" / "procesados"
DIR_TABLAS = ROOT / "06_RESULTADOS" / "tablas"
DIR_IND = ROOT / "06_RESULTADOS" / "indicadores"
DIR_GRAF = ROOT / "05_GRAFICOS"

COLORES = ["#FD801E", "#3B82F6", "#22C1A6", "#A855F7", "#F43F5E",
           "#EAB308", "#38BDF8", "#84CC16", "#FB7185", "#94A3B8"]

NAV = [
    ("app.py", "Inicio", "🏛️"),
    ("pages/2_Carga_de_datos.py", "Carga de datos", "📥"),
    ("pages/3_Descriptivo.py", "Descriptivo", "📈"),
    ("pages/4_HHI.py", "Concentración HHI", "🏙️"),
    ("pages/5_Benford.py", "Ley de Benford", "🔢"),
    ("pages/6_Red_bipartita.py", "Red bipartita", "🕸️"),
    ("pages/7_Centralidades.py", "Centralidades", "🎯"),
    ("pages/8_Comunidades.py", "Comunidades", "🧩"),
    ("pages/9_Anomalias_municipios.py", "Anomalías municipalidades", "⚠️"),
    ("pages/10_Anomalias_proveedores.py", "Anomalías proveedores", "🏢"),
    ("pages/11_Inferencia.py", "Inferencia", "🧪"),
    ("pages/12_Descargas.py", "Descargas", "⬇️"),
]

_CSS = """
<style>
:root{
  --naho-bg:#0E1116;
  --naho-bg-deep:#0A0D12;
  --naho-panel:#161B24;
  --naho-panel-2:#1F2430;
  --naho-panel-3:#242B38;
  --naho-border:#2A3242;
  --naho-border-soft:#232A38;
  --naho-text:#E8EDF5;
  --naho-muted:#939CB0;
  --naho-dim:#6B7688;
  --naho-accent:#FD801E;
  --naho-accent-2:#FFA45B;
  --naho-blue:#3B82F6;
  --naho-teal:#22C1A6;
  --naho-green:#22C55E;
  --naho-purple:#A855F7;
}

.stApp{
  background:
    radial-gradient(1100px 520px at 88% -10%, rgba(253,128,30,.10), transparent 62%),
    radial-gradient(900px 460px at -6% 4%, rgba(59,130,246,.10), transparent 60%),
    var(--naho-bg);
}
header[data-testid="stHeader"]{ background: transparent; }
.block-container{ padding-top: 1.4rem; padding-bottom: 3.5rem; max-width: 1280px; }

h1, h2, h3, h4, h5, h6{
  color: var(--naho-text) !important;
  font-family: "Segoe UI", "Helvetica Neue", Arial, sans-serif;
  letter-spacing: -0.01em;
}
[data-testid="stMarkdownContainer"] p{
  font-family: "Segoe UI", "Helvetica Neue", Arial, sans-serif;
}

/* ---- Barra lateral ---- */
[data-testid="stSidebarNav"]{ display: none; }
[data-testid="stSidebar"]{
  background: linear-gradient(180deg, #0B0E13 0%, #0E1116 100%);
  border-right: 1px solid var(--naho-border);
}
[data-testid="stSidebarHeader"]{ padding-bottom: 0; }
[data-testid="stSidebar"] [data-testid="stPageLink"] a{
  border-radius: 10px; padding: 4px 9px; color: #C3CCD9;
  transition: background .15s ease, color .15s ease;
}
[data-testid="stSidebar"] [data-testid="stPageLink"] a:hover{
  background: rgba(255,255,255,.05); color: #fff;
}
[data-testid="stSidebar"] [data-testid="stPageLink"] a[aria-current="page"]{
  background: rgba(253,128,30,.14); color: var(--naho-accent-2);
  box-shadow: inset 2px 0 0 var(--naho-accent);
}
.naho-brand{
  background:
    radial-gradient(280px 120px at 100% 0%, rgba(253,128,30,.28), transparent 70%),
    linear-gradient(135deg, #151A23 0%, #1A2130 100%);
  border: 1px solid rgba(253,128,30,.30);
  border-radius: 16px; padding: 16px 18px; color: #fff;
  margin: 2px 0 12px; box-shadow: 0 14px 32px rgba(0,0,0,.45);
}
.naho-brand__logo{ font-size: 1.55rem; font-weight: 900; letter-spacing: .10em; }
.naho-brand__logo span{ color: var(--naho-accent); }
.naho-brand__sub{ font-size: .74rem; color: #AEB8C7; line-height: 1.35; margin-top: 3px; }
.naho-side-status{
  background: var(--naho-panel); border: 1px solid var(--naho-border);
  border-radius: 12px; padding: 10px 12px; font-size: .78rem;
  color: var(--naho-muted); margin-bottom: 10px; line-height: 1.5;
}
.naho-side-status b{ color: var(--naho-accent-2); }
.naho-side-note{
  background: rgba(253,128,30,.07); border: 1px solid rgba(253,128,30,.26);
  border-radius: 12px; padding: 10px 12px; font-size: .72rem;
  color: #E3A468; line-height: 1.4; margin-top: 8px;
}

/* ---- Hero ---- */
.naho-hero{
  position: relative; overflow: hidden; border-radius: 22px;
  padding: 42px 46px 36px; margin-bottom: 1.5rem; color: #fff;
  background:
    radial-gradient(700px 320px at 94% -20%, rgba(253,128,30,.30), transparent 62%),
    radial-gradient(600px 300px at 0% 120%, rgba(59,130,246,.22), transparent 60%),
    linear-gradient(135deg, #12161E 0%, #161B24 58%, #1A2130 100%);
  border: 1px solid var(--naho-border);
  box-shadow: 0 24px 60px rgba(0,0,0,.45), inset 0 1px 0 rgba(255,255,255,.04);
}
.naho-hero::after{
  content: ""; position: absolute; right: -90px; top: -110px;
  width: 320px; height: 320px; border-radius: 50%;
  border: 42px solid rgba(253,128,30,.10);
}
.naho-hero__eyebrow{
  font-size: .72rem; letter-spacing: .22em; text-transform: uppercase;
  color: var(--naho-accent); font-weight: 800;
}
.naho-hero h1{
  color: #fff !important; font-size: 3.4rem; font-weight: 900;
  letter-spacing: -.03em; margin: .25rem 0 .3rem;
}
.naho-hero h1 span{ color: var(--naho-accent); }
.naho-hero p{
  color: #AEB8C7; font-size: 1.06rem; line-height: 1.55;
  max-width: 860px; margin: 0 0 1rem;
}
.naho-badge{
  display: inline-block; background: rgba(255,255,255,.04);
  border: 1px solid #2E3747; color: #C9D2DF;
  padding: 5px 12px; border-radius: 999px; font-size: .76rem;
  margin: 0 6px 6px 0;
}

/* ---- Encabezado de pagina ---- */
.naho-page-head{
  display: flex; gap: 18px; align-items: flex-start;
  padding: 4px 0 18px; border-bottom: 1px solid var(--naho-border);
  margin-bottom: 1.3rem;
}
.naho-page-head__icon{
  width: 56px; height: 56px; border-radius: 16px; flex: 0 0 auto;
  display: flex; align-items: center; justify-content: center;
  font-size: 27px; color: #fff;
  background: linear-gradient(135deg, #FD801E 0%, #C2560A 100%);
  box-shadow: 0 12px 26px rgba(253,128,30,.28);
}
.naho-page-head h1{ font-size: 1.9rem; margin: .05rem 0 .2rem; }
.naho-page-head p{ color: var(--naho-muted); margin: 0; max-width: 920px; }
.naho-page-head__kicker{
  font-size: .7rem; letter-spacing: .18em; color: var(--naho-accent);
  font-weight: 800; text-transform: uppercase;
}

/* ---- Seccion ---- */
.naho-section{ margin: 1.5rem 0 .9rem; }
.naho-section h3{ font-size: 1.25rem; margin: 0 0 .15rem; }
.naho-section p{ color: var(--naho-muted); font-size: .9rem; margin: 0; }

/* ---- Tarjetas KPI ---- */
.naho-kpi{
  position: relative; overflow: hidden;
  background: linear-gradient(180deg, #171D27 0%, #141922 100%);
  border: 1px solid var(--naho-border); border-radius: 16px;
  padding: 17px 18px; box-shadow: 0 10px 30px rgba(0,0,0,.35);
  height: 100%;
}
.naho-kpi::after{
  content: ""; position: absolute; top: 0; left: 18px; right: 18px; height: 2px;
  background: linear-gradient(90deg, var(--naho-accent), transparent);
  opacity: .75;
}
.naho-kpi__value{
  font-size: 1.72rem; font-weight: 800; color: #fff; line-height: 1.1;
  font-variant-numeric: tabular-nums;
}
.naho-kpi__label{
  font-size: .73rem; text-transform: uppercase; letter-spacing: .07em;
  color: var(--naho-muted); font-weight: 700; margin-top: 6px;
}
.naho-kpi__hint{ font-size: .74rem; color: var(--naho-dim); margin-top: 3px; }
.naho-kpi__icon{
  position: absolute; top: 13px; right: 13px; width: 34px; height: 34px;
  display: flex; align-items: center; justify-content: center;
  border-radius: 10px; font-size: 16px;
  background: rgba(253,128,30,.10); border: 1px solid rgba(253,128,30,.22);
}
.naho-kpi{ transition: transform .15s ease, border-color .15s ease; }
.naho-kpi:hover{ transform: translateY(-2px); border-color: rgba(253,128,30,.40); }

@media (max-width: 820px){
  .naho-hero{ padding: 26px 24px; }
  .naho-hero h1{ font-size: 2.2rem; }
  .naho-page-head h1{ font-size: 1.5rem; }
  .block-container{ padding-left: 1rem; padding-right: 1rem; }
}

/* ---- Tarjetas de informacion ---- */
.naho-grid{ display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 16px; }
.naho-card{
  background: linear-gradient(180deg, #171D27 0%, #141922 100%);
  border: 1px solid var(--naho-border); border-radius: 16px;
  padding: 20px; box-shadow: 0 10px 30px rgba(0,0,0,.30);
  transition: transform .15s ease, border-color .15s ease;
}
.naho-card:hover{ transform: translateY(-2px); border-color: rgba(253,128,30,.45); }
.naho-card__value{ font-size: 1.6rem; font-weight: 800; color: var(--naho-accent-2); }
.naho-card__title{ font-weight: 700; color: var(--naho-text); margin-top: 2px; }
.naho-card p{ color: var(--naho-muted); font-size: .87rem; margin: .5rem 0 0; line-height: 1.5; }

/* ---- Avisos ---- */
.naho-callout{
  border-radius: 14px; padding: 15px 18px; border: 1px solid;
  display: flex; gap: 12px; margin: 1rem 0; align-items: flex-start;
}
.naho-callout--warn{ background: rgba(253,128,30,.07); border-color: rgba(253,128,30,.30); }
.naho-callout--info{ background: rgba(59,130,246,.09); border-color: rgba(59,130,246,.30); }
.naho-callout__icon{ font-size: 1.2rem; line-height: 1.2; }
.naho-callout__title{ font-weight: 800; font-size: .9rem; color: var(--naho-accent-2); }
.naho-callout--info .naho-callout__title{ color: #93C5FD; }
.naho-callout p{ margin: .15rem 0 0; color: var(--naho-muted); font-size: .87rem; line-height: 1.5; }

/* ---- Controles nativos ---- */
[data-testid="stMetric"]{
  background: linear-gradient(180deg, #171D27 0%, #141922 100%);
  border: 1px solid var(--naho-border); border-radius: 16px;
  padding: 15px 18px; box-shadow: 0 10px 30px rgba(0,0,0,.32);
}
[data-testid="stMetricLabel"] p{
  font-size: .73rem !important; text-transform: uppercase; letter-spacing: .06em;
  color: var(--naho-muted) !important; font-weight: 700 !important;
}
[data-testid="stMetricValue"]{ color: #fff; font-weight: 800; }
[data-testid="stMetricDelta"]{ font-size: .8rem; }

div[data-testid="stDataFrame"]{
  border: 1px solid var(--naho-border); border-radius: 12px; overflow: hidden;
}
[data-testid="stImage"] img{ border-radius: 14px; }
[data-testid="stAlert"]{ border-radius: 12px; }
[data-testid="stExpander"] details{
  border-radius: 12px; border-color: var(--naho-border);
  background: var(--naho-panel);
}

.stButton > button, .stDownloadButton > button{
  border-radius: 10px; font-weight: 600;
  border: 1px solid var(--naho-border); background: var(--naho-panel-2);
}
.stButton > button:hover, .stDownloadButton > button:hover{
  border-color: rgba(253,128,30,.55); color: var(--naho-accent-2);
}
.stButton > button[kind="primary"]{
  background: linear-gradient(135deg, #FD801E, #F97316);
  border: none; color: #fff;
  box-shadow: 0 10px 22px rgba(253,128,30,.28);
}
.stTabs [data-baseweb="tab-list"]{
  gap: 4px; background: rgba(255,255,255,.04);
  padding: 5px; border-radius: 12px;
}
.stTabs [data-baseweb="tab"]{ border-radius: 9px; padding: 6px 14px; }
.stTabs [aria-selected="true"]{
  background: var(--naho-panel-3); box-shadow: 0 2px 10px rgba(0,0,0,.35);
}

/* ---- Pie ---- */
.naho-footer{
  margin-top: 2.4rem; padding-top: 1rem; border-top: 1px solid var(--naho-border);
  color: var(--naho-dim); font-size: .78rem; line-height: 1.5;
}
</style>
"""


def _aplicar_tema():
    st.markdown(_CSS, unsafe_allow_html=True)
    try:
        import plotly.graph_objects as go
        import plotly.io as pio

        if "naho" not in pio.templates:
            pio.templates["naho"] = go.layout.Template(
                layout=go.Layout(
                    font=dict(family="Segoe UI, Helvetica Neue, Arial, sans-serif",
                              size=13, color="#E8EDF5"),
                    colorway=COLORES,
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    margin=dict(l=40, r=20, t=52, b=40),
                    title=dict(font=dict(size=15, color="#E8EDF5")),
                    xaxis=dict(gridcolor="#2A3242", zerolinecolor="#2A3242",
                               linecolor="#2A3242"),
                    yaxis=dict(gridcolor="#2A3242", zerolinecolor="#2A3242",
                               linecolor="#2A3242"),
                    legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color="#C3CCD9")),
                )
            )
        pio.templates.default = "naho"
    except Exception:
        pass


def config_pagina(titulo: str, icono: str = "📊"):
    st.set_page_config(page_title=f"NAHO | {titulo}", page_icon=icono,
                       layout="wide", initial_sidebar_state="expanded")
    _aplicar_tema()


def sidebar():
    st.sidebar.markdown(
        "<div class='naho-brand'>"
        "<div class='naho-brand__logo'>NAHO<span>.</span></div>"
        "<div class='naho-brand__sub'>Patrones atípicos en contrataciones "
        "municipales de Puno · 2021–2025</div>"
        "</div>",
        unsafe_allow_html=True,
    )

    res = cargar_json("resumen")
    if res:
        registros = f"{res.get('registros', 0):,}".replace(",", " ")
        proveedores = f"{res.get('proveedores', 0):,}".replace(",", " ")
        monto = f"{res.get('monto_total', 0) / 1e6:,.1f}".replace(",", " ")
        st.sidebar.markdown(
            "<div class='naho-side-status'>"
            f"<b>{registros}</b> ítems · "
            f"<b>{res.get('municipalidades', 0)}</b> municipalidades<br>"
            f"<b>{proveedores}</b> proveedores · "
            f"S/ {monto} M"
            "</div>",
            unsafe_allow_html=True,
        )

    st.sidebar.caption("MÓDULOS")
    for ruta, etiqueta, icono in NAV:
        try:
            st.sidebar.page_link(ruta, label=etiqueta, icon=icono)
        except Exception:
            st.sidebar.markdown(f"{icono} {etiqueta}")

    st.sidebar.markdown(
        "<div class='naho-side-note'>Los resultados son asociativos. "
        "La atipicidad estadística no prueba corrupción ni fraude.</div>",
        unsafe_allow_html=True,
    )


@st.cache_data(show_spinner=False)
def _leer_csv(path: str, **kw) -> pd.DataFrame:
    return pd.read_csv(path, encoding="utf-8-sig", **kw)


def cargar(nombre: str) -> pd.DataFrame:
    """Carga una tabla de resultados por nombre corto."""
    mapa = {
        "limpio": DIR_LIMPIOS / "contrataciones_limpias.csv",
        "municipalidades": DIR_PROC / "municipalidades_indicadores.csv",
        "proveedores": DIR_PROC / "proveedores_indicadores.csv",
        "hhi": DIR_PROC / "hhi_por_municipalidad.csv",
        "hhi_anio": DIR_PROC / "hhi_por_anio.csv",
        "benford": DIR_PROC / "benford_resultados.csv",
        "benford_digitos": DIR_PROC / "benford_digitos.csv",
        "anom_muni": DIR_PROC / "anomalias_municipalidades.csv",
        "anom_prov": DIR_PROC / "anomalias_proveedores.csv",
        "nodos": DIR_PROC / "nodos_grafo.csv",
        "aristas": DIR_PROC / "aristas_grafo.csv",
        "por_anio": DIR_TABLAS / "descriptivo_por_anio.csv",
        "por_objeto": DIR_TABLAS / "descriptivo_por_objeto.csv",
        "por_proceso": DIR_TABLAS / "descriptivo_por_tipo_proceso.csv",
        "comunidades": DIR_TABLAS / "red_comunidades.csv",
        "red_anual": DIR_TABLAS / "red_evolucion_anual.csv",
        "centralidad_anual": DIR_TABLAS / "red_centralidad_anual.csv",
        "proveedores_compartidos": DIR_TABLAS / "proveedores_compartidos.csv",
        "pares": DIR_TABLAS / "pares_repetitivos.csv",
        "inferencial": DIR_TABLAS / "inferencial.csv",
        "hhi_agregado": DIR_TABLAS / "hhi_agregado_anual.csv",
        "benford_anual": DIR_TABLAS / "benford_anual.csv",
        "benford_global": DIR_IND / "benford_global.csv",
        "hhi_global": DIR_IND / "hhi_global.csv",
        "red_global": DIR_IND / "red_global.csv",
    }
    p = mapa.get(nombre)
    if p is None or not Path(p).exists():
        return pd.DataFrame()
    kw = {}
    if nombre in ("limpio",):
        kw = dict(dtype={"ruc_proveedor": str, "entidad_ruc": str,
                         "codigo_entidad": str, "codigo_convocatoria": str})
    return _leer_csv(str(p), **kw)


def cargar_json(nombre: str) -> dict:
    p = {"resumen": DIR_PROC / "resumen_general.json"}.get(nombre)
    if p and p.exists():
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    return {}


def figura(nombre: str):
    """Devuelve la ruta de una figura si existe."""
    for sub in ("descriptivos", "benford", "hhi", "redes", "anomalias", "mapas"):
        p = DIR_GRAF / sub / nombre
        if p.exists():
            return p
    return None


def requiere_datos(nombre: str) -> pd.DataFrame:
    d = cargar(nombre)
    if d.empty:
        st.warning("No se encontró la tabla de resultados. Ejecute el pipeline "
                   "desde la página **1. Inicio** o desde `03_CODIGOS`.")
    return d


# --------------------------------------------------------------------------
# Componentes de presentacion
# --------------------------------------------------------------------------
def hero(titulo: str, subtitulo: str, badges=(), eyebrow: str = ""):
    badges_html = "".join(f"<span class='naho-badge'>{b}</span>" for b in badges)
    eyebrow_html = (f"<div class='naho-hero__eyebrow'>{eyebrow}</div>"
                    if eyebrow else "")
    st.markdown(
        f"<div class='naho-hero'>{eyebrow_html}<h1>{titulo}</h1>"
        f"<p>{subtitulo}</p><div>{badges_html}</div></div>",
        unsafe_allow_html=True,
    )


def page_header(titulo: str, descripcion: str = "", icono: str = "📊",
                kicker: str = ""):
    kicker_html = (f"<div class='naho-page-head__kicker'>{kicker}</div>"
                   if kicker else "")
    desc_html = f"<p>{descripcion}</p>" if descripcion else ""
    st.markdown(
        f"<div class='naho-page-head'>"
        f"<div class='naho-page-head__icon'>{icono}</div>"
        f"<div><div>{kicker_html}</div><h1>{titulo}</h1>{desc_html}</div>"
        f"</div>",
        unsafe_allow_html=True,
    )


def section(titulo: str, descripcion: str = ""):
    desc_html = f"<p>{descripcion}</p>" if descripcion else ""
    st.markdown(f"<div class='naho-section'><h3>{titulo}</h3>{desc_html}</div>",
                unsafe_allow_html=True)


def kpi_cards(items: list[tuple]):
    cols = st.columns(len(items))
    for col, item in zip(cols, items):
        valor, etiqueta, ayuda = item[0], item[1], item[2]
        icono = item[3] if len(item) > 3 else None
        hint = f"<div class='naho-kpi__hint'>{ayuda}</div>" if ayuda else ""
        icono_html = f"<div class='naho-kpi__icon'>{icono}</div>" if icono else ""
        col.markdown(
            f"<div class='naho-kpi'>{icono_html}"
            f"<div class='naho-kpi__value'>{valor}</div>"
            f"<div class='naho-kpi__label'>{etiqueta}</div>{hint}</div>",
            unsafe_allow_html=True,
        )


def info_cards(items: list[tuple[str, str, str]]):
    html = "".join(
        f"<div class='naho-card'><div class='naho-card__value'>{valor}</div>"
        f"<div class='naho-card__title'>{titulo}</div><p>{texto}</p></div>"
        for valor, titulo, texto in items
    )
    st.markdown(f"<div class='naho-grid'>{html}</div>", unsafe_allow_html=True)


def callout(titulo: str, texto: str, tono: str = "warn", icono: str = "⚠️"):
    clase = "naho-callout--warn" if tono == "warn" else "naho-callout--info"
    st.markdown(
        f"<div class='naho-callout {clase}'>"
        f"<div class='naho-callout__icon'>{icono}</div>"
        f"<div><div class='naho-callout__title'>{titulo}</div>"
        f"<p>{texto}</p></div></div>",
        unsafe_allow_html=True,
    )


def nav_grid(modulos: list[tuple[str, str, str, str]], cols: int = 3):
    for i in range(0, len(modulos), cols):
        columnas = st.columns(cols)
        for col, (ruta, etiqueta, icono, descripcion) in zip(columnas,
                                                             modulos[i:i + cols]):
            with col:
                with st.container(border=True):
                    st.page_link(ruta, label=etiqueta, icon=icono)
                    st.caption(descripcion)


def kpis(items: list[tuple[str, str, str | None]]):
    cols = st.columns(len(items))
    for col, (valor, etiqueta, ayuda) in zip(cols, items):
        col.metric(etiqueta, valor, help=ayuda)


def tabla(d: pd.DataFrame, columnas: dict | None = None, n: int | None = None,
          alto: int = 420):
    if d.empty:
        st.info("Sin datos para mostrar.")
        return
    v = d.copy()
    if columnas:
        cols = [c for c in columnas if c in v.columns]
        v = v[cols].rename(columns=columnas)
    if n:
        v = v.head(n)
    st.dataframe(v, use_container_width=True, height=alto)
    st.download_button("Descargar CSV", v.to_csv(index=False).encode("utf-8-sig"),
                       file_name="naho_tabla.csv", mime="text/csv",
                       key=f"dl_{abs(hash(str(columnas)) + hash(n))}")


def pie_datos():
    st.markdown(
        "<div class='naho-footer'>Fuente: OSCE/OECE – SEACE (datos abiertos). "
        "Elaboración propia NAHO. Las señales de atipicidad son estadísticas, "
        "no pruebas de delito.</div>",
        unsafe_allow_html=True,
    )
