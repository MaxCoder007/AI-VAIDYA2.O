"""
Document Processing Service
Handles PDF/TXT/DOCX ingestion, text extraction, chunking, and embedding storage
"""
import os
import io
import re
import uuid
import json
import asyncio
from collections import Counter
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Tuple, Optional, Any

import fitz  # PyMuPDF
from loguru import logger
from PIL import Image

from utils.config import settings
from services.vector_store import VectorStoreService
from services.embeddings import EmbeddingService

# ─── General Stopwords for Keyword & Topic Extraction ──────────────
STOPWORDS = {
    "about", "above", "after", "again", "against", "all", "also", "am", "an",
    "and", "any", "are", "aren't", "as", "at", "be", "because", "been",
    "before", "being", "below", "between", "both", "but", "by", "can",
    "cannot", "could", "did", "do", "does", "doing", "down", "during", "each",
    "few", "for", "from", "further", "had", "has", "have", "having", "he",
    "her", "here", "hers", "herself", "him", "himself", "his", "how", "however",
    "into", "is", "it", "its", "itself", "just", "may", "might", "more", "most",
    "must", "my", "myself", "no", "nor", "not", "now", "of", "off", "on",
    "once", "only", "or", "other", "our", "ours", "ourselves", "out", "over",
    "own", "same", "shall", "she", "should", "since", "so", "some", "such",
    "than", "that", "the", "their", "theirs", "them", "themselves", "then",
    "there", "these", "they", "this", "those", "through", "to", "too", "under",
    "until", "up", "used", "using", "very", "was", "we", "were", "what",
    "when", "where", "which", "while", "who", "whom", "why", "will", "with",
    "would", "you", "your", "yours", "yourself", "yourselves", "document",
    "page", "section", "source", "based", "context", "information", "answer",
}


def extract_keywords(text: str, limit: int = 10) -> List[str]:
    """Extract the most frequent meaningful lowercase keywords from text."""
    tokens = re.findall(r"\b[a-zA-Z][a-zA-Z0-9_-]{3,}\b", text.lower())
    counts = Counter(t for t in tokens if t not in STOPWORDS)
    return [term for term, _ in counts.most_common(limit)]


def extract_topics(text: str, limit: int = 10) -> List[str]:
    """Extract salient multi-word topics or capitalized phrases from text."""
    phrases = re.findall(r"\b(?:[A-Z][a-zA-Z0-9]{2,}(?:\s+[A-Z][a-zA-Z0-9]{2,}){0,2})\b", text)
    filtered = [p.strip() for p in phrases if p.strip().lower() not in STOPWORDS]
    counts = Counter(filtered)
    topics = [topic for topic, _ in counts.most_common(limit)]
    if topics:
        return topics
    return [kw.title() for kw in extract_keywords(text, limit=limit)]


# ─── Progress & Persistent Metadata Store ──────────────────────────
METADATA_FILE = os.path.join(settings.chroma_persist_dir, "documents_metadata.json")
processing_status: Dict[str, Dict] = {}


