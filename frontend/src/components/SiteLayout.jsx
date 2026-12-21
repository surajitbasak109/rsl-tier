import { Link } from "react-router-dom";

export function SiteLayout({ children }) {
  return <main className="mx-auto max-w-[1440px] px-[5.5vw] max-[540px]:px-5">
    <header className="flex h-[82px] items-center justify-between border-b border-line max-[540px]:h-[65px]">
      <Link className="flex items-center gap-[11px] font-bold tracking-[.03em] text-[#f4f0e8] no-underline" to="/" aria-label="RSL Tier home"><span className="grid size-[31px] place-items-center border border-gold font-display text-gold">R</span><span>RSL <i className="font-display text-gold">Tier</i></span></Link>
      <div className="text-[.68rem] font-bold tracking-[.2em] text-gold max-[540px]:text-[.55rem]">YOUR CHAMPION ARCHIVE</div>
    </header>
    {children}
    <footer className="mt-5 flex justify-between border-t border-line py-7 text-[.65rem] tracking-[.14em] text-gold">RSL TIER <span className="text-muted">LOCAL DATA · UPDATED BY YOUR SCRAPER</span></footer>
  </main>;
}
