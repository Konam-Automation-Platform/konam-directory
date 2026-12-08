import Link from "next/link";
import { ListingCard } from "@/components/listing-card";
import { getPublicCategories, getPublicListings } from "@/lib/directory";

export default async function CategoryPage({
  params,
  searchParams
}: {
  params: Promise<{ slug: string }>;
  searchParams: Promise<{ page?: string }>;
}) {
  const [{ slug }, query] = await Promise.all([params, searchParams]);
  const categories = await getPublicCategories();
  if (categories && !categories.some((item) => item.slug === slug)) {
    return (
      <main id="main-content" className="category-page">
        <div className="breadcrumb"><Link href="/">Directory</Link><span aria-hidden="true">/</span><span>Not found</span></div>
        <h1>Category not found</h1>
        <p className="category-description">This category is not currently published in the directory.</p>
      </main>
    );
  }
  const category = categories?.find((item) => item.slug === slug);
  const pageNumber = Math.max(1, Math.min(100000, Number.parseInt(query.page || "1", 10) || 1));
  const results = await getPublicListings({ category: slug, page: pageNumber, pageSize: 12 });

  return (
    <main id="main-content" className="category-page">
      <div className="breadcrumb"><Link href="/">Directory</Link><span aria-hidden="true">/</span><span>{category?.name || "Category"}</span></div>
      <p className="eyebrow">CATEGORY</p>
      <h1>{category?.name || "Category resources"}</h1>
      <p className="category-description">{category?.description || "Category details are temporarily unavailable."}</p>
      {results ? (
        results.items.length ? (
          <>
            <p className="results-summary">{results.total} published {results.total === 1 ? "resource" : "resources"}</p>
            <div className="listing-grid">{results.items.map((listing) => <ListingCard key={listing.id} listing={listing} />)}</div>
            <nav className="pagination" aria-label="Listing pages">
              {pageNumber > 1 && <Link href={`?page=${pageNumber - 1}`}>← Previous</Link>}
              <span>Page {results.page} of {Math.max(1, results.total_pages)}</span>
              {pageNumber < results.total_pages && <Link href={`?page=${pageNumber + 1}`}>Next →</Link>}
            </nav>
          </>
        ) : (
          <div className="category-empty" role="status">
            <span className="empty-icon" aria-hidden="true">⌕</span>
            <h2>No published listings yet</h2>
            <p>Resources in this category will appear after human review. We do not publish unverified sample destinations.</p>
            <Link className="text-link" href="/">Return to directory <span aria-hidden="true">↗</span></Link>
          </div>
        )
      ) : (
        <p className="data-notice" role="status">Category listings are temporarily unavailable. Please try again later.</p>
      )}
    </main>
  );
}
