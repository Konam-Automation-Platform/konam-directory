import Link from "next/link";
import { getPublicListing, formatStatus } from "@/lib/directory";

export default async function ListingDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const listing = await getPublicListing(id);

  if (!listing) {
    return (
      <main id="main-content" className="category-page">
        <div className="breadcrumb"><Link href="/">Directory</Link><span aria-hidden="true">/</span><span>Listing</span></div>
        <h1>Listing unavailable</h1>
        <p className="category-description">This resource may no longer be published, or the directory service is temporarily unavailable.</p>
        <Link className="text-link" href="/search">Return to search <span aria-hidden="true">↗</span></Link>
      </main>
    );
  }

  return (
    <main id="main-content" className="category-page listing-detail">
      <div className="breadcrumb"><Link href="/">Directory</Link><span aria-hidden="true">/</span><Link href={`/categories/${listing.category}`}>{listing.category.replaceAll("-", " ")}</Link><span aria-hidden="true">/</span><span>{listing.name}</span></div>
      <p className="eyebrow">PUBLIC DIRECTORY LISTING</p>
      <h1>{listing.name}</h1>
      <p className="category-description">{listing.description}</p>
      <div className="detail-panel">
        <h2>Review information</h2>
        <dl className="detail-status">
          <div><dt>Authenticity</dt><dd>{formatStatus(listing.authenticity_status)}</dd></div>
          <div><dt>Availability</dt><dd>{formatStatus(listing.availability_status)}</dd></div>
          <div><dt>Reported risk</dt><dd>{formatStatus(listing.risk_status)}</dd></div>
          <div><dt>Last reviewed</dt><dd>{listing.reviewed_at ? new Date(listing.reviewed_at).toLocaleString() : "Not recorded"}</dd></div>
          <div><dt>Last availability check</dt><dd>{listing.last_checked_at ? new Date(listing.last_checked_at).toLocaleString() : "Not recorded"}</dd></div>
        </dl>
      </div>
      <div className="detail-panel">
        <h2>Onion address</h2>
        <p className="onion-address">{listing.onion_address}</p>
        <p className="detail-warning">This address is displayed for reference only. Open it only in a Tor-enabled browser, and make your own assessment. A listing is not an endorsement or a guarantee of authenticity, availability, or safety.</p>
      </div>
      <Link className="text-link" href="/search">← Back to directory search</Link>
    </main>
  );
}
