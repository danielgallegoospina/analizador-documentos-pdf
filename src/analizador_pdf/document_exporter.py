from pathlib import Path

def reconstructed_documents_to_text(documents: list[dict]) -> str:
    """
    Convierte documentos reconstruidos en una transcripción TXT.

    Conserva el orden de documentos, páginas, bloques y líneas.
    """
    document_texts = []
    for document in documents:
        sections = [f"Documento: {document['source_pdf']}"]
        for page in document["pages"]:
            page_sections = [
                f"Página {page['page_number']}"
            ]
            for block in page["blocks"]:
                block_text = "\n".join(
                    line["text"]
                    for line in block["lines"]
                )
                if block_text:
                    page_sections.append(block_text)
            page_text = page_sections[0]
            if len(page_sections) > 1:
                page_text += "\n" + "\n\n".join(page_sections[1:])
            sections.append(page_text)
        document_texts.append("\n\n".join(sections))
    return "\n\n".join(document_texts)

def write_text_file(text: str, output_path: str | Path) -> Path:
    """
    Escribe texto UTF-8 sin sobrescribir archivos existentes.
    """
    path = Path(output_path)
    with path.open("x", encoding="utf-8", newline="\n") as file:
        file.write(text)
    return path