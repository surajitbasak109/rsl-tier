import { Link } from "react-router-dom";

export function NotFoundPage({ title = "Page not found", message = "The page you’re looking for doesn’t exist." }) {
  return <section className="flex min-h-[65vh] flex-col items-start justify-center py-[60px]" role="status">
    <div className="font-display text-[clamp(7rem,20vw,13rem)] font-semibold leading-[.8] text-[#332e23]">404</div>
    <div className="mt-6 text-[.68rem] font-bold tracking-[.2em] text-gold">WRONG TURN, SUMMONER</div>
    <h1 className="my-2 font-display text-[clamp(2.5rem,6vw,4rem)] font-semibold">{title}</h1>
    <p className="text-muted">{message}</p>
    <Link className="mt-[17px] inline-block border border-[#81704a] px-4 py-3 text-[.85rem] text-gold no-underline hover:underline" to="/">Back to champion collection</Link>
  </section>;
}
