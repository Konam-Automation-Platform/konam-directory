import Link from "next/link";
import { ListingCard } from "@/components/listing-card";
import { getPublicListings } from "@/lib/directory";

export default async function SearchPage({
  searchParams
}: {
  searchParams: Promise<{ q?: string; page?: string; sort?: string }>;
}) {
  const query = await searchParams;
  const q = (query.q || "").trim().slice(0, 120);
  const page = Math.max(1, Math.min(100000, Number.parseInt(query.page || "1", 10) || 1));
  const allowedSorts = ["recent", "oldest", "name_asc", "name_desc"];
  const sort = allowedSorts.includes(query.sort || "") ? query.sort : "recent";
  const results = await getPublicListings({ query: q, page, pageSize: 12, sort });

  return (
    <main id="main-content" className="category-page search-page">
      <div className="breadcrumb"><Link href="/">Directory</Link><span aria-hidden="true">/</span><span>Search</span></div>
      <p className="eyebrow">DISCOVER RESOURCES</p>
      <h1>Search the directory.</h1>
      <form className="directory-search search-page-form" action="/search" method="get">
        <label className="visually-hidden" htmlFor="directory-query">Search by name or description</label>
        <input id="directory-query" name="q" type="search" maxLength={120} defaultValue={q} placeholder="Search by name or description" />
        <label className="visually-hidden" htmlFor="directory-sort">Sort listings</label>
        <select id="directory-sort" name="sort" defaultValue={sort}>
          <option value="recent">Recently updated</option>
          <option value="oldest">Oldest updated</option>
          <option value="name_asc">Name A–Z</option>
          <option value="name_desc">Name Z–A</option>
        </select>
        <button type="submit">Search</button>
      </form>
      {results ? (
        results.items.length ? (
          <>
            <p className="results-summary">{results.total} {results.total === 1 ? "result" : "results"}{q ? ` for “${q}”` : ""}</p>
            <div className="listing-grid">{results.items.map((listing) => <ListingCard key={listing.id} listing={listing} />)}</div>
            <nav className="pagination" aria-label="Search result pages">
              {page > 1 && <Link href={`/search?q=${encodeURIComponent(q)}&sort=${sort}&page=${page - 1}`}>← Previous</Link>}
              <span>Page {results.page} of {Math.max(1, results.total_pages)}</span>
              {page < results.total_pages && <Link href={`/search?q=${encodeURIComponent(q)}&sort=${sort}&page=${page + 1}`}>Next →</Link>}
            </nav>
          </>
        ) : (
          <p className="data-notice" role="status">{q ? "No published resources match this search." : "No public listings have been published yet."}</p>
        )
      ) : (
        <p className="data-notice" role="status">Search is temporarily unavailable. Please try again later.</p>
      )}
    </main>
  );
}
