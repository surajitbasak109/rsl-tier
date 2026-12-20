import { DetailCard } from "./DetailCard.jsx";

export function BlessingsCard({ blessings = [] }) {
  if (!blessings.length) return null;
  return <DetailCard title="Blessings"><ul className="pill-list">{blessings.map((item, index) => <li key={`${item.rank}-${item.name}-${index}`}><strong>{item.name || "Blessing"}</strong>{item.rank && <span>{item.rank}</span>}</li>)}</ul></DetailCard>;
}
