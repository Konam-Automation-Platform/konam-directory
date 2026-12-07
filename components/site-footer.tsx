import Link from "next/link";

export function SiteFooter() {
  return (
    <footer className="site-footer">
      <div className="footer-inner">
        <Link className="footer-brand" href="/">Konam Directory</Link>
        <p>A curated index, not a gateway. Your browsing stays between you and your browser.</p>
        <span>© {new Date().getFullYear()} Konam</span>
      </div>
    </footer>
  );
}
