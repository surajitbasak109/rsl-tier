import { Link } from "react-router-dom";

function ratingOf(champion) {
  const value = Number(champion.overall_rating);
  return champion.overall_rating != null && Number.isFinite(value) ? value : null;
}

export function ChampionCard({ champion }) {
  const rating = ratingOf(champion);
  const initials = (champion.name || "?").split(/\s+/).slice(0, 2).map((part) => part[0]).join("").toUpperCase();
  return <Link className="relative min-h-[270px] overflow-hidden rounded border border-line bg-gradient-to-br from-[#1c1f20] to-[#151718] p-4 text-left text-inherit no-underline transition duration-200 hover:-translate-y-[3px] hover:border-[#877346]" to={`/champions/${encodeURIComponent(champion.id)}`}>
    <div className="flex items-center justify-between text-[.66rem] uppercase tracking-[.1em] text-[#aba99f]"><span>{champion.affinity || "CHAMPION"}</span><span>{rating == null ? "N/A" : `${rating} / 5`} <b className="text-gold">★</b></span></div>
    <div className="mx-auto my-6 grid size-[92px] place-items-center overflow-hidden rounded-full border border-[#655637] bg-[radial-gradient(circle_at_50%_45%,#48402d,#22211c_70%)] font-display text-[1.8rem] text-gold">{champion.image_url ? <img className="size-full object-cover" src={champion.image_url} alt={`${champion.name} portrait`} loading="lazy" onError={(event) => { event.currentTarget.replaceWith(Object.assign(document.createElement("span"), { textContent: initials })); }} /> : <span>{initials}</span>}</div>
    <h3 className="m-0 text-center font-display text-[1.2rem]">{champion.name || "Unknown champion"}</h3><p className="my-1.5 text-center text-[.77rem] text-muted">{champion.faction || "Faction unknown"}</p><span className="absolute bottom-[13px] right-[15px] text-[1.1rem] text-gold" aria-hidden="true">↗</span>
  </Link>;
}
