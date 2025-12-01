from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes_chat import router as chat_router
from app.api.routes_document import router as document_router
from app.api.routes_session import router as session_router
from app.utils.logger import get_logger
from app.utils.settings import get_settings

# Initialize logging
logger = get_logger(__name__)


def create_app() -> FastAPI:
    """Factory to create FastAPI application instance."""
    logger.info("Initializing FastAPI application...")
    settings = get_settings()

    app = FastAPI(
        title="Agentic Assistant API",
        version="0.1.0",
        description="Backend for the multi-agent AI assistant with RAG",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allow_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(chat_router, prefix="/api")
    app.include_router(document_router, prefix="/api")
    app.include_router(session_router, prefix="/api")

    @app.get("/")
    async def root():
        logger.info("Health check endpoint called")
        return {"status": "ok", "message": "Agentic Assistant backend is running"}

    logger.info("FastAPI application initialized successfully")
    return app


app = create_app()

