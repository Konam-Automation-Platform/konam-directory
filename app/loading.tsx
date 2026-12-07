export default function Loading() {
  return (
    <main id="main-content" className="category-page" aria-busy="true">
      <p className="eyebrow">LOADING DIRECTORY</p>
      <h1>Preparing your view…</h1>
      <p className="category-description" role="status" aria-live="polite">
        Please wait while this page loads.
      </p>
      <div className="loading-placeholder" aria-hidden="true" />
    </main>
  );
}
