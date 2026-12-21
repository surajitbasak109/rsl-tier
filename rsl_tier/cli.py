import argparse
import io
import json
import sys
from contextlib import redirect_stdout
from datetime import datetime, timezone

from .config import interactive_config, load_config, prompt_yes_no, save_config
from .gui import generate_gui
from .images import sync_character_images
from .scraper import scrape_champion
from .store import ChampionFileStore, CharacterStore, JobStore, RatingStore, StageStore


def ask_url():
    while True:
        url = input("Champion URL: ").strip()
        if url.startswith("http"):
            return url
        print("Please paste a full https URL.")


def ask_fetch_override(cfg):
    if not prompt_yes_no("Use saved fetch config for this run?", True):
        out = {}
        for k, v in cfg["fetch"].items():
            out[k] = prompt_yes_no(f"Fetch {k} this time?", v)
        return out
    return dict(cfg["fetch"])


def render_progress(label, phase, completed=0, total=1):
    width = 24
    fraction = completed / total if total else 0
    filled = min(width, int(width * fraction))
    bar = "█" * filled + "░" * (width - filled)
    line = f"{label} [{bar}] {completed:.1f}/{total}  {phase}"[:160]
    print(f"\r{line:<160}", end="", flush=True,
          file=sys.__stdout__ or sys.stdout)


def do_scrape(url, cfg, fetch_override=None, progress_label=None,
              progress_current=1, progress_total=1):
    if progress_label is None:
        progress_label = f"Scrape {url.rstrip('/').rsplit('/', 1)[-1]}"
    fetch = fetch_override or dict(cfg["fetch"])
    fetch["_user_agent"] = cfg.get("user_agent", "rsl-tier/0.1")
    fetch["_delay"] = cfg.get("delay_seconds", 1.0)
    phases = {
        "Fetching champion page": 0.1,
        "Loading rendered sections": 0.35,
        "Extracting champion data": 0.6,
    }
    fetch["_progress"] = lambda phase: render_progress(
        progress_label, phase,
        progress_current - 1 + phases.get(phase, 0.1), progress_total
    )
    with redirect_stdout(io.StringIO()):
        result = scrape_champion(url, fetch)
    char = result["character"]
    if progress_label:
        render_progress(progress_label, "Saving records", progress_current - 1 + 0.85,
                        progress_total)
    # Old Tip parsing could capture page navigation text. Clear it on refresh.
    char["tip"] = None
    chars = CharacterStore()
    stages = StageStore()
    ratings = RatingStore()
    # Keep disabled fields, but don't let an enabled fetch silently retain stale
    # data when the page no longer contains that section.
    fetch_fields = {
        "basic": ("faction", "affinity", "image_url"),
        "summary": ("summary",),
        "arena_roles": ("arena_roles",),
        "live_arena": ("live_arena",),
        "skills": ("skills", "skills_text"),
        "aura": ("aura",),
        "gear": ("gear",),
        "masteries": ("masteries",),
        "blessings": ("blessings",),
        "relics": ("relics",),
    }
    old = chars.get_by_id(char["id"])
    if old:
        for fetch_key, fields in fetch_fields.items():
            for field in fields:
                if not fetch.get(fetch_key):
                    if field in old:
                        char[field] = old[field]
                elif field not in char and field in old:
                    char[field] = None
    chars.upsert(char)
    for s in result["stages"]:
        stages.upsert(s)
    for r in result["ratings"]:
        ratings.upsert(r)
    ChampionFileStore().upsert(
        char,
        result["ratings"],
        result["stages"],
        fetch_ratings=fetch.get("ratings", False),
    )
    if progress_label:
        render_progress(progress_label, "Complete", progress_current, progress_total)
        print()
    else:
        print(
            f"Saved: {char.get('name')} | overall rating: {char.get('overall_rating', 'not found')} | "
            f"fetch: {result.get('fetch_method', 'unknown')} | "
            f"stages: {len(result['stages'])} | ratings: {len(result['ratings'])} | ids: {result['ids']}")
    return result


