import { DetailCard } from "./DetailCard.jsx";

export function OverviewCard({ summary, showOverview = false }) {
  return <div hidden={!showOverview}>
    <DetailCard title="Overview">
      <p className="m-0 leading-[1.7] text-[#d5d3cc]">{summary}</p>
    </DetailCard>
  </div>;
}
