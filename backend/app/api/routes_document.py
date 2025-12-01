"""API routes for document upload and RAG query."""
import os
import shutil
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.rag.chunking import DocumentChunker
from app.rag.document_loader import DocumentLoader
from app.rag.embeddings import EmbeddingGenerator
from app.rag.vector_store import VectorStore
from app.utils.logger import get_logger

logger = get_logger(__name__)


class QueryRequest(BaseModel):
    query: str
    n_results: int = 5


class QueryResponse(BaseModel):
    results: list
    query: str


class DocumentInfo(BaseModel):
    id: str
    filename: str
    file_type: str
    file_size: int
    upload_date: str
    num_chunks: int


router = APIRouter(prefix="/documents", tags=["documents"])

# Initialize RAG components
UPLOAD_DIR = Path("app/data/uploaded")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

CHUNKER = DocumentChunker(chunk_size=1000, chunk_overlap=200)
EMBEDDING_GEN = EmbeddingGenerator()
# Auto-detect dimension from embedding model
_test_embedding = EMBEDDING_GEN.generate_embedding("test")
_expected_dimension = len(_test_embedding)
VECTOR_STORE = VectorStore(
    persist_directory="app/data/vector_db",
    expected_dimension=_expected_dimension
)


@router.post("/upload")
async def upload_document(file: UploadFile = File(...)) -> JSONResponse:
    """
    Upload a document, process it, and store in vector database.

    Supported formats: PDF, DOCX, TXT, MD, CSV, XLSX, and code files (.py, .js, .java, etc.)
    """
    logger.info(f"Document upload requested: {file.filename}")
    
    if not DocumentLoader.is_supported(file.filename or ""):
        logger.warning(f"Unsupported file type: {file.filename}")
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Supported: {DocumentLoader.SUPPORTED_EXTENSIONS}",
        )

    # Save uploaded file
    file_id = str(uuid4())
    file_ext = Path(file.filename or "").suffix
    saved_path = UPLOAD_DIR / f"{file_id}{file_ext}"

    try:
        with open(saved_path, "wb") as f:
            shutil.copyfileobj(file.file, f)

        # Load document
        text, metadata = DocumentLoader.load_document(str(saved_path))
        if not text.strip():
            logger.error(f"Document is empty: {file.filename}")
            raise HTTPException(status_code=400, detail="Document is empty or could not be extracted")

        # Chunk document
        chunks = CHUNKER.chunk_text(text, metadata)
        if not chunks:
            logger.error(f"Failed to create chunks: {file.filename}")
            raise HTTPException(status_code=400, detail="Failed to create chunks from document")

        logger.info(f"Created {len(chunks)} chunks from {file.filename}")

        # Generate embeddings
        chunk_texts = [chunk["text"] for chunk in chunks]
        embeddings = EMBEDDING_GEN.generate_embeddings(chunk_texts)

        # Store in vector database
        chunk_metadatas = [chunk["metadata"] for chunk in chunks]
        chunk_ids = [f"{file_id}_chunk_{i}" for i in range(len(chunks))]

        VECTOR_STORE.add_documents(
            texts=chunk_texts,
            embeddings=embeddings,
            metadatas=chunk_metadatas,
            ids=chunk_ids,
        )

        logger.info(f"Document processed successfully: {file.filename}")

        return JSONResponse(
            content={
                "message": "Document uploaded and processed successfully",
                "document_id": file_id,
                "filename": metadata["filename"],
                "num_chunks": len(chunks),
                "file_size": metadata["file_size"],
            }
        )

    except Exception as e:
        logger.error(f"Error processing document: {e}", exc_info=True)
        # Clean up on error
        if saved_path.exists():
            saved_path.unlink()
        raise HTTPException(status_code=500, detail=f"Error processing document: {str(e)}")


@router.post("/query", response_model=QueryResponse)
async def query_documents(payload: QueryRequest) -> QueryResponse:
    """
    Search for similar documents using RAG.

    Returns top-k most similar chunks based on query embedding.
    """
    logger.info(f"Document query: {payload.query[:100]}")
    try:
        # Generate query embedding
        query_embedding = EMBEDDING_GEN.generate_embedding(payload.query)

        # Search vector store
        results = VECTOR_STORE.search(
            query_embedding=query_embedding,
            n_results=payload.n_results,
        )

        logger.info(f"Found {len(results)} results")
        return QueryResponse(query=payload.query, results=results)

    except Exception as e:
        logger.error(f"Error querying documents: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error querying documents: {str(e)}")


@router.get("/", response_model=list[DocumentInfo])
async def list_documents() -> list[DocumentInfo]:
    """List all uploaded documents with metadata."""
    try:
        all_docs = VECTOR_STORE.get_all_documents()

        # Group chunks by document
        doc_map: dict[str, dict] = {}
        for doc in all_docs:
            meta = doc["metadata"]
            filename = meta.get("filename", "unknown")
            file_id = filename  # Use filename as key for grouping

            if file_id not in doc_map:
                doc_map[file_id] = {
                    "id": meta.get("document_id", str(uuid4())),
                    "filename": filename,
                    "file_type": meta.get("file_type", "unknown"),
                    "file_size": meta.get("file_size", 0),
                    "upload_date": meta.get("upload_date", ""),
                    "num_chunks": 0,
                }
            doc_map[file_id]["num_chunks"] += 1

        return [DocumentInfo(**doc) for doc in doc_map.values()]

    except Exception as e:
        logger.error(f"Error listing documents: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error listing documents: {str(e)}")


@router.delete("/{document_id}")
async def delete_document(document_id: str) -> JSONResponse:
    """
    Delete a document and all its chunks from vector store.

    Also removes the original uploaded file.
    """
    logger.info(f"Deleting document: {document_id}")
    try:
        # Find all chunks for this document
        all_docs = VECTOR_STORE.get_all_documents()
        chunks_to_delete = [
            doc["id"] for doc in all_docs if document_id in doc["id"]
        ]

        # Delete from vector store
        deleted_count = 0
        for chunk_id in chunks_to_delete:
            if VECTOR_STORE.delete_document(chunk_id):
                deleted_count += 1

        # Try to delete uploaded file
        uploaded_files = list(UPLOAD_DIR.glob(f"{document_id}*"))
        for file_path in uploaded_files:
            try:
                file_path.unlink()
            except Exception:
                pass

        logger.info(f"Deleted {deleted_count} chunks for document {document_id}")

        return JSONResponse(
            content={
                "message": f"Document deleted successfully",
                "document_id": document_id,
                "chunks_deleted": deleted_count,
            }
        )

    except Exception as e:
        logger.error(f"Error deleting document: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error deleting document: {str(e)}")


@router.get("/stats")
async def get_stats() -> JSONResponse:
    """Get vector store statistics."""
    try:
        stats = VECTOR_STORE.get_collection_stats()
        return JSONResponse(content=stats)
    except Exception as e:
        logger.error(f"Error getting stats: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error getting stats: {str(e)}")

