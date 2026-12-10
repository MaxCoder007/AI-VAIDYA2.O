import type { Metadata } from "next";
import "./globals.css";
import { Toaster } from "react-hot-toast";
import { AuthProvider } from "./contexts/AuthContext";

export const metadata: Metadata = {
  title: "KnowledgeRAG – Intelligent Document Q&A Assistant",
  description:
    "General-purpose Retrieval-Augmented Generation (RAG) assistant. Upload documents and get grounded, citation-backed answers from your knowledge base.",
  keywords: [
    "RAG", "AI", "Document Q&A", "knowledge base", "semantic search",
    "vector database", "LLM", "citations",
  ],
  openGraph: {
    title: "KnowledgeRAG",
    description: "Intelligent Document Q&A Assistant powered by RAG",
    type: "website",
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="antialiased">
        <Toaster
          position="top-right"
          toastOptions={{
            style: {
              background: "rgba(17, 24, 39, 0.95)",
              color: "#f1f5f9",
              border: "1px solid rgba(59, 130, 246, 0.3)",
              borderRadius: "12px",
              backdropFilter: "blur(10px)",
              fontFamily: "var(--font-sans)",
            },
            success: { iconTheme: { primary: "#10b981", secondary: "#fff" } },
            error: { iconTheme: { primary: "#ef4444", secondary: "#fff" } },
          }}
        />
        <AuthProvider>
          {children}
        </AuthProvider>
      </body>
    </html>
  );
}
