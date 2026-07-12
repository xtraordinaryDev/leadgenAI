import { Link } from "react-router-dom";
import { useAuth } from "../AuthContext";
import Logo from "../components/Logo";

const FEATURES = [
  {
    icon: "🔍",
    title: "Discover local businesses",
    text: "Pick a state, city, and one of 100+ business categories. We pull every matching business straight from Google Maps — name, phone, website, rating, and reviews.",
  },
  {
    icon: "🩺",
    title: "Automated website audits",
    text: "Every website gets checked in seconds: mobile-friendliness, HTTPS, DIY builders like Wix or GoDaddy, stale copyright years, load speed, and broken pages.",
  },
  {
    icon: "🎯",
    title: "AI lead scoring",
    text: "Each business gets a 0–100 'needs a new website' score with plain-English reasons, so you always know exactly who to call first.",
  },
  {
    icon: "✉️",
    title: "Ready-to-send outreach",
    text: "Personalized cold emails written for every lead, referencing the specific problems found on their site. Copy, send, close.",
  },
  {
    icon: "📊",
    title: "Pipeline tracking",
    text: "Track every lead from new → contacted → replied → won. Filter, search, and sort your entire pipeline in one dashboard.",
  },
  {
    icon: "📁",
    title: "CSV export",
    text: "One click exports your filtered leads — with scores, audits, and emails — ready for your CRM or mail-merge tool.",
  },
];

const STEPS = [
  {
    title: "Pick your market",
    text: "Choose a state, a city, and a business niche — physical therapists in Tampa, roofers in Knoxville, dentists in Boise. Any vertical works.",
  },
  {
    title: "Let the engine run",
    text: "X-traordinary LeadGen finds up to 60 businesses, audits every website, scores each lead, and writes the outreach — all in a few minutes.",
  },
  {
    title: "Close the hottest leads",
    text: "Start at the top of the list: businesses with no website or a broken one. Send the pre-written email and book the call.",
  },
];

