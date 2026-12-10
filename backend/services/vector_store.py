"""
Vector Store Service using ChromaDB
Handles document storage and semantic retrieval
"""
import math
import re
from collections import Counter
from typing import List, Dict, Optional
from loguru import logger

from utils.config import settings


def _tokenize(text: str) -> List[str]:
    return re.findall(r"[a-zA-Z0-9]{2,}", text.lower())


class VectorStoreService:
    _instance: Optional["VectorStoreService"] = None
    _client = None
    _collection = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if self._client is None:
            self._init_chroma()

    def _init_chroma(self):
        try:
            import chromadb
            from chromadb.config import Settings as ChromaSettings

            logger.info(f"Initializing ChromaDB at: {settings.chroma_persist_dir}")
            self._client = chromadb.PersistentClient(
                path=settings.chroma_persist_dir,
            )
            self._collection = self._client.get_or_create_collection(
                name=settings.chroma_collection_name,
                metadata={"hnsw:space": "cosine"},
            )
            logger.success(
                f"ChromaDB ready. Collection '{settings.chroma_collection_name}' "
                f"has {self._collection.count()} documents."
            )
        except Exception as e:
            logger.error(f"ChromaDB initialization failed: {e}")
            raise

    def add_documents(
        self,
        ids: List[str],
        texts: List[str],
        embeddings: List[List[float]],
        metadatas: List[Dict],
    ):
        """Add document chunks to ChromaDB"""
        if not texts:
            return
        try:
            # ChromaDB upsert to avoid duplicates
            self._collection.upsert(
                ids=ids,
                embeddings=embeddings,
                documents=texts,
                metadatas=metadatas,
            )
            logger.debug(f"Stored {len(texts)} chunks in ChromaDB")
        except Exception as e:
            logger.error(f"ChromaDB add error: {e}")
            raise

    def query(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        document_ids: Optional[List[str]] = None,
    ) -> Dict:
        """Semantic search in ChromaDB"""
        try:
            total = self._collection.count()
            if total == 0:
                return {"ids": [[]], "documents": [[]], "metadatas": [[]], "distances": [[]]}

            where = None
            if document_ids and len(document_ids) == 1:
                where = {"document_id": document_ids[0]}
            elif document_ids and len(document_ids) > 1:
                where = {"document_id": {"$in": document_ids}}

            results = self._collection.query(
                query_embeddings=[query_embedding],
                n_results=min(top_k, total),
                where=where,
                include=["documents", "metadatas", "distances"],
            )
            return results
        except Exception as e:
            logger.error(f"ChromaDB query error: {e}")
            return {"ids": [[]], "documents": [[]], "metadatas": [[]], "distances": [[]]}

    def delete_document(self, document_id: str):
        """Delete all chunks for a document"""
        try:
            results = self._collection.get(
                where={"document_id": document_id},
                include=["documents"],
            )
            if results and results["ids"]:
                self._collection.delete(ids=results["ids"])
                logger.info(f"Deleted {len(results['ids'])} chunks for doc {document_id}")
        except Exception as e:
            logger.error(f"Delete error: {e}")
            raise

    def get_collection_stats(self) -> Dict:
        try:
            count = self._collection.count()
            return {"total_chunks": count, "status": "healthy"}
        except Exception as e:
            return {"total_chunks": 0, "status": f"error: {e}"}

    def is_ready(self) -> bool:
        try:
            self._collection.count()
            return True
        except:
            return False

    def search_text(
        self,
        query_embedding: List[float],
        top_k: int = 10,
        document_ids: Optional[List[str]] = None,
    ) -> List[Dict]:
        """Dense vector search returning formatted chunk dictionaries."""
        raw = self.query(query_embedding, top_k, document_ids)
        results = []
        ids = raw.get("ids", [[]])[0]
        docs = raw.get("documents", [[]])[0]
        metas = raw.get("metadatas", [[]])[0]
        dists = raw.get("distances", [[]])[0]

        for idx, (doc, meta, dist) in enumerate(zip(docs, metas, dists)):
            score = max(0.0, min(1.0, 1.0 - dist))
            chunk_id = ids[idx] if idx < len(ids) else f"{meta.get('document_id', '')}_{meta.get('chunk_index', idx)}"
            results.append({
                "chunk_id": chunk_id,
                "chunk_text": doc,
                "document_name": meta.get("document_name", "Unknown"),
                "document_id": meta.get("document_id", ""),
                "page_number": meta.get("page_number"),
                "chunk_index": meta.get("chunk_index", 0),
                "relevance_score": round(score, 4),
            })
        return results

    def get_all_chunks(self, document_ids: Optional[List[str]] = None) -> List[Dict]:
        """Fetch stored chunks (optionally filtered by document_ids) for lexical BM25 scoring."""
        try:
            if self._collection.count() == 0:
                return []
            where = None
            if document_ids and len(document_ids) == 1:
                where = {"document_id": document_ids[0]}
            elif document_ids and len(document_ids) > 1:
                where = {"document_id": {"$in": document_ids}}

            raw = self._collection.get(where=where, include=["documents", "metadatas"])
            ids = raw.get("ids", [])
            docs = raw.get("documents", [])
            metas = raw.get("metadatas", [])
            return [
                {
                    "chunk_id": cid,
                    "chunk_text": doc,
                    "document_name": meta.get("document_name", "Unknown"),
                    "document_id": meta.get("document_id", ""),
                    "page_number": meta.get("page_number"),
                    "chunk_index": meta.get("chunk_index", 0),
                }
                for cid, doc, meta in zip(ids, docs, metas)
            ]
        except Exception as e:
            logger.error(f"ChromaDB get_all_chunks error: {e}")
            return []

    def bm25_search(
        self,
        query_text: str,
        top_k: int = 10,
        document_ids: Optional[List[str]] = None,
        k1: float = 1.5,
        b: float = 0.75,
    ) -> List[Dict]:
        """BM25Okapi lexical search over stored chunks for exact term and acronym matching."""
        query_tokens = _tokenize(query_text)
        if not query_tokens:
            return []

        chunks = self.get_all_chunks(document_ids=document_ids)
        if not chunks:
            return []

        tokenized_docs = [_tokenize(c["chunk_text"]) for c in chunks]
        n_docs = len(tokenized_docs)
        avgdl = sum(len(doc) for doc in tokenized_docs) / max(n_docs, 1)

        # Document frequency for query terms only
        query_terms = set(query_tokens)
        df = {term: sum(1 for doc in tokenized_docs if term in doc) for term in query_terms}

        scored = []
        for chunk, doc_tokens in zip(chunks, tokenized_docs):
            if not doc_tokens:
                continue
            tf_counts = Counter(doc_tokens)
            dl = len(doc_tokens)
            score = 0.0
            for term in query_tokens:
                freq = tf_counts.get(term, 0)
                if freq == 0:
                    continue
                idf = math.log((n_docs - df[term] + 0.5) / (df[term] + 0.5) + 1.0)
                denom = freq + k1 * (1.0 - b + b * (dl / max(avgdl, 1.0)))
                score += idf * ((freq * (k1 + 1.0)) / denom)
            if score > 0.0:
                item = dict(chunk)
                item["bm25_score"] = round(score, 4)
                scored.append(item)

        scored.sort(key=lambda x: x["bm25_score"], reverse=True)
        return scored[:top_k]

    def hybrid_search(
        self,
        query_text: str,
        query_embedding: List[float],
        top_k: int = 10,
        document_ids: Optional[List[str]] = None,
        dense_weight: float = 0.65,
        bm25_weight: float = 0.35,
        rrf_k: int = 60,
    ) -> List[Dict]:
        """Fuse dense vector search and BM25 lexical search using Reciprocal Rank Fusion (RRF)."""
        candidate_k = max(top_k * 3, 15)
        dense_results = self.search_text(query_embedding, top_k=candidate_k, document_ids=document_ids)

        if not settings.enable_hybrid_search:
            return dense_results[:top_k]

        bm25_results = self.bm25_search(query_text, top_k=candidate_k, document_ids=document_ids)
        if not bm25_results:
            return dense_results[:top_k]

        fused: Dict[str, Dict] = {}
        max_rrf = (dense_weight + bm25_weight) / (rrf_k + 1)

        for rank, item in enumerate(dense_results, 1):
            cid = item["chunk_id"]
            entry = fused.setdefault(cid, dict(item))
            entry["dense_score"] = item["relevance_score"]
            entry["rrf_score"] = entry.get("rrf_score", 0.0) + dense_weight / (rrf_k + rank)

        for rank, item in enumerate(bm25_results, 1):
            cid = item["chunk_id"]
            entry = fused.setdefault(cid, dict(item))
            entry["bm25_score"] = item.get("bm25_score", 0.0)
            entry["rrf_score"] = entry.get("rrf_score", 0.0) + bm25_weight / (rrf_k + rank)

        ranked = list(fused.values())
        for item in ranked:
            # Blend normalized RRF rank score with dense cosine score when available
            rrf_norm = min(1.0, item.get("rrf_score", 0.0) / max(max_rrf, 1e-9))
            dense_score = item.get("dense_score", 0.0)
            item["relevance_score"] = round(0.55 * rrf_norm + 0.45 * dense_score, 4)

        ranked.sort(key=lambda x: (x.get("rrf_score", 0.0), x.get("relevance_score", 0.0)), reverse=True)
        return ranked[:top_k]
