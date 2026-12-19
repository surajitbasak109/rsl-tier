"""Generate a small standalone HTML preview for the champion viewer."""

import json
import tempfile
import webbrowser
from pathlib import Path


HTML_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>RSL Tier — Champion Preview</title>
  <style>
    :root {
      color-scheme: dark;
      font-family: Inter, ui-sans-serif, system-ui, sans-serif;
      background: #101113;
      color: #f3f0e8;
      --gold: #d8b46a;
      --muted: #a6a29a;
      --panel: #1b1c20;
    }
    * { box-sizing: border-box; }
    body { margin: 0; min-height: 100vh; padding: 40px 20px; }
    main { width: min(980px, 100%); margin: 0 auto; }
    header { margin-bottom: 28px; }
    .eyebrow { color: var(--gold); font-size: .75rem; letter-spacing: .18em; text-transform: uppercase; }
    h1 { margin: 8px 0; font-size: clamp(2rem, 5vw, 3.4rem); }
    header p, .summary { color: var(--muted); line-height: 1.65; }
    .layout { display: grid; grid-template-columns: minmax(240px, .8fr) minmax(300px, 1.2fr); gap: 18px; }
    .card, .details { background: var(--panel); border: 1px solid #303136; border-radius: 16px; padding: 22px; }
    .card { align-self: start; }
    .name-row { display: flex; justify-content: space-between; gap: 12px; align-items: start; }
    h2 { margin: 0; font-size: 1.5rem; }
    .rating { color: var(--gold); font-weight: 700; white-space: nowrap; }
    .badges { display: flex; flex-wrap: wrap; gap: 8px; margin: 18px 0; }
    .badge { border: 1px solid #45464b; border-radius: 999px; color: #dedbd3; padding: 5px 10px; font-size: .82rem; }
    .details h3 { margin: 0 0 14px; color: var(--gold); }
    .ratings { display: grid; gap: 10px; list-style: none; padding: 0; margin: 0; }
    .ratings li { display: flex; justify-content: space-between; gap: 16px; border-bottom: 1px solid #303136; padding: 8px 0; }
    .score { color: var(--gold); font-variant-numeric: tabular-nums; }
    @media (max-width: 680px) { body { padding: 24px 14px; } .layout { grid-template-columns: 1fr; } }
  </style>
</head>
<body>
  <main>
    <header>
      <div class="eyebrow">Champion archive · preview</div>
      <h1>Raid Shadow Legends</h1>
      <p>A local preview built from champion data. The finished viewer will add search, filters, and sorting.</p>
    </header>
    <section id="champion-list" class="layout" aria-label="Champion preview"></section>
  </main>
  <script id="champion-data" type="application/json">__CHAMPION_JSON__</script>
  <script>
    const champions = JSON.parse(document.getElementById("champion-data").textContent);
    const list = document.getElementById("champion-list");

    for (const champion of champions) {
      const card = document.createElement("article");
      card.className = "card";

      const nameRow = document.createElement("div");
      nameRow.className = "name-row";
      const name = document.createElement("h2");
      name.textContent = champion.name || "Unknown champion";
      const rating = document.createElement("div");
      rating.className = "rating";
      rating.textContent = champion.overall_rating == null
        ? "Rating N/A"
        : `★ ${champion.overall_rating}`;
      nameRow.append(name, rating);

      const badges = document.createElement("div");
      badges.className = "badges";
      for (const label of [champion.faction, champion.affinity]) {
        if (label) {
          const badge = document.createElement("span");
          badge.className = "badge";
          badge.textContent = label;
          badges.append(badge);
        }
      }

      const summary = document.createElement("p");
      summary.className = "summary";
      summary.textContent = champion.summary || "No summary saved yet.";
      card.append(nameRow, badges, summary);

      const details = document.createElement("section");
      details.className = "details";
      const heading = document.createElement("h3");
      heading.textContent = "Content ratings";
      const ratingsList = document.createElement("ul");
      ratingsList.className = "ratings";
      for (const item of (champion.ratings || [])) {
        const row = document.createElement("li");
        const stage = document.createElement("span");
        stage.textContent = item.display_name || `${item.group || ""}: ${item.stage_name || item.stage_id || ""}`;
        const score = document.createElement("span");
        score.className = "score";
        score.textContent = item.score == null ? "N/A" : `${item.score} / 5`;
        row.append(stage, score);
        ratingsList.append(row);
      }
      if (!ratingsList.children.length) {
        const empty = document.createElement("li");
        empty.textContent = "No content ratings saved yet.";
        ratingsList.append(empty);
      }
      details.append(heading, ratingsList);
      list.append(card, details);
    }
  </script>
</body>
</html>
"""


SAMPLE_CHAMPIONS = [
    {
        "name": "Gnut",
        "faction": "Dwarves",
        "affinity": "Spirit",
        "overall_rating": 5,
        "summary": "A boss specialist with powerful defense-scaling damage and turn meter control.",
        "ratings": [
            {"group": "Dungeons", "stage_name": "Fire Knight", "score": 5},
            {"group": "Core Areas", "stage_name": "Hydra", "score": 4},
            {"group": "Grim Forest", "stage_name": "Leshun", "score": 4.5},
        ],
    }
]


def render_html(champions):
    """Return a standalone HTML page containing the supplied champion records."""
    payload = json.dumps(champions, ensure_ascii=False)
    payload = payload.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")
    return HTML_TEMPLATE.replace("__CHAMPION_JSON__", payload)


def open_preview(champions):
    """Write the page to a temporary file, open it, and return its path."""
    html = render_html(champions)
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", suffix=".html", delete=False
    ) as output:
        output.write(html)
        path = Path(output.name)
    webbrowser.open(path.as_uri())
    return path


if __name__ == "__main__":
    preview_path = open_preview(SAMPLE_CHAMPIONS)
    print(f"Opened champion preview: {preview_path}")
