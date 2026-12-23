import unittest

from analizador_pdf.extractor import reconstruct_table_rows


class TestReconstructTableRows(unittest.TestCase):

    def setUp(self):
        self.fragments = [
            {
                "source_pdf": "documento.pdf",
                "page_number": 8,
                "text": "APARTAMENTO",
                "confidence": 0.99,
                "coordinates": [
                    [180, 90], [300, 90], [300, 110], [180, 110]
                ]
            },
            {
                "source_pdf": "documento.pdf",
                "page_number": 8,
                "text": "101,102",
                "confidence": 0.98,
                "coordinates": [
                    [680, 95], [780, 95], [780, 115], [680, 115]
                ]
            },
            {
                "source_pdf": "documento.pdf",
                "page_number": 8,
                "text": "APARTAMENTO",
                "confidence": 0.99,
                "coordinates": [
                    [180, 190], [300, 190], [300, 210], [180, 210]
                ]
            },
            {
                "source_pdf": "documento.pdf",
                "page_number": 8,
                "text": "201,202",
                "confidence": 0.97,
                "coordinates": [
                    [680, 195], [780, 195], [780, 215], [680, 215]
                ]
            }
        ]

    def reconstruct(self, fragments=None, **kwargs):
        return reconstruct_table_rows(
            self.fragments if fragments is None else fragments,
            floor_centers=kwargs.get("floor_centers", [100, 200]),
            header_end_y=kwargs.get("header_end_y", 50),
            section_end_y=kwargs.get("section_end_y", 250)
        )

    def test_reconstructs_table_rows(self):
        rows = self.reconstruct()

        self.assertEqual(len(rows), 2)
        self.assertEqual(
            [row["text"] for row in rows],
            [
                "APARTAMENTO 101,102",
                "APARTAMENTO 201,202"
            ]
        )

    def test_preserves_source_and_page(self):
        rows = self.reconstruct()

        for row in rows:
            self.assertEqual(row["source_pdf"], "documento.pdf")
            self.assertEqual(row["page_number"], 8)

    def test_preserves_original_fragment_data(self):
        rows = self.reconstruct()
        fragment = rows[0]["fragments"][0]

        self.assertEqual(fragment["text"], "APARTAMENTO")
        self.assertEqual(fragment["confidence"], 0.99)
        self.assertIn("coordinates", fragment)
        self.assertIn("bbox", fragment)

    def test_does_not_modify_original_fragments(self):
        self.reconstruct()

        for fragment in self.fragments:
            self.assertNotIn("bbox", fragment)

    def test_rejects_fragments_from_different_pages(self):
        fragments = self.fragments.copy()
        fragments[-1] = {
            **fragments[-1],
            "page_number": 9
        }

        with self.assertRaises(ValueError):
            self.reconstruct(fragments)

    def test_rejects_fragments_from_different_documents(self):
        fragments = self.fragments.copy()
        fragments[-1] = {
            **fragments[-1],
            "source_pdf": "otro.pdf"
        }

        with self.assertRaises(ValueError):
            self.reconstruct(fragments)

    def test_excludes_fragments_outside_table(self):
        fragments = self.fragments + [
            {
                "source_pdf": "documento.pdf",
                "page_number": 8,
                "text": "ENCABEZADO",
                "confidence": 0.99,
                "coordinates": [
                    [100, 55], [200, 55], [200, 65], [100, 65]
                ]
            },
            {
                "source_pdf": "documento.pdf",
                "page_number": 8,
                "text": "PIE DE PAGINA",
                "confidence": 0.99,
                "coordinates": [
                    [100, 235], [250, 235], [250, 245], [100, 245]
                ]
            }
        ]

        rows = self.reconstruct(fragments)
        all_text = " ".join(row["text"] for row in rows)

        self.assertNotIn("ENCABEZADO", all_text)
        self.assertNotIn("PIE DE PAGINA", all_text)

    def test_supports_single_floor_with_section_end(self):
        rows = self.reconstruct(
            floor_centers=[100],
            section_end_y=150
        )

        self.assertEqual(len(rows), 1)
        self.assertEqual(
            rows[0]["text"],
            "APARTAMENTO 101,102"
        )

    def test_fragment_at_bottom_boundary_is_excluded(self):
        fragments = self.fragments + [
            {
                "source_pdf": "documento.pdf",
                "page_number": 8,
                "text": "FUERA",
                "confidence": 0.99,
                "coordinates": [
                    [100, 225], [200, 225], [200, 235], [100, 235]
                ]
            }
        ]

        rows = self.reconstruct(fragments)
        all_text = " ".join(row["text"] for row in rows)

        self.assertNotIn("FUERA", all_text)


if __name__ == "__main__":
    unittest.main()
