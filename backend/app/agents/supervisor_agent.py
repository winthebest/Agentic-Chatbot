"""Supervisor agent that routes queries to appropriate agents."""
import json
import re
from typing import Literal

from app.agents.model_routing import ModelRouter
from app.graph.state_schema import AgentState
from app.memory.memory_retrieval import MemoryRetrieval
from app.utils.logger import get_logger
from app.utils.message_utils import get_message_content

logger = get_logger(__name__)


class SupervisorAgent:
    """Supervisor agent that analyzes queries and routes to appropriate agents."""
    
    def __init__(self, memory_retrieval: MemoryRetrieval | None = None):
        self.router = ModelRouter()
        self.llm_client = self.router.get_supervisor_client()
        self.memory_retrieval = memory_retrieval
    
    async def route_query(self, state: AgentState) -> AgentState:
        """
        Analyze user query and decide which agent should handle it.
        
        Args:
            state: Current agent state
        
        Returns:
            Updated state with routing_decision
        """
        user_message = get_message_content(state["messages"][-1])
        session_id = state.get("context", {}).get("session_id")
        logger.info(f"Supervisor analyzing query: {user_message[:100]}")
        
        # Load relevant memories if available
        memory_context = ""
        if self.memory_retrieval and session_id:
            try:
                context = self.memory_retrieval.get_full_context(
                    query=user_message,
                    session_id=session_id,
                    include_history=False,
                    memory_top_k=3,
                )
                if context.get("memories"):
                    memory_context = f"\n\n{context['memories']}"
                    state["context"]["retrieved_memories"] = context["memories"]
            except Exception as e:
                logger.warning(f"Error loading memories: {e}")
        
        # Use LLM to analyze and route
        # Detect language from user message for better routing
        routing_prompt = f"""You are a multilingual AI assistant. Analyze the following user query and determine which agent should handle it.
{memory_context}

Available agents:
1. "rag" - ONLY for questions EXPLICITLY about uploaded documents. Look for keywords: "document", "tài liệu", "file", "PDF", "what did the document say", "trong tài liệu", "the uploaded file". If user asks a general question without mentioning documents, DO NOT use rag.
2. "web_search" - ONLY for current events, real-time information, breaking news, or very recent data (last few days/weeks). Look for keywords: "latest", "mới nhất", "current", "hiện tại", "recent", "news", "tin tức", "today", "hôm nay", "breaking". For historical facts, biographies, definitions, or general knowledge, DO NOT use web_search.
3. "general" - DEFAULT choice for most questions. Use for: general knowledge, biographies, historical facts, definitions, explanations, how things work, famous people, events, concepts. The LLM's training data should be sufficient to answer these questions.

**ROUTING PRIORITY:**
1. Use "general" by DEFAULT - most questions can be answered from LLM knowledge
2. Use "rag" ONLY if user explicitly mentions documents/files
3. Use "web_search" ONLY if asking about very recent/current events (last few days/weeks)

User query: {user_message}

**Important:** 
- Respond in the same language as the user query
- Prefer "general" agent unless there's a clear reason to use rag or web_search
- For biographies, historical facts, definitions → use "general"
- For "tell me about X", "what is X", "who is X" → use "general" (unless X is very recent news)

Respond with ONLY a JSON object in this exact format:
{{
    "agent": "rag" | "web_search" | "general",
    "reasoning": "Brief explanation of why this agent was chosen (in the same language as user query)"
}}

Examples:
- "What did the document say about X?" / "Tài liệu nói gì về X?" → {{"agent": "rag", "reasoning": "Explicitly asking about uploaded documents"}}
- "What's the latest news about AI?" / "Tin tức mới nhất về AI là gì?" → {{"agent": "web_search", "reasoning": "Asking for latest/current news"}}
- "What is machine learning?" / "Machine learning là gì?" → {{"agent": "general", "reasoning": "General knowledge question, LLM can answer"}}
- "Tell me about Faker" / "Kể tôi nghe về Faker" → {{"agent": "general", "reasoning": "Biographical question, LLM has knowledge about Faker"}}
- "Who is Faker?" / "Faker là ai?" → {{"agent": "general", "reasoning": "Biographical question, use LLM knowledge"}}
- "How many times has T1 won the world championship?" / "T1 đã thắng world championship bao nhiêu lần?" → {{"agent": "general", "reasoning": "Historical fact, LLM should know"}}
- "Tell me a joke" / "Kể cho tôi nghe một câu chuyện cười" → {{"agent": "general", "reasoning": "General conversation"}}
- "What happened in AI today?" / "Chuyện gì xảy ra với AI hôm nay?" → {{"agent": "web_search", "reasoning": "Asking about today's events"}}
"""
        
        try:
            response = await self.llm_client.generate_response(
                prompt=routing_prompt,
                history=[],
            )
            
            # Extract JSON from response
            routing_decision = self._parse_routing_response(response)
            
            state["routing_decision"] = routing_decision["agent"]
            state["current_agent"] = routing_decision["agent"]
            state["context"]["routing_reasoning"] = routing_decision.get("reasoning", "")
            
            logger.info(f"Supervisor routed to: {routing_decision['agent']}")
            
        except Exception as e:
            logger.error(f"Error in supervisor routing: {e}", exc_info=True)
            # Default to general if routing fails
            state["routing_decision"] = "general"
            state["current_agent"] = "general"
        
        return state
    
    def _parse_routing_response(self, response: str) -> dict:
        """Parse LLM response to extract routing decision."""
        # Try to extract JSON from response
        json_match = re.search(r'\{[^}]+\}', response, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group(0))
            except json.JSONDecodeError:
                pass
        
        # Fallback: simple keyword matching
        response_lower = response.lower()
        if "rag" in response_lower or "document" in response_lower:
            return {"agent": "rag", "reasoning": "Document-related query"}
        elif "web" in response_lower or "search" in response_lower or "current" in response_lower:
            return {"agent": "web_search", "reasoning": "Requires web search"}
        else:
            return {"agent": "general", "reasoning": "General conversation"}

