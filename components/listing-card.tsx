import Link from "next/link";
import { formatStatus, type DirectoryListing } from "@/lib/directory";

export function ListingCard({ listing }: { listing: DirectoryListing }) {
  return (
    <article className="listing-card">
      <div className="listing-card-top">
        <span className="listing-category">{listing.category.replaceAll("-", " ")}</span>
        <span className="listing-reviewed">{listing.reviewed_at ? `Reviewed ${new Date(listing.reviewed_at).toLocaleDateString()}` : "Review date unavailable"}</span>
      </div>
      <h3><Link href={`/listings/${listing.id}`}>{listing.name}</Link></h3>
      <p>{listing.description}</p>
      <div className="status-row">
        <span className="status-pill">Authenticity: {formatStatus(listing.authenticity_status)}</span>
        <span className="status-pill">Availability: {formatStatus(listing.availability_status)}</span>
        <span className="status-pill">Risk: {formatStatus(listing.risk_status)}</span>
      </div>
      <Link className="text-link" href={`/listings/${listing.id}`}>View listing <span aria-hidden="true">↗</span></Link>
    </article>
  );
}
