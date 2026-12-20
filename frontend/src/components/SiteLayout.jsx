import { Link } from "react-router-dom";

export function SiteLayout({ children }) {
  return <main className="page-shell">
    <header className="masthead">
      <Link className="wordmark" to="/" aria-label="RSL Tier home"><span className="sigil">R</span><span>RSL <i>Tier</i></span></Link>
      <div className="masthead-note">YOUR CHAMPION ARCHIVE</div>
    </header>
    {children}
    <footer>RSL TIER <span>LOCAL DATA · UPDATED BY YOUR SCRAPER</span></footer>
  </main>;
}
