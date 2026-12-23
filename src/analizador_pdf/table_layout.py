def _sorted_centers(floor_centers: list[float]) -> list[float]:
    """Valida y ordena los centros verticales de los pisos."""
    if not floor_centers:
        raise ValueError("Se necesita al menos un piso.")

    centers = sorted(floor_centers)

    if len(set(centers)) != len(centers):
        raise ValueError("Los centros de los pisos no pueden repetirse.")

    return centers


def calculate_table_bounds(
    header_end_y: float,
    floor_centers: list[float],
    section_end_y: float | None = None
) -> dict:
    """
    Calcula los límites verticales del cuerpo de una tabla.

    El límite superior se sitúa entre el final del encabezado
    y el centro del primer piso.

    El límite inferior se calcula entre el último piso y el final
    de la sección. Si no existe ese final, se extrapola usando
    la separación entre los dos últimos pisos.
    """
    centers = _sorted_centers(floor_centers)

    if centers[0] <= header_end_y:
        raise ValueError(
            "El primer piso debe estar debajo del encabezado."
        )

    table_top = (header_end_y + centers[0]) / 2

    if section_end_y is not None:
        if section_end_y <= centers[-1]:
            raise ValueError(
                "El final de la sección debe estar debajo del último piso."
            )

        table_bottom = (centers[-1] + section_end_y) / 2

    else:
        if len(centers) < 2:
            raise ValueError(
                "Se necesitan al menos dos pisos si no hay final de sección."
            )

        last_gap = centers[-1] - centers[-2]
        table_bottom = centers[-1] + last_gap / 2

    return {
        "top": table_top,
        "bottom": table_bottom
    }


def calculate_row_bounds(
    floor_centers: list[float],
    table_top: float,
    table_bottom: float
) -> list[dict]:
    """
    Calcula los límites de cada fila mediante puntos medios
    entre los centros de los pisos consecutivos.
    """
    centers = _sorted_centers(floor_centers)

    if table_top >= centers[0]:
        raise ValueError(
            "El límite superior debe estar antes del primer piso."
        )

    if table_bottom <= centers[-1]:
        raise ValueError(
            "El límite inferior debe estar después del último piso."
        )

    rows = []

    for index, center in enumerate(centers):
        row_top = (
            table_top
            if index == 0
            else (centers[index - 1] + center) / 2
        )

        row_bottom = (
            table_bottom
            if index == len(centers) - 1
            else (center + centers[index + 1]) / 2
        )

        rows.append({
            "center_y": center,
            "top": row_top,
            "bottom": row_bottom
        })

    return rows


def assign_fragments_to_rows(
    fragments: list[dict],
    rows: list[dict]
) -> list[dict]:
    """
    Asigna fragmentos OCR a filas según su centro vertical.

    Conserva los fragmentos originales y los ordena de izquierda
    a derecha mediante bbox.x_min.
    """
    assigned_rows = []

    for row in rows:
        row_fragments = [
            fragment
            for fragment in fragments
            if row["top"] <= fragment["bbox"]["center_y"] < row["bottom"]
        ]

        row_fragments.sort(
            key=lambda fragment: fragment["bbox"]["x_min"]
        )

        assigned_rows.append({
            "center_y": row["center_y"],
            "top": row["top"],
            "bottom": row["bottom"],
            "fragments": row_fragments
        })

    return assigned_rows

from statistics import median


def detect_columns(
    fragments: list[dict],
    tolerance: float = 20.0
) -> list[dict]:
    """Agrupa fragmentos OCR seg?n la alineaci?n horizontal de x_min."""
    if tolerance <= 0:
        raise ValueError("La tolerancia debe ser mayor que cero.")

    if not fragments:
        return []

    ordered = sorted(
        fragments,
        key=lambda fragment: fragment["bbox"]["x_min"]
    )

    columns = []

    for fragment in ordered:
        x_min = fragment["bbox"]["x_min"]

        if not columns:
            columns.append({
                "x_values": [x_min],
                "fragments": [fragment],
            })
            continue

        current = columns[-1]
        reference_x = median(current["x_values"])

        if abs(x_min - reference_x) <= tolerance:
            current["x_values"].append(x_min)
            current["fragments"].append(fragment)
        else:
            columns.append({
                "x_values": [x_min],
                "fragments": [fragment],
            })

    return [
        {
            "center_x": median(column["x_values"]),
            "fragments": column["fragments"],
        }
        for column in columns
    ]




def assign_fragments_to_columns(
    fragments: list[dict],
    columns: list[dict]
) -> list[dict]:
    """
    Asigna fragmentos a columnas usando los puntos medios
    entre los centros horizontales detectados.

    Las columnas deben estar ordenadas de izquierda a derecha.
    Los fragmentos se conservan sin modificarlos.
    """
    if not columns:
        if fragments:
            raise ValueError("Se necesitan columnas para asignar fragmentos.")
        return []

    centers = [column["center_x"] for column in columns]

    if centers != sorted(centers):
        raise ValueError("Las columnas deben estar ordenadas de izquierda a derecha.")

    if len(set(centers)) != len(centers):
        raise ValueError("Los centros de las columnas no pueden repetirse.")

    assigned = [[] for _ in columns]
    boundaries = [
        (centers[index] + centers[index + 1]) / 2
        for index in range(len(centers) - 1)
    ]

    for fragment in fragments:
        x_min = fragment["bbox"]["x_min"]
        column_index = 0

        for boundary in boundaries:
            if x_min >= boundary:
                column_index += 1
            else:
                break

        assigned[column_index].append(fragment)

    result = []

    for index, column_fragments in enumerate(assigned):
        column_fragments.sort(
            key=lambda fragment: (
                fragment["bbox"].get("y_min", 0),
                fragment["bbox"]["x_min"]
            )
        )

        result.append({
            "center_x": centers[index],
            "fragments": column_fragments
        })

    return result
