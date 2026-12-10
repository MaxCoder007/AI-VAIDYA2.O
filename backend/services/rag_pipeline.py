"""
RAG Pipeline Service
Orchestrates modern Hybrid Retrieval-Augmented Generation:
- Conversational query contextualization & multi-query expansion
- Hybrid Dense + BM25 search fused with Reciprocal Rank Fusion (RRF)
- Cross-Encoder neural reranking & duplicate chunk filtering
- Grounded generation with numbered inline citations
"""
import asyncio
import time
from typing import List, Dict, Optional, Tuple
from loguru import logger

from utils.config import settings
from services.embeddings import EmbeddingService
from services.vector_store import VectorStoreService
from services.reranker import RerankerService
from services.document_processor import extract_keywords, extract_topics


# ─── General RAG System Prompt ─────────────────────────────────────
SYSTEM_PROMPT = """You are KnowledgeRAG, a helpful and accurate AI Knowledge Assistant.
You ONLY answer questions based on the provided numbered context passages and any supplementary Web Search Results.

Rules:
1. ONLY use facts grounded in the provided context passages and Web Search Results.
2. Cite supporting passages inline using their bracketed number, e.g. [1], [2], or [Web 1].
3. If the context does not contain enough information, state clearly: "The uploaded knowledge base does not contain enough information to answer this question."
4. Use clear, structured, concise language.
5. NEVER fabricate facts, numbers, or citations outside the provided context.

Format your answer with:
- A direct answer to the question with inline citations [1], [2]
- Key supporting details (bulleted when helpful)
- A brief Sources list referencing the cited documents/pages"""


