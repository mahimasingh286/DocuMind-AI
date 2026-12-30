
import importlib
from uuid import uuid4

try:
    chromadb = importlib.import_module("chromadb")
except ImportError as exc:
    raise ImportError(
        'ChromaDB is required. Install it with "pip install chromadb".'
    ) from exc

from backend.config import (
    CHROMA_PATH,
    COLLECTION_NAME
)

from backend.rag.embeddings import generate_embeddings


client = chromadb.PersistentClient(
    path=str(CHROMA_PATH)
)

collection = client.get_or_create_collection(
    name=COLLECTION_NAME,
    metadata={
        "hnsw:space": "cosine"
    }
)


def store_chunks(chunks, document_id):
    """
    Generate embeddings and store document chunks.
    """

    if not chunks:
        raise ValueError("No chunks available to store.")

    texts = [chunk["text"] for chunk in chunks]

    embeddings = generate_embeddings(texts)

    ids = [str(uuid4()) for _ in chunks]

    metadatas = []

    for chunk in chunks:

        metadata = chunk["metadata"].copy()

        metadata["document_id"] = document_id

        metadatas.append(metadata)

    collection.add(
        ids=ids,
        documents=texts,
        embeddings=embeddings,
        metadatas=metadatas
    )

    return {
        "document_id": document_id,
        "chunks_stored": len(chunks)
    }


def delete_document(document_id):
    """
    Delete all chunks belonging to a document.
    """

    collection.delete(
        where={
            "document_id": document_id
        }
    )

    return True
