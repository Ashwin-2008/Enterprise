"""
Document ingestion module.

Handles document loading from various sources (PDF, DOCX, TXT, CSV).
"""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional

import csv
import io
import logging

from llama_index.core import SimpleDirectoryReader, Document
from pypdf import PdfReader

logger = logging.getLogger(__name__)


class DocumentIngestion:
    """Handle document ingestion from various formats."""

    SUPPORTED_FORMATS = {".pdf", ".docx", ".txt", ".csv", ".doc"}

    def __init__(self, data_dir: Path):
        """Initialize document ingestion."""
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

    def load_documents(self) -> List[Document]:
        """Load all documents from the data directory."""
        try:
            logger.info(f"Loading documents from {self.data_dir}")
            reader = SimpleDirectoryReader(
                input_dir=str(self.data_dir),
                required_exts=[".pdf", ".docx", ".txt", ".csv"],
                recursive=True,
            )
            documents = reader.load_data()
            logger.info(f"Loaded {len(documents)} documents")
            return documents
        except Exception as e:
            logger.error(f"Error loading documents: {e}")
            return []

    def load_document_from_file(self, file_path: Path) -> Optional[Document]:
        """Load a single document from file."""
        try:
            file_path = Path(file_path)

            if not file_path.exists():
                logger.error(f"File not found: {file_path}")
                return None

            suffix = file_path.suffix.lower()
            if suffix not in self.SUPPORTED_FORMATS:
                logger.error(f"Unsupported file format: {file_path.suffix}")
                return None

            logger.info(f"Loading document: {file_path}")

            if suffix == ".pdf":
                return self._load_pdf_with_pypdf(file_path)

            if suffix == ".txt":
                text = file_path.read_text(encoding="utf-8", errors="ignore").strip()
                if not text:
                    logger.error(f"No text extracted from TXT: {file_path}")
                    return None
                return Document(
                    text=text,
                    metadata={
                        "file_name": file_path.name,
                        "file_path": str(file_path),
                        "file_type": ".txt",
                    },
                )

            if suffix == ".csv":
                raw = file_path.read_bytes()
                decoded = raw.decode("utf-8", errors="ignore")
                if not decoded.strip():
                    logger.error(f"No content extracted from CSV: {file_path}")
                    return None

                f = io.StringIO(decoded)
                reader_csv = csv.reader(f)
                rows = list(reader_csv)
                if not rows:
                    logger.error(f"No CSV rows found: {file_path}")
                    return None

                header = rows[0]
                body_rows = rows[1:] if len(rows) > 1 else []

                lines: List[str] = []
                if body_rows:
                    for r in body_rows:
                        cells = [c.strip() for c in r]
                        if header and len(cells) == len(header):
                            line = ", ".join([f"{header[i]}: {cells[i]}" for i in range(len(header))])
                        else:
                            line = ", ".join(cells)
                        if line.strip():
                            lines.append(line)
                else:
                    lines.append(", ".join([c.strip() for c in rows[0]]))

                text = "\n".join(lines).strip()
                if not text:
                    logger.error(f"CSV conversion produced empty text: {file_path}")
                    return None

                return Document(
                    text=text,
                    metadata={
                        "file_name": file_path.name,
                        "file_path": str(file_path),
                        "file_type": ".csv",
                        "row_count": len(body_rows),
                    },
                )

            # Fallback for remaining formats (e.g., .docx)
            reader = SimpleDirectoryReader(input_files=[str(file_path)])
            documents = reader.load_data()
            return documents[0] if documents else None

        except Exception as e:
            logger.error(f"Error loading document {file_path}: {e}")
            return None

    def _load_pdf_with_pypdf(self, file_path: Path) -> Optional[Document]:
        """Load PDF text directly so uploads work even without optional LlamaIndex readers."""
        try:
            reader = PdfReader(str(file_path))
            pages: List[str] = []

            for page_number, page in enumerate(reader.pages, start=1):
                page_text = page.extract_text() or ""
                if page_text.strip():
                    pages.append(page_text)
                else:
                    logger.warning(
                        f"No extractable text found on page {page_number} of {file_path.name}"
                    )

            text = "\n\n".join(pages).strip()
            if not text:
                logger.error(f"No extractable text found in PDF: {file_path}")
                return None

            return Document(
                text=text,
                metadata={
                    "file_name": file_path.name,
                    "file_path": str(file_path),
                    "file_type": ".pdf",
                    "page_count": len(reader.pages),
                },
            )

        except Exception as e:
            logger.error(f"Error loading PDF {file_path} with pypdf: {e}")
            return None

    def save_uploaded_file(
        self, upload_bytes: bytes, filename: str, upload_dir: Path
    ) -> Optional[Path]:
        """Save uploaded file to disk."""
        try:
            upload_dir = Path(upload_dir)
            upload_dir.mkdir(parents=True, exist_ok=True)

            file_path = upload_dir / filename
            with open(file_path, "wb") as f:
                f.write(upload_bytes)

            logger.info(f"Saved file: {file_path}")
            return file_path

        except Exception as e:
            logger.error(f"Error saving file {filename}: {e}")
            return None

    def get_document_stats(self) -> dict:
        """Get statistics about ingested documents."""
        try:
            documents = self.load_documents()
            total_chars = sum(len(doc.text) for doc in documents)
            return {
                "document_count": len(documents),
                "total_characters": total_chars,
                "average_doc_length": total_chars // len(documents) if documents else 0,
            }
        except Exception as e:
            logger.error(f"Error getting document stats: {e}")
            return {
                "document_count": 0,
                "total_characters": 0,
                "average_doc_length": 0,
            }

