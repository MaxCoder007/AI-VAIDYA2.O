import Navbar from "@/app/components/Navbar";
import type { Metadata } from "next";
export const metadata: Metadata = { title: "KnowledgeRAG – Intelligent Document Q&A Assistant" };
export default function HomeLayout({ children }: { children: React.ReactNode }) {
  return <><Navbar />{children}</>;
}
