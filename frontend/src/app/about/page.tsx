"use client";
import { motion } from "framer-motion";
import { Sparkles, Code2, Database, Brain, Shield, Zap, BookOpen } from "lucide-react";
import Link from "next/link";

const techStack = [
  { category: "Frontend", items: ["Next.js (App Router)", "TypeScript", "Tailwind CSS", "Framer Motion", "React Dropzone"] },
  { category: "Backend", items: ["FastAPI (Python)", "Uvicorn ASGI", "Pydantic v2", "Python-Multipart"] },
  { category: "AI / NLP", items: ["all-MiniLM-L6-v2 Embeddings", "Cross-Encoder Reranker", "BM25 + RRF Hybrid Search", "Groq / OpenAI / Ollama"] },
  { category: "Document Processing", items: ["PyMuPDF (PDF extraction)", "python-docx (DOCX)", "pytesseract (OCR)", "Recursive Semantic Chunking"] },
];

const architectureSteps = [
  { step: "1", icon: BookOpen, title: "Document Ingestion", desc: "Upload PDF, TXT, DOCX, or images. Structure-preserving extraction cleans text per page." },
  { step: "2", icon: Code2, title: "Recursive Chunking", desc: "RecursiveCharacterTextSplitter breaks text cleanly along paragraphs and sentences." },
  { step: "3", icon: Brain, title: "Embedding & Indexing", desc: "Normalized dense embeddings stored in ChromaDB alongside BM25 lexical terms." },
  { step: "4", icon: Database, title: "Query Expansion", desc: "Follow-ups are contextualized with chat history and expanded into multi-query variants." },
  { step: "5", icon: Zap, title: "Hybrid Search + Rerank", desc: "Dense + BM25 results fuse via RRF, then a Cross-Encoder reranks and deduplicates passages." },
  { step: "6", icon: Shield, title: "Grounded Generation", desc: "Top ranked chunks feed Groq, OpenAI, or Ollama to produce inline-cited answers." },
];

