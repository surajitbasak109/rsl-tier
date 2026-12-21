import { DetailCard } from "./DetailCard.jsx";

export function TextCard({ title, text }) {
  if (!text) return null;
  return <DetailCard title={title}><p className="m-0 leading-[1.7] text-[#d5d3cc]">{text}</p></DetailCard>;
}
