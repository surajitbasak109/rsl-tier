import { DetailCard } from "./DetailCard.jsx";

export function MasteriesCard({ masteries }) {
  if (!masteries || !Object.keys(masteries).length) return null;
  const builds = Object.entries(masteries);
  const buildLabel = (name) => name
    .replace(/^(pve|pvp)-/i, (_, mode) => `${mode.toLowerCase() === "pve" ? "PvE" : "PvP"} build `)
    .replaceAll("-", " ");

  return <DetailCard title="Masteries" eyebrow={`${Object.keys(masteries).length} saved builds`} className="col-span-full">
    <div className="grid grid-cols-2 items-start gap-3 max-[720px]:grid-cols-1">{builds.map(([build, trees], index) => <article className={`min-w-0 border border-[#303335] bg-[#17191a] p-3 ${builds.length % 2 === 1 && index === builds.length - 1 ? "col-span-2 max-[720px]:col-span-1" : ""}`} key={build}>
        <h3 className="mb-3 mt-0 border-b border-[#303335] pb-2 font-display text-lg text-gold">{buildLabel(build)}</h3>
        <div className="grid gap-3 lg:grid-cols-2">{Object.entries(trees || {}).map(([tree, names]) => <div className="min-w-0" key={tree}>
          <h5 className="mb-1 mt-0 text-[.62rem] font-bold uppercase tracking-[.1em] text-gold">{tree}</h5>
          <ul className="m-0 list-disc space-y-1 pl-4 text-[.72rem] leading-[1.5] text-[#d5d3cc]">{(Array.isArray(names) ? names : [names]).map((name, index) => <li key={`${index}-${name}`}>{name}</li>)}</ul>
        </div>)}</div>
      </article>)}</div>
  </DetailCard>;
}
