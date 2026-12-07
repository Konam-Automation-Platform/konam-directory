"use client";

export default function Error({
  reset
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <main id="main-content" className="category-page">
      <p className="eyebrow">TEMPORARY CONNECTION PROBLEM</p>
      <h1>This page could not be loaded.</h1>
      <p className="category-description" role="alert">
        Check your internet connection and try again. If you are offline, reconnect before retrying.
        No directory data has been submitted.
      </p>
      <button className="button button-primary" onClick={() => reset()} type="button">
        Try again
      </button>
    </main>
  );
}
