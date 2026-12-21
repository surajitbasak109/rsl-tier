export function DetailCard({ title, eyebrow, className = "", children }) {
  return <section className={`min-w-0 rounded border border-line bg-gradient-to-br from-[#1b1e20] to-[#161819] p-5 max-[480px]:p-4 ${className}`.trim()}>
    {eyebrow && <div className="mb-1.5 text-[.62rem] font-bold uppercase tracking-[.16em] text-gold">{eyebrow}</div>}
    <h2 className="mb-[15px] mt-0 font-display text-[1.23rem] font-semibold">{title}</h2>
    {children}
  </section>;
}
