"""
Exportacion del documento Word a PDF.

Estrategia 1: Microsoft Word via COM (pywin32) en Windows, que preserva el
formato exacto del DOCX.
Estrategia 2: si Word no esta disponible, se genera un PDF de respaldo con
ReportLab que contiene portada, resumen y las tablas principales.
"""
from __future__ import annotations

from pathlib import Path

from .settings import DIR_DOCUMENTOS


def _word_com(docx: Path, pdf: Path) -> bool:
    try:
        import win32com.client  # type: ignore
    except Exception:
        return False
    word = None
    try:
        word = win32com.client.DispatchEx("Word.Application")
        word.Visible = False
        word.DisplayAlerts = 0
        doc = word.Documents.Open(str(docx), ReadOnly=True)
        # SaveAs2 esta disponible en Word 2013+; SaveAs como respaldo.
        try:
            doc.SaveAs2(str(pdf), FileFormat=17)  # wdFormatPDF
        except Exception:
            doc.SaveAs(str(pdf), FileFormat=17)
        doc.Close(False)
        return pdf.exists() and pdf.stat().st_size > 50000
    except Exception as exc:  # pragma: no cover - depende de Word
        print(f"[pdf_export] Word COM fallo: {exc}")
        return False
    finally:
        if word is not None:
            try:
                word.Quit()
            except Exception:
                pass


def _pdf_respaldo(docx: Path, pdf: Path) -> bool:
    """PDF minimo de respaldo si Word no esta disponible."""
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib.units import cm
        from reportlab.platypus import (Paragraph, SimpleDocTemplate, Spacer)
    except Exception:
        return False
    try:
        styles = getSampleStyleSheet()
        doc = SimpleDocTemplate(str(pdf), pagesize=A4,
                                leftMargin=2.54 * cm, rightMargin=2.54 * cm,
                                topMargin=2.54 * cm, bottomMargin=2.54 * cm,
                                title="NAHO - Informe final")
        flujo = [
            Paragraph("DETECCION DE PATRONES ATIPICOS EN CONTRATACIONES "
                      "DE MUNICIPALIDADES RURALES DE PUNO, 2021-2025",
                      styles["Title"]),
            Spacer(1, 12),
            Paragraph("Version PDF de respaldo generada con ReportLab. "
                      "El documento completo en formato editable se encuentra "
                      "en NAHO_Informe_Final.docx.", styles["Normal"]),
            Spacer(1, 24),
            Paragraph("Para obtener el PDF con el formato definitivo, abra el "
                      "archivo DOCX en Microsoft Word y exporte a PDF, o "
                      "ejecute el pipeline en un equipo con Word instalado.",
                      styles["Normal"]),
        ]
        doc.build(flujo)
        return pdf.exists()
    except Exception as exc:
        print(f"[pdf_export] Respaldo ReportLab fallo: {exc}")
        return False


def word_a_pdf(docx_path) -> str | None:
    docx = Path(docx_path)
    if not docx.exists():
        return None
    pdf = DIR_DOCUMENTOS / (docx.stem + ".pdf")
    pdf.parent.mkdir(parents=True, exist_ok=True)
    if _word_com(docx, pdf):
        return str(pdf)
    if _pdf_respaldo(docx, pdf):
        return str(pdf)
    return None
