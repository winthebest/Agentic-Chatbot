"""Embedding generation using sentence-transformers."""
from typing import List

from sentence_transformers import SentenceTransformer


class EmbeddingGenerator:
    """Generate embeddings for text chunks using sentence-transformers."""

    def __init__(self, model_name: str = "BAAI/bge-m3"):
        """
        Initialize embedding generator.

        Args:
            model_name: Name of the sentence-transformers model to use
            Default: BAAI/bge-m3 (multilingual, better for Vietnamese)
        """
        self.model_name = model_name
        self._model: SentenceTransformer | None = None

    @property
    def model(self) -> SentenceTransformer:
        """Lazy load the embedding model."""
        if self._model is None:
            self._model = SentenceTransformer(self.model_name)
        return self._model

    def generate_embeddings(self, texts: List[str], batch_size: int = 32) -> List[List[float]]:
        """
        Generate embeddings for a list of texts.

        Args:
            texts: List of text strings to embed
            batch_size: Batch size for processing

        Returns:
            List of embedding vectors (each is a list of floats)
        """
        if not texts:
            return []

        embeddings = self.model.encode(
            texts,
            batch_size=batch_size,
            show_progress_bar=False,
            convert_to_numpy=False,
        )

        return [emb.tolist() for emb in embeddings]

    def generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for a single text.

        Args:
            text: Text string to embed

        Returns:
            Embedding vector as a list of floats
        """
        embedding = self.model.encode(text, convert_to_numpy=False)
        return embedding.tolist()

