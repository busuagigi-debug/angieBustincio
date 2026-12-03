"""Modulo 12: descargas de tablas, figuras y documentos."""
from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from modules import ui  # noqa: E402

ui.config_pagina("Descargas", "⬇️")
ui.sidebar()
ui.page_header(
    "Descargas y documentos",
    "Tablas, figuras y documentos finales generados por el pipeline.",
    "⬇️", "Módulo 12",
)

RAIZ = Path(__file__).resolve().parents[2]
secciones = {
    "Tablas de resultados": RAIZ / "06_RESULTADOS" / "tablas",
    "Indicadores": RAIZ / "06_RESULTADOS" / "indicadores",
    "Datos limpios": RAIZ / "02_DATOS" / "limpios",
    "Figuras (PNG 300 dpi)": RAIZ / "05_GRAFICOS",
    "Documentos finales": RAIZ / "07_DOCUMENTOS_FINALES",
}

for titulo, carpeta in secciones.items():
    st.markdown(f"#### {titulo}")
    if not carpeta.exists():
        st.caption("Carpeta no disponible.")
        continue
    archivos = sorted([
        p for p in carpeta.rglob("*")
        if p.is_file() and not p.name.startswith("~$") and p.suffix != ".tmp"
    ])
    if not archivos:
        st.caption("Sin archivos.")
        continue
    for p in archivos[:80]:
        rel = p.relative_to(RAIZ)
        c1, c2 = st.columns([4, 1])
        c1.write(f"`{rel}`")
        if p.suffix.lower() in (".csv", ".txt", ".json", ".py", ".md"):
            c2.download_button("Descargar", p.read_bytes(), file_name=p.name,
                               key=f"dl_{rel}", mime="text/plain")
        elif p.suffix.lower() in (".png", ".jpg"):
            c2.download_button("Descargar", p.read_bytes(), file_name=p.name,
                               key=f"dl_{rel}", mime="image/png")
        elif p.suffix.lower() in (".docx", ".pdf", ".pptx"):
            mime = {".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    ".pdf": "application/pdf",
                    ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation"}[p.suffix.lower()]
            c2.download_button("Descargar", p.read_bytes(), file_name=p.name,
                               key=f"dl_{rel}", mime=mime)
    st.divider()

st.markdown("#### Regenerar resultados")
st.code("python 03_CODIGOS/ejecutar_pipeline.py --todo", language="bash")
st.caption("La regeneracion completa tarda aproximadamente 2-3 minutos e incluye "
           "graficos, base SQLite y documentos finales.")
ui.pie_datos()
