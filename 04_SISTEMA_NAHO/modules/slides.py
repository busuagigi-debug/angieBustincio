"""
Presentacion PPTX de sustentacion (16:9) generada con python-pptx.

Cada diapositiva se construye a partir del diccionario de resultados, de modo
que las cifras coinciden siempre con el analisis ejecutado.
"""
from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Emu, Inches, Pt

from .settings import DIR_DOCUMENTOS, DIR_GRAFICOS
from .utils import fmt_int, fmt_soles

AZUL = RGBColor(0x1F, 0x4E, 0x79)
NARANJA = RGBColor(0xC5, 0x5A, 0x11)
GRIS = RGBColor(0x40, 0x40, 0x40)
BLANCO = RGBColor(0xFF, 0xFF, 0xFF)


def _titulo(slide, texto, subtitulo=None):
    caja = slide.shapes.add_textbox(Inches(0.6), Inches(0.35), Inches(12.1),
                                    Inches(0.9))
    tf = caja.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = texto
    r.font.size = Pt(30)
    r.font.bold = True
    r.font.color.rgb = AZUL
    r.font.name = "Calibri"
    if subtitulo:
        p2 = tf.add_paragraph()
        r2 = p2.add_run()
        r2.text = subtitulo
        r2.font.size = Pt(14)
        r2.font.italic = True
        r2.font.color.rgb = GRIS
        r2.font.name = "Calibri"


def _vinetas(slide, items, x=0.7, y=1.6, w=6.0, h=5.4, tam=16):
    caja = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = caja.text_frame
    tf.word_wrap = True
    primero = True
    for t in items:
        p = tf.paragraphs[0] if primero else tf.add_paragraph()
        primero = False
        r = p.add_run()
        r.text = "• " + t
        r.font.size = Pt(tam)
        r.font.color.rgb = GRIS
        r.font.name = "Calibri"
        p.space_after = Pt(10)
    return caja


def _imagen(slide, nombre, x, y, w, h):
    for sub in ("descriptivos", "benford", "hhi", "redes", "anomalias", "mapas"):
        p = DIR_GRAFICOS / sub / nombre
        if p.exists():
            slide.shapes.add_picture(str(p), Inches(x), Inches(y),
                                     width=Inches(w))
            return
    caja = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    caja.text_frame.text = "[Figura no disponible]"


def _fondo(slide, color=BLANCO):
    relleno = slide.background.fill
    relleno.solid()
    relleno.fore_color.rgb = color


