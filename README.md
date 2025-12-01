# Agentic Assistant

An advanced agentic assistant chatbot built with LangGraph and FastAPI that handles complex, multi-step user queries through a multi-agent architecture. Features persistent memory, document processing with RAG, web search, and a modern React web interface.

## Key Features

- **Multi-Agent Architecture**: Specialized agents for web search, document analysis, and general chat
- **Web Search**: Finds and summarizes information from the internet using DuckDuckGo
- **Document Processing**: Upload and analyze PDFs, DOCX, TXT, CSV, XLSX, and code files with RAG
- **Long-Term Memory**: Stores and retrieves user preferences and facts across sessions
- **Modern React Interface**: Clean, responsive web UI with real-time chat and agent visualization
- **Multiple LLM Providers**: Supports Ollama (local models) and Google Gemini (optional)

## Architecture

The assistant uses a supervisor-agent architecture built with LangGraph:

**Supervisor Agent** (Routes requests to appropriate specialized agents)
- RAG Agent (Answers questions about uploaded documents)
- Web Search Agent (Searches the web using DuckDuckGo)
- General Chat Agent (Uses LLM knowledge for general questions)
- Critic Agent (Reviews and improves agent outputs)

## Prerequisites

- Python 3.10+
- Node.js 14+ (for React frontend)
- Ollama installed and running (for local LLM)
- Google API key for Gemini (optional, if using Gemini instead of Ollama)

## Installation

1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd agentic-assistant
   ```

2. Create and activate a virtual environment:
   ```bash
   python -m venv env
   source env/bin/activate  # On Windows: env\Scripts\activate
   ```

3. Install Python dependencies:
   ```bash
   cd backend
   pip install -r requirements.txt
   ```

4. Pull required Ollama model:
   ```bash
   ollama pull qwen2.5-coder:7b
   ```

5. Install frontend dependencies:
   ```bash
   cd ../frontend
   npm install
   ```

6. Set up environment variables:
   Create a `.env` file in the `backend` directory:
   ```env
   # LLM Provider (ollama or gemini)
   LLM_PROVIDER=ollama
   
   # Ollama settings (if using Ollama)
   OLLAMA_BASE_URL=http://localhost:11434
   OLLAMA_MODEL=qwen2.5-coder:7b
   
   # Google Gemini settings (optional, if using Gemini)
   GEMINI_API_KEY=your_google_api_key
   GEMINI_MODEL=gemini-1.5-flash
   
   # CORS origins (for frontend)
   ALLOW_ORIGINS=http://localhost:5173
   ```

## Usage

### Web Interface

1. Start the backend API server:
   ```bash
   cd backend
   conda activate agentic-assistant  # or your virtual environment
   uvicorn app.main:app --reload --port 8000
   ```
   The backend runs on http://localhost:8000

2. In a new terminal, start the React frontend:
   ```bash
   cd frontend
   npm run dev
   ```
   The frontend is accessible at http://localhost:5173

3. Open your browser to http://localhost:5173

### API Server

Run just the backend API:
```bash
cd backend
uvicorn app.main:app --reload --port 8000
```

Key API endpoints:
- `POST /api/chat` - Send a chat message and receive a response
- `POST /api/documents/upload` - Upload and process a document
- `POST /api/session/new` - Create a new session
- `GET /api/session/{id}/history` - Get conversation history
- `GET /api/session/{id}/memories` - Get extracted memories

## Agent System

The assistant uses specialized agents for different tasks:

- **Supervisor Agent**: Analyzes queries and routes to appropriate agents
- **RAG Agent**: Answers questions about uploaded documents using semantic search
- **Web Search Agent**: Searches the web using DuckDuckGo for real-time information
- **General Chat Agent**: Uses LLM knowledge for general questions and conversations
- **Critic Agent**: Reviews and improves outputs from other agents

## Document Processing

Supported formats: PDF, DOCX, TXT, CSV, XLSX, and code files.

Workflow:
1. Upload documents through the web interface
2. System automatically processes and creates embeddings
3. Ask detailed questions about document content
4. RAG agent retrieves relevant chunks and generates responses

## Configuration

### Environment Variables

Create a `.env` file in the `backend` directory:

```env
# LLM Provider: "ollama" or "gemini"
LLM_PROVIDER=ollama

# Ollama settings (if LLM_PROVIDER=ollama)
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen2.5-coder:7b

