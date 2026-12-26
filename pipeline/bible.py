"""Read-only access to the CPDV text."""
import json
from functools import cached_property

from .config import SOURCES


class Bible:
    def __init__(self, folder=SOURCES / "cpdv"):
        meta = json.loads((folder / "books.json").read_text("utf-8"))["books"]
        text = json.loads((folder / "EntireBible-CPDV.json").read_text("utf-8"))
        self.names, self.chapters = {}, {}
        self._ids = {"Psalm": "ps", "Song of Solomon": "song"}
        for book in meta:
            book_id = book["osis"].lower()
            self.names[book_id] = book["name"]
            for name in [book["name"], *book["alt_names"]]:
                self._ids.setdefault(name, book_id)
            # Chapter "P" (the Prologues of Sirach and Lamentations) is stored as chapter 0.
            self.chapters[book_id] = {
                0 if c == "P" else int(c): {int(v): t for v, t in verses.items() if v != "charset"}
                for c, verses in text[book["key"]].items() if c != "charset"
            }

    def book_id(self, name: str) -> str:
        if name not in self._ids:
            raise ValueError(f"Unknown Bible book: {name!r}")
        return self._ids[name]

    @cached_property
    def single_chapter_books(self):
        return {b for b, chapters in self.chapters.items() if len(chapters) == 1}

    def verses(self, book, start, end):
        """All (chapter, verse) pairs from start to end that exist in the CPDV."""
        return [(c, v) for c, verses in sorted(self.chapters[book].items())
                for v in sorted(verses) if start <= (c, v) <= end]


def verse_id(book, chapter, verse):
    return f"{book}.{chapter}.{verse}"
