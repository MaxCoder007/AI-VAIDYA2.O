"""
KnowledgeRAG - FastAPI Backend
Main application entry point
"""
import os
from contextlib import asynccontextmanager
from loguru import logger

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse

from utils.config import settings
from routers import upload, query


# ─── Startup / Shutdown ────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("KnowledgeRAG starting up...")
    # Pre-warm embedding model and vector store
    try:
        from services.embeddings import EmbeddingService
        from services.vector_store import VectorStoreService
        from services.reranker import RerankerService
        emb = EmbeddingService()
        vs = VectorStoreService()
        reranker = RerankerService()
        logger.success("Embedding model, vector store, and reranker ready")
    except Exception as e:
        logger.error(f"Startup warning: {e}")
    yield
    logger.info("KnowledgeRAG shutting down...")


# ─── App Instance ──────────────────────────────────────────────────
app = FastAPI(
    title="KnowledgeRAG API",
    description="General-Purpose Retrieval-Augmented Generation (RAG) API for Document Q&A",
    version=settings.app_version,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# ─── CORS ─────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list + ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Routers ──────────────────────────────────────────────────────
app.include_router(upload.router, prefix="/api/v1")
app.include_router(query.router, prefix="/api/v1")


# ─── Health Check ─────────────────────────────────────────────────
@app.get("/", tags=["Health"])
async def root():
    return {"message": "KnowledgeRAG API is running", "version": settings.app_version}


@app.get("/api/v1/health", tags=["Health"])
async def health_check():
    from services.embeddings import EmbeddingService
    from services.vector_store import VectorStoreService
    from services.document_processor import documents_metadata

    try:
        emb = EmbeddingService()
        vs = VectorStoreService()
        stats = vs.get_collection_stats()
        return {
            "status": "healthy",
            "version": settings.app_version,
            "vector_db_status": stats["status"],
            "llm_provider": settings.llm_provider,
            "total_documents": len(documents_metadata),
            "total_chunks": stats["total_chunks"],
            "embedding_model": settings.embedding_model,
            "reranker_model": settings.reranker_model if settings.enable_reranker else None,
            "hybrid_search": settings.enable_hybrid_search,
            "has_llm_api": settings.has_llm,
        }
    except Exception as e:
        return JSONResponse(
            status_code=503,
            content={"status": "unhealthy", "error": str(e)}
        )


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error. Please try again."}
    )


# ─── Run ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=True,
        log_level="info",
    )
