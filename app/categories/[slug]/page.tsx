import Link from "next/link";
import { notFound } from "next/navigation";

const categories: Record<string, { title: string; description: string }> = {
  "privacy-security": { title: "Privacy & security", description: "Tools, guidance, and resources for protecting privacy and improving digital security." },
  "news-journalism": { title: "News & journalism", description: "Independent reporting and public-interest media resources." },
  "human-rights": { title: "Human rights", description: "Organizations and resources supporting rights and civil liberties." },
  "education-research": { title: "Education & research", description: "Learning, archives, and research resources." },
  communication: { title: "Private communication", description: "Privacy-focused communication resources." },
  communities: { title: "Forums & communities", description: "Legitimate communities and knowledge exchange." }
};

export function generateStaticParams() {
  return Object.keys(categories).map((slug) => ({ slug }));
}

export default async function CategoryPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const category = categories[slug];
  if (!category) notFound();

  return (
    <main id="main-content" className="category-page">
      <div className="breadcrumb"><Link href="/">Directory</Link><span aria-hidden="true">/</span><span>{category.title}</span></div>
      <p className="eyebrow">CATEGORY</p>
      <h1>{category.title}</h1>
      <p className="category-description">{category.description}</p>
      <div className="category-empty" role="status">
        <span className="empty-icon" aria-hidden="true">⌕</span>
        <h2>No published listings yet</h2>
        <p>Resources in this category will appear after human review. We do not publish unverified sample destinations.</p>
        <Link className="text-link" href="/">Return to directory <span aria-hidden="true">↗</span></Link>
      </div>
    </main>
  );
}
