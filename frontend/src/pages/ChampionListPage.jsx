import { useMemo, useState } from "react";
import { ChampionCard } from "../components/ChampionCard.jsx";

function championRating(champion) {
  const value = Number(champion.overall_rating);
  return champion.overall_rating != null && Number.isFinite(value) ? value : null;
}

export function ChampionListPage({ champions }) {
  const [query, setQuery] = useState("");
  const [faction, setFaction] = useState("");
  const [affinity, setAffinity] = useState("");
  const [sort, setSort] = useState("rating");
  const factions = useMemo(() => [...new Set(champions.map((item) => item.faction).filter(Boolean))].sort(), [champions]);
  const affinities = useMemo(() => [...new Set(champions.map((item) => item.affinity).filter(Boolean))].sort(), [champions]);
  const visible = useMemo(() => {
    const list = champions.filter((champion) => (champion.name || "").toLocaleLowerCase().includes(query.trim().toLocaleLowerCase())
      && (!faction || champion.faction === faction) && (!affinity || champion.affinity === affinity));
    list.sort((a, b) => {
      if (sort === "name") return (a.name || "").localeCompare(b.name || "");
      if (sort === "ratings") return (b.ratings || []).length - (a.ratings || []).length;
      return (championRating(b) ?? -1) - (championRating(a) ?? -1) || (a.name || "").localeCompare(b.name || "");
    });
    return list;
  }, [champions, query, faction, affinity, sort]);

  return <>
    <section className="intro" id="top"><div><div className="eyebrow">TACTICAL INDEX · RAID SHADOW LEGENDS</div><h1>Build your<br /><em>best team.</em></h1><p className="intro-copy">A clear view of your champions, their strengths, and where they shine.</p></div><div className="intro-mark" aria-hidden="true">✳</div></section>
    <section className="collection-head"><div><h2>Champion collection</h2><p>{visible.length} of {champions.length} champions</p></div><div className="filters">
      <input aria-label="Search champions" placeholder="Search champions" value={query} onChange={(event) => setQuery(event.target.value)} />
      <select aria-label="Filter faction" value={faction} onChange={(event) => setFaction(event.target.value)}><option value="">All factions</option>{factions.map((item) => <option key={item}>{item}</option>)}</select>
      <select aria-label="Filter affinity" value={affinity} onChange={(event) => setAffinity(event.target.value)}><option value="">All affinities</option>{affinities.map((item) => <option key={item}>{item}</option>)}</select>
      <select aria-label="Sort champions" value={sort} onChange={(event) => setSort(event.target.value)}><option value="rating">Top rated</option><option value="ratings">Most ratings</option><option value="name">Name A–Z</option></select>
    </div></section>
    {visible.length ? <section className="champion-grid">{visible.map((champion) => <ChampionCard champion={champion} key={champion.id} />)}</section>
      : <div className="empty-state">{champions.length ? "No champions match these filters." : "Your collection is empty. Scrape a champion to get started."}</div>}
  </>;
}
