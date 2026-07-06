"""
Vector store module.

Handles ChromaDB persistence and vector operations.
"""

from typing import List, Dict, Any, Optional
import chromadb
from chromadb.config import Settings
import numpy as np
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class ChromaVectorStore:
    """Handle ChromaDB vector storage and retrieval."""

    def __init__(self, persist_directory: Path, collection_name: str = "enterprise_knowledge"):
        self.persist_directory = Path(persist_directory)
        self.collection_name = collection_name
        self.persist_directory.mkdir(parents=True, exist_ok=True)

        self.client = chromadb.PersistentClient(
            path=str(self.persist_directory),
            settings=Settings(anonymized_telemetry=False, allow_reset=True)
        )

        try:
            self.collection = self.client.get_collection(name=collection_name)
            logger.info(f"Loaded existing collection: {collection_name}")
        except Exception:
            self.collection = self.client.create_collection(
                name=collection_name,
                metadata={"hnsw:space": "cosine"}
            )
            logger.info(f"Created new collection: {collection_name}")

    def add_documents(self, texts: List[str], embeddings: np.ndarray,
                      metadatas: List[Dict[str, Any]] = None, ids: List[str] = None) -> bool:
        try:
            if not texts or len(embeddings) == 0:
                return False

            if ids is None:
                ids = [f"doc_{i}" for i in range(len(texts))]
            if metadatas is None:
                metadatas = [{"source": "unknown"} for _ in texts]

            assert len(texts) == len(embeddings) == len(metadatas) == len(ids)

            self.collection.add(
                embeddings=embeddings.tolist(),
                documents=texts,
                metadatas=metadatas,
                ids=ids
            )
            logger.info(f"Added {len(texts)} documents to collection")
            return True

        except Exception as e:
            logger.error(f"Error adding documents to vector store: {e}")
            return False

    def search(self, query_embedding: np.ndarray, n_results: int = 5,
               where: Dict[str, Any] = None) -> Dict[str, Any]:
        try:
            results = self.collection.query(
                query_embeddings=[query_embedding.tolist()],
                n_results=n_results,
                where=where
            )
            return {
                "ids": results["ids"][0] if results["ids"] else [],
                "documents": results["documents"][0] if results["documents"] else [],
                "metadatas": results["metadatas"][0] if results["metadatas"] else [],
                "distances": results["distances"][0] if results["distances"] else []
            }
        except Exception as e:
            logger.error(f"Error searching vector store: {e}")
            return {"ids": [], "documents": [], "metadatas": [], "distances": []}

    def search_by_text(self, query_texts: List[str], n_results: int = 5,
                       where: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        try:
            results = self.collection.query(
                query_texts=query_texts,
                n_results=n_results,
                where=where
            )
            processed = []
            for i in range(len(query_texts)):
                processed.append({
                    "ids": results["ids"][i] if results["ids"] else [],
                    "documents": results["documents"][i] if results["documents"] else [],
                    "metadatas": results["metadatas"][i] if results["metadatas"] else [],
                    "distances": results["distances"][i] if results["distances"] else []
                })
            return processed
        except Exception as e:
            logger.error(f"Error searching with text queries: {e}")
            return []

    def get_document_by_id(self, doc_id: str) -> Optional[Dict[str, Any]]:
        try:
            result = self.collection.get(ids=[doc_id])
            if result["ids"]:
                return {
                    "id": result["ids"][0],
                    "document": result["documents"][0],
                    "metadata": result["metadatas"][0]
                }
            return None
        except Exception as e:
            logger.error(f"Error getting document {doc_id}: {e}")
            return None

    def delete_documents(self, ids: List[str]) -> bool:
        try:
            self.collection.delete(ids=ids)
            logger.info(f"Deleted {len(ids)} documents")
            return True
        except Exception as e:
            logger.error(f"Error deleting documents: {e}")
            return False

    def update_document(self, doc_id: str, text: str = None,
                        embedding: np.ndarray = None, metadata: Dict[str, Any] = None) -> bool:
        try:
            update_data = {"ids": [doc_id]}
            if text is not None:
                update_data["documents"] = [text]
            if embedding is not None:
                update_data["embeddings"] = [embedding.tolist()]
            if metadata is not None:
                update_data["metadatas"] = [metadata]
            self.collection.update(**update_data)
            logger.info(f"Updated document {doc_id}")
            return True
        except Exception as e:
            logger.error(f"Error updating document {doc_id}: {e}")
            return False

    def get_collection_info(self) -> Dict[str, Any]:
        try:
            count = self.collection.count()
            return {
                "name": self.collection_name,
                "document_count": count,
                "persist_directory": str(self.persist_directory)
            }
        except Exception as e:
            logger.error(f"Error getting collection info: {e}")
            return {"name": self.collection_name, "document_count": 0,
                    "persist_directory": str(self.persist_directory)}

    def clear_collection(self) -> bool:
        try:
            self.client.delete_collection(name=self.collection_name)
            self.collection = self.client.create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"}
            )
            logger.info(f"Cleared collection: {self.collection_name}")
            return True
        except Exception as e:
            logger.error(f"Error clearing collection: {e}")
            return False

    def list_collections(self) -> List[str]:
        try:
            collections = self.client.list_collections()
            return [col.name for col in collections]
        except Exception as e:
            logger.error(f"Error listing collections: {e}")
            return []
