
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from analizador_pdf.ocr import create_ocr_engine, recognize_image


IMAGE_PATH = PROJECT_ROOT / "tests" / "pagina_prueba.png"


class TestOcr(unittest.TestCase):

    def setUp(self):
        self.mock_engine = Mock()

    def test_create_ocr_engine_uses_requested_language(self):
        with patch("analizador_pdf.ocr.PaddleOCR") as mock_paddle_ocr:
            engine = create_ocr_engine("en")

        mock_paddle_ocr.assert_called_once_with(lang="en")
        self.assertIs(engine, mock_paddle_ocr.return_value)

    def test_recognize_image_from_path(self):
        self.mock_engine.predict.return_value = [{
            "rec_texts": ["Texto de prueba"],
            "rec_scores": [0.97],
            "rec_polys": [
                np.array([[0, 0], [100, 0], [100, 20], [0, 20]])
            ]
        }]

        results = recognize_image(IMAGE_PATH, self.mock_engine)

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["text"], "Texto de prueba")
        self.assertEqual(results[0]["confidence"], 0.97)
        self.assertEqual(
            results[0]["coordinates"],
            [[0, 0], [100, 0], [100, 20], [0, 20]]
        )
        self.mock_engine.predict.assert_called_once_with(str(IMAGE_PATH))

    def test_recognize_image_from_bytes(self):
        image_data = IMAGE_PATH.read_bytes()
        self.mock_engine.predict.return_value = [{
            "rec_texts": ["Texto de prueba"],
            "rec_scores": [0.97],
            "rec_polys": [
                np.array([[0, 0], [100, 0], [100, 20], [0, 20]])
            ]
        }]

        results = recognize_image(image_data, self.mock_engine)

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["text"], "Texto de prueba")
        self.assertEqual(results[0]["confidence"], 0.97)
        self.assertIsInstance(
            self.mock_engine.predict.call_args.args[0],
            np.ndarray
        )

    def test_polygon_as_list_is_supported(self):
        self.mock_engine.predict.return_value = [{
            "rec_texts": ["Texto"],
            "rec_scores": [0.9],
            "rec_polys": [
                [[0, 0], [100, 0], [100, 20], [0, 20]]
            ]
        }]

        results = recognize_image(IMAGE_PATH, self.mock_engine)

        self.assertEqual(
            results[0]["coordinates"],
            [[0, 0], [100, 0], [100, 20], [0, 20]]
        )

    def test_multiple_fragments_are_preserved(self):
        self.mock_engine.predict.return_value = [{
            "rec_texts": ["Primero", "Segundo"],
            "rec_scores": [0.91, 0.88],
            "rec_polys": [
                [[0, 0], [50, 0], [50, 10], [0, 10]],
                [[0, 20], [60, 20], [60, 30], [0, 30]]
            ]
        }]

        results = recognize_image(IMAGE_PATH, self.mock_engine)

        self.assertEqual(
            [result["text"] for result in results],
            ["Primero", "Segundo"]
        )
        self.assertEqual(len(results), 2)

    def test_misaligned_result_lists_raise_error(self):
        self.mock_engine.predict.return_value = [{
            "rec_texts": ["Primero", "Segundo"],
            "rec_scores": [0.91],
            "rec_polys": [
                [[0, 0], [50, 0], [50, 10], [0, 10]],
                [[0, 20], [60, 20], [60, 30], [0, 30]]
            ]
        }]

        with self.assertRaises(ValueError):
            recognize_image(IMAGE_PATH, self.mock_engine)

    def test_missing_result_key_raises_error(self):
        self.mock_engine.predict.return_value = [{
            "rec_texts": [],
            "rec_scores": []
        }]

        with self.assertRaises(KeyError):
            recognize_image(IMAGE_PATH, self.mock_engine)

    def test_empty_ocr_result_returns_empty_list(self):
        self.mock_engine.predict.return_value = [{
            "rec_texts": [],
            "rec_scores": [],
            "rec_polys": []
        }]

        results = recognize_image(IMAGE_PATH, self.mock_engine)

        self.assertEqual(results, [])

    def test_invalid_image_bytes(self):
        with self.assertRaises(ValueError):
            recognize_image(b"not an image", self.mock_engine)

        self.mock_engine.predict.assert_not_called()

    def test_missing_image(self):
        with self.assertRaises(FileNotFoundError):
            recognize_image(
                PROJECT_ROOT / "tests" / "imagen_inexistente.png",
                self.mock_engine
            )

        self.mock_engine.predict.assert_not_called()

    def test_real_ocr_recognizes_sample_image(self):
        ocr_engine = create_ocr_engine()
        results = recognize_image(IMAGE_PATH, ocr_engine)

        self.assertGreater(len(results), 0)

        for result in results:
            self.assertIsInstance(result["text"], str)
            self.assertTrue(result["text"].strip())
            self.assertIsInstance(result["confidence"], float)
            self.assertGreaterEqual(result["confidence"], 0.0)
            self.assertLessEqual(result["confidence"], 1.0)
            self.assertIsInstance(result["coordinates"], list)
            self.assertEqual(len(result["coordinates"]), 4)


if __name__ == "__main__":
    unittest.main()
