# NAHO - Sistema de análisis de contrataciones municipales de Puno

Aplicación web (Streamlit) para el análisis exploratorio de patrones atípicos
en contrataciones de municipalidades rurales de Puno, 2021-2025, modeladas
como una red bipartita ponderada municipalidad-proveedor.

> **Uso responsable.** Los hallazgos son indicios estadísticos que requieren
> verificación documental. No constituyen prueba de corrupción ni de fraude.

## Contenido del repositorio

| Ruta | Descripción |
|------|-------------|
| `04_SISTEMA_NAHO/app.py` | Aplicación principal (12 módulos) |
| `04_SISTEMA_NAHO/pages/` | Páginas de la aplicación |
| `04_SISTEMA_NAHO/modules/` | Código de análisis, UI y utilidades |
| `04_SISTEMA_NAHO/database/naho.db` | Base SQLite con los resultados |
| `02_DATOS/` | Datos originales OSCE/OECE-SEACE, procesados y limpios |
| `05_GRAFICOS/` | Figuras del informe (PNG 300 dpi) |
| `06_RESULTADOS/` | Tablas, indicadores y hallazgos |
| `07_DOCUMENTOS_FINALES/` | Informe, póster, presentación y QR |
| `requirements.txt` | Dependencias para Streamlit Community Cloud |

## Ejecución local

```bash
pip install -r requirements.txt
streamlit run 04_SISTEMA_NAHO/app.py
```

## Publicación en Streamlit Community Cloud

1. Suba este repositorio a GitHub (público o privado).
2. Ingrese a https://share.streamlit.io con su cuenta de GitHub.
3. **New app** -> seleccione el repositorio y la rama `main`.
4. En **Main file path** escriba: `04_SISTEMA_NAHO/app.py`
5. En **Advanced settings** elija Python 3.12 (si está disponible).
6. **Deploy**. La URL será fija, del tipo
   `https://<nombre-que-elija>.streamlit.app`.

La aplicación no necesita variables de entorno ni credenciales.

## Fuente de datos

Registros de contrataciones públicas de la Región Puno (2021-2025)
descargados del Sistema Electrónico de Contrataciones del Estado
(SEACE) del OSCE/OECE. Los archivos originales se conservan en
`02_DATOS/originales/` para trazabilidad.

## Licencia

Uso académico. Los datos de origen son públicos y pertenecen a sus
respectivas entidades.
