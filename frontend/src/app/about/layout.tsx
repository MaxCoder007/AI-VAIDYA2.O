import Navbar from "@/app/components/Navbar";
export const metadata = { title: "About – KnowledgeRAG" };
export default function AboutLayout({ children }: { children: React.ReactNode }) {
  return <><Navbar />{children}</>;
}
