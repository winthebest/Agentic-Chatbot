"""Model routing utilities for different agents."""
from app.utils.models_llm import LLMClient
from app.utils.settings import get_settings


class ModelRouter:
    """Route different agents to appropriate models."""
    
    def __init__(self):
        self.settings = get_settings()
        self._clients = {}
    
    def get_client(self, agent_type: str = "default") -> LLMClient:
        """
        Get LLM client for specific agent type.
        
        Args:
            agent_type: Type of agent (supervisor, rag, web_search, critic, default)
        
        Returns:
            LLMClient instance
        """
        # For now, all agents use the same model
        # Can be extended to use different models per agent
        if agent_type not in self._clients:
            self._clients[agent_type] = LLMClient(self.settings)
        return self._clients[agent_type]
    
    def get_supervisor_client(self) -> LLMClient:
        """Get client for supervisor agent."""
        return self.get_client("supervisor")
    
    def get_rag_client(self) -> LLMClient:
        """Get client for RAG agent."""
        return self.get_client("rag")
    
    def get_web_search_client(self) -> LLMClient:
        """Get client for web search agent."""
        return self.get_client("web_search")
    
    def get_critic_client(self) -> LLMClient:
        """Get client for critic agent."""
        return self.get_client("critic")

