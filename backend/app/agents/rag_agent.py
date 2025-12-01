"""RAG agent for document-based queries."""
from app.agents.model_routing import ModelRouter
from app.graph.state_schema import AgentState
from app.rag.embeddings import EmbeddingGenerator
from app.rag.vector_store import VectorStore
from app.utils.logger import get_logger
from app.utils.message_utils import get_message_content, messages_to_dict_list

logger = get_logger(__name__)


class RAGAgent:
    """Agent that handles queries using RAG (Retrieval-Augmented Generation)."""
    
    def __init__(self):
        self.router = ModelRouter()
        self.llm_client = self.router.get_rag_client()
        self.embedding_gen = EmbeddingGenerator()
        # Auto-detect dimension from embedding model
        test_embedding = self.embedding_gen.generate_embedding("test")
        expected_dimension = len(test_embedding)
        self.vector_store = VectorStore(
            persist_directory="app/data/vector_db",
            expected_dimension=expected_dimension
        )
    
    async def process_query(self, state: AgentState) -> AgentState:
        """
        Process query using RAG system.
        
        Args:
            state: Current agent state
        
        Returns:
            Updated state with answer and sources
        """
        user_message = get_message_content(state["messages"][-1])
        logger.info(f"RAG Agent processing query: {user_message[:100]}")
        
        # Search for relevant document chunks
        sources = []
        context_text = ""
        
        try:
            query_embedding = self.embedding_gen.generate_embedding(user_message)
            rag_results = self.vector_store.search(
                query_embedding=query_embedding,
                n_results=5,  # Get more results for better context
            )
            
            if rag_results:
                sources = [
                    {
                        "text": result["text"],
                        "metadata": result["metadata"],
                        "distance": result.get("distance"),
                    }
                    for result in rag_results
                ]
                
                # Build context from retrieved chunks
                context_parts = []
                for result in rag_results:
                    filename = result["metadata"].get("filename", "Unknown")
                    chunk_text = result["text"]
                    context_parts.append(f"[From {filename}]:\n{chunk_text}")
                
                if context_parts:
                    context_text = "\n\n---\n\n".join(context_parts)
                    logger.info(f"RAG Agent found {len(rag_results)} relevant chunks")
            else:
                logger.warning("RAG Agent: No relevant documents found")
                state["final_answer"] = "I couldn't find any relevant information in the uploaded documents. Please make sure you have uploaded documents and try again."
                state["sources"] = []
                return state
                
        except Exception as e:
            error_str = str(e).lower()
            logger.error(f"RAG search failed: {e}", exc_info=True)
            
            # Check if it's a dimension mismatch error
            if "dimension" in error_str or "dimensionality" in error_str:
                state["final_answer"] = (
                    "⚠️ **Embedding Model Changed**\n\n"
                    "The embedding model has been changed, but the existing vector database "
                    "was created with a different model. The collection has been recreated.\n\n"
                    "**Action Required:**\n"
                    "Please re-upload your documents so they can be indexed with the new embedding model.\n\n"
                    "The old documents are no longer accessible, but you can upload them again."
                )
            else:
                state["final_answer"] = f"Error searching documents: {str(e)}"
            state["sources"] = []
            return state
        
        # Generate answer using LLM with RAG context
        # Support multilingual responses
        enhanced_prompt = f"""Context from documents:
{context_text}

---
You are a helpful multilingual AI assistant. Based on the above context from uploaded documents, answer the following question accurately and comprehensively. 

**Important:** Answer in the same language as the user's question. If the user asks in Vietnamese, respond in Vietnamese. If in English, respond in English.

If the context doesn't contain enough information, say so clearly.

Question: {user_message}

Answer (in the same language as the question):"""
        
        try:
            answer = await self.llm_client.generate_response(
                prompt=enhanced_prompt,
                history=messages_to_dict_list(state["messages"][:-1]),  # Exclude current message
            )
            
            state["final_answer"] = answer
            state["sources"] = sources
            state["context"]["rag_context"] = context_text
            state["agent_history"].append({
                "agent": "rag",
                "action": "processed_query",
                "sources_found": len(sources),
            })
            
            logger.info("RAG Agent generated answer successfully")
            
        except Exception as e:
            logger.error(f"RAG Agent LLM error: {e}", exc_info=True)
            state["final_answer"] = f"Error generating answer: {str(e)}"
            state["sources"] = sources
        
        return state

