"""Semantic chunking with LangChain for document processing."""
from typing import List

from langchain.text_splitter import RecursiveCharacterTextSplitter


class DocumentChunker:
    """Chunk documents with semantic awareness and overlap."""

    def __init__(
        self,
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
        separators: List[str] | None = None,
    ):
        """
        Initialize chunker.

        Args:
            chunk_size: Maximum size of each chunk in characters
            chunk_overlap: Overlap between chunks to preserve context
            separators: List of separators to use (default: LangChain defaults)
        """
        if separators is None:
            separators = ["\n\n", "\n", ". ", " ", ""]

        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=separators,
            length_function=len,
        )

    def chunk_text(self, text: str, metadata: dict | None = None) -> List[dict]:
        """
        Split text into chunks with metadata.

        Args:
            text: Text content to chunk
            metadata: Optional metadata to attach to each chunk

        Returns:
            List of chunk dictionaries with 'text' and 'metadata' keys
        """
        chunks = self.text_splitter.split_text(text)
        chunk_docs = []

        for i, chunk_text in enumerate(chunks):
            chunk_meta = (metadata or {}).copy()
            chunk_meta["chunk_index"] = i
            chunk_meta["total_chunks"] = len(chunks)
            chunk_docs.append({"text": chunk_text, "metadata": chunk_meta})

        return chunk_docs

