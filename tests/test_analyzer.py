import sys
import unittest
from pathlib import Path
from unittest.mock import call, patch
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))
from analizador_pdf.analyzer import (
    analyze_pdf,
    _overlaps_native_fragment,
)

class TestAnalyzer(unittest.TestCase):

    def setUp(self):
        self.pdf_path = PROJECT_ROOT / "tests" / "documento_prueba.pdf"
        self.ocr_engine = object()

    def configure_reader(self, mock_reader_class, page_count):
        reader = mock_reader_class.return_value.__enter__.return_value
        reader.page_count = page_count
        return reader

    def test_analyze_multiple_pages(self):
        with (
            patch("analizador_pdf.analyzer.PDFReader") as mock_reader_class,
            patch("analizador_pdf.analyzer.recognize_image") as mock_recognize
        ):
            reader = self.configure_reader(mock_reader_class, 2)
            reader.render_page.side_effect = [
                b"page_1_image",
                b"page_2_image"
            ]
            mock_recognize.side_effect = [
                [{
                    "text": "Texto de la página uno",
                    "confidence": 0.99,
                    "coordinates": [[0, 0], [100, 0], [100, 20], [0, 20]]
                }],
                [{
                    "text": "Texto de la página dos",
                    "confidence": 0.98,
                    "coordinates": [[0, 0], [120, 0], [120, 20], [0, 20]]
                }]
            ]
            report = analyze_pdf(self.pdf_path, self.ocr_engine)
        self.assertEqual(len(report["results"]), 2)
        self.assertEqual(report["issues"], [])
        self.assertEqual(report["results"][0]["page_number"], 1)
        self.assertEqual(
            report["results"][0]["text"],
            "Texto de la página uno"
        )
        self.assertEqual(report["results"][1]["page_number"], 2)
        self.assertEqual(
            report["results"][1]["text"],
            "Texto de la página dos"
        )
        for result in report["results"]:
            self.assertEqual(result["source_pdf"], str(self.pdf_path))
            self.assertIn("confidence", result)
            self.assertIn("coordinates", result)
        mock_reader_class.assert_called_once_with(self.pdf_path)
        reader.render_page.assert_has_calls([
            call(0, 2.0),
            call(1, 2.0)
        ])
        self.assertEqual(reader.render_page.call_count, 2)
        mock_recognize.assert_has_calls([
            call(b"page_1_image", self.ocr_engine),
            call(b"page_2_image", self.ocr_engine)
        ])
        mock_reader_class.return_value.__exit__.assert_called_once()

    def test_missing_pdf(self):
        with patch(
            "analizador_pdf.analyzer.PDFReader",
            side_effect=FileNotFoundError
        ):
            with self.assertRaises(FileNotFoundError):
                analyze_pdf(
                    PROJECT_ROOT / "tests" / "inexistente.pdf",
                    self.ocr_engine
                )
    def test_render_error_does_not_stop_processing(self):
        with (
            patch("analizador_pdf.analyzer.PDFReader") as mock_reader_class,
            patch("analizador_pdf.analyzer.recognize_image") as mock_recognize
        ):
            reader = self.configure_reader(mock_reader_class, 2)
            reader.render_page.side_effect = [
                RuntimeError("Fallo de renderizado"),
                b"page_2_image"
            ]
            mock_recognize.return_value = [{
                "text": "Texto de la página dos",
                "confidence": 0.98,
                "coordinates": [[0, 0], [120, 0], [120, 20], [0, 20]]
            }]
            report = analyze_pdf(self.pdf_path, self.ocr_engine)
        self.assertEqual(len(report["results"]), 1)
        self.assertEqual(
            report["results"][0]["text"],
            "Texto de la página dos"
        )
        self.assertEqual(len(report["issues"]), 1)
        issue = report["issues"][0]
        self.assertEqual(issue["severity"], "error")
        self.assertEqual(issue["page_number"], 1)
        self.assertEqual(issue["stage"], "render")
        self.assertEqual(issue["error_type"], "RuntimeError")
        self.assertEqual(issue["message"], "Fallo de renderizado")
        self.assertEqual(issue["source_pdf"], str(self.pdf_path))
        mock_recognize.assert_called_once_with(
            b"page_2_image",
            self.ocr_engine
        )

    def test_ocr_error_does_not_stop_processing(self):
        with (
            patch("analizador_pdf.analyzer.PDFReader") as mock_reader_class,
            patch("analizador_pdf.analyzer.recognize_image") as mock_recognize
        ):
            reader = self.configure_reader(mock_reader_class, 2)
            reader.render_page.side_effect = [
                b"page_1_image",
                b"page_2_image"
            ]
            mock_recognize.side_effect = [
                RuntimeError("Fallo durante OCR"),
                [{
                    "text": "Texto de la página dos",
                    "confidence": 0.98,
                    "coordinates": [[0, 0], [120, 0], [120, 20], [0, 20]]
                }]
            ]
            report = analyze_pdf(self.pdf_path, self.ocr_engine)
        self.assertEqual(len(report["results"]), 1)
        self.assertEqual(
            report["results"][0]["text"],
            "Texto de la página dos"
        )
        self.assertEqual(len(report["issues"]), 1)
        issue = report["issues"][0]
        self.assertEqual(issue["severity"], "error")
        self.assertEqual(issue["page_number"], 1)
        self.assertEqual(issue["stage"], "ocr")
        self.assertEqual(issue["error_type"], "RuntimeError")
        self.assertEqual(issue["message"], "Fallo durante OCR")

    def test_empty_ocr_results_generate_warning(self):
        with (
            patch("analizador_pdf.analyzer.PDFReader") as mock_reader_class,
            patch("analizador_pdf.analyzer.recognize_image") as mock_recognize
        ):
            reader = self.configure_reader(mock_reader_class, 1)
            reader.render_page.return_value = b"page_1_image"
            mock_recognize.return_value = []
            report = analyze_pdf(self.pdf_path, self.ocr_engine)
        self.assertEqual(report["results"], [])
        self.assertEqual(len(report["issues"]), 1)
        issue = report["issues"][0]
        self.assertEqual(issue["severity"], "warning")
        self.assertEqual(issue["page_number"], 1)
        self.assertEqual(issue["stage"], "ocr")
        self.assertEqual(issue["error_type"], "NoTextRecognized")
        self.assertEqual(
            issue["message"],
            "No se reconoció texto en esta página."
        )

    def test_analyze_pdf_from_bytes(self):
        pdf_data = self.pdf_path.read_bytes()
        source_name = "documento_drive.pdf"
        with (
            patch("analizador_pdf.analyzer.PDFReader") as mock_reader_class,
            patch("analizador_pdf.analyzer.recognize_image") as mock_recognize
        ):
            reader = self.configure_reader(mock_reader_class, 1)
            reader.render_page.return_value = b"page_image"
            mock_recognize.return_value = [{
                "text": "Matrícula inmobiliaria 123-456",
                "confidence": 0.99,
                "coordinates": [[0, 0], [100, 0], [100, 20], [0, 20]]
            }]
            report = analyze_pdf(
                pdf_data,
                self.ocr_engine,
                source_name=source_name
            )
        self.assertEqual(len(report["results"]), 1)
        self.assertEqual(report["issues"], [])
        result = report["results"][0]
        self.assertEqual(result["source_pdf"], source_name)
        self.assertEqual(result["page_number"], 1)
        self.assertEqual(
            result["text"],
            "Matrícula inmobiliaria 123-456"
        )
        mock_reader_class.assert_called_once_with(pdf_data)
        reader.render_page.assert_called_once_with(0, 2.0)

    def test_digital_page_skips_ocr(self):
        native_fragment = {
            "text": "Texto digital",
            "confidence": None,
            "coordinates": [
                [10, 10], [150, 10],
                [150, 30], [10, 30]
            ]
        }
        with (
            patch("analizador_pdf.analyzer.PDFReader") as mock_reader_class,
            patch("analizador_pdf.analyzer.recognize_image") as mock_recognize
        ):
            reader = self.configure_reader(mock_reader_class, 1)
            reader.extract_text_fragments.return_value = [
                native_fragment
            ]
            reader.page_has_images.return_value = False
            report = analyze_pdf(
                self.pdf_path,
                self.ocr_engine
            )
        self.assertEqual(len(report["results"]), 1)
        self.assertEqual(report["issues"], [])
        result = report["results"][0]
        self.assertEqual(result["text"], "Texto digital")
        self.assertEqual(result["origin"], "native")
        self.assertEqual(result["page_number"], 1)
        reader.render_page.assert_not_called()
        mock_recognize.assert_not_called()

    def test_mixed_page_combines_native_and_ocr(self):
        native_fragment = {
            "text": "Texto digital",
            "confidence": None,
            "coordinates": [
                [10, 10], [150, 10],
                [150, 30], [10, 30]
            ]
        }
        duplicated_ocr_fragment = {
            "text": "Texto digital",
            "confidence": 0.99,
            "coordinates": [
                [11, 11], [149, 11],
                [149, 29], [11, 29]
            ]
        }
        scanned_fragment = {
            "text": "Texto escaneado",
            "confidence": 0.95,
            "coordinates": [
                [10, 100], [150, 100],
                [150, 120], [10, 120]
            ]
        }
        with (
            patch("analizador_pdf.analyzer.PDFReader") as mock_reader_class,
            patch("analizador_pdf.analyzer.recognize_image") as mock_recognize
        ):
            reader = self.configure_reader(mock_reader_class, 1)
            reader.extract_text_fragments.return_value = [
                native_fragment
            ]
            reader.page_has_images.return_value = True
            reader.render_page.return_value = b"page_image"
            mock_recognize.return_value = [
                duplicated_ocr_fragment,
                scanned_fragment
            ]
            report = analyze_pdf(
                self.pdf_path,
                self.ocr_engine
            )
        self.assertEqual(len(report["results"]), 2)
        self.assertEqual(report["issues"], [])
        self.assertEqual(
            [item["text"] for item in report["results"]],
            ["Texto digital", "Texto escaneado"]
        )
        self.assertEqual(
            [item["origin"] for item in report["results"]],
            ["native", "ocr"]
        )

    def test_ocr_error_preserves_native_fragments(self):
        native_fragment = {
            "text": "Texto digital",
            "confidence": None,
            "coordinates": [
                [10, 10], [150, 10],
                [150, 30], [10, 30]
            ]
        }
        with (
            patch("analizador_pdf.analyzer.PDFReader") as mock_reader_class,
            patch("analizador_pdf.analyzer.recognize_image") as mock_recognize
        ):
            reader = self.configure_reader(mock_reader_class, 1)
            reader.extract_text_fragments.return_value = [
                native_fragment
            ]
            reader.page_has_images.return_value = True
            reader.render_page.return_value = b"page_image"
            mock_recognize.side_effect = RuntimeError(
                "Fallo durante OCR"
            )
            report = analyze_pdf(
                self.pdf_path,
                self.ocr_engine
            )
        self.assertEqual(len(report["results"]), 1)
        self.assertEqual(
            report["results"][0]["text"],
            "Texto digital"
        )
        self.assertEqual(len(report["issues"]), 1)
        self.assertEqual(report["issues"][0]["stage"], "ocr")
        self.assertEqual(
            report["issues"][0]["error_type"],
            "RuntimeError"
        )

