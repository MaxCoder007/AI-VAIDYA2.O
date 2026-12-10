"use client";
import { motion } from "framer-motion";
import Link from "next/link";
import {
  Sparkles, MessageCircle, Upload, Star, ChevronRight,
  BookOpen, Zap, Shield, Brain, Microscope
} from "lucide-react";

const features = [
  { icon: Brain, title: "RAG-Powered Answers", desc: "Retrieval-Augmented Generation ensures every answer is grounded in your uploaded documents — no hallucinations." },
  { icon: BookOpen, title: "Multi-Format Support", desc: "Upload PDFs, Word documents, plain text files, and scanned images (OCR) up to 100 MB." },
  { icon: Microscope, title: "Semantic Retrieval", desc: "Sentence embeddings find the most relevant passages across your corpus with semantic understanding." },
  { icon: Shield, title: "Citation-Backed", desc: "Every answer includes source document, page number, and extracted snippet for full transparency." },
  { icon: Zap, title: "Knowledge Graph", desc: "Dynamic relationship graph connecting documents, extracted topics, and recurring keywords." },
  { icon: Star, title: "Voice AI", desc: "Ask questions with your voice and listen to spoken answers right in the browser." },
];

const exampleQuestions = [
  "Summarize the key takeaways from my uploaded documents",
  "What are the main topics covered in the knowledge base?",
  "List the key definitions and terminology",
  "Compare findings or recommendations across documents",
  "What metrics, dates, or action items are mentioned?",
  "Explain the core methodology described in the text",
];

const stats = [
  { value: "400+", label: "Pages Supported" },
  { value: "< 2s", label: "Answer Time" },
  { value: "100%", label: "Citation Backed" },
  { value: "Free", label: "Open Source" },
];

