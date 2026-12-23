import tempfile
import unittest
from pathlib import Path
from analizador_pdf.document_exporter import (
    reconstructed_documents_to_text,
    write_text_file,
)

class TestDocumentExporter(unittest.TestCase):
    def test_reconstructs_multiple_pages_and_blocks(self):
        documents = [
            {
                "source_pdf": "ejemplo.pdf",
                "pages": [
                    {
                        "page_number": 1,
                        "blocks": [
                            {
                                "lines": [
                                    {"text": "Primera línea"},
                                    {"text": "Segunda línea"},
                                ]
                            },
                            {
                                "lines": [
                                    {"text": "Segundo bloque"},
                                ]
                            },
                        ],
                    },
                    {
                        "page_number": 2,
                        "blocks": [
                            {
                                "lines": [
                                    {"text": "Texto página dos"},
                                ]
                            },
                        ],
                    },
                ],
            }
        ]
        result = reconstructed_documents_to_text(documents)
        expected = (
            "Documento: ejemplo.pdf\n\n"
            "Página 1\n"
            "Primera línea\n"
            "Segunda línea\n\n"
            "Segundo bloque\n\n"
            "Página 2\n"
            "Texto página dos"
        )
        self.assertEqual(result, expected)

    def test_preserves_unicode_and_internal_spaces(self):
        documents = [
            {
                "source_pdf": "propiedad_horizontal.pdf",
                "pages": [
                    {
                        "page_number": 1,
                        "blocks": [
                            {
                                "lines": [
                                    {"text": "MATRÍCULA  020-210868"},
                                    {"text": "Área privada:  75,50 m²"},
                                ]
                            }
                        ],
                    }
                ],
            }
        ]
        result = reconstructed_documents_to_text(documents)
        self.assertIn("MATRÍCULA  020-210868", result)
        self.assertIn("Área privada:  75,50 m²", result)

    def test_empty_documents_return_empty_string(self):
        result = reconstructed_documents_to_text([])
        self.assertEqual(result, "")

    def test_writes_utf8_file(self):
        content = "Matrícula inmobiliaria: 020-210868\nÁrea: 75,50 m²"
        with tempfile.TemporaryDirectory() as directory:
            output_path = Path(directory) / "transcripcion.txt"
            result = write_text_file(content, output_path)
            self.assertEqual(result, output_path)
            self.assertTrue(output_path.exists())
            self.assertEqual(
                output_path.read_text(encoding="utf-8"),
                content,
            )

    def test_does_not_overwrite_existing_file(self):
        with tempfile.TemporaryDirectory() as directory:
            output_path = Path(directory) / "transcripcion.txt"
            output_path.write_text(
                "Contenido original",
                encoding="utf-8",
            )
            with self.assertRaises(FileExistsError):
                write_text_file("Contenido nuevo", output_path)
            self.assertEqual(
                output_path.read_text(encoding="utf-8"),
                "Contenido original",
            )

if __name__ == "__main__":
    unittest.main()