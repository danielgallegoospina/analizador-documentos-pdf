
from pathlib import Path

import cv2
import numpy as np
from paddleocr import PaddleOCR


def create_ocr_engine(language: str = "es") -> PaddleOCR:
    """Inicializa y devuelve el motor OCR."""
    return PaddleOCR(lang=language)


def recognize_image(
    image_source: str | Path | bytes,
    ocr_engine: PaddleOCR
) -> list[dict]:
    """Reconoce todos los fragmentos de texto de una imagen de página."""

    if isinstance(image_source, bytes):
        image_array = np.frombuffer(image_source, dtype=np.uint8)
        image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)

        if image is None:
            raise ValueError("No se pudo decodificar la imagen.")

    else:
        image_path = Path(image_source)

        if not image_path.is_file():
            raise FileNotFoundError(
                f"No se encontró la imagen: {image_path}"
            )

        image = str(image_path)

    results = ocr_engine.predict(image)
    recognized_text = []

    for page_result in results:
        # Estas claves forman parte del contrato de salida de PaddleOCR.
        # Si falta alguna, el acceso directo debe producir KeyError.
        texts = page_result["rec_texts"]
        scores = page_result["rec_scores"]
        polygons = page_result["rec_polys"]

        for text, score, polygon in zip(
            texts,
            scores,
            polygons,
            strict=True
        ):
            recognized_text.append({
                "text": text,
                "confidence": float(score),
                "coordinates": np.asarray(polygon).tolist()
            })

    return recognized_text
