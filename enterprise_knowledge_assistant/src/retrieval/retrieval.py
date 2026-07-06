"""
Retrieval module.

Combines ChromaDB vector search with BM25 keyword search for hybrid retrieval.
"""

from typing import List, Dict, Any, Optional
from rank_bm25 import BM25Okapi
import numpy as np
from dataclasses import dataclass
import logging
import pickle
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass
class SearchResult:
    """Represents a single search result."""
    text: str
    score: float
    metadata: Dict[str, Any]
    source: str = "unknown"
    id: str = ""


class BM25Retriever:
    """BM25 keyword-based retriever."""

    def __init__(self, cache_path: Optional[Path] = None):
        self.bm25 = None
        self.documents = []
        self.metadatas = []
        self.cache_path = cache_path

    def build_index(self, documents: List[str], metadatas: List[Dict[str, Any]] = None):
        try:
            logger.info(f"Building BM25 index for {len(documents)} documents")
            self.documents = documents
            self.metadatas = metadatas or [{} for _ in documents]
            tokenized_docs = [doc.lower().split() for doc in documents]
            self.bm25 = BM25Okapi(tokenized_docs)
            if self.cache_path:
                self._save_index()
            logger.info("BM25 index built successfully")
        except Exception as e:
            logger.error(f"Error building BM25 index: {e}")

    def search(self, query: str, top_k: int = 5) -> List[SearchResult]:
        try:
            if not self.bm25:
                logger.warning("BM25 index not built")
                return []
            query_tokens = query.lower().split()
            scores = self.bm25.get_scores(query_tokens)
            top_indices = np.argsort(scores)[::-1][:top_k]
            results = []
            for idx in top_indices:
                if scores[idx] > 0:
                    results.append(SearchResult(
                        text=self.documents[idx],
                        score=float(scores[idx]),
                        metadata=self.metadatas[idx],
                        source=self.metadatas[idx].get("source", "unknown"),
                        id=str(idx)
                    ))
            logger.info(f"BM25 search returned {len(results)} results")
            return results
        except Exception as e:
            logger.error(f"Error in BM25 search: {e}")
            return []

    def _save_index(self):
        try:
            if self.cache_path:
                self.cache_path.parent.mkdir(parents=True, exist_ok=True)
                with open(self.cache_path, 'wb') as f:
                    pickle.dump({'bm25': self.bm25, 'documents': self.documents, 'metadatas': self.metadatas}, f)
                logger.info(f"BM25 index saved to {self.cache_path}")
        except Exception as e:
            logger.error(f"Error saving BM25 index: {e}")

    def load_index(self) -> bool:
        try:
            if self.cache_path and self.cache_path.exists():
                with open(self.cache_path, 'rb') as f:
                    data = pickle.load(f)
                self.bm25 = data['bm25']
                self.documents = data['documents']
                self.metadatas = data['metadatas']
                logger.info(f"BM25 index loaded from {self.cache_path}")
                return True
        except Exception as e:
            logger.error(f"Error loading BM25 index: {e}")
        return False


class HybridRetriever:
    """Combines vector and BM25 retrieval for hybrid search."""

    def __init__(self, vector_store, embedding_generator, bm25_cache_path: Optional[Path] = None):
        self.vector_store = vector_store
        self.embedding_generator = embedding_generator
        self.bm25_retriever = BM25Retriever(bm25_cache_path)

    def build_bm25_index(self, documents: List[str], metadatas: List[Dict[str, Any]] = None):
        self.bm25_retriever.build_index(documents, metadatas)

    def search(self, query: str, top_k: int = 5, vector_weight: float = 0.7,
               bm25_weight: float = 0.3, rerank: bool = True) -> List[SearchResult]:
        try:
            query_embedding = self.embedding_generator.generate_embedding(query)
            vector_results = self.vector_store.search(query_embedding, n_results=top_k)

            vector_search_results = []
            for i, doc_id in enumerate(vector_results["ids"]):
                if i < len(vector_results["documents"]):
                    similarity_score = 1.0 - vector_results["distances"][i]
                    vector_search_results.append(SearchResult(
                        text=vector_results["documents"][i],
                        score=similarity_score * vector_weight,
                        metadata=vector_results["metadatas"][i],
                        source=vector_results["metadatas"][i].get("source", "unknown"),
                        id=doc_id
                    ))

            bm25_results = self.bm25_retriever.search(query, top_k=top_k)
            for result in bm25_results:
                result.score *= bm25_weight

            all_results = vector_search_results + bm25_results

            if rerank:
                all_results = self._deduplicate_and_rerank(all_results, top_k)
            else:
                all_results.sort(key=lambda x: x.score, reverse=True)
                all_results = all_results[:top_k]

            logger.info(f"Hybrid search returned {len(all_results)} results")
            return all_results
        except Exception as e:
            logger.error(f"Error in hybrid search: {e}")
            return []

    def _deduplicate_and_rerank(self, results: List[SearchResult], top_k: int) -> List[SearchResult]:
        text_to_results = {}
        for result in results:
            text_key = result.text[:100]
            if text_key in text_to_results:
                text_to_results[text_key].score = max(text_to_results[text_key].score, result.score)
            else:
                text_to_results[text_key] = result
        deduplicated = list(text_to_results.values())
        deduplicated.sort(key=lambda x: x.score, reverse=True)
        return deduplicated[:top_k]

    def search_vector_only(self, query: str, top_k: int = 5) -> List[SearchResult]:
        try:
            query_embedding = self.embedding_generator.generate_embedding(query)
            vector_results = self.vector_store.search(query_embedding, n_results=top_k)
            results = []
            for i, doc_id in enumerate(vector_results["ids"]):
                if i < len(vector_results["documents"]):
                    results.append(SearchResult(
                        text=vector_results["documents"][i],
                        score=1.0 - vector_results["distances"][i],
                        metadata=vector_results["metadatas"][i],
                        source=vector_results["metadatas"][i].get("source", "unknown"),
                        id=doc_id
                    ))
            return results
        except Exception as e:
            logger.error(f"Error in vector search: {e}")
            return []

    def search_bm25_only(self, query: str, top_k: int = 5) -> List[SearchResult]:
        return self.bm25_retriever.search(query, top_k=top_k)

    def get_retrieval_stats(self) -> Dict[str, Any]:
        vector_info = self.vector_store.get_collection_info()
        return {
            "vector_documents": vector_info.get("document_count", 0),
            "bm25_documents": len(self.bm25_retriever.documents),
            "bm25_indexed": self.bm25_retriever.bm25 is not None
        }