def do_add_job():
    cfg = load_config()
    url = ask_url()
    fetch = ask_fetch_override(cfg)
    jobs = JobStore()
    job = {"id": url, "url": url, "fetch": fetch, "created_at": datetime.now(
        timezone.utc).isoformat(), "last_run": None, "status": "pending"}
    jobs.upsert(job)
    print(f"Added scrape job for {url}")


def do_run_jobs():
    cfg = load_config()
    jobs = JobStore()
    all_jobs = jobs.load()
    if not all_jobs:
        print("No scrape jobs. Use add first.")
        return
    for job in all_jobs:
        try:
            do_scrape(job["url"], cfg, job.get("fetch"))
            job["status"] = "done"
            job["last_run"] = datetime.now(timezone.utc).isoformat()
        except Exception as e:
            job["status"] = f"error: {e}"
        jobs.upsert(job)


def do_sync():
    """Re-scrape every saved character from its stored source URL."""
    cfg = load_config()
    characters = CharacterStore().load()
    if not characters:
        print("No champions saved to sync.")
        return

    synced = 0
    failed = 0
    total = len(characters)
    for index, character in enumerate(characters, 1):
        url = character.get("source_url")
        name = character.get("name") or character.get("id") or "Unknown champion"
        if not url:
            failed += 1
            render_progress("Sync", "No source URL", index, total)
            print()
            continue
        try:
            label = f"Sync {index}/{total} {name}"
            # Keep scraper warnings and details from breaking the progress display.
            with redirect_stdout(io.StringIO()):
                do_scrape(url, cfg, progress_label=label,
                          progress_current=index, progress_total=total)
            synced += 1
        except Exception as error:
            failed += 1
            render_progress(f"Sync {index}/{total} {name}", f"Failed: {error}", index, total)
            print()
        else:
            render_progress(f"Sync {index}/{total} {name}", "Saved", index, total)
            print()
    print(f"Sync complete: {synced} synced, {failed} failed or skipped.")


def do_list():
    characters = CharacterStore().load()
    if not characters:
        print("No champions saved yet.")
        return

    # Summarize each champion with the mean of their stored stage ratings.
    scores_by_character = {}
    for rating in RatingStore().load():
        try:
            score = float(rating["score"])
        except (KeyError, TypeError, ValueError):
            continue
        scores_by_character.setdefault(rating.get("character_id"), []).append(score)

    rows = []
    for character in characters:
        scores = scores_by_character.get(character.get("id"), [])
        average = sum(scores) / len(scores) if scores else None
        try:
            overall_rating = float(character.get("overall_rating"))
        except (TypeError, ValueError):
            overall_rating = None
        rows.append((character, overall_rating if overall_rating is not None else average))
    rows.sort(key=lambda row: (
        row[1] is None,
        -(row[1] or 0),
        (row[0].get("name") or "").casefold(),
    ))

    columns = [
        ("Name", lambda c, score: c.get("name") or c.get("id") or ""),
        ("Rating", lambda c, score: f"{score:.2f}" if score is not None else "N/A"),
        ("Affinity", lambda c, score: c.get("affinity", "")),
        ("Faction", lambda c, score: c.get("faction", "")),
    ]
    widths = [len(title) for title, _ in columns]
    for character, score in rows:
        for index, (_, value) in enumerate(columns):
            widths[index] = max(widths[index], len(str(value(character, score))))

    def print_table(page):
        print(" | ".join(title.ljust(widths[i]) for i, (title, _) in enumerate(columns)))
        print("-+-".join("-" * width for width in widths))
        for character, score in page:
            print(" | ".join(
                str(value(character, score)).ljust(widths[i])
                for i, (_, value) in enumerate(columns)
            ))

    page_size = 10
    for start in range(0, len(rows), page_size):
        page = rows[start:start + page_size]
        print(f"\nChampions {start + 1}-{start + len(page)} of {len(rows)} (sorted by rating)")
        print_table(page)
        if start + page_size < len(rows):
            choice = input("Press Enter or n for next 10, or q to stop: ").strip().casefold()
            if choice == "q":
                break


