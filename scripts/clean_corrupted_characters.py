import argparse
from pathlib import Path
import sys
import unicodedata


def is_corrupted_character(character: str) -> bool:
    """Identifica caracteres Unicode inequívocamente inválidos."""

    if character == "\uFFFD":
        return True

    if character in "\t\n\r":
        return False

    category = unicodedata.category(character)

    if category in {"Cc", "Cs"}:
        return True

    codepoint = ord(character)

    if 0xFDD0 <= codepoint <= 0xFDEF:
        return True

    if codepoint & 0xFFFF in {0xFFFE, 0xFFFF}:
        return True

    return False


def clean_corrupted_characters(text: str) -> tuple[str, int]:
    """Elimina exclusivamente caracteres Unicode inválidos."""

    cleaned_characters = []
    removed_count = 0

    for character in text:
        if is_corrupted_character(character):
            removed_count += 1
        else:
            cleaned_characters.append(character)

    return "".join(cleaned_characters), removed_count


def clean_file(
    source_path: str | Path,
    output_path: str | Path | None = None,
) -> tuple[Path, int]:
    """Limpia un TXT y escribe el resultado en un archivo independiente."""

    source_path = Path(source_path)

    if not source_path.is_file():
        raise FileNotFoundError(
            f"No se encontró el archivo de entrada: {source_path}"
        )

    if output_path is None:
        output_path = source_path.with_name(
            f"{source_path.stem}_limpio{source_path.suffix}"
        )
    else:
        output_path = Path(output_path)

    with source_path.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as file:
        original_text = file.read()

    cleaned_text, removed_count = clean_corrupted_characters(
        original_text
    )

    with output_path.open(
        "x",
        encoding="utf-8",
        newline="",
    ) as file:
        file.write(cleaned_text)

    return output_path, removed_count


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Elimina caracteres Unicode inválidos de un TXT."
    )

    parser.add_argument(
        "input",
        type=Path,
        help="Ruta del archivo TXT original.",
    )

    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="Ruta del archivo limpio. Si se omite, se genera junto al original.",
    )

    args = parser.parse_args(argv)

    try:
        output_path, removed_count = clean_file(
            args.input,
            args.output,
        )
    except OSError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    print("Limpieza completada.")
    print(f"Caracteres eliminados: {removed_count}")
    print(f"Archivo generado: {output_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())