import Link from "next/link";

export default function SubmitPage() {
  return (
    <main id="main-content" className="category-page">
      <div className="breadcrumb"><Link href="/">Directory</Link><span aria-hidden="true">/</span><span>Submit</span></div>
      <p className="eyebrow">COMMUNITY CONTRIBUTIONS</p>
      <h1>Suggest a resource.</h1>
      <p className="category-description">The submission workflow is not open yet. Account protection, evidence handling, and moderation controls will be completed before submissions are accepted.</p>
      <div className="category-empty">
        <h2>Submissions are not open</h2>
        <p>This preview does not collect personal information or destination URLs.</p>
        <Link className="text-link" href="/">Return to directory <span aria-hidden="true">↗</span></Link>
      </div>
    </main>
  );
}
