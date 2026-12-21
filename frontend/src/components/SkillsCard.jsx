import { DetailCard } from "./DetailCard.jsx";

export function SkillsCard({ skills = [] }) {
  if (!skills.length) return null;
  return <DetailCard title="Skills" eyebrow={`${skills.length} abilities`} className="skills-card"><ol className="skills-list">{skills.map((skill, index) => {
    if (typeof skill === "string") return <li key={`${index}-${skill}`}>{skill}</li>;
    return <li key={`${index}-${skill.name}`}><h3>{skill.name}</h3>{skill.cooldown && <small>{skill.cooldown}</small>}<p>{skill.description}</p>{skill.effects?.length > 0 && <p className="skill-effects">Effects: {skill.effects.join(", ")}</p>}{skill.books?.length > 0 && <details><summary>Skill books</summary><ul>{skill.books.map((book) => <li key={book}>{book}</li>)}</ul></details>}{skill.multipliers?.length > 0 && <small>{skill.multipliers.join(" · ")}</small>}</li>;
  })}</ol></DetailCard>;
}
