"""
Configuration module for Enterprise Knowledge Assistant.

Loads environment variables and provides configuration singletons.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Project Paths
PROJECT_ROOT = Path(__file__).parent.parent.parent
DATA_DIR = PROJECT_ROOT / "data"
UPLOADS_DIR = PROJECT_ROOT / "uploads"
CHROMA_DB_DIR = PROJECT_ROOT / "chroma_db"
SQLITE_DB_DIR = PROJECT_ROOT / "sqlite"

# Ensure directories exist
for dir_path in [DATA_DIR, UPLOADS_DIR, CHROMA_DB_DIR, SQLITE_DB_DIR]:
    dir_path.mkdir(parents=True, exist_ok=True)

# Database Configuration
SQLITE_DB_PATH = SQLITE_DB_DIR / "enterprise.db"

# Embedding Configuration
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
EMBEDDING_BATCH_SIZE = int(os.getenv("EMBEDDING_BATCH_SIZE", "32"))

# Chunking Configuration
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "512"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "50"))

# Retrieval Configuration
TOP_K = int(os.getenv("TOP_K", "5"))

# ChromaDB Configuration
CHROMA_COLLECTION_NAME = os.getenv("CHROMA_COLLECTION_NAME", "enterprise_knowledge")

# Gemini Configuration
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

# CrewAI Configuration
CREWAI_VERBOSE = os.getenv("CREWAI_VERBOSE", "False").lower() == "true"

# Streamlit Configuration
STREAMLIT_PAGE_TITLE = "Enterprise Knowledge Assistant"
STREAMLIT_PAGE_ICON = "🏢"
STREAMLIT_LAYOUT = "wide"
STREAMLIT_INITIAL_SIDEBAR_STATE = "expanded"

# Logging Configuration
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

class Config:
    """Main configuration class."""
    
    # Paths
    PROJECT_ROOT: Path = PROJECT_ROOT
    DATA_DIR: Path = DATA_DIR
    UPLOADS_DIR: Path = UPLOADS_DIR
    CHROMA_DB_DIR: Path = CHROMA_DB_DIR
    SQLITE_DB_DIR: Path = SQLITE_DB_DIR
    SQLITE_DB_PATH: Path = SQLITE_DB_PATH
    
    # Embedding
    EMBEDDING_MODEL: str = EMBEDDING_MODEL
    EMBEDDING_BATCH_SIZE: int = EMBEDDING_BATCH_SIZE
    
    # Chunking
    CHUNK_SIZE: int = CHUNK_SIZE
    CHUNK_OVERLAP: int = CHUNK_OVERLAP
    
    # Retrieval
    TOP_K: int = TOP_K
    
    # ChromaDB
    CHROMA_COLLECTION_NAME: str = CHROMA_COLLECTION_NAME
    
    # Gemini
    GOOGLE_API_KEY: str = GOOGLE_API_KEY
    GEMINI_MODEL: str = GEMINI_MODEL
    
    # CrewAI
    CREWAI_VERBOSE: bool = CREWAI_VERBOSE
    
    # Logging
    LOG_LEVEL: str = LOG_LEVEL


def get_config() -> Config:
    """Get configuration instance."""
    return Config()
