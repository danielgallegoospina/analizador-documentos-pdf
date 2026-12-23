import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from analizador_pdf.table_layout import (
    calculate_table_bounds,
    calculate_row_bounds,
    assign_fragments_to_rows
)


class TestTableLayout(unittest.TestCase):

    def test_table_bounds_with_section_end(self):
        bounds = calculate_table_bounds(
            header_end_y=437,
            floor_centers=[500.5, 585, 666],
            section_end_y=1093.5
        )

        self.assertEqual(bounds["top"], 468.75)
        self.assertEqual(bounds["bottom"], 879.75)

    def test_table_bounds_without_section_end(self):
        bounds = calculate_table_bounds(
            header_end_y=1238.5,
            floor_centers=[1301.5, 1383.5]
        )

        self.assertEqual(bounds["top"], 1270)
        self.assertEqual(bounds["bottom"], 1424.5)

    def test_table_bounds_rejects_single_floor_without_section_end(self):
        with self.assertRaises(ValueError):
            calculate_table_bounds(
                header_end_y=100,
                floor_centers=[150]
            )

    def test_row_bounds_use_midpoints(self):
        rows = calculate_row_bounds(
            floor_centers=[500, 600, 700],
            table_top=450,
            table_bottom=750
        )

        self.assertEqual(
            rows,
            [
                {"center_y": 500, "top": 450, "bottom": 550},
                {"center_y": 600, "top": 550, "bottom": 650},
                {"center_y": 700, "top": 650, "bottom": 750}
            ]
        )

    def test_row_bounds_sort_floor_centers(self):
        rows = calculate_row_bounds(
            floor_centers=[700, 500, 600],
            table_top=450,
            table_bottom=750
        )

        self.assertEqual(
            [row["center_y"] for row in rows],
            [500, 600, 700]
        )

    def test_duplicate_floor_centers_are_rejected(self):
        with self.assertRaises(ValueError):
            calculate_row_bounds(
                floor_centers=[500, 500, 600],
                table_top=450,
                table_bottom=650
            )

    def test_fragments_are_assigned_and_sorted_horizontally(self):
        rows = calculate_row_bounds(
            floor_centers=[100, 200],
            table_top=50,
            table_bottom=250
        )

        fragments = [
            {
                "text": "LISTA",
                "bbox": {"x_min": 600, "center_y": 110}
            },
            {
                "text": "PISO",
                "bbox": {"x_min": 50, "center_y": 100}
            },
            {
                "text": "TIPO",
                "bbox": {"x_min": 200, "center_y": 110}
            },
            {
                "text": "OTRA FILA",
                "bbox": {"x_min": 50, "center_y": 200}
            }
        ]

        assigned = assign_fragments_to_rows(fragments, rows)

        self.assertEqual(
            [item["text"] for item in assigned[0]["fragments"]],
            ["PISO", "TIPO", "LISTA"]
        )

        self.assertEqual(
            [item["text"] for item in assigned[1]["fragments"]],
            ["OTRA FILA"]
        )

    def test_fragment_on_boundary_belongs_to_lower_row(self):
        rows = calculate_row_bounds(
            floor_centers=[100, 200],
            table_top=50,
            table_bottom=250
        )

        fragment = {
            "text": "EN EL LIMITE",
            "bbox": {"x_min": 10, "center_y": 150}
        }

        assigned = assign_fragments_to_rows([fragment], rows)

        self.assertEqual(len(assigned[0]["fragments"]), 0)
        self.assertEqual(len(assigned[1]["fragments"]), 1)


if __name__ == "__main__":
    unittest.main()
