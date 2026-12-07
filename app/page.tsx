import Link from "next/link";

const categories = [
  { slug: "privacy-security", number: "01", title: "Privacy & security", detail: "Tools, guidance, and digital safety resources." },
  { slug: "news-journalism", number: "02", title: "News & journalism", detail: "Independent reporting and public-interest media." },
  { slug: "human-rights", number: "03", title: "Human rights", detail: "Organizations supporting rights and civil liberties." },
  { slug: "education-research", number: "04", title: "Education & research", detail: "Learning, archives, and research resources." },
  { slug: "communication", number: "05", title: "Private communication", detail: "Privacy-focused communication resources." },
  { slug: "communities", number: "06", title: "Forums & communities", detail: "Legitimate communities and knowledge exchange." }
];

export default function HomePage() {
  return (
    <main id="main-content">
      <section className="hero">
        <div className="hero-inner">
          <p className="eyebrow"><span className="eyebrow-dot" /> A considered directory for the Tor ecosystem</p>
          <h1>Find useful resources.<br /><span>Understand the trust.</span></h1>
          <p className="hero-copy">A curated directory of privacy, journalism, education, and public-interest services — with transparent review information, not empty promises.</p>
          <div className="hero-actions">
            <a className="button button-primary" href="#categories">Explore categories <span aria-hidden="true">↘</span></a>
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
          <p className="section-intro">Start with a subject. Each category will show reviewed resources and explain what each status means.</p>
        </div>
        <div className="category-grid">
          {categories.map((category) => (
            <Link className="category-card" href={`/categories/${category.slug}`} key={category.slug}>
              <span className="category-number">{category.number}</span>
              <span className="category-arrow" aria-hidden="true">↗</span>
              <h3>{category.title}</h3>
              <p>{category.detail}</p>
            </Link>
          ))}
        </div>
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

      <section className="empty-preview">
        <div className="empty-icon" aria-hidden="true">⌕</div>
        <div><p className="eyebrow">THE DIRECTORY IS BEING BUILT</p><h2>Quality before quantity.</h2><p>Public listings will appear here only after review. No sample onion addresses or unverified destinations are published in this preview.</p></div>
      </section>
    </main>
  );
}
