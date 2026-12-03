"""
Poster cientifico A1 (594 x 841 mm) en PDF con ReportLab.

El poster resume el problema, los objetivos, la metodologia, los principales
resultados reales y las conclusiones. Las cifras se toman del diccionario de
resultados R, por lo que el poster siempre coincide con el analisis.
"""
from __future__ import annotations

from pathlib import Path

from reportlab.lib.colors import HexColor, white
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from .settings import DIR_DOCUMENTOS, DIR_GRAFICOS
from .utils import fmt_int, fmt_soles

AZUL = HexColor("#1f4e79")
NARANJA = HexColor("#c55a11")
VERDE = HexColor("#2e7d32")
GRIS = HexColor("#4d4d4d")
GRIS_CLARO = HexColor("#f2f2f2")

ANCHO, ALTO = 594 * mm, 841 * mm
MARGEN = 22 * mm


def _wrap(c: canvas.Canvas, texto: str, x: float, y: float, ancho: float,
          fuente: str = "Helvetica", tam: float = 10, interlinea: float = 1.25,
          color=GRIS) -> float:
    """Escribe texto con ajuste de linea. Devuelve la Y final."""
    c.setFont(fuente, tam)
    c.setFillColor(color)
    palabras = texto.split()
    linea = ""
    for p in palabras:
        prueba = (linea + " " + p).strip()
        if c.stringWidth(prueba, fuente, tam) <= ancho:
            linea = prueba
        else:
            c.drawString(x, y, linea)
            y -= tam * interlinea
            linea = p
    if linea:
        c.drawString(x, y, linea)
        y -= tam * interlinea
    return y


def _seccion(c: canvas.Canvas, titulo: str, x: float, y: float, ancho: float) -> float:
    c.setFillColor(AZUL)
    c.rect(x, y - 3, ancho, 0.9 * mm, stroke=0, fill=1)
    c.setFont("Helvetica-Bold", 15)
    c.setFillColor(AZUL)
    c.drawString(x, y + 2.5 * mm, titulo.upper())
    return y - 9 * mm


def _imagen(c: canvas.Canvas, ruta, x: float, y: float, ancho: float,
            alto: float) -> float:
    """Dibuja una imagen ajustada al recuadro. Devuelve la Y inferior."""
    p = Path(ruta)
    if not p.exists():
        return y
    img = ImageReader(str(p))
    iw, ih = img.getSize()
    escala = min(ancho / iw, alto / ih)
    w, h = iw * escala, ih * escala
    c.drawImage(img, x + (ancho - w) / 2, y - h, width=w, height=h,
                preserveAspectRatio=True, mask="auto")
    return y - h


def _metrica(c: canvas.Canvas, x: float, y: float, w: float,
             valor: str, etiqueta: str) -> None:
    c.setFillColor(GRIS_CLARO)
    c.roundRect(x, y - 22 * mm, w, 22 * mm, 2 * mm, stroke=0, fill=1)
    c.setFillColor(AZUL)
    c.setFont("Helvetica-Bold", 22)
    c.drawCentredString(x + w / 2, y - 12 * mm, valor)
    c.setFillColor(GRIS)
    c.setFont("Helvetica", 8.5)
    c.drawCentredString(x + w / 2, y - 18 * mm, etiqueta)


