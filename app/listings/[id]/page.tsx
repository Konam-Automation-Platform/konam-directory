import Link from "next/link";
import { getPublicListing, formatStatus } from "@/lib/directory";
import { readSession } from "@/lib/auth-session";

export default async function ListingDetailPage({ params, searchParams }: { params: Promise<{ id: string }>; searchParams: Promise<{ report?: string }> }) {
  const [{ id }, query, session] = await Promise.all([params, searchParams, readSession()]);
  const listing = await getPublicListing(id);
  const reportingEnabled = process.env.DIRECTORY_SUBMISSIONS_ENABLED === "true";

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
          <div><dt>Authenticity</dt><dd>{formatStatus(listing.authenticity_status)}</dd><p>{listing.authenticity_explanation}</p></div>
          <div><dt>Availability</dt><dd>{formatStatus(listing.availability_status)}</dd><p>{listing.availability_explanation}</p></div>
          <div><dt>Reported risk</dt><dd>{formatStatus(listing.risk_status)}</dd><p>{listing.risk_explanation}</p></div>
          <div><dt>Last reviewed</dt><dd>{listing.reviewed_at ? new Date(listing.reviewed_at).toLocaleString() : "Not recorded"}</dd></div>
          <div><dt>Last availability check</dt><dd>{listing.last_checked_at ? new Date(listing.last_checked_at).toLocaleString() : "Not recorded"}</dd></div>
        </dl>
      </div>
      <div className="detail-panel">
        <h2>Onion address</h2>
        <p className="onion-address">{listing.onion_address}</p>
        <p className="detail-warning">This address is displayed for reference only. Open it only in a Tor-enabled browser, and make your own assessment. A listing is not an endorsement or a guarantee of authenticity, availability, or safety.</p>
      </div>
      <div className="detail-panel">
        <h2>Report a concern</h2>
        <p className="detail-warning">Reports are private allegations for moderator review. A report is not displayed publicly as a confirmed fact.</p>
        {query.report === "received" && <p className="form-help" role="status">Your report was received for private review.</p>}
        {query.report === "unavailable" && <p className="form-error" role="status">The reporting service is unavailable. Your report was not confirmed as submitted.</p>}
        {query.report === "invalid" && <p className="form-error" role="status">Check the concern type and provide at least 20 characters of detail.</p>}
        {query.report === "rate-limited" && <p className="form-error" role="status">You have reached the reporting limit. Please try again later.</p>}
        {!session ? (
          <p><Link className="text-link" href="/login">Sign in to report a concern</Link></p>
        ) : !reportingEnabled ? (
          <p className="form-help">Reporting will open when the submission and moderation workspace is activated.</p>
        ) : (
          <form className="auth-form" action={`/api/listings/${listing.id}/reports`} method="post">
            <label htmlFor="reason_code">Concern type</label>
            <select id="reason_code" name="reason_code" required defaultValue="">
              <option value="" disabled>Select a reason</option>
              <option value="impersonation">Impersonation or false identity</option>
              <option value="fraud">Fraud or scam concern</option>
              <option value="malware">Malware or harmful activity</option>
              <option value="privacy">Privacy or data exposure</option>
              <option value="other-concern">Other concern</option>
            </select>
            <label htmlFor="report_description">What should moderators review?</label>
            <textarea id="report_description" name="description" rows={4} minLength={20} maxLength={4000} required />
            <p className="form-help">Do not include passwords, private source identities, or unnecessary personal information.</p>
            <button className="button button-primary" type="submit">Send private report</button>
          </form>
        )}
      </div>
      <Link className="text-link" href="/search">← Back to directory search</Link>
    </main>
  );
}
