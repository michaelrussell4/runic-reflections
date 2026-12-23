"""Python-Markdown extension for fenced `:::poem ... :::` blocks.

Converts:
    :::poem
    First line of stanza one
    Second line of stanza one

    First line of stanza two
    :::

into:
    <div class="poem-block">
      <div class="poem-stanza">
        <p class="poem-line">First line of stanza one</p>
        <p class="poem-line">Second line of stanza one</p>
      </div>
      <div class="poem-stanza">
        <p class="poem-line">First line of stanza two</p>
      </div>
    </div>

Inline Markdown (*italics*, **bold**, [links](url), inline HTML) is still
processed inside each line, while block-level constructs like `- `, `1. `, and
`#` are preserved verbatim as poetic lines.
"""

import re
import xml.etree.ElementTree as etree

from markdown.blockprocessors import BlockProcessor
from markdown.extensions import Extension

OPEN_FENCE_RE = re.compile(r"^:::poem[ \t]*$", re.IGNORECASE)
CLOSE_FENCE_RE = re.compile(r"^:::[ \t]*$")
LEADING_SPACES_RE = re.compile(r"^( +)")
STANZA_SPLIT_RE = re.compile(r"\n[ \t]*\n+")


class PoemBlockProcessor(BlockProcessor):
    """BlockProcessor that parses `:::poem ... :::` fenced poem blocks."""

    def test(self, parent, block):
        lines = block.split("\n")
        return bool(lines and OPEN_FENCE_RE.match(lines[0]))

    def run(self, parent, blocks):
        close_idx = None
        close_line_idx = None

        for idx, blk in enumerate(blocks):
            lines = blk.split("\n")
            start_line = 1 if idx == 0 else 0
            for line_idx in range(start_line, len(lines)):
                if CLOSE_FENCE_RE.match(lines[line_idx]):
                    close_idx = idx
                    close_line_idx = line_idx
                    break
            if close_idx is not None:
                break

        if close_idx is None:
            # Unclosed fence: let normal processors handle it without
            # swallowing the rest of the document.
            return False

        popped = [blocks.pop(0) for _ in range(close_idx + 1)]

        # Extract any lines after the closing fence in the final popped block
        last_lines = popped[-1].split("\n")
        trailing_lines = last_lines[close_line_idx + 1 :]
        if any(line.strip() for line in trailing_lines):
            blocks.insert(0, "\n".join(trailing_lines))

        # Keep only lines before the closing fence in the final popped block
        popped[-1] = "\n".join(last_lines[:close_line_idx])

        # Strip the opening fence line from the first popped block
        first_lines = popped[0].split("\n")
        popped[0] = "\n".join(first_lines[1:])

        inner = "\n\n".join(popped).strip("\n")

        poem_div = etree.SubElement(parent, "div", {"class": "poem-block"})
        if not inner.strip():
            return True

        stanzas = STANZA_SPLIT_RE.split(inner)
        for stanza_text in stanzas:
            raw_lines = [line.rstrip() for line in stanza_text.split("\n")]
            non_empty_lines = [line for line in raw_lines if line.strip() != ""]
            if not non_empty_lines:
                continue

            stanza_div = etree.SubElement(poem_div, "div", {"class": "poem-stanza"})
            for line in non_empty_lines:
                preserved = LEADING_SPACES_RE.sub(
                    lambda m: "\u00a0" * len(m.group(1)), line
                )
                p = etree.SubElement(stanza_div, "p", {"class": "poem-line"})
                p.text = preserved

        return True


class PoemExtension(Extension):
    """Register the PoemBlockProcessor extension."""

    def extendMarkdown(self, md):
        md.parser.blockprocessors.register(
            PoemBlockProcessor(md.parser), "poem_block", 175
        )


def makeExtension(**kwargs):
    return PoemExtension(**kwargs)
