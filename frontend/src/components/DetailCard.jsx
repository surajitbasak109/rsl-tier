export function DetailCard({ title, eyebrow, className = "", children }) {
  return <section className={`detail-card ${className}`.trim()}>
    {eyebrow && <div className="detail-eyebrow">{eyebrow}</div>}
    <h2>{title}</h2>
    {children}
  </section>;
}
