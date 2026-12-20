import { DetailCard } from "./DetailCard.jsx";

export function ArenaCard({ roles = [], liveArena }) {
  const hasLive = liveArena && Object.keys(liveArena).length;
  if (!roles.length && !hasLive) return null;
  return <DetailCard title="Arena" eyebrow="Competitive use">
    {roles.length > 0 && <div className="arena-roles">{roles.map((role) => <span className="role-pill" key={`${role.name}-${role.score}`}>{role.name}<b>{role.score}/5</b></span>)}</div>}
    {hasLive && <div className="live-arena"><h3>Live Arena</h3>{Object.entries(liveArena).map(([key, value]) => <p key={key}><span>{key.replace(/_percent$/, "").replaceAll("_", " ")}</span><strong>{value}{key.endsWith("_percent") ? "%" : ""}</strong></p>)}</div>}
  </DetailCard>;
}
