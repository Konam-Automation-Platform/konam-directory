import Link from "next/link";
import { readSession } from "@/lib/auth-session";
import {
  recordAvailability,
  recordVerification,
  triageRiskReport
} from "./actions";

type ListingOption = { id: string; name: string };
type RiskReport = {
  id: string;
  listing_id: string;
  reporter_id: string;
  reason_code: string;
  description: string;
  status: string;
  severity: string;
  created_at: string;
};

function apiConfig() {
  const value = process.env.DIRECTORY_API_URL?.trim().replace(/\/+$/, "");
  const anonKey = process.env.SUPABASE_ANON_KEY?.trim();
  if (!value || !anonKey) return null;
  try {
    const url = new URL(value);
    if (url.protocol !== "https:" || url.username || url.password || url.search || url.hash) return null;
    return { base: url.toString().replace(/\/+$/, ""), anonKey };
  } catch {
    return null;
  }
}

async function loadWorkspace(accessToken: string) {
  const config = apiConfig();
  if (!config) return { error: "unavailable" as const, listings: [] as ListingOption[], reports: [] as RiskReport[] };
  try {
    const headers = {
      apikey: config.anonKey,
      Authorization: `Bearer ${accessToken}`,
      Accept: "application/json"
    };
    const [reportsResponse, listingsResponse] = await Promise.all([
      fetch(`${config.base}/api/v1/moderation/reports`, { headers, cache: "no-store", redirect: "error" }),
      fetch(`${config.base}/api/v1/listings?page=1&page_size=50`, { headers: { apikey: config.anonKey, Accept: "application/json" }, cache: "no-store", redirect: "error" })
    ]);
    if (reportsResponse.status === 401 || reportsResponse.status === 403) {
      return { error: "denied" as const, listings: [] as ListingOption[], reports: [] as RiskReport[] };
    }
    if (!reportsResponse.ok || !listingsResponse.ok) {
      return { error: "unavailable" as const, listings: [] as ListingOption[], reports: [] as RiskReport[] };
    }
    const [reports, listingsPage] = await Promise.all([reportsResponse.json(), listingsResponse.json()]);
    return {
      error: null,
      reports: Array.isArray(reports) ? reports as RiskReport[] : [],
      listings: Array.isArray(listingsPage?.items)
        ? listingsPage.items.map((item: { id: string; name: string }) => ({ id: item.id, name: item.name }))
        : []
    };
  } catch {
    return { error: "unavailable" as const, listings: [] as ListingOption[], reports: [] as RiskReport[] };
  }
}

