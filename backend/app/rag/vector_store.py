"""Chroma vector database integration for RAG."""
from pathlib import Path
from typing import Dict, List, Optional

import chromadb
from chromadb.config import Settings as ChromaSettings
from chromadb.errors import InvalidDimensionException

from app.rag.embeddings import EmbeddingGenerator
from app.utils.logger import get_logger

logger = get_logger(__name__)


class VectorStore:
    """Chroma vector database wrapper for document storage and retrieval."""

    def __init__(self, persist_directory: str = "data/vector_db", collection_name: str = "documents", expected_dimension: int | None = None):
        """
        Initialize Chroma vector store.

        Args:
            persist_directory: Directory to persist Chroma database
            collection_name: Name of the Chroma collection
            expected_dimension: Expected embedding dimension (for validation)
                                If None, will auto-detect from EmbeddingGenerator
        """
        self.persist_directory = Path(persist_directory)
        self.persist_directory.mkdir(parents=True, exist_ok=True)
        self.collection_name = collection_name
        
        # Auto-detect expected dimension from embedding model if not provided
        if expected_dimension is None:
            try:
                embedding_gen = EmbeddingGenerator()
                # Generate a test embedding to get dimension
                test_embedding = embedding_gen.generate_embedding("test")
                expected_dimension = len(test_embedding)
                logger.info(f"Auto-detected embedding dimension: {expected_dimension}")
            except Exception as e:
                logger.warning(f"Could not auto-detect embedding dimension: {e}")
                expected_dimension = None
        
        self.expected_dimension = expected_dimension

        self.client = chromadb.PersistentClient(
            path=str(self.persist_directory),
            settings=ChromaSettings(anonymized_telemetry=False),
        )

        # Try to get existing collection, create if doesn't exist
        try:
            self.collection = self.client.get_collection(name=collection_name)
            # Validate dimension if expected_dimension is provided
            if expected_dimension and self.collection.count() > 0:
                # Check dimension by trying to get a sample
                try:
                    sample = self.collection.peek(limit=1)
                    if sample.get("embeddings") and len(sample["embeddings"]) > 0:
                        existing_dim = len(sample["embeddings"][0])
                        if existing_dim != expected_dimension:
                            logger.warning(
                                f"Collection dimension mismatch: existing={existing_dim}, expected={expected_dimension}. "
                                f"Recreating collection..."
                            )
                            self._recreate_collection()
                except Exception as e:
                    logger.debug(f"Could not check dimension: {e}")
        except Exception:
            # Collection doesn't exist, create it
            self.collection = self.client.create_collection(
                name=collection_name,
                metadata={"hnsw:space": "cosine"},
            )
    
    def _recreate_collection(self):
        """Recreate collection when dimension mismatch is detected."""
        try:
            # Delete old collection
            self.client.delete_collection(name=self.collection_name)
            logger.info(f"Deleted old collection '{self.collection_name}' due to dimension mismatch")
        except Exception as e:
            logger.warning(f"Error deleting old collection: {e}")
        
        # Create new collection
        self.collection = self.client.create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},
        )
        logger.info(f"Created new collection '{self.collection_name}' with correct dimension")

    def add_documents(
        self,
        texts: List[str],
        embeddings: List[List[float]],
        metadatas: List[Dict],
        ids: List[str] | None = None,
    ) -> List[str]:
        """
        Add documents to the vector store.

        Args:
            texts: List of text chunks
            embeddings: List of embedding vectors
            metadatas: List of metadata dictionaries
            ids: Optional list of IDs (auto-generated if not provided)

        Returns:
            List of document IDs
        """
        if ids is None:
            import uuid
            ids = [str(uuid.uuid4()) for _ in texts]

        if len(texts) != len(embeddings) or len(texts) != len(metadatas):
            raise ValueError("texts, embeddings, and metadatas must have the same length")

        self.collection.add(
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas,
            ids=ids,
        )

        return ids

    def search(
        self,
        query_embedding: List[float],
        n_results: int = 5,
        filter_metadata: Dict | None = None,
    ) -> List[Dict]:
        """
        Search for similar documents.

        Args:
            query_embedding: Query embedding vector
            n_results: Number of results to return
            filter_metadata: Optional metadata filter (e.g., {"filename": "doc.pdf"})

        Returns:
            List of result dictionaries with 'text', 'metadata', 'distance' keys
        """
        where = filter_metadata if filter_metadata else None

        try:
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results,
                where=where,
            )
        except InvalidDimensionException as e:
            # Dimension mismatch - recreate collection
            logger.error(f"Dimension mismatch detected: {e}")
            logger.info("Recreating collection with correct dimension...")
            self._recreate_collection()
            # Return empty results since collection was recreated
            return []

        # Format results
        formatted_results = []
        if results["documents"] and len(results["documents"][0]) > 0:
            for i in range(len(results["documents"][0])):
                formatted_results.append({
                    "text": results["documents"][0][i],
                    "metadata": results["metadatas"][0][i],
                    "distance": results["distances"][0][i] if results.get("distances") else None,
                })

        return formatted_results

    def get_all_documents(self) -> List[Dict]:
        """Get all documents from the collection."""
        results = self.collection.get()
        documents = []
        for i in range(len(results["ids"])):
            documents.append({
                "id": results["ids"][i],
                "text": results["documents"][i],
                "metadata": results["metadatas"][i],
            })
        return documents

    def delete_document(self, document_id: str) -> bool:
        """
        Delete a document by ID.

        Args:
            document_id: ID of the document to delete

        Returns:
            True if deleted, False if not found
        """
        try:
            self.collection.delete(ids=[document_id])
            return True
        except Exception:
            return False

    def delete_by_metadata(self, filter_metadata: Dict) -> int:
        """
        Delete documents matching metadata filter.

        Args:
            filter_metadata: Metadata filter (e.g., {"filename": "doc.pdf"})

        Returns:
            Number of documents deleted
        """
        try:
            results = self.collection.get(where=filter_metadata)
            if results["ids"]:
                self.collection.delete(ids=results["ids"])
                return len(results["ids"])
            return 0
        except Exception:
            return 0

    def get_collection_stats(self) -> Dict:
        """Get statistics about the collection."""
        count = self.collection.count()
        return {
            "total_documents": count,
            "collection_name": self.collection.name,
        }

