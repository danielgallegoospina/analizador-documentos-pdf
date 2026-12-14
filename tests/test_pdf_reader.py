import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from analizador_pdf.pdf_reader import (render_pdf_page,get_pdf_page_count)

PDF_PATH = PROJECT_ROOT / "tests" / "documento_prueba.pdf"

class TestPdfReader(unittest.TestCase):

    def test_render_existing_page(self):
        image_data = render_pdf_page(PDF_PATH, 0)
        self.assertIsInstance(image_data, bytes)
        self.assertGreater(len(image_data), 0)
        self.assertTrue(image_data.startswith(b"\x89PNG\r\n\x1a\n"))

    def test_missing_pdf(self):
        with self.assertRaises(FileNotFoundError):
            render_pdf_page("tests/no_existe.pdf", 0)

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
        pdf_data = PDF_PATH.read_bytes()
        page_count = get_pdf_page_count(pdf_data)
        self.assertGreater(page_count, 0)

    def test_render_page_from_bytes(self):
        pdf_data = PDF_PATH.read_bytes()
        image_data = render_pdf_page(pdf_data, 0)
        self.assertIsInstance(image_data, bytes)
        self.assertGreater(len(image_data), 0)
        self.assertTrue(image_data.startswith(b"\x89PNG\r\n\x1a\n"))

if __name__ == "__main__":
    unittest.main()