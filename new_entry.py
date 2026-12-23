"""Interactive CLI helper for creating new Runic Reflections entries.

Usage:
    uv run inv new
    uv run python new_entry.py
    uv run inv new --title "My Poem" --clipboard --tag
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime

CATEGORIES = ["Poetry", "Essays", "Short Stories", "Reviews"]
INVALID_FILENAME_CHARS_RE = re.compile(r'[<>:"/\\|?*]')
DEFAULT_AUTHOR = "Mike Russell"
POETRY_DIR = os.path.join("content", "poetry")


def sanitize_filename(title):
    cleaned = INVALID_FILENAME_CHARS_RE.sub("", title).strip().rstrip(".")
    return cleaned or "Untitled"


def read_clipboard():
    """Read raw text from the system clipboard across Windows, macOS, and Linux."""
    commands = []
    if sys.platform == "win32":
        commands.append(
            ["powershell", "-NoProfile", "-Command", "Get-Clipboard -Raw"]
        )
    elif sys.platform == "darwin":
        commands.append(["pbpaste"])
    else:
        if shutil.which("xclip"):
            commands.append(["xclip", "-selection", "clipboard", "-o"])
        if shutil.which("xsel"):
            commands.append(["xsel", "--clipboard", "--output"])

    for cmd in commands:
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
                timeout=5,
            )
            if result.returncode == 0:
                return result.stdout
        except (OSError, subprocess.TimeoutExpired):
            continue
    return ""


def normalize_body(text):
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip("\n")


def format_poem_body(text):
    normalized = normalize_body(text)
    if not normalized:
        return ":::poem\n\n:::"
    if re.search(r"^:::poem[ \t]*$", normalized, re.MULTILINE | re.IGNORECASE):
        return normalized
    return f":::poem\n{normalized}\n:::"


def format_entry(title, category, body, notes="", draft=False, now=None):
    if now is None:
        now = datetime.now()
    date_str = now.strftime("%Y/%m/%d %I:%M%p")

    header_lines = [
        f"Title: {title}",
        f"Date: {date_str}",
        f"Category: {category}",
        f"Author: {DEFAULT_AUTHOR}",
    ]
    if draft:
        header_lines.append("Status: draft")

    if category.lower() == "poetry":
        formatted_body = format_poem_body(body)
    else:
        formatted_body = normalize_body(body)

    content = "\n".join(header_lines) + "\n\n" + formatted_body + "\n"

    notes_clean = normalize_body(notes) if notes else ""
    if notes_clean:
        content += f"\n## Notes\n\n{notes_clean}\n"

    return content


def prompt_title():
    while True:
        title = input("Title: ").strip()
        if title:
            return title
        print("Title cannot be empty.")


def prompt_category():
    print("\nCategory:")
    for idx, cat in enumerate(CATEGORIES, start=1):
        default_marker = " (default)" if idx == 1 else ""
        print(f"  {idx}. {cat}{default_marker}")
    raw = input("Choose [1-4] or type a custom category: ").strip()
    if not raw:
        return CATEGORIES[0]
    if raw.isdigit():
        idx = int(raw)
        if 1 <= idx <= len(CATEGORIES):
            return CATEGORIES[idx - 1]
    return raw


def preview_text(text):
    lines = [line for line in normalize_body(text).split("\n")]
    non_empty = [line for line in lines if line.strip()]
    print(f"\nClipboard preview ({len(lines)} lines):")
    for line in non_empty[:3]:
        snippet = line if len(line) <= 72 else line[:69] + "..."
        print(f"  | {snippet}")
    if len(non_empty) > 3:
        print(f"  | ... ({len(non_empty) - 3} more non-empty lines)")


def read_terminal_multiline():
    eof_hint = "Ctrl+Z then Enter" if sys.platform == "win32" else "Ctrl+D"
    print(
        f"\nPaste or type your content below. Finish with a line containing only END, or {eof_hint}:"
    )
    lines = []
    while True:
        try:
            line = input()
        except EOFError:
            break
        if line.strip() == "END":
            break
        lines.append(line)
    return "\n".join(lines)


def prompt_content_source():
    clip_text = read_clipboard()
    has_clip = bool(clip_text.strip())

    print("\nContent source:")
    if has_clip:
        print("  1. Paste from clipboard (default)")
        print("  2. Type/paste directly in terminal")
    else:
        print("  1. Paste from clipboard (currently empty)")
        print("  2. Type/paste directly in terminal (default)")
    print("  3. Import from an existing .txt/.md file")
    print("  4. Empty scaffold")

    default_choice = "1" if has_clip else "2"
    choice = input(f"Choose [1-4] (default {default_choice}): ").strip() or default_choice

    if choice == "1":
        if not has_clip:
            clip_text = read_clipboard()
        if not clip_text.strip():
            print("Clipboard is empty. Falling back to empty scaffold.")
            return ""
        preview_text(clip_text)
        confirm = input("Use clipboard content? [Y/n]: ").strip().lower()
        if confirm in ("", "y", "yes"):
            return clip_text
        return read_terminal_multiline()

    if choice == "2":
        return read_terminal_multiline()

    if choice == "3":
        src_path = input("Path to .txt/.md file: ").strip().strip('"').strip("'")
        if not src_path or not os.path.isfile(src_path):
            print(f"File not found: {src_path}")
            sys.exit(1)
        with open(src_path, "r", encoding="utf-8") as f:
            return f.read()

    if choice == "4":
        return ""

    print(f"Unknown option '{choice}'. Using empty scaffold.")
    return ""


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="Create a new Runic Reflections Markdown entry."
    )
    parser.add_argument("--title", help="Entry title.")
    parser.add_argument(
        "--category",
        help="Category (default: Poetry in non-interactive mode).",
    )
    source_group = parser.add_mutually_exclusive_group()
    source_group.add_argument(
        "-c", "--clipboard", action="store_true", help="Read content from clipboard."
    )
    source_group.add_argument(
        "-f", "--file", help="Import content from an existing .txt/.md file."
    )
    parser.add_argument("--notes", default=None, help="Optional Notes section text.")
    parser.add_argument(
        "--draft", action="store_true", help="Add 'Status: draft' header."
    )
    parser.add_argument(
        "--tag",
        action="store_true",
        help="Run auto_tagger on the new file immediately.",
    )
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    non_interactive = bool(args.title and (args.clipboard or args.file is not None))

    title = args.title.strip() if args.title else prompt_title()
    safe_name = sanitize_filename(title)
    os.makedirs(POETRY_DIR, exist_ok=True)
    out_path = os.path.join(POETRY_DIR, f"{safe_name}.md")

    if os.path.exists(out_path):
        overwrite = (
            input(f"'{out_path}' already exists. Overwrite? [y/N]: ")
            .strip()
            .lower()
        )
        if overwrite not in ("y", "yes"):
            print("Aborted.")
            return 1

    if args.category:
        category = args.category.strip()
    elif non_interactive:
        category = "Poetry"
    else:
        category = prompt_category()

    if args.clipboard:
        body = read_clipboard()
        if not body.strip():
            print("Warning: Clipboard is empty; creating an empty body.")
    elif args.file is not None:
        if not os.path.isfile(args.file):
            print(f"Error: File not found: {args.file}")
            return 1
        with open(args.file, "r", encoding="utf-8") as f:
            body = f.read()
    else:
        body = prompt_content_source()

    if args.notes is not None:
        notes = args.notes
    elif non_interactive:
        notes = ""
    else:
        notes = input("\nOptional Notes (press Enter to skip): ").strip()

    content = format_entry(
        title=title,
        category=category,
        body=body,
        notes=notes,
        draft=args.draft,
    )

    with open(out_path, "w", encoding="utf-8") as f:
        f.write(content)

    print(f"\nSaved: {out_path}")

    if args.tag:
        print("Running auto_tagger...")
        repo_root = os.path.dirname(os.path.abspath(__file__))
        if repo_root not in sys.path:
            sys.path.insert(0, repo_root)
        import auto_tagger

        return auto_tagger.tag_files([out_path])

    print("Tip: Leave 'Tags:' out and GitHub Actions will auto-tag it on push,")
    print(f"     or run: uv run python auto_tagger.py \"{out_path}\"")
    return 0


if __name__ == "__main__":
    sys.exit(main())
