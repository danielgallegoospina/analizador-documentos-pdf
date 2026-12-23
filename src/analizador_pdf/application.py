import argparse
from pathlib import Path
import sys
from analizador_pdf.analyzer import analyze_pdf
from analizador_pdf.document_exporter import (
    reconstructed_documents_to_text,
    write_text_file,
)
from analizador_pdf.document_reconstructor import DocumentReconstructor
from analizador_pdf.ocr import create_ocr_engine
from analizador_pdf.drive_client import (
    create_drive_service,
    download_pdf_from_drive,
)

class ProcessingIssuesError(Exception):
    """Indica que el análisis no produjo una transcripción completa."""

    def __init__(self, report: dict):
        self.report = report
        super().__init__(
            f"El análisis terminó con {len(report['issues'])} incidencias."
        )

def process_pdf_to_txt(
    pdf_source: bytes | str | Path,
    output_dir: str | Path = "outputs",
    scale: float = 2.0,
    source_name: str | None = None,
) -> dict:
    """Procesa un PDF desde una ruta o desde bytes y genera un TXT."""
    if isinstance(pdf_source, bytes):
        if not source_name:
            raise ValueError(
                "Se necesita source_name cuando el PDF se recibe como bytes."
            )
        output_stem = Path(source_name).stem
        is_memory_source = True
    else:
        pdf_source = Path(pdf_source)
        if not pdf_source.is_file():
            raise FileNotFoundError(
                f"No se encontró el PDF: {pdf_source}"
            )
        output_stem = pdf_source.stem
        is_memory_source = False
    output_dir = Path(output_dir)
    # 1. Inicializar el motor OCR una sola vez.
    ocr_engine = create_ocr_engine()
    # 2. Analizar el documento.
    if is_memory_source:
        report = analyze_pdf(
            pdf_source,
            ocr_engine,
            scale=scale,
            source_name=source_name,
        )
    else:
        report = analyze_pdf(
            pdf_source,
            ocr_engine,
            scale=scale,
        )
    if report["issues"]:
        raise ProcessingIssuesError(report)
    # 3. Reconstruir el documento.
    reconstructor = DocumentReconstructor()
    documents = reconstructor.reconstruct(report["results"])
    # 4. Convertir la reconstrucción a texto.
    text = reconstructed_documents_to_text(documents)
    # 5. Escribir el TXT.
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{output_stem}_transcription.txt"
    write_text_file(text, output_path)
    return {
        "output_path": output_path,
        "report": report,
        "documents": documents,
    }

def process_drive_pdf_to_txt(
    file_id: str,
    source_name: str,
    output_dir: str | Path = "outputs",
    scale: float = 2.0,
) -> dict:
    """Descarga un PDF de Drive a memoria y genera su transcripción."""
    service = create_drive_service()
    pdf_bytes = download_pdf_from_drive(service, file_id)
    return process_pdf_to_txt(
        pdf_bytes,
        output_dir=output_dir,
        scale=scale,
        source_name=source_name,
    )

def main(argv=None) -> int:
    """Punto de entrada para ejecutar el procesamiento desde terminal."""
    parser = argparse.ArgumentParser(
        description="Procesa un PDF y genera su transcripción TXT."
    )
    parser.add_argument(
        "pdf_path",
        nargs="?",
        help="Ruta local del PDF.",
    )
    parser.add_argument(
        "--drive-file-id",
        help="Identificador del PDF almacenado en Google Drive.",
    )
    parser.add_argument(
        "--source-name",
        help="Nombre original del PDF almacenado en Drive.",
    )
    parser.add_argument(
        "--output-dir",
        default="outputs",
        help="Directorio donde se guardará el TXT.",
    )
    parser.add_argument(
        "--scale",
        type=float,
        default=2.0,
        help="Escala de renderizado de las páginas.",
    )
    args = parser.parse_args(argv)
    if args.drive_file_id and args.pdf_path:
        parser.error("Indica una ruta local o un ID de Drive, no ambos.")
    if args.drive_file_id and not args.source_name:
        parser.error("--source-name es obligatorio para archivos de Drive.")
    if args.source_name and not args.drive_file_id:
        parser.error("--source-name solo se utiliza con --drive-file-id.")
    if not args.drive_file_id and not args.pdf_path:
        parser.error("Debes indicar una ruta local o un ID de Drive.")
    try:
        if args.drive_file_id:
            result = process_drive_pdf_to_txt(
                file_id=args.drive_file_id,
                source_name=args.source_name,
                output_dir=args.output_dir,
                scale=args.scale,
            )
        else:
            result = process_pdf_to_txt(
                pdf_source=args.pdf_path,
                output_dir=args.output_dir,
                scale=args.scale,
            )
    except ProcessingIssuesError as error:
        print(
            "No se generó el TXT porque existen incidencias:",
            file=sys.stderr,
        )
        for issue in error.report["issues"]:
            print(
                f"Página {issue['page_number']} "
                f"[{issue['severity']}]: {issue['message']}",
                file=sys.stderr,
            )
        return 1
    except (FileNotFoundError, FileExistsError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    print("Procesamiento completado.")
    print(f"TXT generado: {result['output_path']}")
    print(f"Fragmentos obtenidos: {len(result['report']['results'])}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())