export default function AboutPage() {
  return (
    <div className="page-container">
      <div className="main-content" style={{ maxWidth: 1000 }}>
        {/* Header */}
        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} style={{ textAlign: "center", padding: "40px 0 60px" }}>
          <div style={{
            width: 72, height: 72,
            background: "linear-gradient(135deg, #2563eb, #06b6d4)",
            borderRadius: 20, display: "flex", alignItems: "center", justifyContent: "center",
            margin: "0 auto 20px", boxShadow: "0 0 32px rgba(59,130,246,0.4)",
          }}>
            <Sparkles size={36} color="#fff" />
          </div>
          <h1 className="heading-display" style={{ fontSize: "2.5rem", marginBottom: 12 }}>
            About <span className="text-gradient">KnowledgeRAG</span>
          </h1>
          <p style={{ fontSize: "1.05rem", color: "var(--text-secondary)", maxWidth: 600, margin: "0 auto", lineHeight: 1.75 }}>
            A general-purpose Retrieval-Augmented Generation (RAG) assistant for querying your own documents with verifiable citations.
          </p>
        </motion.div>

        {/* Problem Statement */}
        <motion.div initial={{ opacity: 0 }} whileInView={{ opacity: 1 }} viewport={{ once: true }} className="glass-card" style={{ padding: 32, marginBottom: 32 }}>
          <h2 className="heading-display" style={{ fontSize: "1.4rem", marginBottom: 12, color: "var(--teal-300)" }}>
            Why KnowledgeRAG
          </h2>
          <p style={{ color: "var(--text-secondary)", lineHeight: 1.75 }}>
            Valuable knowledge often lives across hundreds of pages of PDFs, manuals, reports, and notes that generic
            AI chatbots cannot access or accurately cite without guessing.
            <br /><br />
            KnowledgeRAG solves this with a <strong style={{ color: "var(--text-gold)" }}>grounded RAG pipeline</strong> where
            every answer is retrieved from documents YOU upload, complete with source filenames, page numbers, and confidence scores.
          </p>
        </motion.div>

        {/* RAG Architecture */}
        <motion.div initial={{ opacity: 0 }} whileInView={{ opacity: 1 }} viewport={{ once: true }} style={{ marginBottom: 40 }}>
          <h2 className="heading-display" style={{ fontSize: "1.5rem", marginBottom: 24, textAlign: "center" }}>
            RAG Architecture
          </h2>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(280px, 1fr))", gap: 16 }}>
            {architectureSteps.map(({ step, icon: Icon, title, desc }, i) => (
              <motion.div
                key={step}
                className="glass-card-light"
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: i * 0.06 }}
                style={{ padding: "20px 18px", position: "relative" }}
              >
                <div style={{
                  position: "absolute", top: 16, right: 16,
                  fontSize: "2rem", fontFamily: "var(--font-display)",
                  color: "rgba(59,130,246,0.18)", fontWeight: 700,
                }}>
                  {step}
                </div>
                <div style={{
                  width: 36, height: 36, borderRadius: 10,
                  background: "rgba(59,130,246,0.15)", border: "1px solid rgba(59,130,246,0.3)",
                  display: "flex", alignItems: "center", justifyContent: "center", marginBottom: 12,
                }}>
                  <Icon size={18} style={{ color: "var(--teal-300)" }} />
                </div>
                <h3 style={{ fontSize: "0.95rem", fontWeight: 600, color: "var(--text-primary)", marginBottom: 6 }}>
                  {title}
                </h3>
                <p style={{ fontSize: "0.82rem", color: "var(--text-secondary)", lineHeight: 1.6 }}>{desc}</p>
              </motion.div>
            ))}
          </div>
        </motion.div>

        {/* Tech Stack */}
        <motion.div initial={{ opacity: 0 }} whileInView={{ opacity: 1 }} viewport={{ once: true }} style={{ marginBottom: 40 }}>
          <h2 className="heading-display" style={{ fontSize: "1.5rem", marginBottom: 24, textAlign: "center" }}>
            Technology Stack
          </h2>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(220px, 1fr))", gap: 16 }}>
            {techStack.map(({ category, items }) => (
              <div key={category} className="glass-card" style={{ padding: 20 }}>
                <h3 style={{ fontSize: "0.85rem", fontWeight: 700, color: "var(--teal-300)", textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 12 }}>
                  {category}
                </h3>
                {items.map(item => (
                  <div key={item} style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 6 }}>
                    <div style={{ width: 4, height: 4, borderRadius: "50%", background: "var(--sage-500)", flexShrink: 0 }} />
                    <span style={{ fontSize: "0.82rem", color: "var(--text-secondary)" }}>{item}</span>
                  </div>
                ))}
              </div>
            ))}
          </div>
        </motion.div>

        {/* Key Features */}
        <motion.div initial={{ opacity: 0 }} whileInView={{ opacity: 1 }} viewport={{ once: true }} className="glass-card" style={{ padding: 32, marginBottom: 32 }}>
          <h2 className="heading-display" style={{ fontSize: "1.4rem", marginBottom: 16, color: "var(--teal-300)" }}>
            Key Features
          </h2>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "8px 24px" }}>
            {[
              "RAG pipeline — no hallucinations",
              "Upload PDFs, TXT, DOCX (up to 100MB)",
              "Semantic chunk retrieval (cosine similarity)",
              "Citation-backed answers with page numbers",
              "Voice input (Speech-to-Text)",
              "Voice output (Text-to-Speech)",
              "Knowledge Graph visualization",
              "Semantic search across documents",
              "Document analytics dashboard",
              "Confidence scoring (High/Medium/Low)",
              "Chat history & context memory",
              "Free & open-source (MIT License)",
            ].map(f => (
              <div key={f} style={{ display: "flex", alignItems: "center", gap: 10, padding: "6px 0", borderBottom: "1px solid var(--border-subtle)", fontSize: "0.875rem", color: "var(--text-secondary)" }}>
                <div style={{ width: 6, height: 6, borderRadius: "50%", background: "var(--teal-500)", flexShrink: 0 }} />
                {f}
              </div>
            ))}
          </div>
        </motion.div>

        {/* CTA */}
        <motion.div initial={{ opacity: 0 }} whileInView={{ opacity: 1 }} viewport={{ once: true }} style={{ textAlign: "center", padding: "20px 0 60px" }}>
          <div style={{ display: "flex", gap: 16, justifyContent: "center", flexWrap: "wrap" }}>
            <Link href="/upload" className="btn-primary">
              <BookOpen size={16} /> Get Started
            </Link>
            {/* <a href="https://github.com/Buildwithcode7/RoomVerse-AI" target="_blank" rel="noopener noreferrer" className="btn-secondary">
              <Github size={16} /> View on GitHub
            </a> */}
          </div>
          <p style={{ marginTop: 16, fontSize: "0.8rem", color: "var(--text-muted)" }}>
            MIT License · Built with open-source AI tools
          </p>
        </motion.div>
      </div>
    </div>
  );
}
