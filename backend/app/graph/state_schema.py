"""State schema for LangGraph multi-agent system."""
from typing import Annotated, Literal, TypedDict

from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    """
    Shared state for multi-agent workflow.
    
    Fields:
        messages: List of messages in the conversation
        current_agent: Current active agent name
        context: Additional context from agents
        final_answer: Final answer to return to user
        sources: Sources from RAG or web search
        agent_history: History of agent actions
        needs_critique: Whether output needs critic review
    """
    messages: Annotated[list, add_messages]
    current_agent: str
    context: dict
    final_answer: str | None
    sources: list[dict] | None
    agent_history: list[dict]
    needs_critique: bool
    routing_decision: Literal["rag", "web_search", "general", "critic"] | None


# Initial state factory
def create_initial_state(user_message: str) -> AgentState:
    """
    Create initial state from user message.
    
    Note: LangGraph's add_messages will convert dict messages to HumanMessage objects.
    Use message_utils.get_message_content() to extract content safely.
    """
    # Use dict format - LangGraph will convert to HumanMessage automatically
    return {
        "messages": [{"role": "user", "content": user_message}],
        "current_agent": "supervisor",
        "context": {},
        "final_answer": None,
        "sources": None,
        "agent_history": [],
        "needs_critique": False,
        "routing_decision": None,
    }

