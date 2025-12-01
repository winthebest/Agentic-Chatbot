"""Memory retrieval system for relevant context."""
from typing import Dict, List, Optional

from app.memory.long_term_memory import LongTermMemory
from app.memory.memory_store import MemoryStore
from app.rag.embeddings import EmbeddingGenerator
from app.utils.logger import get_logger

logger = get_logger(__name__)


class MemoryRetrieval:
    """Retrieves relevant memories for current query."""
    
    def __init__(
        self,
        memory_store: Optional[MemoryStore] = None,
        long_term_memory: Optional[LongTermMemory] = None,
    ):
        """
        Initialize memory retrieval.
        
        Args:
            memory_store: MemoryStore instance
            long_term_memory: LongTermMemory instance
        """
        self.memory_store = memory_store or MemoryStore()
        self.long_term_memory = long_term_memory or LongTermMemory(self.memory_store)
        self.embedding_gen = EmbeddingGenerator()
    
    def retrieve_relevant_memories(
        self,
        query: str,
        session_id: Optional[str] = None,
        top_k: int = 5,
    ) -> List[Dict]:
        """
        Retrieve top-k relevant memories for a query.
        
        Args:
            query: Current query
            session_id: Optional session filter
            top_k: Number of memories to retrieve
        
        Returns:
            List of relevant memory dictionaries
        """
        # Get all candidate memories
        memories = self.memory_store.get_memories(
            session_id=session_id,
            limit=50,  # Get more candidates for better selection
            min_importance=0.3,
        )
        
        if not memories:
            return []
        
        # Generate query embedding
        try:
            query_embedding = self.embedding_gen.generate_embedding(query)
        except Exception as e:
            logger.error(f"Error generating query embedding: {e}")
            # Fallback: return by importance only
            return memories[:top_k]
        
        # Calculate similarity scores
        scored_memories = []
        for memory in memories:
            try:
                memory_embedding = self.embedding_gen.generate_embedding(memory["memory_text"])
                
                # Cosine similarity
                similarity = self._cosine_similarity(query_embedding, memory_embedding)
                
                # Combine with importance score
                importance = memory.get("importance_score", 0.5)
                combined_score = (similarity * 0.6) + (importance * 0.4)
                
                scored_memories.append({
                    **memory,
                    "similarity": similarity,
                    "combined_score": combined_score,
                })
            except Exception as e:
                logger.warning(f"Error calculating similarity for memory {memory.get('id')}: {e}")
                # Fallback: use importance only
                scored_memories.append({
                    **memory,
                    "similarity": 0.0,
                    "combined_score": memory.get("importance_score", 0.5),
                })
        
        # Sort by combined score and return top-k
        scored_memories.sort(key=lambda x: x["combined_score"], reverse=True)
        
        # Update access for retrieved memories
        for memory in scored_memories[:top_k]:
            if memory.get("id"):
                self.memory_store.update_memory_access(memory["id"])
        
        return scored_memories[:top_k]
    
    def _cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """Calculate cosine similarity between two vectors."""
        if len(vec1) != len(vec2):
            return 0.0
        
        dot_product = sum(a * b for a, b in zip(vec1, vec2))
        magnitude1 = sum(a * a for a in vec1) ** 0.5
        magnitude2 = sum(b * b for b in vec2) ** 0.5
        
        if magnitude1 == 0 or magnitude2 == 0:
            return 0.0
        
        return dot_product / (magnitude1 * magnitude2)
    
    def format_memories_for_context(self, memories: List[Dict]) -> str:
        """
        Format memories for LLM context.
        
        Args:
            memories: List of memory dictionaries
        
        Returns:
            Formatted string for LLM context
        """
        if not memories:
            return ""
        
        formatted = ["Relevant memories from past conversations:"]
        
        for i, memory in enumerate(memories, 1):
            mem_text = memory.get("memory_text", "")
            mem_type = memory.get("memory_type", "fact")
            score = memory.get("combined_score", memory.get("importance_score", 0.5))
            
            formatted.append(f"{i}. [{mem_type}] {mem_text} (relevance: {score:.2f})")
        
        return "\n".join(formatted)
    
    def get_conversation_context(
        self,
        session_id: str,
        limit: int = 10,
    ) -> str:
        """
        Get recent conversation history formatted for context.
        
        Args:
            session_id: Session identifier
            limit: Number of recent conversations
        
        Returns:
            Formatted conversation history
        """
        conversations = self.memory_store.get_conversation_history(
            session_id=session_id,
            limit=limit,
        )
        
        if not conversations:
            return ""
        
        formatted = ["Recent conversation history:"]
        
        for conv in conversations:
            formatted.append(f"User: {conv['user_message']}")
            formatted.append(f"Assistant: {conv['bot_message']}")
            formatted.append("---")
        
        return "\n".join(formatted)
    
    def get_full_context(
        self,
        query: str,
        session_id: Optional[str] = None,
        include_history: bool = True,
        memory_top_k: int = 5,
    ) -> Dict[str, str]:
        """
        Get full context including memories and conversation history.
        
        Args:
            query: Current query
            session_id: Session identifier
            include_history: Whether to include conversation history
            memory_top_k: Number of memories to retrieve
        
        Returns:
            Dictionary with 'memories' and 'history' keys
        """
        context = {
            "memories": "",
            "history": "",
        }
        
        # Retrieve relevant memories
        memories = self.retrieve_relevant_memories(
            query=query,
            session_id=session_id,
            top_k=memory_top_k,
        )
        
        if memories:
            context["memories"] = self.format_memories_for_context(memories)
        
        # Get conversation history
        if include_history and session_id:
            context["history"] = self.get_conversation_context(
                session_id=session_id,
                limit=10,
            )
        
        return context

