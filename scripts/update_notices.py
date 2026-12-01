#!/usr/bin/env python3
"""Update scheduled notice blocks in site files from notices.json."""

from __future__ import annotations

import argparse
import html
import json
import pathlib
import re
from datetime import date, datetime
from zoneinfo import ZoneInfo

START_MARKER = "<!-- scheduled-notices:start -->"
END_MARKER = "<!-- scheduled-notices:end -->"
MARKER_PATTERN = re.compile(
    rf"{re.escape(START_MARKER)}.*?{re.escape(END_MARKER)}",
    re.DOTALL,
)
ASIDE_STYLE = (
    "background-color: #fff8e6; border-left: 4px solid #d97706; "
    "color: #1f2937; padding: 0.9rem 1.1rem; margin: 0 0 1.5rem 0; "
    "border-radius: 4px;"
)


def render_notices(notices: list[dict], today: date) -> str:
    blocks: list[str] = []
    for item in notices:
        start = date.fromisoformat(item["start"])
        end = date.fromisoformat(item["end"])
        if start <= today <= end:
            label = html.escape(item.get("label", "Notice"))
            message = html.escape(item["message"])
            blocks.append(
                f'<aside role="status" style="{ASIDE_STYLE}">\n'
                f"  <strong>{label}:</strong> {message}\n"
                f"</aside>"
            )
    if blocks:
        return f"{START_MARKER}\n" + "\n".join(blocks) + f"\n{END_MARKER}"
    return f"{START_MARKER}\n{END_MARKER}"


def update_file(path: pathlib.Path, replacement: str) -> bool:
    original = path.read_text(encoding="utf-8")
    if not MARKER_PATTERN.search(original):
        raise ValueError(f"Missing {START_MARKER} ... {END_MARKER} markers in {path}")
    updated = MARKER_PATTERN.sub(replacement, original, count=1)
    if updated != original:
        path.write_text(updated, encoding="utf-8")
        return True
    return False


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--notices",
        type=pathlib.Path,
        default=pathlib.Path("ls7/notices.json"),
        help="Path to notices JSON file",
    )
    parser.add_argument(
        "--date",
        help="Override current date (YYYY-MM-DD) for testing",
    )
    parser.add_argument(
        "targets",
        nargs="+",
        type=pathlib.Path,
        help="Files to update (e.g. ls7/index.Rmd ls7/index.html)",
    )
    args = parser.parse_args()

    today = (
        date.fromisoformat(args.date)
        if args.date
        else datetime.now(ZoneInfo("Europe/London")).date()
    )
    notices = json.loads(args.notices.read_text(encoding="utf-8"))
    rendered = render_notices(notices, today)

    changed = []
    for target in args.targets:
        if target.exists() and update_file(target, rendered):
            changed.append(str(target))

    if changed:
        print(f"Updated notices for {today.isoformat()}: {', '.join(changed)}")
    else:
        print(f"No notice changes needed for {today.isoformat()}.")


if __name__ == "__main__":
    main()
