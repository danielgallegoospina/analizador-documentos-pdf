import sys
import unittest
from pathlib import Path
from unittest.mock import Mock

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from analizador_pdf.ocr import create_ocr_engine, recognize_image

IMAGE_PATH = PROJECT_ROOT / "tests" / "pagina_prueba.png"

class TestOcr(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ocr_engine = create_ocr_engine()
        cls.results = recognize_image(IMAGE_PATH, cls.ocr_engine)

    def test_recognize_existing_image(self):
        self.assertGreater(len(self.results), 0)

    def test_recognized_text_is_not_empty(self):
        for result in self.results:
            self.assertIsInstance(result["text"], str)
            self.assertTrue(result["text"].strip())

    def test_confidence_is_valid(self):
        for result in self.results:
            self.assertIsInstance(result["confidence"], float)
            self.assertGreaterEqual(result["confidence"], 0.0)
            self.assertLessEqual(result["confidence"], 1.0)

    def test_coordinates_are_present(self):
        for result in self.results:
            self.assertIsInstance(result["coordinates"], list)
            self.assertEqual(len(result["coordinates"]), 4)

    def test_recognize_image_from_bytes(self):
        image_data = IMAGE_PATH.read_bytes()
        mock_engine = Mock()
        mock_polygon = Mock()
        mock_polygon.tolist.return_value = [[0, 0], [100, 0], [100, 20], [0, 20]]
        mock_engine.predict.return_value = [{
            "rec_texts": ["Texto de prueba"],
            "rec_scores": [0.97],
            "rec_polys": [mock_polygon]}]
        results = recognize_image(image_data, mock_engine)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["text"], "Texto de prueba")
        self.assertEqual(results[0]["confidence"], 0.97)
        self.assertEqual(results[0]["coordinates"],[[0, 0], [100, 0], [100, 20], [0, 20]])
        mock_engine.predict.assert_called_once()
        self.assertIsInstance(mock_engine.predict.call_args.args[0],np.ndarray)

    def test_missing_image(self):
        with self.assertRaises(FileNotFoundError):
            recognize_image(
                PROJECT_ROOT / "tests" / "imagen_inexistente.png",
                self.ocr_engine)

if __name__ == "__main__":
    unittest.main()