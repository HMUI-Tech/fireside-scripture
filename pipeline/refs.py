"""Reads Bible references and Catechism numbers that are written in the text."""
import re
from dataclasses import dataclass

LAST = 999  # "to the end of the chapter"
_REF = re.compile(
    r"(?P<book>(?:[123] )?(?:Song of Songs|[A-Z][a-z]+)\s+)?"
    r"(?P<c>\d+)(?::(?P<v>\d+))?(?:(?:--|[-–])(?P<c2>\d+)(?::(?P<v2>\d+))?)?")
_SEPARATORS = re.compile(r"\s*(?:[;,.]|and)?\s*")


@dataclass(frozen=True)
class Ref:
    book: str
    start: tuple  # (chapter, verse)
    end: tuple
    text: str
    at: int = 0            # where the reference starts in the text


def parse_refs(text, bible):
    """Return (refs, leftovers). Leftovers are never guessed at; they are reported."""
    refs, leftovers = [], []
    book = chapter = None
    had_verse, pos = False, 0
    for m in _REF.finditer(text):
        gap = text[pos:m.start()]
        if not all(_SEPARATORS.fullmatch(p) for p in re.split(r"(?<=[;,])", gap)):
            leftovers.append(gap.strip())
        pos = m.end()
        if m["book"]:
            try:
                book, had_verse = bible.book_id(m["book"].strip()), False
            except ValueError:
                leftovers.append(m[0]); book = None
        if book is None:
            continue
        c, v, c2, v2 = (int(m[g]) if m[g] else None for g in ("c", "v", "c2", "v2"))
        verse_only = v is None and (
            book in bible.single_chapter_books or (had_verse and ";" not in gap and not m["book"]))
        if verse_only:                      # "Matthew 6:11, 34" or "Jude 3"
            chapter = 1 if book in bible.single_chapter_books else chapter
            start, end = (chapter, c), (chapter, c2 or c)
        elif v is None:                     # "Isaiah 38" or "Genesis 1-2"
            chapter = c
            start, end = (c, 0), (c2 or c, LAST)
        else:                               # "Genesis 1:1-25" or "Genesis 1:1-2:4"
            chapter, had_verse = c, True
            start = (c, v)
            end = (c2, v2) if v2 else (c, c2 or v)
        refs.append(Ref(book, start, end, m[0].strip(), m.start() + len(m[0]) - len(m[0].lstrip())))
    tail = text[pos:]
    if not all(_SEPARATORS.fullmatch(p) for p in re.split(r"(?<=[;,])", tail)):
        leftovers.append(tail.strip())
    return refs, leftovers


def parse_numbers(text):
    """'270-271, 283 and 290' -> [270, 271, 283, 290]"""
    numbers = []
    for a, b in re.findall(r"(\d{1,4})(?:(?:--|[-–])(\d{1,4}))?", text):
        numbers += range(int(a), int(b or a) + 1)
    return numbers
