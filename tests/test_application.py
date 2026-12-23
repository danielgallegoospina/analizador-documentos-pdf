import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from analizador_pdf.application import (
    ProcessingIssuesError,
    process_pdf_to_txt,
    process_drive_pdf_to_txt,
    main,
)

FILE_ID = "15DKDae9YQhpaiu6XdWxZiTQuFHsXcA_7"
SOURCE_NAME = "Copy of RPH BALCONES DE LA CATÓLICA.pdf"

class TestApplication(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.directory = Path(self.temp_dir.name)
        self.pdf_path = self.directory / "balcones.pdf"
        self.pdf_path.write_bytes(b"PDF de prueba")
        self.output_dir = self.directory / "outputs"
        self.report = {
            "results": [
                {
                    "source_pdf": str(self.pdf_path),
                    "page_number": 1,
                    "text": "Texto de prueba",
                    "coordinates": [
                        [0, 0],
                        [100, 0],
                        [100, 20],
                        [0, 20],
                    ],
                    "confidence": 0.99,
                    "origin": "ocr",
                }
            ],
            "issues": [],
        }
        self.documents = [
            {
                "source_pdf": str(self.pdf_path),
                "pages": [
                    {
                        "page_number": 1,
                        "blocks": [
                            {
                                "lines": [
                                    {"text": "Texto de prueba"}
                                ]
                            }
                        ],
                    }
                ],
            }
        ]

    def tearDown(self):
        self.temp_dir.cleanup()

    @patch("analizador_pdf.application.create_ocr_engine")
    @patch("analizador_pdf.application.analyze_pdf")
    @patch("analizador_pdf.application.DocumentReconstructor")
    def test_processes_pdf_and_generates_txt(
        self,
        mock_reconstructor_class,
        mock_analyze,
        mock_create_engine,
    ):
        mock_engine = object()
        mock_create_engine.return_value = mock_engine
        mock_analyze.return_value = self.report
        mock_reconstructor = mock_reconstructor_class.return_value
        mock_reconstructor.reconstruct.return_value = self.documents
        result = process_pdf_to_txt(
            self.pdf_path,
            self.output_dir,
        )
        output_path = self.output_dir / "balcones_transcription.txt"
        self.assertTrue(output_path.exists())
        self.assertEqual(
            output_path.read_text(encoding="utf-8"),
            "Documento: " + str(self.pdf_path)
            + "\n\nPágina 1\nTexto de prueba",
        )
        mock_create_engine.assert_called_once_with()
        mock_analyze.assert_called_once_with(
            self.pdf_path,
            mock_engine,
            scale=2.0,
        )
        mock_reconstructor.reconstruct.assert_called_once_with(
            self.report["results"]
        )
        self.assertEqual(result["output_path"], output_path)

    @patch("analizador_pdf.application.create_ocr_engine")
    @patch("analizador_pdf.application.analyze_pdf")
    @patch("analizador_pdf.application.DocumentReconstructor")
    def test_processes_pdf_bytes_and_generates_txt(
        self,
        mock_reconstructor_class,
        mock_analyze,
        mock_create_engine,
    ):
        pdf_bytes = b"PDF descargado de Drive"
        report = {
            "results": [
                {
                    **self.report["results"][0],
                    "source_pdf": SOURCE_NAME,
                }
            ],
            "issues": [],
        }
        documents = [
            {
                "source_pdf": SOURCE_NAME,
                "pages": [
                    {
                        "page_number": 1,
                        "blocks": [
                            {
                                "lines": [
                                    {"text": "Texto de prueba"}
                                ]
                            }
                        ],
                    }
                ],
            }
        ]
        mock_engine = object()
        mock_create_engine.return_value = mock_engine
        mock_analyze.return_value = report
        mock_reconstructor = mock_reconstructor_class.return_value
        mock_reconstructor.reconstruct.return_value = documents
        result = process_pdf_to_txt(
            pdf_bytes,
            output_dir=self.output_dir,
            source_name=SOURCE_NAME,
        )
        output_path = (
            self.output_dir
            / "Copy of RPH BALCONES DE LA CATÓLICA_transcription.txt"
        )
        self.assertTrue(output_path.exists())
        mock_analyze.assert_called_once_with(
            pdf_bytes,
            mock_engine,
            scale=2.0,
            source_name=SOURCE_NAME,
        )
        self.assertEqual(result["output_path"], output_path)
        # La entrada en memoria no genera una copia PDF local.
        self.assertFalse(
            (self.output_dir / SOURCE_NAME).exists()
        )

    def test_rejects_bytes_without_source_name(self):
        with self.assertRaises(ValueError):
            process_pdf_to_txt(
                b"PDF en memoria",
                self.output_dir,
            )

    @patch("analizador_pdf.application.create_drive_service")
    @patch("analizador_pdf.application.download_pdf_from_drive")
    @patch("analizador_pdf.application.process_pdf_to_txt")
    def test_downloads_drive_pdf_in_memory(
        self,
        mock_process,
        mock_download,
        mock_create_service,
    ):
        service = object()
        pdf_bytes = b"PDF descargado"
        mock_create_service.return_value = service
        mock_download.return_value = pdf_bytes
        process_drive_pdf_to_txt(
            FILE_ID,
            SOURCE_NAME,
            self.output_dir,
        )
        mock_create_service.assert_called_once_with()
        mock_download.assert_called_once_with(
            service,
            FILE_ID,
        )
        mock_process.assert_called_once_with(
            pdf_bytes,
            output_dir=self.output_dir,
            scale=2.0,
            source_name=SOURCE_NAME,
        )

    @patch("analizador_pdf.application.process_drive_pdf_to_txt")
    def test_cli_accepts_drive_arguments(self, mock_process):
        mock_process.return_value = {
            "output_path": self.output_dir / "resultado.txt",
            "report": {"results": [], "issues": []},
            "documents": [],
        }
        result = main([
            "--drive-file-id",
            FILE_ID,
            "--source-name",
            SOURCE_NAME,
        ])
        self.assertEqual(result, 0)
        mock_process.assert_called_once_with(
            file_id=FILE_ID,
            source_name=SOURCE_NAME,
            output_dir="outputs",
            scale=2.0,
        )

    @patch("analizador_pdf.application.create_ocr_engine")
    @patch("analizador_pdf.application.analyze_pdf")
    def test_does_not_generate_txt_when_issues_exist(
        self,
        mock_analyze,
        mock_create_engine,
    ):
        report = {
            "results": self.report["results"],
            "issues": [
                {
                    "severity": "error",
                    "page_number": 2,
                    "message": "Error de OCR",
                }
            ],
        }
        mock_analyze.return_value = report
        with self.assertRaises(ProcessingIssuesError):
            process_pdf_to_txt(
                self.pdf_path,
                self.output_dir,
            )
        self.assertFalse(self.output_dir.exists())

    @patch("analizador_pdf.application.create_ocr_engine")
    @patch("analizador_pdf.application.analyze_pdf")
    def test_does_not_overwrite_existing_txt(
        self,
        mock_analyze,
        mock_create_engine,
    ):
        self.output_dir.mkdir()
        output_path = self.output_dir / "balcones_transcription.txt"
        output_path.write_text(
            "Contenido original",
            encoding="utf-8",
        )
        mock_analyze.return_value = self.report
        with self.assertRaises(FileExistsError):
            process_pdf_to_txt(
                self.pdf_path,
                self.output_dir,
            )
        self.assertEqual(
            output_path.read_text(encoding="utf-8"),
            "Contenido original",
        )

    def test_rejects_missing_pdf(self):
        missing_pdf = self.directory / "inexistente.pdf"
        with self.assertRaises(FileNotFoundError):
            process_pdf_to_txt(
                missing_pdf,
                self.output_dir,
            )

if __name__ == "__main__":
    unittest.main()