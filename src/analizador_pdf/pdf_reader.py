import math
from numbers import Integral, Real
from pathlib import Path

import pymupdf

class PDFReader:
    """Mantiene un PDF abierto y permite acceder a sus páginas."""

    def __init__(self, pdf_source: str | Path | bytes):
        if isinstance(pdf_source, bytes):
            self._document = pymupdf.open(
                stream=pdf_source,
                filetype="pdf"
            )
        else:
            pdf_path = Path(pdf_source)
            if not pdf_path.is_file():
                raise FileNotFoundError(
                    f"No se encontró el PDF: {pdf_path}"
                )
            self._document = pymupdf.open(pdf_path)
        self._page_count = len(self._document)
        self._closed = False

    @property
    def page_count(self) -> int:
        """Cantidad de páginas del documento (solo lectura)."""
        return self._page_count

    def __enter__(self):
        if self._closed:
            raise RuntimeError(
                "No se puede volver a abrir un PDFReader cerrado."
            )
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()

    def close(self):
        """Cierra el documento si todavía está abierto."""
        if not self._closed:
            self._document.close()
            self._closed = True

    def _validate_page(self, page_number: int):
        if self._closed:
            raise RuntimeError("El documento ya está cerrado.")
        if (
            isinstance(page_number, bool)
            or not isinstance(page_number, Integral)
        ):
            raise TypeError(
                "El número de página debe ser un entero."
            )
        page_number = int(page_number)
        if page_number < 0 or page_number >= self.page_count:
            raise IndexError(
                f"La página {page_number} no existe en el documento."
            )
        return page_number

    @staticmethod
    def _validate_scale(scale: float) -> float:
        if isinstance(scale, bool) or not isinstance(scale, Real):
            raise TypeError(
                "La escala debe ser un número real."
            )
        try:
            normalized_scale = float(scale)
        except (OverflowError, ValueError):
            raise ValueError(
                "La escala debe ser un número finito mayor que cero."
            ) from None
        if not math.isfinite(normalized_scale) or normalized_scale <= 0:
            raise ValueError(
                "La escala debe ser un número finito mayor que cero."
            )
        return normalized_scale

    def render_page(
        self,
        page_number: int,
        scale: float = 2.0
    ) -> bytes:
        """Renderiza una página y devuelve sus bytes PNG."""
        scale = self._validate_scale(scale)
        page_number = self._validate_page(page_number)
        page = self._document[page_number]
        pixmap = page.get_pixmap(
            matrix=pymupdf.Matrix(scale, scale),
            alpha=False
        )
        return pixmap.tobytes("png")

    def extract_text(self, page_number: int) -> str:
        """Extrae el texto digital de una página."""
        page_number = self._validate_page(page_number)
        page = self._document[page_number]
        return page.get_text("text")

    def extract_text_fragments(
        self,
        page_number: int,
        scale: float = 2.0
    ) -> list[dict]:
        """Extrae texto digital con coordenadas de la imagen renderizada."""
        scale = self._validate_scale(scale)
        page_number = self._validate_page(page_number)
        page = self._document[page_number]
        page_data = page.get_text("dict")
        # La misma matriz utilizada por render_page().
        render_matrix = pymupdf.Matrix(scale, scale)
        # El rectángulo transformado determina el origen de la imagen.
        render_bounds = (page.rect * render_matrix).irect
        rotation_matrix = page.rotation_matrix
        fragments = []
        for block in page_data["blocks"]:
            if block.get("type") != 0:
                continue
            for line in block["lines"]:
                for span in line["spans"]:
                    text = span["text"]
                    if not text.strip():
                        continue
                    x_min, y_min, x_max, y_max = span["bbox"]
                    # Transformamos las cuatro esquinas para conservar
                    # correctamente la geometría incluso con rotación.
                    corners = [
                        (x_min, y_min),
                        (x_max, y_min),
                        (x_max, y_max),
                        (x_min, y_max),
                    ]
                    coordinates = []
                    for x, y in corners:
                        point = (
                            pymupdf.Point(x, y)
                            * rotation_matrix
                            * render_matrix
                        )
                        coordinates.append([
                            point.x - render_bounds.x0,
                            point.y - render_bounds.y0,
                        ])
                    fragments.append({
                        "text": text,
                        "confidence": None,
                        "coordinates": coordinates,
                        "origin": "native",
                        "coordinate_system": "image_pixels",
                    })
        return fragments

    def page_has_images(self, page_number: int) -> bool:
        """Indica si la página contiene bloques de imagen."""
        page_number = self._validate_page(page_number)
        page = self._document[page_number]
        return any(
            block.get("type") == 1
            for block in page.get_text("dict")["blocks"]
        )

# Interfaces de compatibilidad con el código existente.

def render_pdf_page(
    pdf_source: str | Path | bytes,
    page_number: int,
    scale: float = 2.0
) -> bytes:
    with PDFReader(pdf_source) as reader:
        return reader.render_page(page_number, scale)


def get_pdf_page_count(
    pdf_source: str | Path | bytes
) -> int:
    with PDFReader(pdf_source) as reader:
        return reader.page_count


def extract_pdf_text(
    pdf_source: str | Path | bytes,
    page_number: int
) -> str:
    with PDFReader(pdf_source) as reader:
        return reader.extract_text(page_number)