export default async function ModerationPage({
  searchParams
}: {
  searchParams: Promise<{ result?: string }>;
}) {
  const [{ result }, session] = await Promise.all([searchParams, readSession()]);
  if (!session) {
    return (
      <main id="main-content" className="category-page">
        <div className="breadcrumb"><Link href="/">Directory</Link><span aria-hidden="true">/</span><span>Moderator workspace</span></div>
        <h1>Sign in required</h1>
        <p className="category-description">Sign in with the moderator account to access private review tools.</p>
        <Link className="text-link" href="/login">Continue to sign in</Link>
      </main>
    );
  }

  if (process.env.DIRECTORY_SUBMISSIONS_ENABLED !== "true") {
    return (
      <main id="main-content" className="category-page">
        <div className="breadcrumb"><Link href="/">Directory</Link><span aria-hidden="true">/</span><span>Moderator workspace</span></div>
        <p className="eyebrow">PRIVATE MODERATION</p>
        <h1>Moderator workspace</h1>
        <div className="category-empty"><h2>Workspace is closed</h2><p>The moderation workspace remains disabled until the B4 submission gate is formally activated.</p></div>
      </main>
    );
  }

  const workspace = await loadWorkspace(session.accessToken);
  const resultMessages: Record<string, string> = {
    updated: "The moderation record was saved.",
    invalid: "Check the fields and try again.",
    denied: "Your account does not have moderator access, or your session has expired.",
    unavailable: "The moderation service is unavailable. No change was confirmed."
  };

  return (
    <main id="main-content" className="category-page">
      <div className="breadcrumb"><Link href="/">Directory</Link><span aria-hidden="true">/</span><span>Moderator workspace</span></div>
      <p className="eyebrow">PRIVATE MODERATION</p>
      <h1>Moderator workspace</h1>
      <p className="category-description">Verification evidence, availability observations, and risk allegations are private review records. Availability does not establish authenticity, and reports remain allegations until assessed.</p>
      {result && resultMessages[result] && <p className={result === "updated" ? "form-help" : "form-error"} role="status">{resultMessages[result]}</p>}
      {workspace.error === "denied" ? (
        <div className="category-empty"><h2>Moderator access required</h2><p>This account is not authorized to view private moderation records.</p></div>
      ) : workspace.error ? (
        <div className="category-empty"><h2>Workspace unavailable</h2><p>The private moderation queue could not be loaded. Refresh the page and try again.</p></div>
      ) : (
        <>
          <section className="detail-panel">
            <h2>Record authenticity verification</h2>
            <p className="form-help">Each decision must include an evidence summary. Do not store private source identities or sensitive material.</p>
            <form className="auth-form" action={recordVerification}>
              <label htmlFor="verification-listing">Listing</label>
              <select id="verification-listing" name="listing_id" required defaultValue="">
                <option value="" disabled>Select a listing</option>
                {workspace.listings.map((item: ListingOption) => <option key={item.id} value={item.id}>{item.name}</option>)}
              </select>
              <label htmlFor="verification-outcome">Authenticity outcome</label>
              <select id="verification-outcome" name="outcome" required defaultValue="UNVERIFIED">
                <option value="VERIFIED">Verified</option>
                <option value="UNVERIFIED">Unverified</option>
                <option value="DISPUTED">Disputed</option>
              </select>
              <label htmlFor="evidence-summary">Evidence summary</label>
              <textarea id="evidence-summary" name="evidence_summary" rows={4} minLength={10} maxLength={4000} required />
              <label htmlFor="evidence-reference">Safe evidence reference (optional)</label>
              <input id="evidence-reference" name="evidence_reference" type="url" maxLength={1000} />
              <label htmlFor="next-review-at">Next review date (optional)</label>
              <input id="next-review-at" name="next_review_at" type="date" />
              <button className="button button-primary" type="submit" disabled={workspace.listings.length === 0}>Save verification</button>
            </form>
          </section>

          <section className="detail-panel">
            <h2>Record availability observation</h2>
            <p className="form-help">Record only a manual observation. This does not change authenticity and does not automatically contact an onion service.</p>
            <form className="auth-form" action={recordAvailability}>
              <label htmlFor="availability-listing">Listing</label>
              <select id="availability-listing" name="listing_id" required defaultValue="">
                <option value="" disabled>Select a listing</option>
                {workspace.listings.map((item: ListingOption) => <option key={item.id} value={item.id}>{item.name}</option>)}
              </select>
              <label htmlFor="availability-outcome">Observation</label>
              <select id="availability-outcome" name="outcome" required defaultValue="UNKNOWN">
                <option value="UNKNOWN">Unknown</option>
                <option value="AVAILABLE">Available</option>
                <option value="UNAVAILABLE">Unavailable</option>
                <option value="CHECK_FAILED">Check failed</option>
              </select>
              <label htmlFor="availability-observation">Observation notes (optional)</label>
              <textarea id="availability-observation" name="observation" rows={3} maxLength={1000} />
              <button className="button button-primary" type="submit" disabled={workspace.listings.length === 0}>Save availability check</button>
            </form>
          </section>

          <section className="detail-panel">
            <h2>Private risk report queue</h2>
            <p className="form-help">Reporter identities and report details are visible only in this moderator workspace. Do not repeat allegations as confirmed facts.</p>
            {workspace.reports.length === 0 ? (
              <p>No open reports are awaiting triage.</p>
            ) : (
              <ul className="submission-list">
                {workspace.reports.map(report => (
                  <li key={report.id}>
                    <strong>{report.reason_code.replaceAll("-", " ")}</strong>
                    <span>{report.status} · {report.severity}</span>
                    <p>{report.description}</p>
                    <p className="form-help">Listing ID: {report.listing_id} · Reporter account: {report.reporter_id}</p>
                    <form className="auth-form" action={triageRiskReport}>
                      <input type="hidden" name="report_id" value={report.id} />
                      <label htmlFor={`report-status-${report.id}`}>Triage decision</label>
                      <select id={`report-status-${report.id}`} name="status" defaultValue="TRIAGED">
                        <option value="TRIAGED">Triage</option>
                        <option value="ESCALATED">Escalate</option>
                        <option value="RESOLVED">Resolve</option>
                        <option value="DISMISSED">Dismiss</option>
                      </select>
                      <label htmlFor={`report-severity-${report.id}`}>Severity</label>
                      <select id={`report-severity-${report.id}`} name="severity" defaultValue={report.severity}>
                        <option value="LOW">Low</option>
                        <option value="MEDIUM">Medium</option>
                        <option value="HIGH">High</option>
                        <option value="CRITICAL">Critical</option>
                      </select>
                      <label htmlFor={`listing-risk-${report.id}`}>Public risk summary</label>
                      <select id={`listing-risk-${report.id}`} name="listing_risk_status" defaultValue="UNDER_INVESTIGATION">
                        <option value="NO_KNOWN_CONCERNS_REPORTED">No known concerns reported</option>
                        <option value="CAUTION">Caution</option>
                        <option value="HIGH_RISK">High risk</option>
                        <option value="UNDER_INVESTIGATION">Under investigation</option>
                      </select>
                      <label htmlFor={`internal-note-${report.id}`}>Private moderator note (optional)</label>
                      <textarea id={`internal-note-${report.id}`} name="internal_note" rows={3} maxLength={4000} />
                      <button className="button button-primary" type="submit">Save triage decision</button>
                    </form>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </>
      )}
    </main>
  );
}
