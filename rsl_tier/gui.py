"""Generate a small standalone HTML preview for the champion viewer."""

import json
import math
import tempfile
import webbrowser
from pathlib import Path

from .store import CONFIG_DIR, CharacterStore, RatingStore, StageStore


DEFAULT_GUI_PATH = CONFIG_DIR / "tier-list.html"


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
      --panel-light: #23252a;
      --line: #35373d;
    }
    * { box-sizing: border-box; }
    body { margin: 0; min-height: 100vh; padding: 34px 24px 56px; }
    main { width: min(1440px, 100%); margin: 0 auto; }
    .topbar { display: flex; justify-content: space-between; align-items: center; gap: 20px; margin-bottom: 42px; }
    .brand { color: var(--gold); font-size: .78rem; font-weight: 800; letter-spacing: .18em; text-transform: uppercase; }
    .local-tag { color: var(--muted); font-size: .82rem; }
    .hero { display: flex; justify-content: space-between; align-items: end; gap: 24px; margin-bottom: 28px; }
    .eyebrow { color: var(--gold); font-size: .75rem; letter-spacing: .18em; text-transform: uppercase; }
    h1 { margin: 9px 0 8px; font-size: clamp(2rem, 5vw, 3.4rem); letter-spacing: -.04em; }
    .hero p, .summary { color: var(--muted); line-height: 1.65; }
    .hero p { max-width: 650px; margin: 0; }
    .collection-count { color: var(--muted); white-space: nowrap; font-size: .9rem; }
    .toolbar { display: grid; grid-template-columns: minmax(220px, 1.8fr) repeat(3, minmax(145px, 1fr)); gap: 10px; margin: 26px 0 20px; }
    .control { width: 100%; min-height: 46px; padding: 0 13px; border: 1px solid var(--line); border-radius: 10px; background: var(--panel); color: #f3f0e8; font: inherit; }
    .control::placeholder { color: #85858a; }
    .workspace { display: grid; grid-template-columns: minmax(0, 1.35fr) minmax(320px, .85fr); align-items: start; gap: 18px; }
    .workspace:not(.detail-open) { grid-template-columns: 1fr; }
    .champion-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(225px, 1fr)); gap: 14px; }
    .champion-card, .details { background: var(--panel); border: 1px solid var(--line); border-radius: 15px; }
    .champion-card { position: relative; min-height: 212px; padding: 16px; overflow: hidden; transition: border-color .16s ease, transform .16s ease, background .16s ease; }
    .champion-card:hover { transform: translateY(-2px); border-color: #74603a; background: var(--panel-light); }
    .card-open { position: absolute; z-index: 1; inset: 0; width: 100%; height: 100%; border: 0; border-radius: inherit; background: transparent; cursor: pointer; }
    .card-open:focus-visible { outline: 2px solid var(--gold); outline-offset: -4px; }
    .champion-card::before { position: absolute; inset: 0 0 auto; height: 3px; background: linear-gradient(90deg, var(--gold), transparent 85%); content: ""; }
    .card-head { display: flex; align-items: center; gap: 12px; }
    .portrait-placeholder { display: grid; width: 54px; height: 54px; flex: 0 0 54px; place-items: center; border: 1px solid #675638; border-radius: 13px; background: linear-gradient(145deg, #373026, #1e1d1c); color: var(--gold); font-weight: 800; }
    .portrait-image { width: 100%; height: 100%; border-radius: inherit; object-fit: cover; }
    .champion-name { margin: 0; font-size: 1.12rem; }
    .champion-rating { margin-top: 5px; color: var(--gold); font-size: .9rem; font-weight: 750; }
    .badges { display: flex; flex-wrap: wrap; gap: 7px; margin: 15px 0 11px; }
    .badge { border: 1px solid #45464b; border-radius: 999px; color: #dedbd3; padding: 5px 9px; font-size: .76rem; }
    .badge.affinity { border-color: #7e673d; color: #f0d79e; }
    .summary { display: -webkit-box; margin: 0; overflow: hidden; font-size: .88rem; -webkit-box-orient: vertical; -webkit-line-clamp: 3; }
    .details { position: sticky; top: 20px; padding: 21px; }
    .details[hidden] { display: none; }
    .detail-close { position: absolute; top: 13px; right: 13px; width: 34px; height: 34px; border: 1px solid var(--line); border-radius: 9px; background: var(--panel-light); color: #f3f0e8; font: inherit; font-size: 1.1rem; cursor: pointer; }
    .detail-close:hover { border-color: var(--gold); color: var(--gold); }
    .detail-kicker { margin-bottom: 7px; color: var(--gold); font-size: .72rem; font-weight: 750; letter-spacing: .14em; text-transform: uppercase; }
    .detail-title { margin: 0; font-size: 1.55rem; }
    .detail-summary { color: var(--muted); line-height: 1.65; }
    .detail-section { margin-top: 21px; }
    .detail-section h3 { margin: 0 0 9px; color: #e8d4a6; font-size: .88rem; letter-spacing: .04em; }
    .rating-group { margin-top: 12px; }
    .rating-group-title { margin: 0 0 5px; color: var(--muted); font-size: .75rem; text-transform: uppercase; letter-spacing: .08em; }
    .ratings { display: grid; gap: 4px; list-style: none; padding: 0; margin: 0; }
    .ratings li { display: flex; justify-content: space-between; gap: 16px; border-bottom: 1px solid #303136; padding: 7px 0; font-size: .88rem; }
    .score { color: var(--gold); font-variant-numeric: tabular-nums; white-space: nowrap; }
    .build-note { color: #d8d5ce; font-size: .88rem; line-height: 1.55; }
    .empty-state { grid-column: 1 / -1; padding: 34px; border: 1px dashed var(--line); border-radius: 15px; color: var(--muted); text-align: center; }
    :focus-visible { outline: 2px solid var(--gold); outline-offset: 3px; }
    @media (max-width: 980px) { .workspace { grid-template-columns: 1fr; } .details { position: static; } }
    @media (max-width: 700px) { body { padding: 23px 14px 40px; } .hero { align-items: start; flex-direction: column; gap: 12px; } .toolbar { grid-template-columns: 1fr 1fr; } .toolbar .search { grid-column: 1 / -1; } .topbar { margin-bottom: 30px; } }
    @media (max-width: 420px) { .toolbar { grid-template-columns: 1fr; } .toolbar .search { grid-column: auto; } .champion-grid { grid-template-columns: 1fr; } }
  </style>
</head>
<body>
  <main>
    <nav class="topbar" aria-label="Viewer header">
      <div class="brand">RSL · Tier Room</div>
      <div class="local-tag">Personal champion collection</div>
    </nav>
    <header class="hero">
      <div>
        <div class="eyebrow">Champion archive · preview</div>
        <h1>Raid Shadow Legends</h1>
        <p>Find the right champion for every fight. Browse ratings, strengths, and build notes from your local collection.</p>
      </div>
      <div id="collection-count" class="collection-count" aria-live="polite"></div>
    </header>
    <section class="toolbar" aria-label="Champion search and filters">
      <input id="champion-search" class="control search" type="search" aria-label="Search champions by name" placeholder="Search champions…">
      <select id="faction-filter" class="control" aria-label="Filter by faction"><option value="">All factions</option></select>
      <select id="affinity-filter" class="control" aria-label="Filter by affinity"><option value="">All affinities</option></select>
      <select id="sort-order" class="control" aria-label="Sort champions">
        <option value="rating">Highest rating</option>
        <option value="rating-count">Most content ratings</option>
        <option value="name">Name A–Z</option>
      </select>
    </section>
    <div class="workspace">
      <section id="champion-list" class="champion-grid" aria-label="Champion collection"></section>
      <aside id="champion-details" class="details" aria-label="Champion details" hidden>
        <button id="close-details" class="detail-close" type="button" aria-label="Close champion details">×</button>
        <div id="detail-content"></div>
      </aside>
    </div>
  </main>
  <script id="champion-data" type="application/json">__CHAMPION_JSON__</script>
  <script>
    const champions = JSON.parse(document.getElementById("champion-data").textContent);
    const list = document.getElementById("champion-list");
    const workspace = document.querySelector(".workspace");
    const detailPanel = document.getElementById("champion-details");
    const detailContent = document.getElementById("detail-content");
    const closeButton = document.getElementById("close-details");
    const searchInput = document.getElementById("champion-search");
    const factionFilter = document.getElementById("faction-filter");
    const affinityFilter = document.getElementById("affinity-filter");
    const sortOrder = document.getElementById("sort-order");
    let selectedKey = null;
    let selectedCardButton = null;

    function makeElement(tag, className, text) {
      const element = document.createElement(tag);
      if (className) element.className = className;
      if (text != null) element.textContent = text;
      return element;
    }

    function championKey(champion, index) {
      return String(champion.id || champion.name || `champion-${index}`);
    }

    function championInitials(name) {
      return (name || "?").split(/\\s+/).slice(0, 2).map((part) => part[0]).join("").toUpperCase();
    }

    function ratingValue(champion) {
      const overall = Number(champion.overall_rating);
      if (champion.overall_rating != null && Number.isFinite(overall)) return overall;
      const scores = (champion.ratings || []).map((item) => Number(item.score)).filter(Number.isFinite);
      return scores.length ? scores.reduce((total, score) => total + score, 0) / scores.length : null;
    }

    function formatScore(score) {
      const number = Number(score);
      if (!Number.isFinite(number)) return "N/A";
      return Number.isInteger(number) ? String(number) : number.toFixed(1);
    }

    function addOptions(select, values) {
      for (const value of values) {
        const option = makeElement("option", "", value);
        option.value = value;
        select.append(option);
      }
    }

    function uniqueValues(field) {
      return [...new Set(champions.map((champion) => champion[field]).filter(Boolean))]
        .sort((a, b) => a.localeCompare(b));
    }

    addOptions(factionFilter, uniqueValues("faction"));
    addOptions(affinityFilter, uniqueValues("affinity"));

    function visibleChampions() {
      const query = searchInput.value.trim().toLocaleLowerCase();
      const faction = factionFilter.value;
      const affinity = affinityFilter.value;
      const matches = champions.filter((champion) => {
        const name = (champion.name || "").toLocaleLowerCase();
        return (!query || name.includes(query))
          && (!faction || champion.faction === faction)
          && (!affinity || champion.affinity === affinity);
      });

      matches.sort((a, b) => {
        if (sortOrder.value === "name") {
          return (a.name || "").localeCompare(b.name || "");
        }
        if (sortOrder.value === "rating-count") {
          return (b.ratings || []).length - (a.ratings || []).length
            || (a.name || "").localeCompare(b.name || "");
        }
        const aRating = ratingValue(a);
        const bRating = ratingValue(b);
        if (aRating == null && bRating != null) return 1;
        if (bRating == null && aRating != null) return -1;
        return (bRating || 0) - (aRating || 0) || (a.name || "").localeCompare(b.name || "");
      });
      return matches;
    }

    function renderCard(champion, index) {
      const key = championKey(champion, index);
      const card = makeElement("article", "champion-card");
      const head = makeElement("div", "card-head");
      const portrait = makeElement("div", "portrait-placeholder");
      const portraitUrl = typeof champion.image_url === "string" ? champion.image_url.trim() : "";
      const portraitProtocol = portraitUrl.toLocaleLowerCase();
      if (portraitProtocol.startsWith("https://") || portraitProtocol.startsWith("http://")) {
        const image = document.createElement("img");
        image.className = "portrait-image";
        image.src = portraitUrl;
        image.alt = `${champion.name || "Champion"} portrait`;
        image.loading = "lazy";
        image.addEventListener("error", () => {
          portrait.replaceChildren(makeElement("span", "", championInitials(champion.name)));
        }, {once: true});
        portrait.append(image);
      } else {
        portrait.textContent = championInitials(champion.name);
      }
      const titleBlock = document.createElement("div");
      titleBlock.append(
        makeElement("h2", "champion-name", champion.name || "Unknown champion"),
        makeElement("div", "champion-rating", ratingValue(champion) == null ? "Rating N/A" : `★ ${formatScore(ratingValue(champion))} / 5`)
      );
      head.append(portrait, titleBlock);

      const badges = makeElement("div", "badges");
      for (const label of [champion.faction, champion.affinity]) {
        if (label) {
          const badgeClass = label === champion.affinity ? "badge affinity" : "badge";
          const badge = makeElement("span", badgeClass, label);
          badges.append(badge);
        }
      }
      card.append(head, badges, makeElement("p", "summary", champion.summary || "No summary saved yet."));
      const openButton = makeElement("button", "card-open");
      openButton.type = "button";
      openButton.dataset.championKey = key;
      openButton.setAttribute("aria-label", `View details for ${champion.name || "Unknown champion"}`);
      openButton.addEventListener("click", () => openDetails(champion, key, openButton));
      card.append(openButton);
      return {card, button: openButton};
    }

    function appendDetailSection(title, lines) {
      if (!lines.length) return;
      const section = makeElement("section", "detail-section");
      section.append(makeElement("h3", "", title));
      for (const line of lines) section.append(makeElement("p", "build-note", line));
      detailContent.append(section);
    }

    function renderDetails(champion) {
      detailContent.replaceChildren();
      detailContent.append(
        makeElement("div", "detail-kicker", "Champion details"),
        makeElement("h2", "detail-title", champion.name || "Unknown champion"),
        makeElement("p", "detail-summary", champion.summary || "No summary saved yet.")
      );
      const badges = makeElement("div", "badges");
      for (const label of [champion.faction, champion.affinity]) {
        if (label) badges.append(makeElement("span", "badge", label));
      }
      if (ratingValue(champion) != null) {
        badges.append(makeElement("span", "badge affinity", `★ ${formatScore(ratingValue(champion))} / 5`));
      }
      detailContent.append(badges);

      const ratingsSection = makeElement("section", "detail-section");
      ratingsSection.append(makeElement("h3", "", "Content ratings"));
      const groups = new Map();
      for (const item of (champion.ratings || [])) {
        const group = item.group || "Other";
        if (!groups.has(group)) groups.set(group, []);
        groups.get(group).push(item);
      }
      if (!groups.size) {
        ratingsSection.append(makeElement("p", "build-note", "No content ratings saved yet."));
      }
      for (const [group, items] of groups) {
        const groupBlock = makeElement("div", "rating-group");
        groupBlock.append(makeElement("h4", "rating-group-title", group));
        const rows = makeElement("ul", "ratings");
        for (const item of items) {
          const row = makeElement("li", "");
          row.append(
            makeElement("span", "", item.display_name || item.stage_name || item.stage_id || "Unknown stage"),
            makeElement("span", "score", item.score == null ? "N/A" : `${formatScore(item.score)} / 5`)
          );
          rows.append(row);
        }
        groupBlock.append(rows);
        ratingsSection.append(groupBlock);
      }
      detailContent.append(ratingsSection);

      appendDetailSection("Aura", champion.aura ? [champion.aura] : []);
      const skills = Array.isArray(champion.skills) ? champion.skills.map((skill) => {
        if (typeof skill === "string") return skill;
        return [
          `${skill.name}: ${skill.description}`,
          skill.cooldown,
          skill.effects?.length ? `Effects: ${skill.effects.join(", ")}` : "",
          skill.books?.length ? `Books: ${skill.books.join("; ")}` : "",
          skill.multipliers?.join("; ") || ""
        ].filter(Boolean).join(" · ");
      }) : (Array.isArray(champion.skills_text) ? champion.skills_text : []);
      appendDetailSection("Skills", skills);
      if (champion.arena_roles && champion.arena_roles.length) {
        appendDetailSection("Arena roles", champion.arena_roles.map((role) => `${role.name} (${role.score}/5)`));
      }
      if (champion.live_arena) {
        const arenaLines = Object.entries(champion.live_arena).map(([key, value]) => {
          const label = key.replace(/_percent$/, "").replaceAll("_", " ");
          return `${label}: ${value}${key.endsWith("_percent") ? "%" : ""}`;
        });
        appendDetailSection("Live Arena", arenaLines);
      }
      if (champion.masteries) {
        const masteryLines = [];
        for (const [setup, trees] of Object.entries(champion.masteries)) {
          for (const [tree, names] of Object.entries(trees)) {
            masteryLines.push(`${setup} · ${tree}: ${Array.isArray(names) ? names.join(", ") : names}`);
          }
        }
        appendDetailSection("Masteries", masteryLines);
      }
      if (champion.blessings && champion.blessings.length) {
        appendDetailSection("Blessings", champion.blessings.map((item) => [item.rank, item.name].filter(Boolean).join(" · ")));
      }
      if (champion.relics && champion.relics.length) {
        appendDetailSection("Relics", champion.relics.map((item) => {
          const gemstones = Array.isArray(item.gemstones) && item.gemstones.length ? ` — ${item.gemstones.join(", ")}` : "";
          return `${item.name || "Relic"}${gemstones}`;
        }));
      }
      if (champion.gear) {
        appendDetailSection("Gear", Object.entries(champion.gear).map(([key, value]) => `${key.replaceAll("_", " ")}: ${value}`));
      }
    }

    function openDetails(champion, key, card) {
      selectedKey = key;
      selectedCardButton = card;
      renderDetails(champion);
      detailPanel.hidden = false;
      workspace.classList.add("detail-open");
      closeButton.focus();
    }

    function closeDetails(restoreFocus = true) {
      if (detailPanel.hidden) return;
      detailPanel.hidden = true;
      workspace.classList.remove("detail-open");
      selectedKey = null;
      const previousCard = selectedCardButton;
      selectedCardButton = null;
      if (restoreFocus && previousCard && previousCard.isConnected && !previousCard.hidden) {
        previousCard.focus();
      }
    }

    function renderCards() {
      const matches = visibleChampions();
      const cardsByKey = new Map();
      list.replaceChildren();
      for (const champion of matches) {
        const originalIndex = champions.indexOf(champion);
        const key = championKey(champion, originalIndex);
        const rendered = renderCard(champion, originalIndex);
        cardsByKey.set(key, rendered.button);
        list.append(rendered.card);
      }
      if (!matches.length) {
        const emptyText = champions.length
          ? "No champions match these search and filter settings."
          : "No champions saved yet. Scrape a champion to build your collection.";
        list.append(makeElement("div", "empty-state", emptyText));
      }
      document.getElementById("collection-count").textContent = matches.length === champions.length
        ? `${matches.length} champion${matches.length === 1 ? "" : "s"}`
        : `${matches.length} of ${champions.length} champions`;

      if (selectedKey !== null) {
        selectedCardButton = cardsByKey.get(selectedKey) || null;
        if (!selectedCardButton) {
          closeDetails(false);
          searchInput.focus();
        }
      }
    }

    searchInput.addEventListener("input", renderCards);
    factionFilter.addEventListener("change", renderCards);
    affinityFilter.addEventListener("change", renderCards);
    sortOrder.addEventListener("change", renderCards);
    closeButton.addEventListener("click", () => closeDetails());
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape") closeDetails();
    });
    renderCards();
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
        "aura": "Increases Ally ACC in Dungeons by 80",
        "arena_roles": [{"name": "Speed Manipulator", "score": 3}],
        "masteries": {"pve-1": {"offense": ["Deadly Precision"]}},
        "blessings": [{"rank": "1-5* Awakened", "name": "Soul Reap"}],
        "relics": [{"name": "Malefic Talon"}],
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


def generate_gui(output_path=None, open_browser=True):
    """Generate the viewer from saved champions and optionally open it."""
    champions = load_champion_data()
    path = Path(output_path).expanduser() if output_path else DEFAULT_GUI_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_html(champions), encoding="utf-8")
    opened = webbrowser.open(path.resolve().as_uri()) if open_browser else False
    return path, len(champions), opened


def load_champion_data():
    """Load champions and join their saved ratings and stage display names."""
    characters = CharacterStore().load()
    if not characters:
        return []

    stages_by_id = {
        stage.get("id"): stage
        for stage in StageStore().load()
        if stage.get("id")
    }
    ratings_by_character = {}
    for rating in RatingStore().load():
        character_id = rating.get("character_id")
        if not character_id:
            continue
        stage = stages_by_id.get(rating.get("stage_id"), {})
        item = dict(rating)
        item["display_name"] = stage.get("display_name") or ": ".join(
            part for part in (item.get("group"), item.get("stage_name")) if part
        )
        ratings_by_character.setdefault(character_id, []).append(item)

    champions = []
    for character in characters:
        champion = dict(character)
        champion["ratings"] = ratings_by_character.get(champion.get("id"), [])
        champions.append(champion)

    def rating_sort_key(champion):
        try:
            overall = float(champion.get("overall_rating"))
            if not math.isfinite(overall):
                overall = None
        except (TypeError, ValueError):
            overall = None
        scores = []
        for rating in champion["ratings"]:
            try:
                score = float(rating.get("score"))
                if math.isfinite(score):
                    scores.append(score)
            except (TypeError, ValueError):
                continue
        score = overall if overall is not None else (
            sum(scores) / len(scores) if scores else None
        )
        return (score is None, -(score or 0), (champion.get("name") or "").casefold())

    champions.sort(key=rating_sort_key)
    return champions


if __name__ == "__main__":
    champions = load_champion_data() or SAMPLE_CHAMPIONS
    preview_path = open_preview(champions)
    print(f"Opened champion preview: {preview_path}")
