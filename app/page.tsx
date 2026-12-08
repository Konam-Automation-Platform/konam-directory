import Link from "next/link";
import { ListingCard } from "@/components/listing-card";
import { getPublicCategories, getPublicListings } from "@/lib/directory";

export default async function HomePage() {
  const [categories, listings] = await Promise.all([
    getPublicCategories(),
    getPublicListings({ page: 1, pageSize: 6, sort: "recent" })
  ]);

  return (
    <main id="main-content">
      <section className="hero">
        <div className="hero-inner">
          <p className="eyebrow"><span className="eyebrow-dot" /> A considered directory for the Tor ecosystem</p>
          <h1>Find useful resources.<br /><span>Understand the trust.</span></h1>
          <p className="hero-copy">A curated directory of privacy, journalism, education, and public-interest services — with transparent review information, not empty promises.</p>
          <div className="hero-actions">
            <a className="button button-primary" href="#listings">Explore listings <span aria-hidden="true">↘</span></a>
            <a className="button button-secondary" href="#trust">How review works</a>
          </div>
          <div className="hero-note"><span aria-hidden="true">◈</span> No gateway. No proxy. No automatic redirects.</div>
        </div>
        <div className="hero-side" aria-hidden="true">
          <div className="orbit orbit-one" />
          <div className="orbit orbit-two" />
          <div className="orbit-core"><span>K</span></div>
          <div className="orbit-label label-top">OPEN KNOWLEDGE</div>
          <div className="orbit-label label-bottom">PRIVACY BY DESIGN</div>
        </div>
      </section>

      <section className="principles" aria-label="Directory principles">
        <div><span className="principle-index">01 /</span><strong>Curated, not crawled</strong><p>Human-reviewed submissions.</p></div>
        <div><span className="principle-index">02 /</span><strong>Clear trust signals</strong><p>Separate review, availability, and risk.</p></div>
        <div><span className="principle-index">03 /</span><strong>Privacy first</strong><p>No browser-history collection.</p></div>
      </section>

      <section className="section categories-section" id="categories">
        <div className="section-heading">
          <div><p className="eyebrow">DISCOVER BY INTEREST</p><h2>Explore the directory</h2></div>
          <p className="section-intro">Categories are loaded from the live public directory. Select a subject to see its published resources.</p>
        </div>
        {categories && categories.length > 0 ? (
          <div className="category-grid">
            {categories.map((category, index) => (
              <Link className="category-card" href={`/categories/${category.slug}`} key={category.id}>
                <span className="category-number">{String(index + 1).padStart(2, "0")}</span>
                <span className="category-arrow" aria-hidden="true">↗</span>
                <h3>{category.name}</h3>
                <p>{category.description}</p>
              </Link>
            ))}
          </div>
        ) : (
          <p className="data-notice" role="status">Category data is temporarily unavailable. Please try again later.</p>
        )}
      </section>

      <section className="section live-listings" id="listings">
        <div className="section-heading">
          <div><p className="eyebrow">PUBLICATION AFTER REVIEW</p><h2>Recently reviewed resources</h2></div>
          <Link className="text-link" href="/search">Search all listings <span aria-hidden="true">↗</span></Link>
        </div>
        <form className="directory-search" action="/search" method="get">
          <label className="visually-hidden" htmlFor="home-search">Search listings</label>
          <input id="home-search" name="q" type="search" maxLength={120} placeholder="Search by name or description" />
          <button type="submit">Search directory</button>
        </form>
        {listings ? (
          listings.items.length > 0 ? (
            <>
              <div className="listing-grid">{listings.items.map((listing) => <ListingCard key={listing.id} listing={listing} />)}</div>
              <p className="listing-count">Showing {listings.items.length} of {listings.total} published listings.</p>
            </>
          ) : (
            <p className="data-notice" role="status">No public listings have been published yet. Approved resources will appear here after review.</p>
          )
        ) : (
          <p className="data-notice" role="status">Live listings are temporarily unavailable. Please try again later.</p>
        )}
      </section>

      <section className="trust-section" id="trust">
        <div className="trust-copy">
          <p className="eyebrow">READ THE SIGNALS</p>
          <h2>One label can’t tell the whole story.</h2>
          <p>Authenticity, technical availability, and reported risk are different questions. We show them separately so you can make an informed decision.</p>
        </div>
        <div className="trust-list">
          <div><span className="trust-symbol authenticity">A</span><div><strong>Authenticity</strong><p>What has been established about who operates the service?</p></div><span className="trust-meta">IDENTITY</span></div>
          <div><span className="trust-symbol availability">↗</span><div><strong>Availability</strong><p>Has the service recently appeared reachable?</p></div><span className="trust-meta">STATUS</span></div>
          <div><span className="trust-symbol risk">!</span><div><strong>Risk</strong><p>Have concerns or reports been raised?</p></div><span className="trust-meta">CAUTION</span></div>
        </div>
        <p className="trust-footnote">A successful availability check does not prove that a service is authentic or safe. No listing is an endorsement.</p>
      </section>
    </main>
  );
}
