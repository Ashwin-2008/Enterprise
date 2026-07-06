"""
Embeddings module.

Handles embedding generation using SentenceTransformers with caching.
"""

from typing import List, Dict, Any
import numpy as np
import logging
import pickle
from pathlib import Path
import hashlib
import os
import re

logger = logging.getLogger(__name__)


class EmbeddingGenerator:
    """Handle embedding generation with caching support."""

    FALLBACK_MODEL_NAME = "local-hash-embeddings-384"
    FALLBACK_DIMENSION = 384
    
    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2", 
                 cache_dir: Path = None, batch_size: int = 32):
        """
        Initialize embedding generator.
        
        Args:
            model_name: Name of the SentenceTransformer model
            cache_dir: Directory to cache embeddings
            batch_size: Batch size for embedding generation
        """
        self.model_name = model_name
        self.effective_model_name = model_name
        self.batch_size = batch_size
        self.cache_dir = cache_dir
        self.cache_file = None
        self.model = None
        self.using_fallback = False
        
        if cache_dir:
            self.cache_dir = Path(cache_dir)
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            self.cache_file = self.cache_dir / f"embeddings_cache_{model_name.replace('/', '_')}.pkl"
        
        backend = os.getenv("EMBEDDING_BACKEND", "local_hash").lower()
        if backend in {"sentence_transformer", "sentence-transformer", "model"}:
            logger.info(f"Initializing SentenceTransformer from local cache: {model_name}")
            try:
                from sentence_transformers import SentenceTransformer
                self.model = SentenceTransformer(model_name, local_files_only=True)
            except TypeError as e:
                self._enable_fallback(e)
            except Exception as e:
                self._enable_fallback(e)
        else:
            self._enable_fallback(RuntimeError("EMBEDDING_BACKEND=local_hash"))

        if self.using_fallback and cache_dir:
            safe_name = self.FALLBACK_MODEL_NAME.replace("/", "_")
            self.cache_file = self.cache_dir / f"embeddings_cache_{safe_name}.pkl"

        self.embedding_cache = self._load_cache()

    def _enable_fallback(self, error: Exception):
        """Switch to deterministic local embeddings when the model is unavailable."""
        self.model = None
        self.using_fallback = True
        self.effective_model_name = self.FALLBACK_MODEL_NAME
        logger.warning(
            "SentenceTransformer model '%s' is not available locally. "
            "Using deterministic local hash embeddings. Original error: %s",
            self.model_name,
            error,
        )
        
    def _load_cache(self) -> Dict[str, np.ndarray]:
        """Load embedding cache from disk."""
        if self.cache_file and self.cache_file.exists():
            try:
                with open(self.cache_file, 'rb') as f:
                    cache = pickle.load(f)
                logger.info(f"Loaded {len(cache)} cached embeddings")
                return cache
            except Exception as e:
                logger.warning(f"Error loading cache: {e}")
        return {}
    
    def _save_cache(self):
        """Save embedding cache to disk."""
        if self.cache_file:
            try:
                with open(self.cache_file, 'wb') as f:
                    pickle.dump(self.embedding_cache, f)
                logger.info(f"Saved {len(self.embedding_cache)} embeddings to cache")
            except Exception as e:
                logger.warning(f"Error saving cache: {e}")
    
    def _get_text_hash(self, text: str) -> str:
        """Get hash for text to use as cache key."""
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    def _generate_hash_embedding(self, text: str) -> np.ndarray:
        """Generate a deterministic local embedding without network/model downloads."""
        vector = np.zeros(self.FALLBACK_DIMENSION, dtype=np.float32)
        tokens = re.findall(r"\b\w+\b", text.lower())

        if not tokens:
            return vector

        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "big") % self.FALLBACK_DIMENSION
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vector[index] += sign

        norm = np.linalg.norm(vector)
        if norm > 0:
            vector = vector / norm
        return vector

    def _generate_hash_embeddings(self, texts: List[str]) -> np.ndarray:
        """Generate deterministic local embeddings for a list of texts."""
        return np.array([self._generate_hash_embedding(text) for text in texts], dtype=np.float32)
    
    def generate_embeddings(self, texts: List[str], use_cache: bool = True) -> np.ndarray:
        """
        Generate embeddings for list of texts.
        
        Args:
            texts: List of text strings
            use_cache: Whether to use caching
            
        Returns:
            NumPy array of embeddings
        """
        try:
            if not texts:
                return np.array([])
            
            embeddings = []
            texts_to_embed = []
            cache_keys = []
            
            # Check cache for existing embeddings
            if use_cache:
                for text in texts:
                    cache_key = self._get_text_hash(text)
                    if cache_key in self.embedding_cache:
                        embeddings.append(self.embedding_cache[cache_key])
                        cache_keys.append(None)
                    else:
                        embeddings.append(None)
                        texts_to_embed.append(text)
                        cache_keys.append(cache_key)
            else:
                texts_to_embed = texts
                cache_keys = [None] * len(texts)
                embeddings = [None] * len(texts)
            
            # Generate embeddings for uncached texts
            if texts_to_embed:
                logger.info(f"Generating embeddings for {len(texts_to_embed)} texts")
                if self.using_fallback:
                    new_embeddings = self._generate_hash_embeddings(texts_to_embed)
                else:
                    new_embeddings = self.model.encode(
                        texts_to_embed,
                        batch_size=self.batch_size,
                        show_progress_bar=True,
                        convert_to_numpy=True
                    )
                
                # Fill in new embeddings and update cache
                new_idx = 0
                for i, embedding in enumerate(embeddings):
                    if embedding is None:
                        embeddings[i] = new_embeddings[new_idx]
                        # Cache the embedding
                        if use_cache and cache_keys[i]:
                            self.embedding_cache[cache_keys[i]] = new_embeddings[new_idx]
                        new_idx += 1
                
                # Save cache after generating new embeddings
                if use_cache and texts_to_embed:
                    self._save_cache()
            
            return np.array(embeddings)
            
        except Exception as e:
            logger.error(f"Error generating embeddings: {e}")
            return np.array([])
    
    def generate_embedding(self, text: str, use_cache: bool = True) -> np.ndarray:
        """
        Generate embedding for single text.
        
        Args:
            text: Text string
            use_cache: Whether to use caching
            
        Returns:
            NumPy array embedding
        """
        embeddings = self.generate_embeddings([text], use_cache=use_cache)
        return embeddings[0] if len(embeddings) > 0 else np.array([])
    
    def get_embedding_dimension(self) -> int:
        """Get the dimension of embeddings from this model."""
        try:
            if self.using_fallback:
                return self.FALLBACK_DIMENSION
            test_embedding = self.model.encode(["test"])
            return test_embedding.shape[1]
        except Exception as e:
            logger.error(f"Error getting embedding dimension: {e}")
            return 384  # Default for all-MiniLM-L6-v2
    
    def clear_cache(self):
        """Clear the embedding cache."""
        self.embedding_cache = {}
        if self.cache_file and self.cache_file.exists():
            self.cache_file.unlink()
        logger.info("Cleared embedding cache")
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get statistics about the embedding cache."""
        return {
            "cached_embeddings": len(self.embedding_cache),
            "cache_file": str(self.cache_file) if self.cache_file else None,
            "model_name": self.model_name,
            "effective_model_name": self.effective_model_name,
            "using_fallback": self.using_fallback,
            "embedding_dimension": self.get_embedding_dimension()
        }
