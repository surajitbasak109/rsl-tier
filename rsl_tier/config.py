import json
from pathlib import Path

DEFAULT_DIR = Path.home() / ".config" / "rsl-tier"
CONFIG_PATH = DEFAULT_DIR / "config.json"

DEFAULT_CONFIG = {
    "fetch": {
        "basic": True,
        "summary": True,
        "ratings": True,
        "arena_roles": True,
        "live_arena": False,
        "skills": True,
        "aura": True,
        "gear": True,
        "masteries": True,
        "blessings": True,
        "relics": False,
    },
    "update_mode": "upsert",
    "delay_seconds": 1.0,
    "user_agent": "rsl-tier/0.1",
}


def load_config():
    DEFAULT_DIR.mkdir(parents=True, exist_ok=True)
    if not CONFIG_PATH.exists():
        save_config(DEFAULT_CONFIG)
        return dict(DEFAULT_CONFIG)
    try:
        data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except Exception:
        return dict(DEFAULT_CONFIG)
    merged = dict(DEFAULT_CONFIG)
    merged.update(data)
    merged["fetch"] = {**DEFAULT_CONFIG["fetch"], **data.get("fetch", {})}
    merged["fetch"].pop("tip", None)
    return merged


def save_config(cfg):
    DEFAULT_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    return cfg


def prompt_yes_no(question, default=True):
    hint = "[Y/n]" if default else "[y/N]"
    ans = input(f"{question} {hint} ").strip().lower()
    if ans == "":
        return default
    return ans in ("y", "yes")


def interactive_config():
    cfg = load_config()
    print("\nWhat should the scraper fetch by default?")
    for key in list(cfg["fetch"].keys()):
        cfg["fetch"][key] = prompt_yes_no(f"Fetch {key}?", cfg["fetch"][key])
    save_config(cfg)
    print(f"Saved to {CONFIG_PATH}")
    return cfg
