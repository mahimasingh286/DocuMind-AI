
import os
from pathlib import Path

try:
    from dotenv import load_dotenv  # type: ignore[import-not-found]
except ImportError:
    def load_dotenv(dotenv_path=None, override=False):
        """Minimal .env loader used when python-dotenv is unavailable."""
        path = Path(dotenv_path) if dotenv_path else Path.cwd() / ".env"
        if not path.is_file():
            return False

        for raw_line in path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue

            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and (override or key not in os.environ):
                os.environ[key] = value

        return True

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")

LLM_MODEL = os.getenv("LLM_MODEL", "gemma3:4b")

EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL",
    "nomic-embed-text"
)

CHROMA_PATH = BASE_DIR / "chroma_db"

COLLECTION_NAME = "documind_documents"

CHUNK_SIZE = 800
CHUNK_OVERLAP = 150

MAX_FILE_SIZE = 15 * 1024 * 1024  # 15 MB
