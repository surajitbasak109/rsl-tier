import { useEffect, useMemo, useState } from "react";
import { ChampionCard } from "../components/ChampionCard.jsx";

const PAGE_SIZE = 60;

function pageNumbers(currentPage, pageCount) {
  if (pageCount <= 7) return Array.from({ length: pageCount }, (_, index) => index + 1);
  if (currentPage <= 4) return [1, 2, 3, 4, 5, "ellipsis-end", pageCount];
  if (currentPage >= pageCount - 3) return [1, "ellipsis-start", pageCount - 4, pageCount - 3, pageCount - 2, pageCount - 1, pageCount];
  return [1, "ellipsis-start", currentPage - 1, currentPage, currentPage + 1, "ellipsis-end", pageCount];
}

function championRating(champion) {
  const value = Number(champion.overall_rating);
  return champion.overall_rating != null && Number.isFinite(value) ? value : null;
}

export function ChampionListPage({ champions }) {
  const [query, setQuery] = useState("");
  const [faction, setFaction] = useState("");
  const [affinity, setAffinity] = useState("");
  const [sort, setSort] = useState("rating");
  const [page, setPage] = useState(1);
  const factions = useMemo(() => [...new Set(champions.map((item) => item.faction).filter(Boolean))].sort(), [champions]);
  const affinities = useMemo(() => [...new Set(champions.map((item) => item.affinity).filter(Boolean))].sort(), [champions]);
  const visible = useMemo(() => {
    const list = champions.filter((champion) => (champion.name || "").toLocaleLowerCase().includes(query.trim().toLocaleLowerCase())
      && (!faction || champion.faction === faction) && (!affinity || champion.affinity === affinity));
    list.sort((a, b) => {
      if (sort === "name") return (a.name || "").localeCompare(b.name || "");
      if (sort === "ratings") return (b.ratings_count ?? b.ratings?.length ?? 0) - (a.ratings_count ?? a.ratings?.length ?? 0);
      return (championRating(b) ?? -1) - (championRating(a) ?? -1) || (a.name || "").localeCompare(b.name || "");
    });
    return list;
  }, [champions, query, faction, affinity, sort]);
  useEffect(() => setPage(1), [query, faction, affinity, sort]);

  const pageCount = Math.ceil(visible.length / PAGE_SIZE);
  const pageStart = (page - 1) * PAGE_SIZE;
  const pageEnd = Math.min(pageStart + PAGE_SIZE, visible.length);
  const pageItems = visible.slice(pageStart, pageEnd);
  const pages = pageNumbers(page, pageCount);

  function goToPage(nextPage) {
    setPage(nextPage);
    document.getElementById("champion-grid")?.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function pagination() {
    if (pageCount <= 1) return null;
    return <nav className="mt-7 flex flex-wrap items-center justify-between gap-4 border-t border-line pt-5" aria-label="Champion collection pages">
      <p className="m-0 text-[.78rem] text-muted" aria-live="polite">Showing <span className="font-semibold text-[#e9e7e1]">{pageStart + 1}–{pageEnd}</span> of <span className="font-semibold text-[#e9e7e1]">{visible.length}</span> champions</p>
      <div className="flex items-center gap-1.5 max-[540px]:w-full max-[540px]:justify-center max-[540px]:flex-wrap" role="group" aria-label="Pagination controls">
        <button type="button" className="mr-1 h-9 rounded border border-line bg-[#191c1e] px-3 text-[.76rem] font-semibold text-[#d7d5ce] transition hover:border-[#76643d] hover:text-gold disabled:cursor-not-allowed disabled:opacity-40" onClick={() => goToPage(page - 1)} disabled={page === 1} aria-label="Previous page">Previous</button>
        {pages.map((number, index) => typeof number === "string"
          ? <span className="grid size-9 place-items-center text-sm text-muted" key={`${number}-${index}`} aria-hidden="true">…</span>
          : <button type="button" className={`grid size-9 place-items-center rounded border text-[.8rem] font-semibold transition ${number === page ? "border-gold bg-[#d9b66d] text-[#171614] shadow-[0_0_18px_rgba(217,182,109,.12)]" : "border-line bg-[#191c1e] text-[#d7d5ce] hover:border-[#76643d] hover:text-gold"}`} key={number} onClick={() => goToPage(number)} aria-label={`Page ${number}`} aria-current={number === page ? "page" : undefined}>{number}</button>)}
        <button type="button" className="ml-1 h-9 rounded border border-line bg-[#191c1e] px-3 text-[.76rem] font-semibold text-[#d7d5ce] transition hover:border-[#76643d] hover:text-gold disabled:cursor-not-allowed disabled:opacity-40" onClick={() => goToPage(page + 1)} disabled={page === pageCount} aria-label="Next page">Next</button>
      </div>
    </nav>;
  }

  return <>
    <section className="flex items-center justify-between border-b border-line py-[74px] pb-[68px] max-[850px]:py-[55px] max-[850px]:pb-[55px]" id="top"><div><div className="text-[.68rem] font-bold tracking-[.2em] text-gold">TACTICAL INDEX · RAID SHADOW LEGENDS</div><h1 className="my-[19px] text-[clamp(3.5rem,8vw,7rem)] leading-[.96] tracking-[-.065em]">Build your<br /><em className="font-display font-semibold text-gold">best team.</em></h1><p className="max-w-[430px] text-[1.03rem] leading-[1.7] text-muted">A clear view of your champions, their strengths, and where they shine.</p></div><div className="pr-[6vw] font-serif text-[clamp(8rem,20vw,17rem)] leading-[.7] text-[#423824] max-[850px]:p-0 max-[540px]:text-[7rem]" aria-hidden="true">✳</div></section>
    <section className="flex items-end justify-between gap-6 py-[38px] pb-[22px] max-[850px]:flex-col max-[850px]:items-start"><div><h2 className="m-0 font-display text-[1.7rem]">Champion collection</h2><p className="mt-1.5 text-[.84rem] text-muted">{visible.length} of {champions.length} champions</p></div><div className="flex flex-wrap gap-2 max-[850px]:w-full">
      <input className="h-[42px] min-w-[190px] rounded-[3px] border border-line bg-[#181a1c] px-3 text-[.8rem] text-[#e9e7e1] focus:border-gold focus:outline-none max-[850px]:flex-1 max-[540px]:min-w-full" aria-label="Search champions" placeholder="Search champions" value={query} onChange={(event) => setQuery(event.target.value)} />
      <select className="h-[42px] rounded-[3px] border border-line bg-[#181a1c] px-3 text-[.8rem] text-[#e9e7e1] focus:border-gold focus:outline-none max-[540px]:min-w-[calc(50%_-_8px)] max-[540px]:flex-1" aria-label="Filter faction" value={faction} onChange={(event) => setFaction(event.target.value)}><option value="">All factions</option>{factions.map((item) => <option key={item}>{item}</option>)}</select>
      <select className="h-[42px] rounded-[3px] border border-line bg-[#181a1c] px-3 text-[.8rem] text-[#e9e7e1] focus:border-gold focus:outline-none max-[540px]:min-w-[calc(50%_-_8px)] max-[540px]:flex-1" aria-label="Filter affinity" value={affinity} onChange={(event) => setAffinity(event.target.value)}><option value="">All affinities</option>{affinities.map((item) => <option key={item}>{item}</option>)}</select>
      <select className="h-[42px] rounded-[3px] border border-line bg-[#181a1c] px-3 text-[.8rem] text-[#e9e7e1] focus:border-gold focus:outline-none max-[540px]:min-w-[calc(50%_-_8px)] max-[540px]:flex-1" aria-label="Sort champions" value={sort} onChange={(event) => setSort(event.target.value)}><option value="rating">Top rated</option><option value="ratings">Most ratings</option><option value="name">Name A–Z</option></select>
    </div></section>
    {visible.length ? <>
      <section className="grid scroll-mt-6 grid-cols-[repeat(auto-fill,minmax(210px,1fr))] gap-3" id="champion-grid" aria-label={`Champions, page ${page} of ${pageCount}`}>{pageItems.map((champion) => <ChampionCard champion={champion} key={champion.id} />)}</section>
      {pagination()}
    </>
      : <div className="border border-dashed border-line px-5 py-[45px] text-center text-muted">{champions.length ? "No champions match these filters." : "Your collection is empty. Scrape a champion to get started."}</div>}
  </>;
}
