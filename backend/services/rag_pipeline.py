"""
RAG Pipeline Service
Orchestrates retrieval-augmented generation for general document Q&A
"""
import time
from typing import List, Dict, Optional, Tuple
from loguru import logger

from utils.config import settings
from services.embeddings import EmbeddingService
from services.vector_store import VectorStoreService
from services.document_processor import extract_keywords, extract_topics


# ─── General RAG System Prompt ─────────────────────────────────────
SYSTEM_PROMPT = """You are KnowledgeRAG, a helpful and accurate AI Knowledge Assistant.
You ONLY answer questions based on the provided context from uploaded documents and supplementary Web Search Results.

Rules:
1. ONLY use information from the provided context passages and Web Search Results.
2. If the context doesn't contain enough information, say: "The knowledge base and web search do not contain enough information to answer this question."
3. Always cite which document/page or web source the information comes from.
4. Use clear, structured, accurate language.
5. NEVER fabricate information or use knowledge outside the provided context.
6. Keep answers comprehensive but focused on the question.

Format your answer as:
- Direct answer to the question
- Key supporting points (if multiple aspects)
- Relevant definitions or details (if applicable)
- Source citations"""


class RAGPipeline:
    def __init__(self):
        self.embedder = EmbeddingService()
        self.vector_store = VectorStoreService()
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
        """Main RAG query pipeline"""
        start_time = time.time()

        # Step 1: Embed the query
        query_embedding = self.embedder.embed_query(question)

        # Step 2: Retrieve relevant chunks
        retrieved = self.vector_store.search_text(
            query_embedding=query_embedding,
            top_k=top_k,
            document_ids=document_ids,
        )

        # Step 3: Compute confidence
        top_score = retrieved[0]["relevance_score"] if retrieved else 0.0
        confidence, confidence_level = self._compute_confidence(top_score, len(retrieved))

        # Step 4: Build context
        context = self._build_context(retrieved) if retrieved else ""
        
        # Step 4.5: Web search augmentation
        import asyncio
        web_context = await asyncio.to_thread(self._search_web, question)
        if web_context:
            context += f"\n\n--- Web Search Results ---\n{web_context}"

        if not context.strip():
            return self._no_context_response(question, start_time)

        # Step 5: Generate answer
        answer = await self._generate_answer(question, context, chat_history or [])

        # Step 6: Extract related topics and keywords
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
            "tokens_used": None,
        }

    def _build_context(self, chunks: List[Dict]) -> str:
        """Format retrieved chunks into a prompt context"""
        parts = []
        for i, chunk in enumerate(chunks, 1):
            doc_name = chunk.get("document_name", "Unknown Document")
            page = chunk.get("page_number", "N/A")
            text = chunk.get("chunk_text", "")
            parts.append(
                f"[Source {i}: {doc_name}, Page {page}]\n{text}"
            )
        return "\n\n---\n\n".join(parts)

    async def _generate_answer(
        self,
        question: str,
        context: str,
        chat_history: List[Dict],
    ) -> str:
        """Generate answer using LLM with retrieved context"""
        if self.llm_client is None:
            return self._fallback_answer(context, question)

        messages = [{"role": "system", "content": SYSTEM_PROMPT}]

        # Add recent chat history (last 4 turns)
        for msg in chat_history[-4:]:
            messages.append({"role": msg.get("role", "user"), "content": msg.get("content", "")})

        # User query with context
        user_prompt = f"""Context from knowledge base:
{context}

Question: {question}

Please answer based ONLY on the above context. If the information is not in the context, say so clearly."""

        messages.append({"role": "user", "content": user_prompt})

        try:
            if self.llm_provider in {"groq", "openai", "ollama"}:
                model = "gpt-3.5-turbo" if self.llm_provider == "openai" else settings.llm_model
                response = self.llm_client.chat.completions.create(
                    model=model,
                    messages=messages,
                    max_tokens=1024,
                    temperature=0.3,
                )
                return response.choices[0].message.content.strip()
        except Exception as e:
            logger.error(f"LLM generation error: {e}")
            return self._fallback_answer(context, question)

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
        """Compute confidence level from similarity scores"""
        if top_score >= 0.75 and num_results >= 3:
            return top_score, "high"
        elif top_score >= 0.50 and num_results >= 2:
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
                    context += f"[Web Source {i}: {r.get('title')}]\n{r.get('body')}\n"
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
