"""Track daily Clan Boss shard drops in a JSON file."""

from __future__ import annotations

import json
import csv
import html
import io
from datetime import date, datetime
from pathlib import Path
from typing import Any

DATA_FILE = Path.home() / ".shard-tracker.json"
LEGACY_DATA_FILE = Path.home() / ".shard-trickers.json"
DIFFICULTIES = ("UNM", "NM", "Brutal")
SHARDS = ("Ancient", "Void", "Sacred")


def empty_counts() -> dict[str, dict[str, int]]:
    return {
        difficulty: {shard: 0 for shard in SHARDS}
        for difficulty in DIFFICULTIES
    }


def load_data() -> dict[str, Any]:
    source_file = DATA_FILE if DATA_FILE.exists() else LEGACY_DATA_FILE
    if not source_file.exists():
        return {}

    try:
        data = json.loads(source_file.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data
        raise ValueError("top level must be an object")
    except (json.JSONDecodeError, OSError, ValueError) as exc:
        raise SystemExit(f"Could not read {source_file}: {exc}\nNo data was changed.") from exc


def save_data(data: dict[str, Any]) -> None:
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    DATA_FILE.write_text(
        json.dumps(data, indent=2) + "\n",
        encoding="utf-8",
    )


def get_counts(data: dict[str, Any], day: str) -> dict[str, dict[str, int]]:
    counts = empty_counts()
    saved = data.get(day, {})

    if not isinstance(saved, dict):
        return counts

    for difficulty in DIFFICULTIES:
        row = saved.get(difficulty, {})
        if isinstance(row, dict):
            for shard in SHARDS:
                value = row.get(shard, 0)
                if (
                    isinstance(value, int)
                    and not isinstance(value, bool)
                    and value >= 0
                ):
                    counts[difficulty][shard] = value

    return counts


def totals(counts: dict[str, dict[str, int]]) -> dict[str, int]:
    return {
        shard: sum(counts[difficulty][shard] for difficulty in DIFFICULTIES)
        for shard in SHARDS
    }


def print_counts(counts: dict[str, dict[str, int]], title: str) -> None:
    print(f"\n{title}")
    print("-" * len(title))
    print(f"{'Difficulty':<10} {'Ancient':>8} {'Void':>8} {'Sacred':>8}")

    for difficulty in DIFFICULTIES:
        row = counts[difficulty]
        print(
            f"{difficulty:<10} {row['Ancient']:>8} "
            f"{row['Void']:>8} {row['Sacred']:>8}"
        )

    total = totals(counts)
    print(
        f"{'TOTAL':<10} {total['Ancient']:>8} "
        f"{total['Void']:>8} {total['Sacred']:>8}"
    )


def summary(data: dict[str, Any]) -> None:
    combined = empty_counts()

    for day in sorted(data):
        counts = get_counts(data, day)
        for difficulty in DIFFICULTIES:
            for shard in SHARDS:
                combined[difficulty][shard] += counts[difficulty][shard]

    print_counts(combined, "All-time summary")


def read_day(prompt: str = "Date (YYYY-MM-DD, blank for today): ") -> str | None:
    raw = input(prompt).strip()

    if not raw:
        return date.today().isoformat()

    try:
        return date.fromisoformat(raw).isoformat()
    except ValueError:
        print("Invalid date. Use YYYY-MM-DD.")
        return None


def entry(data: dict[str, Any]) -> None:
    day = read_day()
    if day is None:
        return

    counts = get_counts(data, day)
    print(f"\nEnter shard drops for {day}. Press Enter to keep the current count.")

    for difficulty in DIFFICULTIES:
        print(f"\n{difficulty}")

        for shard in SHARDS:
            current = counts[difficulty][shard]

            while True:
                raw = input(f"  {shard} [{current}]: ").strip()

                if not raw:
                    break

                try:
                    value = int(raw)
                    if value < 0:
                        raise ValueError
                    counts[difficulty][shard] = value
                    break
                except ValueError:
                    print("  Enter a whole number greater than or equal to 0.")

    data[day] = counts
    save_data(data)
    print(f"Saved to {DATA_FILE}")


def view_date(data: dict[str, Any]) -> None:
    day = read_day()
    if day is None:
        return

    if day not in data:
        print(f"No entries for {day}.")
        return

    print_counts(get_counts(data, day), f"Shard drops for {day}")


def period_summary(
    data: dict[str, Any],
    period,
    label: str,
) -> None:
    combined = empty_counts()

    for day in data:
        try:
            parsed = date.fromisoformat(day)
        except (TypeError, ValueError):
            continue

        if period(parsed):
            counts = get_counts(data, day)
            for difficulty in DIFFICULTIES:
                for shard in SHARDS:
                    combined[difficulty][shard] += counts[difficulty][shard]

    print_counts(combined, label)


def month_by_name(data: dict[str, Any]) -> None:
    raw = input("Month name (e.g. January): ").strip()

    try:
        month = datetime.strptime(raw, "%B").month
    except ValueError:
        try:
            month = datetime.strptime(raw, "%b").month
        except ValueError:
            print("Enter a valid month name, such as January or Jan.")
            return

    year_raw = input(f"Year (blank for {date.today().year}): ").strip()

    if year_raw:
        try:
            year = int(year_raw)
            if year < 1:
                raise ValueError
        except ValueError:
            print("Enter a valid year.")
            return
    else:
        year = date.today().year

    period_summary(
        data,
        lambda day: day.year == year and day.month == month,
        f"Summary for {datetime(year, month, 1):%B %Y}",
    )


def export_rows(data: dict[str, Any]) -> list[list[Any]]:
    rows: list[list[Any]] = [["Date", "Difficulty", *SHARDS]]
    for day in sorted(key for key in data if isinstance(key, str)):
        counts = get_counts(data, day)
        for difficulty in DIFFICULTIES:
            rows.append([day, difficulty, *(counts[difficulty][shard] for shard in SHARDS)])
    return rows


def render_export(data: dict[str, Any], format_name: str) -> str:
    rows = export_rows(data)
    if format_name == "CSV":
        output = io.StringIO(newline="")
        csv.writer(output).writerows(rows)
        return output.getvalue()
    if format_name == "JSON":
        return json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    if format_name == "HTML":
        headers, *body = rows
        thead = "".join(f"<th>{html.escape(str(cell))}</th>" for cell in headers)
        tbody = "\n".join(
            "<tr>" + "".join(f"<td>{html.escape(str(cell))}</td>" for cell in row) + "</tr>"
            for row in body
        )
        return (
            "<!doctype html>\n<html lang=\"en\">\n<head>\n"
            "<meta charset=\"utf-8\">\n<title>Shard tracker</title>\n</head>\n<body>\n"
            f"<table>\n<thead><tr>{thead}</tr></thead>\n<tbody>\n{tbody}\n</tbody>\n"
            "</table>\n</body>\n</html>\n"
        )
    if format_name == "Markdown table":
        headers, *body = rows
        return "| " + " | ".join(map(str, headers)) + " |\n| " + " | ".join(["---"] * len(headers)) + " |\n" + "".join(
            "| " + " | ".join(map(str, row)) + " |\n" for row in body
        )
    raise ValueError(f"Unsupported export format: {format_name}")


def copy_to_clipboard(content: str) -> None:
    try:
        import tkinter
    except ImportError as exc:
        raise RuntimeError(f"Could not access the system clipboard: {exc}") from exc

    try:
        root = tkinter.Tk()
        root.withdraw()
        root.clipboard_clear()
        root.clipboard_append(content)
        root.update()
        root.destroy()
    except (ImportError, tkinter.TclError) as exc:
        raise RuntimeError(f"Could not access the system clipboard: {exc}") from exc


def save_export(data: dict[str, Any]) -> None:
    formats = {
        "1": ("CSV", ".csv"),
        "2": ("HTML", ".html"),
        "3": ("JSON", ".json"),
        "4": ("Markdown table", ".md"),
        "5": ("Copy to clipboard", None),
    }
    print("\nSave format (Enter for CSV):")
    print("1. CSV (default)\n2. HTML\n3. JSON\n4. Markdown table\n5. Copy to clipboard (CSV)")
    choice = input("Choose a format: ").strip() or "1"
    if choice not in formats:
        print("Choose a number from 1 to 5.")
        return

    format_name, extension = formats[choice]
    content = render_export(data, "CSV" if format_name == "Copy to clipboard" else format_name)
    if format_name == "Copy to clipboard":
        try:
            copy_to_clipboard(content)
        except RuntimeError as exc:
            print(exc)
        else:
            print("CSV data copied to the clipboard.")
        return

    default_path = Path.cwd() / f"shard-tracker{extension}"
    raw_path = input(f"Save path [{default_path}]: ").strip()
    output_path = Path(raw_path).expanduser() if raw_path else default_path
    try:
        output_path.write_text(content, encoding="utf-8", newline="")
    except OSError as exc:
        print(f"Could not save export: {exc}")
    else:
        print(f"Saved {format_name} export to {output_path}")


def menu() -> None:
    data = load_data()

    while True:
        print("\nClan Boss Shard Tracker")
        print("1. View Summary")
        print("2. View Details by Date")
        print("3. Entry")
        print("4. Show summary by current month")
        print("5. Show summary by current year")
        print("6. Show summary by month name")
        print("7. Save/export data")
        print("0. Exit")

        choice = input("Choose an option: ").strip()

        if choice == "1":
            summary(data)
        elif choice == "2":
            view_date(data)
        elif choice == "3":
            entry(data)
        elif choice == "4":
            today = date.today()
            period_summary(
                data,
                lambda day: day.year == today.year and day.month == today.month,
                f"Summary for {today:%B %Y}",
            )
        elif choice == "5":
            year = date.today().year
            period_summary(
                data,
                lambda day: day.year == year,
                f"Summary for {year}",
            )
        elif choice == "6":
            month_by_name(data)
        elif choice == "7":
            save_export(data)
        elif choice == "0":
            print("Goodbye!")
            break
        else:
            print("Choose a number from 0 to 7.")


if __name__ == "__main__":
    menu()
