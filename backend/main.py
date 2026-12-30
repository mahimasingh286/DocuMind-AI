
from pathlib import Path
from datetime import datetime, timezone
import sqlite3
import json
from uuid import uuid4

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.config import MAX_FILE_SIZE
from backend.rag.loader import load_document
from backend.rag.chunker import split_text
from backend.rag.vector_store import store_chunks, delete_document
from backend.rag.retriever import retrieve_documents
from backend.rag.generator import generate_answer


# --------------------------------------------------
# FASTAPI APPLICATION
# --------------------------------------------------

app = FastAPI(
    title="DocuMind AI",
    description="AI-powered RAG Document Assistant",
    version="1.0.0"
)

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"
DATABASE_PATH = BASE_DIR / "documind.db"


# --------------------------------------------------
# DATABASE CONNECTION
# --------------------------------------------------

def get_db_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


# --------------------------------------------------
# INITIALIZE DATABASE
# --------------------------------------------------

def initialize_database():

    with get_db_connection() as connection:

        # Documents table
        connection.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                document_id TEXT PRIMARY KEY,
                filename TEXT NOT NULL,
                uploaded_at TEXT NOT NULL,
                chunks_stored INTEGER NOT NULL
            )
        """)

        # Conversations table
        connection.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                conversation_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                document_ids TEXT NOT NULL DEFAULT '[]',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        # Messages table
        connection.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                message_id TEXT PRIMARY KEY,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (conversation_id)
                REFERENCES conversations(conversation_id)
                ON DELETE CASCADE
            )
        """)


initialize_database()


# --------------------------------------------------
# DATABASE HELPER FUNCTIONS
# --------------------------------------------------

def save_document(document_id, filename, chunks_stored):

    uploaded_at = datetime.now(timezone.utc).isoformat()

    with get_db_connection() as connection:

        connection.execute(
            """
            INSERT INTO documents
            (document_id, filename, uploaded_at, chunks_stored)
            VALUES (?, ?, ?, ?)
            """,
            (document_id, filename, uploaded_at, chunks_stored)
        )


