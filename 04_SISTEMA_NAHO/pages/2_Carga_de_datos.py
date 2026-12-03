"""Modulo 2: importacion y validacion de archivos Excel/CSV."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from modules import clean, ingest, ui  # noqa: E402

ui.config_pagina("Carga de datos", "📥")
ui.sidebar()

ui.page_header("Importador de datos", "", "📥", "Módulo 2")
st.markdown("Cargue un archivo de contrataciones en Excel (`.xlsx`, `.xls`) o CSV. "
            "El sistema reconoce variantes de nombres de columna de SEACE y no "
            "modifica el archivo original.")

archivo = st.file_uploader("Seleccione el archivo", type=["xlsx", "xls", "csv"])

if archivo is not None:
    try:
        crudo = ingest.leer_subida(archivo, archivo.name)
        d = ingest._normalise_columns(crudo)
        st.success(f"Archivo leido: {len(d):,} filas y {d.shape[1]} columnas.")
        col1, col2, col3 = st.columns(3)
        col1.metric("Filas", f"{len(d):,}")
        col2.metric("Columnas reconocidas",
                    f"{sum(c in d.columns for c in ingest.COLUMN_ALIASES)}")
        col3.metric("Columnas obligatorias faltantes",
                    f"{sum(c not in d.columns for c in ingest.REQUIRED_COLUMNS)}")

        with st.expander("Vista previa (primeras 30 filas)"):
            st.dataframe(d.head(30), use_container_width=True, height=320)

        faltan = [c for c in ingest.REQUIRED_COLUMNS if c not in d.columns]
        if faltan:
            st.warning("Faltan columnas obligatorias: " + ", ".join(faltan))
        else:
            st.info("Esquema minimo completo. Puede ejecutar la limpieza.")
            if st.button("Limpiar y preparar este archivo", type="primary"):
                with st.spinner("Aplicando limpieza y geografia..."):
                    bit = clean.Bitacora()
                    limpio = clean.limpiar(d, bitacora=bit)
                st.session_state["df_importado"] = limpio
                st.session_state["bitacora_importado"] = bit.to_frame()
                st.success(f"Listo: {len(limpio):,} registros limpios.")
                c1, c2, c3 = st.columns(3)
                c1.metric("Registros", f"{len(limpio):,}")
                c2.metric("Municipalidades", f"{limpio['entidad'].nunique()}")
                c3.metric("Proveedores", f"{limpio['ruc_proveedor'].nunique()}")
                st.dataframe(limpio.head(30), use_container_width=True)
                st.download_button(
                    "Descargar dataset limpio (CSV)",
                    limpio.to_csv(index=False).encode("utf-8-sig"),
                    file_name="contrataciones_limpias_importado.csv",
                    mime="text/csv")
                with st.expander("Bitacora de transformaciones"):
                    st.dataframe(bit.to_frame(), use_container_width=True)
    except Exception as exc:
        st.error(f"No se pudo leer el archivo: {exc}")
else:
    st.markdown("#### Formato esperado")
    st.markdown("Columnas minimas: entidad, RUC del proveedor, proveedor, "
                "monto adjudicado, fecha de convocatoria y codigo de convocatoria. "
                "Se aceptan variantes como `ENTIDAD`, `RUC PROVEEDOR`, "
                "`MONTO_ADJUDICADO_ITEM_SOLES`, etc.")
    st.markdown("#### Archivos ya integrados en el proyecto")
    base = Path(__file__).resolve().parents[2] / "02_DATOS" / "originales"
    if base.exists():
        filas = [{"archivo": p.name, "tamano_mb": round(p.stat().st_size / 1e6, 2)}
                 for p in sorted(base.glob("*")) if p.suffix.lower() in (".xlsx", ".xls", ".csv")]
        st.dataframe(pd.DataFrame(filas), use_container_width=True, hide_index=True)
    else:
        st.info("No se encontro la carpeta 02_DATOS/originales.")

ui.pie_datos()
