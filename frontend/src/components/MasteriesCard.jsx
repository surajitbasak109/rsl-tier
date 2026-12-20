import { DetailCard } from "./DetailCard.jsx";

export function MasteriesCard({ masteries }) {
  if (!masteries || !Object.keys(masteries).length) return null;
  return <DetailCard title="Masteries" eyebrow={`${Object.keys(masteries).length} saved builds`}>
    <div className="mastery-grid">{Object.entries(masteries).map(([build, trees]) => <article className="mastery-build" key={build}><h3>{build.replaceAll("-", " ")}</h3>{Object.entries(trees || {}).map(([tree, names]) => <div className="mastery-tree" key={tree}><h4>{tree}</h4><p>{Array.isArray(names) ? names.join(" · ") : names}</p></div>)}</article>)}</div>
  </DetailCard>;
}