class TestNativeOcrDeduplication(unittest.TestCase):

    def make_fragment(self, text, x=0, y=0, width=100, height=20):
        return {
            "text": text,
            "coordinates": [
                [x, y],
                [x + width, y],
                [x + width, y + height],
                [x, y + height],
            ],
        }

    def test_same_text_and_position_is_duplicate(self):
        native = self.make_fragment("020-210868")
        ocr = self.make_fragment("020-210868")
        self.assertTrue(
            _overlaps_native_fragment(ocr, [native])
        )

    def test_different_text_is_not_duplicate(self):
        native = self.make_fragment("020-210868")
        ocr = self.make_fragment("020-210869")
        self.assertFalse(
            _overlaps_native_fragment(ocr, [native])
        )

    def test_normalizes_case_and_whitespace(self):
        native = self.make_fragment("Matrícula inmobiliaria")
        ocr = self.make_fragment("  MATRÍCULA   INMOBILIARIA ")
        self.assertTrue(
            _overlaps_native_fragment(ocr, [native])
        )

    def test_same_text_at_different_position_is_not_duplicate(self):
        native = self.make_fragment("020-210868")
        ocr = self.make_fragment("020-210868", x=150)
        self.assertFalse(
            _overlaps_native_fragment(ocr, [native])
        )

    def test_overlap_at_threshold_is_duplicate(self):
        native = self.make_fragment("020-210868")
        ocr = self.make_fragment("020-210868", x=50)
        self.assertTrue(
            _overlaps_native_fragment(ocr, [native])
        )

    def test_overlap_below_threshold_is_not_duplicate(self):
        native = self.make_fragment("020-210868")
        ocr = self.make_fragment("020-210868", x=60)
        self.assertFalse(
            _overlaps_native_fragment(ocr, [native])
        )

    def test_zero_area_ocr_is_not_duplicate(self):
        native = self.make_fragment("020-210868")
        ocr = self.make_fragment("020-210868", width=0)
        self.assertFalse(
            _overlaps_native_fragment(ocr, [native])
        )

    def test_zero_area_native_is_not_duplicate(self):
        native = self.make_fragment("020-210868", height=0)
        ocr = self.make_fragment("020-210868")
        self.assertFalse(
            _overlaps_native_fragment(ocr, [native])
        )

    def test_empty_native_fragments(self):
        ocr = self.make_fragment("020-210868")
        self.assertFalse(
            _overlaps_native_fragment(ocr, [])
        )

    def test_checks_all_native_fragments(self):
        native = [
            self.make_fragment("020-210869"),
            self.make_fragment("020-210868"),
        ]
        ocr = self.make_fragment("020-210868")
        self.assertTrue(
            _overlaps_native_fragment(ocr, native)
        )

if __name__ == "__main__":
    unittest.main()