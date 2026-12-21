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
    <section className="flex items-center justify-between border-b border-line py-[74px] pb-[68px] max-[850px]:py-[55px] max-[850px]:pb-[55px]" id="top"><div><div className="text-[.68rem] font-bold tracking-[.2em] text-gold">TACTICAL INDEX · RAID SHADOW LEGENDS</div><h1 className="my-[19px] text-[clamp(3.5rem,8vw,7rem)] leading-[.96] tracking-[-.065em]">Build your<br /><em className="font-display font-semibold text-gold">best team.</em></h1><p className="max-w-[430px] text-[1.03rem] leading-[1.7] text-muted">A clear view of your champions, their strengths, and where they shine.</p></div><div className="pr-[6vw] font-serif text-[clamp(8rem,20vw,17rem)] leading-[.7] text-[#423824] max-[850px]:p-0 max-[540px]:text-[7rem]" aria-hidden="true">✳</div></section>
    <section className="flex items-end justify-between gap-6 py-[38px] pb-[22px] max-[850px]:flex-col max-[850px]:items-start"><div><h2 className="m-0 font-display text-[1.7rem]">Champion collection</h2><p className="mt-1.5 text-[.84rem] text-muted">{visible.length} of {champions.length} champions</p></div><div className="flex flex-wrap gap-2 max-[850px]:w-full">
      <input className="h-[42px] min-w-[190px] rounded-[3px] border border-line bg-[#181a1c] px-3 text-[.8rem] text-[#e9e7e1] focus:border-gold focus:outline-none max-[850px]:flex-1 max-[540px]:min-w-full" aria-label="Search champions" placeholder="Search champions" value={query} onChange={(event) => setQuery(event.target.value)} />
      <select className="h-[42px] rounded-[3px] border border-line bg-[#181a1c] px-3 text-[.8rem] text-[#e9e7e1] focus:border-gold focus:outline-none max-[540px]:min-w-[calc(50%_-_8px)] max-[540px]:flex-1" aria-label="Filter faction" value={faction} onChange={(event) => setFaction(event.target.value)}><option value="">All factions</option>{factions.map((item) => <option key={item}>{item}</option>)}</select>
      <select className="h-[42px] rounded-[3px] border border-line bg-[#181a1c] px-3 text-[.8rem] text-[#e9e7e1] focus:border-gold focus:outline-none max-[540px]:min-w-[calc(50%_-_8px)] max-[540px]:flex-1" aria-label="Filter affinity" value={affinity} onChange={(event) => setAffinity(event.target.value)}><option value="">All affinities</option>{affinities.map((item) => <option key={item}>{item}</option>)}</select>
      <select className="h-[42px] rounded-[3px] border border-line bg-[#181a1c] px-3 text-[.8rem] text-[#e9e7e1] focus:border-gold focus:outline-none max-[540px]:min-w-[calc(50%_-_8px)] max-[540px]:flex-1" aria-label="Sort champions" value={sort} onChange={(event) => setSort(event.target.value)}><option value="rating">Top rated</option><option value="ratings">Most ratings</option><option value="name">Name A–Z</option></select>
    </div></section>
    {visible.length ? <section className="grid grid-cols-[repeat(auto-fill,minmax(210px,1fr))] gap-3">{visible.map((champion) => <ChampionCard champion={champion} key={champion.id} />)}</section>
      : <div className="border border-dashed border-line px-5 py-[45px] text-center text-muted">{champions.length ? "No champions match these filters." : "Your collection is empty. Scrape a champion to get started."}</div>}
  </>;
}
