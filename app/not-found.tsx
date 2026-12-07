import Link from "next/link";

export default function NotFound() {
  return (
    <main id="main-content" className="category-page">
      <p className="eyebrow">404 / NOT FOUND</p>
      <h1>This page isn’t in the directory.</h1>
      <p className="category-description">The page may have moved, or the address may be incorrect.</p>
      <Link className="button button-primary" href="/">Return home</Link>
    </main>
  );
}