def save_message(conversation_id, role, content):

    message_id = str(uuid4())
    created_at = datetime.now(timezone.utc).isoformat()

    with get_db_connection() as connection:

        connection.execute(
            """
            INSERT INTO messages
            (message_id, conversation_id, role, content, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                message_id,
                conversation_id,
                role,
                content,
                created_at
            )
        )


# --------------------------------------------------
# REQUEST MODELS
# --------------------------------------------------

class ChatRequest(BaseModel):

    conversation_id: str

    question: str = Field(
        min_length=1,
        max_length=2000
    )


class ConversationRequest(BaseModel):

    document_ids: list[str] = Field(
        default_factory=list,
        max_length=20
    )


# --------------------------------------------------
# HEALTH CHECK
# --------------------------------------------------

@app.get("/health")
def health_check():

    return {
        "status": "healthy",
        "message": "DocuMind AI backend is running"
    }


# --------------------------------------------------
# UPLOAD DOCUMENT
# --------------------------------------------------

@app.post("/upload")
async def upload_document(file: UploadFile = File(...)):

    allowed_extensions = [".pdf", ".docx", ".txt"]

    filename = file.filename or ""

    extension = filename.lower().rsplit(".", 1)

    if len(extension) != 2 or f".{extension[-1]}" not in allowed_extensions:

        raise HTTPException(
            status_code=400,
            detail="Only PDF, DOCX and TXT files are supported."
        )

    content = await file.read(MAX_FILE_SIZE + 1)

    if len(content) > MAX_FILE_SIZE:

        raise HTTPException(
            status_code=413,
            detail="File size exceeds the 15 MB limit."
        )

    document_id = None

    try:

        pages = load_document(content, filename)

        chunks = split_text(pages, filename)

        if not chunks:
            raise ValueError("No readable text found in the document.")

        document_id = str(uuid4())

        result = store_chunks(chunks, document_id)

        save_document(
            document_id=document_id,
            filename=filename,
            chunks_stored=result["chunks_stored"]
        )

        return {
            "message": "Document uploaded successfully",
            "document_id": document_id,
            "filename": filename,
            **result
        }

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception as error:

        if document_id:

            try:
                delete_document(document_id)
            except Exception:
                pass

        raise HTTPException(
            status_code=500,
            detail=f"Document processing failed: {str(error)}"
        )


# --------------------------------------------------
# GET ALL DOCUMENTS
# --------------------------------------------------

@app.get("/documents")
def get_documents():

    try:

        with get_db_connection() as connection:

            rows = connection.execute(
                """
                SELECT document_id, filename, uploaded_at, chunks_stored
                FROM documents
                ORDER BY uploaded_at DESC
                """
            ).fetchall()

        return {
            "documents": [dict(row) for row in rows],
            "total": len(rows)
        }

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=f"Unable to retrieve documents: {str(error)}"
        )


# --------------------------------------------------
# DELETE DOCUMENT
# --------------------------------------------------

@app.delete("/documents/{document_id}")
def remove_document(document_id: str):

    try:

        with get_db_connection() as connection:

            existing = connection.execute(
                "SELECT filename FROM documents WHERE document_id = ?",
                (document_id,)
            ).fetchone()

        if existing is None:

            raise HTTPException(
                status_code=404,
                detail="Document not found."
            )

        # Remove document chunks from ChromaDB
        delete_document(document_id)

        # Remove document from SQLite
        with get_db_connection() as connection:

            connection.execute(
                "DELETE FROM documents WHERE document_id = ?",
                (document_id,)
            )

            # Remove deleted document IDs from conversations
            conversations = connection.execute(
                "SELECT conversation_id, document_ids FROM conversations"
            ).fetchall()

            for conversation in conversations:

                ids = json.loads(conversation["document_ids"])

                if document_id in ids:

                    ids.remove(document_id)

                    connection.execute(
                        """
                        UPDATE conversations
                        SET document_ids = ?
                        WHERE conversation_id = ?
                        """,
                        (
                            json.dumps(ids),
                            conversation["conversation_id"]
                        )
                    )

        return {
            "message": "Document deleted successfully",
            "document_id": document_id
        }

    except HTTPException:
        raise

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=f"Unable to delete document: {str(error)}"
        )


# --------------------------------------------------
# CREATE NEW CONVERSATION
# --------------------------------------------------

@app.post("/conversations")
def create_conversation(request: ConversationRequest):

    try:

        # Validate selected document IDs
        with get_db_connection() as connection:

            for document_id in request.document_ids:

                existing = connection.execute(
                    "SELECT document_id FROM documents WHERE document_id = ?",
                    (document_id,)
                ).fetchone()

                if existing is None:

                    raise HTTPException(
                        status_code=404,
                        detail=f"Document not found: {document_id}"
                    )

        conversation_id = str(uuid4())

        current_time = datetime.now(timezone.utc).isoformat()

        with get_db_connection() as connection:

            connection.execute(
                """
                INSERT INTO conversations
                (
                    conversation_id,
                    title,
                    document_ids,
                    created_at,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    conversation_id,
                    "New Chat",
                    json.dumps(request.document_ids),
                    current_time,
                    current_time
                )
            )

        return {
            "message": "Conversation created successfully",
            "conversation_id": conversation_id,
            "title": "New Chat",
            "document_ids": request.document_ids
        }

    except HTTPException:
        raise

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=f"Unable to create conversation: {str(error)}"
        )


# --------------------------------------------------
# GET ALL CONVERSATIONS
# --------------------------------------------------

@app.get("/conversations")
def get_conversations():

    try:

        with get_db_connection() as connection:

            rows = connection.execute(
                """
                SELECT
                    conversation_id,
                    title,
                    document_ids,
                    created_at,
                    updated_at
                FROM conversations
                ORDER BY updated_at DESC
                """
            ).fetchall()

        conversations = []

        for row in rows:

            conversation = dict(row)

            conversation["document_ids"] = json.loads(
                conversation["document_ids"]
            )

            conversations.append(conversation)

        return {
            "conversations": conversations,
            "total": len(conversations)
        }

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=f"Unable to retrieve conversations: {str(error)}"
        )


# --------------------------------------------------
# GET ONE CONVERSATION WITH MESSAGES
# --------------------------------------------------

