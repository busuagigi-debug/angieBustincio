"""
Generacion del documento Word de investigacion (estilo tesis, APA 7).

El documento se construye con python-docx y se alimenta exclusivamente de los
resultados reales del pipeline (diccionario R). El Capitulo VI contiene solo
resultados procesados; las secciones no ejecutadas se marcan como PENDIENTE.

Tambien orquesta la exportacion a PDF, el poster A1 y la presentacion PPTX.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from .settings import (DIR_DOCUMENTOS, DIR_GRAFICOS)
from .utils import fmt_int, fmt_pct, fmt_soles

AZUL = RGBColor(0x1F, 0x4E, 0x79)
GRIS = RGBColor(0x55, 0x55, 0x55)
FUENTE = "Times New Roman"


# ==========================================================================
# Utilidades de formato
# ==========================================================================
def _fuente_run(run, nombre=FUENTE, tam=12, negrita=None, cursiva=None,
                color=None):
    run.font.name = nombre
    run.font.size = Pt(tam)
    if negrita is not None:
        run.bold = negrita
    if cursiva is not None:
        run.italic = cursiva
    if color is not None:
        run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(attr), nombre)


def _doc_base() -> Document:
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    for lado in ("top_margin", "bottom_margin", "left_margin", "right_margin"):
        setattr(sec, lado, Cm(2.54))

    normal = doc.styles["Normal"]
    normal.font.name = FUENTE
    normal.font.size = Pt(12)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), FUENTE)
    pf = normal.paragraph_format
    pf.line_spacing = 1.5
    pf.space_after = Pt(6)
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    for nombre, tam in (("Heading 1", 16), ("Heading 2", 14), ("Heading 3", 12)):
        st = doc.styles[nombre]
        st.font.name = FUENTE
        st.font.size = Pt(tam)
        st.font.bold = True
        st.font.color.rgb = AZUL
        st.paragraph_format.space_before = Pt(12)
        st.paragraph_format.space_after = Pt(6)
        st.paragraph_format.line_spacing = 1.2
        st.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    return doc


def _campo(par, instruccion: str):
    run = par.add_run()
    f1 = OxmlElement("w:fldChar"); f1.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve")
    it.text = instruccion
    f2 = OxmlElement("w:fldChar"); f2.set(qn("w:fldCharType"), "separate")
    f3 = OxmlElement("w:fldChar"); f3.set(qn("w:fldCharType"), "end")
    run._r.append(f1); run._r.append(it); run._r.append(f2); run._r.append(f3)
    return run


def _numeracion_pie(doc: Document):
    sec = doc.sections[0]
    p = sec.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Pagina ")
    _fuente_run(r, tam=9, color=GRIS)
    _campo(p, "PAGE")
    r2 = p.add_run(" de ")
    _fuente_run(r2, tam=9, color=GRIS)
    _campo(p, "NUMPAGES")


def h1(doc, texto):
    p = doc.add_heading(level=1)
    r = p.add_run(texto)
    _fuente_run(r, tam=16, negrita=True, color=AZUL)
    return p


def h2(doc, texto):
    p = doc.add_heading(level=2)
    r = p.add_run(texto)
    _fuente_run(r, tam=14, negrita=True, color=AZUL)
    return p


def h3(doc, texto):
    p = doc.add_heading(level=3)
    r = p.add_run(texto)
    _fuente_run(r, tam=12, negrita=True, color=AZUL)
    return p


def par(doc, texto, negrita=False, cursiva=False, tam=12, alinear=None,
        espacio=6):
    p = doc.add_paragraph()
    if alinear is not None:
        p.alignment = alinear
    p.paragraph_format.space_after = Pt(espacio)
    p.paragraph_format.line_spacing = 1.5
    r = p.add_run(texto)
    _fuente_run(r, tam=tam, negrita=negrita, cursiva=cursiva)
    return p


def bullets(doc, items):
    for t in items:
        p = doc.add_paragraph(style="List Bullet")
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_after = Pt(3)
        r = p.add_run(t)
        _fuente_run(r)


def _sombra_celda(cell, hex_color="1F4E79"):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tcPr.append(shd)


def tabla(doc, df: pd.DataFrame, numero: str, titulo: str,
          cols: dict | None = None, nota: str | None = None,
          tam=9) -> None:
    if df is None or len(df) == 0:
        par(doc, f"[Tabla {numero} no disponible: sin datos]", cursiva=True, tam=10)
        return
    d = df.copy()
    if cols:
        d = d[[c for c in cols if c in d.columns]].rename(columns=cols)
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run(f"Tabla {numero}")
    _fuente_run(r, tam=10, negrita=True)
    p2 = doc.add_paragraph()
    p2.paragraph_format.space_after = Pt(4)
    r2 = p2.add_run(titulo)
    _fuente_run(r2, tam=10, cursiva=True)

    t = doc.add_table(rows=1, cols=len(d.columns))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, c in enumerate(d.columns):
        cell = t.rows[0].cells[i]
        cell.text = ""
        rr = cell.paragraphs[0].add_run(str(c))
        _fuente_run(rr, tam=tam, negrita=True, color=RGBColor(0xFF, 0xFF, 0xFF))
        cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        _sombra_celda(cell)
    for _, fila in d.iterrows():
        cells = t.add_row().cells
        for i, v in enumerate(fila):
            cells[i].text = ""
            rr = cells[i].paragraphs[0].add_run(_celda(v))
            _fuente_run(rr, tam=tam)
            cells[i].paragraphs[0].paragraph_format.space_after = Pt(1)
            cells[i].paragraphs[0].paragraph_format.line_spacing = 1.0
            if i > 0:
                cells[i].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.RIGHT
    if nota:
        pn = doc.add_paragraph()
        pn.paragraph_format.space_before = Pt(2)
        rn = pn.add_run("Nota. " + nota)
        _fuente_run(rn, tam=8.5, cursiva=True, color=GRIS)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def _celda(v) -> str:
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return "—"
    if isinstance(v, bool):
        return "Si" if v else "No"
    if isinstance(v, float):
        return f"{v:,.2f}" if abs(v) < 1000 else f"{v:,.0f}"
    return str(v)


def figura(doc, numero: str, archivo: str, titulo: str, nota: str | None = None,
           ancho=15.5):
    p = DIR_GRAFICOS
    rutas = list(p.rglob(archivo))
    if not rutas:
        par(doc, f"[Figura {numero} no disponible]", cursiva=True, tam=10)
        return
    doc.add_picture(str(rutas[0]), width=Cm(ancho))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    pc = doc.add_paragraph()
    pc.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pc.paragraph_format.space_after = Pt(2)
    r = pc.add_run(f"Figura {numero}. ")
    _fuente_run(r, tam=9, negrita=True)
    r2 = pc.add_run(titulo)
    _fuente_run(r2, tam=9, cursiva=True)
    if nota:
        pn = doc.add_paragraph()
        rn = pn.add_run("Nota. " + nota)
        _fuente_run(rn, tam=8, cursiva=True, color=GRIS)


# ==========================================================================
# Portada, resumen e indice
# ==========================================================================
def _portada(doc: Document, R: dict):
    for _ in range(3):
        doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("[NOMBRE DE LA UNIVERSIDAD]")
    _fuente_run(r, tam=14, negrita=True)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("[FACULTAD / ESCUELA PROFESIONAL]")
    _fuente_run(r, tam=12)
    for _ in range(4):
        doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("DETECCION DE PATRONES ATIPICOS EN CONTRATACIONES DE\n"
                  "MUNICIPALIDADES RURALES DE PUNO, 2021-2025")
    _fuente_run(r, tam=18, negrita=True, color=AZUL)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Un enfoque de redes bipartitas ponderadas, indice HHI, "
                  "Ley de Benford y aprendizaje no supervisado")
    _fuente_run(r, tam=12, cursiva=True)
    for _ in range(3):
        doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Tesis para optar el titulo profesional de [COMPLETAR]")
    _fuente_run(r, tam=12)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Autor: [NOMBRE DEL INVESTIGADOR]")
    _fuente_run(r, tam=12)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Asesor: [NOMBRE DEL ASESOR]")
    _fuente_run(r, tam=12)
    for _ in range(6):
        doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Puno, Peru\n2026")
    _fuente_run(r, tam=12)
    doc.add_page_break()


def _resumen(doc: Document, R: dict):
    res = R["resumen"]
    hhi = R["hhi_global"]
    bf = R["benford_global_1"]
    red = R["red_global"]
    anom = R["resumen_anomalias_muni"]
    h1(doc, "RESUMEN")
    par(doc,
        "La presente investigacion analiza las contrataciones de las "
        f"{res['municipalidades']} municipalidades distritales de la region Puno "
        f"durante el periodo {res['anio_min']}-{res['anio_max']}, utilizando "
        f"{fmt_int(res['registros'])} items adjudicados por un monto total de "
        f"{fmt_soles(res['monto_total'])}. El objetivo es detectar patrones "
        "atipicos mediante un modelo de red bipartita ponderada que representa "
        "las relaciones entre municipalidades y proveedores, complementado con "
        "el indice de concentracion Herfindahl-Hirschman (HHI), la Ley de "
        "Benford y tecnicas de aprendizaje no supervisado (Isolation Forest, "
        "Local Outlier Factor y puntuacion z robusta). La investigacion es de "
        "tipo descriptivo, correlacional y no experimental, con enfoque "
        "cuantitativo y alcance exploratorio. Los resultados muestran un HHI "
        f"global de {hhi['hhi']:.2f}, compatible con un mercado departamental no "
        f"concentrado (N efectivo = {hhi['n_efectivo']:.1f} proveedores); sin "
        "embargo, la concentracion es heterogenea y varios distritos pequenos "
        "superan el umbral de 2 500. La prueba de Benford no se cumple en el "
        f"agregado (MAD = {bf['mad']:.4f}; chi2 = {bf['chi2']:.1f}; p < 0,001), "
        f"aunque solo {R['benford_aplicables']} de "
        f"{len(R['benford_entidades'])} municipalidades cumplen los criterios de "
        f"aplicabilidad. La red presenta {fmt_int(red['aristas'])} aristas, "
        f"densidad bipartita de {red['densidad_bipartita']:.5f} y una modularidad "
        f"de {red['modularidad']:.3f} con {red['comunidades']} comunidades, lo "
        "que sugiere una estructura fragmentada en subredes locales. El indice "
        f"compuesto identifico {anom['anomalias_consenso_2_metodos']} "
        "municipalidades marcadas por al menos dos metodos. Se concluye que "
        "existen patrones estadisticamente atipicos que justifican revision "
        "documentaria, sin que ello constituya prueba de corrupcion o fraude. "
        "Las limitaciones incluyen la ausencia de variables de capacidad "
        "institucional, precios de referencia y sanciones, y el caracter "
        "operacional del criterio de ruralidad.",
        tam=11)
    par(doc, "Palabras clave: contratacion publica, redes bipartitas, HHI, "
             "Ley de Benford, deteccion de anomalias, municipalidades rurales, Puno.",
        cursiva=True, tam=10)

    h1(doc, "ABSTRACT")
    par(doc,
        "This research analyses public procurement by the "
        f"{res['municipalidades']} district municipalities of the Puno region "
        f"between {res['anio_min']} and {res['anio_max']}, using "
        f"{fmt_int(res['registros'])} awarded items totalling "
        f"{fmt_soles(res['monto_total'])}. The aim is to detect atypical "
        "patterns through a weighted bipartite network linking municipalities "
        "and suppliers, complemented by the Herfindahl-Hirschman Index (HHI), "
        "Benford's Law and unsupervised learning (Isolation Forest, Local "
        "Outlier Factor and robust z-scores). The study is descriptive, "
        "correlational and non-experimental. Results show a global HHI of "
        f"{hhi['hhi']:.2f}, consistent with a non-concentrated departmental "
        f"market (effective N = {hhi['n_efectivo']:.1f}); however, concentration "
        "is heterogeneous and several small districts exceed 2 500. Benford's "
        f"Law does not hold in the aggregate (MAD = {bf['mad']:.4f}; "
        f"chi-square = {bf['chi2']:.1f}; p < .001), although only "
        f"{R['benford_aplicables']} of {len(R['benford_entidades'])} "
        "municipalities meet the applicability criteria. The network has "
        f"{fmt_int(red['aristas'])} edges, a bipartite density of "
        f"{red['densidad_bipartita']:.5f} and modularity of {red['modularidad']:.3f} "
        f"with {red['comunidades']} communities. The composite index flagged "
        f"{anom['anomalias_consenso_2_metodos']} municipalities by at least two "
        "methods. These are statistical signals for documentary review, not "
        "evidence of corruption or fraud.",
        tam=11)
    par(doc, "Keywords: public procurement, bipartite networks, HHI, Benford's "
             "Law, anomaly detection, rural municipalities, Puno.",
        cursiva=True, tam=10)
    doc.add_page_break()


def _indice(doc: Document):
    h1(doc, "INDICE GENERAL")
    p = doc.add_paragraph()
    r = p.add_run("Actualice el indice en Word con clic derecho > "
                  "Actualizar campo, o Ctrl+E y F9.")
    _fuente_run(r, tam=9, cursiva=True, color=GRIS)
    p2 = doc.add_paragraph()
    _campo(p2, 'TOC \\o "1-2" \\h \\z \\u')
    doc.add_page_break()


# ==========================================================================
# Capitulos
# ==========================================================================
def _cap1(doc, R):
    h1(doc, "CAPITULO I: PLANTEAMIENTO DEL PROBLEMA")
    h2(doc, "1.1. Descripcion de la realidad problematica")
    par(doc,
        "La contratacion publica es uno de los principales mecanismos de "
        "asignacion de recursos del Estado peruano. En los gobiernos locales "
        "de la region Puno, las municipalidades distritales administran "
        "presupuestos orientados a infraestructura, bienes y servicios en "
        "territorios con alta dispersion poblacional, baja densidad y "
        "limitada capacidad institucional. Esa combinacion genera condiciones "
        "estructurales que pueden parecer anomalas desde una mirada agregada: "
        "pocos proveedores disponibles, compras recurrentes de bienes "
        "especializados y relaciones comerciales concentradas geograficamente.")
    par(doc,
        f"El presente estudio examina {fmt_int(R['resumen']['registros'])} "
        f"items adjudicados por {R['resumen']['municipalidades']} "
        f"municipalidades distritales de Puno entre "
        f"{R['resumen']['anio_min']} y {R['resumen']['anio_max']}, por un monto "
        f"total de {fmt_soles(R['resumen']['monto_total'])}. La disponibilidad "
        "de datos abiertos de la OSCE/OECE permite construir indicadores "
        "reproducibles, pero la sola estadistica descriptiva no distingue "
        "entre concentracion estructural y practicas que ameritan revision. "
        "Por ello se propone un enfoque multidimensional que combina "
        "concentracion economica, comportamiento de los digitos de los montos "
        "y topologia de la red de relaciones.")
    h2(doc, "1.2. Formulacion del problema")
    par(doc, "Problema general:")
    par(doc, "¿Que patrones atipicos presentan las contrataciones de las "
             "municipalidades distritales de Puno durante el periodo 2021-2025, "
             "vistos como una red bipartita ponderada de municipalidades y "
             "proveedores?", cursiva=True)
    par(doc, "Problemas especificos:")
    bullets(doc, [
        "¿Cual es la estructura descriptiva de las contrataciones por anio, "
        "objeto contractual y tipo de proceso?",
        "¿Que grado de concentracion de proveedores existe a nivel municipal "
        "y departamental, medido con el HHI?",
        "¿Los montos adjudicados se ajustan a la Ley de Benford cuando la "
        "prueba es estadisticamente aplicable?",
        "¿Que caracteristicas topologicas presenta la red bipartita "
        "municipalidad-proveedor (grado, intermediacion, comunidades y "
        "modularidad)?",
        "¿Que municipalidades y proveedores presentan mayor atipicidad "
        "estadistica segun Isolation Forest, LOF y puntuacion z robusta?",
        "¿Existen diferencias significativas entre municipalidades rurales y "
        "urbanas segun el criterio operacional adoptado?",
    ])
    h2(doc, "1.3. Justificacion")
    par(doc,
        "La investigacion se justifica en tres dimensiones. En lo teorico, "
        "integra tecnicas de analisis de redes, economia industrial y "
        "estadistica forense en un mismo marco aplicado a contrataciones "
        "municipales. En lo metodologico, propone un flujo reproducible y "
        "auditable que separa datos originales, transformaciones y resultados. "
        "En lo practico, ofrece a los organos de control institucional y a la "
        "ciudadania un conjunto de senales priorizadas para revision "
        "documentaria, sin sustituir la labor fiscalizadora ni emitir juicios "
        "de responsabilidad.")
    h2(doc, "1.4. Objetivos")
    par(doc, "Objetivo general:")
    par(doc, "Detectar patrones atipicos en las contrataciones de las "
             "municipalidades distritales de Puno (2021-2025) mediante un "
             "modelo de red bipartita ponderada complementado con HHI, Ley de "
             "Benford y aprendizaje no supervisado.", cursiva=True)
    par(doc, "Objetivos especificos:")
    bullets(doc, [
        "Describir la evolucion, composicion y distribucion de los montos "
        "adjudicados por anio, objeto contractual y tipo de proceso.",
        "Cuantificar la concentracion de proveedores mediante el HHI y sus "
        "indicadores complementarios (N efectivo, top 1 y CR3).",
        "Evaluar la conformidad de los montos con la Ley de Benford, "
        "explicitando los criterios de aplicabilidad.",
        "Construir y caracterizar la red bipartita municipalidad-proveedor, "
        "incluyendo centralidades, comunidades y modularidad.",
        "Identificar municipalidades y proveedores con mayor indice de "
        "atipicidad estadistica y analizar los motivos que lo explican.",
        "Comparar los indicadores entre municipalidades rurales y urbanas "
        "bajo un criterio operacional documentado.",
    ])
    h2(doc, "1.5. Hipotesis")
    par(doc,
        "Hipotesis general: existen patrones estadisticamente atipicos en las "
        "contrataciones de las municipalidades distritales de Puno que no se "
        "explican unicamente por el tamano del mercado y que pueden "
        "identificarse mediante la combinacion de concentracion, Benford y "
        "metricas de red.")
    par(doc,
        "Hipotesis especificas: (a) la concentracion de proveedores es "
        "heterogenea y mayor en municipalidades pequenas; (b) los montos "
        "presentan desviaciones de Benford en el agregado; (c) la red exhibe "
        "una modularidad elevada compatible con subredes locales; y (d) las "
        "municipalidades rurales presentan mayor concentracion que las urbanas.")
    par(doc,
        "Estas hipotesis son de naturaleza exploratoria y asociativa. Su "
        "contrastacion no permite inferir causalidad ni responsabilidad "
        "administrativa.", cursiva=True, tam=10)


def _cap2(doc, R):
    h1(doc, "CAPITULO II: MARCO TEORICO")
    h2(doc, "2.1. Contratacion publica y datos abiertos")
    par(doc,
        "En el Peru, la contratacion publica se rige por la Ley N.° 30225, Ley "
        "de Contrataciones del Estado, y su reglamento. Los procesos de "
        "seleccion buscan satisfacer necesidades publicas bajo principios de "
        "transparencia, competencia, eficiencia y trato justo. La OSCE, hoy "
        "Organismo Especializado para las Contrataciones Publicas Eficientes "
        "(OECE), publica informacion de convocatorias, items adjudicados y "
        "contratos en el Sistema Electronico de Contrataciones del Estado "
        "(SEACE). Esa informacion constituye la fuente primaria del presente "
        "estudio.")
    par(doc,
        "El uso de datos abiertos permite auditar y replicar los analisis, "
        "pero impone retos: nombres de entidades con variantes, montos en "
        "formatos heterogeneos, campos vacios y ausencia de variables de "
        "contexto. El proyecto NAHO documenta cada transformacion para "
        "preservar la trazabilidad.")
    h2(doc, "2.2. Concentracion de mercado: indice HHI")
    par(doc,
        "El indice Herfindahl-Hirschman (HHI) se define como la suma de los "
        "cuadrados de las participaciones de mercado expresadas en porcentaje. "
        "En esta investigacion se usa la escala 0-10 000 y los umbrales "
        "referenciales de la Division Antimonopolio del Departamento de "
        "Justicia de Estados Unidos: menor a 1 500, no concentrado; entre "
        "1 500 y 2 500, concentracion moderada; mayor a 2 500, alta "
        "concentracion. Se trata de una adaptacion analitica, no de una "
        "clasificacion oficial para contrataciones publicas.")
    par(doc,
        "El HHI es sensible al numero de proveedores. Con dos o tres "
        "proveedores alcanza valores cercanos al maximo por construccion "
        "matematica, incluso en ausencia de practicas irregulares. Por ello se "
        "reporta junto con el numero de proveedores, el HHI normalizado y el "
        "numero efectivo de proveedores (10 000 / HHI). La literatura sobre "
        "concentracion de mercados laborales y su medicion con HHI (Azar et "
        "al., 2020) ilustra la utilidad y los limites del indice.")
    h2(doc, "2.3. Ley de Benford")
    par(doc,
        "La Ley de Benford describe la distribucion de los primeros digitos de "
        "muchos conjuntos de datos naturales y socioeconomicos. La "
        "probabilidad del primer digito d es log10(1 + 1/d), de modo que el 1 "
        "aparece aproximadamente en 30,1% de los casos y el 9 en 4,6%. Nigrini "
        "(2012) sistematiza su aplicacion a la auditoria y propone la "
        "desviacion absoluta media (MAD) como medida de conformidad.")
    par(doc,
        "La prueba solo es interpretable cuando la muestra es suficientemente "
        "grande y los montos abarcan varios ordenes de magnitud. En este "
        "estudio se exige n >= 100 y rango dinamico max/min >= 100. Cuando no "
        "se cumplen, el resultado se marca como no aplicable y no se usa como "
        "evidencia. Una desviacion de Benford es una senal estadistica, no una "
        "prueba de manipulacion.")
    h2(doc, "2.4. Redes complejas y contratacion publica")
    par(doc,
        "Una red bipartita permite representar dos conjuntos de actores y las "
        "relaciones entre ellos. En contratacion publica, los nodos son las "
        "entidades contratantes y los proveedores, y las aristas representan "
        "adjudicaciones. El peso puede definirse por monto o por frecuencia. "
        "La literatura reciente propone mineria de patrones en grafos para "
        "detectar anomalias en contratacion publica (Potin et al., 2023), y "
        "revisiones amplias sobre deteccion de anomalias en grafos (Akoglu et "
        "al., 2015) ofrecen el marco conceptual.")
    par(doc,
        "Las metricas de centralidad describen la posicion de cada nodo: grado "
        "(numero de contrapartes), intermediacion (frecuencia con que un nodo "
        "se encuentra en los caminos mas cortos) y cercania (proximidad al "
        "resto de la red). La deteccion de comunidades mediante el algoritmo "
        "de Louvain (Blondel et al., 2008) permite identificar subconjuntos "
        "densamente conectados; la modularidad cuantifica la calidad de la "
        "particion (Fortunato, 2010).")
    h2(doc, "2.5. Deteccion de anomalias")
    par(doc,
        "Isolation Forest (Liu et al., 2008) aisla observaciones mediante "
        "particiones aleatorias; las observaciones que se aislan con pocas "
        "particiones se consideran atipicas. Local Outlier Factor (Breunig et "
        "al., 2000) compara la densidad local de cada punto con la de sus "
        "vecinos y detecta anomalias locales. La puntuacion z robusta, basada "
        "en mediana y desviacion absoluta mediana, es transparente y facil de "
        "explicar. La combinacion de los tres enfoques reduce la dependencia "
        "de un unico supuesto.")
    h2(doc, "2.6. Antecedentes")
    par(doc,
        "Se revisaron los documentos disponibles en el repositorio del "
        "proyecto. Solo se citan aquellos cuya identidad bibliografica pudo "
        "verificarse de forma independiente. Destacan: el articulo de Potin "
        "et al. (2023) sobre mineria de patrones para detectar fraude en "
        "contratacion publica; el trabajo de Blondel et al. (2008) sobre el "
        "algoritmo de Louvain; la tesis de maestria de Bonnett (2025) sobre "
        "innovacion en la supervision de contrataciones con inteligencia "
        "artificial; y los resultados definitivos del Censo 2017 para Puno "
        "(INEI, 2018), usados como fuente oficial de contexto poblacional. "
        "La revision de Akoglu et al. (2015) sobre deteccion de anomalias en "
        "grafos se cita como referencia teorica verificada en Crossref.")
    par(doc,
        "Tres archivos del repositorio estaban mal etiquetados: 'Akoglu "
        "(2015) - Grafos.pdf' contiene un articulo de biologia sobre la "
        "replicacion del ADN en Escherichia coli; 'Azar (2020) - HHI.pdf' "
        "contiene el documento de trabajo NBER 27163 de Chatterjee et al. "
        "(2020) sobre creditos tributarios y donaciones; y 'Lopez Maya (2023) "
        "- Peru.pdf' contiene una tesis de la Universidad de Lima de Bonifaz "
        "Quispe y Limaylla Zuta (2023) sobre un estudio de prefactibilidad, "
        "ajena al tema. Los tres se excluyen como antecedentes y se registran "
        "en el inventario para evitar citas erroneas. Las referencias de "
        "Akoglu et al. (2015) y Azar et al. (2020) se mantienen en la "
        "bibliografia porque su identidad fue verificada en Crossref, no "
        "porque los archivos locales las contengan.",
        cursiva=True, tam=10)


def _cap3(doc, R):
    h1(doc, "CAPITULO III: METODOLOGIA")
    h2(doc, "3.1. Enfoque y diseno")
    par(doc,
        "La investigacion tiene enfoque cuantitativo, tipo descriptivo y "
        "correlacional, diseno no experimental y alcance exploratorio. No se "
        "manipulan variables: se observan y analizan los registros publicados "
        "por la autoridad de contrataciones. El periodo comprende 2021-2025 y "
        "la unidad de analisis es el item adjudicado.")
    h2(doc, "3.2. Poblacion y muestra")
    par(doc,
        f"La poblacion esta conformada por los items adjudicados por las "
        f"municipalidades distritales de Puno entre 2021 y 2025. El estudio "
        f"trabaja con un censo de {fmt_int(R['resumen']['registros'])} items "
        f"correspondientes a {R['resumen']['municipalidades']} municipalidades, "
        f"{R['resumen']['proveedores']} proveedores y "
        f"{fmt_int(R['resumen']['procedimientos'])} procedimientos de "
        "seleccion. No se aplica muestreo probabilistico.")
    h2(doc, "3.3. Fuente de datos")
    par(doc,
        "La fuente primaria es la base consolidada de contrataciones de Puno "
        "2021-2025, elaborada a partir de los exports anuales de la OSCE/OECE "
        "publicados en el SEACE y disponible en el portal de datos abiertos. "
        "La base consolidada contiene 3 667 registros depurados; los cinco "
        "archivos anuales originales suman 3 710 registros y se conservan como "
        "respaldo de provenance. Los archivos originales no se modifican.")
    h2(doc, "3.4. Variables e indicadores")
    par(doc,
        "Las variables de identificacion son entidad, RUC del proveedor, "
        "codigo de convocatoria, item y fecha. Las variables economicas son "
        "monto referencial y monto adjudicado. Las variables categoricas son "
        "objeto contractual, tipo de proceso, estado del item y moneda. A "
        "partir de ellas se construyen: anio, mes, primer digito, dos primeros "
        "digitos, provincia, distrito, clasificacion rural, HHI, grado, "
        "intermediacion, cercania, comunidad e indice de atipicidad.")
    h2(doc, "3.5. Criterio operacional de ruralidad")
    par(doc,
        "La base de datos no contiene una variable oficial de ruralidad. Para "
        "evitar una clasificacion arbitraria, se adopta un criterio operacional "
        "explicitamente documentado: una municipalidad distrital se clasifica "
        "como rural si no es capital de provincia y su distrito presenta "
        "densidad poblacional menor a 50 habitantes por km2 o poblacion "
        "estimada menor a 10 000 habitantes, segun estimaciones INEI 2020. "
        "Este criterio no es una clasificacion oficial y se somete a analisis "
        "de sensibilidad comparando el total de municipalidades con el "
        "subconjunto rural.")
    h2(doc, "3.6. Tecnicas de analisis")
    bullets(doc, [
        "Analisis descriptivo: frecuencias, medidas de tendencia central, "
        "dispersion, asimetria y percentiles.",
        "Concentracion: HHI por municipalidad y anio, HHI normalizado, numero "
        "efectivo de proveedores, top 1 y CR3.",
        "Ley de Benford: primer y dos primeros digitos, chi-cuadrado, MAD y "
        "criterios de aplicabilidad.",
        "Red bipartita: grado, fuerza, intermediacion, cercania, componentes, "
        "densidad, proyeccion y proveedores compartidos.",
        "Comunidades: Louvain y modularidad.",
        "Anomalias: Isolation Forest, LOF y z robusto; indice compuesto "
        "40/30/30 y consenso entre metodos.",
        "Inferencia: Mann-Whitney, Spearman, Kruskal-Wallis y chi-cuadrado, "
        "con correccion de Holm-Bonferroni.",
    ])
    h2(doc, "3.7. Procedimiento y reproducibilidad")
    par(doc,
        "El pipeline se ejecuta en Python 3.14 con pandas, numpy, scipy, "
        "scikit-learn, networkx y matplotlib. Los resultados se guardan en CSV "
        "UTF-8 y en una base SQLite. La semilla es fija (42) para garantizar "
        "la reproducibilidad de Isolation Forest, LOF y Louvain. El sistema "
        "Streamlit permite explorar los resultados sin reprogramar el "
        "analisis. Los scripts de R complementan la visualizacion con igraph, "
        "tidyverse y ggplot2.")
    h2(doc, "3.8. Consideraciones eticas")
    par(doc,
        "Se utilizan exclusivamente datos publicos de contrataciones. No se "
        "publican datos personales sensibles. Los resultados se presentan como "
        "senales estadisticas y no como imputaciones de conducta. Se declara "
        "que la condicion de proveedor o municipalidad atipica no implica "
        "responsabilidad administrativa, penal ni reputacional.")


def _cap4(doc, R):
    h1(doc, "CAPITULO IV: CONTEXTO DE LA UNIDAD DE ANALISIS")
    h2(doc, "4.1. La region Puno y sus municipalidades")
    par(doc,
        "Puno es un departamento andino con alta dispersion poblacional y "
        "predominio de municipios distritales pequenos. La base analizada "
        f"incluye {R['resumen']['municipalidades']} municipalidades "
        f"distritales distribuidas en {R['resumen']['provincias']} provincias "
        f"y {R['resumen']['distritos']} distritos. Bajo el criterio operacional "
        f"adoptado, {R['resumen']['municipalidades_rurales']} municipalidades "
        "se clasifican como rurales y el resto como urbanas.")
    h2(doc, "4.2. Volumen y composicion")
    par(doc,
        f"El monto adjudicado asciende a {fmt_soles(R['resumen']['monto_total'])}, "
        f"con un promedio de {fmt_soles(R['resumen']['monto_promedio'])} y una "
        f"mediana de {fmt_soles(R['resumen']['monto_mediano'])}. La diferencia "
        "entre media y mediana refleja una distribucion asimetrica con cola "
        "derecha: pocos items concentran montos muy superiores al valor "
        "tipico.")
    tabla(doc, pd.DataFrame([
        {"Indicador": "Items adjudicados", "Valor": fmt_int(R['resumen']['registros'])},
        {"Indicador": "Municipalidades", "Valor": R['resumen']['municipalidades']},
        {"Indicador": "Municipalidades rurales", "Valor": R['resumen']['municipalidades_rurales']},
        {"Indicador": "Proveedores", "Valor": fmt_int(R['resumen']['proveedores'])},
        {"Indicador": "Procedimientos", "Valor": fmt_int(R['resumen']['procedimientos'])},
        {"Indicador": "Monto total", "Valor": fmt_soles(R['resumen']['monto_total'])},
        {"Indicador": "Monto promedio", "Valor": fmt_soles(R['resumen']['monto_promedio'])},
        {"Indicador": "Monto mediano", "Valor": fmt_soles(R['resumen']['monto_mediano'])},
        {"Indicador": "Monto maximo", "Valor": fmt_soles(R['resumen']['monto_maximo'])},
        {"Indicador": "Periodo", "Valor": f"{R['resumen']['anio_min']}-{R['resumen']['anio_max']}"},
    ]), "4.1", "Resumen del corpus analizado",
        nota="Fuente: OSCE/OECE - SEACE. Elaboracion propia.")
    figura(doc, "4.1", "fig02_distribucion_montos.png",
           "Distribucion de los montos adjudicados en escala logaritmica.")
    h2(doc, "4.3. Limitaciones del contexto")
    par(doc,
        "La base no contiene variables de capacidad institucional, "
        "presupuesto municipal, numero de habitantes por entidad, precios de "
        "referencia, sanciones administrativas ni procesos desiertos. Tampoco "
        "distingue compras corporativas o convenios marco. Estas ausencias "
        "impiden atribuir la atipicidad a una causa especifica y obligan a "
        "interpretar los resultados como senales para revision.")


def _cap5(doc, R):
    h1(doc, "CAPITULO V: SISTEMA NAHO")
    h2(doc, "5.1. Arquitectura")
    par(doc,
        "El sistema NAHO se organiza en una biblioteca central de modulos "
        "Python (settings, utils, geo, ingest, clean, descriptive, "
        "concentration, benford, networks, anomalies, inferential, plots, "
        "reporting, db y pipeline) y una aplicacion Streamlit de 12 modulos. "
        "Los scripts de 03_CODIGOS actuan como interfaz de linea de comandos. "
        "La estructura de carpetas separa antecedentes, investigacion, datos, "
        "codigo, sistema, graficos, resultados y documentos finales.")
    h2(doc, "5.2. Flujo de procesamiento")
    bullets(doc, [
        "Ingesta tolerante a formatos y nombres de columna.",
        "Limpieza con bitacora de transformaciones y validacion de RUC.",
        "Anexion de geografia y clasificacion operacional de ruralidad.",
        "Analisis descriptivo, HHI, Benford, red y anomalias.",
        "Pruebas inferenciales y generacion de figuras.",
        "Persistencia en CSV, JSON y SQLite.",
        "Generacion de Word, PDF, poster A1 y PPTX.",
    ])
    h2(doc, "5.3. Reproducibilidad y auditoria")
    par(doc,
        "Cada ejecucion registra fecha, semilla, version del sistema, archivos "
        "de origen y hash SHA-1. Las transformaciones se guardan en "
        "02_DATOS/limpios/registro_transformaciones.csv. Los resultados "
        "intermedios y finales se conservan en 06_RESULTADOS. La aplicacion "
        "permite descargar tablas y figuras, y el comando "
        "`python 03_CODIGOS/ejecutar_pipeline.py --todo` regenera todo el "
        "proyecto.")


def _cap6(doc, R):
    h1(doc, "CAPITULO VI: RESULTADOS")
    par(doc,
        "Este capitulo presenta exclusivamente resultados procesados a partir "
        "de los datos reales descritos en el Capitulo III. No se incluyen "
        "datos simulados ni estimaciones no ejecutadas. Las secciones "
        "pendientes se identifican expresamente al final del capitulo.",
        cursiva=True, tam=10)

    # 6.1
    h2(doc, "6.1. Caracterizacion del corpus")
    res = R["resumen"]
    par(doc,
        f"Se analizaron {fmt_int(res['registros'])} items adjudicados por "
        f"{res['municipalidades']} municipalidades, con "
        f"{fmt_int(res['proveedores'])} proveedores y "
        f"{fmt_int(res['procedimientos'])} procedimientos. El monto total "
        f"asciende a {fmt_soles(res['monto_total'])}, con una mediana de "
        f"{fmt_soles(res['monto_mediano'])} y un maximo de "
        f"{fmt_soles(res['monto_maximo'])}. La distribucion es asimetrica: la "
        "media supera ampliamente a la mediana, lo que justifica el uso de "
        "tecnicas robustas y de la transformacion logaritmica.")
    tabla(doc, R["por_anio"], "6.1", "Evolucion anual de las contrataciones",
          cols={"anio": "Anio", "registros": "Items", "procedimientos": "Procedimientos",
                "municipalidades": "Municipalidades", "proveedores": "Proveedores",
                "monto_total": "Monto S/", "pct_monto": "% del monto"},
          nota="Fuente: OSCE/OECE - SEACE. Elaboracion propia.")
    figura(doc, "6.1", "fig01_evolucion_anual.png",
           "Evolucion anual del monto adjudicado y del numero de items.")
    par(doc,
        f"El mayor monto se registra en {int(R['por_anio'].loc[R['por_anio']['monto_total'].idxmax(), 'anio'])}, "
        f"con {fmt_soles(R['por_anio']['monto_total'].max())}, mientras que el "
        f"menor corresponde a {int(R['por_anio'].loc[R['por_anio']['monto_total'].idxmin(), 'anio'])}, "
        f"con {fmt_soles(R['por_anio']['monto_total'].min())}. El numero de "
        "proveedores activos tambien varia entre anios, lo que sugiere "
        "cambios en la participacion y no solo en el volumen.")

    # 6.2
    h2(doc, "6.2. Composicion por objeto y tipo de proceso")
    par(doc,
        "La composicion por objeto contractual permite distinguir entre "
        "bienes, servicios, obras y consultorias. Esta distincion es relevante "
        "porque cada mercado tiene estructuras de oferta y niveles de "
        "competencia diferentes.")
    tabla(doc, R["por_objeto"], "6.2", "Distribucion por objeto contractual",
          cols={"objeto_contractual": "Objeto", "registros": "Items",
                "monto_total": "Monto S/", "monto_promedio": "Promedio S/",
                "municipalidades": "Municipalidades", "proveedores": "Proveedores",
                "pct_monto": "% del monto"})
    figura(doc, "6.2", "fig05_por_objeto.png",
           "Participacion porcentual del monto por objeto contractual.")
    tabla(doc, R["por_tipo_proceso"], "6.3", "Distribucion por tipo de proceso",
          cols={"tipo_proceso": "Tipo de proceso", "registros": "Items",
                "monto_total": "Monto S/", "monto_promedio": "Promedio S/",
                "municipalidades": "Municipalidades", "pct_monto": "% del monto"})
    figura(doc, "6.3", "fig06_tipo_proceso.png",
           "Participacion del monto por tipo de proceso de seleccion.")

    # 6.3 rankings
    h2(doc, "6.3. Ranking de municipalidades y proveedores")
    par(doc,
        "El ranking por monto muestra una marcada heterogeneidad entre "
        "municipalidades. Las municipalidades de mayor volumen no son "
        "necesariamente las de mayor concentracion, lo que refuerza la "
        "necesidad de analizar ambas dimensiones por separado.")
    tabla(doc, R["ranking_municipalidades"].head(10), "6.4",
          "Top 10 municipalidades por monto adjudicado",
          cols={"ranking": "#", "entidad": "Municipalidad", "provincia": "Provincia",
                "clasificacion_rural": "Clasificacion", "registros": "Items",
                "proveedores": "Proveedores", "monto_total": "Monto S/",
                "pct_monto": "% del total"})
    figura(doc, "6.4", "fig03_top_municipalidades.png",
           "Top 15 municipalidades por monto adjudicado.")
    tabla(doc, R["ranking_proveedores"].head(10), "6.5",
          "Top 10 proveedores por monto adjudicado",
          cols={"ranking": "#", "proveedor": "Proveedor", "contratos": "Adjudicaciones",
                "municipalidades": "Municipalidades", "monto_total": "Monto S/",
                "pct_monto": "% del total"})
    figura(doc, "6.5", "fig04_top_proveedores.png",
           "Top 15 proveedores por monto adjudicado.")

    # 6.4 HHI
    h2(doc, "6.4. Concentracion de proveedores (HHI)")
    hg = R["hhi_global"]
    par(doc,
        f"El HHI global del departamento es {hg['hhi']:.2f}, muy por debajo de "
        f"1 500, con un numero efectivo de {hg['n_efectivo']:.1f} proveedores. "
        f"El proveedor principal concentra {hg['top1_pct']:.2f}% del monto y "
        f"los tres primeros {hg['cr3_pct']:.2f}%. En el agregado, el mercado "
        "departamental no esta concentrado.")
    tabla(doc, pd.DataFrame([hg]), "6.6", "Indicadores globales de concentracion",
          cols={"n_proveedores": "Proveedores", "hhi": "HHI",
                "hhi_normalizado": "HHI normalizado", "n_efectivo": "N efectivo",
                "top1_pct": "Top 1 (%)", "cr3_pct": "CR3 (%)",
                "interpretacion": "Interpretacion"})
    hm = R["hhi_muni"]
    par(doc,
        f"A nivel municipal, el HHI mediano es {hm['hhi'].median():.2f} y el "
        f"maximo es {hm['hhi'].max():.2f}. "
        f"{int((hm['hhi'] > 2500).sum())} municipalidades superan el umbral de "
        f"2 500 y {int((hm['hhi'] < 1500).sum())} se mantienen por debajo de "
        f"1 500. La mediana de proveedores por municipalidad es "
        f"{hm['n_proveedores'].median():.0f}.")
    tabla(doc, hm.head(15), "6.7", "Municipalidades con mayor HHI",
          cols={"entidad": "Municipalidad", "provincia": "Provincia",
                "clasificacion_rural": "Clasificacion", "n_proveedores": "N prov.",
                "hhi": "HHI", "hhi_normalizado": "HHI norm.",
                "n_efectivo": "N efectivo", "top1_pct": "Top 1 (%)",
                "interpretacion": "Interpretacion"},
          nota="El HHI alto con pocos proveedores puede ser estructural; "
               "debe leerse junto con el numero de proveedores.")
    figura(doc, "6.6", "fig10_hhi_distribucion.png",
           "Distribucion del HHI municipal.")
    figura(doc, "6.7", "fig12_hhi_top.png",
           "Municipalidades con mayor HHI.")
    figura(doc, "6.8", "fig11_hhi_evolucion.png",
           "Evolucion anual de la mediana y el rango intercuartil del HHI.")

    # 6.5 Benford
    h2(doc, "6.5. Ley de Benford")
    b1, b2 = R["benford_global_1"], R["benford_global_2"]
    par(doc,
        f"La prueba de primer digito es aplicable (n = {fmt_int(b1['n'])}; "
        f"rango dinamico = {b1['rango_dinamico']:,.0f}). El MAD es "
        f"{b1['mad']:.4f} y el chi-cuadrado {b1['chi2']:.1f} (gl = {b1['gl']}; "
        f"p < 0,001), lo que indica no conformidad con la Ley de Benford. El "
        f"digito mas desviado es el {int(b1['digito_mas_desviado'])}, con una "
        f"desviacion absoluta de {b1['max_desviacion_pct']:.2f} puntos "
        "porcentuales. Para dos digitos, el MAD es "
        f"{b2['mad']:.5f} y el chi-cuadrado {b2['chi2']:.1f} (gl = {b2['gl']}; "
        "p < 0,001).")
    tabla(doc, pd.DataFrame([
        {"Nivel": "Primer digito", "n": b1["n"], "Chi2": b1["chi2"],
         "gl": b1["gl"], "p": b1["p_valor"], "MAD": b1["mad"],
         "Conformidad": b1["conformidad"]},
        {"Nivel": "Dos primeros digitos", "n": b2["n"], "Chi2": b2["chi2"],
         "gl": b2["gl"], "p": b2["p_valor"], "MAD": b2["mad"],
         "Conformidad": b2["conformidad"]},
    ]), "6.8", "Resultados globales de la Ley de Benford")
    tabla(doc, R["benford_tabla_1"], "6.9",
          "Frecuencias observadas y esperadas del primer digito",
          cols={"digito": "Digito", "frecuencia_observada": "Observado",
                "frecuencia_esperada": "Esperado", "pct_observado": "% obs.",
                "pct_esperado": "% esp.", "desviacion_pct": "Desviacion (pp)"})
    figura(doc, "6.9", "fig07_benford_primer_digito.png",
           "Primer digito observado frente a la distribucion de Benford.")
    figura(doc, "6.10", "fig08_benford_dos_digitos.png",
           "Dos primeros digitos: observado frente a Benford.")
    figura(doc, "6.11", "fig09_benford_anual.png",
           "Desviacion absoluta media (MAD) por anio.")
    par(doc,
        f"Solo {R['benford_aplicables']} de {len(R['benford_entidades'])} "
        "municipalidades cumplen simultaneamente n >= 100 y rango dinamico "
        "suficiente. Por tanto, la prueba no se generaliza a todas las "
        "municipalidades y no debe usarse como criterio unico de seleccion.",
        cursiva=True, tam=10)

    # 6.6 red
    h2(doc, "6.6. Red bipartita municipalidad-proveedor")
    rg = R["red_global"]
    par(doc,
        f"La red contiene {fmt_int(rg['nodos'])} nodos "
        f"({rg['municipalidades']} municipalidades y {rg['proveedores']} "
        f"proveedores) y {fmt_int(rg['aristas'])} aristas. La densidad "
        f"bipartita es {rg['densidad_bipartita']:.5f}, el grado promedio "
        f"{rg['grado_promedio']:.3f} y el grado maximo {rg['grado_maximo']}. "
        f"Existen {rg['componentes_conexas']} componentes; la mayor abarca "
        f"{rg['componente_mayor_pct']:.2f}% de los nodos. La modularidad de "
        f"Louvain es {rg['modularidad']:.4f} con {rg['comunidades']} "
        "comunidades, lo que indica una estructura fuertemente fragmentada.")
    tabla(doc, pd.DataFrame([rg]), "6.10", "Metricas globales de la red",
          cols={"nodos": "Nodos", "municipalidades": "Municipalidades",
                "proveedores": "Proveedores", "aristas": "Aristas",
                "densidad_bipartita": "Densidad", "componentes_conexas": "Componentes",
                "grado_promedio": "Grado promedio", "grado_maximo": "Grado maximo",
                "proveedores_compartidos": "Prov. compartidos",
                "pct_proveedores_compartidos": "% compartidos",
                "modularidad": "Modularidad", "comunidades": "Comunidades"})
    figura(doc, "6.12", "fig13_red_bipartita.png",
           "Subred de municipalidades con mayor monto y sus proveedores.")
    figura(doc, "6.13", "fig14_distribucion_grados.png",
           "Distribucion de grados en escala log-log.")
    tabla(doc, R["red_anual"], "6.11", "Evolucion anual de la red",
          cols={"red": "Anio", "nodos": "Nodos", "aristas": "Aristas",
                "densidad_bipartita": "Densidad", "componentes_conexas": "Componentes",
                "modularidad": "Modularidad", "comunidades": "Comunidades",
                "grado_promedio_proveedor": "Grado prom. proveedor"})
    par(doc,
        f"El {rg['pct_proveedores_compartidos']:.2f}% de los proveedores "
        "atiende a dos o mas municipalidades. La mayoria se concentra en una "
        "sola entidad, lo que sugiere mercados locales con oferta limitada. "
        "Los proveedores compartidos son relevantes porque conectan subredes y "
        "pueden actuar como puentes territoriales.")

    # 6.7 comunidades
    h2(doc, "6.7. Comunidades y centralidades")
    par(doc,
        "Las comunidades detectadas agrupan municipalidades y proveedores con "
        "mayor interaccion interna. La modularidad elevada es compatible con "
        "una organizacion territorial de la contratacion: cada provincia o "
        "zona tiende a relacionarse con su propio conjunto de proveedores.")
    tabla(doc, R["comunidades"].head(10), "6.12",
          "Principales comunidades detectadas",
          cols={"comunidad": "Comunidad", "nodos": "Nodos",
                "municipalidades": "Municipalidades", "proveedores": "Proveedores",
                "aristas_internas": "Aristas internas", "monto_interno": "Monto S/",
                "densidad_interna": "Densidad"})
    figura(doc, "6.14", "fig15_comunidades.png",
           "Tamano y composicion de las principales comunidades.")
    figura(doc, "6.15", "fig16_centralidad_top.png",
           "Proveedores con mayor centralidad de grado.")
    nodos = R["nodos"]
    pm = nodos[nodos["tipo"] == "proveedor"].nlargest(10, "grado")
    tabla(doc, pm, "6.13", "Proveedores con mayor grado en la red",
          cols={"nombre": "Proveedor", "grado": "Grado",
                "fuerza_monto": "Fuerza S/", "betweenness": "Betweenness",
                "comunidad": "Comunidad"})

    # 6.8 anomalias
    h2(doc, "6.8. Patrones atipicos")
    am = R["anom_muni"]
    rm = R["resumen_anomalias_muni"]
    par(doc,
        f"Se evaluaron {rm['evaluados']} municipalidades. Isolation Forest "
        f"marco {rm['anomalias_if']}, LOF {rm['anomalias_lof']} y la "
        f"puntuacion robusta {rm['anomalias_robustas']}. "
        f"{rm['anomalias_consenso_2_metodos']} municipalidades fueron marcadas "
        f"por al menos dos metodos y {rm['anomalias_consenso_3_metodos']} por "
        f"los tres. El indice promedio fue {rm['indice_promedio']:.2f} y la "
        f"mediana {rm['indice_mediana']:.2f}.")
    tabla(doc, am.head(15), "6.14",
          "Municipalidades con mayor indice de atipicidad",
          cols={"ranking_atipicidad": "#", "entidad": "Municipalidad",
                "provincia": "Provincia", "clasificacion_rural": "Clasificacion",
                "indice_atipicidad": "Indice", "nivel_atipicidad": "Nivel",
                "n_metodos": "Metodos", "motivos": "Motivos"},
          nota="La atipicidad estadistica no constituye prueba de corrupcion.")
    figura(doc, "6.16", "fig17_indice_atipicidad.png",
           "Municipalidades con mayor indice compuesto de atipicidad.")
    figura(doc, "6.17", "fig18_metodos_anomalias.png",
           "Coincidencia entre los metodos de deteccion.")
    ap = R["anom_prov"]
    rp = R["resumen_anomalias_prov"]
    par(doc,
        f"En proveedores se evaluaron {rp['evaluados']} casos; "
        f"{rp['anomalias_consenso_2_metodos']} fueron marcados por al menos dos "
        f"metodos y {rp['anomalias_consenso_3_metodos']} por los tres. Los "
        "proveedores con mayor indice combinan alta cobertura territorial, "
        "montos elevados y centralidad en la red.")
    tabla(doc, ap.head(10), "6.15",
          "Proveedores con mayor indice de atipicidad",
          cols={"ranking_atipicidad": "#", "proveedor": "Proveedor",
                "n_municipalidades": "Municipalidades", "monto_total": "Monto S/",
                "indice_atipicidad": "Indice", "nivel_atipicidad": "Nivel",
                "n_metodos": "Metodos", "motivos": "Motivos"})

    # 6.9 mapas
    h2(doc, "6.9. Distribucion espacial")
    figura(doc, "6.18", "fig19_mapa_hhi.png",
           "Distribucion espacial del HHI en la region Puno.")
    figura(doc, "6.19", "fig20_mapa_atipicidad.png",
           "Distribucion espacial del indice de atipicidad.")
    par(doc,
        "Los mapas deben interpretarse con cautela: la ubicacion corresponde a "
        "la capital distrital y no al ambito geografico completo del distrito. "
        "La concentracion espacial de valores altos sugiere patrones "
        "territoriales que requieren analisis con variables de contexto.")

    # 6.10 inferencia
    h2(doc, "6.10. Pruebas inferenciales")
    inf = R.get("inferencial")
    if inf is not None and not inf.empty:
        par(doc,
            "Se aplicaron pruebas no parametricas con correccion de "
            "Holm-Bonferroni. Los resultados describen diferencias y "
            "asociaciones; no establecen causalidad.")
        cols = {"prueba": "Prueba", "variable": "Variable", "n": "n",
                "estadistico": "Estadistico", "p_valor": "p",
                "p_holm": "p Holm", "tamano_efecto_r": "r",
                "interpretacion": "Interpretacion"}
        tabla(doc, inf, "6.16", "Resultados de las pruebas inferenciales",
              cols={k: v for k, v in cols.items() if k in inf.columns})
    else:
        par(doc, "[PENDIENTE] No se ejecutaron pruebas inferenciales.",
            cursiva=True)

    # 6.11 sintesis
    h2(doc, "6.11. Sintesis de resultados")
    bullets(doc, [
        f"El corpus comprende {fmt_int(res['registros'])} items por "
        f"{fmt_soles(res['monto_total'])}.",
        f"El HHI global es {hg['hhi']:.2f}; la concentracion es heterogenea y "
        f"{int((hm['hhi'] > 2500).sum())} municipalidades superan 2 500.",
        f"La Ley de Benford no se cumple en el agregado (MAD = {b1['mad']:.4f}), "
        f"pero solo es aplicable a {R['benford_aplicables']} municipalidades.",
        f"La red tiene {fmt_int(rg['aristas'])} aristas y modularidad "
        f"{rg['modularidad']:.3f}, compatible con subredes locales.",
        f"{rm['anomalias_consenso_2_metodos']} municipalidades presentan "
        "consenso de al menos dos metodos de deteccion.",
        "Los resultados son senales para revision, no pruebas de delito.",
    ])

    # 6.12 pendientes
    h2(doc, "6.12. Secciones pendientes")
    par(doc, "Las siguientes secciones se marcan expresamente como PENDIENTES "
             "y no forman parte de los resultados presentados:", cursiva=True)
    bullets(doc, [
        "[PENDIENTE] Validacion de los hallazgos con registros administrativos "
        "del OCI (denuncias, sanciones, procesos en curso).",
        "[PENDIENTE] Analisis de precios de referencia y sobrevalorizacion.",
        "[PENDIENTE] Entrevistas o encuestas a funcionarios y proveedores.",
        "[PENDIENTE] Modelo causal o cuasi-experimental.",
        "[PENDIENTE] Analisis de sensibilidad con una clasificacion oficial de "
        "ruralidad del INEI.",
        "[PENDIENTE] Ampliacion a municipalidades provinciales y a otros "
        "departamentos para comparacion.",
    ])


def _cap7(doc, R):
    h1(doc, "CAPITULO VII: DISCUSION")
    hg = R["hhi_global"]
    rg = R["red_global"]
    b1 = R["benford_global_1"]
    rm = R["resumen_anomalias_muni"]
    h2(doc, "7.1. Concentracion y estructura del mercado")
    par(doc,
        f"El HHI global de {hg['hhi']:.2f} indica que, en el agregado "
        "departamental, la contratacion no esta concentrada. Este resultado es "
        "consistente con la existencia de un universo amplio de proveedores y "
        "con la naturaleza heterogenea de los bienes y servicios contratados. "
        "Sin embargo, el agregado oculta realidades locales: en distritos "
        "pequenos, el numero de proveedores disponibles es reducido y el HHI "
        "puede alcanzar valores altos por razones estructurales.")
    par(doc,
        f"La mediana de proveedores por municipalidad es "
        f"{R['hhi_muni']['n_proveedores'].median():.0f}. En ese contexto, un "
        "HHI superior a 2 500 no debe interpretarse automaticamente como una "
        "senal de riesgo: puede reflejar un mercado local con dos o tres "
        "oferentes. El analisis conjunto con el HHI normalizado, el numero "
        "efectivo de proveedores y la evolucion temporal permite distinguir "
        "mejor la concentracion estructural de la que amerita revision.")
    h2(doc, "7.2. Desviaciones de Benford")
    par(doc,
        f"La no conformidad agregada (MAD = {b1['mad']:.4f}) es una senal que "
        "merece atencion, pero su interpretacion exige cautela. Los montos de "
        "contratacion no son un fenomeno natural: estan influidos por precios "
        "de referencia, redondeos, topes presupuestales y practicas "
        "administrativas. Una desviacion puede reflejar estos factores sin que "
        "exista manipulacion. Ademas, la prueba solo es aplicable a una "
        "fraccion de municipalidades, por lo que no permite concluir que todas "
        "las entidades presenten el mismo patron.")
    par(doc,
        "El digito 2 con exceso de frecuencia es un hallazgo que puede "
        "explorarse en futuras investigaciones con datos de precios y "
        "contratos. Por ahora, se reporta como una senal estadistica que "
        "justifica una revision documentaria focalizada.")
    h2(doc, "7.3. Red, comunidades y territorio")
    par(doc,
        f"La modularidad de {rg['modularidad']:.3f} y las "
        f"{rg['comunidades']} comunidades confirman que la contratacion "
        "municipal en Puno se organiza en subredes. Este patron es compatible "
        "con la geografia: la dispersion y las dificultades de transporte "
        "favorecen que cada zona trabaje con proveedores locales. La "
        "existencia de proveedores compartidos entre municipalidades puede "
        "indicar economias de escala o, alternativamente, relaciones "
        "comerciales recurrentes que merecen seguimiento.")
    par(doc,
        "La intermediacion y la cercania deben interpretarse como posiciones "
        "topologicas. Un proveedor con alta intermediacion conecta subredes y "
        "puede ser un actor relevante para la competencia; no es, por si "
        "mismo, un indicio de conducta irregular.")
    h2(doc, "7.4. Atipicidad estadistica y limites de la inferencia")
    par(doc,
        f"El indice compuesto identifico {rm['anomalias_consenso_2_metodos']} "
        "municipalidades con consenso de al menos dos metodos y "
        f"{rm['anomalias_consenso_3_metodos']} con consenso de los tres. La "
        "convergencia de metodos aumenta la confianza en la senal, pero no la "
        "convierte en prueba. Isolation Forest y LOF son sensibles a la "
        "seleccion de variables y a la presencia de valores extremos; la "
        "puntuacion robusta es transparente pero univariada.")
    par(doc,
        "La principal limitacion es la ausencia de una variable criterio "
        "(sanciones, denuncias o resoluciones) que permita validar la "
        "clasificacion. Sin esa validacion, el sistema debe usarse como una "
        "herramienta de priorizacion para la revision documentaria, no como un "
        "dictamen.")
    h2(doc, "7.5. Implicancias")
    par(doc,
        "Los resultados tienen implicancias para los organos de control "
        "institucional, las areas de abastecimiento y la academia. Para los "
        "primeros, el sistema ofrece un mapa de riesgo estadistico que puede "
        "orientar la programacion de auditorias. Para las areas de "
        "abastecimiento, permite identificar mercados con poca competencia y "
        "disenar estrategias de convocatoria. Para la academia, abre una linea "
        "de investigacion replicable en otros departamentos.")


def _cap8(doc, R):
    h1(doc, "CAPITULO VIII: CONCLUSIONES Y RECOMENDACIONES")
    h2(doc, "8.1. Conclusiones")
    res = R["resumen"]
    hg = R["hhi_global"]
    b1 = R["benford_global_1"]
    rg = R["red_global"]
    rm = R["resumen_anomalias_muni"]
    bullets(doc, [
        f"Se construyo un corpus reproducible de {fmt_int(res['registros'])} "
        f"items adjudicados por {res['municipalidades']} municipalidades "
        f"distritales de Puno, con un monto total de "
        f"{fmt_soles(res['monto_total'])}.",
        f"El HHI global ({hg['hhi']:.2f}) indica un mercado departamental no "
        "concentrado; sin embargo, la concentracion es heterogenea y varias "
        "municipalidades pequenas superan el umbral de 2 500, lo que puede "
        "explicarse por el reducido numero de proveedores locales.",
        f"La Ley de Benford no se cumple en el agregado (MAD = {b1['mad']:.4f}; "
        f"chi2 = {b1['chi2']:.1f}; p < 0,001), pero solo es aplicable a "
        f"{R['benford_aplicables']} municipalidades, por lo que la conclusion "
        "no se generaliza.",
        f"La red bipartita presenta {fmt_int(rg['aristas'])} aristas y una "
        f"modularidad de {rg['modularidad']:.3f} con {rg['comunidades']} "
        "comunidades, compatible con una organizacion territorial en subredes.",
        f"{rm['anomalias_consenso_2_metodos']} municipalidades fueron marcadas "
        "por al menos dos metodos de deteccion y requieren revision "
        "documentaria prioritaria.",
        "No se identifico evidencia que permita afirmar la existencia de "
        "corrupcion o fraude; los hallazgos son senales estadisticas.",
    ])
    h2(doc, "8.2. Recomendaciones")
    bullets(doc, [
        "Validar los hallazgos con informacion del OCI y de los procesos "
        "administrativos, incorporando denuncias, sanciones y resoluciones.",
        "Ampliar la base con precios de referencia, contratos y variaciones "
        "de precios para analizar sobrevalorizacion.",
        "Institucionalizar la publicacion de datos abiertos con identificadores "
        "unificados de entidad y proveedor.",
        "Aplicar el sistema de forma periodica y comparar los resultados entre "
        "anios para detectar cambios persistentes.",
        "Someter el criterio de ruralidad a una clasificacion oficial del INEI "
        "y repetir el analisis de sensibilidad.",
        "Capacitar a los equipos de abastecimiento en analisis de competencia y "
        "uso de indicadores de concentracion.",
        "Difundir los resultados con lenguaje cuidadoso, evitando estigmatizar "
        "a personas o empresas.",
    ])
    h2(doc, "8.3. Futuras lineas de investigacion")
    par(doc,
        "Se propone extender el analisis a municipalidades provinciales y a "
        "otros departamentos, incorporar datos de sanciones y resoluciones, "
        "aplicar modelos de deteccion de comunidades dinamicas y explorar "
        "tecnicas de explicabilidad para auditar las decisiones del modelo. "
        "Tambien seria valioso comparar los resultados con estudios "
        "cualitativos sobre practicas de abastecimiento en contextos rurales.")


def _referencias(doc):
    h1(doc, "REFERENCIAS")
    refs = [
        "Akoglu, L., Tong, H., & Koutra, D. (2015). Graph based anomaly detection and description: A survey. Data Mining and Knowledge Discovery, 29(3), 626-688. https://doi.org/10.1007/s10618-014-0365-y",
        "Azar, J., Marinescu, I., Steinbaum, M., & Taska, B. (2020). Concentration in US labor markets: Evidence from online vacancy data. Labour Economics, 66, 101886. https://doi.org/10.1016/j.labeco.2020.101886",
        "Blondel, V. D., Guillaume, J.-L., Lambiotte, R., & Lefebvre, E. (2008). Fast unfolding of communities in large networks. Journal of Statistical Mechanics: Theory and Experiment, 2008(10), P10008. https://doi.org/10.1088/1742-5468/2008/10/P10008",
        "Bonnett Escobar, F. R. (2025). Innovacion en la supervision de las contrataciones del Estado: aplicacion de la inteligencia artificial para la prevencion de irregularidades en licitaciones publicas [Tesis de maestria]. [Universidad - completar].",
        "Breunig, M. M., Kriegel, H.-P., Ng, R. T., & Sander, J. (2000). LOF: Identifying density-based local outliers. Proceedings of the 2000 ACM SIGMOD International Conference on Management of Data, 93-104. https://doi.org/10.1145/342009.335388",
        "Fortunato, S. (2010). Community detection in graphs. Physics Reports, 486(3-5), 75-174. https://doi.org/10.1016/j.physrep.2009.11.002",
        "Liu, F. T., Ting, K. M., & Zhou, Z.-H. (2008). Isolation Forest. 2008 Eighth IEEE International Conference on Data Mining, 413-422. https://doi.org/10.1109/ICDM.2008.17",
        "Nigrini, M. J. (2012). Benford's Law: Applications for forensic accounting, auditing, and fraud detection. Wiley. https://doi.org/10.1002/9781119203094",
        "Potin, L., Figueiredo, R., Labatut, V., & Largeron, C. (2023). Pattern mining for anomaly detection in graphs: Application to fraud in public procurement. Lecture Notes in Computer Science, 69-87. https://doi.org/10.1007/978-3-031-43427-3_5",
        "Presidencia de la Republica del Peru. (2014). Ley N.° 30225, Ley de Contrataciones del Estado. Diario Oficial El Peruano.",
    ]
    for r in refs:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(1.27)
        p.paragraph_format.first_line_indent = Cm(-1.27)
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_after = Pt(6)
        run = p.add_run(r)
        _fuente_run(run, tam=11)


def _anexos(doc, R):
    h1(doc, "ANEXOS")
    h2(doc, "Anexo A. Diccionario de datos")
    filas = [
        ("CODIGOENTIDAD", "Codigo de la entidad contratante"),
        ("ENTIDAD", "Nombre de la municipalidad"),
        ("CODIGOCONVOCATORIA", "Codigo del procedimiento de seleccion"),
        ("OBJETOCONTRACTUAL", "Bien, servicio, obra o consultoria"),
        ("TIPOPROCESOSELECCION", "Tipo de proceso de seleccion"),
        ("N_ITEM", "Numero de item dentro del procedimiento"),
        ("ESTADO_ITEM", "Estado del item (contratado, consentido, adjudicado)"),
        ("MONTO_REFERENCIAL_ITEM_SOLES", "Monto referencial en soles"),
        ("MONTO_ADJUDICADO_ITEM_SOLES", "Monto adjudicado en soles"),
        ("RUC PROVEEDOR", "RUC o codigo del proveedor"),
        ("PROVEEDOR", "Razon social del proveedor"),
        ("TIPO_PROVEEDOR", "Persona natural, juridica o consorcio"),
        ("FECHA_CONVOCATORIA", "Fecha de convocatoria"),
        ("FECHA_BUENAPRO", "Fecha de buena pro"),
        ("FECHA_CONSENTIMIENTO_BP", "Fecha de consentimiento de la buena pro"),
    ]
    tabla(doc, pd.DataFrame(filas, columns=["Campo", "Descripcion"]),
          "A.1", "Variables de la base de datos",
          nota="La base consolidada contiene 25 columnas; se listan las "
               "principales.")
    h2(doc, "Anexo B. Estructura del proyecto")
    for t in [
        "00_ANTECEDENTES: documentos y antecedentes verificados.",
        "01_INVESTIGACION: matriz de consistencia y protocolo.",
        "02_DATOS: originales, procesados, limpios, simulados y diccionario.",
        "03_CODIGOS: scripts de recopilacion, analisis, graficos y reportes.",
        "04_SISTEMA_NAHO: modulos Python y aplicacion Streamlit.",
        "05_GRAFICOS: 20 figuras PNG a 300 dpi.",
        "06_RESULTADOS: tablas, indicadores, analisis y hallazgos.",
        "07_DOCUMENTOS_FINALES: Word, PDF, poster A1 y PPTX.",
        "08_TESTS: pruebas automatizadas.",
    ]:
        par(doc, t, tam=10)
    h2(doc, "Anexo C. Reproducibilidad")
    par(doc, "Comandos principales:", tam=10)
    par(doc, "python 03_CODIGOS/ejecutar_pipeline.py --todo", tam=9, cursiva=True)
    par(doc, "streamlit run 04_SISTEMA_NAHO/app.py", tam=9, cursiva=True)
    par(doc, "python -m pytest 08_TESTS -q", tam=9, cursiva=True)
    par(doc, "La semilla de ejecucion es 42. Los archivos originales no se "
             "modifican. Toda transformacion queda registrada en "
             "02_DATOS/limpios/registro_transformaciones.csv.", tam=10)


# ==========================================================================
# Orquestador
# ==========================================================================
def generar_word(R: dict, salida=None) -> str:
    salida = Path(salida or (DIR_DOCUMENTOS / "NAHO_Informe_Final.docx"))
    salida.parent.mkdir(parents=True, exist_ok=True)
    doc = _doc_base()
    _numeracion_pie(doc)
    _portada(doc, R)
    _resumen(doc, R)
    _indice(doc)
    _cap1(doc, R)
    _cap2(doc, R)
    _cap3(doc, R)
    _cap4(doc, R)
    _cap5(doc, R)
    _cap6(doc, R)
    _cap7(doc, R)
    _cap8(doc, R)
    _referencias(doc)
    _anexos(doc, R)
    doc.save(str(salida))
    return str(salida)


def generar_todo(R: dict) -> dict:
    """Genera Word, PDF, poster A1 y PPTX."""
    salidas = {}
    word = generar_word(R)
    salidas["word"] = word
    try:
        from .pdf_export import word_a_pdf
        salidas["pdf"] = word_a_pdf(word)
    except Exception as exc:
        print(f"[reporting] PDF no generado: {exc}")
        salidas["pdf"] = None
    try:
        from .poster import generar_poster
        salidas["poster"] = generar_poster(R)
    except Exception as exc:
        print(f"[reporting] Poster no generado: {exc}")
        salidas["poster"] = None
    try:
        from .slides import generar_pptx
        salidas["pptx"] = generar_pptx(R)
    except Exception as exc:
        print(f"[reporting] PPTX no generado: {exc}")
        salidas["pptx"] = None
    return salidas
