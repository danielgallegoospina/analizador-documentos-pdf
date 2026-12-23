import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from analizador_pdf.table_layout import detect_columns


def make_fragment(text, x_min):
    return {
        "text": text,
        "confidence": 0.99,
        "bbox": {"x_min": x_min},
    }


class TestDetectColumns(unittest.TestCase):

    def test_groups_fragments_by_horizontal_alignment(self):
        fragments = [
            make_fragment("PISO", 100),
            make_fragment("1", 102),
            make_fragment("TIPO", 180),
            make_fragment("APARTAMENTO", 185),
            make_fragment("CANTIDAD", 520),
            make_fragment("8", 523),
            make_fragment("INMUEBLES", 690),
            make_fragment("101,102", 695),
        ]
        columns = detect_columns(fragments)
        self.assertEqual(len(columns), 4)
        self.assertEqual(
            [column["center_x"] for column in columns],
            [101, 182.5, 521.5, 692.5],
        )

    def test_columns_are_sorted_from_left_to_right(self):
        fragments = [
            make_fragment("INMUEBLES", 690),
            make_fragment("PISO", 100),
            make_fragment("CANTIDAD", 520),
            make_fragment("TIPO", 180),
        ]
        columns = detect_columns(fragments)
        self.assertEqual(
            [column["center_x"] for column in columns],
            [100, 180, 520, 690],
        )

    def test_fragments_near_column_median_are_grouped(self):
        fragments = [
            make_fragment("A", 100),
            make_fragment("B", 115),
            make_fragment("C", 108),
        ]
        columns = detect_columns(fragments, tolerance=11)
        self.assertEqual(len(columns), 1)
        self.assertEqual(columns[0]["center_x"], 108)

    def test_distant_columns_are_not_merged(self):
        fragments = [
            make_fragment("A", 100),
            make_fragment("B", 180),
        ]
        self.assertEqual(len(detect_columns(fragments)), 2)

    def test_empty_input_returns_empty_list(self):
        self.assertEqual(detect_columns([]), [])

    def test_original_fragments_are_not_modified(self):
        fragment = make_fragment("PISO", 100)
        original = {
            "text": fragment["text"],
            "confidence": fragment["confidence"],
            "bbox": dict(fragment["bbox"]),
        }
        detect_columns([fragment])
        self.assertEqual(fragment, original)

    def test_rejects_non_positive_tolerance(self):
        with self.assertRaises(ValueError):
            detect_columns([make_fragment("A", 100)], tolerance=0)


if __name__ == "__main__":
    unittest.main()
