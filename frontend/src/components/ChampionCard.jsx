import { Link } from "react-router-dom";

function ratingOf(champion) {
  const value = Number(champion.overall_rating);
  return champion.overall_rating != null && Number.isFinite(value) ? value : null;
}

export function ChampionCard({ champion }) {
  const rating = ratingOf(champion);
  const initials = (champion.name || "?").split(/\s+/).slice(0, 2).map((part) => part[0]).join("").toUpperCase();
  return <Link className="champion-card" to={`/champions/${encodeURIComponent(champion.id)}`}>
    <div className="card-top"><span>{champion.affinity || "CHAMPION"}</span><span>{rating == null ? "N/A" : `${rating} / 5`} <b>★</b></span></div>
    <div className="portrait">{champion.image_url ? <img src={champion.image_url} alt={`${champion.name} portrait`} loading="lazy" onError={(event) => { event.currentTarget.replaceWith(Object.assign(document.createElement("span"), { textContent: initials })); }} /> : <span>{initials}</span>}</div>
    <h3>{champion.name || "Unknown champion"}</h3><p>{champion.faction || "Faction unknown"}</p><span className="card-arrow" aria-hidden="true">↗</span>
  </Link>;
}
