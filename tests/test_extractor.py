import sys
import unittest

sys.path.insert(0, "src")

from analizador_pdf.extractor import reconstruct_rows


def make_fragment(
    text,
    x,
    y,
    source_pdf="prueba.pdf",
    page_number=1,
    confidence=0.99
):
    return {
        "source_pdf": source_pdf,
        "page_number": page_number,
        "text": text,
        "confidence": confidence,
        "coordinates": [
            [x, y],
            [x + 50, y],
            [x + 50, y + 10],
            [x, y + 10]
        ]
    }


class TestReconstructRows(unittest.TestCase):

    def test_groups_fragments_in_same_row(self):
        results = [
            make_fragment("Torre", 100, 10),
            make_fragment("1", 50, 10)
        ]

        rows = reconstruct_rows(results)

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["text"], "1 Torre")

    def test_orders_rows_from_top_to_bottom(self):
        results = [
            make_fragment("Segunda", 50, 40),
            make_fragment("Primera", 50, 10)
        ]

        rows = reconstruct_rows(results)

        self.assertEqual(
            [row["text"] for row in rows],
            ["Primera", "Segunda"]
        )

    def test_does_not_mix_pages(self):
        results = [
            make_fragment("Pagina uno", 50, 10, page_number=1),
            make_fragment("Pagina dos", 50, 10, page_number=2)
        ]

        rows = reconstruct_rows(results)

        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["page_number"], 1)
        self.assertEqual(rows[1]["page_number"], 2)

    def test_does_not_mix_documents(self):
        results = [
            make_fragment("Documento A", 50, 10),
            make_fragment("Documento B", 50, 10, source_pdf="otro.pdf")
        ]

        rows = reconstruct_rows(results)

        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["source_pdf"], "prueba.pdf")
        self.assertEqual(rows[1]["source_pdf"], "otro.pdf")

    def test_preserves_original_fragment_data(self):
        fragment = make_fragment(
            "Matricula",
            50,
            10,
            confidence=0.987
        )

        rows = reconstruct_rows([fragment])
        result = rows[0]["fragments"][0]

        self.assertEqual(result["text"], "Matricula")
        self.assertEqual(result["confidence"], 0.987)
        self.assertEqual(result["coordinates"], fragment["coordinates"])
        self.assertEqual(result["source_pdf"], "prueba.pdf")
        self.assertEqual(result["page_number"], 1)

    def test_rejects_invalid_coordinates(self):
        fragment = make_fragment("Texto", 50, 10)
        fragment["coordinates"] = []

        with self.assertRaises(ValueError):
            reconstruct_rows([fragment])

    def test_rejects_negative_tolerance(self):
        with self.assertRaises(ValueError):
            reconstruct_rows([], vertical_tolerance=-0.1)


if __name__ == "__main__":
    unittest.main()
