"""Web search agent for real-time information queries."""
from app.agents.model_routing import ModelRouter
from app.graph.state_schema import AgentState
from app.tools.web_search_tool import WebSearchTool
from app.utils.logger import get_logger
from app.utils.message_utils import get_message_content, messages_to_dict_list

logger = get_logger(__name__)


class WebSearchAgent:
    """Agent that handles queries requiring web search."""
    
    def __init__(self):
        self.router = ModelRouter()
        self.llm_client = self.router.get_web_search_client()
        self.search_tool = WebSearchTool()
    
    async def process_query(self, state: AgentState) -> AgentState:
        """
        Process query using web search.
        
        Args:
            state: Current agent state
        
        Returns:
            Updated state with answer and sources
        """
        user_message = get_message_content(state["messages"][-1])
        logger.info(f"Web Search Agent processing query: {user_message[:100]}")
        
        # Perform web search
        try:
            search_results = await self.search_tool.search(user_message, max_results=5, retry_count=2)
            
            if not search_results:
                # No results found (but search succeeded)
                state["final_answer"] = (
                    "I searched the web but couldn't find any relevant information about your query. "
                    "This could mean:\n"
                    "1. The information might not be available online\n"
                    "2. The search terms might need to be adjusted\n"
                    "3. Try using different keywords or rephrasing your question\n\n"
                    "**Note:** If you're asking about recent events or specific facts, the information might not be indexed yet."
                )
                state["sources"] = []
                state["agent_history"].append({
                    "agent": "web_search",
                    "action": "searched_web",
                    "results_found": 0,
                    "status": "no_results",
                })
                logger.warning("Web search returned no results")
                return state
            
            # Format search results for LLM
            search_context = "\n\n".join([
                f"Title: {r['title']}\nURL: {r['url']}\nContent: {r['snippet']}"
                for r in search_results
            ])
            
            # Generate answer based on search results + LLM knowledge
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

            
            answer = await self.llm_client.generate_response(
                prompt=enhanced_prompt,
                history=messages_to_dict_list(state["messages"][:-1]),
            )
            
            # Format sources
            sources = [
                {
                    "title": r["title"],
                    "url": r["url"],
                    "snippet": r["snippet"],
                    "type": "web_search",
                }
                for r in search_results
            ]
            
            state["final_answer"] = answer
            state["sources"] = sources
            state["context"]["web_search_results"] = search_results
            state["agent_history"].append({
                "agent": "web_search",
                "action": "searched_web",
                "results_found": len(search_results),
            })
            
            logger.info("Web Search Agent generated answer successfully")
            
        except Exception as e:
            logger.error(f"Web Search Agent error: {e}", exc_info=True)
            error_str = str(e).lower()
            
            # Store error in context for better handling
            state["context"]["search_error"] = str(e)
            
            if "rate limit" in error_str or "ratelimit" in error_str:
                state["final_answer"] = (
                    "⚠️ **Rate Limit Reached**\n\n"
                    "I've hit the rate limit for web searches. This happens when too many searches "
                    "are made in a short period.\n\n"
                    "**Solutions:**\n"
                    "1. Wait 2-3 minutes before trying again\n"
                    "2. Try a different search query\n"
                    "3. If you have documents uploaded, try asking about those instead\n\n"
                    f"Technical details: {str(e)}"
                )
            else:
                state["final_answer"] = (
                    f"❌ **Web Search Error**\n\n"
                    f"I encountered an error while searching the web: {str(e)}\n\n"
                    "Please try again in a moment, or rephrase your query."
                )
            state["sources"] = []
        
        return state

