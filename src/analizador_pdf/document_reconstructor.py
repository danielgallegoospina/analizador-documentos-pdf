
from statistics import median

from analizador_pdf.extractor import _get_bounding_box


class DocumentReconstructor:
    """Reconstruye fragmentos OCR en páginas, bloques y líneas."""

    def __init__(
        self,
        line_vertical_tolerance: float = 0.35,
        line_horizontal_tolerance: float = 3.0,
        block_vertical_tolerance: float = 1.8,
        block_horizontal_tolerance: float = 3.0
    ):
        tolerances = (
            line_vertical_tolerance,
            line_horizontal_tolerance,
            block_vertical_tolerance,
            block_horizontal_tolerance
        )

        if any(value < 0 for value in tolerances):
            raise ValueError("Las tolerancias no pueden ser negativas.")

        self.line_vertical_tolerance = line_vertical_tolerance
        self.line_horizontal_tolerance = line_horizontal_tolerance
        self.block_vertical_tolerance = block_vertical_tolerance
        self.block_horizontal_tolerance = block_horizontal_tolerance

    def reconstruct(self, ocr_results: list[dict]) -> list[dict]:
        """Devuelve documentos reconstruidos a partir de fragmentos OCR."""

        grouped = {}

        for index, fragment in enumerate(ocr_results):
            source_pdf = fragment["source_pdf"]
            page_number = fragment["page_number"]

            key = (source_pdf, page_number)

            grouped.setdefault(key, []).append({
                "original_index": index,
                "fragment": fragment,
                "bbox": _get_bounding_box(fragment["coordinates"])
            })

        documents = {}

        for (source_pdf, page_number), fragments in grouped.items():
            lines = self._build_lines(fragments)
            blocks = self._build_blocks(lines)

            document = documents.setdefault(source_pdf, {
                "source_pdf": source_pdf,
                "pages": []
            })

            document["pages"].append({
                "page_number": page_number,
                "blocks": blocks
            })

        result = list(documents.values())

        for document in result:
            document["pages"].sort(
                key=lambda page: page["page_number"]
            )

        return result

    def _build_lines(self, fragments: list[dict]) -> list[dict]:
        """Agrupa fragmentos de una misma línea y los ordena horizontalmente."""

        lines = []

        for item in sorted(
            fragments,
            key=lambda fragment: (
                fragment["bbox"]["center_y"],
                fragment["bbox"]["x_min"]
            )
        ):
            candidates = []

            for line in lines:
                if self._belongs_to_line(item, line):
                    distance = abs(
                        item["bbox"]["center_y"] - line["center_y"]
                    )
                    candidates.append((distance, line))

            if candidates:
                _, selected_line = min(
                    candidates,
                    key=lambda candidate: candidate[0]
                )
                selected_line["fragments"].append(item)
                self._update_line_bounds(selected_line)
            else:
                lines.append({
                    "fragments": [item],
                    "center_y": item["bbox"]["center_y"],
                    "bbox": item["bbox"].copy()
                })

        for line in lines:
            line["fragments"].sort(
                key=lambda item: item["bbox"]["x_min"]
            )

            line["text"] = " ".join(
                item["fragment"]["text"].strip()
                for item in line["fragments"]
            )

            line["fragments"] = [
                item["fragment"] for item in line["fragments"]
            ]

        return sorted(
            lines,
            key=lambda line: (
                line["bbox"]["y_min"],
                line["bbox"]["x_min"]
            )
        )

    def _belongs_to_line(self, fragment: dict, line: dict) -> bool:
        """Comprueba alineación vertical y proximidad horizontal."""

        box = fragment["bbox"]
        line_box = line["bbox"]

        vertical_overlap = max(
            0,
            min(box["y_max"], line_box["y_max"])
            - max(box["y_min"], line_box["y_min"])
        )

        smaller_height = min(box["height"], line_box["height"])

        if smaller_height <= 0:
            return False

        overlap_ratio = vertical_overlap / smaller_height

        center_distance = abs(
            box["center_y"] - line["center_y"]
        )

        max_height = max(box["height"], line_box["height"])

        vertically_aligned = (
            overlap_ratio >= 0.5
            or center_distance <= self.line_vertical_tolerance * max_height
        )

        if not vertically_aligned:
            return False

        horizontal_gap = max(
            0,
            box["x_min"] - line_box["x_max"],
            line_box["x_min"] - box["x_max"]
        )

        return horizontal_gap <= (
            self.line_horizontal_tolerance * max_height
        )

    @staticmethod
    def _update_line_bounds(line: dict) -> None:
        """Actualiza los límites geométricos de una línea."""

        boxes = [
            item["bbox"] for item in line["fragments"]
        ]

        line["bbox"] = {
            "x_min": min(box["x_min"] for box in boxes),
            "x_max": max(box["x_max"] for box in boxes),
            "y_min": min(box["y_min"] for box in boxes),
            "y_max": max(box["y_max"] for box in boxes),
            "center_y": median(
                box["center_y"] for box in boxes
            ),
            "height": max(box["y_max"] for box in boxes)
            - min(box["y_min"] for box in boxes)
        }

        line["center_y"] = line["bbox"]["center_y"]

    def _build_blocks(self, lines: list[dict]) -> list[dict]:
        """Agrupa líneas próximas sin clasificarlas como párrafos."""

        if not lines:
            return []

        heights = [
            line["bbox"]["height"]
            for line in lines
            if line["bbox"]["height"] > 0
        ]

        reference_height = median(heights) if heights else 1

        blocks = []

        for line in lines:
            if not blocks:
                blocks.append({"lines": [line]})
                continue

            previous_line = blocks[-1]["lines"][-1]

            vertical_gap = (
                line["bbox"]["y_min"]
                - previous_line["bbox"]["y_max"]
            )

            horizontal_gap = max(
                0,
                line["bbox"]["x_min"] - previous_line["bbox"]["x_max"],
                previous_line["bbox"]["x_min"] - line["bbox"]["x_max"]
            )

            same_vertical_block = (
                vertical_gap
                <= self.block_vertical_tolerance * reference_height
            )

            same_horizontal_region = (
                horizontal_gap
                <= self.block_horizontal_tolerance * reference_height
            )

            if same_vertical_block and same_horizontal_region:
                blocks[-1]["lines"].append(line)
            else:
                blocks.append({"lines": [line]})

        for block in blocks:
            block["text"] = "\n".join(
                line["text"] for line in block["lines"]
            )

        return blocks
