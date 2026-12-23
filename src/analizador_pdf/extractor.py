from collections import defaultdict
from statistics import median

from analizador_pdf.table_layout import (
    calculate_table_bounds,
    calculate_row_bounds,
    assign_fragments_to_rows,
    detect_columns,
    assign_fragments_to_columns,
)

def _normalize_cell_text(
    fragments: list[dict],
    horizontal_tolerance: float = 0.5,
    vertical_tolerance: float = 0.35
) -> str:
    """Une sufijos breves alineados debajo de una palabra."""
    normalized_parts = []
    previous_fragment = None

    for fragment in fragments:
        current_text = fragment["text"].strip()

        if not current_text:
            continue

        should_join = False

        if previous_fragment is not None:
            previous_text = previous_fragment["text"].strip()
            previous_box = previous_fragment["bbox"]
            current_box = fragment["bbox"]

            previous_height = previous_box["y_max"] - previous_box["y_min"]
            horizontal_difference = abs(
                current_box["x_min"] - previous_box["x_min"]
            )
            vertical_gap = current_box["y_min"] - previous_box["y_max"]

            previous_center_y = (
                previous_box["y_min"] + previous_box["y_max"]
            ) / 2
            current_center_y = (
                current_box["y_min"] + current_box["y_max"]
            ) / 2

            should_join = (
                current_text.isalpha()
                and len(current_text) <= 2
                and len(previous_text) >= 3
                and previous_text[-1].isalpha()
                and previous_height > 0
                and horizontal_difference
                    <= previous_height * horizontal_tolerance
                and -previous_height * 0.15 <= vertical_gap
                    <= previous_height * vertical_tolerance
                and current_center_y > previous_center_y
            )

        if should_join:
            normalized_parts[-1] += current_text
        else:
            normalized_parts.append(current_text)

        previous_fragment = fragment

    return " ".join(normalized_parts)


def _get_bounding_box(coordinates: list) -> dict:
    """Calcula los límites de un polígono de coordenadas OCR."""
    if not coordinates or len(coordinates) < 4:
        raise ValueError("El fragmento OCR no contiene un polígono válido.")
    x_values = [point[0] for point in coordinates]
    y_values = [point[1] for point in coordinates]
    x_min = min(x_values)
    x_max = max(x_values)
    y_min = min(y_values)
    y_max = max(y_values)
    return {
        "x_min": x_min,
        "x_max": x_max,
        "y_min": y_min,
        "y_max": y_max,
        "center_y": (y_min + y_max) / 2,
        "height": y_max - y_min,}

def _belongs_to_row(fragment_box: dict, row: dict, tolerance: float) -> bool:
    """Determina si un fragmento pertenece a una fila visual."""
    row_center = median(fragment["bbox"]["center_y"] for fragment in row["fragments"])
    row_height = median(fragment["bbox"]["height"] for fragment in row["fragments"])
    fragment_top = fragment_box["y_min"]
    fragment_bottom = fragment_box["y_max"]
    row_top = median(fragment["bbox"]["y_min"] for fragment in row["fragments"])
    row_bottom = median(fragment["bbox"]["y_max"] for fragment in row["fragments"])
    overlap = max(0, min(fragment_bottom, row_bottom) - max(fragment_top, row_top))
    smaller_height = min(fragment_box["height"], row_height)
    if smaller_height > 0:
        overlap_ratio = overlap / smaller_height
    else:
        overlap_ratio = 0
    center_distance = abs(fragment_box["center_y"] - row_center)
    allowed_distance = tolerance * max(fragment_box["height"], row_height)
    return overlap_ratio >= 0.5 or center_distance <= allowed_distance

