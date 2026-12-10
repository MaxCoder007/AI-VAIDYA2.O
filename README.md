# KnowledgeRAG — Intelligent Document Q&A Assistant

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://python.org)
[![Next.js](https://img.shields.io/badge/Next.js-16-black.svg)](https://nextjs.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688.svg)](https://fastapi.tiangolo.com)

> A general-purpose Retrieval-Augmented Generation (RAG) assistant for any document collection. Upload PDFs, Word documents, text files, or scanned images and ask questions — every answer is grounded in your uploaded documents with citations.

---

## Features

| Feature | Description |
|---|---|
| **Document Ingestion** | Structure-preserving PDF, TXT, DOCX, PNG, JPG ingestion + recursive semantic chunking |
| **Hybrid Retrieval** | Dense ChromaDB embeddings + BM25 lexical search fused via Reciprocal Rank Fusion (RRF) |
| **Neural Reranking** | `cross-encoder/ms-marco-MiniLM-L-6-v2` reranking + near-duplicate chunk filtering |
| **Query Expansion** | Conversational follow-up contextualization & multi-query retrieval |
| **RAG Q&A** | Supports Groq, OpenAI, and Ollama (Cloud or local) with inline `[1]` citations |
| **Voice I/O** | Browser speech-to-text input + text-to-speech output |
| **Semantic Search** | Direct document library search with match highlighting |
| **Knowledge Graph** | Dynamic Document ↔ Topic ↔ Keyword relationships |
| **Analytics Dashboard** | Top keywords, pages, and chunk stats per document |

---

## Architecture

```
User Question (+ Chat History)
     │
     ▼
Query Contextualization & Expansion
     │
     ▼
Hybrid Retrieval (ChromaDB Dense + BM25 Lexical → RRF Fusion)
     │
     ▼
Cross-Encoder Reranking & Deduplication
     │
     ▼
Numbered Citation Context (+ conditional Web Fallback)
     │
     ▼
LLM Provider (Groq / OpenAI / Ollama)
     │
     ▼
Cited Answer + Sources + Confidence + Token Usage
```

---

## Quick Start

### Prerequisites
- Python 3.11+
- Node.js 20+
- An API key for [Groq](https://console.groq.com), [OpenAI](https://platform.openai.com), or [Ollama](https://ollama.com/settings/keys) (or a local Ollama server)

### 1. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate
# Activate (Mac/Linux)
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
copy .env.example .env
# Edit .env and configure LLM_PROVIDER, LLM_MODEL, and your API key

# Run backend
python main.py
```

Backend runs at: **http://localhost:8000**  
API Docs: **http://localhost:8000/docs**

### 2. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Run frontend
npm run dev
```

Frontend runs at: **http://localhost:3000**

---

## Docker Deployment

```bash
# Set at least one LLM key
export GROQ_API_KEY=your_key_here
# or export OLLAMA_API_KEY=your_key_here

# Build & run both services
docker-compose up --build
```

---

## Environment Variables

### Backend (`.env`)

| Variable | Description | Required |
|---|---|---|
| `LLM_PROVIDER` | Active provider: `groq`, `openai`, or `ollama` | Yes |
| `LLM_MODEL` | Model ID (e.g. `llama3-70b-8192`, `llama3.2`) | Yes |
| `GROQ_API_KEY` | Groq API key | If using Groq |
| `OPENAI_API_KEY` | OpenAI API key | If using OpenAI |
| `OLLAMA_API_KEY` | Ollama API key (or placeholder for local Ollama) | If using Ollama |
| `OLLAMA_BASE_URL` | Ollama OpenAI-compatible URL (default: `https://ollama.com/v1`) | If using Ollama |
| `EMBEDDING_MODEL` | Sentence transformer model | No |
| `RERANKER_MODEL` | Cross-Encoder reranker model (`cross-encoder/ms-marco-MiniLM-L-6-v2`) | No |
| `ENABLE_HYBRID_SEARCH` | Fuse Dense + BM25 via RRF (`true`) | No |
| `ENABLE_RERANKER` | Enable Cross-Encoder reranking (`true`) | No |
| `ENABLE_QUERY_EXPANSION` | Enable conversational query rewriting/expansion (`true`) | No |
| `ENABLE_WEB_SEARCH` | Enable web fallback when local confidence is low (`true`) | No |
| `CHROMA_COLLECTION_NAME` | ChromaDB collection name (default: `knowledge_base`) | No |
| `CHUNK_SIZE` | Chunk size in characters (default: `800`) | No |
| `TOP_K_RETRIEVAL` | Number of chunks to retrieve (default: `5`) | No |

### Frontend (`.env.local`)

| Variable | Default |
|---|---|
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000/api/v1` |

---

## API Reference

### Upload Document
```http
POST /api/v1/upload/
Content-Type: multipart/form-data

file: <PDF/TXT/DOCX/PNG/JPG>
```

### Check Processing Status
```http
GET /api/v1/upload/status/{document_id}
```

### Ask a Question
```http
POST /api/v1/query/ask
Content-Type: application/json

{
  "question": "Summarize the key points from the uploaded documents",
  "top_k": 5,
  "chat_history": []
}
```

### Semantic Search
```http
POST /api/v1/query/search
Content-Type: application/json

{
  "query": "executive summary",
  "top_k": 10
}
```

### Knowledge Graph
```http
GET /api/v1/query/knowledge-graph
```

---

## Project Structure

```
├── backend/
│   ├── main.py                    # FastAPI entry point
│   ├── requirements.txt
│   ├── routers/
│   │   ├── upload.py              # Upload & analytics API
│   │   └── query.py               # Q&A, Search & Knowledge Graph API
│   ├── services/
│   │   ├── document_processor.py  # Extraction, chunking & keyword/topic analysis
│   │   ├── embeddings.py          # Sentence transformer wrapper
│   │   ├── vector_store.py        # ChromaDB interface
│   │   └── rag_pipeline.py        # Full RAG pipeline + knowledge graph
│   ├── models/
│   │   └── schemas.py             # Pydantic schemas
│   └── utils/
│       └── config.py              # Settings management
│
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── page.tsx           # Landing page
│   │   │   ├── chat/page.tsx      # AI Q&A chat
│   │   │   ├── upload/page.tsx    # Document upload
│   │   │   ├── knowledge/page.tsx # Knowledge dashboard
│   │   │   ├── search/page.tsx    # Semantic search
│   │   │   ├── about/page.tsx     # About & architecture
│   │   │   └── login/page.tsx     # Authentication page
│   │   ├── components/
│   │   │   └── Navbar.tsx
│   │   └── lib/
│   │       └── api.ts             # API client
│   └── package.json
│
├── docker-compose.yml
└── README.md
```

---

## License

MIT © 2026 KnowledgeRAG
