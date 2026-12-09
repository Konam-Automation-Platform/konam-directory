import Link from "next/link";
import { readSession } from "@/lib/auth-session";

export default async function SubmitPage() {
  const session = await readSession();

  return (
    <main id="main-content" className="category-page">
      <div className="breadcrumb"><Link href="/">Directory</Link><span aria-hidden="true">/</span><span>Submit</span></div>
      <p className="eyebrow">COMMUNITY CONTRIBUTIONS</p>
      <h1>Suggest a resource.</h1>
      {!session ? (
        <div className="category-empty">
          <h2>Sign in required</h2>
          <p>Sign in before accessing the contributor workspace. Your session is protected by HTTP-only cookies.</p>
          <Link className="text-link" href="/login">Continue to sign in <span aria-hidden="true">↗</span></Link>
        </div>
      ) : (
        <div className="category-empty">
          <h2>Contributor access established</h2>
          <p>Your browser has a server-managed session. Submission collection remains closed until hosted authentication, database policies, and end-to-end validation are approved.</p>
          <form action="/api/auth/refresh" method="post"><button className="button button-secondary" type="submit">Refresh session</button></form>
          <form action="/api/auth/logout" method="post"><button className="button button-secondary" type="submit">Sign out</button></form>
        </div>
      )}
    </main>
  );
}
