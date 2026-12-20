import { DetailCard } from "./DetailCard.jsx";

export function RelicsCard({ relics = [] }) {
  if (!relics.length) return null;
  return <DetailCard title="Relics"><div className="relic-list">{relics.map((item, index) => <article key={`${item.name}-${index}`}><h3>{item.name || "Relic"}</h3>{item.gemstones?.length > 0 && <p><b>Gemstones:</b> {item.gemstones.join(", ")}</p>}{item.sources?.length > 0 && <p><b>Sources:</b> {item.sources.join(", ")}</p>}</article>)}</div></DetailCard>;
}
