
from backend.config import CHUNK_SIZE, CHUNK_OVERLAP


def split_text(pages, filename):
    """
    Divide document text into overlapping chunks.
    Preserve original page information.
    """

    chunks = []

    for page_data in pages:

        text = page_data["text"]
        page_number = page_data["page"]

        start = 0

        while start < len(text):

            end = min(
                start + CHUNK_SIZE,
                len(text)
            )

            chunk_text = text[start:end].strip()

            if chunk_text:
                chunks.append({
                    "text": chunk_text,
                    "metadata": {
                        "source": filename,
                        "page": page_number
                    }
                })

            if end == len(text):
                break

            start = end - CHUNK_OVERLAP

    return chunks
