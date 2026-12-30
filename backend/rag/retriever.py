
from backend.rag.embeddings import generate_single_embedding
from backend.rag.vector_store import collection


def retrieve_documents(
    question,
    document_ids=None,
    top_k=5
):
    """
    Retrieve relevant document chunks
    based on semantic similarity.
    """

    question_embedding = generate_single_embedding(
        question
    )

    query_arguments = {
        "query_embeddings": [question_embedding],
        "n_results": top_k,
        "include": [
            "documents",
            "metadatas",
            "distances"
        ]
    }

    if document_ids:
        query_arguments["where"] = {
            "document_id": {
                "$in": document_ids
            }
        }

    results = collection.query(**query_arguments)

    retrieved_chunks = []

    if results["documents"]:

        for index, document in enumerate(
            results["documents"][0]
        ):

            metadata = results["metadatas"][0][index]

            retrieved_chunks.append({
                "text": document,
                "source": metadata.get("source"),
                "page": metadata.get("page"),
                "document_id": metadata.get("document_id"),
                "distance": results["distances"][0][index]
            })

    return retrieved_chunks
