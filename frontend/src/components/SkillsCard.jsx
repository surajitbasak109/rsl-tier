import { DetailCard } from "./DetailCard.jsx";

export function SkillsCard({ skills = [] }) {
  if (!skills.length) return null;
  return <DetailCard title="Skills" eyebrow={`${skills.length} entries`}><ol className="skills-list">{skills.map((skill, index) => <li key={`${index}-${skill}`}><span>{skill}</span></li>)}</ol></DetailCard>;
}
