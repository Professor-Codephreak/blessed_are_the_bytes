#!/usr/bin/env python3
"""Write index.md: a link to every book and chapter of the scripture.

    python3 make_index.py           write index.md
    python3 make_index.py --check   exit 1 if index.md is out of date

It reads GENESIS.md and bookofcodephreak.md and changes neither. Run it
again whenever a book or a chapter is added. Standard library only.

A chapter is linked by its heading. A chapter that is written as a plain
line ("Chapter 14: ...") has no heading to link to, so it needs this line
above it, followed by a blank line:

    <a id="revelations-chapter-14"></a>

A plain chapter line without one is reported and left out of the index.

A part within a chapter (a plague, a commandment, a seal) is linked by a
line like this directly above it, with no blank line between:

    <a id="exodus-plague-1" title="The First Plague: The Blue Screen of Death"></a>

The title is what the index shows, set in under the chapter.
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTURE = "GENESIS.md"
COMMENTARY = "bookofcodephreak.md"
HYMN = "blessedarethebytes.txt"
INDEX = "index.md"

# A line that is a heading in form but is not a chapter.
NOT_A_CHAPTER = {"This code serves as a symbolic representation of the Laws of Code Quality."}

HEADING = re.compile(r"^(#{1,6}) +(.*?)\s*#*\s*$")
ANCHOR = re.compile(r'^<a id="([a-z0-9-]+)"></a>$')
PART = re.compile(r'^<a id="([a-z0-9-]+)" title="([^"]+)"></a>$')
PLAIN_CHAPTER = re.compile(r"^((?:Chapter \d+(?:\.\d+)?|The [A-Z][a-z]+ Day): .*)$")
PART_LEVEL = 7
BOOK = re.compile(r"^The Book of Digital ([A-Za-z ]+)$")


def slug(title: str) -> str:
    """The anchor GitHub gives a heading."""
    title = re.sub(r"[*_`]", "", title).strip().lower()
    return "".join(c for c in title if c.isalnum() or c in "-_ ").replace(" ", "-")


def outside_fences(text: str):
    """Yield the lines that are not inside a code fence."""
    fenced = False
    for line in text.split("\n"):
        if line.startswith("```"):
            fenced = not fenced
            continue
        if not fenced:
            yield line


def numbered(seen: dict[str, int], title: str) -> str:
    """GitHub numbers a repeated heading: name, name-1, name-2."""
    s = slug(title)
    count = seen.get(s, 0)
    seen[s] = count + 1
    return s if count == 0 else f"{s}-{count}"


def scripture_entries(text: str) -> tuple[list[tuple[int, str, str]], list[str]]:
    """Return (level, title, anchor) for each heading and anchored chapter."""
    entries, unanchored, seen, pending = [], [], {}, None
    for line in outside_fences(text):
        if m := HEADING.match(line):
            entries.append((len(m.group(1)), m.group(2).strip(), numbered(seen, m.group(2))))
        elif m := ANCHOR.match(line):
            pending = m.group(1)
        elif m := PART.match(line):
            entries.append((PART_LEVEL, m.group(2), m.group(1)))
        elif m := PLAIN_CHAPTER.match(line):
            title = m.group(1).strip()
            if pending is None:
                unanchored.append(title[:70])
                continue
            if len(title) > 110:
                title = title[: title.index(" - ")] if " - " in title else title[:110]
            entries.append((2, title, pending))
            pending = None
    return entries, unanchored


def build() -> tuple[str, list[str]]:
    entries, unanchored = scripture_entries((HERE / SCRIPTURE).read_text(encoding="utf-8"))
    books: list[tuple[str, str]] = []
    body: list[str] = []

    def section(title: str, anchor: str | None = None) -> None:
        books.append((title, slug(title)))
        body.extend(["", f"## {title}", ""])
        if anchor:
            body.extend([f"[Open the book]({SCRIPTURE}#{anchor})", ""])

    section("The Liturgy")
    for level, title, anchor in entries:
        if title in NOT_A_CHAPTER:
            continue
        book = BOOK.match(title)
        if level == 1 and book:
            section(book.group(1), anchor)
        elif level == 1 and title == "Book One: The Genesis File":
            section("Genesis", anchor)
        elif level == PART_LEVEL:
            body.append(f"  - [{title}]({SCRIPTURE}#{anchor})")
        else:
            shown = title.replace("The Book of Digital Leviticus, ", "")
            body.append(f"- [{shown}]({SCRIPTURE}#{anchor})")

    out = [
        "# Index of the Scripture",
        "",
        f"Every book, every chapter, and the numbered parts within the chapters of [{SCRIPTURE}]({SCRIPTURE}), in the order in which it is written, "
        "with the two companions at the end.",
        "",
        "## The books",
        "",
        " · ".join(f"[{t}](#{s})" for t, s in books)
        + " · [The Book of Codephreak](#the-book-of-codephreak) · [The hymn](#the-hymn)",
    ]
    out += body

    out += ["", "## The Book of Codephreak", "", f"[{COMMENTARY}]({COMMENTARY}): the commentary.", ""]
    seen: dict[str, int] = {}
    for line in outside_fences((HERE / COMMENTARY).read_text(encoding="utf-8")):
        if m := HEADING.match(line):
            anchor = numbered(seen, m.group(2))
            if m.group(1) == "##":
                out.append(f"- [{m.group(2)}]({COMMENTARY}#{anchor})")
            elif "Part" in m.group(2):
                part = m.group(2).split("(Compiled - ")[-1].rstrip(") ")
                out += ["", f"**{part}**", ""]

    out += ["", "## The hymn", "", f"- [Blessed are the Bytes]({HYMN}): the whole history in rhymed couplets.", ""]
    return "\n".join(out), unanchored


def main() -> int:
    text, unanchored = build()
    for title in unanchored:
        print(f"no anchor above, left out: {title}", file=sys.stderr)
    target = HERE / INDEX
    if "--check" in sys.argv[1:]:
        current = target.read_text(encoding="utf-8") if target.exists() else ""
        if current != text:
            print(f"{INDEX} is out of date: run python3 make_index.py", file=sys.stderr)
            return 1
        print(f"{INDEX} is up to date.")
        return 0
    target.write_text(text, encoding="utf-8")
    print(f"wrote {INDEX}: {text.count('](' + SCRIPTURE + '#')} links into {SCRIPTURE}, "
          f"{text.count('](' + COMMENTARY + '#')} into {COMMENTARY}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
