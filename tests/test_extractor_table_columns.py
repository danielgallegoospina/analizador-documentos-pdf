import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from analizador_pdf.table_layout import assign_fragments_to_columns
from analizador_pdf.extractor import reconstruct_table_rows, _normalize_cell_text


def make_fragment(text, x_min, center_y):
    return {
        "source_pdf": "prueba.pdf",
        "page_number": 1,
        "text": text,
        "confidence": 0.99,
        "coordinates": [
            [x_min, center_y - 5],
            [x_min + 10, center_y - 5],
            [x_min + 10, center_y + 5],
            [x_min, center_y + 5],
        ],
        "bbox": {
            "x_min": x_min,
            "center_y": center_y,
        },
    }


class TestAssignFragmentsToColumns(unittest.TestCase):

    def test_assigns_fragments_using_midpoint_boundaries(self):
        columns = [
            {"center_x": 100, "fragments": []},
            {"center_x": 200, "fragments": []},
            {"center_x": 400, "fragments": []},
        ]

        fragments = [
            {"text": "A", "bbox": {"x_min": 50}},
            {"text": "B", "bbox": {"x_min": 150}},
            {"text": "C", "bbox": {"x_min": 299}},
            {"text": "D", "bbox": {"x_min": 300}},
            {"text": "E", "bbox": {"x_min": 500}},
        ]

        assigned = assign_fragments_to_columns(fragments, columns)

        self.assertEqual(
            [[item["text"] for item in column["fragments"]]
             for column in assigned],
            [["A"], ["B", "C"], ["D", "E"]]
        )

    def test_orders_fragments_top_to_bottom_then_left_to_right(self):
        columns = [
            {"center_x": 200, "fragments": []},
            {"center_x": 700, "fragments": []},
        ]

        fragments = [
            {
                "text": "S",
                "bbox": {"x_min": 185, "y_min": 503},
            },
            {
                "text": "APARTAMENTO",
                "bbox": {"x_min": 186, "y_min": 473},
            },
            {
                "text": "9807,9808",
                "bbox": {"x_min": 690, "y_min": 503},
            },
            {
                "text": "9801,9802,9803",
                "bbox": {"x_min": 691, "y_min": 474},
            },
        ]

        assigned = assign_fragments_to_columns(fragments, columns)

        self.assertEqual(
            [item["text"] for item in assigned[0]["fragments"]],
            ["APARTAMENTO", "S"]
        )

        self.assertEqual(
            [item["text"] for item in assigned[1]["fragments"]],
            ["9801,9802,9803", "9807,9808"]
        )

    def test_keeps_empty_columns(self):
        columns = [
            {"center_x": 100, "fragments": []},
            {"center_x": 200, "fragments": []},
        ]

        assigned = assign_fragments_to_columns(
            [{"text": "A", "bbox": {"x_min": 100}}],
            columns
        )

        self.assertEqual(len(assigned), 2)
        self.assertEqual(len(assigned[1]["fragments"]), 0)

    def test_empty_fragments_keep_column_structure(self):
        columns = [
            {"center_x": 100, "fragments": []},
            {"center_x": 200, "fragments": []},
        ]

        assigned = assign_fragments_to_columns([], columns)

        self.assertEqual(len(assigned), 2)
        self.assertTrue(all(not column["fragments"] for column in assigned))

    def test_rejects_fragments_without_columns(self):
        with self.assertRaises(ValueError):
            assign_fragments_to_columns(
                [{"text": "A", "bbox": {"x_min": 100}}],
                []
            )

    def test_rejects_duplicate_column_centers(self):
        columns = [
            {"center_x": 100, "fragments": []},
            {"center_x": 100, "fragments": []},
        ]

        with self.assertRaises(ValueError):
            assign_fragments_to_columns([], columns)


