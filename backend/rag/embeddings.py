
import importlib

from backend.config import (
    OLLAMA_HOST,
    EMBEDDING_MODEL
)


def _get_ollama_client():
    try:
        ollama = importlib.import_module("ollama")
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "The 'ollama' Python package is required. Install it with 'pip install ollama'."
        ) from exc

    return ollama.Client(host=OLLAMA_HOST)


client = _get_ollama_client()


def generate_embeddings(texts):
    """
    Convert a list of text chunks into embeddings.
    """

    if not texts:
        return []

    response = client.embed(
        model=EMBEDDING_MODEL,
        input=texts
    )

    return response["embeddings"]


def generate_single_embedding(text):
    embeddings = generate_embeddings([text])

    return embeddings[0]