@app.get("/conversations/{conversation_id}")
def get_conversation(conversation_id: str):

    try:

        with get_db_connection() as connection:

            conversation = connection.execute(
                """
                SELECT *
                FROM conversations
                WHERE conversation_id = ?
                """,
                (conversation_id,)
            ).fetchone()

            if conversation is None:

                raise HTTPException(
                    status_code=404,
                    detail="Conversation not found."
                )

            messages = connection.execute(
                """
                SELECT message_id, role, content, created_at
                FROM messages
                WHERE conversation_id = ?
                ORDER BY created_at ASC, rowid ASC
                """,
                (conversation_id,)
            ).fetchall()

        result = dict(conversation)

        result["document_ids"] = json.loads(
            result["document_ids"]
        )

        result["messages"] = [
            dict(message) for message in messages
        ]

        return result

    except HTTPException:
        raise

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=f"Unable to retrieve conversation: {str(error)}"
        )


# --------------------------------------------------
# DELETE CONVERSATION
# --------------------------------------------------

@app.delete("/conversations/{conversation_id}")
def delete_conversation(conversation_id: str):

    try:

        with get_db_connection() as connection:

            existing = connection.execute(
                """
                SELECT conversation_id
                FROM conversations
                WHERE conversation_id = ?
                """,
                (conversation_id,)
            ).fetchone()

            if existing is None:

                raise HTTPException(
                    status_code=404,
                    detail="Conversation not found."
                )

            connection.execute(
                "DELETE FROM messages WHERE conversation_id = ?",
                (conversation_id,)
            )

            connection.execute(
                "DELETE FROM conversations WHERE conversation_id = ?",
                (conversation_id,)
            )

        return {
            "message": "Conversation deleted successfully",
            "conversation_id": conversation_id
        }

    except HTTPException:
        raise

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=f"Unable to delete conversation: {str(error)}"
        )


# --------------------------------------------------
# CHAT WITH DOCUMENTS
# --------------------------------------------------

@app.post("/chat")
def chat(request: ChatRequest):

    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty."
        )

    try:

        with get_db_connection() as connection:

            conversation = connection.execute(
                """
                SELECT *
                FROM conversations
                WHERE conversation_id = ?
                """,
                (request.conversation_id,)
            ).fetchone()

        if conversation is None:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found."
            )

        document_ids = json.loads(conversation["document_ids"])

        if not document_ids:
            raise HTTPException(
                status_code=400,
                detail="No documents selected for this conversation."
            )

        save_message(
            request.conversation_id,
            "user",
            question
        )

        retrieved_chunks = retrieve_documents(
            question=question,
            document_ids=document_ids,
            top_k=5
        )

        result = generate_answer(
            question,
            retrieved_chunks
        )

        # Extract the actual answer text
        if isinstance(result, dict):
            answer = result.get("answer", "")
            sources = result.get("sources", [])
        else:
            answer = str(result)
            sources = []

        # Ensure answer is a string
        if isinstance(answer, dict):
            answer = (
                answer.get("content")
                or answer.get("text")
                or answer.get("message")
                or str(answer)
            )

        if not isinstance(answer, str):
            answer = str(answer)

        if not answer:
            answer = "No answer was generated."

        save_message(
            request.conversation_id,
            "assistant",
            answer
        )

        current_time = datetime.now(timezone.utc).isoformat()

        title = conversation["title"]

        if title == "New Chat":
            title = question[:50]

        with get_db_connection() as connection:

            connection.execute(
                """
                UPDATE conversations
                SET title = ?, updated_at = ?
                WHERE conversation_id = ?
                """,
                (
                    title,
                    current_time,
                    request.conversation_id
                )
            )

        return {
            "conversation_id": request.conversation_id,
            "answer": answer,
            "sources": sources
        }

    except HTTPException:
        raise

    except Exception as error:

        print("CHAT ERROR:", repr(error))

        raise HTTPException(
            status_code=500,
            detail=f"Answer generation failed: {str(error)}"
        )



# --------------------------------------------------
# SERVE FRONTEND
# Keep this at the bottom
# --------------------------------------------------

app.mount(
    "/",
    StaticFiles(directory=str(FRONTEND_DIR), html=True),
    name="frontend"
)
