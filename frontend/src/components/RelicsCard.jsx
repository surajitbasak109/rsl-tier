import { DetailCard } from "./DetailCard.jsx";

export function RelicsCard({ relics = [] }) {
  if (!relics.length) return null;
  return <DetailCard title="Relics"><div className="grid gap-3">{relics.map((item, index) => <article className="border-b border-[#2a2d2e] pb-[11px]" key={`${item.name}-${index}`}><h3 className="mb-[5px] mt-0 text-[.67rem] uppercase tracking-[.1em] text-gold">{item.name || "Relic"}</h3>{item.gemstones?.length > 0 && <p className="m-0 text-[.78rem] leading-[1.6] text-[#d5d3cc]"><b>Gemstones:</b> {item.gemstones.join(", ")}</p>}{item.sources?.length > 0 && <p className="m-0 text-[.78rem] leading-[1.6] text-[#d5d3cc]"><b>Sources:</b> {item.sources.join(", ")}</p>}</article>)}</div></DetailCard>;
}
