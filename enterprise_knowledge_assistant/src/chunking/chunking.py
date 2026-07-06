"""
Chunking module.

Splits documents into chunks using LlamaIndex SentenceSplitter.
"""

from typing import List
from llama_index.core import Document
from llama_index.core.node_parser import SentenceSplitter
import logging

logger = logging.getLogger(__name__)


class DocumentChunking:
    """Handle document chunking with configurable parameters."""
    
    def __init__(self, chunk_size: int = 512, chunk_overlap: int = 50):
        """
        Initialize document chunking.
        
        Args:
            chunk_size: Size of each chunk in tokens
            chunk_overlap: Overlap between consecutive chunks
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        
        self.splitter = SentenceSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap
        )
        
        logger.info(f"Initialized SentenceSplitter with size={chunk_size}, overlap={chunk_overlap}")
    
    def chunk_documents(self, documents: List[Document]) -> List:
        """
        Split documents into chunks.
        
        Args:
            documents: List of Document objects
            
        Returns:
            List of chunk nodes with metadata
        """
        try:
            logger.info(f"Chunking {len(documents)} documents")
            
            nodes = self.splitter.get_nodes_from_documents(documents)
            
            logger.info(f"Created {len(nodes)} chunks")
            return nodes
            
        except Exception as e:
            logger.error(f"Error chunking documents: {e}")
            return []
    
    def get_chunk_texts(self, nodes: List) -> List[str]:
        """
        Extract text from chunk nodes.
        
        Args:
            nodes: List of chunk nodes
            
        Returns:
            List of chunk texts
        """
        return [node.text for node in nodes]
    
    def get_chunk_metadata(self, nodes: List) -> List[dict]:
        """
        Extract metadata from chunk nodes.
        
        Args:
            nodes: List of chunk nodes
            
        Returns:
            List of metadata dicts
        """
        metadata = []
        for i, node in enumerate(nodes):
            meta = {
                "chunk_id": i,
                "source": node.metadata.get("file_name", "unknown"),
                "node_id": str(node.id_)
            }
            metadata.append(meta)
        return metadata
    
    def update_config(self, chunk_size: int = None, chunk_overlap: int = None):
        """
        Update chunking configuration and reinitialize splitter.
        
        Args:
            chunk_size: New chunk size (optional)
            chunk_overlap: New chunk overlap (optional)
        """
        if chunk_size is not None:
            self.chunk_size = chunk_size
        if chunk_overlap is not None:
            self.chunk_overlap = chunk_overlap
        
        self.splitter = SentenceSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap
        )
        
        logger.info(f"Updated SentenceSplitter: size={self.chunk_size}, overlap={self.chunk_overlap}")
