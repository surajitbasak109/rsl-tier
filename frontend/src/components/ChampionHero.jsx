export function ChampionHero({ champion }) {
  const rating = Number(champion.overall_rating);
  const hasRating = champion.overall_rating != null && Number.isFinite(rating);
  const initials = (champion.name || "?").split(/\s+/).slice(0, 2).map((part) => part[0]).join("").toUpperCase();
  return <section className="champion-hero">
    <div className="hero-portrait">{champion.image_url ? <img src={champion.image_url} alt={`${champion.name} portrait`} onError={(event) => { event.currentTarget.replaceWith(Object.assign(document.createElement("span"), { textContent: initials })); }} /> : <span>{initials}</span>}</div>
    <div className="hero-copy"><div className="eyebrow">CHAMPION PROFILE</div><h1>{champion.name || "Unknown champion"}</h1><p>{[champion.faction, champion.affinity, champion.rarity].filter(Boolean).join(" · ")}</p></div>
    <div className="hero-rating"><span>OVERALL RATING</span><strong>{hasRating ? rating.toFixed(1) : "N/A"}</strong><small>out of 5</small></div>
  </section>;
}
