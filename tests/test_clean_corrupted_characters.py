import tempfile
import unittest

from pathlib import Path

from scripts.clean_corrupted_characters import (
    clean_corrupted_characters,
    clean_file,
    main,
)


class TestCleanCorruptedCharacters(unittest.TestCase):

    def test_removes_invalid_characters(self):
        text = "Texto\x00con\x1fcaracteres\ufffd"

        cleaned, removed = clean_corrupted_characters(text)

        self.assertEqual(cleaned, "Textoconcaracteres")
        self.assertEqual(removed, 3)

    def test_preserves_spanish_characters(self):
        text = "RepÃºblica, PÃ¡gina, CATÃ“LICA, PÃšBLICA, MatrÃcula."

        cleaned, removed = clean_corrupted_characters(text)

        self.assertEqual(cleaned, text)
        self.assertEqual(removed, 0)

    def test_preserves_punctuation_and_symbols(self):
        text = "MATRÃCULA NÂ° 123-456 (PÃ¡g. 9)"

        cleaned, removed = clean_corrupted_characters(text)

        self.assertEqual(cleaned, text)
        self.assertEqual(removed, 0)

    def test_preserves_line_breaks_and_tabs(self):
        text = "Primera lÃnea\r\n\tSegunda lÃnea"

        cleaned, removed = clean_corrupted_characters(text)

        self.assertEqual(cleaned, text)
        self.assertEqual(removed, 0)

    def test_preserves_unclassified_text(self):
        text = "qoÃƒÂ³ÃƒÂ¼ ÃƒÂ© ÃƒÂ© odi"

        cleaned, removed = clean_corrupted_characters(text)

        self.assertEqual(cleaned, text)
        self.assertEqual(removed, 0)

    def test_creates_default_output_without_modifying_source(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "original.txt"
            source.write_bytes(
                b"\xef\xbb\xbfTexto\x00 de prueba"
            )

            original_bytes = source.read_bytes()

            output, removed = clean_file(source)

            self.assertEqual(
                output,
                Path(directory) / "original_limpio.txt",
            )
            self.assertEqual(output.read_text(encoding="utf-8"), "Texto de prueba")
            self.assertEqual(removed, 1)
            self.assertEqual(source.read_bytes(), original_bytes)

    def test_creates_output_at_explicit_path(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "original.txt"
            output = Path(directory) / "resultado.txt"

            source.write_text("Texto\x00 limpio", encoding="utf-8")

            generated_path, removed = clean_file(source, output)

            self.assertEqual(generated_path, output)
            self.assertEqual(output.read_text(encoding="utf-8"), "Texto limpio")
            self.assertEqual(removed, 1)

    def test_does_not_overwrite_existing_output(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "original.txt"
            output = Path(directory) / "resultado.txt"

            source.write_text("Texto\x00 original", encoding="utf-8")
            output.write_text("Contenido anterior", encoding="utf-8")

            with self.assertRaises(FileExistsError):
                clean_file(source, output)

            self.assertEqual(
                output.read_text(encoding="utf-8"),
                "Contenido anterior",
            )

    def test_missing_source_raises_error(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "inexistente.txt"

            with self.assertRaises(FileNotFoundError):
                clean_file(source)

    def test_cli_requires_input(self):
        with self.assertRaises(SystemExit) as error:
            main([])

        self.assertEqual(error.exception.code, 2)

    def test_cli_processes_explicit_paths(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "original.txt"
            output = Path(directory) / "resultado.txt"

            source.write_text("Texto\x00 de prueba", encoding="utf-8")

            result = main([
                str(source),
                "--output",
                str(output),
            ])

            self.assertEqual(result, 0)
            self.assertEqual(
                output.read_text(encoding="utf-8"),
                "Texto de prueba",
            )


if __name__ == "__main__":
    unittest.main()