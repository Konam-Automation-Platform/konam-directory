import Link from "next/link";
import { readSession } from "@/lib/auth-session";
import { getOwnSubmissions } from "@/lib/submissions";

export default async function MySubmissionsPage() {
  const session = await readSession();
  if (!session) {
    return (
      <main id="main-content" className="category-page">
        <div className="breadcrumb"><Link href="/">Directory</Link><span aria-hidden="true">/</span><span>My submissions</span></div>
        <h1>Sign in required</h1>
        <p className="category-description">Sign in to view your private submissions.</p>
        <Link className="text-link" href="/login">Continue to sign in</Link>
      </main>
    );
  }

  const submissions = await getOwnSubmissions();
  return (
    <main id="main-content" className="category-page">
      <div className="breadcrumb"><Link href="/">Directory</Link><span aria-hidden="true">/</span><span>My submissions</span></div>
      <p className="eyebrow">CONTRIBUTOR WORKSPACE</p>
      <h1>My submissions</h1>
      <p className="category-description">Only submissions associated with your signed-in account are requested. Pending submissions are private and are not public listings.</p>
      {submissions === null ? (
        <><p className="data-notice" role="status">Your submissions could not be loaded. Your session may have expired or the directory API may not yet be configured.</p><form action="/api/auth/refresh" method="post"><button className="button button-secondary" type="submit">Refresh session</button></form></>
      ) : submissions.length === 0 ? (
        <div className="category-empty"><h2>No submissions yet</h2><p>When you submit a resource, its review status will appear here.</p><Link className="text-link" href="/submit">Suggest a resource</Link></div>
      ) : (
        <div className="category-empty">
          <p className="results-summary">{submissions.length} submission{submissions.length === 1 ? "" : "s"}</p>
          <ul className="submission-list">
            {submissions.map((item) => (
              <li key={item.id}>
                <strong>{item.proposed_name}</strong>
                <span>{item.status.replaceAll("_", " ")}</span>
                <p>{item.proposed_description}</p>
                <time dateTime={item.created_at}>{new Date(item.created_at).toLocaleDateString("en", { dateStyle: "medium", timeZone: "UTC" })}</time>
              </li>
            ))}
          </ul>
        </div>
      )}
    </main>
  );
}