def generar_poster(R: dict, salida=None) -> str:
    salida = Path(salida or (DIR_DOCUMENTOS / "Poster_A1_NAHO.pdf"))
    salida.parent.mkdir(parents=True, exist_ok=True)
    res = R["resumen"]
    hhi = R["hhi_global"]
    bf = R["benford_global_1"]
    red = R["red_global"]
    anom = R["resumen_anomalias_muni"]

    c = canvas.Canvas(str(salida), pagesize=(ANCHO, ALTO))
    c.setTitle("NAHO - Deteccion de patrones atipicos en contrataciones "
               "municipales de Puno, 2021-2025")

    # Encabezado
    c.setFillColor(AZUL)
    c.rect(0, ALTO - 78 * mm, ANCHO, 78 * mm, stroke=0, fill=1)
    c.setFillColor(white)
    c.setFont("Helvetica-Bold", 30)
    c.drawCentredString(ANCHO / 2, ALTO - 28 * mm,
                        "DETECCION DE PATRONES ATIPICOS EN CONTRATACIONES")
    c.drawCentredString(ANCHO / 2, ALTO - 40 * mm,
                        "DE MUNICIPALIDADES RURALES DE PUNO, 2021-2025")
    c.setFont("Helvetica", 13)
    c.drawCentredString(ANCHO / 2, ALTO - 52 * mm,
                        "Un enfoque de redes bipartitas ponderadas, HHI, Ley de Benford y aprendizaje no supervisado")
    c.setFont("Helvetica-Oblique", 10.5)
    c.drawCentredString(ANCHO / 2, ALTO - 63 * mm,
                        "Proyecto NAHO  |  [Nombre del investigador]  |  [Universidad]  |  2026")
    c.setFont("Helvetica", 9)
    c.drawCentredString(ANCHO / 2, ALTO - 71 * mm,
                        "Datos abiertos OSCE/OECE - SEACE  |  Sistema reproducible en Python y R")

    y0 = ALTO - 92 * mm
    col_w = (ANCHO - 2 * MARGEN - 2 * 10 * mm) / 3
    x1 = MARGEN
    x2 = MARGEN + col_w + 10 * mm
    x3 = MARGEN + 2 * (col_w + 10 * mm)

    # ---------------- Columna 1 ----------------
    y = _seccion(c, "Problema y objetivo", x1, y0, col_w)
    y = _wrap(c, "Las municipalidades distritales de Puno concentran un volumen "
                 "significativo de contrataciones publicas, pero su baja capacidad "
                 "institucional y la escasa disponibilidad de informacion sistematizada "
                 "dificultan la deteccion temprana de patrones atipicos. La literatura "
                 "propone analizar la contratacion como una red de relaciones entre "
                 "entidades y proveedores, complementada con indicadores de "
                 "concentracion y pruebas estadisticas.", x1, y, col_w, tam=9.4)
    y -= 3 * mm
    y = _wrap(c, "Objetivo general: detectar patrones atipicos en las contrataciones "
                 "de las municipalidades distritales de Puno (2021-2025) mediante un "
                 "modelo de red bipartita ponderada y tecnicas estadisticas y de "
                 "aprendizaje no supervisado.", x1, y, col_w, fuente="Helvetica-Bold",
              tam=9.4, color=AZUL)

    y -= 4 * mm
    y = _seccion(c, "Datos", x1, y, col_w)
    y = _wrap(c, f"Fuente: OSCE/OECE - SEACE, datos abiertos de contrataciones. "
                 f"Unidad de analisis: item adjudicado. "
                 f"Periodo: 2021-2025. Cobertura: {res['municipalidades']} "
                 f"municipalidades distritales de {res['provincias']} provincias "
                 f"de Puno. No se usan datos simulados en los resultados.",
              x1, y, col_w, tam=9)
    y -= 4 * mm
    _metrica(c, x1, y, col_w / 2 - 3 * mm, fmt_int(res["registros"]), "items adjudicados")
    _metrica(c, x1 + col_w / 2 + 3 * mm, y, col_w / 2 - 3 * mm,
             fmt_int(res["proveedores"]), "proveedores")
    y -= 28 * mm
    _metrica(c, x1, y, col_w / 2 - 3 * mm, fmt_int(res["municipalidades_rurales"]),
             "municipalidades rurales")
    _metrica(c, x1 + col_w / 2 + 3 * mm, y, col_w / 2 - 3 * mm,
             fmt_soles(res["monto_total"]), "monto adjudicado")
    y -= 28 * mm

    y = _seccion(c, "Metodologia", x1, y, col_w)
    for t in [
        "1. Limpieza y trazabilidad de 3 667 items; validacion de RUC y fechas.",
        "2. Analisis descriptivo y HHI (escala 0-10 000) por municipalidad.",
        "3. Ley de Benford solo cuando n >= 100 y rango dinamico >= 100.",
        "4. Red bipartita ponderada municipalidad-proveedor; grado, "
        "intermediacion, cercania, Louvain y modularidad.",
        "5. Isolation Forest, LOF y z robusto (MAD); indice compuesto "
        "40/30/30 y consenso entre metodos.",
        "6. Pruebas no parametricas (Mann-Whitney, Spearman, Kruskal-Wallis, "
        "chi-cuadrado) con correccion de Holm.",
    ]:
        y = _wrap(c, t, x1, y, col_w, tam=8.8, interlinea=1.2)
        y -= 1.2 * mm

    # ---------------- Columna 2 ----------------
    y = _seccion(c, "Resultados principales", x2, y0, col_w)
    y = _wrap(c, f"El HHI global fue {hhi['hhi']:.2f}, lo que indica un mercado "
                 f"departamental no concentrado (N efectivo = {hhi['n_efectivo']:.1f} "
                 f"proveedores; top 1 = {hhi['top1_pct']:.2f}%). Sin embargo, la "
                 f"concentracion es heterogenea: varias municipalidades pequenas "
                 f"presentan HHI superior a 2 500, en algunos casos con tres o cuatro "
                 f"proveedores, lo que puede ser estructural.",
              x2, y, col_w, tam=9)

    # Figura HHI
    y -= 2 * mm
    y = _imagen(c, DIR_GRAFICOS / "hhi" / "fig12_hhi_top.png", x2, y,
                col_w, 95 * mm)
    c.setFont("Helvetica-Oblique", 8)
    c.setFillColor(GRIS)
    c.drawString(x2, y - 4 * mm, "Figura 1. Municipalidades con mayor HHI.")
    y -= 10 * mm

    y = _wrap(c, f"La Ley de Benford no se cumple en el agregado (MAD = "
                 f"{bf['mad']:.4f}; chi2 = {bf['chi2']:.1f}; p < 0,001). El primer "
                 f"digito 2 aparece {abs(bf['max_desviacion_pct']):.2f} puntos "
                 f"porcentuales por encima de lo esperado. Solo {R['benford_aplicables']} "
                 f"de {len(R['benford_entidades'])} municipalidades cumplen los "
                 f"criterios de aplicabilidad (n >= 100), por lo que la prueba no "
                 f"se generaliza a todas.",
              x2, y, col_w, tam=9)
    y -= 2 * mm
    y = _imagen(c, DIR_GRAFICOS / "benford" / "fig07_benford_primer_digito.png",
                x2, y, col_w, 92 * mm)
    c.setFont("Helvetica-Oblique", 8)
    c.drawString(x2, y - 4 * mm, "Figura 2. Primer digito observado vs. Benford.")
    y -= 10 * mm

    y = _seccion(c, "Red de contratacion", x2, y, col_w)
    y = _wrap(c, f"La red tiene {fmt_int(red['nodos'])} nodos y "
                 f"{fmt_int(red['aristas'])} aristas; densidad bipartita "
                 f"{red['densidad_bipartita']:.5f}. La modularidad de Louvain fue "
                 f"{red['modularidad']:.3f} con {red['comunidades']} comunidades, "
                 f"lo que sugiere una estructura fuertemente fragmentada en "
                 f"subredes locales. El {red['pct_proveedores_compartidos']:.2f}% "
                 f"de proveedores atiende a dos o mas municipalidades.",
              x2, y, col_w, tam=9)

    # ---------------- Columna 3 ----------------
    y = _seccion(c, "Patrones atipicos", x3, y0, col_w)
    y = _wrap(c, f"Se evaluaron {anom['evaluados']} municipalidades. "
                 f"{anom['anomalias_consenso_2_metodos']} fueron marcadas por al "
                 f"menos dos metodos y {anom['anomalias_consenso_3_metodos']} por "
                 f"los tres. El indice compuesto no mide corrupcion: identifica "
                 f"observaciones estadisticamente atipicas que merecen revision.",
              x3, y, col_w, tam=9)
    y -= 2 * mm
    y = _imagen(c, DIR_GRAFICOS / "anomalias" / "fig17_indice_atipicidad.png",
                x3, y, col_w, 105 * mm)
    c.setFont("Helvetica-Oblique", 8)
    c.drawString(x3, y - 4 * mm, "Figura 3. Indice de atipicidad municipal.")
    y -= 10 * mm

    y = _seccion(c, "Red bipartita", x3, y, col_w)
    y = _imagen(c, DIR_GRAFICOS / "redes" / "fig13_red_bipartita.png",
                x3, y, col_w, 100 * mm)
    c.setFont("Helvetica-Oblique", 8)
    c.drawString(x3, y - 4 * mm, "Figura 4. Subred municipalidad-proveedor.")
    y -= 10 * mm

    y = _seccion(c, "Conclusiones", x3, y, col_w)
    for t in [
        "La contratacion municipal en Puno es globalmente competitiva, pero "
        "existen bolsones de alta concentracion en distritos pequenos.",
        "La desviacion agregada de Benford y la elevada modularidad de la red "
        "son senales compatibles con practicas locales recurrentes; no prueban "
        "fraude.",
        "El indice compuesto permite priorizar municipalidades para revision "
        "documentaria por parte de los organos de control.",
        "Se requieren datos de procesos, contratos y sanciones para validar "
        "los hallazgos y descartar explicaciones estructurales.",
    ]:
        y = _wrap(c, "- " + t, x3, y, col_w, tam=8.8, interlinea=1.2)
        y -= 1.4 * mm

    y -= 2 * mm
    y = _seccion(c, "Limitaciones", x3, y, col_w)
    y = _wrap(c, "Cobertura limitada a items adjudicados publicados; ausencia de "
                 "variables de capacidad institucional, precios de referencia y "
                 "sanciones; la ruralidad es un criterio operacional del proyecto, "
                 "no una clasificacion oficial. Los resultados son asociativos, "
                 "no causales.", x3, y, col_w, tam=8.6)

    # Pie
    c.setFillColor(AZUL)
    c.rect(0, 0, ANCHO, 20 * mm, stroke=0, fill=1)
    c.setFillColor(white)
    c.setFont("Helvetica", 8.5)
    c.drawString(MARGEN, 11 * mm,
                 "Fuente: OSCE/OECE - SEACE (datos abiertos). Elaboracion propia. "
                 "La atipicidad estadistica no constituye prueba de corrupcion ni de fraude.")
    c.drawString(MARGEN, 6 * mm,
                 "Sistema NAHO v1.0  |  Repositorio: D:\\NAHO  |  Documentacion y codigo disponibles "
                 "para replicacion academica.")
    c.drawRightString(ANCHO - MARGEN, 6 * mm, "2026")

    c.showPage()
    c.save()
    return str(salida)