# Google Gemini settings (if LLM_PROVIDER=gemini)
GEMINI_API_KEY=your_google_api_key
GEMINI_MODEL=gemini-1.5-flash

# CORS origins (comma-separated)
ALLOW_ORIGINS=http://localhost:5173
```

### LLM Providers

1. **Ollama** (default, recommended):
   - Install and start [Ollama](https://ollama.com/)
   - Pull required model:
     ```bash
     ollama pull qwen2.5-coder:7b
     ```
   - Set `LLM_PROVIDER=ollama` in `.env`

2. **Google Gemini** (optional):
   - Get API key from [Google AI Studio](https://makersuite.google.com/app/apikey)
   - Set `LLM_PROVIDER=gemini` and `GEMINI_API_KEY` in `.env`
   - Uses `gemini-1.5-flash` model by default

## Project Structure

```
agentic-assistant/
├── backend/
│   ├── app/
│   │   ├── agents/          # Agent implementations
│   │   │   ├── supervisor_agent.py
│   │   │   ├── rag_agent.py
│   │   │   ├── web_search_agent.py
│   │   │   └── critic_agent.py
│   │   ├── api/             # FastAPI routes
│   │   │   ├── routes_chat.py
│   │   │   ├── routes_document.py
│   │   │   └── routes_session.py
│   │   ├── graph/           # LangGraph workflow
│   │   │   ├── agent_graph.py
│   │   │   └── state_schema.py
│   │   ├── memory/          # Memory system
│   │   │   ├── memory_store.py
│   │   │   ├── long_term_memory.py
│   │   │   └── memory_retrieval.py
│   │   ├── rag/             # RAG components
│   │   │   ├── document_loader.py
│   │   │   ├── chunking.py
│   │   │   ├── embeddings.py
│   │   │   └── vector_store.py
│   │   ├── tools/            # Agent tools
│   │   │   ├── web_search_tool.py
│   │   │   └── rag_tool.py
│   │   └── utils/            # Utilities
│   │       ├── models_llm.py
│   │       ├── settings.py
│   │       └── logger.py
│   ├── data/
│   │   ├── uploaded/         # Uploaded files
│   │   ├── vector_db/        # ChromaDB storage
│   │   └── memory_store/     # SQLite memory database
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/       # React components
│   │   │   ├── ChatWindow.jsx
│   │   │   ├── FileUploader.jsx
│   │   │   ├── SessionSidebar.jsx
│   │   │   ├── AgentTimeline.jsx
│   │   │   └── MemoryHighlights.jsx
│   │   ├── api/              # API client functions
│   │   └── App.jsx
│   └── package.json
└── README.md
```

## Troubleshooting

Common issues:

- **Port already in use**: Kill the process or change the port in the command
- **Network Error**: Ensure backend API runs on port 8000 and frontend can access it
- **Ollama not found**: Install Ollama and ensure it's running on `http://localhost:11434`
- **Model not found**: Pull the required model with `ollama pull qwen2.5-coder:7b`
- **Document processing failures**: Check that ChromaDB and sentence-transformers are installed
- **CORS errors**: Verify `ALLOW_ORIGINS` in `.env` matches your frontend URL

Enable verbose logging:
```bash
# Logs are automatically written to backend/logs.txt
tail -f backend/logs.txt
```

## Development

### Adding New Agents

1. Create agent file in `backend/app/agents/`
2. Implement agent class with `process_query` method
3. Add node to `agent_graph.py`
4. Update supervisor routing logic

### Modifying RAG Pipeline

- **Change chunking**: Edit `backend/app/rag/chunking.py`
- **Change embeddings**: Edit `backend/app/rag/embeddings.py` (default: BAAI/bge-m3)
- **Change vector store**: Edit `backend/app/rag/vector_store.py`

## License

MIT License - see LICENSE file for details

## Acknowledgments

- [LangGraph](https://langchain-ai.github.io/langgraph/) for agent orchestration
- [FastAPI](https://fastapi.tiangolo.com/) for the backend framework
- [ChromaDB](https://www.trychroma.com/) for vector storage
- [Ollama](https://ollama.com/) for local LLM runtime
- [React](https://reactjs.org/) for the frontend framework

## Contact

If you have any questions or concerns, please contact me via:
- Email: p.votrongtien@gmail.com
- Facebook: https://www.facebook.com/neitrong.20/