export default function LandingPage() {
  return (
    <div className="page-container" style={{ background: "var(--bg-primary)" }}>
      {/* ── Hero ───────────────────────────────────────────── */}
      <section style={{ position: "relative", overflow: "hidden", padding: "80px 24px 100px" }}>
        {/* Background grid */}
        <div className="bg-grid" style={{ position: "absolute", inset: 0, opacity: 0.5 }} />

        {/* Ambient glow orbs */}
        <div style={{
          position: "absolute", top: "10%", left: "15%",
          width: 400, height: 400,
          background: "radial-gradient(circle, rgba(59,130,246,0.14) 0%, transparent 70%)",
          filter: "blur(40px)", pointerEvents: "none",
        }} />
        <div style={{
          position: "absolute", bottom: "10%", right: "10%",
          width: 300, height: 300,
          background: "radial-gradient(circle, rgba(6,182,212,0.12) 0%, transparent 70%)",
          filter: "blur(40px)", pointerEvents: "none",
        }} />

        <div style={{ maxWidth: 900, margin: "0 auto", textAlign: "center", position: "relative" }}>
          {/* Badge */}
          <motion.div
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5 }}
            style={{
              display: "inline-flex", alignItems: "center", gap: 8,
              padding: "6px 16px",
              background: "rgba(59, 130, 246, 0.12)",
              border: "1px solid rgba(59, 130, 246, 0.32)",
              borderRadius: 999,
              marginBottom: 24,
              fontSize: "0.85rem", color: "var(--teal-300)",
              fontWeight: 600,
            }}
          >
            <Sparkles size={14} />
            General-Purpose Document Intelligence — RAG Assistant
          </motion.div>

          {/* Headline */}
          <motion.h1
            className="heading-display"
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, delay: 0.1 }}
            style={{ fontSize: "clamp(2.5rem, 6vw, 4.5rem)", marginBottom: 20 }}
          >
            <span className="text-gradient">KnowledgeRAG</span>
            <br />
            <span style={{ color: "var(--text-primary)" }}>
              Your Documents,
            </span>{" "}
            <span style={{ color: "var(--text-secondary)" }}>Instant Answers</span>
          </motion.h1>

          {/* Subtitle */}
          <motion.p
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, delay: 0.2 }}
            style={{
              fontSize: "clamp(1rem, 2vw, 1.25rem)",
              color: "var(--text-secondary)",
              maxWidth: 680,
              margin: "0 auto 40px",
              lineHeight: 1.7,
            }}
          >
            Upload PDFs, Word documents, text files, and research papers.
            Ask questions in plain English and receive grounded, citation-backed
            answers from your own knowledge base — powered by RAG.
          </motion.p>

          {/* CTA Buttons */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, delay: 0.3 }}
            style={{ display: "flex", gap: 16, justifyContent: "center", flexWrap: "wrap" }}
          >
            <Link href="/chat" className="btn-primary" style={{ fontSize: "1rem", padding: "14px 32px" }}>
              <MessageCircle size={18} />
              Start Asking Questions
            </Link>
            <Link href="/upload" className="btn-secondary" style={{ fontSize: "1rem", padding: "14px 32px", borderColor: "var(--teal-500)", color: "var(--teal-300)" }}>
              <Upload size={18} />
              Upload Documents
            </Link>
          </motion.div>

          {/* Stats row */}
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ duration: 0.8, delay: 0.5 }}
            style={{
              display: "flex", gap: 32, justifyContent: "center",
              flexWrap: "wrap", marginTop: 64,
            }}
          >
            {stats.map(({ value, label }) => (
              <div key={label} style={{ textAlign: "center" }}>
                <div style={{
                  fontSize: "1.8rem", fontWeight: 700,
                  fontFamily: "var(--font-display)",
                  color: "var(--teal-300)",
                }}>
                  {value}
                </div>
                <div style={{ fontSize: "0.8rem", color: "var(--text-muted)", marginTop: 2 }}>
                  {label}
                </div>
              </div>
            ))}
          </motion.div>
        </div>
      </section>

      {/* ── Example Questions ───────────────────────────────── */}
      <section style={{ padding: "60px 24px", background: "rgba(0,0,0,0.2)" }}>
        <div style={{ maxWidth: 1100, margin: "0 auto" }}>
          <motion.div
            initial={{ opacity: 0 }}
            whileInView={{ opacity: 1 }}
            viewport={{ once: true }}
            style={{ textAlign: "center", marginBottom: 40 }}
          >
            <h2 className="heading-display" style={{ fontSize: "1.8rem", marginBottom: 8 }}>
              Questions You Can Ask
            </h2>
            <p style={{ color: "var(--text-secondary)" }}>
              Ask anything from your uploaded document knowledge base
            </p>
          </motion.div>

          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(280px, 1fr))", gap: 12 }}>
            {exampleQuestions.map((q, i) => (
              <motion.div
                key={q}
                initial={{ opacity: 0, x: -10 }}
                whileInView={{ opacity: 1, x: 0 }}
                viewport={{ once: true }}
                transition={{ delay: i * 0.05 }}
              >
                <Link href={`/chat?q=${encodeURIComponent(q)}`}
                  style={{ textDecoration: "none", display: "block" }}>
                  <div className="glass-card-light" style={{
                    padding: "14px 16px", cursor: "pointer",
                    display: "flex", alignItems: "center", gap: 12,
                    transition: "all 0.2s",
                  }}
                    onMouseEnter={e => (e.currentTarget.style.borderColor = "rgba(59,130,246,0.45)")}
                    onMouseLeave={e => (e.currentTarget.style.borderColor = "")}
                  >
                    <ChevronRight size={16} style={{ color: "var(--teal-400)", flexShrink: 0 }} />
                    <span style={{ fontSize: "0.9rem", color: "var(--text-secondary)" }}>{q}</span>
                  </div>
                </Link>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* ── Features ────────────────────────────────────────── */}
      <section style={{ padding: "80px 24px" }}>
        <div style={{ maxWidth: 1200, margin: "0 auto" }}>
          <motion.div
            initial={{ opacity: 0 }}
            whileInView={{ opacity: 1 }}
            viewport={{ once: true }}
            style={{ textAlign: "center", marginBottom: 60 }}
          >
            <h2 className="heading-display" style={{ fontSize: "2rem", marginBottom: 10 }}>
              Built for <span className="text-gradient">Any Knowledge Base</span>
            </h2>
            <p style={{ color: "var(--text-secondary)", maxWidth: 500, margin: "0 auto" }}>
              Production-ready RAG architecture with semantic retrieval and a clean UI
            </p>
          </motion.div>

          <div style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fill, minmax(340px, 1fr))",
            gap: 24,
          }}>
            {features.map(({ icon: Icon, title, desc }, i) => (
              <motion.div
                key={title}
                className="glass-card"
                initial={{ opacity: 0, y: 30 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: i * 0.07 }}
                style={{ padding: "28px 24px" }}
                whileHover={{ scale: 1.01, transition: { duration: 0.15 } }}
              >
                <div style={{
                  width: 44, height: 44,
                  background: "linear-gradient(135deg, rgba(59,130,246,0.2), rgba(6,182,212,0.15))",
                  border: "1px solid rgba(59,130,246,0.3)",
                  borderRadius: 12,
                  display: "flex", alignItems: "center", justifyContent: "center",
                  marginBottom: 16,
                }}>
                  <Icon size={22} style={{ color: "var(--teal-300)" }} />
                </div>
                <h3 style={{
                  fontFamily: "var(--font-display)",
                  fontSize: "1.05rem", fontWeight: 600,
                  color: "var(--text-primary)", marginBottom: 8,
                }}>
                  {title}
                </h3>
                <p style={{ fontSize: "0.875rem", color: "var(--text-secondary)", lineHeight: 1.65 }}>
                  {desc}
                </p>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* ── CTA Banner ───────────────────────────────────────── */}
      <section style={{ padding: "60px 24px" }}>
        <div style={{ maxWidth: 800, margin: "0 auto" }}>
          <motion.div
            initial={{ opacity: 0, scale: 0.97 }}
            whileInView={{ opacity: 1, scale: 1 }}
            viewport={{ once: true }}
            className="glass-card"
            style={{
              padding: "48px 40px", textAlign: "center",
              background: "linear-gradient(135deg, rgba(30,58,138,0.35), rgba(15,23,42,0.75))",
              borderColor: "rgba(59,130,246,0.32)",
            }}
          >
            <Sparkles size={40} style={{ color: "var(--teal-400)", margin: "0 auto 16px" }} />
            <h2 className="heading-display" style={{ fontSize: "1.8rem", marginBottom: 12 }}>
              Ready to explore your documents?
            </h2>
            <p style={{ color: "var(--text-secondary)", marginBottom: 28, maxWidth: 500, margin: "0 auto 28px" }}>
              Upload your PDFs, notes, or manuals and start asking questions. Answers stay grounded in what you upload.
            </p>
            <div style={{ display: "flex", gap: 16, justifyContent: "center", flexWrap: "wrap" }}>
              <Link href="/upload" className="btn-gold" style={{ padding: "14px 32px", fontSize: "0.95rem" }}>
                Upload Your First Document
              </Link>
              <Link href="/about" className="btn-secondary">
                Learn More
              </Link>
            </div>
          </motion.div>
        </div>
      </section>

      {/* Footer */}
      <footer style={{
        borderTop: "1px solid var(--border-subtle)",
        padding: "24px",
        textAlign: "center",
        color: "var(--text-muted)",
        fontSize: "0.8rem",
      }}>
        <p>KnowledgeRAG · Open-Source Document Q&A Assistant · MIT License</p>
      </footer>
    </div>
  );
}
