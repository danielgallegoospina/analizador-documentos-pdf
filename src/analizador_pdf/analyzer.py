from pathlib import Path
from paddleocr import PaddleOCR
from analizador_pdf.pdf_reader import PDFReader
from analizador_pdf.ocr import recognize_image
from analizador_pdf.extractor import _get_bounding_box

def _normalize_fragment(
    fragment: dict,
    source_pdf: str,
    page_number: int,
    origin: str
) -> dict:
    """Añade los metadatos comunes a un fragmento."""
    return {
        "source_pdf": source_pdf,
        "page_number": page_number,
        "text": fragment["text"],
        "confidence": fragment.get("confidence"),
        "coordinates": fragment["coordinates"],
        "origin": origin
    }

def _overlaps_native_fragment(
    ocr_fragment: dict,
    native_fragments: list[dict],
    minimum_overlap: float = 0.5
) -> bool:
    """Comprueba si el OCR duplica texto nativo por contenido y posición."""
    def normalize_text(text: str) -> str:
        return " ".join(text.casefold().split())
    ocr_text = normalize_text(ocr_fragment["text"])
    if not ocr_text or not native_fragments:
        return False
    ocr_box = _get_bounding_box(ocr_fragment["coordinates"])
    ocr_width = ocr_box["x_max"] - ocr_box["x_min"]
    ocr_area = ocr_width * ocr_box["height"]
    if ocr_area <= 0:
        return False
    for native_fragment in native_fragments:
        # Una coincidencia espacial no basta para descartar texto.
        if normalize_text(native_fragment["text"]) != ocr_text:
            continue
        native_box = _get_bounding_box(
            native_fragment["coordinates"]
        )
        native_width = native_box["x_max"] - native_box["x_min"]
        native_area = native_width * native_box["height"]
        if native_area <= 0:
            continue
        intersection_width = max(
            0,
            min(ocr_box["x_max"], native_box["x_max"])
            - max(ocr_box["x_min"], native_box["x_min"])
        )
        intersection_height = max(
            0,
            min(ocr_box["y_max"], native_box["y_max"])
            - max(ocr_box["y_min"], native_box["y_min"])
        )
        intersection_area = intersection_width * intersection_height
        overlap_ratio = intersection_area / min(ocr_area, native_area)
        if overlap_ratio >= minimum_overlap:
            return True
    return False

def analyze_pdf(
    pdf_source: str | Path | bytes,
    ocr_engine: PaddleOCR,
    scale: float = 2.0,
    source_name: str | None = None
) -> dict:
    """Extrae texto nativo y ejecuta OCR cuando es necesario."""
    if isinstance(pdf_source, bytes):
        source_label = source_name or "PDF en memoria"
    else:
        source_label = str(pdf_source)
    report = {
        "results": [],
        "issues": []
    }
    with PDFReader(pdf_source) as reader:
        for page_index in range(reader.page_count):
            page_number = page_index + 1
            native_fragments = []
            try:
                native_results = reader.extract_text_fragments(
                    page_index,
                    scale
                )
                native_fragments = [
                    _normalize_fragment(
                        fragment,
                        source_label,
                        page_number,
                        "native"
                    )
                    for fragment in native_results
                    if fragment["text"].strip()
                ]
                has_images = reader.page_has_images(page_index)
                # Una página digital sin imágenes no necesita OCR.
                if native_fragments and not has_images:
                    report["results"].extend(native_fragments)
                    continue
            except Exception as error:
                report["issues"].append({
                    "severity": "error",
                    "source_pdf": source_label,
                    "page_number": page_number,
                    "stage": "native_extraction",
                    "error_type": type(error).__name__,
                    "message": str(error)
                })
                # No podemos confiar en una extracción nativa fallida.
                native_fragments = []
            stage = "render"
            try:
                image_data = reader.render_page(
                    page_index,
                    scale
                )
                stage = "ocr"
                page_results = recognize_image(
                    image_data,
                    ocr_engine
                )
                stage = "merge"
                ocr_fragments = [
                    _normalize_fragment(
                        fragment,
                        source_label,
                        page_number,
                        "ocr"
                    )
                    for fragment in page_results
                    if fragment["text"].strip()
                ]
                # Conservamos el texto nativo y añadimos solamente
                # los fragmentos OCR que no parecen duplicarlo.
                new_ocr_fragments = [
                    fragment
                    for fragment in ocr_fragments
                    if not _overlaps_native_fragment(
                        fragment,
                        native_fragments
                    )
                ]
                report["results"].extend(native_fragments)
                report["results"].extend(new_ocr_fragments)
                if not native_fragments and not ocr_fragments:
                    report["issues"].append({
                        "severity": "warning",
                        "source_pdf": source_label,
                        "page_number": page_number,
                        "stage": "ocr",
                        "error_type": "NoTextRecognized",
                        "message": "No se reconoció texto en esta página."
                    })
            except Exception as error:
                # Si falla OCR en una página mixta, no perdemos
                # los fragmentos nativos que sí se extrajeron.
                report["results"].extend(native_fragments)
                report["issues"].append({
                    "severity": "error",
                    "source_pdf": source_label,
                    "page_number": page_number,
                    "stage": stage,
                    "error_type": type(error).__name__,
                    "message": str(error)
                })
    return report