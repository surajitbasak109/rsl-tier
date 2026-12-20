import { DetailCard } from "./DetailCard.jsx";

export function TextCard({ title, text, className = "" }) {
  if (!text) return null;
  return <DetailCard title={title} className={className}><p className="detail-copy">{text}</p></DetailCard>;
}
