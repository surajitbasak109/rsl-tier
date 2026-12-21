import { DetailCard } from "./DetailCard.jsx";

export function SkillsCard({ skills = [] }) {
  if (!skills.length) return null;
  return <DetailCard title="Skills" eyebrow={`${skills.length} abilities`}><ol className="m-0 list-none p-0 text-[.82rem] leading-[1.55] text-[#d5d3cc]">{skills.map((skill, index) => {
    const legacy = typeof skill === "string";
    const name = legacy ? skill.split(":", 1)[0] : skill.name;
    const description = legacy ? skill.slice(name.length).replace(/^:\s*/, "") : skill.description;
    return <li className="border-b border-[#2a2d2e] py-[7px]" key={`${index}-${name}`}><details><summary className="cursor-pointer font-bold text-gold">{name}</summary><div className="pt-2">{!legacy && skill.cooldown && <small className="text-[.72rem] text-muted">{skill.cooldown}</small>}<p className="my-[5px] text-[#d5d3cc]">{description}</p>{!legacy && skill.effects?.length > 0 && <p className="my-[5px] text-[#d5d3cc]">Effects: {skill.effects.join(", ")}</p>}{!legacy && skill.books?.length > 0 && <><h4 className="mb-1 mt-[10px] text-[.72rem] text-muted">Skill books</h4><ul className="my-[5px] list-disc pl-[18px] text-[#d5d3cc]">{skill.books.map((book) => <li key={book}>{book}</li>)}</ul></>}{!legacy && skill.multipliers?.length > 0 && <small className="text-[.72rem] text-muted">{skill.multipliers.join(" · ")}</small>}</div></details></li>;
  })}</ol></DetailCard>;
}