function ProductPreview() {
  return (
    <div className="preview-wrap">
      <div className="preview">
        <div className="preview-bar">
          <span className="preview-dot" />
          <span className="preview-dot" />
          <span className="preview-dot" />
          <span className="preview-url">app.leadgen.ai/dashboard</span>
        </div>
        <div className="preview-body">
          <div className="preview-side">
            <div className="pv-label">STATE</div>
            <div className="pv-input">Florida</div>
            <div className="pv-label">CITY</div>
            <div className="pv-input">Tampa</div>
            <div className="pv-label">NICHE</div>
            <div className="pv-input">roofing contractor</div>
            <div className="pv-btn">Find Leads →</div>
          </div>
          <div className="preview-main">
            <div className="pv-stats">
              <div className="pv-stat">
                <div className="n">37</div>
                <div className="l">TOTAL LEADS</div>
              </div>
              <div className="pv-stat">
                <div className="n rose">6</div>
                <div className="l">NO WEBSITE</div>
              </div>
              <div className="pv-stat">
                <div className="n">71.5</div>
                <div className="l">AVG SCORE</div>
              </div>
              <div className="pv-stat">
                <div className="n green">12</div>
                <div className="l">HOT LEADS</div>
              </div>
            </div>
            <div className="pv-lead">
              <div className="pv-score hot">96</div>
              <div className="pv-lines">
                <div className="pv-line w60" />
                <div className="pv-line w35" />
              </div>
              <span className="pv-tag fire">NO WEBSITE</span>
              <span className="pv-tag mail">email ready</span>
            </div>
            <div className="pv-lead">
              <div className="pv-score hot">88</div>
              <div className="pv-lines">
                <div className="pv-line w60" />
                <div className="pv-line w35" />
              </div>
              <span className="pv-tag fire">site broken</span>
              <span className="pv-tag mail">email ready</span>
            </div>
            <div className="pv-lead">
              <div className="pv-score warm">72</div>
              <div className="pv-lines">
                <div className="pv-line w60" />
                <div className="pv-line w35" />
              </div>
              <span className="pv-tag mail">email ready</span>
            </div>
            <div className="pv-lead">
              <div className="pv-score cool">45</div>
              <div className="pv-lines">
                <div className="pv-line w60" />
                <div className="pv-line w35" />
              </div>
              <span className="pv-tag mail">email ready</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default function Landing() {
  const { user } = useAuth();

  return (
    <>
      <nav className="nav">
        <Logo />
        <div className="nav-links">
          <a href="#features">Features</a>
          <a href="#how">How it works</a>
          <a href="#pricing">Pricing</a>
          {user ? (
            <Link to="/dashboard" className="btn btn-primary btn-sm">
              Open Dashboard
            </Link>
          ) : (
            <>
              <Link to="/login">Log in</Link>
              <Link to="/register" className="btn btn-primary btn-sm">
                Get Started Free
              </Link>
            </>
          )}
        </div>
      </nav>

      <header className="hero">
        <div className="hero-eyebrow">
          ⚡ AI-powered lead generation for web designers & agencies
        </div>
        <h1>
          Find businesses that
          <br />
          <span className="grad">desperately need a new website</span>
        </h1>
        <p>
          X-traordinary LeadGen scans any city for local businesses, audits their websites,
          scores how badly they need your help, and writes the outreach email —
          so you spend your time closing, not prospecting.
        </p>
        <div className="hero-ctas">
          <Link to={user ? "/dashboard" : "/register"} className="btn btn-primary">
            Start Finding Leads →
          </Link>
          <a href="#how" className="btn btn-ghost">
            See how it works
          </a>
        </div>
        <div className="hero-note">Free to start · No credit card required</div>
      </header>

      <ProductPreview />

      <section className="section" id="features">
        <h2 className="section-title">
          Everything between “who do I call?” and “invoice sent”
        </h2>
        <p className="section-sub">
          A complete prospecting engine for selling websites to local businesses.
        </p>
        <div className="features">
          {FEATURES.map((f) => (
            <div className="feature" key={f.title}>
              <div className="icon">{f.icon}</div>
              <h3>{f.title}</h3>
              <p>{f.text}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="section" id="how">
        <h2 className="section-title">How it works</h2>
        <p className="section-sub">From zero to a ranked call list in three steps.</p>
        <div className="steps">
          {STEPS.map((s, i) => (
            <div className="step" key={s.title}>
              <div className="num">{i + 1}</div>
              <h3>{s.title}</h3>
              <p>{s.text}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="section" id="pricing">
        <h2 className="section-title">Simple pricing</h2>
        <p className="section-sub">Start free. Upgrade when the leads start closing.</p>
        <div className="pricing">
          <div className="price-card">
            <div className="plan">Starter</div>
            <div className="price">
              $0<span>/mo</span>
            </div>
            <ul>
              <li>3 searches per month</li>
              <li>Website audits & scoring</li>
              <li>Outreach email drafts</li>
              <li>CSV export</li>
            </ul>
            <Link to="/register" className="btn btn-ghost btn-block">
              Start free
            </Link>
          </div>
          <div className="price-card popular">
            <div className="popular-tag">MOST POPULAR</div>
            <div className="plan">Pro</div>
            <div className="price">
              $49<span>/mo</span>
            </div>
            <ul>
              <li>Unlimited searches</li>
              <li>AI scoring & personalized emails</li>
              <li>Full pipeline tracking</li>
              <li>Priority support</li>
            </ul>
            <Link to="/register" className="btn btn-primary btn-block">
              Get Pro
            </Link>
          </div>
          <div className="price-card">
            <div className="plan">Agency</div>
            <div className="price">
              $149<span>/mo</span>
            </div>
            <ul>
              <li>Everything in Pro</li>
              <li>White-label branding</li>
              <li>Team seats</li>
              <li>API access</li>
            </ul>
            <Link to="/register" className="btn btn-ghost btn-block">
              Contact sales
            </Link>
          </div>
        </div>
      </section>

      <div className="cta-band">
        <div className="cta-inner">
          <h2>Your next client is already on the map.</h2>
          <p>Run your first search in under a minute — no credit card required.</p>
          <Link to={user ? "/dashboard" : "/register"} className="btn">
            Start Finding Leads →
          </Link>
        </div>
      </div>

      <footer className="footer">
        X-traordinary LeadGen — AI lead generation for web design businesses. ©{" "}
        {new Date().getFullYear()}
      </footer>
    </>
  );
}
