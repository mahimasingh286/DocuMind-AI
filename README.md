# DocuMind AI – Intelligent Document Question Answering System

An AI-powered document assistant that allows users to upload documents and ask questions about their content using Retrieval-Augmented Generation (RAG).

DocuMind AI extracts information from uploaded documents, converts the content into searchable vector embeddings, retrieves relevant information, and generates context-aware answers using a locally running Large Language Model (LLM).

---

## Project Overview

Reading and searching through lengthy documents can be time-consuming. DocuMind AI aims to simplify this process by providing an interactive question-answering system.

Users can upload PDF, DOCX, and TXT documents, ask questions in natural language, and receive answers based on the uploaded content.

The application uses Retrieval-Augmented Generation (RAG) to retrieve relevant document sections before generating an answer, helping keep responses grounded in the provided documents.

## Key Features

- **Multi-format Document Upload:** Supports PDF, DOCX, and TXT files.
- **Document Text Extraction:** Extracts readable content from uploaded documents.
- **Intelligent Text Chunking:** Divides extracted content into smaller sections for efficient retrieval.
- **Vector Embeddings:** Uses the Nomic embedding model to represent document content as vectors.
- **Semantic Search:** Retrieves relevant document sections based on the user's question.
- **AI-powered Question Answering:** Uses Gemma 3:4B through Ollama to generate answers from retrieved context.
- **Source References:** Returns relevant source document and page information with answers.
- **Conversation Management:** Allows users to create, view, and delete conversations.
- **Chat History:** Stores conversation messages using SQLite.
- **Interactive Web Interface:** Provides a simple interface for document uploads and asking questions.
- **REST API:** Uses FastAPI to connect the frontend with the RAG backend.

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | HTML, CSS, JavaScript |
| Backend | Python, FastAPI |
| AI Model | Gemma 3:4B |
| LLM Runtime | Ollama |
| Embedding Model | Nomic Embed Text |
| Vector Database | ChromaDB |
| Relational Database | SQLite |
| PDF Processing | PyMuPDF |
| DOCX Processing | python-docx |
| API Testing | FastAPI Swagger UI |
| Version Control | Git and GitHub |

## System Architecture

DocuMind AI follows a Retrieval-Augmented Generation architecture.

### 1. Document Processing Pipeline

1. The user uploads a document.
2. FastAPI receives and validates the file.
3. Text is extracted from the uploaded document.
4. Extracted text is divided into smaller chunks.
5. The embedding model converts chunks into vector representations.
6. ChromaDB stores the vectors along with document metadata.

### 2. Question Answering Pipeline

1. The user enters a question through the web interface.
2. The question is converted into an embedding.
3. ChromaDB searches for semantically relevant document chunks.
4. The retrieved content is passed to the Gemma 3:4B model.
5. The model generates an answer using the retrieved context.
6. The answer and relevant source information are returned to the frontend.
7. Conversation messages are stored in SQLite.

### Architecture Diagram

```mermaid
flowchart TD
    A[User] --> B[Frontend - HTML, CSS, JavaScript]
    B --> C[FastAPI Backend]

    C --> D[Document Upload]
    D --> E[Text Extraction]
    E --> F[Text Chunking]
    F --> G[Nomic Embeddings]
    G --> H[(ChromaDB)]

    B --> I[User Question]
    I --> C
    C --> J[Query Embedding]
    J --> K[Semantic Retrieval]
    H --> K

    K --> L[Retrieved Document Context]
    L --> M[Gemma 3:4B via Ollama]
    M --> N[Generated Answer]
    N --> B

    C --> O[(SQLite)]
    O --> P[Conversation and Message History]
```

## Project Structure

```text
DocuMind-AI/
│
├── backend/
│   ├── __init__.py
│   ├── main.py
│   ├── config.py
│   ├── requirements.txt
│   │
│   └── rag/
│       ├── __init__.py
│       ├── loader.py
│       ├── chunker.py
│       ├── embeddings.py
│       ├── vector_store.py
│       ├── retriever.py
│       └── generator.py
│
├── frontend/
│   ├── index.html
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── app.js
│
├── tests/
├── chroma_db/
├── .env
├── .env.example
├── .gitignore
├── documind.db
└── README.md
```

*Note: The structure above represents the intended project organization. Keep the actual folder and file names in your GitHub repository consistent with your working project.*

## Installation and Setup

### Prerequisites

Make sure the following are installed:

- Python 3.10 or above
- Git
- Visual Studio Code
- Ollama

### Step 1: Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd DocuMind-AI
```

### Step 2: Create a Virtual Environment

```powershell
python -m venv venv
```

Activate the environment on Windows:

```powershell
.\venv\Scripts\Activate.ps1
```

### Step 3: Install Dependencies

```powershell
pip install -r backend/requirements.txt
```

### Step 4: Install and Start Ollama Models

Install Ollama from:

https://ollama.com/

Pull the required language model:

```powershell
ollama pull gemma3:4b
```

Pull the embedding model:

```powershell
ollama pull nomic-embed-text
```

Make sure the Ollama service is running locally.

### Step 5: Configure Environment Variables

Create a `.env` file in the project root.

Example configuration:

```env
OLLAMA_HOST=http://localhost:11434
LLM_MODEL=gemma3:4b
EMBEDDING_MODEL=nomic-embed-text
```

### Step 6: Run the Application

From the `DocuMind-AI` project directory, execute:

```powershell
python -m uvicorn backend.main:app --reload
```

### Step 7: Open the Application

Frontend:

http://127.0.0.1:8000/

API documentation:

http://127.0.0.1:8000/docs

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/upload` | Upload a document |
| GET | `/documents` | Retrieve uploaded documents |
| GET | `/documents/{document_id}` | Retrieve document details |
| POST | `/conversations` | Create a conversation |
| GET | `/conversations` | Retrieve conversations |
| GET | `/conversations/{conversation_id}` | Retrieve a conversation and its messages |
| DELETE | `/conversations/{conversation_id}` | Delete a conversation |
| POST | `/chat` | Ask a question about selected documents |

For request and response details, open the FastAPI Swagger documentation at `/docs`.

## Why RAG?

Traditional language models generate responses from their learned knowledge. However, they may not know the contents of a user's private or newly uploaded documents.

Retrieval-Augmented Generation addresses this by retrieving relevant information from external documents and providing it as context to the language model.

DocuMind AI uses this approach to make document-based question answering more relevant and context-aware.

## Future Enhancements

- Conversational memory for contextual follow-up questions.
- Support for additional document formats.
- Improved retrieval using reranking techniques.
- User authentication and private document workspaces.
- Advanced document summarization.
- Cloud deployment and hosted AI inference.
- Improved evaluation of retrieval and answer quality.

## Current Limitations

- Ollama and the required AI models must be available locally.
- AI generation depends on the available local system resources.
- The current application is designed primarily for local execution.
- Scanned PDFs may require OCR support for extracting their text.

## Screenshots

## Screenshots

### Homepage
![DocuMind AI Homepage](screenshots/homepage.png) ![alt text](image.png)

### AI Response
![AI Generated Response](screenshots/resultpage.png) ![alt text](image-1.png)

## Learning Outcomes

Through this project, I explored and implemented:

- Building REST APIs using FastAPI.
- Understanding Retrieval-Augmented Generation architecture.
- Extracting and preprocessing text from documents.
- Generating and storing vector embeddings.
- Implementing semantic search using ChromaDB.
- Integrating locally hosted Large Language Models using Ollama.
- Managing application data and conversation history using SQLite.
- Connecting a JavaScript frontend with a Python backend.





