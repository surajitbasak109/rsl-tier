import { DetailCard } from "./DetailCard.jsx";

const LABELS = { pve_stats: "PvE stats", pve_sets: "PvE artifact sets", pvp_stats: "PvP stats", pvp_sets: "PvP artifact sets" };

export function GearCard({ gear }) {
  const items = Object.entries(gear || {}).filter(([, value]) => value);
  if (!items.length) return null;
  return <DetailCard title="Gear recommendations" eyebrow="Suggested builds">
    <div className="grid grid-cols-2 gap-[9px] max-[480px]:grid-cols-1">{items.map(([key, value]) => <article className="border border-[#303335] bg-[#17191a] p-[13px]" key={key}><h3 className="mb-[7px] mt-0 text-[.67rem] uppercase tracking-[.1em] text-gold">{LABELS[key] || key.replaceAll("_", " ")}</h3><p className="m-0 text-[.84rem] leading-[1.55] text-[#e1dfd8]">{value}</p></article>)}</div>
  </DetailCard>;
}
