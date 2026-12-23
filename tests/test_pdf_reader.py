import sys
import unittest
import struct
import cv2
import numpy as np
from pathlib import Path

import pymupdf

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from analizador_pdf.pdf_reader import (
    render_pdf_page,
    get_pdf_page_count,
    extract_pdf_text,
    PDFReader
)

PDF_PATH = PROJECT_ROOT / "tests" / "documento_prueba.pdf"

class TestPdfReader(unittest.TestCase):

    def create_test_pdf(self, page_count=2):
        """Crea un PDF temporal en memoria con varias páginas."""
        document = pymupdf.open()
        for _ in range(page_count):
            document.new_page()
        pdf_data = document.tobytes()
        document.close()
        return pdf_data

    def assert_fragment_matches_rendered_text(
        self,
        fragment,
        rendered_image
    ):
        """Comprueba que las coordenadas contienen píxeles del texto."""
        image_array = np.frombuffer(
            rendered_image,
            dtype=np.uint8
        )
        image = cv2.imdecode(
            image_array,
            cv2.IMREAD_GRAYSCALE
        )
        self.assertIsNotNone(image)
        coordinates = np.asarray(
            fragment["coordinates"],
            dtype=np.float32
        )
        x_min = max(0, int(np.floor(coordinates[:, 0].min())) - 3)
        y_min = max(0, int(np.floor(coordinates[:, 1].min())) - 3)
        x_max = min(
            image.shape[1],
            int(np.ceil(coordinates[:, 0].max())) + 3
        )
        y_max = min(
            image.shape[0],
            int(np.ceil(coordinates[:, 1].max())) + 3
        )
        region = image[y_min:y_max, x_min:x_max]
        self.assertGreater(
            region.size,
            0,
            "El rectángulo del fragmento está fuera de la imagen."
        )
        dark_pixels = np.count_nonzero(region < 200)
        self.assertGreater(
            dark_pixels,
            0,
            "Las coordenadas del fragmento no contienen texto visible."
        )

    def test_render_existing_page(self):
        image_data = render_pdf_page(PDF_PATH, 0)
        self.assertIsInstance(image_data, bytes)
        self.assertGreater(len(image_data), 0)
        self.assertTrue(image_data.startswith(b"\x89PNG\r\n\x1a\n"))

    def test_missing_pdf(self):
        missing_pdf = PROJECT_ROOT / "tests" / "inexistente.pdf"
        with self.assertRaises(FileNotFoundError):
            render_pdf_page(missing_pdf, 0)

    def test_invalid_page_number(self):
        with self.assertRaises(IndexError):
            render_pdf_page(PDF_PATH, 999)

    def test_negative_page_number(self):
        with self.assertRaises(IndexError):
            render_pdf_page(PDF_PATH, -1)

    def test_invalid_scale(self):
        with self.assertRaises(ValueError):
            render_pdf_page(PDF_PATH, 0, scale=0)

    def test_get_page_count_from_bytes(self):
        pdf_data = self.create_test_pdf(3)
        self.assertEqual(get_pdf_page_count(pdf_data), 3)

    def test_render_page_from_bytes(self):
        pdf_data = self.create_test_pdf(1)
        image_data = render_pdf_page(pdf_data, 0)
        self.assertIsInstance(image_data, bytes)
        self.assertTrue(image_data.startswith(b"\x89PNG\r\n\x1a\n"))

    def test_extract_text_from_pdf_bytes(self):
        pdf_data = self.create_test_pdf(1)
        extracted_text = extract_pdf_text(pdf_data, 0)
        self.assertIsInstance(extracted_text, str)

    def test_extract_text_from_empty_page(self):
        pdf_data = self.create_test_pdf(1)
        self.assertEqual(extract_pdf_text(pdf_data, 0), "")

    def test_extract_text_invalid_page_number(self):
        pdf_data = self.create_test_pdf(1)
        with self.assertRaises(IndexError):
            extract_pdf_text(pdf_data, 1)

    def test_reader_opens_pdf_and_gets_page_count(self):
        pdf_data = self.create_test_pdf(2)
        with PDFReader(pdf_data) as reader:
            self.assertEqual(reader.page_count, 2)

    def test_reader_renders_multiple_pages(self):
        pdf_data = self.create_test_pdf(2)
        with PDFReader(pdf_data) as reader:
            first_page = reader.render_page(0)
            second_page = reader.render_page(1)
        self.assertTrue(first_page.startswith(b"\x89PNG\r\n\x1a\n"))
        self.assertTrue(second_page.startswith(b"\x89PNG\r\n\x1a\n"))

    def test_reader_close_is_idempotent(self):
        pdf_data = self.create_test_pdf()
        reader = PDFReader(pdf_data)
        reader.close()
        reader.close()
        self.assertTrue(reader._document.is_closed)

    def test_reader_rejects_operations_after_close(self):
        pdf_data = self.create_test_pdf()
        reader = PDFReader(pdf_data)
        reader.close()
        with self.assertRaises(RuntimeError):
            reader.render_page(0)
        with self.assertRaises(RuntimeError):
            reader.extract_text(0)

    def test_context_manager_closes_document(self):
        pdf_data = self.create_test_pdf()
        with PDFReader(pdf_data) as reader:
            document = reader._document
            self.assertFalse(document.is_closed)
        self.assertTrue(document.is_closed)

    def test_context_manager_closes_document_after_exception(self):
        pdf_data = self.create_test_pdf()
        document = None
        with self.assertRaises(RuntimeError):
            with PDFReader(pdf_data) as reader:
                document = reader._document
                raise RuntimeError("Error de prueba")
        self.assertTrue(document.is_closed)

    def test_page_count_is_read_only(self):
        pdf_data = self.create_test_pdf(2)
        with PDFReader(pdf_data) as reader:
            with self.assertRaises(AttributeError):
                reader.page_count = 99
            self.assertEqual(reader.page_count, 2)

    def test_invalid_page_number_types_are_rejected(self):
        pdf_data = self.create_test_pdf(1)
        invalid_values = (True, False, 0.0, 1.0, "0", None)
        with PDFReader(pdf_data) as reader:
            for page_number in invalid_values:
                with self.subTest(page_number=page_number):
                    with self.assertRaises(TypeError):
                        reader.render_page(page_number)
                    with self.assertRaises(TypeError):
                        reader.extract_text(page_number)

    def test_invalid_scales_are_rejected(self):
        pdf_data = self.create_test_pdf(1)
        invalid_values = (
            0,
            -1,
            0.0,
            -0.5,
            float("inf"),
            float("-inf"),
            float("nan"),
            True,
            False,
            "2",
            None
        )
        with PDFReader(pdf_data) as reader:
            for scale in invalid_values:
                with self.subTest(scale=scale):
                    with self.assertRaises((TypeError, ValueError)):
                        reader.render_page(0, scale=scale)

    def test_finite_positive_scale_is_accepted(self):
        pdf_data = self.create_test_pdf(1)
        with PDFReader(pdf_data) as reader:
            image_data = reader.render_page(0, scale=1.0)
        self.assertTrue(image_data.startswith(b"\x89PNG\r\n\x1a\n"))

    def test_context_manager_rejects_reentry_after_close(self):
        pdf_data = self.create_test_pdf()
        reader = PDFReader(pdf_data)
        with reader:
            self.assertEqual(reader.page_count, 2)
        with self.assertRaises(RuntimeError):
            with reader:
                pass

    def test_invalid_pdf_bytes_raise_pymupdf_error(self):
        with self.assertRaises(pymupdf.FileDataError):
            PDFReader(b"esto no es un PDF")

    def test_extract_native_text_fragments(self):
        document = pymupdf.open()
        page = document.new_page()
        page.insert_text((72, 72), "Texto digital de prueba")
        pdf_data = document.tobytes()
        document.close()
        with PDFReader(pdf_data) as reader:
            fragments = reader.extract_text_fragments(0)
        self.assertEqual(len(fragments), 1)
        fragment = fragments[0]
        self.assertEqual(fragment["text"], "Texto digital de prueba")
        self.assertIsNone(fragment["confidence"])
        self.assertEqual(fragment["origin"], "native")
        self.assertEqual(fragment["coordinate_system"], "image_pixels")
        self.assertEqual(len(fragment["coordinates"]), 4)

    def test_extract_native_text_fragments_from_empty_page(self):
        pdf_data = self.create_test_pdf(1)
        with PDFReader(pdf_data) as reader:
            fragments = reader.extract_text_fragments(0)
        self.assertEqual(fragments, [])

    def test_extract_native_text_fragments_invalid_page(self):
        pdf_data = self.create_test_pdf(1)
        with PDFReader(pdf_data) as reader:
            with self.assertRaises(IndexError):
                reader.extract_text_fragments(1)

    def test_native_coordinates_respect_render_scale(self):
        document = pymupdf.open()
        page = document.new_page()
        page.insert_text((100, 100), "Texto de escala")
        pdf_data = document.tobytes()
        document.close()
        with PDFReader(pdf_data) as reader:
            fragments_1x = reader.extract_text_fragments(0, scale=1.0)
            fragments_2x = reader.extract_text_fragments(0, scale=2.0)
        self.assertEqual(len(fragments_1x), 1)
        self.assertEqual(len(fragments_2x), 1)
        coordinates_1x = fragments_1x[0]["coordinates"]
        coordinates_2x = fragments_2x[0]["coordinates"]
        for point_1x, point_2x in zip(
            coordinates_1x,
            coordinates_2x,
            strict=True
        ):
            for value_1x, value_2x in zip(
                point_1x,
                point_2x,
                strict=True
            ):
                self.assertAlmostEqual(
                    value_2x,
                    value_1x * 2,
                    delta=1.0
                )

    def test_native_coordinates_respect_page_rotation(self):
        document = pymupdf.open()
        page = document.new_page()
        page.insert_text((100, 100), "Texto en página rotada")
        page.set_rotation(90)
        pdf_data = document.tobytes()
        document.close()
        with PDFReader(pdf_data) as reader:
            fragments = reader.extract_text_fragments(0, scale=2.0)
            rendered_image = reader.render_page(0, scale=2.0)
        image_width, image_height = struct.unpack(
            ">II", rendered_image[16:24]
        )
        self.assertEqual(len(fragments), 1)
        coordinates = fragments[0]["coordinates"]
        for x, y in coordinates:
            self.assertGreaterEqual(x, 0)
            self.assertGreaterEqual(y, 0)
            self.assertLessEqual(x, image_width)
            self.assertLessEqual(y, image_height)

    def test_native_fragments_use_image_pixel_coordinate_system(self):
        document = pymupdf.open()
        page = document.new_page()
        page.insert_text((72, 72), "Sistema de coordenadas")
        pdf_data = document.tobytes()
        document.close()
        with PDFReader(pdf_data) as reader:
            fragments = reader.extract_text_fragments(0)
        self.assertEqual(
            fragments[0]["coordinate_system"],
            "image_pixels"
        )

    def test_native_fragments_reject_invalid_scale(self):
        pdf_data = self.create_test_pdf(1)
        with PDFReader(pdf_data) as reader:
            with self.assertRaises(ValueError):
                reader.extract_text_fragments(0, scale=0)
            with self.assertRaises(ValueError):
                reader.extract_text_fragments(0, scale=-1)

    def test_native_coordinates_respect_cropbox(self):
        document = pymupdf.open()
        page = document.new_page()
        page.insert_text(
            (100, 100),
            "Texto dentro del CropBox"
        )
        page.set_cropbox(
            pymupdf.Rect(50, 50, 550, 750)
        )
        pdf_data = document.tobytes()
        document.close()
        with PDFReader(pdf_data) as reader:
            fragments = reader.extract_text_fragments(
                0,
                scale=2.0
            )
            rendered_image = reader.render_page(
                0,
                scale=2.0
            )
        self.assertEqual(len(fragments), 1)
        self.assert_fragment_matches_rendered_text(
            fragments[0],
            rendered_image
        )

    def test_native_coordinates_respect_cropbox_and_rotation(self):
        document = pymupdf.open()
        page = document.new_page()
        page.insert_text(
            (100, 100),
            "Texto dentro del CropBox rotado"
        )
        page.set_cropbox(
            pymupdf.Rect(50, 50, 550, 750)
        )
        page.set_rotation(90)
        pdf_data = document.tobytes()
        document.close()
        with PDFReader(pdf_data) as reader:
            fragments = reader.extract_text_fragments(
                0,
                scale=2.0
            )
            rendered_image = reader.render_page(
                0,
                scale=2.0
            )
        self.assertEqual(len(fragments), 1)
        self.assert_fragment_matches_rendered_text(
            fragments[0],
            rendered_image
        )

if __name__ == "__main__":
    unittest.main()