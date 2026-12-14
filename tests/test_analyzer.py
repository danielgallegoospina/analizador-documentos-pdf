import sys
import unittest
from pathlib import Path
from unittest.mock import call, patch

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from analizador_pdf.analyzer import analyze_pdf

class TestAnalyzer(unittest.TestCase):

    def setUp(self):
        self.pdf_path = PROJECT_ROOT / "tests" / "documento_prueba.pdf"
        self.ocr_engine = object()

    def test_analyze_multiple_pages(self):
        with (
            patch("analizador_pdf.analyzer.get_pdf_page_count") as mock_page_count,
            patch("analizador_pdf.analyzer.render_pdf_page") as mock_render,
            patch("analizador_pdf.analyzer.recognize_image") as mock_recognize):
            mock_page_count.return_value = 2
            mock_render.side_effect = [
                b"page_1_image",
                b"page_2_image"]
            mock_recognize.side_effect = [
                [{
                    "text": "Texto de la página uno",
                    "confidence": 0.99,
                    "coordinates": [[0, 0], [100, 0], [100, 20], [0, 20]]}],
                [{
                    "text": "Texto de la página dos",
                    "confidence": 0.98,
                    "coordinates": [[0, 0], [120, 0], [120, 20], [0, 20]]}]]
            report = analyze_pdf(self.pdf_path, self.ocr_engine)
        self.assertEqual(len(report["results"]), 2)
        self.assertEqual(report["issues"], [])
        self.assertEqual(report["results"][0]["page_number"], 1)
        self.assertEqual(report["results"][0]["text"],"Texto de la página uno")
        self.assertEqual(report["results"][1]["page_number"], 2)
        self.assertEqual(report["results"][1]["text"],"Texto de la página dos")
        for result in report["results"]:
            self.assertEqual(result["source_pdf"], str(self.pdf_path))
            self.assertIn("confidence", result)
            self.assertIn("coordinates", result)
        mock_page_count.assert_called_once_with(self.pdf_path)
        self.assertEqual(mock_render.call_args_list,[call(self.pdf_path, 0, 2.0),call(self.pdf_path, 1, 2.0)])
        self.assertEqual(
            mock_recognize.call_args_list,
            [call(b"page_1_image", self.ocr_engine),call(b"page_2_image", self.ocr_engine)])

    def test_missing_pdf(self):
        with patch("analizador_pdf.analyzer.get_pdf_page_count",side_effect=FileNotFoundError):
            with self.assertRaises(FileNotFoundError):
                analyze_pdf(PROJECT_ROOT / "tests" / "inexistente.pdf",self.ocr_engine)

    def test_render_error_does_not_stop_processing(self):
        with (
            patch("analizador_pdf.analyzer.get_pdf_page_count") as mock_page_count,
            patch("analizador_pdf.analyzer.render_pdf_page") as mock_render,
            patch("analizador_pdf.analyzer.recognize_image") as mock_recognize):
            mock_page_count.return_value = 2
            mock_render.side_effect = [RuntimeError("Fallo de renderizado"),b"page_2_image"]
            mock_recognize.return_value = [{
                "text": "Texto de la página dos",
                "confidence": 0.98,
                "coordinates": [[0, 0], [120, 0], [120, 20], [0, 20]]}]
            report = analyze_pdf(self.pdf_path, self.ocr_engine)
        self.assertEqual(len(report["results"]), 1)
        self.assertEqual(report["results"][0]["text"],"Texto de la página dos")
        self.assertEqual(len(report["issues"]), 1)
        issue = report["issues"][0]
        self.assertEqual(issue["severity"], "error")
        self.assertEqual(issue["page_number"], 1)
        self.assertEqual(issue["stage"], "render")
        self.assertEqual(issue["error_type"], "RuntimeError")
        self.assertEqual(issue["message"], "Fallo de renderizado")
        self.assertEqual(issue["source_pdf"], str(self.pdf_path))
        mock_recognize.assert_called_once_with(b"page_2_image",self.ocr_engine)

    def test_ocr_error_does_not_stop_processing(self):
        with (
            patch("analizador_pdf.analyzer.get_pdf_page_count") as mock_page_count,
            patch("analizador_pdf.analyzer.render_pdf_page") as mock_render,
            patch("analizador_pdf.analyzer.recognize_image") as mock_recognize):
            mock_page_count.return_value = 2
            mock_render.side_effect = [b"page_1_image",b"page_2_image"]
            mock_recognize.side_effect = [RuntimeError("Fallo durante OCR"),
                [{
                    "text": "Texto de la página dos",
                    "confidence": 0.98,
                    "coordinates": [[0, 0], [120, 0], [120, 20], [0, 20]]}]]
            report = analyze_pdf(self.pdf_path, self.ocr_engine)
        self.assertEqual(len(report["results"]), 1)
        self.assertEqual(report["results"][0]["text"],"Texto de la página dos")
        self.assertEqual(len(report["issues"]), 1)
        issue = report["issues"][0]
        self.assertEqual(issue["severity"], "error")
        self.assertEqual(issue["page_number"], 1)
        self.assertEqual(issue["stage"], "ocr")
        self.assertEqual(issue["error_type"], "RuntimeError")
        self.assertEqual(issue["message"], "Fallo durante OCR")

    def test_empty_ocr_results_generate_warning(self):
        with (
            patch("analizador_pdf.analyzer.get_pdf_page_count") as mock_page_count,
            patch("analizador_pdf.analyzer.render_pdf_page") as mock_render,
            patch("analizador_pdf.analyzer.recognize_image") as mock_recognize):
            mock_page_count.return_value = 1
            mock_render.return_value = b"page_1_image"
            mock_recognize.return_value = []
            report = analyze_pdf(self.pdf_path, self.ocr_engine)
        self.assertEqual(report["results"], [])
        self.assertEqual(len(report["issues"]), 1)
        issue = report["issues"][0]
        self.assertEqual(issue["severity"], "warning")
        self.assertEqual(issue["page_number"], 1)
        self.assertEqual(issue["stage"], "ocr")
        self.assertEqual(issue["error_type"], "NoTextRecognized")
        self.assertEqual(issue["message"],"No se reconoció texto en esta página.")

    def test_analyze_pdf_from_bytes(self):
        pdf_data = self.pdf_path.read_bytes()
        source_name = "documento_drive.pdf"
        with (
            patch("analizador_pdf.analyzer.get_pdf_page_count") as mock_page_count,
            patch("analizador_pdf.analyzer.render_pdf_page") as mock_render,
            patch("analizador_pdf.analyzer.recognize_image") as mock_recognize):
            mock_page_count.return_value = 1
            mock_render.return_value = b"page_image"
            mock_recognize.return_value = [{
                "text": "Matrícula inmobiliaria 123-456",
                "confidence": 0.99,
                "coordinates": [[0, 0], [100, 0], [100, 20], [0, 20]]}]
            report = analyze_pdf(
                pdf_data,
                self.ocr_engine,
                source_name=source_name)
        self.assertEqual(len(report["results"]), 1)
        self.assertEqual(report["issues"], [])
        result = report["results"][0]
        self.assertEqual(result["source_pdf"], source_name)
        self.assertEqual(result["page_number"], 1)
        self.assertEqual(result["text"], "Matrícula inmobiliaria 123-456")
        mock_page_count.assert_called_once_with(pdf_data)
        mock_render.assert_called_once_with(pdf_data, 0, 2.0)

if __name__ == "__main__":
    unittest.main()