def do_show(name):
    chars = CharacterStore()
    ratings = RatingStore()
    stages = StageStore()
    c = chars.get_by_id(name) or next(
        (x for x in chars.load() if x.get("name", "").lower() == name.lower()), None)
    if not c:
        print("Not found.")
        return
    print(json.dumps(c, indent=2))
    for r in ratings.load():
        if r.get("character_id") == c["id"]:
            st = stages.get_by_id(r["stage_id"])
            label = st.get("display_name") if st else r["stage_id"]
            print(f"{label}: {r.get('score')}")


def do_gui(output_path=None, open_browser=True):
    output_path, champion_count, opened = generate_gui(
        output_path, open_browser=open_browser
    )
    if champion_count:
        print(f"Generated champion viewer for {champion_count} champions: {output_path}")
    else:
        print(f"No champions are saved. Generated an empty collection view: {output_path}")
    if not open_browser:
        print("Browser not opened.")
    elif not opened:
        print("Could not open a browser automatically; open the HTML file shown above.")


def interactive_menu():
    while True:
        print("\nrsl-tier")
        print("1. Scrape champion now")
        print("2. Sync (Update existing characters)")
        print("3. Open GUI viewer")
        print("4. Add scrape job")
        print("5. Run all scrape jobs")
        print("6. Config what to fetch")
        print("7. List champions")
        print("8. Show champion")
        print("9. Download champion images")
        print("0. Exit")
        choice = input("Choice: ").strip()
        cfg = load_config()
        if choice == "1":
            url = ask_url()
            fetch = ask_fetch_override(cfg)
            do_scrape(url, cfg, fetch)
        elif choice == "2":
            do_sync()
        elif choice == "3":
            do_gui()
        elif choice == "4":
            do_add_job()
        elif choice == "5":
            do_run_jobs()
        elif choice == "6":
            interactive_config()
        elif choice == "7":
            do_list()
        elif choice == "8":
            name = input("Champion id or name: ").strip()
            do_show(name)
        elif choice == "9":
            sync_character_images()
        elif choice == "0":
            break
        else:
            print("Pick 0 to 9.")


def main():
    parser = argparse.ArgumentParser(prog="rsl-tier")
    sub = parser.add_subparsers(dest="cmd")
    p_scrape = sub.add_parser("scrape")
    p_scrape.add_argument("url", nargs="?", default=None)
    p_scrape.add_argument("--interactive", action="store_true")
    sub.add_parser("add")
    sub.add_parser("run")
    sub.add_parser("sync")
    sub.add_parser("images", help="Download local champion portraits from HellHades")
    sub.add_parser("config")
    sub.add_parser("list")
    p_show = sub.add_parser("show")
    p_show.add_argument("name")
    p_gui = sub.add_parser("gui", help="Generate and open the local champion viewer")
    p_gui.add_argument("--output", help="HTML output path (default: config directory)")
    p_gui.add_argument("--no-open", action="store_true", help="Generate the HTML without opening a browser")
    args = parser.parse_args()
    if args.cmd == "gui":
        do_gui(args.output, open_browser=not args.no_open)
        return

    cfg = load_config()
    if args.cmd is None:
        interactive_menu()
    elif args.cmd == "scrape":
        url = args.url or ask_url()
        fetch = ask_fetch_override(
            cfg) if args.interactive else dict(cfg["fetch"])
        do_scrape(url, cfg, fetch)
    elif args.cmd == "add":
        do_add_job()
    elif args.cmd == "run":
        do_run_jobs()
    elif args.cmd == "sync":
        do_sync()
    elif args.cmd == "images":
        sync_character_images()
    elif args.cmd == "config":
        interactive_config()
    elif args.cmd == "list":
        do_list()
    elif args.cmd == "show":
        do_show(args.name)


if __name__ == "__main__":
    main()
