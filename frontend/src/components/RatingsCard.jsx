import { DetailCard } from "./DetailCard.jsx";

export function RatingsCard({ ratings = [] }) {
  if (!ratings.length) return null;
  const groups = ratings.reduce((result, rating) => {
    const group = rating.group || "Other";
    (result[group] ||= []).push(rating);
    return result;
  }, {});
  return <DetailCard title="Content ratings" eyebrow={`${ratings.length} stage ratings`} className="col-span-full">
    <div className="grid grid-cols-2 gap-[18px] max-[480px]:grid-cols-1">{Object.entries(groups).map(([group, items]) => <section className="min-w-0" key={group}>
      <h3 className="mb-[7px] mt-0 text-[.67rem] uppercase tracking-[.1em] text-gold">{group}</h3>{items.map((item) => <div className="flex justify-between gap-3 border-b border-[#2a2d2e] py-[7px] text-[.78rem] text-[#d6d4ce]" key={`${item.stage_id}-${item.group}`}><span>{item.stage_name || item.stage_id}</span><strong className="whitespace-nowrap text-gold">{item.score ?? "N/A"}<small className="font-normal text-muted"> / 5</small></strong></div>)}
    </section>)}</div>
  </DetailCard>;
}