def reconstruct_rows(ocr_results: list[dict], vertical_tolerance: float = 0.5) -> list[dict]:
    """
    Agrupa fragmentos OCR en filas visuales.

    Separa documentos y páginas, conserva los datos originales
    y ordena los fragmentos de cada fila de izquierda a derecha.
    """
    if vertical_tolerance < 0:
        raise ValueError("La tolerancia vertical no puede ser negativa.")
    pages = defaultdict(list)
    for result in ocr_results:
        page_key = (result["source_pdf"], result["page_number"])
        fragment = dict(result)
        fragment["bbox"] = _get_bounding_box(result["coordinates"])
        pages[page_key].append(fragment)
    reconstructed_rows = []
    for (source_pdf, page_number), fragments in pages.items():
        fragments.sort(key=lambda item: item["bbox"]["center_y"])
        rows = []
        for fragment in fragments:
            matching_rows = [
                row for row in rows
                if _belongs_to_row(fragment["bbox"], row, vertical_tolerance)]
            if matching_rows:
                selected_row = min(
                    matching_rows,
                    key=lambda row: abs(
                        fragment["bbox"]["center_y"]
                        - median(
                            item["bbox"]["center_y"]
                            for item in row["fragments"])))
                selected_row["fragments"].append(fragment)
            else:
                rows.append({"fragments": [fragment]})
        rows.sort(
            key=lambda row: min(
                item["bbox"]["y_min"] for item in row["fragments"]))
        for row in rows:
            row["fragments"].sort(key=lambda item: item["bbox"]["x_min"])
            reconstructed_rows.append({
                "source_pdf": source_pdf,
                "page_number": page_number,
                "text": " ".join(
                    fragment["text"].strip()
                    for fragment in row["fragments"]),
                "fragments": row["fragments"]})
    return reconstructed_rows


def reconstruct_table_rows(
    ocr_results: list[dict],
    floor_centers: list[float],
    header_end_y: float,
    section_end_y: float | None = None
) -> list[dict]:
    """
    Reconstruye las filas l?gicas de una tabla a partir de sus
    fragmentos OCR y de los centros verticales de sus pisos.

    Esta funci?n no detecta encabezados, torres ni pisos.
    Recibe esas referencias geom?tricas como datos de entrada.

    Solo admite fragmentos pertenecientes al mismo documento
    y p?gina. No modifica los resultados OCR originales.
    """
    if not ocr_results:
        return []

    page_contexts = {
        (result["source_pdf"], result["page_number"])
        for result in ocr_results
    }

    if len(page_contexts) != 1:
        raise ValueError(
            "Todos los fragmentos deben pertenecer al mismo documento y p?gina."
        )

    source_pdf, page_number = next(iter(page_contexts))

    fragments = []

    for result in ocr_results:
        fragment = dict(result)
        fragment["bbox"] = _get_bounding_box(result["coordinates"])
        fragments.append(fragment)

    table_bounds = calculate_table_bounds(
        header_end_y=header_end_y,
        floor_centers=floor_centers,
        section_end_y=section_end_y
    )

    row_bounds = calculate_row_bounds(
        floor_centers=floor_centers,
        table_top=table_bounds["top"],
        table_bottom=table_bounds["bottom"]
    )

    assigned_rows = assign_fragments_to_rows(
        fragments=fragments,
        rows=row_bounds
    )

    table_fragments = [
        fragment
        for row in assigned_rows
        for fragment in row["fragments"]
    ]

    table_columns = detect_columns(table_fragments)

    reconstructed_rows = []

    for row in assigned_rows:
        row_fragments = row["fragments"]

        row_columns = assign_fragments_to_columns(
            fragments=row_fragments,
            columns=table_columns
        )

        reconstructed_columns = []

        for column in row_columns:
            column_fragments = column["fragments"]

            reconstructed_columns.append({
                "center_x": column["center_x"],
                "text": _normalize_cell_text(column_fragments),
                "fragments": column_fragments
            })

        reconstructed_rows.append({
            "source_pdf": source_pdf,
            "page_number": page_number,
            "center_y": row["center_y"],
            "top": row["top"],
            "bottom": row["bottom"],
            "text": " ".join(
                fragment["text"].strip()
                for fragment in row_fragments
            ),
            "fragments": row_fragments,
            "columns": reconstructed_columns
        })

    return reconstructed_rows