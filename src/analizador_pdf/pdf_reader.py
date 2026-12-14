from pathlib import Path
import pymupdf

def _open_pdf(pdf_source: str | Path | bytes):
    """Abre un PDF desde una ruta local o desde bytes en memoria."""
    if isinstance(pdf_source, bytes):
        return pymupdf.open(stream=pdf_source, filetype="pdf")
    pdf_path = Path(pdf_source)
    if not pdf_path.is_file():
        raise FileNotFoundError(f"No se encontró el PDF: {pdf_path}")
    return pymupdf.open(pdf_path)

def render_pdf_page(pdf_source: str | Path | bytes,page_number: int,scale: float = 2.0) -> bytes:
    """Convierte una página de un PDF en una imagen PNG."""
    if scale <= 0:
        raise ValueError("La escala debe ser mayor que cero.")
    with _open_pdf(pdf_source) as document:
        if page_number < 0 or page_number >= len(document):
            raise IndexError(f"La página {page_number} no existe en el documento.")
        page = document[page_number]
        pixmap = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale),alpha=False)
        return pixmap.tobytes("png")

def get_pdf_page_count(pdf_source: str | Path | bytes) -> int:
    """Devuelve la cantidad de páginas de un PDF."""
    with _open_pdf(pdf_source) as document:
        return len(document)