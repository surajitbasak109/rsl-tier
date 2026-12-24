import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArenaCard } from '../components/ArenaCard.jsx';
import { BlessingsCard } from '../components/BlessingsCard.jsx';
import { ChampionHero } from '../components/ChampionHero.jsx';
import { GearCard } from '../components/GearCard.jsx';
import { MasteriesCard } from '../components/MasteriesCard.jsx';
import { OverviewCard } from '../components/OverviewCard.jsx';
import { RatingsCard } from '../components/RatingsCard.jsx';
import { RelicsCard } from '../components/RelicsCard.jsx';
import { SkillsCard } from '../components/SkillsCard.jsx';
import { TextCard } from '../components/TextCard.jsx';
import { NotFoundPage } from './NotFoundPage.jsx';

export function ChampionPage({ champions }) {
  const { slug } = useParams();
  const [showOverview] = useState(false);
  const champion = champions.find((item) => item.id === slug);
  if (!champion)
    return (
      <NotFoundPage
        title="Champion not found"
        message="That champion is not in this collection."
      />
    );

  return (
    <div className="pb-[22px]">
      <Link className="my-7 inline-block text-[.84rem] text-gold no-underline hover:underline" to="/">
        ← All champions
      </Link>
      <ChampionHero champion={champion} />
      <div className="mt-4 grid grid-cols-2 items-start gap-3 max-[720px]:grid-cols-1">
        <section className="grid min-w-0 gap-3">
          <OverviewCard summary={champion.summary} showOverview={showOverview} />
          <BlessingsCard blessings={champion.blessings || []} />
          <GearCard gear={champion.gear} />
          <ArenaCard
            roles={champion.arena_roles || []}
            liveArena={champion.live_arena}
          />
        </section>
        <section className="col-start-2 grid min-w-0 gap-3 max-[720px]:col-auto">
          <TextCard title="Aura" text={champion.aura} />
          <SkillsCard skills={champion.skills || champion.skills_text || []} />
        </section>
        <RatingsCard ratings={champion.ratings || []} />
        <MasteriesCard masteries={champion.masteries} />
        <RelicsCard relics={champion.relics || []} />
      </div>
    </div>
  );
}
