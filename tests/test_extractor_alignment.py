import sys
import unittest

sys.path.insert(0, "src")

from analizador_pdf.extractor import reconstruct_rows


class TestExtractorAlignment(unittest.TestCase):

    def test_groups_fragments_with_vertical_offset(self):
        fragments = [
            {
                "source_pdf": "tabla.pdf",
                "page_number": 1,
                "text": "MATRICULA",
                "confidence": 0.99,
                "coordinates": [
                    [100, 10], [200, 10],
                    [200, 20], [100, 20]
                ]
            },
            {
                "source_pdf": "tabla.pdf",
                "page_number": 1,
                "text": "020-210868",
                "confidence": 0.98,
                "coordinates": [
                    [220, 12], [300, 12],
                    [300, 22], [220, 22]
                ]
            },
            {
                "source_pdf": "tabla.pdf",
                "page_number": 1,
                "text": "TORRE 1",
                "confidence": 0.99,
                "coordinates": [
                    [100, 35], [180, 35],
                    [180, 45], [100, 45]
                ]
            }
        ]

        rows = reconstruct_rows(fragments)

        self.assertEqual(len(rows), 2)
        self.assertEqual(
            rows[0]["text"],
            "MATRICULA 020-210868"
        )
        self.assertEqual(rows[1]["text"], "TORRE 1")


if __name__ == "__main__":
    unittest.main()