def _load_persisted_metadata() -> Dict[str, Dict]:
    if os.path.exists(METADATA_FILE):
        try:
            with open(METADATA_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
        except Exception as e:
            logger.warning(f"Could not load persisted document metadata: {e}")
    return {}


def _save_persisted_metadata(metadata: Dict[str, Dict]):
    try:
        os.makedirs(settings.chroma_persist_dir, exist_ok=True)
        with open(METADATA_FILE, "w", encoding="utf-8") as f:
            json.dump(metadata, f, indent=2)
    except Exception as e:
        logger.warning(f"Could not persist document metadata: {e}")


documents_metadata: Dict[str, Dict] = _load_persisted_metadata()


class DocumentProcessor:
    def __init__(self):
        self.vector_store = VectorStoreService()
        self.embedder = EmbeddingService()

    # ─── Main Entry Point ──────────────────────────────────────────
    async def process_document(
        self,
        file_path: str,
        document_id: str,
        filename: str,
        file_size_mb: float,
    ) -> bool:
        """Full pipeline: extract → chunk → embed → store"""
        try:
            self._update_status(document_id, "processing", 0, filename)
            logger.info(f"Processing document: {filename} ({document_id})")

            # Step 1: Extract text
            self._update_status(document_id, "processing", 10, filename)
            pages = await self._extract_text(file_path, filename)
            total_pages = len(pages)
            logger.info(f"Extracted {total_pages} pages from {filename}")

            self._update_status(document_id, "processing", 30, filename, total_pages=total_pages)

            # Step 2: Chunk text
            chunks = self._chunk_pages(pages, document_id, filename)
            logger.info(f"Created {len(chunks)} chunks from {filename}")

            self._update_status(document_id, "processing", 50, filename,
                                total_pages=total_pages, chunks_created=len(chunks))

            # Step 3: Embed and store in ChromaDB
            await self._embed_and_store(chunks, document_id)
            self._update_status(document_id, "processing", 85, filename,
                                total_pages=total_pages, chunks_created=len(chunks))

            # Step 4: Analyze content
            all_text = " ".join([p["text"] for p in pages])
            top_keywords = extract_keywords(all_text, limit=10)
            top_topics = extract_topics(all_text, limit=10)

            # Step 5: Save metadata (and persist to disk)
            documents_metadata[document_id] = {
                "document_id": document_id,
                "filename": filename,
                "file_type": Path(filename).suffix.lower().strip("."),
                "file_size_mb": file_size_mb,
                "total_pages": total_pages,
                "total_chunks": len(chunks),
                "status": "completed",
                "uploaded_at": datetime.utcnow().isoformat(),
                "processed_at": datetime.utcnow().isoformat(),
                "top_keywords": top_keywords[:10],
                "top_topics": top_topics[:10],
                "language": "en",
            }
            _save_persisted_metadata(documents_metadata)

            self._update_status(document_id, "completed", 100, filename,
                                total_pages=total_pages, chunks_created=len(chunks))
            logger.success(f"Document {filename} processed successfully!")
            return True

        except Exception as e:
            logger.error(f"Error processing {filename}: {e}")
            self._update_status(document_id, "failed", 0, filename, error=str(e))
            if document_id in documents_metadata:
                documents_metadata[document_id]["status"] = "failed"
            return False

    # ─── Text Extraction ───────────────────────────────────────────
    async def _extract_text(self, file_path: str, filename: str) -> List[Dict]:
        """Extract text page-by-page from PDF, TXT, or DOCX"""
        ext = Path(filename).suffix.lower()

        if ext == ".pdf":
            pages = await asyncio.to_thread(self._extract_pdf, file_path)
        elif ext == ".txt":
            pages = self._extract_txt(file_path)
        elif ext in [".docx", ".doc"]:
            pages = await asyncio.to_thread(self._extract_docx, file_path)
        elif ext in [".png", ".jpg", ".jpeg"]:
            pages = await asyncio.to_thread(self._extract_image, file_path)
        else:
            raise ValueError(f"Unsupported file type: {ext}")

        # Translate to English if needed
        for page in pages:
            if page.get("text"):
                page["text"] = await asyncio.to_thread(self._translate_to_english, page["text"])
        
        return pages

    def _extract_pdf(self, file_path: str) -> List[Dict]:
        pages = []
        doc = fitz.open(file_path)
        for page_num in range(len(doc)):
            page = doc[page_num]
            text = page.get_text("text")
            if not text.strip():
                # Try OCR-like text extraction via blocks
                blocks = page.get_text("blocks")
                text = " ".join([b[4] for b in blocks if isinstance(b[4], str)])
            if text.strip():
                pages.append({
                    "page_number": page_num + 1,
                    "text": self._clean_text(text),
                })
        doc.close()
        return pages

    def _extract_txt(self, file_path: str) -> List[Dict]:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
        # Split into virtual "pages" of ~2000 chars
        lines = content.split("\n")
        pages, current_page, page_num = [], [], 1
        char_count = 0
        for line in lines:
            current_page.append(line)
            char_count += len(line)
            if char_count >= 2000:
                pages.append({"page_number": page_num, "text": self._clean_text("\n".join(current_page))})
                current_page, char_count, page_num = [], 0, page_num + 1
        if current_page:
            pages.append({"page_number": page_num, "text": self._clean_text("\n".join(current_page))})
        return pages

    def _extract_docx(self, file_path: str) -> List[Dict]:
        try:
            from docx import Document
            doc = Document(file_path)
            full_text = "\n".join([p.text for p in doc.paragraphs if p.text.strip()])
            # Split into virtual pages
            chunks_2000 = [full_text[i:i+2000] for i in range(0, len(full_text), 2000)]
            return [{"page_number": i+1, "text": self._clean_text(c)} for i, c in enumerate(chunks_2000)]
        except Exception as e:
            logger.error(f"DOCX extraction error: {e}")
            return []

    def _clean_text(self, text: str) -> str:
        # Fix hyphenation across line breaks before normalizing whitespace
        text = re.sub(r'(\w)-\r?\n(\w)', r'\1\2', text)
        text = text.replace('\r\n', '\n').replace('\r', '\n')
        # Normalize horizontal whitespace while preserving paragraph and line boundaries
        text = re.sub(r'[ \t\f\v]+', ' ', text)
        text = re.sub(r' *\n *', '\n', text)
        text = re.sub(r'\n{3,}', '\n\n', text)
        return text.strip()

    def _extract_image(self, file_path: str) -> List[Dict]:
        try:
            import pytesseract
            from PIL import Image
            img = Image.open(file_path)

            # OCR Text
            text = pytesseract.image_to_string(img)
            cleaned_text = self._clean_text(text)

            if cleaned_text:
                return [{"page_number": 1, "text": cleaned_text}]
            return []
        except Exception as e:
            logger.error(f"Image extraction error: {e}")
            return []

    def _translate_to_english(self, text: str) -> str:
        """Translate text to English only when significant non-ASCII content is detected."""
        if not text:
            return text
        non_ascii_ratio = sum(1 for ch in text if ord(ch) > 127) / len(text)
        if non_ascii_ratio < 0.05:
            return text
        try:
            from deep_translator import GoogleTranslator
            translator = GoogleTranslator(source='auto', target='en')
            translated_chunks = []
            # Google Translate API has a 5000 character limit
            for i in range(0, len(text), 4500):
                chunk = text[i:i+4500]
                translated = translator.translate(chunk)
                translated_chunks.append(translated or chunk)
            return " ".join(translated_chunks)
        except Exception as e:
            logger.warning(f"Translation skipped/error: {e}")
            return text

    # ─── Chunking ─────────────────────────────────────────────────
    def _chunk_pages(self, pages: List[Dict], document_id: str, filename: str) -> List[Dict]:
        """Split pages into overlapping structure-aware semantic chunks."""
        from langchain_text_splitters import RecursiveCharacterTextSplitter

        splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
            separators=["\n\n", "\n", ". ", "? ", "! ", "; ", ", ", " ", ""],
            length_function=len,
        )

        chunks = []
        for page in pages:
            text = page["text"]
            page_num = page["page_number"]
            if len(text.strip()) < 40:
                continue

            split_texts = splitter.split_text(text)
            for piece in split_texts:
                chunk_text = piece.strip()
                if len(chunk_text) <= 40:
                    continue
                chunk_id = f"{document_id}_p{page_num}_c{len(chunks)}"
                chunks.append({
                    "id": chunk_id,
                    "text": chunk_text,
                    "metadata": {
                        "document_id": document_id,
                        "document_name": filename,
                        "page_number": page_num,
                        "chunk_index": len(chunks),
                    },
                })
        return chunks

    # ─── Embed & Store ─────────────────────────────────────────────
    async def _embed_and_store(self, chunks: List[Dict], document_id: str):
        """Generate embeddings and store in ChromaDB"""
        batch_size = 32
        for i in range(0, len(chunks), batch_size):
            batch = chunks[i:i+batch_size]
            texts = [c["text"] for c in batch]
            ids = [c["id"] for c in batch]
            metadatas = [c["metadata"] for c in batch]
            embeddings = await asyncio.to_thread(self.embedder.embed_texts, texts)
            await asyncio.to_thread(
                self.vector_store.add_documents,
                ids=ids, texts=texts, embeddings=embeddings, metadatas=metadatas
            )

    # ─── Status Helpers ────────────────────────────────────────────
    def _update_status(self, doc_id: str, status: str, progress: int,
                       filename: str, total_pages: int = 0,
                       chunks_created: int = 0, error: str = None):
        processing_status[doc_id] = {
            "document_id": doc_id,
            "filename": filename,
            "status": status,
            "progress": progress,
            "total_pages": total_pages,
            "chunks_created": chunks_created,
            "error_message": error,
            "completed_at": datetime.utcnow().isoformat() if status in ["completed", "failed"] else None,
        }

    def get_status(self, doc_id: str) -> Optional[Dict]:
        return processing_status.get(doc_id)

    def get_all_documents(self) -> List[Dict]:
        return list(documents_metadata.values())

    def get_document(self, doc_id: str) -> Optional[Dict]:
        return documents_metadata.get(doc_id)

    def delete_document(self, doc_id: str) -> bool:
        try:
            self.vector_store.delete_document(doc_id)
            documents_metadata.pop(doc_id, None)
            processing_status.pop(doc_id, None)
            _save_persisted_metadata(documents_metadata)
            return True
        except Exception as e:
            logger.error(f"Delete failed: {e}")
            return False

    def get_analytics(self) -> Dict:
        docs = list(documents_metadata.values())
        all_keywords: Dict[str, int] = {}
        all_topics: Dict[str, int] = {}
        total_chunks = sum(d.get("total_chunks", 0) for d in docs)
        total_pages = sum(d.get("total_pages", 0) for d in docs)

        for doc in docs:
            for kw in doc.get("top_keywords", []):
                all_keywords[kw] = all_keywords.get(kw, 0) + 1
            for topic in doc.get("top_topics", []):
                all_topics[topic] = all_topics.get(topic, 0) + 1

        top_keywords = sorted(all_keywords.items(), key=lambda x: x[1], reverse=True)
        top_topics = sorted(all_topics.items(), key=lambda x: x[1], reverse=True)

        return {
            "total_documents": len(docs),
            "total_chunks": total_chunks,
            "total_pages": total_pages,
            "top_keywords": [{"keyword": k, "count": c, "documents": []} for k, c in top_keywords[:10]],
            "top_topics": [{"topic": t, "count": c} for t, c in top_topics[:10]],
            "most_queried": [],
        }
