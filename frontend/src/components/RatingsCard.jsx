import { DetailCard } from "./DetailCard.jsx";

export function RatingsCard({ ratings = [] }) {
  if (!ratings.length) return null;
  const groups = ratings.reduce((result, rating) => {
    const group = rating.group || "Other";
    (result[group] ||= []).push(rating);
    return result;
  }, {});
  return <DetailCard title="Content ratings" eyebrow={`${ratings.length} stage ratings`} className="ratings-card">
    <div className="ratings-groups">{Object.entries(groups).map(([group, items]) => <section className="rating-group" key={group}>
      <h3>{group}</h3>{items.map((item) => <div className="rating-row" key={`${item.stage_id}-${item.group}`}><span>{item.stage_name || item.stage_id}</span><strong>{item.score ?? "N/A"}<small> / 5</small></strong></div>)}
    </section>)}</div>
  </DetailCard>;
}
