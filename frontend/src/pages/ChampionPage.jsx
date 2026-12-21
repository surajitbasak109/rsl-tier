import { Link, useParams } from "react-router-dom";
import { ArenaCard } from "../components/ArenaCard.jsx";
import { BlessingsCard } from "../components/BlessingsCard.jsx";
import { ChampionHero } from "../components/ChampionHero.jsx";
import { GearCard } from "../components/GearCard.jsx";
import { MasteriesCard } from "../components/MasteriesCard.jsx";
import { RatingsCard } from "../components/RatingsCard.jsx";
import { RelicsCard } from "../components/RelicsCard.jsx";
import { SkillsCard } from "../components/SkillsCard.jsx";
import { TextCard } from "../components/TextCard.jsx";
import { NotFoundPage } from "./NotFoundPage.jsx";

export function ChampionPage({ champions }) {
  const { slug } = useParams();
  const champion = champions.find((item) => item.id === slug);
  if (!champion) return <NotFoundPage title="Champion not found" message="That champion is not in this collection." />;

  return <div className="champion-page">
    <Link className="back-link" to="/">← All champions</Link>
    <ChampionHero champion={champion} />
    <div className="detail-grid">
      <TextCard title="Overview" text={champion.summary} className="overview-card" />
      <TextCard title="Aura" text={champion.aura} className="aura-card" />
      <SkillsCard skills={champion.skills || champion.skills_text || []} />
      <GearCard gear={champion.gear} />
      <RatingsCard ratings={champion.ratings || []} />
      <ArenaCard roles={champion.arena_roles || []} liveArena={champion.live_arena} />
      <MasteriesCard masteries={champion.masteries} />
      <BlessingsCard blessings={champion.blessings || []} />
      <RelicsCard relics={champion.relics || []} />
    </div>
  </div>;
}
