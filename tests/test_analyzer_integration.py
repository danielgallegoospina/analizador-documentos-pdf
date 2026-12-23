import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from analizador_pdf.ocr import (
    create_ocr_engine,
    recognize_image,
)
import pymupdf

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from analizador_pdf.analyzer import analyze_pdf
from analizador_pdf.document_reconstructor import DocumentReconstructor

class TestAnalyzerIntegration(unittest.TestCase):

    def setUp(self):
        self.ocr_engine = object()

    def create_pdf(self, pages):
        document = pymupdf.open()
        try:
            for text in pages:
                page = document.new_page()
                if text:
                    page.insert_text((72, 72), text)
            return document.tobytes()
        finally:
            document.close()

    def test_digital_pdf_skips_ocr(self):
        pdf_data = self.create_pdf([
            "Documento digital",
            "TORRE 2",
        ])
        with patch(
            "analizador_pdf.analyzer.recognize_image"
        ) as mock_ocr:
            report = analyze_pdf(
                pdf_data,
                self.ocr_engine,
                source_name="digital.pdf",
            )
        mock_ocr.assert_not_called()
        self.assertEqual(report["issues"], [])
        self.assertEqual(
            [item["page_number"] for item in report["results"]],
            [1, 2],
        )
        self.assertEqual(
            [item["origin"] for item in report["results"]],
            ["native", "native"],
        )
        self.assertEqual(
            report["results"][0]["source_pdf"],
            "digital.pdf",
        )

    def test_empty_page_uses_ocr(self):
        pdf_data = self.create_pdf([
            "TORRE 1",
            "",
        ])
        with patch(
            "analizador_pdf.analyzer.recognize_image",
            return_value=[{
                "text": "020-210868",
                "confidence": 0.99,
                "coordinates": [
                    [100, 100],
                    [300, 100],
                    [300, 130],
                    [100, 130],
                ],
            }],
        ) as mock_ocr:
            report = analyze_pdf(
                pdf_data,
                self.ocr_engine,
                source_name="mixto.pdf",
            )
        mock_ocr.assert_called_once()
        self.assertEqual(report["issues"], [])
        self.assertEqual(len(report["results"]), 2)
        native, ocr = report["results"]
        self.assertEqual(native["page_number"], 1)
        self.assertEqual(native["origin"], "native")
        self.assertEqual(ocr["page_number"], 2)
        self.assertEqual(ocr["origin"], "ocr")
        self.assertEqual(ocr["text"], "020-210868")
        self.assertEqual(ocr["source_pdf"], "mixto.pdf")

    def test_empty_page_without_recognized_text(self):
        pdf_data = self.create_pdf([""])
        with patch(
            "analizador_pdf.analyzer.recognize_image",
            return_value=[],
        ) as mock_ocr:
            report = analyze_pdf(
                pdf_data,
                self.ocr_engine,
                source_name="vacio.pdf",
            )
        mock_ocr.assert_called_once()
        self.assertEqual(report["results"], [])
        self.assertEqual(len(report["issues"]), 1)
        issue = report["issues"][0]
        self.assertEqual(issue["page_number"], 1)
        self.assertEqual(issue["severity"], "warning")
        self.assertEqual(issue["error_type"], "NoTextRecognized")

    def test_ocr_failure_does_not_stop_next_page(self):
        pdf_data = self.create_pdf([
            "",
            "TORRE 2",
        ])
        with patch(
            "analizador_pdf.analyzer.recognize_image",
            side_effect=RuntimeError("Fallo OCR"),
        ) as mock_ocr:
            report = analyze_pdf(
                pdf_data,
                self.ocr_engine,
                source_name="error.pdf",
            )
        mock_ocr.assert_called_once()
        self.assertEqual(len(report["results"]), 1)
        self.assertEqual(len(report["issues"]), 1)
        self.assertEqual(
            report["results"][0]["page_number"], 2
        )
        self.assertEqual(
            report["results"][0]["origin"], "native"
        )
        self.assertEqual(
            report["issues"][0]["stage"], "ocr"
        )
        self.assertEqual(
            report["issues"][0]["page_number"], 1
        )

    def test_scanned_pdf_uses_real_ocr_through_analyzer(self):
        image_path = PROJECT_ROOT / "tests" / "pagina_prueba.png"
        document = pymupdf.open()
        try:
            page = document.new_page()
            page.insert_image(
                page.rect,
                filename=str(image_path)
            )
            pdf_data = document.tobytes()
        finally:
            document.close()
        ocr_engine = create_ocr_engine()
        report = analyze_pdf(
            pdf_data,
            ocr_engine,
            source_name="pagina_prueba.pdf"
        )
        self.assertGreater(
            len(report["results"]),
            0,
            "El analizador no obtuvo ningún fragmento OCR."
        )
        self.assertTrue(
            all(
                result["origin"] == "ocr"
                for result in report["results"]
            )
        )
        self.assertTrue(
            all(
                result["source_pdf"] == "pagina_prueba.pdf"
                and result["page_number"] == 1
                and result["text"].strip()
                for result in report["results"]
            )
        )
        self.assertEqual(report["issues"], [])

    def test_mixed_pdf_uses_ocr_only_for_scanned_page(self):
        image_path = PROJECT_ROOT / "tests" / "pagina_prueba.png"
        document = pymupdf.open()
        try:
            # Página 1: texto digital.
            page = document.new_page()
            page.insert_text((72, 72), "Documento digital")
            # Página 2: imagen escaneada.
            page = document.new_page()
            page.insert_image(
                page.rect,
                filename=str(image_path)
            )
            # Página 3: texto digital.
            page = document.new_page()
            page.insert_text((72, 72), "TORRE 2")
            pdf_data = document.tobytes()
        finally:
            document.close()
        ocr_engine = create_ocr_engine()
        with patch(
            "analizador_pdf.analyzer.recognize_image",
            wraps=recognize_image,
        ) as mock_ocr:
            report = analyze_pdf(
                pdf_data,
                ocr_engine,
                source_name="documento_mixto.pdf",
            )
        # El OCR debe ejecutarse exactamente una vez.
        mock_ocr.assert_called_once()
        self.assertEqual(report["issues"], [])
        # Las páginas digitales deben conservar su texto nativo.
        native_results = [
            item for item in report["results"]
            if item["origin"] == "native"
        ]
        self.assertEqual(
            [item["page_number"] for item in native_results],
            [1, 3],
        )
        # La página escaneada debe producir resultados OCR.
        ocr_results = [
            item for item in report["results"]
            if item["origin"] == "ocr"
        ]
        self.assertGreater(len(ocr_results), 0)
        self.assertTrue(
            all(
                item["page_number"] == 2
                for item in ocr_results
            )
        )
        # Todos los resultados deben conservar la procedencia.
        self.assertTrue(
            all(
                item["source_pdf"] == "documento_mixto.pdf"
                for item in report["results"]
            )
        )

    def test_analyzer_results_are_reconstructed(self):
        pdf_data = self.create_pdf([
            "Texto digital",
            "",
        ])
        ocr_fragments = [
            {
                "text": "Texto",
                "confidence": 0.99,
                "coordinates": [
                    [100, 100],
                    [150, 100],
                    [150, 120],
                    [100, 120],
                ],
            },
            {
                "text": "OCR",
                "confidence": 0.98,
                "coordinates": [
                    [155, 100],
                    [200, 100],
                    [200, 120],
                    [155, 120],
                ],
            },
        ]
        with patch(
            "analizador_pdf.analyzer.recognize_image",
            return_value=ocr_fragments,
        ) as mock_ocr:
            report = analyze_pdf(
                pdf_data,
                self.ocr_engine,
                source_name="integracion.pdf",
            )
        mock_ocr.assert_called_once()
        self.assertEqual(report["issues"], [])
        self.assertEqual(len(report["results"]), 3)
        reconstructor = DocumentReconstructor()
        reconstructed = reconstructor.reconstruct(report["results"])
        self.assertEqual(len(reconstructed), 1)
        document = reconstructed[0]
        self.assertEqual(
            document["source_pdf"],
            "integracion.pdf",
        )
        self.assertEqual(
            [page["page_number"] for page in document["pages"]],
            [1, 2],
        )
        digital_page = document["pages"][0]
        digital_line = digital_page["blocks"][0]["lines"][0]
        self.assertEqual(digital_line["text"], "Texto digital")
        self.assertEqual(
            digital_line["fragments"][0]["origin"],
            "native",
        )
        ocr_page = document["pages"][1]
        ocr_line = ocr_page["blocks"][0]["lines"][0]
        self.assertEqual(ocr_line["text"], "Texto OCR")
        self.assertEqual(
            [fragment["text"] for fragment in ocr_line["fragments"]],
            ["Texto", "OCR"],
        )
        self.assertEqual(
            [fragment["origin"] for fragment in ocr_line["fragments"]],
            ["ocr", "ocr"],
        )

if __name__ == "__main__":
    unittest.main()