class RAGPipeline:
    def __init__(self):
        self.embedder = EmbeddingService()
        self.vector_store = VectorStoreService()
        self.reranker = RerankerService()
        self.llm_client = None
        self._init_llm()

    def _init_llm(self):
        """Initialize LLM client based on config"""
        provider = settings.llm_provider.lower()
        try:
            if provider == "groq" and settings.groq_api_key:
                from groq import Groq
                self.llm_client = Groq(api_key=settings.groq_api_key)
                self.llm_provider = "groq"
                logger.success(f"LLM: Groq ({settings.llm_model})")
            elif provider == "openai" and settings.openai_api_key:
                from openai import OpenAI
                self.llm_client = OpenAI(api_key=settings.openai_api_key)
                self.llm_provider = "openai"
                logger.success("LLM: OpenAI")
            elif provider == "ollama" and (
                settings.ollama_api_key
                or "localhost" in settings.ollama_base_url
                or "127.0.0.1" in settings.ollama_base_url
            ):
                from openai import OpenAI
                self.llm_client = OpenAI(
                    api_key=settings.ollama_api_key or "ollama",
                    base_url=settings.ollama_base_url,
                )
                self.llm_provider = "ollama"
                logger.success(f"LLM: Ollama ({settings.llm_model} @ {settings.ollama_base_url})")
            else:
                self.llm_client = None
                self.llm_provider = "fallback"
                logger.warning("No LLM API key found. Using context-only fallback mode.")
        except Exception as e:
            logger.error(f"LLM init error: {e}")
            self.llm_client = None
            self.llm_provider = "fallback"

    async def query(
        self,
        question: str,
        top_k: int = 5,
        document_ids: Optional[List[str]] = None,
        chat_history: Optional[List[Dict]] = None,
    ) -> Dict:
        """Main RAG query pipeline with hybrid retrieval, reranking, and grounded generation."""
        start_time = time.time()
        history = chat_history or []

        # Step 1: Contextualize conversational follow-ups & expand query variants
        search_queries = await self._contextualize_and_expand_query(question, history)
        primary_query = search_queries[0]

        # Step 2: Multi-query Hybrid Search (Dense + BM25 via RRF)
        candidate_k = max(top_k * settings.retrieval_candidate_multiplier, 15)
        merged_candidates: Dict[str, Dict] = {}

        for q_idx, q_text in enumerate(search_queries):
            q_embedding = await asyncio.to_thread(self.embedder.embed_query, q_text)
            hits = await asyncio.to_thread(
                self.vector_store.hybrid_search,
                query_text=q_text,
                query_embedding=q_embedding,
                top_k=candidate_k,
                document_ids=document_ids,
            )
            weight = 1.0 if q_idx == 0 else 0.75
            for rank, hit in enumerate(hits, 1):
                cid = hit["chunk_id"]
                entry = merged_candidates.setdefault(cid, dict(hit))
                entry["fusion_score"] = entry.get("fusion_score", 0.0) + weight / (60 + rank)
                if hit["relevance_score"] > entry.get("relevance_score", 0.0):
                    entry["relevance_score"] = hit["relevance_score"]

        candidates = sorted(
            merged_candidates.values(),
            key=lambda x: (x.get("fusion_score", 0.0), x.get("relevance_score", 0.0)),
            reverse=True,
        )

        # Step 3: Cross-Encoder Reranking & near-duplicate filtering
        retrieved = await asyncio.to_thread(
            self.reranker.rerank,
            primary_query,
            candidates[:candidate_k],
            top_k,
        )

        # Step 4: Compute calibrated confidence
        top_score = retrieved[0]["relevance_score"] if retrieved else 0.0
        confidence, confidence_level = self._compute_confidence(top_score, len(retrieved))

        # Step 5: Build numbered citation context
        context = self._build_context(retrieved) if retrieved else ""

        # Step 5.5: Conditional Web Search fallback only when local evidence is weak
        if settings.enable_web_search and (not retrieved or top_score < 0.45):
            web_context = await asyncio.to_thread(self._search_web, primary_query)
            if web_context:
                context = f"{context}\n\n--- Web Search Results ---\n{web_context}".strip()

        if not context.strip():
            return self._no_context_response(question, start_time)

        # Step 6: Generate grounded answer + track token usage
        answer, tokens_used = await self._generate_answer(question, context, history)

        # Step 7: Extract related topics and keywords
        related = self._extract_related(question + " " + answer)

        elapsed_ms = int((time.time() - start_time) * 1000)

        return {
            "question": question,
            "answer": answer,
            "confidence": confidence_level,
            "confidence_score": round(confidence, 4),
            "sources": retrieved[:top_k],
            "related_topics": related["topics"][:5],
            "related_keywords": related["keywords"][:5],
            "processing_time_ms": elapsed_ms,
            "tokens_used": tokens_used,
        }

    async def _contextualize_and_expand_query(
        self,
        question: str,
        chat_history: List[Dict],
    ) -> List[str]:
        """Rewrite follow-ups using chat history and generate an expansion query when enabled."""
        queries = [question.strip()]
        if not settings.enable_query_expansion:
            return queries

        if self.llm_client is not None and (chat_history or len(question.split()) >= 4):
            try:
                recent_history = "\n".join(
                    f"{m.get('role', 'user')}: {m.get('content', '')[:300]}"
                    for m in chat_history[-4:]
                )
                prompt = (
                    "Rewrite the user's question for document retrieval.\n"
                    "Line 1: A self-contained search query (resolving pronouns/references from chat history if present).\n"
                    "Line 2: One concise alternative phrasing using key synonyms or concepts.\n"
                    "Return ONLY those 2 lines with no numbering or extra text.\n\n"
                    f"Chat history:\n{recent_history or 'None'}\n\n"
                    f"Question: {question}"
                )
                raw_text, _ = await self._call_llm(
                    [{"role": "user", "content": prompt}],
                    max_tokens=120,
                    temperature=0.1,
                )
                lines = [ln.strip("-•1234567890. ").strip() for ln in raw_text.splitlines() if ln.strip()]
                if lines:
                    deduped = []
                    for ln in lines[:2]:
                        if ln and ln.lower() not in {x.lower() for x in deduped}:
                            deduped.append(ln)
                    if deduped:
                        return deduped
            except Exception as e:
                logger.debug(f"Query expansion skipped: {e}")

        # Lightweight keyword fallback query when chat history exists without LLM
        if chat_history:
            last_user = next(
                (m.get("content", "") for m in reversed(chat_history) if m.get("role") == "user"),
                "",
            )
            if last_user and len(question.split()) <= 7:
                queries.append(f"{last_user} {question}".strip())

        return queries

    def _build_context(self, chunks: List[Dict]) -> str:
        """Format retrieved chunks into numbered citation blocks"""
        parts = []
        for i, chunk in enumerate(chunks, 1):
            doc_name = chunk.get("document_name", "Unknown Document")
            page = chunk.get("page_number", "N/A")
            score = chunk.get("relevance_score", 0.0)
            text = chunk.get("chunk_text", "")
            parts.append(
                f"[{i}] Document: {doc_name} | Page: {page} | Relevance: {score:.2f}\n{text}"
            )
        return "\n\n---\n\n".join(parts)

    async def _call_llm(
        self,
        messages: List[Dict],
        max_tokens: int = 1024,
        temperature: float = 0.2,
    ) -> Tuple[str, Optional[int]]:
        """Invoke configured chat completion provider off the event loop."""
        model = "gpt-3.5-turbo" if self.llm_provider == "openai" else settings.llm_model
        response = await asyncio.to_thread(
            self.llm_client.chat.completions.create,
            model=model,
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
        )
        content = response.choices[0].message.content.strip()
        usage = getattr(response, "usage", None)
        tokens_used = getattr(usage, "total_tokens", None) if usage else None
        return content, tokens_used

    async def _generate_answer(
        self,
        question: str,
        context: str,
        chat_history: List[Dict],
    ) -> Tuple[str, Optional[int]]:
        """Generate grounded answer using LLM with retrieved context."""
        if self.llm_client is None:
            return self._fallback_answer(context, question), None

        messages = [{"role": "system", "content": SYSTEM_PROMPT}]

        # Add recent chat history (last 4 turns)
        for msg in chat_history[-4:]:
            messages.append({"role": msg.get("role", "user"), "content": msg.get("content", "")})

        # User query with context
        user_prompt = f"""Context from knowledge base:
{context}

Question: {question}

Answer based ONLY on the above context, citing sources inline as [1], [2], etc. If the context does not contain the answer, say so clearly."""

        messages.append({"role": "user", "content": user_prompt})

        try:
            if self.llm_provider in {"groq", "openai", "ollama"}:
                return await self._call_llm(messages, max_tokens=1024, temperature=0.2)
        except Exception as e:
            logger.error(f"LLM generation error: {e}")
        return self._fallback_answer(context, question), None

    def _fallback_answer(self, context: str, question: str) -> str:
        """Return structured context when no LLM is available"""
        if not context:
            return "The uploaded knowledge base and web search do not contain enough information to answer this question."
        return (
            f"**Answer based on retrieved knowledge:**\n\n"
            f"The following relevant passages were found:\n\n{context[:1500]}\n\n"
            f"*Note: Configure an LLM API key (e.g., GROQ_API_KEY, OPENAI_API_KEY, or OLLAMA_API_KEY) for AI-generated answers.*"
        )

    def _no_context_response(self, question: str, start_time: float) -> Dict:
        elapsed_ms = int((time.time() - start_time) * 1000)
        return {
            "question": question,
            "answer": "The knowledge base and web search do not contain enough information to answer this question. Please upload relevant documents or rephrase.",
            "confidence": "low",
            "confidence_score": 0.0,
            "sources": [],
            "related_topics": [],
            "related_keywords": [],
            "processing_time_ms": elapsed_ms,
            "tokens_used": None,
        }

    def _compute_confidence(self, top_score: float, num_results: int) -> Tuple[float, str]:
        """Compute calibrated confidence level from reranked/hybrid similarity scores."""
        if top_score >= 0.65 and num_results >= 2:
            return top_score, "high"
        elif top_score >= 0.40 and num_results >= 1:
            return top_score, "medium"
        else:
            return top_score, "low"

    def _extract_related(self, text: str) -> Dict[str, List[str]]:
        """Extract salient topics and keywords from the answer"""
        return {
            "topics": extract_topics(text, limit=5),
            "keywords": extract_keywords(text, limit=5),
        }

    def _search_web(self, query: str) -> str:
        """Perform a web search using duckduckgo to augment the context"""
        try:
            from duckduckgo_search import DDGS
            with DDGS() as ddgs:
                # Get top 3 search results
                results = list(ddgs.text(query, max_results=3))
                if not results:
                    return ""
                context = ""
                for i, r in enumerate(results, 1):
                    context += f"[Web {i}: {r.get('title')}]\n{r.get('body')}\n"
                return context
        except Exception as e:
            logger.error(f"Web search error: {e}")
            return ""

    def build_knowledge_graph(self, document_id: Optional[str] = None) -> Dict:
        """Build a dynamic document-topic-keyword knowledge graph from uploaded documents"""
        from services.document_processor import documents_metadata

        nodes = []
        edges = []
        node_ids = set()

        def add_node(node_id: str, label: str, node_type: str, description: str = ""):
            if node_id not in node_ids:
                nodes.append({
                    "id": node_id,
                    "label": label,
                    "type": node_type,
                    "description": description,
                    "size": 16 if node_type == "document" else 12 if node_type == "topic" else 9,
                })
                node_ids.add(node_id)

        for doc in documents_metadata.values():
            doc_id = doc.get("document_id", "")
            if document_id and doc_id != document_id:
                continue

            doc_node_id = f"doc_{doc_id}"
            add_node(
                doc_node_id,
                doc.get("filename", "Document"),
                "document",
                f"{doc.get('total_pages', 0)} pages · {doc.get('total_chunks', 0)} chunks",
            )

            topic_ids = []
            for topic in doc.get("top_topics", [])[:6]:
                topic_id = f"topic_{topic.lower().replace(' ', '_')}"
                add_node(topic_id, topic, "topic", "Extracted document topic")
                edges.append({"source": doc_node_id, "target": topic_id, "label": "covers", "weight": 1.0})
                topic_ids.append(topic_id)

            for kw in doc.get("top_keywords", [])[:8]:
                kw_id = f"kw_{kw.lower().replace(' ', '_')}"
                add_node(kw_id, kw, "keyword", "Frequent document keyword")
                edges.append({"source": doc_node_id, "target": kw_id, "label": "mentions", "weight": 0.9})
                if topic_ids:
                    edges.append({"source": topic_ids[0], "target": kw_id, "label": "related_to", "weight": 0.6})

        return {"nodes": nodes, "edges": edges}
