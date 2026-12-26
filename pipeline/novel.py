"""Reads one novel (.docx) into chapters, sections and blocks."""
import re

import docx
from docx.table import Table

from .inline import make_run, mark_ccc, merge, plain
from .refs import parse_refs

_CHAPTER = re.compile(r"Chapter (\d+): (.+)")
_PSALM = re.compile(r"Psalm (\d+)(?: \(([\d–-]+)\))?(:[\d–-]+)?")


class NovelError(ValueError):
    pass


def read_novel(path, book, bible):
    """Return {'front': [paragraphs], 'chapters': [...]}. Every paragraph is kept."""
    front, chapters, section = [], [], None
    for p in docx.Document(str(path)).iter_inner_content():
        if isinstance(p, Table):
            if chapters:
                raise NovelError("A table inside a chapter: decide how to show it")
            front.append({"kind": "table", "rows": [[c.text for c in row.cells] for row in p.rows]})
            continue
        style, text = p.style.name, p.text
        runs = merge([make_run(r.text, bool(r.bold), bool(r.italic)) for r in p.runs])
        if plain(runs) != text:             # e.g. text inside a hyperlink
            runs = [make_run(text)]
        started = style == "Heading 2" and _CHAPTER.fullmatch(text)
        if started:
            chapters.append({"id": f"n{book}.c{int(started[1]):02d}", "book": book,
                             "number": int(started[1]), "title": started[2],
                             "heading": text, "sections": []})
            section = None
        elif not chapters:
            if text.strip():
                kind = {"Heading 1": "title", "Heading 2": "heading", "List Paragraph": "item"}.get(style, "text")
                front.append({"kind": kind, "runs": runs})
        elif style.startswith("Heading"):
            section = _section(text, chapters[-1], bible)
            chapters[-1]["sections"].append(section)
        elif text.strip():
            if section is None:
                raise NovelError(f"Text before the first section: {text[:60]!r}")
            thread = section["kind"] == "thread"
            # The notice "This part is explanation..." is the only Thread paragraph set fully in italics.
            notice = not section["blocks"] and all(r.get("i") for r in runs if r["t"].strip())
            kind = ("thread_label" if notice else "thread_note") if thread else "retelling"
            section["blocks"].append({"kind": kind, "runs": mark_ccc(runs) if thread else runs})
    return {"front": front, "chapters": chapters}


def _section(heading, chapter, bible):
    n = len(chapter["sections"]) + 1
    base = {"id": f"{chapter['id']}.s{n:02d}", "heading": heading, "blocks": []}
    if heading == "The Thread":
        return {**base, "kind": "thread", "refs": []}
    psalm = _PSALM.fullmatch(heading)
    reference = f"Psalm {psalm[1]}{psalm[3] or ''}" if psalm else re.search(r"\(([^()]*)\)$", heading)
    if reference is None:
        raise NovelError(f"No verses in the heading {heading!r}")
    if not psalm:
        reference = reference[1]
        if reference in bible._ids:         # whole one-chapter book, e.g. "(Obadiah)"
            reference += f" 1:1-{max(bible.chapters[bible.book_id(reference)][1])}"
    refs, leftovers = parse_refs(reference, bible)
    if leftovers or not refs:
        raise NovelError(f"Cannot read the verses in {heading!r}: {leftovers}")
    return {**base, "kind": "retelling", "reference": reference, "refs": refs}
