import { Link } from "react-router-dom";

export function NotFoundPage({ title = "Page not found", message = "The page you’re looking for doesn’t exist." }) {
  return <section className="not-found" role="status">
    <div className="not-found-code">404</div>
    <div className="eyebrow">WRONG TURN, SUMMONER</div>
    <h1>{title}</h1>
    <p>{message}</p>
    <Link className="primary-link" to="/">Back to champion collection</Link>
  </section>;
}
