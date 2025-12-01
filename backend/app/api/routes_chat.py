import asyncio
from typing import Dict, List
from uuid import uuid4

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.graph.agent_graph import AgentGraph
from app.graph.state_schema import create_initial_state
from app.utils.logger import get_logger

logger = get_logger(__name__)


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None


class Source(BaseModel):
    text: str
    metadata: dict
    distance: float | None = None


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    history: List[ChatMessage]
    sources: List[Source] | None = None
    agent_history: List[dict] | None = None
    current_agent: str | None = None


class SessionStore:
    """In-memory session store; production apps should replace this."""

    def __init__(self) -> None:
        self._sessions: Dict[str, List[ChatMessage]] = {}
        self._lock = asyncio.Lock()

    async def append(self, session_id: str, message: ChatMessage) -> List[ChatMessage]:
        async with self._lock:
            if session_id not in self._sessions:
                self._sessions[session_id] = []
            self._sessions[session_id].append(message)
            return list(self._sessions[session_id])

    async def get(self, session_id: str) -> List[ChatMessage]:
        async with self._lock:
            return list(self._sessions.get(session_id, []))


router = APIRouter(prefix="/chat", tags=["chat"])
session_store = SessionStore()

# Initialize agent graph
agent_graph = AgentGraph()


@router.post("/", response_model=ChatResponse)
async def create_chat_completion(payload: ChatRequest) -> ChatResponse:
    logger.info(f"Chat request received: {payload.message[:100]}")
    session_id = payload.session_id or str(uuid4())

    history = await session_store.get(session_id)
    user_message = ChatMessage(role="user", content=payload.message.strip())
    history.append(user_message)

    # Create initial state for agent graph
    initial_state = create_initial_state(payload.message.strip())
    
    # Add session_id to context for memory system
    initial_state["context"]["session_id"] = session_id
    
    try:
        # Run agent graph
        final_state = await agent_graph.run(initial_state)
        
        # Extract results
        reply_text = final_state.get("final_answer", "I apologize, but I couldn't generate a response.")
        sources_data = final_state.get("sources", [])
        
        # Format sources for response
        sources = None
        if sources_data:
            sources = []
            for src in sources_data:
                if isinstance(src, dict):
                    source_obj = Source(
                        text=src.get("snippet") or src.get("text", ""),
                        metadata=src.get("metadata", {}),
                        distance=src.get("distance"),
                    )
                    sources.append(source_obj)
        
        logger.info(f"Agent workflow completed. Agent used: {final_state.get('current_agent', 'unknown')}")
        
    except Exception as e:
        logger.error(f"Error in agent graph: {e}", exc_info=True)
        reply_text = f"Error processing request: {str(e)}"
        sources = None

    assistant_message = ChatMessage(role="assistant", content=reply_text)
    await session_store.append(session_id, user_message)
    await session_store.append(session_id, assistant_message)

    return ChatResponse(
        session_id=session_id,
        reply=reply_text,
        history=await session_store.get(session_id),
        sources=sources,
        agent_history=final_state.get("agent_history", []),
        current_agent=final_state.get("current_agent"),
    )


@router.post("/stream", response_model=ChatResponse)
async def create_chat_completion_stream(payload: ChatRequest):
    """Stream agent workflow execution."""
    from fastapi.responses import StreamingResponse
    import json
    
    logger.info(f"Stream chat request received: {payload.message[:100]}")
    session_id = payload.session_id or str(uuid4())
    
    initial_state = create_initial_state(payload.message.strip())
    
    async def generate_stream():
        try:
            async for state_update in agent_graph.astream(initial_state):
                # Yield state updates as JSON
                yield f"data: {json.dumps(state_update, default=str)}\n\n"
        except Exception as e:
            logger.error(f"Error streaming agent graph: {e}", exc_info=True)
            yield f"data: {json.dumps({'error': str(e)})}\n\n"
    
    return StreamingResponse(generate_stream(), media_type="text/event-stream")

