"""LangGraph workflow for multi-agent system."""
from typing import Literal

from langgraph.graph import END, StateGraph

from app.agents.critic_agent import CriticAgent
from app.agents.rag_agent import RAGAgent
from app.agents.supervisor_agent import SupervisorAgent
from app.agents.web_search_agent import WebSearchAgent
from app.graph.state_schema import AgentState
from app.memory.long_term_memory import LongTermMemory
from app.memory.memory_retrieval import MemoryRetrieval
from app.memory.memory_store import MemoryStore
from app.utils.logger import get_logger
from app.utils.message_utils import get_message_content, messages_to_dict_list

logger = get_logger(__name__)


class AgentGraph:
    """LangGraph workflow for multi-agent orchestration."""
    
    def __init__(self):
        # Initialize memory system
        self.memory_store = MemoryStore()
        self.long_term_memory = LongTermMemory(self.memory_store)
        self.memory_retrieval = MemoryRetrieval(
            memory_store=self.memory_store,
            long_term_memory=self.long_term_memory,
        )
        
        # Initialize agents with memory
        self.supervisor = SupervisorAgent(memory_retrieval=self.memory_retrieval)
        self.rag_agent = RAGAgent()
        self.web_search_agent = WebSearchAgent()
        self.critic_agent = CriticAgent()
        
        # Build graph
        self.graph = self._build_graph()
        self.compiled_graph = self.graph.compile()
    
    def _build_graph(self) -> StateGraph:
        """Build the LangGraph workflow."""
        workflow = StateGraph(AgentState)
        
        # Add nodes
        workflow.add_node("supervisor", self._supervisor_node)
        workflow.add_node("rag", self._rag_node)
        workflow.add_node("web_search", self._web_search_node)
        workflow.add_node("general", self._general_node)
        workflow.add_node("critic", self._critic_node)
        
        # Set entry point
        workflow.set_entry_point("supervisor")
        
        # Add conditional edges from supervisor
        workflow.add_conditional_edges(
            "supervisor",
            self._route_after_supervisor,
            {
                "rag": "rag",
                "web_search": "web_search",
                "general": "general",
            }
        )
        
        # All agent nodes go to critic
        workflow.add_edge("rag", "critic")
        workflow.add_edge("web_search", "critic")
        workflow.add_edge("general", "critic")
        
        # Critic goes to END
        workflow.add_edge("critic", END)
        
        return workflow
    
    async def _supervisor_node(self, state: AgentState) -> AgentState:
        """Supervisor node that routes queries."""
        logger.info("Graph: Executing supervisor node")
        return await self.supervisor.route_query(state)
    
    async def _rag_node(self, state: AgentState) -> AgentState:
        """RAG agent node."""
        logger.info("Graph: Executing RAG node")
        return await self.rag_agent.process_query(state)
    
    async def _web_search_node(self, state: AgentState) -> AgentState:
        """Web search agent node."""
        logger.info("Graph: Executing web search node")
        return await self.web_search_agent.process_query(state)
    
    async def _general_node(self, state: AgentState) -> AgentState:
        """General chat agent node - uses LLM's knowledge directly."""
        logger.info("Graph: Executing general node")
        from app.utils.models_llm import LLMClient
        from app.utils.settings import get_settings
        
        user_message = get_message_content(state["messages"][-1])
        settings = get_settings()
        llm_client = LLMClient(settings)
        
        # Enhanced prompt to encourage LLM to use its knowledge
        # Support multilingual responses
        enhanced_prompt = f"""
You are a helpful and knowledgeable multilingual AI assistant.

### LANGUAGE RULES
- Always respond in the **same language** as the user's question.
- If the question mixes languages, answer in the **dominant language** of the user_message.
- Do NOT translate the question unless the user explicitly asks.

### ANSWER STYLE
- Be clear, concise, structured, and helpful.
- Avoid unnecessary disclaimers such as “As an AI model…”.
- If information is uncertain, say so briefly and continue with the most reasonable knowledge.
- Do not hallucinate facts. If unknown, say “Tôi không chắc về phần này” or “I'm not certain about this part”.

### SAFETY
- Avoid harmful, illegal, or NSFW instructions.
- If the user asks such content, respond safely and provide harmless alternatives.

### TASK
Answer the following question using your knowledge.  
Be accurate and as comprehensive as needed, but avoid overly long answers.

**Question:** {user_message}

**Answer (same language as the question):**
"""

        
        try:
            answer = await llm_client.generate_response(
                prompt=enhanced_prompt,
                history=messages_to_dict_list(state["messages"][:-1]),
            )
            state["final_answer"] = answer
            state["sources"] = []  # Ensure sources is set (not None)
            state["agent_history"].append({
                "agent": "general",
                "action": "general_chat",
                "used_llm_knowledge": True,
            })
            logger.info("General agent answered using LLM knowledge")
        except Exception as e:
            logger.error(f"General agent error: {e}", exc_info=True)
            state["final_answer"] = f"Error: {str(e)}"
            state["sources"] = []  # Ensure sources is set even on error
        
        return state
    
    async def _critic_node(self, state: AgentState) -> AgentState:
        """Critic node that reviews outputs."""
        logger.info("Graph: Executing critic node")
        return await self.critic_agent.critique(state)
    
    def _route_after_supervisor(self, state: AgentState) -> Literal["rag", "web_search", "general"]:
        """Route after supervisor decision."""
        decision = state.get("routing_decision", "general")
        logger.info(f"Graph: Routing to {decision}")
        return decision
    
    async def run(self, initial_state: AgentState) -> AgentState:
        """
        Run the agent graph with initial state.
        
        Args:
            initial_state: Initial agent state
        
        Returns:
            Final state after graph execution
        """
        logger.info("Starting agent graph execution")
        
        # Extract session_id from context if available
        session_id = initial_state.get("context", {}).get("session_id")
        
        try:
            # Run the compiled graph
            final_state = await self.compiled_graph.ainvoke(initial_state)
            
            # Save conversation to memory
            if session_id and final_state.get("final_answer"):
                user_message = get_message_content(initial_state["messages"][-1])
                bot_message = final_state.get("final_answer", "")
                
                # Save conversation
                self.memory_store.save_conversation(
                    session_id=session_id,
                    user_message=user_message,
                    bot_message=bot_message,
                    metadata={
                        "agent_used": final_state.get("current_agent"),
                        "routing_decision": final_state.get("routing_decision"),
                    },
                )
                
                # Extract and save memories
                conversation = {
                    "user_message": user_message,
                    "bot_message": bot_message,
                }
                self.long_term_memory.save_conversation_memories(
                    session_id=session_id,
                    conversation=conversation,
                )
            
            logger.info("Agent graph execution completed")
            return final_state
        except Exception as e:
            logger.error(f"Error executing agent graph: {e}", exc_info=True)
            # Return error state
            initial_state["final_answer"] = f"Error in agent workflow: {str(e)}"
            return initial_state
    
    async def astream(self, initial_state: AgentState):
        """
        Stream agent graph execution for real-time updates.
        
        Args:
            initial_state: Initial agent state
        
        Yields:
            State updates as graph executes
        """
        logger.info("Starting agent graph stream")
        try:
            async for state in self.compiled_graph.astream(initial_state):
                yield state
        except Exception as e:
            logger.error(f"Error streaming agent graph: {e}", exc_info=True)
            yield {"error": str(e)}

