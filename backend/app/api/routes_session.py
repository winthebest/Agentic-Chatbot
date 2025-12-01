"""Session management API routes."""
from uuid import uuid4

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.memory.memory_retrieval import MemoryRetrieval
from app.memory.memory_store import MemoryStore
from app.utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/session", tags=["session"])

# Initialize memory components
memory_store = MemoryStore()
memory_retrieval = MemoryRetrieval(memory_store=memory_store)


class SessionCreateRequest(BaseModel):
    metadata: dict | None = None


class SessionResponse(BaseModel):
    session_id: str
    created_at: str
    last_accessed: str
    metadata: dict


class ConversationResponse(BaseModel):
    id: int
    session_id: str
    timestamp: str
    user_message: str
    bot_message: str
    metadata: dict


class MemoryResponse(BaseModel):
    id: int
    session_id: str | None
    memory_text: str
    memory_type: str
    importance_score: float
    last_accessed: str | None
    access_count: int
    created_at: str


@router.post("/new", response_model=SessionResponse)
async def create_session(request: SessionCreateRequest = SessionCreateRequest()):
    """Create a new session."""
    session_id = str(uuid4())
    
    success = memory_store.create_session(
        session_id=session_id,
        metadata=request.metadata,
    )
    
    if not success:
        raise HTTPException(status_code=400, detail="Session already exists")
    
    session = memory_store.get_session(session_id)
    if not session:
        raise HTTPException(status_code=500, detail="Failed to create session")
    
    logger.info(f"Created new session: {session_id}")
    return SessionResponse(**session)


@router.get("/{session_id}", response_model=SessionResponse)
async def get_session(session_id: str):
    """Get session information."""
    session = memory_store.get_session(session_id)
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return SessionResponse(**session)


@router.get("/{session_id}/history", response_model=list[ConversationResponse])
async def get_session_history(session_id: str, limit: int = 50):
    """Get conversation history for a session."""
    conversations = memory_store.get_conversation_history(
        session_id=session_id,
        limit=limit,
    )
    
    return [ConversationResponse(**conv) for conv in conversations]


@router.get("/{session_id}/memories", response_model=list[MemoryResponse])
async def get_session_memories(
    session_id: str,
    limit: int = 20,
    min_importance: float = 0.0,
):
    """Get memories for a session."""
    memories = memory_store.get_memories(
        session_id=session_id,
        limit=limit,
        min_importance=min_importance,
    )
    
    return [MemoryResponse(**mem) for mem in memories]


@router.delete("/{session_id}")
async def delete_session(session_id: str):
    """Delete a session and all its data."""
    success = memory_store.delete_session(session_id)
    
    if not success:
        raise HTTPException(status_code=404, detail="Session not found")
    
    logger.info(f"Deleted session: {session_id}")
    return {"message": f"Session {session_id} deleted successfully"}


@router.get("/", response_model=list[SessionResponse])
async def list_sessions(limit: int = 50):
    """List all sessions."""
    sessions = memory_store.list_sessions(limit=limit)
    return [SessionResponse(**session) for session in sessions]

