"""RAG tool wrapper for agent use."""
from app.rag.embeddings import EmbeddingGenerator
from app.rag.vector_store import VectorStore
from app.utils.logger import get_logger

logger = get_logger(__name__)


class RAGTool:
    """Tool wrapper for RAG functionality."""
    
    def __init__(self):
        self.embedding_gen = EmbeddingGenerator()
        self.vector_store = VectorStore(persist_directory="app/data/vector_db")
    
    async def search(self, query: str, n_results: int = 5) -> list[dict]:
        """
        Search documents using RAG.
        
        Args:
            query: Search query
            n_results: Number of results to return
        
        Returns:
            List of search results with text, metadata, distance
        """
        try:
            logger.info(f"RAG Tool searching: {query[:100]}")
            query_embedding = self.embedding_gen.generate_embedding(query)
            results = self.vector_store.search(
                query_embedding=query_embedding,
                n_results=n_results,
            )
            logger.info(f"RAG Tool found {len(results)} results")
            return results
        except Exception as e:
            logger.error(f"RAG Tool error: {e}", exc_info=True)
            return []

