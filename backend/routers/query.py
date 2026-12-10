"""
Query Router
Handles Q&A, semantic search, and knowledge graph requests
"""
import time
from typing import Optional, List

from fastapi import APIRouter, HTTPException, Query
from loguru import logger

from models.schemas import (
    QueryRequest, QueryResponse, SearchRequest, SearchResponse,
    SearchResult, KnowledgeGraphResponse, GraphNode, GraphEdge,
    SourceChunk, ConfidenceLevel
)
from services.rag_pipeline import RAGPipeline
from services.embeddings import EmbeddingService

router = APIRouter(prefix="/query", tags=["Query"])
rag = RAGPipeline()
embedder = EmbeddingService()


@router.post("/ask", response_model=QueryResponse)
async def ask_question(request: QueryRequest):
    """Ask a question and get a RAG-powered answer from uploaded documents"""
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")

    logger.info(f"Query received: {request.question[:80]}...")

    try:
        result = await rag.query(
            question=request.question,
            top_k=request.top_k,
            document_ids=request.document_ids,
            chat_history=[m.model_dump() for m in (request.chat_history or [])],
        )

        # Map to response schema
        sources = [
            SourceChunk(
                document_id=s.get("document_id", ""),
                document_name=s.get("document_name", "Unknown"),
                page_number=s.get("page_number"),
                chunk_text=s.get("chunk_text", ""),
                relevance_score=s.get("relevance_score", 0.0),
                chunk_index=s.get("chunk_index", 0),
            )
            for s in result.get("sources", [])
        ]

        confidence_map = {"high": ConfidenceLevel.HIGH, "medium": ConfidenceLevel.MEDIUM, "low": ConfidenceLevel.LOW}

        return QueryResponse(
            question=result["question"],
            answer=result["answer"],
            confidence=confidence_map.get(result["confidence"], ConfidenceLevel.LOW),
            confidence_score=result["confidence_score"],
            sources=sources,
            related_topics=result.get("related_topics", []),
            related_keywords=result.get("related_keywords", []),
            processing_time_ms=result["processing_time_ms"],
            tokens_used=result.get("tokens_used"),
        )
    except Exception as e:
        logger.error(f"Query error: {e}")
        raise HTTPException(status_code=500, detail=f"Query failed: {str(e)}")


@router.post("/search", response_model=SearchResponse)
async def semantic_search(request: SearchRequest):
    """Hybrid search (Dense + BM25 + Cross-Encoder reranking) across the knowledge base"""
    start = time.time()
    try:
        query_embedding = embedder.embed_query(request.query)
        from services.vector_store import VectorStoreService
        from services.reranker import RerankerService

        vs = VectorStoreService()
        reranker = RerankerService()
        candidates = vs.hybrid_search(
            query_text=request.query,
            query_embedding=query_embedding,
            top_k=max(request.top_k * 2, 15),
            document_ids=request.document_ids,
        )
        raw_results = reranker.rerank(request.query, candidates, top_k=request.top_k)
        elapsed_ms = int((time.time() - start) * 1000)

        results = [
            SearchResult(
                chunk_text=r["chunk_text"],
                document_name=r["document_name"],
                document_id=r["document_id"],
                page_number=r.get("page_number"),
                relevance_score=r["relevance_score"],
                highlight=r["chunk_text"][:200] + "..." if len(r["chunk_text"]) > 200 else r["chunk_text"],
            )
            for r in raw_results
        ]

        return SearchResponse(
            query=request.query,
            results=results,
            total_results=len(results),
            search_time_ms=elapsed_ms,
        )
    except Exception as e:
        logger.error(f"Search error: {e}")
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


@router.get("/knowledge-graph", response_model=KnowledgeGraphResponse)
async def get_knowledge_graph(document_id: Optional[str] = Query(None)):
    """Get document knowledge graph nodes and edges"""
    try:
        graph = rag.build_knowledge_graph(document_id=document_id)
        nodes = [GraphNode(**n) for n in graph["nodes"]]
        edges = [GraphEdge(**e) for e in graph["edges"]]
        return KnowledgeGraphResponse(nodes=nodes, edges=edges, document_id=document_id)
    except Exception as e:
        logger.error(f"Knowledge graph error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/suggest")
async def get_suggestions():
    """Get example question suggestions grounded in uploaded documents when available"""
    from services.document_processor import documents_metadata

    suggestions = []
    for doc in list(documents_metadata.values())[:3]:
        for topic in doc.get("top_topics", [])[:2]:
            suggestions.append(f"What does {doc['filename']} say about {topic}?")

    defaults = [
        "Summarize the key points from the uploaded documents",
        "What are the main topics covered in the knowledge base?",
        "List the most important concepts and definitions",
        "Compare the main findings across uploaded documents",
        "What conclusions or recommendations are mentioned?",
        "What key metrics, dates, or requirements appear in the documents?",
    ]
    for item in defaults:
        if item not in suggestions:
            suggestions.append(item)

    return {"suggestions": suggestions[:8]}
