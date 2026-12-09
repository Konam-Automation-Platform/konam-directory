import Link from "next/link";
import { readSession } from "@/lib/auth-session";
import { getPublicCategories } from "@/lib/directory";

const resultMessages: Record<string, string> = {
  success: "Your submission has been received and is pending human review. It is not publicly visible.",
  invalid: "Please check the fields and try again. The onion address must be a valid v3 address.",
  duplicate: "This onion address is already listed or awaiting review. Please check the Directory before submitting again.",
  "rate-limited": "You have reached the submission limit of five per hour. Please try again later.",
  unavailable: "Submission service is temporarily unavailable. Your information was not confirmed as submitted."
};

export default async function SubmitPage({
  searchParams
}: {
  searchParams: Promise<{ result?: string }>;
}) {
  const [{ result }, session] = await Promise.all([searchParams, readSession()]);
  const submissionsEnabled = process.env.DIRECTORY_SUBMISSIONS_ENABLED === "true";
  const categories = session && submissionsEnabled ? await getPublicCategories() : null;

  return (
    <main id="main-content" className="category-page">
      <div className="breadcrumb"><Link href="/">Directory</Link><span aria-hidden="true">/</span><span>Submit</span></div>
      <p className="eyebrow">COMMUNITY CONTRIBUTIONS</p>
      <h1>Suggest a resource.</h1>
      {!session ? (
        <div className="category-empty">
          <h2>Sign in required</h2>
          <p>Sign in before accessing the contributor workspace. Your session is protected by HTTP-only cookies.</p>
          <Link className="text-link" href="/login">Continue to sign in</Link>
        </div>
      ) : (
        <>
          {result && resultMessages[result] && <p className={result === "success" ? "form-help" : "form-error"} role="status">{resultMessages[result]}</p>}
          <p className="category-description">Submissions are private and enter a human moderation queue. They are not published automatically.</p>
          {!submissionsEnabled ? (
            <div className="category-empty"><h2>Submissions are temporarily closed</h2><p>The submission workflow will open after rate limiting, duplicate detection, and hosted authentication checks are complete.</p></div>
          ) : categories === null || categories.length === 0 ? (
            <div className="category-empty"><h2>Submissions are not available yet</h2><p>Published categories could not be loaded. Try again when the directory API is configured.</p></div>
          ) : (
            <form className="auth-form" action="/api/submissions" method="post">
              <label htmlFor="name">Resource name</label>
              <input id="name" name="name" type="text" maxLength={120} required />
              <label htmlFor="onion_address">Tor v3 onion address</label>
              <input id="onion_address" name="onion_address" type="text" inputMode="url" autoCapitalize="none" spellCheck={false} maxLength={62} placeholder="56-character-address.onion" required />
              <label htmlFor="description">Description</label>
              <textarea id="description" name="description" rows={5} maxLength={2000} required />
              <label htmlFor="category_id">Category</label>
              <select id="category_id" name="category_id" required defaultValue="">
                <option value="" disabled>Select a category</option>
                {categories.map((category) => <option key={category.id} value={category.id}>{category.name}</option>)}
              </select>
              <label htmlFor="evidence_reference">Public reference (optional)</label>
              <input id="evidence_reference" name="evidence_reference" type="url" maxLength={500} placeholder="https://example.com" />
              <p className="form-help">Do not include private credentials, personal information, or sensitive source material. A moderator will review the submission before any publication.</p>
              <button className="button button-primary" type="submit">Send for review</button>
            </form>
          )}
          <div className="form-help"><Link href="/submissions">View my submissions</Link> · <form className="inline-form" action="/api/auth/refresh" method="post"><button className="text-link" type="submit">Refresh session</button></form> · <form className="inline-form" action="/api/auth/logout" method="post"><button className="text-link" type="submit">Sign out</button></form></div>
        </>
      )}
    </main>
  );
}
