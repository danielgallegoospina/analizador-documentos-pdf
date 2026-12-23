import unittest

from analizador_pdf.document_reconstructor import DocumentReconstructor


def make_fragment(text, x_min, y_min, x_max, y_max,
                  source_pdf="prueba.pdf", page_number=1):
    return {
        "source_pdf": source_pdf,
        "page_number": page_number,
        "text": text,
        "confidence": 0.99,
        "coordinates": [
            [x_min, y_min],
            [x_max, y_min],
            [x_max, y_max],
            [x_min, y_max]
        ]
    }


class TestDocumentReconstructor(unittest.TestCase):

    def setUp(self):
        self.reconstructor = DocumentReconstructor()

    def test_empty_input_returns_empty_list(self):
        self.assertEqual(
            self.reconstructor.reconstruct([]),
            []
        )

    def test_groups_fragments_in_same_line(self):
        fragments = [
            make_fragment("Segunda", 65, 10, 120, 20),
            make_fragment("Primera", 10, 10, 60, 20)
        ]

        result = self.reconstructor.reconstruct(fragments)
        lines = result[0]["pages"][0]["blocks"][0]["lines"]

        self.assertEqual(len(lines), 1)
        self.assertEqual(lines[0]["text"], "Primera Segunda")

    def test_orders_fragments_from_left_to_right(self):
        fragments = [
            make_fragment("C", 110, 10, 130, 20),
            make_fragment("A", 10, 10, 30, 20),
            make_fragment("B", 60, 10, 80, 20)
        ]

        result = self.reconstructor.reconstruct(fragments)
        line = result[0]["pages"][0]["blocks"][0]["lines"][0]

        self.assertEqual(line["text"], "A B C")

    def test_separates_fragments_from_different_columns(self):
        fragments = [
            make_fragment("Izquierda", 10, 10, 70, 20),
            make_fragment("Derecha", 200, 10, 260, 20)
        ]

        result = self.reconstructor.reconstruct(fragments)
        blocks = result[0]["pages"][0]["blocks"]

        self.assertEqual(len(blocks), 2)

    def test_keeps_multiple_fragments_in_separate_columns(self):
        fragments = [
            make_fragment("Texto", 10, 10, 60, 20),
            make_fragment("izquierdo", 65, 10, 120, 20),
            make_fragment("Texto", 200, 10, 250, 20),
            make_fragment("derecho", 255, 10, 310, 20)
        ]

        result = self.reconstructor.reconstruct(fragments)
        blocks = result[0]["pages"][0]["blocks"]

        self.assertEqual(len(blocks), 2)

        self.assertEqual(blocks[0]["lines"][0]["text"], "Texto izquierdo")
        self.assertEqual(blocks[1]["lines"][0]["text"], "Texto derecho")

    def test_groups_nearby_lines_in_same_block(self):
        fragments = [
            make_fragment("Primera", 10, 10, 70, 20),
            make_fragment("Segunda", 10, 30, 70, 40)
        ]

        result = self.reconstructor.reconstruct(fragments)
        blocks = result[0]["pages"][0]["blocks"]

        self.assertEqual(len(blocks), 1)
        self.assertEqual(
            blocks[0]["text"],
            "Primera\nSegunda"
        )

    def test_separates_lines_with_large_vertical_gap(self):
        fragments = [
            make_fragment("Primer bloque", 10, 10, 100, 20),
            make_fragment("Segundo bloque", 10, 60, 110, 70)
        ]

        result = self.reconstructor.reconstruct(fragments)
        blocks = result[0]["pages"][0]["blocks"]

        self.assertEqual(len(blocks), 2)

    def test_does_not_mix_documents_or_pages(self):
        fragments = [
            make_fragment("Documento B", 10, 10, 100, 20,
                          source_pdf="b.pdf"),
            make_fragment("Página 2", 10, 10, 100, 20,
                          page_number=2),
            make_fragment("Documento A", 10, 10, 100, 20)
        ]

        result = self.reconstructor.reconstruct(fragments)

        self.assertEqual(len(result), 2)

        document_a = next(
            document for document in result
            if document["source_pdf"] == "prueba.pdf"
        )

        self.assertEqual(
            [page["page_number"] for page in document_a["pages"]],
            [1, 2]
        )

    def test_preserves_original_fragments_without_modification(self):
        fragment = make_fragment("Texto", 10, 10, 60, 20)
        original = fragment.copy()
        original_coordinates = [
            point.copy() for point in fragment["coordinates"]
        ]

        result = self.reconstructor.reconstruct([fragment])
        reconstructed = (
            result[0]["pages"][0]["blocks"][0]["lines"][0]["fragments"][0]
        )

        self.assertIs(reconstructed, fragment)
        self.assertEqual(fragment, original)
        self.assertEqual(fragment["coordinates"], original_coordinates)

    def test_groups_fragments_with_vertical_offset(self):
        fragments = [
            make_fragment("Primera", 10, 10, 70, 20),
            make_fragment("segunda", 75, 12, 140, 22)
        ]

        result = self.reconstructor.reconstruct(fragments)
        lines = result[0]["pages"][0]["blocks"][0]["lines"]

        self.assertEqual(len(lines), 1)
        self.assertEqual(lines[0]["text"], "Primera segunda")

    def test_groups_fragments_with_different_heights(self):
        fragments = [
        make_fragment("Texto", 10, 10, 70, 20),
        make_fragment("continúa", 75, 7, 140, 25)
        ]

        result = self.reconstructor.reconstruct(fragments)
        lines = result[0]["pages"][0]["blocks"][0]["lines"]

        self.assertEqual(len(lines), 1)
        self.assertEqual(lines[0]["text"], "Texto continúa")

    def test_does_not_merge_close_but_separate_lines(self):
        fragments = [
        make_fragment("Primera línea", 10, 10, 100, 20),
        make_fragment("Segunda línea", 10, 24, 100, 34)
        ]

        result = self.reconstructor.reconstruct(fragments)
        lines = result[0]["pages"][0]["blocks"][0]["lines"]

        self.assertEqual(len(lines), 2)

if __name__ == "__main__":
    unittest.main()