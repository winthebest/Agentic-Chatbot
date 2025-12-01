"""Critic agent that reviews and improves agent outputs."""
from app.agents.model_routing import ModelRouter
from app.graph.state_schema import AgentState
from app.utils.logger import get_logger
from app.utils.message_utils import get_message_content

logger = get_logger(__name__)


class CriticAgent:
    """Agent that critiques and improves outputs from other agents."""
    
    def __init__(self):
        self.router = ModelRouter()
        self.llm_client = self.router.get_critic_client()
    
    async def critique(self, state: AgentState) -> AgentState:
        """
        Review the output from another agent and suggest improvements.
        
        Args:
            state: Current agent state with agent output
        
        Returns:
            Updated state with critique and potentially improved answer
        """
        if not state.get("final_answer"):
            logger.warning("Critic: No answer to critique")
            return state
        
        answer = state["final_answer"]
        user_message = get_message_content(state["messages"][-1])
        agent_used = state.get("current_agent", "unknown")
        sources = state.get("sources") or []  # Handle None case
        
        logger.info(f"Critic reviewing output from {agent_used}")
        
        # Check if this is an error message or "no results" message
        is_error_message = (
            "couldn't find" in answer.lower() or 
            "unable to search" in answer.lower() or
            "error" in answer.lower() or
            "rate limit" in answer.lower() or
            "⚠️" in answer or
            "❌" in answer
        )
        
        if is_error_message and (not sources or len(sources) == 0):
            # Don't critique error messages - they're already clear
            logger.info("Critic: Skipping critique for error/no-results message")
            state["context"]["critique"] = {
                "quality_score": 7,
                "issues": [],
                "improvements": [],
                "improved_answer": None,
                "skipped": True,
                "reason": "Error or no-results message - no critique needed"
            }
            return state
        
        critique_prompt = f"""Review the following answer to a user question. Check for:
1. Accuracy and factual correctness
2. Completeness (does it fully answer the question?)
3. Clarity and coherence
4. Hallucination (made-up information not in sources)
5. Missing important information

User Question: {user_message}

Answer to Review:
{answer}

Sources Available: {len(sources) if sources else 0} sources

Provide a critique in this format:
{{
    "quality_score": 1-10,
    "issues": ["list of issues found"],
    "improvements": ["suggested improvements"],
    "improved_answer": "improved version of the answer (if needed)"
}}

If the answer is good (score >= 8), you can return the same answer in "improved_answer".
If there are issues, provide an improved version.
**IMPORTANT:** If the answer says "couldn't find" or "no information", do NOT make up information. Keep the original message."""
        
        try:
            critique_response = await self.llm_client.generate_response(
                prompt=critique_prompt,
                history=[],
            )
            
            # Parse critique (simplified - in production, use structured output)
            critique_data = self._parse_critique(critique_response)
            
            # Update answer if improved version is provided
            if critique_data.get("improved_answer"):
                state["final_answer"] = critique_data["improved_answer"]
                logger.info(f"Critic improved answer (score: {critique_data.get('quality_score', 'N/A')})")
            else:
                logger.info(f"Critic approved answer (score: {critique_data.get('quality_score', 'N/A')})")
            
            state["context"]["critique"] = critique_data
            state["agent_history"].append({
                "agent": "critic",
                "action": "critiqued_output",
                "quality_score": critique_data.get("quality_score"),
            })
            
        except Exception as e:
            logger.error(f"Critic error: {e}", exc_info=True)
            # Continue with original answer if critique fails
            state["context"]["critique"] = {"error": str(e)}
        
        return state
    
    def _parse_critique(self, response: str) -> dict:
        """Parse critique response from LLM."""
        import json
        import re
        
        # Try to extract JSON
        json_match = re.search(r'\{[^}]+\}', response, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group(0))
            except json.JSONDecodeError:
                pass
        
        # Fallback: simple parsing
        quality_match = re.search(r'quality[_\s]*score[:\s]*(\d+)', response, re.IGNORECASE)
        quality_score = int(quality_match.group(1)) if quality_match else 7
        
        return {
            "quality_score": quality_score,
            "issues": [],
            "improvements": [],
            "improved_answer": None,
            "raw_response": response,
        }

