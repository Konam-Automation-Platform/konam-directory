import Link from "next/link";

export function SiteHeader() {
  return (
    <header className="site-header">
      <div className="header-inner">
        <Link className="brand" href="/" aria-label="Konam Directory home">
          <span className="brand-mark" aria-hidden="true">K</span>
          <span>konam<span className="brand-light"> directory</span></span>
        </Link>
        <nav className="main-nav" aria-label="Main navigation">
          <Link href="/#categories">Explore</Link>
          <Link href="/#trust">Trust guide</Link>
          <Link href="/login">Sign in</Link>
          <Link href="/submissions">My submissions</Link>
          <Link className="nav-submit" href="/submit">Submit a resource</Link>
        </nav>
      </div>
    </header>
  );
}
