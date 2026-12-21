import { DetailCard } from "./DetailCard.jsx";

export function BlessingsCard({ blessings = [] }) {
  if (!blessings.length) return null;
  return <DetailCard title="Blessings"><ul className="m-0 flex list-none flex-wrap gap-2 p-0">{blessings.map((item, index) => <li className="flex items-center gap-[9px] border border-[#393a35] bg-[#1d1e1a] px-[10px] py-2 text-[.75rem]" key={`${item.rank}-${item.name}-${index}`}><strong className="text-[#eee]">{item.name || "Blessing"}</strong>{item.rank && <span className="text-muted">{item.rank}</span>}</li>)}</ul></DetailCard>;
}
