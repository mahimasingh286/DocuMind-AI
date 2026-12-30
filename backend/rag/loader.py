
from io import BytesIO
from pathlib import Path

try:
    import pymupdf as fitz  # type: ignore[import-not-found]
except ImportError:
    import fitz  # type: ignore[import-not-found]
try:
    from docx import Document  # type: ignore[import-not-found]
except ImportError as exc:
    raise ImportError("The 'python-docx' package is required to load DOCX files.") from exc


def load_document(file_bytes: bytes, filename: str):
    """
    Extract text from PDF, DOCX or TXT.
    Returns a list of pages/sections with metadata.
    """

    extension = Path(filename).suffix.lower()
    pages = []

    if extension == ".pdf":

        pdf = fitz.open(
            stream=file_bytes,
            filetype="pdf"
        )

        for page_number, page in enumerate(pdf, start=1):
            text = page.get_text("text").strip()

            if text:
                pages.append({
                    "text": text,
                    "page": page_number
                })

        pdf.close()

    elif extension == ".docx":

        document = Document(BytesIO(file_bytes))

        text = "\n".join(
            paragraph.text
            for paragraph in document.paragraphs
            if paragraph.text.strip()
        )

        if text:
            pages.append({
                "text": text,
                "page": 1
            })

    elif extension == ".txt":

        text = file_bytes.decode(
            "utf-8-sig",
            errors="replace"
        ).strip()

        if text:
            pages.append({
                "text": text,
                "page": 1
            })

    else:
        raise ValueError("Unsupported file format.")

    if not pages:
        raise ValueError(
            "No readable text found in this document."
        )

    return pages