def _nueva(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _fondo(slide)
    return slide


def generar_pptx(R: dict, salida=None) -> str:
    salida = Path(salida or (DIR_DOCUMENTOS / "NAHO_Presentacion.pptx"))
    salida.parent.mkdir(parents=True, exist_ok=True)
    res = R["resumen"]
    hg = R["hhi_global"]
    b1 = R["benford_global_1"]
    rg = R["red_global"]
    rm = R["resumen_anomalias_muni"]

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    # 1. Portada
    s = _nueva(prs)
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = AZUL
    caja = s.shapes.add_textbox(Inches(0.8), Inches(2.0), Inches(11.7), Inches(3.4))
    tf = caja.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = "DETECCION DE PATRONES ATIPICOS EN CONTRATACIONES DE MUNICIPALIDADES RURALES DE PUNO, 2021-2025"
    r.font.size = Pt(32)
    r.font.bold = True
    r.font.color.rgb = BLANCO
    p2 = tf.add_paragraph()
    r2 = p2.add_run()
    r2.text = ("Redes bipartitas ponderadas, HHI, Ley de Benford y "
               "aprendizaje no supervisado")
    r2.font.size = Pt(18)
    r2.font.color.rgb = BLANCO
    p3 = tf.add_paragraph()
    r3 = p3.add_run()
    r3.text = "[Nombre del investigador] | [Universidad] | 2026"
    r3.font.size = Pt(14)
    r3.font.color.rgb = BLANCO

    # 2. Problema y objetivos
    s = _nueva(prs)
    _titulo(s, "Problema y objetivos", "Contratacion municipal en contextos rurales")
    _vinetas(s, [
        "Las municipalidades distritales de Puno contratan en territorios dispersos y con oferta limitada.",
        "La informacion de SEACE permite analizar la contratacion como red de relaciones.",
        "Objetivo: detectar patrones atipicos mediante red bipartita, HHI, Benford y anomalias.",
        "Los resultados son senales estadisticas para revision, no pruebas de delito.",
    ])

    # 3. Datos
    s = _nueva(prs)
    _titulo(s, "Datos analizados", "OSCE/OECE - SEACE, 2021-2025")
    cajas = [
        (fmt_int(res["registros"]), "items adjudicados"),
        (f"{res['municipalidades']}", "municipalidades"),
        (fmt_int(res["proveedores"]), "proveedores"),
        (fmt_soles(res["monto_total"]), "monto total"),
    ]
    x = 0.7
    for valor, etiqueta in cajas:
        caja = s.shapes.add_textbox(Inches(x), Inches(2.0), Inches(2.9), Inches(1.6))
        tf = caja.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run(); r.text = valor
        r.font.size = Pt(30); r.font.bold = True; r.font.color.rgb = AZUL
        p2 = tf.add_paragraph(); p2.alignment = PP_ALIGN.CENTER
        r2 = p2.add_run(); r2.text = etiqueta
        r2.font.size = Pt(14); r2.font.color.rgb = GRIS
        x += 3.05
    _vinetas(s, [
        "Fuente primaria: base consolidada depurada de exports anuales de SEACE.",
        "No se usan datos simulados en los resultados.",
        "Cada transformacion queda registrada para auditoria.",
    ], y=4.0)

    # 4. Metodologia
    s = _nueva(prs)
    _titulo(s, "Metodologia", "Cinco capas de analisis")
    _vinetas(s, [
        "1. Limpieza y trazabilidad de los registros.",
        "2. Analisis descriptivo y HHI (escala 0-10 000).",
        "3. Ley de Benford con criterios de aplicabilidad.",
        "4. Red bipartita: grado, intermediacion, cercania, Louvain.",
        "5. Isolation Forest, LOF y z robusto; indice 40/30/30.",
        "6. Pruebas no parametricas con correccion de Holm.",
    ])

    # 5. HHI
    s = _nueva(prs)
    _titulo(s, "Concentracion de proveedores", "Indice Herfindahl-Hirschman")
    _imagen(s, "fig12_hhi_top.png", 6.4, 1.5, 6.4, 5.0)
    _vinetas(s, [
        f"HHI global: {hg['hhi']:.2f} (no concentrado).",
        f"Numero efectivo de proveedores: {hg['n_efectivo']:.1f}.",
        f"Top 1: {hg['top1_pct']:.2f}% | CR3: {hg['cr3_pct']:.2f}%.",
        f"{int((R['hhi_muni']['hhi'] > 2500).sum())} municipalidades superan 2 500.",
        "HHI alto con 2-3 proveedores puede ser estructural.",
    ], w=5.6)

    # 6. Benford
    s = _nueva(prs)
    _titulo(s, "Ley de Benford", "Solo cuando es estadisticamente aplicable")
    _imagen(s, "fig07_benford_primer_digito.png", 6.4, 1.5, 6.4, 5.0)
    _vinetas(s, [
        f"n = {fmt_int(b1['n'])}; rango dinamico suficiente.",
        f"MAD = {b1['mad']:.4f}; chi2 = {b1['chi2']:.1f}; p < 0,001.",
        f"No conformidad agregada. Digito {int(b1['digito_mas_desviado'])} excedido.",
        f"Solo {R['benford_aplicables']} de {len(R['benford_entidades'])} municipalidades cumplen n >= 100.",
        "Una desviacion no prueba manipulacion.",
    ], w=5.6)

    # 7. Red
    s = _nueva(prs)
    _titulo(s, "Red bipartita municipalidad-proveedor", "Topologia de la contratacion")
    _imagen(s, "fig13_red_bipartita.png", 6.4, 1.5, 6.2, 5.2)
    _vinetas(s, [
        f"{fmt_int(rg['nodos'])} nodos y {fmt_int(rg['aristas'])} aristas.",
        f"Densidad bipartita: {rg['densidad_bipartita']:.5f}.",
        f"Componentes: {rg['componentes_conexas']} (mayor: {rg['componente_mayor_pct']:.2f}%).",
        f"Modularidad: {rg['modularidad']:.3f} con {rg['comunidades']} comunidades.",
        f"{rg['pct_proveedores_compartidos']:.2f}% de proveedores atiende 2+ municipios.",
    ], w=5.6)

    # 8. Anomalias
    s = _nueva(prs)
    _titulo(s, "Patrones atipicos", "Indice compuesto 40/30/30")
    _imagen(s, "fig17_indice_atipicidad.png", 6.4, 1.5, 6.2, 5.2)
    _vinetas(s, [
        f"{rm['evaluados']} municipalidades evaluadas.",
        f"Isolation Forest: {rm['anomalias_if']} | LOF: {rm['anomalias_lof']}.",
        f"Consenso >= 2 metodos: {rm['anomalias_consenso_2_metodos']}.",
        f"Consenso 3 metodos: {rm['anomalias_consenso_3_metodos']}.",
        "Atipicidad estadistica != corrupcion.",
    ], w=5.6)

    # 9. Conclusiones
    s = _nueva(prs)
    _titulo(s, "Conclusiones", "Hallazgos principales")
    _vinetas(s, [
        "El mercado departamental no esta concentrado, pero hay bolsones locales de alta concentracion.",
        "La Ley de Benford no se cumple en el agregado, con aplicabilidad limitada por entidad.",
        "La red es fuertemente modular: la contratacion se organiza en subredes territoriales.",
        f"{rm['anomalias_consenso_2_metodos']} municipalidades requieren revision documentaria prioritaria.",
        "No se identifico evidencia de corrupcion o fraude: son senales estadisticas.",
    ])

    # 10. Limitaciones y recomendaciones
    s = _nueva(prs)
    _titulo(s, "Limitaciones y recomendaciones", "Como continuar la investigacion")
    _vinetas(s, [
        "Validar hallazgos con informacion del OCI y sanciones administrativas.",
        "Incorporar precios de referencia y contratos para analizar sobrevalorizacion.",
        "Someter la ruralidad a una clasificacion oficial del INEI.",
        "Ampliar a municipalidades provinciales y otros departamentos.",
        "Usar el sistema como priorizacion, no como dictamen.",
    ])

    # 11. Cierre
    s = _nueva(prs)
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = AZUL
    caja = s.shapes.add_textbox(Inches(1.0), Inches(2.6), Inches(11.3), Inches(2.4))
    tf = caja.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = "Gracias"
    r.font.size = Pt(54); r.font.bold = True; r.font.color.rgb = BLANCO
    p2 = tf.add_paragraph(); p2.alignment = PP_ALIGN.CENTER
    r2 = p2.add_run()
    r2.text = "Sistema NAHO | Datos abiertos OSCE/OECE - SEACE"
    r2.font.size = Pt(18); r2.font.color.rgb = BLANCO
    p3 = tf.add_paragraph(); p3.alignment = PP_ALIGN.CENTER
    r3 = p3.add_run()
    r3.text = "La atipicidad estadistica no constituye prueba de corrupcion ni de fraude."
    r3.font.size = Pt(13); r3.font.color.rgb = BLANCO

    prs.save(str(salida))
    return str(salida)
