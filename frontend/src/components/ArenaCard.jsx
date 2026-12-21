import { DetailCard } from "./DetailCard.jsx";

export function ArenaCard({ roles = [], liveArena }) {
  const hasLive = liveArena && Object.keys(liveArena).length;
  if (!roles.length && !hasLive) return null;
  return <DetailCard title="Arena" eyebrow="Competitive use">
    {roles.length > 0 && <div className="flex flex-wrap gap-[7px]">{roles.map((role) => <span className="flex items-center gap-[9px] border border-[#393a35] bg-[#1d1e1a] px-[10px] py-2 text-[.75rem] text-[#dedbd3]" key={`${role.name}-${role.score}`}>{role.name}<b className="text-gold">{role.score}/5</b></span>)}</div>}
    {hasLive && <div className="mt-[15px]"><h3 className="mb-[7px] mt-0 text-[.67rem] uppercase tracking-[.1em] text-gold">Live Arena</h3>{Object.entries(liveArena).map(([key, value]) => <p className="my-0 flex justify-between gap-3 border-b border-[#2a2d2e] py-[7px] text-[.8rem] capitalize text-[#d5d3cc]" key={key}><span>{key.replace(/_percent$/, "").replaceAll("_", " ")}</span><strong className="text-gold">{value}{key.endsWith("_percent") ? "%" : ""}</strong></p>)}</div>}
  </DetailCard>;
}
