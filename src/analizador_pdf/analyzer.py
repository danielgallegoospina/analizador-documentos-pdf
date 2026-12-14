from pathlib import Path
from paddleocr import PaddleOCR
from analizador_pdf.pdf_reader import (
    get_pdf_page_count,
    render_pdf_page)
from analizador_pdf.ocr import recognize_image

def analyze_pdf(
    pdf_source: str | Path | bytes,
    ocr_engine: PaddleOCR,
    scale: float = 2.0,
    source_name: str | None = None) -> dict:
    """Procesa un PDF local o en memoria y devuelve resultados e incidencias."""
    if isinstance(pdf_source, bytes):
        source_label = source_name or "PDF en memoria"
    else:
        source_label = str(pdf_source)
    page_count = get_pdf_page_count(pdf_source)
    report = {"results": [],"issues": []}
    for page_index in range(page_count):
        page_number = page_index + 1
        stage = "render"
        try:
            image_data = render_pdf_page(pdf_source,page_index,scale)
            stage = "ocr"
            page_results = recognize_image(image_data, ocr_engine)
            if not page_results or not any(result["text"].strip()for result in page_results):
                report["issues"].append({
                    "severity": "warning",
                    "source_pdf": source_label,
                    "page_number": page_number,
                    "stage": "ocr",
                    "error_type": "NoTextRecognized",
                    "message": "No se reconoció texto en esta página."})
            for result in page_results:
                report["results"].append({
                    "source_pdf": source_label,
                    "page_number": page_number,
                    "text": result["text"],
                    "confidence": result["confidence"],
                    "coordinates": result["coordinates"]})
        except Exception as error:
            report["issues"].append({
                "severity": "error",
                "source_pdf": source_label,
                "page_number": page_number,
                "stage": stage,
                "error_type": type(error).__name__,
                "message": str(error)})
    return report