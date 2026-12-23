import os
import random
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from tqdm import tqdm

REPO_ROOT = os.path.dirname(os.path.abspath(__file__))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

try:
    import pelicanconf

    STANDARD_TAGS = set(pelicanconf.STANDARD_TAGS)
    STANDARD_TAG_DEFINITIONS = getattr(
        pelicanconf,
        "STANDARD_TAG_DEFINITIONS",
        {t: "" for t in pelicanconf.STANDARD_TAGS},
    )
except ImportError:
    print("Error: Could not import pelicanconf.py.")
    sys.exit(1)

MODEL_NAME = "gemini-helium"
TAGS_LINE_RE = re.compile(r"^Tags:[ \t]*(.*)$", flags=re.MULTILINE | re.IGNORECASE)
CATEGORY_LINE_RE = re.compile(
    r"^Category:[ \t]*(.*)$", flags=re.MULTILINE | re.IGNORECASE
)
POEM_FENCE_RE = re.compile(r"^:::(?:poem)?[ \t]*$", flags=re.MULTILINE | re.IGNORECASE)


def load_dotenv(dotenv_path=None):
    """Minimal zero-dependency .env loader that populates unset env vars."""
    path = dotenv_path or os.path.join(REPO_ROOT, ".env")
    if not os.path.isfile(path):
        return
    with open(path, "r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip()
            if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
                val = val[1:-1]
            if key and key not in os.environ:
                os.environ[key] = val


def split_entry(content):
    """Split a Markdown entry into (metadata_block, body, newline_style)."""
    newline = "\r\n" if "\r\n" in content else "\n"
    normalized = content.replace("\r\n", "\n")
    parts = normalized.split("\n\n", 1)
    if len(parts) < 2:
        return None, None, newline
    return parts[0], parts[1], newline


def needs_tagging(filepath, force_retag=False):
    """Return True if the file lacks a non-empty Tags header (or force_retag)."""
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()
    metadata_block, _, _ = split_entry(content)
    if metadata_block is None:
        return False
    if force_retag:
        return True
    match = TAGS_LINE_RE.search(metadata_block)
    return match is None or not match.group(1).strip()


def process_file(client, filepath, force_retag=False):
    filename = os.path.basename(filepath)
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    metadata_block, body, newline = split_entry(content)
    if metadata_block is None:
        return "skipped", f"Skipped {filename}: No clear metadata/body separation."

    tags_match = TAGS_LINE_RE.search(metadata_block)
    has_nonempty_tags = bool(tags_match and tags_match.group(1).strip())

    if has_nonempty_tags and not force_retag:
        return "skipped", f"Skipped {filename}: Already has tags."

    cat_match = CATEGORY_LINE_RE.search(metadata_block)
    category = cat_match.group(1).strip() if cat_match and cat_match.group(1).strip() else "literary"

    cleaned_body = POEM_FENCE_RE.sub("", body).strip()
    allowed_tags_guide = "\n".join(
        f"- {tag}: {STANDARD_TAG_DEFINITIONS[tag]}"
        if STANDARD_TAG_DEFINITIONS.get(tag)
        else f"- {tag}"
        for tag in sorted(STANDARD_TAGS)
    )
    prompt = (
        f"Read the following {category} piece and provide 1 to 4 comma-separated tags "
        "that describe its theme, tone, or subject matter.\n\n"
        f"Allowed tags:\n{allowed_tags_guide}\n\n"
        "You MUST ONLY select tags from the list above. Do not invent any new tags. "
        "Provide ONLY 1 to 4 tags as a single line, lowercase, separated by commas, "
        "with no other text.\n\n"
        f"Piece:\n{cleaned_body}"
    )

    max_retries = 5
    base_delay = 1.0

    for attempt in range(max_retries):
        try:
            interaction = client.interactions.create(
                model=MODEL_NAME,
                input=prompt,
                store=False,
            )

            raw_tags = (interaction.output_text or "").strip().strip(".")
            if not raw_tags:
                return "failed", f"Failed {filename}: Empty response."

            parsed_tags = [t.strip().lower() for t in raw_tags.split(",")]
            valid_tags = []
            for t in parsed_tags:
                if t in STANDARD_TAGS and t not in valid_tags:
                    valid_tags.append(t)

            if not valid_tags:
                return (
                    "failed",
                    f"Failed {filename}: API returned no valid standard tags (got: {raw_tags}).",
                )

            new_tags_str = ", ".join(valid_tags)

            if tags_match:
                new_metadata = TAGS_LINE_RE.sub(
                    f"Tags: {new_tags_str}", metadata_block, count=1
                )
            else:
                new_metadata = metadata_block.rstrip() + f"\nTags: {new_tags_str}"

            output_text = new_metadata + "\n\n" + body
            if newline == "\r\n":
                output_text = output_text.replace("\n", "\r\n")

            with open(filepath, "w", encoding="utf-8", newline="") as f:
                f.write(output_text)

            return "updated", f"Updated {filename} with tags: {new_tags_str}"

        except Exception as e:
            error_msg = str(e)
            is_transient = any(
                token in error_msg.lower()
                for token in ("503", "429", "500", "rate limit", "unavailable", "quota")
            )
            if is_transient:
                if attempt == max_retries - 1:
                    return (
                        "failed",
                        f"Failed {filename} after {max_retries} attempts: {e}",
                    )
                sleep_time = base_delay * (2**attempt) + random.uniform(0, 1)
                time.sleep(sleep_time)
            else:
                return "failed", f"Failed {filename}: {e}"


def tag_files(filepaths, force_retag=False):
    """Tag the given markdown files using Gemini Interactions API."""
    targets = [fp for fp in filepaths if needs_tagging(fp, force_retag=force_retag)]
    if not targets:
        print("All files already have tags. Nothing to do.")
        return 0

    load_dotenv()
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("Error: GEMINI_API_KEY environment variable not set.")
        return 1

    from google import genai

    client = genai.Client(api_key=api_key)

    stats = {"updated": 0, "skipped": 0, "failed": 0}
    start_time = time.time()

    with ThreadPoolExecutor(max_workers=min(20, len(targets))) as executor:
        future_to_file = {
            executor.submit(process_file, client, fp, force_retag): fp for fp in targets
        }

        for future in tqdm(
            as_completed(future_to_file),
            total=len(targets),
            desc="Tagging Files",
        ):
            try:
                result = future.result()
            except Exception as e:
                status, message = (
                    "failed",
                    f"Failed {future_to_file.get(future, 'unknown')}: {e}",
                )
            else:
                if not result or not isinstance(result, tuple) or len(result) != 2:
                    status, message = (
                        "failed",
                        f"Failed {future_to_file.get(future, 'unknown')}: No valid result",
                    )
                else:
                    status, message = result

            stats.setdefault(status, 0)
            stats[status] += 1
            if status in ("updated", "failed"):
                tqdm.write(message)

    elapsed_time = time.time() - start_time
    skipped_initial = len(filepaths) - len(targets)
    stats["skipped"] += skipped_initial

    print("\n--- Execution Summary ---")
    print(f"Model: {MODEL_NAME}")
    print(f"Total Time: {elapsed_time:.2f} seconds")
    print(f"Files Updated: {stats['updated']}")
    print(f"Files Skipped: {stats['skipped']}")
    print(f"Files Failed:  {stats['failed']}")

    return 1 if stats["failed"] > 0 else 0


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    force_all = "--force" in args
    explicit_paths = [a for a in args if a != "--force"]

    if explicit_paths:
        files_to_process = []
        for path in explicit_paths:
            if not os.path.isfile(path):
                print(f"Error: File not found: {path}")
                return 1
            files_to_process.append(path)
    else:
        poetry_dir = os.path.join("content", "poetry")
        if not os.path.exists(poetry_dir):
            print(f"Error: Directory '{poetry_dir}' not found.")
            return 1
        files_to_process = [
            os.path.join(poetry_dir, f)
            for f in sorted(os.listdir(poetry_dir))
            if f.endswith(".md") and f != "_template.md"
        ]

    if force_all:
        print("Running in --force mode: All existing tags will be overwritten.")
    else:
        print("Running in normal mode: Skipping files that already have tags.")

    return tag_files(files_to_process, force_retag=force_all)


if __name__ == "__main__":
    sys.exit(main())