class TestReconstructTableColumns(unittest.TestCase):

    def test_rows_share_columns_even_when_a_cell_is_empty(self):
        fragments = [
            make_fragment("PISO 1", 100, 100),
            make_fragment("APARTAMENTO", 200, 100),
            make_fragment("101,102", 400, 100),
            make_fragment("PISO 2", 102, 200),
            make_fragment("201,202", 401, 200),
        ]

        rows = reconstruct_table_rows(
            ocr_results=fragments,
            floor_centers=[100, 200],
            header_end_y=50,
            section_end_y=250,
        )

        self.assertEqual(len(rows), 2)
        self.assertEqual(len(rows[0]["columns"]), 3)
        self.assertEqual(len(rows[1]["columns"]), 3)

        self.assertEqual(
            [column["text"] for column in rows[0]["columns"]],
            ["PISO 1", "APARTAMENTO", "101,102"]
        )

        self.assertEqual(
            [column["text"] for column in rows[1]["columns"]],
            ["PISO 2", "", "201,202"]
        )

    def test_preserves_original_ocr_fragments(self):
        fragments = [
            make_fragment("PISO 1", 100, 100),
            make_fragment("APARTAMENTO", 200, 100),
            make_fragment("101,102", 400, 100),
            make_fragment("PISO 2", 102, 200),
            make_fragment("201,202", 401, 200),
        ]

        original = [dict(fragment) for fragment in fragments]

        reconstruct_table_rows(
            ocr_results=fragments,
            floor_centers=[100, 200],
            header_end_y=50,
            section_end_y=250,
        )

        self.assertEqual(fragments, original)



    def test_joins_short_suffix_below_aligned_word(self):
        fragments = [
            {"text": "APARTAMENTO", "bbox": {
                "x_min": 186, "y_min": 473, "y_max": 503}},
            {"text": "S", "bbox": {
                "x_min": 185, "y_min": 503, "y_max": 535}},
        ]
        self.assertEqual(_normalize_cell_text(fragments), "APARTAMENTOS")

    def test_does_not_join_long_continuation(self):
        fragments = [
            {"text": "9801,9802,9803,", "bbox": {
                "x_min": 690, "y_min": 474, "y_max": 503}},
            {"text": "9807,9808", "bbox": {
                "x_min": 690, "y_min": 503, "y_max": 534}},
        ]
        self.assertEqual(
            _normalize_cell_text(fragments),
            "9801,9802,9803, 9807,9808"
        )

    def test_does_not_join_suffix_with_different_alignment(self):
        fragments = [
            {"text": "APARTAMENTO", "bbox": {
                "x_min": 186, "y_min": 473, "y_max": 503}},
            {"text": "S", "bbox": {
                "x_min": 250, "y_min": 503, "y_max": 535}},
        ]
        self.assertEqual(
            _normalize_cell_text(fragments), "APARTAMENTO S"
        )

    def test_does_not_join_suffix_with_large_vertical_gap(self):
        fragments = [
            {"text": "APARTAMENTO", "bbox": {
                "x_min": 186, "y_min": 473, "y_max": 503}},
            {"text": "S", "bbox": {
                "x_min": 186, "y_min": 530, "y_max": 560}},
        ]
        self.assertEqual(
            _normalize_cell_text(fragments), "APARTAMENTO S"
        )

    def test_preserves_original_fragments(self):
        fragments = [
            {"text": "APARTAMENTO", "bbox": {
                "x_min": 186, "y_min": 473, "y_max": 503}},
            {"text": "S", "bbox": {
                "x_min": 185, "y_min": 503, "y_max": 535}},
        ]
        original = [
            {"text": item["text"], "bbox": dict(item["bbox"])}
            for item in fragments
        ]
        _normalize_cell_text(fragments)
        self.assertEqual(fragments, original)


    def test_joins_suffix_when_boxes_overlap_slightly(self):
        fragments = [
            {"text": "APARTAMENTO", "bbox": {
                "x_min": 186, "y_min": 716, "y_max": 749}},
            {"text": "S", "bbox": {
                "x_min": 185, "y_min": 748, "y_max": 780}},
        ]

        self.assertEqual(
            _normalize_cell_text(fragments),
            "APARTAMENTOS"
        )

if __name__ == "__main__":
    unittest.main()
