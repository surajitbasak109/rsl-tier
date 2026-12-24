import { DetailCard } from "./DetailCard.jsx";
import { SvgIcon } from "./SvgIcon.jsx";
import { useState } from "react";

// Mastery names are grouped by the six rows in each mastery tree.
const masteryRows = {
  offense: [
    ["Blade Disciple", "Deadly Precision"],
    ["Heart of Glory", "Keen Strike", "Shield Breaker", "Grim Resolve"],
    ["Single Out", "Life Drinker", "Whirlwind of Death", "Ruthless Ambush"],
    ["Bring It Down", "Wrath of the Slain", "Cycle of Violence", "Opportunist"],
    ["Methodical", "Kill Streak", "Blood Shield", "Stoked to Fury"],
    ["Warmaster", "Helmsmasher", "Giant Slayer", "Flawless Execution"],
  ],
  defense: [
    ["Tough Skin", "Defiant"],
    ["Blastproof", "Rejuvenation", "Mighty Endurance", "Improved Parry"],
    ["Shadow Heal", "Resurgent", "Bloodthirst", "Wisdom of Battle"],
    ["Solidarity", "Delay Death", "Harvest Despair", "Stubbornness"],
    ["Selfless Defender", "Cycle of Revenge", "Retribution", "Deterrence"],
    ["Iron Skin", "Bulwark", "Fearsome Presence", "Unshakeable"],
  ],
  support: [
    ["Steadfast", "Pinpoint Accuracy"],
    ["Lay on Hands", "Shieldbearer", "Exalt in Death", "Charged Focus"],
    ["Healing Savior", "Rapid Response", "Swarm Smiter", "Arcane Celerity"],
    ["Merciful Aid", "Cycle of Magic", "Lore of Steel", "Evil Eye"],
    ["Lasting Gifts", "Spirit Haste", "Sniper", "Master Hexer"],
    ["Elixir of Life", "Timely Intervention", "Oppressor", "Eagle-Eye"],
  ],
};

const masteryDepth = Object.fromEntries(Object.entries(masteryRows).map(([tree, rows]) => [
  tree,
  Object.fromEntries(rows.flatMap((names, depth) => names.map((name) => [normalizeName(name), depth]))),
]));

function normalizeName(name) {
  return name.trim().toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();
}

function getMasteryName(value) {
  return (typeof value === "string" ? value : value?.name || "").split(" - ", 1)[0].trim();
}

function MasteryTree({ tree, values }) {
  const selected = (Array.isArray(values) ? values : [values])
    .map(getMasteryName)
    .filter(Boolean)
    .map((name) => ({ name, depth: masteryDepth[tree]?.[normalizeName(name)] }))
    .filter(({ depth }) => depth !== undefined);

  if (!selected.length) return null;

  return <div className="min-w-0">
    <h4 className="mb-2 mt-0 text-[.62rem] font-bold uppercase tracking-[.1em] text-gold">{tree}</h4>
    <div className="grid gap-1.5" role="list" aria-label={`${tree} masteries`}>
      {masteryRows[tree].map((_, depth) => {
        const rowLimit = depth === 0 || depth === 5 ? 1 : 2;
        const row = selected.filter((mastery) => mastery.depth === depth).slice(0, rowLimit);
        return <div className="flex min-h-10 items-center justify-center gap-2 border border-[#2a2d2e] bg-[#121415] px-2 py-1" key={depth} role="listitem" aria-label={`Tier ${depth + 1}`}>
          {row.map(({ name }) => {
            const filename = name.replace(/[\s-]+/g, "_");
            return <span className="inline-flex" key={name} title={name}>
              <SvgIcon tree={tree} filename={filename} alt={name} size={36} />
            </span>;
          })}
        </div>;
      })}
    </div>
  </div>;
}

function MasteryDetails({ tree, values }) {
  const names = (Array.isArray(values) ? values : [values]).filter(Boolean);
  if (!names.length) return null;
  return <div className="min-w-0">
    <h4 className="mb-1 mt-0 text-[.62rem] font-bold uppercase tracking-[.1em] text-gold">{tree}</h4>
    <ul className="m-0 list-disc space-y-1 pl-4 text-[.72rem] leading-[1.5] text-[#d5d3cc]">
      {names.map((value, index) => {
        const name = getMasteryName(value);
        const description = typeof value === "string" ? value.slice(name.length).replace(/^\s*-\s*/, "") : value?.description;
        return <li key={`${index}-${name}`}><span className="font-semibold text-[#f3f0e9]">{name}</span>{description && ` — ${description}`}</li>;
      })}
    </ul>
  </div>;
}

export function MasteriesCard({ masteries }) {
  if (!masteries || !Object.keys(masteries).length) return null;
  const builds = Object.entries(masteries);
  const [detailBuilds, setDetailBuilds] = useState({});
  const buildLabel = (name) => name
    .replace(/^(pve|pvp)-/i, (_, mode) => `${mode.toLowerCase() === "pve" ? "PvE" : "PvP"} build `)
    .replaceAll("-", " ");

  return <DetailCard title="Masteries" eyebrow={`${builds.length} saved builds`} className="col-span-full">
    <div className="grid grid-cols-2 items-start gap-3 max-[720px]:grid-cols-1">
      {builds.map(([build, trees], index) => {
        return <article className={`min-w-0 border border-[#303335] bg-[#17191a] p-3 ${builds.length % 2 === 1 && index === builds.length - 1 ? "col-span-2 max-[720px]:col-span-1" : ""}`} key={build}>
          <h3 className="mb-3 mt-0 border-b border-[#303335] pb-2 font-display text-lg text-gold">{buildLabel(build)}</h3>
          <button
            type="button"
            className="mb-3 rounded border border-[#49443a] px-2.5 py-1 text-xs font-semibold text-gold hover:bg-[#25231f] focus-visible:outline focus-visible:outline-2 focus-visible:outline-gold"
            aria-pressed={Boolean(detailBuilds[build])}
            onClick={() => setDetailBuilds((current) => ({ ...current, [build]: !current[build] }))}
          >{detailBuilds[build] ? "Icon view" : "Detail view"}</button>
          {!detailBuilds[build] ? <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {Object.entries(trees || {}).map(([tree, values]) => <MasteryTree tree={tree} values={values} key={tree} />)}
          </div> : <div className="grid gap-3 lg:grid-cols-2">{Object.entries(trees || {}).map(([tree, names]) => <MasteryDetails tree={tree} values={names} key={tree} />)}</div>}
        </article>;
      })}
    </div>
  </DetailCard>;
}
