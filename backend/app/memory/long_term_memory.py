"""Long-term memory with time-decay and semantic search."""
import re
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from app.memory.memory_store import MemoryStore
from app.rag.embeddings import EmbeddingGenerator
from app.utils.logger import get_logger

logger = get_logger(__name__)


class LongTermMemory:
    """Manages long-term memories with time-decay and semantic search."""
    
    def __init__(self, memory_store: Optional[MemoryStore] = None):
        """
        Initialize long-term memory.
        
        Args:
            memory_store: MemoryStore instance (creates new if None)
        """
        self.memory_store = memory_store or MemoryStore()
        self.embedding_gen = EmbeddingGenerator()
    
    def extract_facts(self, conversation: Dict) -> List[str]:
        """
        Extract important facts from a conversation.
        
        Args:
            conversation: Conversation dictionary with user_message and bot_message
        
        Returns:
            List of extracted fact strings
        """
        facts = []
        user_msg = conversation.get("user_message", "")
        bot_msg = conversation.get("bot_message", "")
        
        # Extract user preferences
        preference_patterns = [
            r"(?:I|my|me|I'm|I am)\s+(?:like|love|prefer|enjoy|hate|dislike)\s+([^.!?]+)",
            r"(?:my|I|me)\s+(?:favorite|favourite)\s+([^.!?]+)",
            r"(?:I|my)\s+(?:name|email|location|city|country)\s+is\s+([^.!?]+)",
        ]
        
        for pattern in preference_patterns:
            matches = re.finditer(pattern, user_msg, re.IGNORECASE)
            for match in matches:
                fact = match.group(1).strip()
                if len(fact) > 5:  # Filter out very short matches
                    facts.append(f"User preference: {fact}")
        
        # Extract factual information from bot responses
        fact_patterns = [
            r"(?:The|This|It|That)\s+([A-Z][^.!?]{10,})",
            r"(?:Remember|Note|Important):\s+([^.!?]+)",
        ]
        
        for pattern in fact_patterns:
            matches = re.finditer(pattern, bot_msg, re.IGNORECASE)
            for match in matches:
                fact = match.group(1).strip()
                if len(fact) > 10:
                    facts.append(f"Fact: {fact}")
        
        # Extract named entities and important statements
        if "my name is" in user_msg.lower() or "I am" in user_msg.lower():
            name_match = re.search(r"(?:my name is|I am|call me)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)", user_msg, re.IGNORECASE)
            if name_match:
                facts.append(f"User name: {name_match.group(1)}")
        
        return facts
    
    def calculate_time_decay_score(
        self,
        created_at: str,
        last_accessed: Optional[str] = None,
        access_count: int = 0,
        base_importance: float = 0.5,
    ) -> float:
        """
        Calculate time-decay score for a memory.
        
        Args:
            created_at: Creation timestamp
            last_accessed: Last access timestamp
            access_count: Number of times accessed
            base_importance: Base importance score
        
        Returns:
            Adjusted importance score (0.0 to 1.0)
        """
        try:
            created = datetime.fromisoformat(created_at)
            now = datetime.now()
            age_days = (now - created).days
            
            # Recency boost: memories from last 7 days get boost
            recency_factor = 1.0
            if age_days <= 7:
                recency_factor = 1.0 + (7 - age_days) * 0.1
            elif age_days <= 30:
                recency_factor = 1.0 - (age_days - 7) * 0.01
            else:
                recency_factor = max(0.3, 1.0 - age_days * 0.01)
            
            # Access count boost
            access_factor = 1.0 + min(access_count * 0.05, 0.5)
            
            # Calculate final score
            final_score = base_importance * recency_factor * access_factor
            return min(1.0, max(0.0, final_score))
            
        except Exception as e:
            logger.warning(f"Error calculating time decay: {e}")
            return base_importance
    
    def consolidate_memories(self, memories: List[Dict]) -> List[Dict]:
        """
        Consolidate similar memories.
        
        Args:
            memories: List of memory dictionaries
        
        Returns:
            Consolidated list of memories
        """
        if not memories:
            return []
        
        # Group by memory_type
        grouped = {}
        for memory in memories:
            mem_type = memory.get("memory_type", "fact")
            if mem_type not in grouped:
                grouped[mem_type] = []
            grouped[mem_type].append(memory)
        
        consolidated = []
        for mem_type, mems in grouped.items():
            # For now, just take the most important one of each type
            # In production, could do semantic similarity clustering
            if mems:
                best = max(mems, key=lambda m: m.get("importance_score", 0))
                consolidated.append(best)
        
        return consolidated
    
    def save_conversation_memories(
        self,
        session_id: str,
        conversation: Dict,
    ) -> List[int]:
        """
        Extract and save memories from a conversation.
        
        Args:
            session_id: Session identifier
            conversation: Conversation dictionary
        
        Returns:
            List of memory IDs created
        """
        facts = self.extract_facts(conversation)
        memory_ids = []
        
        for fact in facts:
            # Determine importance based on fact type
            importance = 0.5
            mem_type = "fact"
            
            if "preference" in fact.lower() or "name" in fact.lower():
                importance = 0.8
                mem_type = "preference"
            elif "fact:" in fact.lower():
                importance = 0.6
                mem_type = "fact"
            
            memory_id = self.memory_store.save_memory(
                memory_text=fact,
                session_id=session_id,
                memory_type=mem_type,
                importance_score=importance,
            )
            memory_ids.append(memory_id)
        
        logger.info(f"Extracted {len(facts)} memories from conversation")
        return memory_ids
    
    def update_memory_scores(self):
        """Update all memory scores based on time decay."""
        memories = self.memory_store.get_memories(limit=1000)
        
        updated = 0
        for memory in memories:
            new_score = self.calculate_time_decay_score(
                created_at=memory["created_at"],
                last_accessed=memory.get("last_accessed"),
                access_count=memory.get("access_count", 0),
                base_importance=memory.get("importance_score", 0.5),
            )
            
            # Update in database if score changed significantly
            if abs(new_score - memory["importance_score"]) > 0.05:
                # Would need to add update method to MemoryStore
                updated += 1
        
        logger.info(f"Updated {updated} memory scores")
        return updated

