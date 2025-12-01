"""Memory store for persistent conversation and memory storage."""
import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from app.utils.logger import get_logger

logger = get_logger(__name__)


class MemoryStore:
    """SQLite-based storage for conversations and memories."""
    
    def __init__(self, db_path: str = "app/data/memory_store/memories.db"):
        """
        Initialize memory store.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_database()
    
    def _init_database(self):
        """Initialize database tables."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Conversations table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                user_message TEXT NOT NULL,
                bot_message TEXT NOT NULL,
                metadata TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Memories table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                memory_text TEXT NOT NULL,
                memory_type TEXT,
                importance_score REAL DEFAULT 0.5,
                last_accessed TEXT,
                access_count INTEGER DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Sessions table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                session_id TEXT PRIMARY KEY,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                last_accessed TEXT DEFAULT CURRENT_TIMESTAMP,
                metadata TEXT
            )
        """)
        
        # Create indexes
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_conversations_session ON conversations(session_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_conversations_timestamp ON conversations(timestamp)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_memories_session ON memories(session_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_memories_importance ON memories(importance_score)")
        
        conn.commit()
        conn.close()
        logger.info(f"Memory store initialized at {self.db_path}")
    
    def save_conversation(
        self,
        session_id: str,
        user_message: str,
        bot_message: str,
        metadata: Optional[Dict] = None,
    ) -> int:
        """
        Save a conversation turn.
        
        Args:
            session_id: Session identifier
            user_message: User's message
            bot_message: Bot's response
            metadata: Optional metadata
        
        Returns:
            Conversation ID
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        timestamp = datetime.now().isoformat()
        metadata_json = json.dumps(metadata) if metadata else None
        
        cursor.execute("""
            INSERT INTO conversations (session_id, timestamp, user_message, bot_message, metadata)
            VALUES (?, ?, ?, ?, ?)
        """, (session_id, timestamp, user_message, bot_message, metadata_json))
        
        conversation_id = cursor.lastrowid
        
        # Update session last_accessed
        cursor.execute("""
            INSERT OR REPLACE INTO sessions (session_id, last_accessed)
            VALUES (?, ?)
        """, (session_id, timestamp))
        
        conn.commit()
        conn.close()
        
        logger.debug(f"Saved conversation {conversation_id} for session {session_id}")
        return conversation_id
    
    def get_conversation_history(
        self,
        session_id: str,
        limit: int = 50,
    ) -> List[Dict]:
        """
        Get conversation history for a session.
        
        Args:
            session_id: Session identifier
            limit: Maximum number of conversations to return
        
        Returns:
            List of conversation dictionaries
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT * FROM conversations
            WHERE session_id = ?
            ORDER BY timestamp DESC
            LIMIT ?
        """, (session_id, limit))
        
        rows = cursor.fetchall()
        conn.close()
        
        conversations = []
        for row in rows:
            conversations.append({
                "id": row["id"],
                "session_id": row["session_id"],
                "timestamp": row["timestamp"],
                "user_message": row["user_message"],
                "bot_message": row["bot_message"],
                "metadata": json.loads(row["metadata"]) if row["metadata"] else {},
            })
        
        # Return in chronological order
        return list(reversed(conversations))
    
    def save_memory(
        self,
        memory_text: str,
        session_id: Optional[str] = None,
        memory_type: str = "fact",
        importance_score: float = 0.5,
    ) -> int:
        """
        Save a memory.
        
        Args:
            memory_text: Memory content
            session_id: Optional session identifier
            memory_type: Type of memory (fact, preference, context, etc.)
            importance_score: Importance score (0.0 to 1.0)
        
        Returns:
            Memory ID
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        timestamp = datetime.now().isoformat()
        
        cursor.execute("""
            INSERT INTO memories (session_id, memory_text, memory_type, importance_score, last_accessed, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (session_id, memory_text, memory_type, importance_score, timestamp, timestamp))
        
        memory_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        logger.debug(f"Saved memory {memory_id}: {memory_text[:50]}...")
        return memory_id
    
    def get_memories(
        self,
        session_id: Optional[str] = None,
        limit: int = 20,
        min_importance: float = 0.0,
    ) -> List[Dict]:
        """
        Get memories, optionally filtered by session.
        
        Args:
            session_id: Optional session filter
            limit: Maximum number of memories
            min_importance: Minimum importance score
        
        Returns:
            List of memory dictionaries
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        if session_id:
            cursor.execute("""
                SELECT * FROM memories
                WHERE session_id = ? AND importance_score >= ?
                ORDER BY importance_score DESC, last_accessed DESC
                LIMIT ?
            """, (session_id, min_importance, limit))
        else:
            cursor.execute("""
                SELECT * FROM memories
                WHERE importance_score >= ?
                ORDER BY importance_score DESC, last_accessed DESC
                LIMIT ?
            """, (min_importance, limit))
        
        rows = cursor.fetchall()
        conn.close()
        
        memories = []
        for row in rows:
            memories.append({
                "id": row["id"],
                "session_id": row["session_id"],
                "memory_text": row["memory_text"],
                "memory_type": row["memory_type"],
                "importance_score": row["importance_score"],
                "last_accessed": row["last_accessed"],
                "access_count": row["access_count"],
                "created_at": row["created_at"],
            })
        
        return memories
    
    def update_memory_access(self, memory_id: int):
        """Update memory access timestamp and count."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        timestamp = datetime.now().isoformat()
        
        cursor.execute("""
            UPDATE memories
            SET last_accessed = ?, access_count = access_count + 1
            WHERE id = ?
        """, (timestamp, memory_id))
        
        conn.commit()
        conn.close()
    
    def create_session(self, session_id: str, metadata: Optional[Dict] = None) -> bool:
        """Create a new session."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        timestamp = datetime.now().isoformat()
        metadata_json = json.dumps(metadata) if metadata else None
        
        try:
            cursor.execute("""
                INSERT INTO sessions (session_id, created_at, last_accessed, metadata)
                VALUES (?, ?, ?, ?)
            """, (session_id, timestamp, timestamp, metadata_json))
            
            conn.commit()
            conn.close()
            logger.info(f"Created session {session_id}")
            return True
        except sqlite3.IntegrityError:
            # Session already exists
            conn.close()
            return False
    
    def get_session(self, session_id: str) -> Optional[Dict]:
        """Get session information."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM sessions WHERE session_id = ?", (session_id,))
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return {
                "session_id": row["session_id"],
                "created_at": row["created_at"],
                "last_accessed": row["last_accessed"],
                "metadata": json.loads(row["metadata"]) if row["metadata"] else {},
            }
        return None
    
    def list_sessions(self, limit: int = 50) -> List[Dict]:
        """List all sessions."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT * FROM sessions
            ORDER BY last_accessed DESC
            LIMIT ?
        """, (limit,))
        
        rows = cursor.fetchall()
        conn.close()
        
        sessions = []
        for row in rows:
            sessions.append({
                "session_id": row["session_id"],
                "created_at": row["created_at"],
                "last_accessed": row["last_accessed"],
                "metadata": json.loads(row["metadata"]) if row["metadata"] else {},
            })
        
        return sessions
    
    def delete_session(self, session_id: str) -> bool:
        """Delete a session and all its data."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute("DELETE FROM conversations WHERE session_id = ?", (session_id,))
            cursor.execute("DELETE FROM memories WHERE session_id = ?", (session_id,))
            cursor.execute("DELETE FROM sessions WHERE session_id = ?", (session_id,))
            
            conn.commit()
            conn.close()
            logger.info(f"Deleted session {session_id}")
            return True
        except Exception as e:
            logger.error(f"Error deleting session {session_id}: {e}")
            conn.close()
            return False

