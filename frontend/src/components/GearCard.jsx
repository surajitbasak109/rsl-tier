import { DetailCard } from "./DetailCard.jsx";

const LABELS = { pve_stats: "PvE stats", pve_sets: "PvE artifact sets", pvp_stats: "PvP stats", pvp_sets: "PvP artifact sets" };

export function GearCard({ gear }) {
  const items = Object.entries(gear || {}).filter(([, value]) => value);
  if (!items.length) return null;
  return <DetailCard title="Gear recommendations" eyebrow="Suggested builds" className="gear-card">
    <div className="gear-grid">{items.map(([key, value]) => <article className="gear-item" key={key}><h3>{LABELS[key] || key.replaceAll("_", " ")}</h3><p>{value}</p></article>)}</div>
  </DetailCard>;
}
